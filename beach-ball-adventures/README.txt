Beachball Simulator - standalone web build
==========================================
Serve this folder with any static web server, for example:
    npx serve .            (Node)
    python -m http.server  (Python 3)
then open the printed address. Opening index.html directly from disk (file://) will not work,
because browsers block ES modules there.

GitHub Pages: upload these files to your Pages branch or folder. All paths are relative, so it
also works from a repository subdirectory. No npm install is needed.

Controls: WASD + mouse, Space = bounce (press just before landing), Shift = brake,
R = reset, H = hint, Esc = pause, F3 = diagnostics. An Xbox controller is supported.

All 18 worlds are open from the start: pick any one on the title screen. Each has 10 golden orbs.
  1. Sundew Valley
  2. Kingdom of the Pharaohs
  3. Snowy Mountains
  4. City Mayhem
  5. Canyon Country
  6. Tropical Paradise
  7. Volcanic Valley
  8. Australian Outback
  9. Redwood Kingdom
 10. Mountains of the Mist
 11. Mediterranean Escape
 12. Medieval Kingdom
 13. Lost Civilisation
 14. Carnival Chaos
 15. Honey, I Shrunk the Ball
 16. Alien Frontier (low gravity)
 17. Kingdom in the Clouds
 18. Lunar Lunacy (very low gravity)
Best times are saved in the browser. Add ?level=7 to the URL to jump straight to a world.
