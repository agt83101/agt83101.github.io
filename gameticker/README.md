# GameTicker Web v0.4

Private-use dashboard for monitoring WA unreleased Steam games, intended for
`https://agt83101.github.io/gameticker/`. The published site and a public repo
are visible to anyone, even if you do not advertise them. The Games Popularity
API key is **not** included in this package or in published files.

## One-time GitHub setup

1. Create a new repository named **gameticker** under your **agt83101** account.
   A separate public repo works with GitHub Free Pages; verify data-provider terms
   before publicly redistributing cached third-party historical data.
2. Extract the ZIP. Upload the **contents** of its root folder, including the
   hidden `.github/workflows/update.yml` and `.gitignore` files, to the repository's
   default branch. Do not upload your old desktop ZIP or any private API key file.
   The `site/data/` folder is a generated preview and may be omitted when uploading;
   the workflow generates it fresh. Using Git or GitHub Desktop is convenient
   for including hidden files.
3. In repository **Settings → General → Features**, make sure Issues are enabled.
4. In **Settings → Pages**, choose **GitHub Actions** as the publishing source.
5. In **Settings → Secrets and variables → Actions**, click **New repository secret**.
   Name it **GAMETICKER_API_KEY** and paste your Games Popularity key there, not in
   the repository or a browser form. The key is optional for daily Steam counts;
   it enables initial history backfill for new games.
6. Open the repository **Actions** tab. Enable Actions if prompted, select
   **Update and publish GameTicker**, then **Run workflow** on the default branch.
   Approve deployment if GitHub requests approval. Ensure workflows are allowed
   to write repository contents; a branch rule preventing bot commits can block
   the collector. In that case, adapt the branch rules before rerunning.
7. Once the workflow succeeds, visit https://agt83101.github.io/gameticker/.
   If it fails, inspect the Actions log; no need to enter a key into the dashboard.

The scheduled workflow runs at 06:17 AWST (22:17 UTC the previous date).
GitHub may delay scheduled runs and can disable schedules in inactive public
repositories. The dashboard's "Check for updates" reloads the last published
snapshot; it does not trigger server execution. To update now, run the workflow
manually via Actions. Daily current counts use Steam Community. The provider API
is used for historical backfill when a newly added title first enters the watchlist.
Failed observations retain the previous counts and display a warning. Counts and
estimates carry observation dates. No SteamDB scraping occurs.

## Add a game

- In the dashboard, click **+ Add game**.
- Enter the game title and either its Steam App ID or Steam store URL. The
  first-seen SteamDB date is optional (unknown if left blank).
- Click **Continue to GitHub**. Sign in to GitHub if necessary and submit
  the prefilled issue as yourself. The issue contains only game metadata.
- A workflow accepts it only if the issue author is the repository owner.
  It validates the entry, prevents duplicate App IDs, fetches available
  historical/current counts, commits the updated watchlist and cache, and
  deploys the revised dashboard. Submit one new game at a time, waiting for
  its deployment before submitting the next. Public visitors cannot
  add games via this flow. If the workflow fails, you can rerun its job.
- Return to GameTicker and click **Check for updates**. Your new game should appear
  for all browsers. Your entry is stored in the repository, not browser storage.
  If initial data is unavailable, metrics stay blank until a successful reading.

A newly opened issue with any other title, or from anyone except the repo owner,
does not run the collector. You can also edit watchlist.json manually as repository
owner, then run the workflow. A new entry uses null followers/snapshot_date.

## Local preview (optional)

From the extracted package, run `python update_data.py --build-only` and then
`python -m http.server 8000 --directory site`. Visit
http://localhost:8000/ in a browser. This preview performs no API requests and
shows the packaged data; Add game still opens your GitHub repository.
No Python is required on your computer for the hosted edition.

## Data and estimates

- Followers: latest recorded count from Steam Community, Games Popularity or the
  original snapshot where appropriate.
- Outstanding wishlists: followers multiplied by 12, not a verified Steam count.
- Daily wishlist additions: net follower change multiplied by 12 divided by
  elapsed days, with observations near 7/14/30/90 days. A dash means insufficient history.
- Amber dashed chart segments indicate approximate screenshot anchors supplied
  for Game Quest, Legacies and The Current Past.
- Data is retained in follower_cache.json; preserve this file when upgrading.

No key is present in this ZIP. If upgrading from the personal desktop edition,
never upload private-api-key.txt. The workflow uploads only the site directory,
not repository data files or configuration files outside it.
