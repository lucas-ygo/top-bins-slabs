# Instagram posts

The first post is an intro. After that `post.py` picks one slab (a rare recent find, never the same cert twice) and draws a 1080x1350 post.
`.github/workflows/instagram.yml` runs it at 08:17, 12:37 and 17:37 UTC.
Every picture and caption carries affiliate code LUCAS5 with its disclosure.

It only previews until both of these exist in the repository's Actions settings:

- secret `IG_TOKEN`: access token for the Instagram account (Instagram API with Instagram login,
  permissions `instagram_business_basic` and `instagram_business_content_publish`)
- variable `IG_LIVE` set to `1`

To stop posting, change `IG_LIVE` to anything else. The token lasts 60 days; each run asks Instagram
to extend it, and a failed run means GitHub emails the owner.
What has been posted is in `posted.json` on the `social-posts` branch.
