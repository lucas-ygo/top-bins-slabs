# Top Bins Slabs (unofficial)

A static fan archive of football cards graded by ACE Grading. Not run or endorsed by ACE.

- `index.html`, `style.css`, `app.js`: the site. No build step, no tracking.
- `account.js`: optional Google sign-in (Firebase) that syncs saved slabs, owned slabs and the look. The Firestore rules it needs are in `firestore.rules.txt`.
- `data.json`: made by `build.py` from the scanner's CSV export.
- `get_details.py`: reads subgrades and versions from ACE cert pages into `details.jsonl`. ACE limits how fast pages can be read, so run it slowly.
- `clubs.py`, `clubs.json`: likely club by player and season, from public Fantasy Premier League data.
- `thumbs/<cert>.webp`: small front photos, 400 px wide. The large photo in the slab view loads from ACE's image server.

To refresh: `python3 get_thumbs.py export.csv thumbs`, then `python3 build.py export.csv thumbs`.

- `listings.json` (live eBay UK listings) and `lastlisted.json` (the last asking price seen for each slab): made by `for_sale.py`.

- `sales.json` (eBay UK sales): rows collected by `sold_collect.js`, matched by `sold.py`.

Gaps: only some sales, subgrades and versions for only some slabs. Club is worked out, not given by ACE.

Live site: https://lucas-ygo.github.io/top-bins-slabs/
