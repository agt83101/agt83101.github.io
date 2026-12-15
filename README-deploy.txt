HENOSIS: Reimagined (prototype) - web build

Upload everything in this folder to your web server, keeping the folder structure
(index.html, assets/, sprites/, masks/). It can live at the site root or in any
subfolder: all paths are relative.

Notes
- Serve it over http(s); opening index.html straight from disk (file://) will not
  load the sprites because browsers block those requests.
- No server-side code, database or API keys are needed: it is all static files.
- Optional URL switches: ?quality=low (lighter background, no bloom),
  ?bloom=0 (bloom off), ?debug (debug overlay).
