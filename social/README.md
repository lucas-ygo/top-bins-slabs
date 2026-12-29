# Instagram posts

The first post is an intro. After that `post.py` picks one slab (a rare recent find, never the same cert twice) and draws a 1080x1350 post.
`.github/workflows/instagram.yml` runs it around 12:00, 16:30 and 21:00 UK time.
Every picture and caption carries affiliate code LUCAS5 with its disclosure.

It only previews until both of these exist in the repository's Actions settings:

- secret `IG_TOKEN`: access token for the Instagram account (Instagram API with Instagram login,
  permissions `instagram_business_basic` and `instagram_business_content_publish`)
- variable `IG_LIVE` set to `1`

To stop posting, change `IG_LIVE` to anything else. The token lasts 60 days; each run asks Instagram
to extend it, and a failed run means GitHub emails the owner.
What has been posted is in `posted.json` on the `social-posts` branch.

## One-off posts

Put `slide1.jpg`... and `post.json` in `social/custom/<name>/`, then run the workflow with `custom` set to `<name>`.

## Which slabs go first

ACE 10s only. A chased player, then a low serial number, autograph, patch or rookie card and four perfect subgrades,
with a small lift for new finds. No player twice in five days. Sources for the list of chased players:
[Yahoo Sports on the 2026 World Cup card market](https://sports.yahoo.com/articles/world-cup-soccer-card-frenzy-194903333.html),
[SI on the most graded soccer players](https://www.si.com/collectibles/psa-grading-report-top-10-graded-athletes-each-sport-july).

## Tags

`handles.json` holds the only accounts ever tagged. `handles.py` can add more from Wikidata.
