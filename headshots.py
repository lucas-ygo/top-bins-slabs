"""Turns the freely licensed photos in <raw folder> (fetch_heads.py) into round headshots: heads/<slug>.webp,
heads.json {player: [slug, author, licence, licence link, source page]} and credits.html.
Where we have a face cut from the player's own cards (faces.json) the photo's face must match it; otherwise the
photo must show exactly one clear face. Usage: python3 headshots.py heads_raw"""
import collections, html, json, os, re, sys, unicodedata
import cv2, numpy as np
from uniface import RetinaFace, ArcFace

SAME, DIFFERENT = 0.28, 0.12  # cosine similarity: surely the same person / surely not
raw = sys.argv[1]
DROP = {"Patrick Dorgu", "Ivan Helguera"}  # too blurry to use: the card cut shows instead
info = json.load(open(f"{raw}/raw.json", encoding="utf-8"))
cards = json.load(open("faces.json", encoding="utf-8"))
detector, embedder = RetinaFace(), ArcFace()

def slug(s):
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s.replace("'", "")).strip("-")

def faces(img):
    """(box, similarity embedding) for each clear face, biggest first."""
    out = [(f.bbox, embedder.get_normalized_embedding(img, f.landmarks).ravel()) for f in detector.detect(img) if f.confidence > .6]
    return sorted(out, key=lambda f: -(f[0][2] - f[0][0]))

def card_face(name):
    if name not in cards:
        return None
    img = cv2.imread(f"faces/{cards[name]}.webp")
    if img is None:
        return None
    big = cv2.copyMakeBorder(cv2.resize(img, (320, 320)), 80, 80, 80, 80, cv2.BORDER_REPLICATE)
    found = faces(big)
    return found[0][1] if found else None

os.makedirs("heads", exist_ok=True)
out, why, unsure = {}, collections.Counter(), []
for name, m in info.items():
    if name in DROP:
        continue
    img = cv2.imread(f"{raw}/{m['f']}")
    if img is None:
        why["unreadable"] += 1
        continue
    found = faces(img)
    if not found:
        why["no face"] += 1
        continue
    ref = card_face(name)
    clear = [f for f in found if (f[0][2] - f[0][0]) > .55 * (found[0][0][2] - found[0][0][0])]
    if ref is not None:
        score, box = max(((float(ref @ e), b) for b, e in found), key=lambda x: x[0])
        if score < SAME:
            # card art is a weak reference: a lone face that is not clearly someone else is checked by eye
            if score < DIFFERENT or len(clear) > 1:
                why["does not match the cards"] += 1
                continue
            unsure.append(name)
    else:
        if len(clear) > 1:
            why["several faces, no card to compare"] += 1
            continue
        box = found[0][0]
        unsure.append(name)
    x1, y1, x2, y2 = box
    side = int(min(max(x2 - x1, y2 - y1) * 1.7, *img.shape[:2]))
    x = int(max(0, min(img.shape[1] - side, (x1 + x2) / 2 - side / 2)))
    y = int(max(0, min(img.shape[0] - side, (y1 + y2) / 2 - side * .52)))
    cv2.imwrite(f"heads/{slug(name)}.webp", cv2.resize(img[y:y + side, x:x + side], (128, 128), interpolation=cv2.INTER_AREA),
                [cv2.IMWRITE_WEBP_QUALITY, 84])
    out[name] = [slug(name), m["author"], m["license"], m["license_url"], m["page"]]

json.dump(unsure, open(f"{raw}/unsure.json", "w"), ensure_ascii=False)
print(len(out), "headshots of", len(info), "photos;", len(unsure), "to check by eye; skipped:", dict(why))

def write(out):
    json.dump(out, open("heads.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    e = html.escape
    rows = "".join(f'<li><img src="heads/{v[0]}.webp" alt="" width="40" height="40" loading="lazy"><span><b>{e(n)}</b><br>'
                   f'<a href="{e(v[4])}">Photo</a> by {e(v[1])}, '
                   + (f'<a href="{e(v[3])}">{e(v[2])}</a>' if v[3] else e(v[2])) + ", cropped</span></li>"
                   for n, v in sorted(out.items()))
    open("credits.html", "w", encoding="utf-8").write(f"""<!DOCTYPE html>
<html lang="en-GB"><head><meta charset="utf-8"><title>Photo credits · Top Bins Slabs</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<style>body{{font:15px/1.4 system-ui,sans-serif;max-width:720px;margin:0 auto;padding:16px;background:#f6f1e1;color:#17244a}}
a{{color:#1746a2}}ul{{list-style:none;padding:0}}li{{display:flex;gap:12px;align-items:center;margin:0 0 10px}}img{{border-radius:50%;flex:none}}span{{overflow-wrap:anywhere;min-width:0}}</style></head>
<body><p><a href="./">← Back to Top Bins Slabs</a></p><h1>Photo credits</h1>
<p>Player headshots come from Wikimedia Commons under the free licences shown. Each has been cropped and resized. The photographers do not endorse this site.</p>
<ul>{rows}</ul></body></html>
""")

write(out)
