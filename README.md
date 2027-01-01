# Legends 4KP Table List

Unofficial list of pinball releases for the AtGames Legends 4KP.

Rebuild with `python3 build.py`, then commit `index.html` and `packs.json`.

Live page: https://bla1ze.github.io/atgames-4kp-tables/

A GitHub Actions job rebuilds the page daily, so "Last checked" stays current. Tables the feed drops disappear from the list; to keep one listed as removed, add it to `REMOVED` in `build.py`.

Pack contents live in `packs.json`. A pack missing from it is looked up on atgames.us and added only if the description has a clear table list; otherwise the run shows a warning and the pack needs adding by hand.
