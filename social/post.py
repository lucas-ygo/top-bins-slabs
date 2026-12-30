#!/usr/bin/env python3
"""Instagram posts for Top Bins Slabs.

  post.py due      write out/skip unless a post is due now
  post.py make     the intro post first, then a slab from data.json; write out/slide*.jpg, out/post.json
  post.py check    test IG_TOKEN without posting
  post.py publish  IMAGE_URL...   publish out/post.json with those public images

publish needs the IG_TOKEN environment variable. The token is never printed.
"""
import datetime, io, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "social" / "out"
ACE = "https://collectible-images.ams3.cdn.digitaloceanspaces.com/public/collectible"
SITE = "lucas-ygo.github.io/top-bins-slabs"
CODE_LINE = "Grading your own cards? Affiliate code LUCAS5 gives 5% off at ACE. I earn a commission."
TAGS = "#footballcards #acegrading #gradedcards #footballcardcollector #thehobby"
ACCOUNT = "topbinsslabs"          # the only account this may ever post to

def history():
    try: return json.loads((OUT / "posted.json").read_text())
    except FileNotFoundError: return []

# Players collectors chase hardest right now (market and grading reports, see social/README.md)
CHASED = {"Lamine Yamal": 60, "Lionel Messi": 60, "Cristiano Ronaldo": 55, "Erling Haaland": 50, "Jude Bellingham": 50,
          "Kylian Mbappe": 50, "Max Dowman": 45, "Estevao Willian": 40, "Estevao": 40, "Endrick": 35, "Lennart Karl": 35,
          "Rio Ngumoha": 35, "Bukayo Saka": 35, "Wayne Rooney": 35, "Cole Palmer": 35}

def score(it, popular):
    """Higher goes first: a chased player, then a low serial number, an autograph and a perfect grade."""
    cert, player, grade, x = it[0], it[1], it[5], it[10]
    version = (x[1] if x and len(x) > 1 else "") or ""
    s = max(CHASED.get(player, 0), popular.get(player, 0))
    m = re.search(r"(?:^|\s)\d*/(\d+)\b", version)
    if m:
        run = int(m.group(1))
        s += 50 if run == 1 else 40 if run <= 5 else 32 if run <= 10 else 22 if run <= 25 else 12 if run <= 50 else 5
    if re.search(r"auto", version, re.I): s += 25
    if re.search(r"patch|relic|jersey", version, re.I): s += 10
    if re.search(r"rookie", version, re.I): s += 10
    if grade == "10": s += 20
    if x and x[0] and all(v == "10" for v in x[0]): s += 10
    return s

def ace_label(it):
    """ACE's own artwork label, rather than the Colour Match or Standard one."""
    return len(it) > 10 and bool(it[10]) and len(it[10]) > 4 and it[10][4] == "Ace"

DETECTOR = None

def vertical(slab):
    """Is the card's artwork the right way up in the slab? Told by the faces on it: on a sideways card
    they only turn up once the picture is turned a quarter. No clear face counts as no. If the face
    finder itself cannot run, say yes: a sideways card is better than a missed post."""
    global DETECTOR
    try:
        import numpy as np
        from uniface import RetinaFace
        DETECTOR = DETECTOR or RetinaFace()
        card = np.array(slab.convert("RGB"))[slab.height // 5:, :, ::-1]       # under ACE's label, as BGR
        best = []
        for turns in (0, 1, 3):
            sure = 0
            for f in DETECTOR.detect(np.rot90(card, turns).copy()):
                (lx, ly), (rx, ry) = f.landmarks[0], f.landmarks[1]
                if abs(np.degrees(np.arctan2(ry - ly, rx - lx))) < 40: sure = max(sure, float(f.confidence))
            best.append(sure)
        return best[0] >= 0.7 and best[0] >= max(best[1:]) - 0.05
    except Exception as e:
        print(f"::warning::Could not check which way up the card is: {e}")
        return True

def pick(data, posted, now):
    """Slabs best first, never one already posted, nor a player from the last five days."""
    done = {p["cert"] for p in posted}
    recent = {p["player"] for p in posted[-15:]}
    ok = [i for i in data["items"] if i[5] == "10" and i[7] and ace_label(i)
          and i[0] not in done and i[1] not in recent]
    counts = {}
    for i in data["items"]: counts[i[1]] = counts.get(i[1], 0) + 1
    most = sorted(counts, key=counts.get, reverse=True)[:60]      # also popular: graded most often here
    popular = {p: 30 - n // 3 for n, p in enumerate(most)}
    new = lambda i: len(i) > 11 and i[11] > now - 7 * 86400
    return sorted(ok, key=lambda i: (score(i, popular) + (10 if new(i) else 0), i[0]), reverse=True), new

def tag_line(player=None, clubs=(), competition=None):
    """@ mentions, only for accounts listed in handles.json."""
    h = json.loads((ROOT / "social" / "handles.json").read_text())
    names = [h["ace"], h["players"].get(player)]
    if len(clubs) <= 2: names += [h["clubs"].get(c) for c in clubs]
    names.append(h["other"].get(competition))
    return " ".join("@" + n for n in names if n)

def photo(cert):
    from PIL import Image
    with urllib.request.urlopen(f"{ACE}/{cert}/{cert}_front.webp", timeout=30) as r:
        return Image.open(io.BytesIO(r.read())).convert("RGBA")   # the edges are see-through

def font(size, weight=900, width=75, italic=False):
    from PIL import ImageFont
    f = ImageFont.truetype(str(ROOT / "social" / "fonts" / ("Archivo-Italic.ttf" if italic else "Archivo.ttf")), size)
    f.set_variation_by_axes([weight, width])
    return f

CREAM, NAVY, BLUE, YELLOW, RED = "#f6f1e1", "#17244a", "#1746a2", "#ffcc1a", "#d8232a"
W, H = 1080, 1350      # the site's sticker album colours
DISCLOSE = "Affiliate code: I earn a commission"

def canvas():
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (W, H), CREAM)
    d = ImageDraw.Draw(im)
    for y in range(0, H, 18):
        for x in range(0, W, 18): d.ellipse((x, y, x + 3, y + 3), fill="#e4dfd0")
    d.rectangle((0, 0, W, 138), fill=BLUE)
    d.rectangle((0, 138, W, 150), fill=YELLOW)
    d.rectangle((0, 150, W, 158), fill=RED)
    title = font(84, italic=True)
    d.text((W / 2 + 5, 75), "TOP BINS SLABS", font=title, fill=RED, anchor="mm")
    d.text((W / 2, 70), "TOP BINS SLABS", font=title, fill=YELLOW, anchor="mm")
    return im, d

def centre(d, y, text, size, fill, maxw=W - 80, **kw):
    f = font(size, **kw)
    while d.textlength(text, font=f) > maxw and size > 20:
        size -= 2; f = font(size, **kw)
    d.text((W / 2, y), text, font=f, fill=fill, anchor="mm")

def footer(d):
    """The affiliate code, its disclosure and the site, on every picture."""
    d.rounded_rectangle((150, 1172, W - 150, 1250), 16, fill=RED)
    centre(d, 1198, "CODE LUCAS5: 5% OFF ACE GRADING", 40, YELLOW, maxw=740, weight=900, width=80)
    centre(d, 1231, DISCLOSE, 24, "#ffffff", weight=500, width=100)
    d.rectangle((0, 1262, W, H), fill=NAVY)
    centre(d, 1293, SITE, 36, YELLOW, weight=800, width=85)
    centre(d, 1329, "Unofficial fan archive. Not run or endorsed by ACE Grading.", 22, "#ffffff", weight=500, width=100)

def place(im, slab, height, cx, top, angle=0):
    from PIL import Image, ImageFilter
    slab = slab.resize((round(slab.width * height / slab.height), height), Image.LANCZOS)
    if angle: slab = slab.rotate(angle, Image.BICUBIC, expand=True)
    x0, y0 = cx - slab.width // 2, top
    edge = slab.getchannel("A")       # the slab's own outline, so the shadow and corners follow it
    shadow = Image.new("L", (W, H), 0)
    shadow.paste(edge.point(lambda a: a * 110 // 255), (x0 + 12, y0 + 16))
    im.paste(Image.new("RGB", (W, H), NAVY), (0, 0), shadow.filter(ImageFilter.GaussianBlur(14)))
    im.paste(slab, (x0, y0), slab)

def draw_post(slab, player, set_name, grade, version, is_new):
    im, d = canvas()
    centre(d, 196, "NEW IN THE GALLERY" if is_new else "FROM THE GALLERY", 44, RED)
    place(im, slab, 750, W // 2, 232)
    centre(d, 1031, player.upper(), 68, NAVY)
    label = "AUTHENTIC" if grade == "A" else f"ACE {grade}"
    centre(d, 1096, " · ".join(p for p in (label, set_name) if p), 34, NAVY, weight=700, width=85)
    if version: centre(d, 1138, version, 30, "#5d6480", weight=500, width=90)
    footer(d)
    return im

def draw_intro(slabs, count):
    """The first post: what this page is."""
    im, d = canvas()
    centre(d, 222, "THE FOOTBALL SLAB GALLERY", 66, NAVY)
    centre(d, 292, f"{count:,}+ football cards graded by ACE", 44, RED, weight=800, width=85)
    for slab, cx, top, angle in zip(slabs, (245, 835, 540), (395, 395, 345), (8, -8, 0)):
        place(im, slab, 640 if angle else 690, cx, top, angle)
    centre(d, 1090, "Search by player, club, set or cert", 46, NAVY, weight=800, width=85)
    centre(d, 1138, "New slabs posted here every day", 32, "#5d6480", weight=500, width=95)
    footer(d)
    return im

FIRST_FOUND = 189812      # earliest football cert found so far (also in app.js)

def stats(data):
    """The figures for the intro, worked out the same way as the gallery's progress bar."""
    items = data["items"]
    nxt = json.loads((ROOT / "scan.json").read_text())["next"]
    hi = max(i[0] for i in items)
    done = max(0, min(1, (hi - nxt) / (hi - FIRST_FOUND)))
    return {"slabs": len(items), "tens": sum(i[5] == "10" for i in items), "sets": len({i[2] for i in items}),
            "pc": round(done * 100), "checked": round(max(0, hi - nxt), -4), "left": round(max(0, nxt - FIRST_FOUND), -4)}

def words(n):
    return f"{n / 1e6:.1f} million" if n >= 1e6 else f"{n:,}"

def screen(im, name, top, height, cx=W // 2):
    """A screenshot of the site, framed like a phone."""
    from PIL import Image, ImageDraw
    shot = Image.open(ROOT / "social" / "intro" / f"{name}.jpg").convert("RGBA")
    shot = shot.resize((round(shot.width * height / shot.height), height), Image.LANCZOS)
    m = 12
    phone = Image.new("RGBA", (shot.width + 2 * m, height + 2 * m), (0, 0, 0, 0))
    ImageDraw.Draw(phone).rounded_rectangle((0, 0, phone.width - 1, phone.height - 1), 34, fill=NAVY)
    mask = Image.new("L", shot.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, shot.width - 1, height - 1), 24, fill=255)
    phone.paste(shot, (m, m), mask)
    im.paste(phone, (cx - phone.width // 2, top), phone)

def slide(title, lines, shot=None):
    im, d = canvas()
    centre(d, 220, title, 66, RED)
    y = 290
    for line in lines:
        centre(d, y, line, 36, NAVY, weight=600, width=90)
        y += 48
    names = [shot] if isinstance(shot, str) else list(shot or ())
    for n, name in enumerate(names):
        screen(im, name, y, 1130 - y, W * (2 * n + 1) // (2 * len(names)))
    footer(d)
    return im, d

def intro_slides(slabs, st):
    out = [draw_intro(slabs, st["slabs"] // 1000 * 1000)]
    out.append(slide("IT STARTED WITH YU-GI-OH!",
        ["I built a scanner to find ACE-graded Yu-Gi-Oh! cards", "and put them in a gallery.",
         "It kept seeing football slabs too."], "ygo-home")[0])
    out.append(slide("WHAT THE SCANNER DOES",
        ["It asks ACE about cert numbers, one at a time.", "Football card? It is added to the gallery,",
         "with ACE's photo of the slab."], "tb-grid")[0])
    out.append(slide("FOUND SO FAR",
        [f"{st['slabs']:,} football slabs from {st['sets']:,} sets", f"{st['tens']:,} of them are ACE 10",
         f"Earliest found: cert #{FIRST_FOUND}"], "tb-home")[0])
    im, d = slide("STILL TO LOOK AT", ["Cert numbers, roughly:"])
    d.rounded_rectangle((90, 420, W - 90, 520), 50, fill="#ffffff", outline=NAVY, width=5)
    d.rounded_rectangle((90, 420, 90 + max(100, (W - 180) * st["pc"] // 100), 520), 50, fill=BLUE)
    centre(d, 600, f"{st['pc']}% checked", 90, NAVY)
    centre(d, 720, f"About {words(st['checked'])} done", 52, BLUE, weight=800, width=85)
    centre(d, 800, f"About {words(st['left'])} older ones to go", 52, RED, weight=800, width=85)
    centre(d, 930, "The older certs should take a few more weeks.", 34, NAVY, weight=600, width=90)
    centre(d, 980, "That is an estimate. New certs are added as ACE issues them.", 34, NAVY, weight=600, width=90)
    out.append(im)
    out.append(slide("FOR SALE",
        ["Slabs listed on eBay UK, with the asking price", "or current bid when last checked.",
         "Filter by price, player, club or set."], "f-sale")[0])
    out.append(slide("SOLD",
        ["Sales matched to a slab by its cert number.", "Just started, and not every sale.",
         "More go up as we find them."], "f-sold")[0])
    out.append(slide("FIND ANY CARD",
        ["Filter by grade, subgrades, autographs,", "relics, serial numbers, 1 of 1s,",
         "competition and more."], "f-filters")[0])
    out.append(slide("CLUBS, PLAYERS, SETS",
        ["Browse by club or country, player or set,", "with stats for the whole gallery.",
         "Some clubs are worked out, so a few are wrong."], ("f-clubs", "f-players"))[0])
    out.append(slide("MAKE IT YOURS",
        ["Both sides and zoom. Save it, mark it owned, share it.", "Make an image to post.",
         "Missing a slab? Submit its cert number."], "tb-slab")[0])
    return out

def intro_caption(st):
    return "\n".join([
        "Welcome to Top Bins Slabs, an unofficial fan gallery of ACE-graded football cards.", "",
        "It started with Yu-Gi-Oh!. I built a scanner that finds ACE-graded Yu-Gi-Oh! cards for a gallery, "
        "and it kept seeing football slabs too. They deserved their own home.", "",
        "The scanner asks ACE about cert numbers one at a time. When it is a football card, it goes into the "
        "gallery with ACE's photo, grade and set.", "",
        f"Found so far: {st['slabs']:,} slabs from {st['sets']:,} sets, {st['tens']:,} of them ACE 10. "
        f"The earliest football cert found is #{FIRST_FOUND}.", "",
        f"Still to look at: about {words(st['left'])} older cert numbers. About {st['pc']}% of the range is done. "
        "The rest should take a few more weeks (an estimate).", "",
        "On the site: for sale and sold prices from eBay UK, clubs, players, sets and stats, filters for autographs, "
        "serial numbers and subgrades, save and mark slabs you own, and make your own images.", "",
        "Swipe for a look, then search for your player (link in bio). Missing your slab? Submit the cert on the site.", "",
        CODE_LINE, "Not run or endorsed by ACE Grading.", "",
        tag_line(), "", TAGS])

def draw_story(post_picture):
    """1080x1920 for the story: the day's post, framed. A story cannot carry a link or reshare the post."""
    from PIL import Image
    story = Image.new("RGB", (1080, 1920), BLUE)
    d = __import__("PIL.ImageDraw", fromlist=["Draw"]).Draw(story)
    centre(d, 170, "NEW POST", 110, YELLOW, italic=True)
    d.rectangle((0, 270, 1080, 282), fill=YELLOW)
    d.rectangle((0, 282, 1080, 290), fill=RED)
    small = post_picture.resize((1000, 1250), Image.LANCZOS)
    story.paste(small, (40, 360))
    centre(d, 1700, "See it on our profile", 56, "#ffffff", weight=800, width=85)
    centre(d, 1765, "Gallery link in bio", 40, YELLOW, weight=600, width=90)
    return story

STEP, FIRST_MILESTONE = 5000, 15000

def found_order(data):
    """Slabs in the order the gallery got them (the first load has no date, so it goes by cert)."""
    return sorted(data["items"], key=lambda i: (i[11] if len(i) > 11 else 0, i[0]))

def milestone_due(data, posted):
    n = len(data["items"]) // STEP * STEP
    return n if n >= FIRST_MILESTONE and n not in {p.get("milestone") for p in posted} else None

def draw_milestone(n, main, others, player, set_name):
    """The nth slab in the middle, the ones found just before and after it either side."""
    im, d = canvas()
    centre(d, 225, f"{n:,} SLABS FOUND", 84, RED, italic=True)
    centre(d, 300, f"Number {n:,}, with the ones found around it", 36, NAVY, weight=700, width=85)
    spots = [(205, 500, 440, 9), (875, 500, 440, -9), (300, 440, 560, 5), (780, 440, 560, -5)]
    for slab, (cx, top, height, angle) in zip(others, spots):
        place(im, slab, height, cx, top, angle)
    place(im, main, 690, W // 2, 350)
    centre(d, 1085, player.upper(), 60, NAVY)
    centre(d, 1137, set_name, 32, NAVY, weight=600, width=85)
    footer(d)
    return im

def make_milestone(data, n):
    order = found_order(data)
    at = next(k for k in range(n - 1, -1, -1) if order[k][7])
    main = order[at]
    near = [at + step for step in sorted(range(-60, 61), key=abs)
            if step and 0 <= at + step < len(order) and order[at + step][7] and ace_label(order[at + step])]
    slabs, others = photo(main[0]), []
    for k in near:
        try: slab = photo(order[k][0])
        except OSError as e: print(f"cert {order[k][0]}: no photo ({e})"); continue
        if vertical(slab): others.append(slab)
        if len(others) == 4: break
    cert, player, si, number, _, grade = main[:6]
    set_name, competition = data["sets"][si][0], data["sets"][si][3]
    label = "Authentic" if grade == "A" else f"ACE {grade}"
    text = "\n".join([f"{n:,} football slabs found!", "",
        f"Number {n:,}: {player}, {label}", set_name + (f" #{number}" if number else ""), "",
        "Shown with a few found just before and after it. Search them all on Top Bins Slabs (link in bio).", "",
        CODE_LINE, "Unofficial fan archive, not run or endorsed by ACE Grading.", "",
        tag_line(player, main[8], competition), "", TAGS])
    save([draw_milestone(n, slabs, others, player, set_name)],
         {"cert": cert, "player": player, "milestone": n, "caption": text,
          "tags": [t.lstrip("@") for t in tag_line(player, main[8], competition).split()]})

def caption(player, set_name, number, grade, version, is_new, tags):
    label = "Authentic" if grade == "A" else f"ACE {grade}"
    lines = [f"{'New in the gallery' if is_new else 'From the gallery'}: {player}, {label}",
             set_name + (f" #{number}" if number else "")]
    if version: lines.append(version)
    lines += ["", "Search the gallery on Top Bins Slabs (link in bio).", "",
              CODE_LINE,
              "Unofficial fan archive, not run or endorsed by ACE Grading.", "",
              tags, "", TAGS]
    return "\n".join(lines)

def save(pictures, post):
    for old in OUT.glob("slide*.jpg"): old.unlink()
    for n, picture in enumerate(pictures, 1):
        picture.save(OUT / f"slide{n}.jpg", quality=92)
    post["slides"] = len(pictures)
    (OUT / "story.jpg").unlink(missing_ok=True)
    if len(pictures) == 1: draw_story(pictures[0]).save(OUT / "story.jpg", quality=92)
    (OUT / "post.json").write_text(json.dumps(post, ensure_ascii=False, indent=1))
    print(post["caption"])

def make_intro(data):
    slabs, players = [], set()
    for it in pick(data, [], time.time())[0]:     # three of the rarest, one per player
        if it[1] in players: continue
        try: slab = photo(it[0])
        except OSError as e: print(f"cert {it[0]}: no photo ({e})"); continue
        if vertical(slab): slabs.append(slab); players.add(it[1])
        if len(slabs) == 3: break
    st = stats(data)
    save(intro_slides(slabs, st), {"cert": 0, "player": "intro", "caption": intro_caption(st)})

SLOTS = ((12, 0), (16, 30), (21, 0))      # UK time

def slot(now):
    """The posting time that is open at `now` (from 8 minutes before it to 3 hours after), or None."""
    uk = datetime.datetime.fromtimestamp(now, ZoneInfo("Europe/London"))
    for day in (uk.date(), uk.date() - datetime.timedelta(1)):
        for h, m in SLOTS:
            t = datetime.datetime(day.year, day.month, day.day, h, m, tzinfo=uk.tzinfo).timestamp()
            if t - 8 * 60 <= now <= t + 3 * 3600: return t

def last_on_instagram():
    """When the newest post on the account went up, so a lost history file cannot cause a repeat."""
    token = os.environ["IG_TOKEN"].strip()
    media = api(f"{account(token)}/media", token, {"fields": "timestamp", "limit": 1})["data"]
    return datetime.datetime.strptime(media[0]["timestamp"], "%Y-%m-%dT%H:%M:%S%z").timestamp() if media else 0

def announced(n):
    """Is the post for the nth slab already on the account?"""
    token = os.environ["IG_TOKEN"].strip()
    media = api(f"{account(token)}/media", token, {"fields": "caption", "limit": 25})["data"]
    return any(m.get("caption", "").startswith(f"{n:,} football slabs found") for m in media)

def due(now=None):
    """Writes out/skip unless a posting time is open and nothing has gone up for it yet. The timer runs
    every 15 minutes (GitHub drops and delays runs), so this is what keeps it to three posts a day."""
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "skip").unlink(missing_ok=True)
    if os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch" and os.environ.get("IF_DUE") != "true":
        return print("Run by hand: posting")
    now = now or time.time()
    n = milestone_due(json.loads((ROOT / "data.json").read_text()), history())
    if (n and 7 <= datetime.datetime.fromtimestamp(now, ZoneInfo("Europe/London")).hour < 23      # not overnight
            and not (os.environ.get("IG_TOKEN") and announced(n))):
        return print(f"{n:,} slabs passed: posting it now")      # a milestone does not wait for a posting time
    t = slot(now)
    done = lambda at: at >= t - 3600      # a post up to an hour early, by hand, counts for this time
    if t and not done(max((p.get("at", 0) for p in history()), default=0)):
        if not os.environ.get("IG_TOKEN") or not done(last_on_instagram()): return print("A post is due")
    (OUT / "skip").touch()
    print("Nothing due")

def make():
    data = json.loads((ROOT / "data.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    posted = history()
    if not posted: return make_intro(data)
    n = milestone_due(data, posted)
    if n:
        try: return make_milestone(data, n)
        except OSError as e:
            if not slot(time.time()): sys.exit(f"Milestone {n} photo not available ({e})")
            print(f"Milestone {n} photo not available ({e}); normal post instead")
    ranked, new = pick(data, posted, time.time())
    for it in ranked[:60]:            # skip sideways cards, and the few with no photo on ACE
        try: slab = photo(it[0])
        except OSError as e: print(f"cert {it[0]}: no photo ({e})"); continue
        if vertical(slab): break
        print(f"cert {it[0]}: sideways or no clear face, trying the next")
    else: sys.exit("No slab with a photo to post")
    cert, player, si, number, _, grade = it[:6]
    set_name, competition = data["sets"][si][0], data["sets"][si][3]
    is_new = new(it)
    tags = tag_line(player, [c for c in it[8]], competition)
    version = (it[10][1] if it[10] and len(it[10]) > 1 else "") or ""
    save([draw_post(slab, player, set_name, grade, version, is_new)],
         {"cert": cert, "player": player, "caption": caption(player, set_name, number, grade, version, is_new, tags),
          "tags": [t.lstrip("@") for t in tags.split()]})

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

def music():
    """Can this key search Instagram's licensed music (needed for songs on Reels)? Posts nothing."""
    token = os.environ["IG_TOKEN"].strip()
    uid = account(token)
    for song in ("Song 2 Blur", "Club Foot Kasabian", "Waka Waka", ""):
        try:
            r = api("ig_audio", token, {"audio_type": "music", "user_id": uid, **({"search_query": song} if song else {})})
            found = r.get("data", r.get("audio", []))
            print(f"Music {song or '(trending)'}: {len(found)} found. {json.dumps(found[:3])[:600]}")
        except SystemExit as e:
            print(f"Music {song or '(trending)'}: {e}")

# where each tag sits on the picture (across, down): player and club on the card, the rest near it
SPOTS = [(0.50, 0.28), (0.50, 0.66), (0.36, 0.52), (0.64, 0.52), (0.50, 0.44)]

def photo_tags(names):
    return json.dumps([{"username": n, "x": x, "y": y} for n, (x, y) in zip(names, SPOTS)])

def with_tags(make_container, params, names):
    """Tag the picture itself. Instagram refuses the lot if one account cannot be tagged, so fall
    back to ACE alone, then to no tags, rather than miss the post."""
    for some in (names, names[:1]):
        if not some: break
        try:
            box = make_container({**params, "user_tags": photo_tags(some)})
            print("Photo tags: " + " ".join("@" + n for n in some))
            return box
        except SystemExit as e:
            print(f"::warning::Could not tag {' '.join(some)}: {e}")
    print("::warning::Posting without photo tags")
    return make_container(params)

def api(path, token, params=None, post=False):
    q = urllib.parse.urlencode({**(params or {}), "access_token": token})
    req = urllib.request.Request(f"{host(token)}/{path}", data=q.encode()) if post else f"{host(token)}/{path}?{q}"
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f"Instagram said no ({e.code}) on {path}: {e.read().decode()[:500].replace(token, '***')}")

def publish(*image_urls):
    """The pictures for the post, then (if there is one) the story picture."""
    token = os.environ["IG_TOKEN"].strip()
    post = json.loads((OUT / "post.json").read_text())
    uid = account(token)
    print("Posting to @" + ACCOUNT)
    story_url = image_urls[post["slides"]] if len(image_urls) == post["slides"] + 1 else None
    image_urls = image_urls[:post["slides"]]
    if len(image_urls) != post["slides"]: sys.exit("Wrong number of pictures")
    def container(params):
        box = api(f"{uid}/media", token, params, post=True)["id"]
        for _ in range(30):
            status = api(box, token, {"fields": "status_code"})["status_code"]
            if status == "FINISHED": return box
            if status in ("ERROR", "EXPIRED"): sys.exit(f"Instagram could not process the image ({status})")
            time.sleep(5)
        sys.exit("Instagram was still processing the image after 150 seconds")
    if len(image_urls) == 1:
        box = with_tags(container, {"image_url": image_urls[0], "caption": post["caption"]}, post.get("tags", []))
    else:       # a swipeable carousel
        parts = [container({"image_url": u, "is_carousel_item": "true"}) for u in image_urls]
        box = container({"media_type": "CAROUSEL", "children": ",".join(parts), "caption": post["caption"]})
    media = api(f"{uid}/media_publish", token, {"creation_id": box}, post=True)["id"]
    try: print("Instagram shows: " + json.dumps(api(media, token, {"fields": "permalink,user_tags"})))
    except SystemExit as e: print(f"Could not read the tags back: {e}")
    posted = history() + [{"cert": post["cert"], "player": post["player"],
                           "date": datetime.date.today().isoformat(), "at": int(time.time()),
                           **({"milestone": post["milestone"]} if "milestone" in post else {})}]
    (OUT / "posted.json").write_text(json.dumps(posted, ensure_ascii=False, indent=1))
    print("Posted cert", post["cert"])
    if story_url:      # the post is already up: a story problem must not fail the run
        try:
            params = {"media_type": "STORIES", "image_url": story_url}
            box = with_tags(container, params, post.get("tags", []))
            api(f"{uid}/media_publish", token, {"creation_id": box}, post=True)
            print("Added to the story")
        except SystemExit as e:
            print(f"::warning::Posted, but not added to the story: {e}")

def refresh():
    """Extends the 60 day token. A failure here fails the run, so GitHub emails the owner."""
    token = os.environ["IG_TOKEN"].strip()
    if token.startswith("EAA"): return print("Facebook type token: nothing to refresh")
    r = api("refresh_access_token", token, {"grant_type": "ig_refresh_token"})
    print(f"Token valid for {r['expires_in'] // 86400} more days")
    if r["access_token"] != token:
        print("::warning::Instagram returned a new token. Replace the IG_TOKEN secret within 60 days of first making it.")

if __name__ == "__main__":
    {"due": due, "make": make, "check": check, "music": music, "publish": publish, "refresh": refresh}[sys.argv[1]](*sys.argv[2:])
