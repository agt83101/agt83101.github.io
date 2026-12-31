"""Forward-only monitoring. Uses public Steam app-info and store media, not SteamDB."""
import json, os, re, subprocess, urllib.request, urllib.parse
from datetime import date

GAP=7
LABELS={'recent':'Recently active','quiet':'Quiet','potential':'Potentially dormant/abandoned',
        'presumed':'Presumed dormant/abandoned','unknown':'Unknown / insufficient coverage',
        'baseline':'Monitoring baseline'}

def age(now, prior):
    return (date.fromisoformat(now)-date.fromisoformat(prior)).days

def vdf_appinfo(output, ids):
    """Parse quoted Valve KeyValues blocks following a root app ID. Ignore incomplete records."""
    out={}
    for match in re.finditer(r'^\s*"(\d+)"\s*\n\s*\{',output,re.M):
        appid=match[1]
        if appid not in ids: continue
        # Restrict tokenization to the matched brace-balanced block; quoted braces are safe.
        tokens=re.finditer(r'"(?:\\.|[^"\\])*"|[{}]',output[match.end()-1:])
        try:
            if next(tokens).group()!='{': continue
            def obj(depth=0):
                if depth>40:raise ValueError('Depth')
                d={}
                while True:
                    key=next(tokens).group()
                    if key=='}':return d
                    if not key.startswith('"'):raise ValueError('Expected key')
                    v=next(tokens).group()
                    if v=='{':v=obj(depth+1)
                    elif v.startswith('"'):v=v[1:-1]
                    else:raise ValueError('Expected value')
                    d[key[1:-1]]=v
            d=obj()
        except (StopIteration,ValueError): continue
        if str(d.get('appid',appid))!=appid:continue
        if isinstance(d.get('depots'),dict):out[appid]=d
    return out

def technical_snapshot(d):
    if not isinstance(d,dict):return None
    dep=d.get('depots',{})
    if not isinstance(dep,dict):return None
    branches={}
    for key,b in dep.get('branches',{}).items() if isinstance(dep.get('branches'),dict) else []:
        if isinstance(b,dict) and str(b.get('buildid','')).isdigit() and int(b['buildid'])>0:
            branches[key]={'buildid':str(b['buildid']),'timeupdated':str(b.get('timeupdated',''))}
    manifests={}
    for depot,entry in dep.items():
        if not depot.isdigit() or not isinstance(entry,dict):continue
        public=entry.get('manifests',{})
        if not isinstance(public,dict):continue
        for branch,m in public.items():
            gid=m.get('gid') if isinstance(m,dict) else m
            if str(gid).isdigit() and int(gid)>0:manifests[depot+'/'+branch]=str(gid)
    if not branches and not manifests:return None
    return {**({'branches':branches} if branches else {}),**({'manifests':manifests} if manifests else {})}

def collect_technical(games):
    exe=os.environ.get('GAMETICKER_STEAMCMD','')
    if not exe or not os.path.isfile(exe):return {}
    ids={str(int(g['appid'])) for g in games}
    if not ids:return {}
    args=[exe,'+login','anonymous','+app_info_update','1']
    for appid in sorted(ids,key=int):args+=['+app_info_print',appid]
    args+=['+quit']
    try:
        r=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                         text=True,errors='replace',timeout=420)
        if r.returncode!=0:return {}
        return {k:v for k,d in vdf_appinfo(r.stdout,ids).items() if (v:=technical_snapshot(d)) is not None}
    except (OSError,subprocess.TimeoutExpired):return {}

def media_snapshot(d,appid):
    if not isinstance(d,dict) or str(d.get('steam_appid'))!=str(appid):return None
    # Both arrays can be absent for games with no visible media. Require actual
    # media schema so a changed endpoint format isn't treated as empty.
    if 'screenshots' not in d and 'movies' not in d:return None
    result={}
    for field in ('screenshots','movies'):
        if field not in d:continue # absent is unknown, not an empty array
        items=d[field]
        if not isinstance(items,list):continue
        values=[]
        for item in items:
            if not isinstance(item,dict):break
            if field=='screenshots':
                path=urllib.parse.urlsplit(str(item.get('path_full',''))).path
                if not path or not path.rsplit('/',1)[-1].startswith('ss_'):break
                key=path.rsplit('/',1)[-1]
            else:
                key=str(item.get('id',''))
                if not key.isdigit() or int(key)==0:break
            values.append(key)
        else:result[field]=sorted(set(values))
    return result or None

def collect_media(appid):
    url='https://store.steampowered.com/api/appdetails?'+urllib.parse.urlencode(
        {'appids':int(appid),'cc':'au','l':'english'})
    try:
        req=urllib.request.Request(url,headers={'User-Agent':'GameTicker/0.8 (public store activity monitor)'})
        with urllib.request.urlopen(req,timeout=15) as r:raw=json.loads(r.read(3000000))
        entry=raw.get(str(appid),{})
        if entry.get('success') is not True:return None
        return media_snapshot(entry.get('data'),appid)
    except (OSError,ValueError,TypeError,AttributeError):return None

def observe(rec,tech,media,now):
    """Seed independently, detect additions/changes only against prior visible snapshots.
    Store observation date, never imply it is the true upload time."""
    act=rec.setdefault('activity',{})
    events=[]
    sources=act.setdefault('sources',{})
    for source,snapshot in [('technical',tech),('media',media)]:
        if snapshot is None:continue
        for field,values in snapshot.items():
            name=source+'.'+field
            state=sources.setdefault(name,{})
            old=state.get('values')
            if old is not None:
                if field=='branches':
                    for branch,b in values.items():
                        before=old.get(branch)
                        if before is None or before.get('buildid')!=b.get('buildid'):
                            events.append('New build ID' if branch=='public' else 'Updated testing branch')
                        elif branch!='public' and b.get('timeupdated','').isdigit() and before.get('timeupdated','').isdigit() and int(b['timeupdated'])>int(before['timeupdated']):
                            events.append('Updated testing branch')
                elif field=='manifests':
                    if any(k not in old or old[k]!=v for k,v in values.items()):
                        events.append('Changed depot manifest')
                else:
                    # Track previously seen assets to avoid CDN changes, ordering and re-adds.
                    seen=set(state.get('seen',old))
                    if set(values)-seen:events.append('New screenshots' if field=='screenshots' else 'New trailer')
                    state['seen']=sorted(seen|set(values))
            if not state.get('last_checked') or age(now,state['last_checked'])>GAP:
                state['coverage_since']=now
            state.update(values=values,last_checked=now)
    if events:
        act['last_update']=now
        # Merge repeat observations in same day.
        log=act.setdefault('events',[])
        if log and log[-1]['date']==now:log[-1]['types']=sorted(set(log[-1]['types']+events))
        else:log.append({'date':now,'types':sorted(set(events))})
        act['events']=log[-100:]
    act['last_attempt']=now

def summary(rec,now):
    act=rec.get('activity',{})
    sources=act.get('sources',{})
    # To infer inactivity, all four observable signal categories require a fresh baseline.
    keys=['technical.branches','technical.manifests','media.screenshots','media.movies']
    fresh={k:sources[k] for k in keys if k in sources and age(now,sources[k]['last_checked'])<=GAP}
    complete=len(fresh)==len(keys)
    baseline=max((s['coverage_since'] for s in fresh.values()),default=None) if complete else None
    event=act.get('last_update')
    days=max(0,age(now,event)) if event else None
    status='unknown'
    if event and days<=90:status='recent'
    elif complete:
        anchor=max(baseline,event) if event else baseline
        elapsed=age(now,anchor)
        # First observation is not a qualifying event. Start at baseline,
        # classify silence only once it has actually persisted beyond 90 days.
        status='quiet' if 90<elapsed<=180 else 'potential' if 180<elapsed<=365 else 'presumed' if elapsed>365 else 'baseline'
    elif fresh:status='baseline' if not event else 'unknown'
    return {'status':status,'label':LABELS[status],'last_update':event,'days':days,
            'coverage_since':baseline,'coverage_complete':complete,'observed_fields':len(fresh),
            'last_checked':act.get('last_attempt'),'last_events':act.get('events',[])[-1]['types'] if act.get('events') else []}
