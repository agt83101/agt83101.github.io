DYSBIOTA - web build

Upload everything in this folder to your web server, keeping the folder structure
(index.html, assets/, audio/, loading/, masks/). It can live at the site root or in any
subfolder: all paths are relative.

Notes
- Serve it over http(s); opening index.html straight from disk (file://) will not
  load the sprites because browsers block those requests.
- No server-side code, database or API keys are needed: it is all static files.
- Optional URL switches: ?quality=low (lighter background, no bloom),
  ?bloom=0 (bloom off), ?debug (debug overlay), ?seed=123 (replay a run), ?stage=3 (start at a stage). F8 opens the developer panel.

- Phones and tablets see a "Best played on desktop with a controller" message instead of the game.
  Add ?mobile=1 to the address to play with touch controls anyway.

Credits
- Music: the original DYSBIOTA soundtrack in audio/: six .mp3 tracks play as a playlist, and each
  boss has its own loop as .ogg, with an .mp3 copy for older Apple devices. Upload all of them.
- Sound: sound effects need a click or key press before the browser allows audio;
  a small "Click or press any key to enable sound" note shows until then. M toggles the music.
