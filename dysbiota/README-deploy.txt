HENOSIS: Reimagined (prototype) - web build

Upload everything in this folder to your web server, keeping the folder structure
(index.html, assets/, sprites/, masks/). It can live at the site root or in any
subfolder: all paths are relative.

Notes
- Serve it over http(s); opening index.html straight from disk (file://) will not
  load the sprites because browsers block those requests.
- No server-side code, database or API keys are needed: it is all static files.
- Optional URL switches: ?quality=low (lighter background, no bloom),
  ?bloom=0 (bloom off), ?debug (debug overlay), ?seed=123 (replay a run), ?stage=3 (start at a stage). F8 opens the developer panel.

Credits
- Music: "Atmosphere Pulse" by Nikita Kondrashev (leberch), from Pixabay
  https://pixabay.com/music/pulses-atmosphere-pulse-263075/
- Sound: sound effects need a click or key press before the browser allows audio;
  a small "Click or press any key to enable sound" note shows until then. M toggles the music.

Web bridge art: sprites/web/web.png (length along x). If it is replaced, run
`npm run webprofile` in the source and rebuild, so placement uses its shape.
