"""Writes club/<slug>/index.html, a small page per club so a shared link gets its own title and photo
in WhatsApp and the like, then opens the gallery filtered to that club. Usage: python3 clubpages.py"""
import json, re, os, html, shutil, unicodedata

SITE = "https://lucas-ygo.github.io/top-bins-slabs/"
MIN_SLABS = 10

def slug(s):
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s.replace("'", "")).strip("-")

def grade(g):
    return 0 if g == "A" else float(g.split()[0]) - (0.5 if " " in g else 0)

clubs = {}
for it in json.load(open("data.json", encoding="utf-8"))["items"]:
    for c in it[8]:
        clubs.setdefault(c, []).append(it)
shutil.rmtree("club", ignore_errors=True)
for name, items in clubs.items():
    if len(items) < MIN_SLABS:
        continue
    s, n = slug(name), len(items)
    tens = sum(i[5] == "10" for i in items)
    best = max((i for i in items if i[7]), key=lambda i: (grade(i[5]), i[0]), default=None)
    title = html.escape(f"{name} graded cards · Top Bins Slabs")
    desc = html.escape(f"{n:,} {name} slabs graded by ACE, {tens:,} at ACE 10. Unofficial fan archive. ACE affiliate code LUCAS5: 5% off grading.")
    img = f'<meta property="og:image" content="https://collectible-images.ams3.cdn.digitaloceanspaces.com/public/collectible/{best[0]}/{best[0]}_front.webp">' if best else ""
    os.makedirs(f"club/{s}")
    open(f"club/{s}/index.html", "w", encoding="utf-8").write(f"""<!DOCTYPE html>
<html lang="en-GB"><head><meta charset="utf-8"><title>{title}</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="{desc}">
<meta property="og:type" content="website"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}">{img}
<meta property="og:url" content="{SITE}club/{s}/">
<script>location.replace("../../#club-{s}")</script></head>
<body><p><a href="../../#club-{s}">See {html.escape(name)} slabs</a></p></body></html>
""")
print(len(os.listdir("club")), "club pages")
