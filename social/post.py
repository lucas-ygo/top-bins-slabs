#!/usr/bin/env python3
"""One Instagram post a day for Top Bins Slabs.

  post.py make     pick a slab from data.json, write out/post.jpg, out/post.json
  post.py check    test IG_TOKEN without posting
  post.py publish  IMAGE_URL   publish out/post.json with that public image

publish needs the IG_TOKEN environment variable. The token is never printed.
"""
import datetime, io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "social" / "out"
ACE = "https://collectible-images.ams3.cdn.digitaloceanspaces.com/public/collectible"
SITE = "lucas-ygo.github.io/top-bins-slabs"
ACCOUNT = "topbinsslabs"          # the only account this may ever post to

def history():
    try: return json.loads((OUT / "posted.json").read_text())
    except FileNotFoundError: return []

def score(it):
    cert, grade, x = it[0], it[5], it[10]
    version = (x[1] if x and len(x) > 1 else "") or ""
    s = 0
    m = re.search(r"(?:^|\s)\d*/(\d+)\b", version)
    if m:
        run = int(m.group(1))
        s += 60 if run == 1 else 40 if run <= 10 else 25 if run <= 50 else 10
    if re.search(r"auto", version, re.I): s += 30
    if re.search(r"patch|relic|jersey", version, re.I): s += 15
    if x and x[0] and all(v == "10" for v in x[0]): s += 20
    s += {"10": 20, "9": 5}.get(grade, 0)
    return (s, cert)

def pick(data, posted, now):
    done = {p["cert"] for p in posted}
    recent = {p["player"] for p in posted[-14:]}
    ok = [i for i in data["items"] if i[7] and i[0] not in done and i[1] not in recent]
    fresh = [i for i in ok if len(i) > 11 and i[11] > now - 7 * 86400]
    # "new in the gallery" only when there is a real choice of recent finds
    if len(fresh) >= 5: return sorted(fresh, key=score, reverse=True), True
    return sorted(ok, key=score, reverse=True), False

def photo(cert):
    from PIL import Image
    with urllib.request.urlopen(f"{ACE}/{cert}/{cert}_front.webp", timeout=30) as r:
        return Image.open(io.BytesIO(r.read())).convert("RGBA")   # the edges are see-through

def font(size, weight=900, width=75, italic=False):
    from PIL import ImageFont
    f = ImageFont.truetype(str(ROOT / "social" / "fonts" / ("Archivo-Italic.ttf" if italic else "Archivo.ttf")), size)
    f.set_variation_by_axes([weight, width])
    return f

def draw_post(slab, player, set_name, grade, version, is_new):
    """1080x1350 in the site's sticker album colours."""
    from PIL import Image, ImageDraw, ImageFilter
    W, H = 1080, 1350
    cream, navy, blue, yellow, red = "#f6f1e1", "#17244a", "#1746a2", "#ffcc1a", "#d8232a"
    im = Image.new("RGB", (W, H), cream)
    d = ImageDraw.Draw(im)
    for y in range(0, H, 18):
        for x in range(0, W, 18): d.ellipse((x, y, x + 3, y + 3), fill="#e4dfd0")

    def fit(text, size, maxw, **kw):
        f = font(size, **kw)
        while d.textlength(text, font=f) > maxw and size > 20:
            size -= 2; f = font(size, **kw)
        return f
    def centre(y, text, size, fill, maxw=W - 80, **kw):
        d.text((W / 2, y), text, font=fit(text, size, maxw, **kw), fill=fill, anchor="mm")

    d.rectangle((0, 0, W, 138), fill=blue)
    d.rectangle((0, 138, W, 150), fill=yellow)
    d.rectangle((0, 150, W, 158), fill=red)
    title = font(84, italic=True)
    d.text((W / 2 + 5, 75), "TOP BINS SLABS", font=title, fill=red, anchor="mm")
    d.text((W / 2, 70), "TOP BINS SLABS", font=title, fill=yellow, anchor="mm")

    centre(204, "NEW IN THE GALLERY" if is_new else "FROM THE GALLERY", 46, red)

    sh = 800
    sw = round(slab.width * sh / slab.height)
    slab = slab.resize((sw, sh), Image.LANCZOS)
    x0, y0 = (W - sw) // 2, 250
    edge = slab.getchannel("A")       # the slab's own outline, so the shadow and corners follow it
    shadow = Image.new("L", (W, H), 0)
    shadow.paste(edge.point(lambda a: a * 110 // 255), (x0 + 12, y0 + 16))
    im.paste(Image.new("RGB", (W, H), navy), (0, 0), shadow.filter(ImageFilter.GaussianBlur(14)))
    im.paste(slab, (x0, y0), slab)

    centre(1095, player.upper(), 76, navy)
    label = "AUTHENTIC" if grade == "A" else f"ACE {grade}"
    centre(1152, " · ".join(p for p in (label, set_name) if p), 34, navy, weight=700, width=85)
    if version: centre(1193, version, 30, "#5d6480", weight=500, width=90)

    d.rectangle((0, 1232, W, H), fill=navy)
    centre(1274, SITE, 40, yellow, weight=800, width=85)
    centre(1320, "Unofficial fan archive. Not run or endorsed by ACE Grading.", 24, "#ffffff", weight=500, width=100)
    return im

def caption(player, set_name, number, grade, version, is_new):
    label = "Authentic" if grade == "A" else f"ACE {grade}"
    lines = [f"{'New in the gallery' if is_new else 'From the gallery'}: {player}, {label}",
             set_name + (f" #{number}" if number else "")]
    if version: lines.append(version)
    lines += ["", "Search the gallery on Top Bins Slabs (link in bio).", "",
              "Grading your own cards? Affiliate code LUCAS5 gives 5% off at ACE. I earn a commission.",
              "Unofficial fan archive, not run or endorsed by ACE Grading.", "",
              "#footballcards #acegrading #gradedcards #footballcardcollector #thehobby"]
    return "\n".join(lines)

def make():
    data = json.loads((ROOT / "data.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    ranked, is_new = pick(data, history(), time.time())
    for it in ranked[:20]:            # a few have no photo on ACE; try the next one
        try: slab = photo(it[0]); break
        except OSError as e: print(f"cert {it[0]}: no photo ({e})")
    else: sys.exit("No slab with a photo to post")
    cert, player, si, number, _, grade = it[:6]
    set_name = data["sets"][si][0]
    version = (it[10][1] if it[10] and len(it[10]) > 1 else "") or ""
    draw_post(slab, player, set_name, grade, version, is_new).save(OUT / "post.jpg", quality=92)
    post = {"cert": cert, "player": player, "caption": caption(player, set_name, number, grade, version, is_new)}
    (OUT / "post.json").write_text(json.dumps(post, ensure_ascii=False, indent=1))
    print(post["caption"])

def host(token):
    """Meta hands out two kinds of token; each has its own address."""
    return "https://graph.facebook.com" if token.startswith("EAA") else "https://graph.instagram.com"

def account(token):
    """The id of the Top Bins account. Stops if the token is for any other account."""
    if token.startswith("EAA"):
        try:     # Meta's newer "unified login" lists the accounts it was given here
            found = api("me/assigned_instagram_accounts", token, {"fields": "id,username"})["data"]
        except SystemExit:
            found = []
        if not found:          # older style: accounts hang off Facebook Pages
            pages = api("me/accounts", token, {"fields": "instagram_business_account{id,username}", "limit": 100})
            found = [p["instagram_business_account"] for p in pages["data"] if "instagram_business_account" in p]
    else:
        me = api("me", token, {"fields": "user_id,username"})
        found = [{"id": me["user_id"], "username": me["username"]}]
    for a in found:
        if a["username"].lower() == ACCOUNT: return a["id"]
    sys.exit(f"This token is not for @{ACCOUNT}. It can see: {', '.join(a['username'] for a in found) or 'no Instagram account'}")

def check():
    """Proves the token works, without posting anything."""
    token = os.environ["IG_TOKEN"].strip()
    account(token)
    print(f"Token OK for @{ACCOUNT} ({'Facebook' if token.startswith('EAA') else 'Instagram'} type)")
    if not token.startswith("EAA"): return print("Expiry: normally 60 days (Instagram does not report it for a new token)")
    try:
        end = api("debug_token", token, {"input_token": token})["data"].get("expires_at")
        print("Expiry: " + ("never" if end == 0 else str(datetime.datetime.fromtimestamp(end, datetime.timezone.utc)) if end else "not reported"))
    except SystemExit as e:
        print(f"Expiry could not be read: {e}")

def api(path, token, params=None, post=False):
    q = urllib.parse.urlencode({**(params or {}), "access_token": token})
    req = urllib.request.Request(f"{host(token)}/{path}", data=q.encode()) if post else f"{host(token)}/{path}?{q}"
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Instagram said no ({e.code}) on {path}: {e.read().decode()[:500].replace(token, '***')}")

def publish(image_url):
    token = os.environ["IG_TOKEN"].strip()
    post = json.loads((OUT / "post.json").read_text())
    uid = account(token)
    print("Posting to @" + ACCOUNT)
    box = api(f"{uid}/media", token, {"image_url": image_url, "caption": post["caption"]}, post=True)["id"]
    for _ in range(30):
        status = api(box, token, {"fields": "status_code"})["status_code"]
        if status == "FINISHED": break
        if status in ("ERROR", "EXPIRED"): sys.exit(f"Instagram could not process the image ({status})")
        time.sleep(5)
    else: sys.exit("Instagram was still processing the image after 150 seconds")
    api(f"{uid}/media_publish", token, {"creation_id": box}, post=True)
    posted = history() + [{"cert": post["cert"], "player": post["player"],
                           "date": datetime.date.today().isoformat()}]
    (OUT / "posted.json").write_text(json.dumps(posted, ensure_ascii=False, indent=1))
    print("Posted cert", post["cert"])

def refresh():
    """Extends the 60 day token. A failure here fails the run, so GitHub emails the owner."""
    token = os.environ["IG_TOKEN"].strip()
    if token.startswith("EAA"): return print("Facebook type token: nothing to refresh")
    r = api("refresh_access_token", token, {"grant_type": "ig_refresh_token"})
    print(f"Token valid for {r['expires_in'] // 86400} more days")
    if r["access_token"] != token:
        print("::warning::Instagram returned a new token. Replace the IG_TOKEN secret within 60 days of first making it.")

if __name__ == "__main__":
    {"make": make, "check": check, "publish": publish, "refresh": refresh}[sys.argv[1]](*sys.argv[2:])
