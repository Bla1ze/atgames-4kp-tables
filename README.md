# Legends 4KP Table List

An unofficial list of the pinball tables and packs released for the AtGames Legends 4KP. Not affiliated with AtGames.

**Live page:** https://bla1ze.github.io/atgames-4kp-tables/

## What's on the page

- **Packs:** each card shows how many tables are in the pack. Click it to see them.
- **Single tables:** every table released on its own, with editions listed separately.
- **Search:** matches table and pack names, including the tables inside packs.
- **Removed tables:** kept on the list and marked "No longer available (Removed Due To Licensing)".

Tables built into a cabinet may be missing.

## How it updates

A GitHub Actions job runs daily at 13:17 UTC. It reads AtGames' package feed, rebuilds `index.html`, updates the "Last checked" date and publishes with GitHub Pages. To run it by hand, open the **Actions** tab, choose **Update table list**, then **Run workflow**.

A pack that is missing from `packs.json` is looked up on atgames.us. Its tables are added only when the description has a clear list that matches the table count it states. Otherwise the pack shows "Tables not listed yet" and the run logs a warning.

## Editing by hand

- **Pack contents:** add or correct the entry in `packs.json`. The key is the pack name as the page shows it.
- **Removed tables:** a table the feed drops disappears from the list. To keep it listed as removed, add its name to `REMOVED` in `build.py`.
- **Upcoming tables:** mark them with ` (upcoming)` in `packs.json`. The label comes off once the feed lists a table with the same name.
- **Design:** edit `TEMPLATE` in `build.py`, not `index.html`, which is overwritten on each build.

## Building locally

Needs Python 3.9 or later, with no other packages.

```sh
python3 build.py
```

Commit `index.html`, plus `packs.json` if it changed.

## Files

| File | Purpose |
| --- | --- |
| `build.py` | Builds the page |
| `index.html` | The published page (generated) |
| `packs.json` | Tables in each pack |
| `og.html`, `og.png` | Source and image for link previews. The image is a 1200×630 screenshot of `og.html` |
| `.github/workflows/update.yml` | The daily job |
