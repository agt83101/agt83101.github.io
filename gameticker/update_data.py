"""GameTicker web collector and static site builder. Python 3.10+, stdlib only."""
import argparse, concurrent.futures, json, os, re, shutil, time, urllib.request, urllib.parse
import xml.etree.ElementTree as ET
import activity
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parent
WATCH=ROOT/'watchlist.json'
CACHE=ROOT/'follower_cache.json'
BASELINES=ROOT/'chart_baselines.json'
KEY=os.environ.get('GAMETICKER_API_KEY','').strip()
API='https://games-popularity.com/swagger/api/'
VERSION='0.9'
MULTIPLIER=12

def today(): return datetime.now(timezone.utc).date().isoformat()
def load(path): return json.loads(path.read_text(encoding='utf-8'))
def save(path,data,pretty=False):
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix('.tmp')
    temp.write_text(json.dumps(data,ensure_ascii=False,indent=2 if pretty else None,separators=None if pretty else (',',':'))+'\n',encoding='utf-8')
    temp.replace(path)
def merge(*histories):
    days={}
    for rows in histories:
        for r in rows:
            t=r.get('added') or r.get('timestamp'); v=r.get('followers')
            if not t or type(v) not in (int,float) or v<0: continue
            try: d=date.fromisoformat(t[:10]).isoformat()
            except ValueError: continue
            row={'date':d,'timestamp':t,'followers':int(v),'source':r.get('source','Games Popularity API'),'approximate':bool(r.get('approximate',False))}
            if row['approximate']:row['uncertainty']=r.get('uncertainty')
            def priority(p):return (not p['approximate'],p['timestamp'],p['source']=='Steam Community')
            if d not in days or priority(row)>priority(days[d]):days[d]=row
    return sorted(days.values(),key=lambda p:p['date'])
def rate(history,window):
    if len(history)<2:return None
    end=history[-1]; t=date.fromisoformat(end['date'])
    prior=min(history[:-1],key=lambda p:abs((date.fromisoformat(p['date'])-(t-timedelta(days=window))).days))
    elapsed=(t-date.fromisoformat(prior['date'])).days
    if elapsed<=0 or abs(elapsed-window)>2:return None
    approx=bool(prior.get('approximate') or end.get('approximate'))
    error=sum(p.get('uncertainty') or 0 for p in (prior,end)) if approx else 0
    delta=end['followers']-prior['followers']
    return {'value':round(delta*MULTIPLIER/elapsed,2),'followers_change':delta,'days':elapsed,'start':prior['date'],'end':end['date'],'approximate':approx,'uncertainty':round(error*MULTIPLIER/elapsed,1) if approx else None}
def steam_current(appid):
    url=f'https://steamcommunity.com/ogg/{int(appid)}/memberslistxml/?xml=1'
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'GameTicker/0.5 (personal Steam follower monitor)'})
        with urllib.request.urlopen(req,timeout=15) as res:
            root=ET.fromstring(res.read(500000))
        count=int(root.findtext('.//memberCount'))
        if count<0:raise ValueError()
        return {'added':datetime.now(timezone.utc).isoformat(),'followers':count,'source':'Steam Community'}
    except (OSError,ValueError,TypeError,ET.ParseError):
        raise RuntimeError('Steam Community unavailable; retained previous observations.') from None
def gp_history(appid):
    if not KEY:return []
    url=API+'game/followers/'+str(int(appid))+'?'+urllib.parse.urlencode({'apiKey':KEY})
    try:
        with urllib.request.urlopen(url,timeout=18) as res:d=json.load(res)
        if not isinstance(d.get('history'),list):raise ValueError()
        return d['history']
    except (OSError,ValueError):
        raise RuntimeError('Historical backfill unavailable; retained previous observations.') from None
def update_one(game,rec,allow_gp,technical=None):
    h=rec.get('history',[]); warnings=[]
    rec.setdefault('backfill_checked',None)
    # Use third-party backfill only once for each new title; daily current observations come from Steam.
    if allow_gp and KEY and not rec.get('backfill_checked'):
        try:
            raw=gp_history(game['appid']);h=merge(h,raw)
            rec['backfill_checked']=today()
            if not raw:warnings.append('Games Popularity has no historical observations; local history will accumulate.')
        except RuntimeError as e:warnings.append(str(e))
    try:
        h=merge(h,[steam_current(game['appid'])])
    except RuntimeError as e:warnings.append(str(e))
    activity.observe(rec,technical,activity.collect_media(game['appid']),today())
    rec.update(history=h,checked=today(),error=' '.join(warnings) or None)
    return str(game['appid']),rec
def load_state():
    games=load(WATCH);cache=load(CACHE);seeds=load(BASELINES)
    for appid,points in seeds.items():
        rec=cache.setdefault(appid,{})
        rec['history']=merge(points,rec.get('history',[]))
    # Existing Games Popularity observations or previous API check indicate backfill was already attempted.
    for rec in cache.values():
        if 'backfill_checked' not in rec and rec.get('checked'):
            rec['backfill_checked']=rec['checked']
    return games,cache
def issue_request(event,owner):
    issue=event.get('issue',{})
    if str(issue.get('user',{}).get('login','')).lower()!=owner.lower() or issue.get('author_association')!='OWNER':
        raise ValueError('Only repository-owner requests are accepted.')
    action={'[GameTicker] Add game':'add','[GameTicker] Remove game':'remove'}.get(issue.get('title'))
    if not action:raise ValueError('Unrecognised request title.')
    body=issue.get('body') or ''
    if len(body)>3000:raise ValueError('Request too large.')
    match=re.fullmatch(r'\s*```json\s*\n(.*?)\n```\s*',body,re.S)
    if not match:raise ValueError('Expected a GameTicker JSON request.')
    obj=json.loads(match.group(1))
    if not isinstance(obj,dict):raise ValueError('Invalid entry.')
    appid=obj.get('appid');title=obj.get('title');first=obj.get('first_seen') or None
    if type(appid)!=int or not 1<=appid<=4294967295:raise ValueError('Invalid Steam App ID.')
    if action=='remove':return action,{'appid':appid}
    if not isinstance(title,str) or not 1<=len(title.strip())<=120 or any(ord(c)<32 for c in title):raise ValueError('Invalid game title.')
    if first:
        if not isinstance(first,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',first):raise ValueError('Invalid first-seen date.')
        if not date(2003,1,1)<=date.fromisoformat(first)<=date.fromisoformat(today()):raise ValueError('Invalid first-seen date.')
    return action,{'appid':appid,'title':title.strip(),'first_seen':first,'followers':None,'snapshot_date':None}
def normal_title(title):
    return ' '.join(str(title).casefold().split())

def load_cancellations():
    path=ROOT/'cancelled_games.json'
    if not path.is_file():
        raise RuntimeError('Missing cancelled_games.json; refusing to silently clear confirmed statuses.')
    entries=load(path)
    if not isinstance(entries,list):
        raise ValueError('cancelled_games.json must contain a list of confirmed entries.')
    for e in entries:
        if not isinstance(e,dict) or not isinstance(e.get('title'),str) or not e['title'].strip():
            raise ValueError('Each cancellation requires a title.')
        if 'appid' in e and (type(e['appid'])!=int or e['appid']<=0):
            raise ValueError('Cancellation appid must be a positive integer.')
    return entries

def is_cancelled(game,entries):
    # Prefer stable App IDs where supplied; otherwise require an exact
    # case-insensitive match, ignoring whitespace differences.
    return any((e['appid']==game['appid'] if 'appid' in e else
                normal_title(e['title'])==normal_title(game['title'])) for e in entries)

def activity_with_override(game,rec,entries):
    a=activity.summary(rec,today())
    if is_cancelled(game,entries):
        a.update(status='cancelled',label='Cancelled',automatic_status=a['status'],
                 confirmation='Manually confirmed by the watchlist owner')
    return a

def details(game,rec,cancellations=None):
    h=rec.get('history',[]);latest=h[-1] if h else None
    f=latest['followers'] if latest else game.get('followers')
    asof=latest['date'] if latest else game.get('snapshot_date')
    source=latest.get('source','Games Popularity API') if latest else ('Spreadsheet snapshot' if f is not None else 'No recorded observation')
    age=None
    if asof and game.get('first_seen'):
        n=(date.fromisoformat(asof)-date.fromisoformat(game['first_seen'])).days
        if n>=0:age=n
    notice=rec.get('error')
    if any(p.get('approximate') for p in h):
        note='Includes approximate SteamDB screenshot anchors; rates using them carry estimated reading uncertainty. New observations accumulate daily.'
        notice=(notice+' ' if notice else '')+note
    return {'game':game,'followers':f,'wishlists':None if f is None else f*MULTIPLIER,'asof':asof,'source':source,'checked':rec.get('checked'),'history':h,'rates':{str(w):rate(h,w) for w in (7,14,30,90)},'age':age,'lifetime':round(f*MULTIPLIER/age,2) if age and f is not None else None,'warning':notice,'activity':activity_with_override(game,rec,cancellations if cancellations is not None else load_cancellations()),'live_available':True}
def build(games,cache):
    folder=ROOT/'site'/'data';folder.mkdir(parents=True,exist_ok=True)
    summary=[]
    cancellations=load_cancellations()
    for entry in cancellations:
        hits=[g for g in games if is_cancelled(g,[entry])]
        if not hits:print('Confirmed cancellation not currently in watchlist:',entry['title'],flush=True)
        elif len(hits)>1:raise ValueError('Ambiguous cancellation; specify appid: '+entry['title'])
    for i,g in enumerate(games):
        d=details(g,cache.get(str(g['appid']),{}),cancellations)
        save(folder/f"game-{g['appid']}.json",d)
        summary.append({'index':i,'title':g['title'],'appid':g['appid'],'followers':d['followers'],'asof':d['asof'],'rate':d['rates']['30'],'activity':d['activity']})
    save(folder/'games.json',{'games':summary,'version':VERSION,'live_available':True,'published':datetime.now(timezone.utc).isoformat()})
def main():
    p=argparse.ArgumentParser();p.add_argument('--build-only',action='store_true');p.add_argument('--issue-event',type=Path);a=p.parse_args()
    games,cache=load_state()
    if a.issue_event:
        owner=os.environ.get('GITHUB_REPOSITORY_OWNER','')
        if not owner:raise SystemExit('Repository owner missing.')
        action,g=issue_request(load(a.issue_event),owner)
        existing=next((x for x in games if x['appid']==g['appid']),None)
        if action=='remove':
            targets=[]
            if existing:
                # Preserve the complete game metadata and follower history; never purge the cache.
                rec=cache.setdefault(str(g['appid']),{})
                rec['archived_game']=dict(existing)
                rec['archived_on']=today()
                games=[x for x in games if x['appid']!=g['appid']]
                save(CACHE,cache)
                save(WATCH,games,True)
                print('Archived App',g['appid'],'and removed it from the active watchlist.')
            else:
                print('App already absent; nothing to remove.')
        elif not existing:
            rec=cache.setdefault(str(g['appid']),{})
            # Re-adding a title resumes collection with the original history intact.
            rec.pop('archived_game',None)
            rec.pop('archived_on',None)
            games.append(g);save(WATCH,games,True);targets=[g]
        else: targets=[existing];print('App already tracked; refreshing it.')
    else:targets=[] if a.build_only else games
    if targets:
        tech=activity.collect_technical(targets)
        print('Public Steam build metadata available for',len(tech),'of',len(targets),'apps.',flush=True)
        # Three concurrent network requests maximum; no SteamDB crawling.
        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
            jobs=[pool.submit(update_one,g,cache.get(str(g['appid']),{}),True,tech.get(str(g['appid']))) for g in targets]
            for job in concurrent.futures.as_completed(jobs):
                appid,rec=job.result();cache[appid]=rec
                print('Updated App',appid,';',len(rec['history']),'observations',flush=True)
        save(CACHE,cache)
    build(games,cache)
    print('Built',len(games),'game dashboards.')
if __name__=='__main__':main()
