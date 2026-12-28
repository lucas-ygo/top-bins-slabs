"""Cuts a small face picture for each player out of our own slab photos (faces/<cert>.webp + faces.json).
A face is only used when the same person turns up on cards from at least two different sets, so we do not
label a team-mate or an opponent by mistake. Needs: pip install uniface opencv-python-headless.
Usage: python3 faces.py"""
import json, os, urllib.request, collections
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np
from uniface import RetinaFace, ArcFace

CDN = "https://collectible-images.ams3.cdn.digitaloceanspaces.com/public/collectible/"
PER_PLAYER, SAME = 10, 0.38   # slabs looked at per player; cosine similarity that counts as the same person

d = json.load(open("data.json", encoding="utf-8"))
slabs = collections.defaultdict(list)
for it in d["items"]:
    if it[7] and len(it[6]) == 1 and os.path.exists(f"thumbs/{it[0]}.webp"):
        slabs[it[6][0]].append(it)
detector, embedder = RetinaFace(), ArcFace()

def sample(items):
    """Spread the picks over as many different sets as possible."""
    by = collections.defaultdict(list)
    for it in sorted(items, key=lambda i: -i[0]):
        by[i_set(it)].append(it)
    out, k = [], 0
    while len(out) < PER_PLAYER and any(len(v) > k for v in by.values()):
        out += [v[k] for v in by.values() if len(v) > k]
        k += 1
    return out[:PER_PLAYER]

def i_set(it):
    return it[2]

def faces_in(img):
    """Faces on the card itself (the top of the photo is ACE's label)."""
    top = int(img.shape[0] * .2)
    out = []
    for f in detector.detect(img[top:]):
        x1, y1, x2, y2 = f.bbox
        if f.confidence > .7 and x2 - x1 > img.shape[1] * .06:
            emb = embedder.get_normalized_embedding(img[top:], f.landmarks).ravel()
            out.append((np.array([x1, y1 + top, x2, y2 + top]) / [img.shape[1], img.shape[0], img.shape[1], img.shape[0]], emb, float(f.confidence)))
    return out

def choose(items):
    found = []
    for it in sample(items):
        img = cv2.imread(f"thumbs/{it[0]}.webp")
        if img is not None:
            for box, emb, conf in faces_in(img):
                found.append((it, box, emb, conf))
    best = None
    for it, box, emb, conf in found:
        friends = [f for f in found if float(emb @ f[2]) >= SAME]
        sets = {f[0][2] for f in friends}
        if len(sets) < 2:
            continue
        # most agreement first, then a big, sharp, confident face
        score = (len(sets), sum(float(emb @ f[2]) for f in friends), conf * (box[2] - box[0]))
        if best is None or score > best[0]:
            best = (score, friends, emb)
    if not best:
        return None
    pick = max(best[1], key=lambda f: f[3] ** 2 * (f[1][2] - f[1][0]) * max(float(best[2] @ f[2]), 0))
    return pick[0][0], pick[1], pick[2], len({f[0][2] for f in best[1]})

def upright(part):
    """Landscape cards give sideways faces: turn them the right way up."""
    found = detector.detect(cv2.copyMakeBorder(cv2.resize(part, (320, 320)), 80, 80, 80, 80, cv2.BORDER_REPLICATE))
    if not found:
        return part
    f = max(found, key=lambda f: f.confidence)
    (lx, ly), (rx, ry) = f.landmarks[0], f.landmarks[1]
    turns = int(round(np.degrees(np.arctan2(ry - ly, rx - lx)) / 90)) % 4
    return np.rot90(part, turns).copy()

def crop(cert, box, out):
    try:
        raw = urllib.request.urlopen(f"{CDN}{cert}/{cert}_front.webp", timeout=30).read()
        img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    except Exception:
        img = cv2.imread(f"thumbs/{cert}.webp")
    h, w = img.shape[:2]
    x1, y1, x2, y2 = box * [w, h, w, h]
    side = int(max(x2 - x1, y2 - y1) * 1.55)
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2 - (y2 - y1) * .04
    x, y = int(max(0, min(w - side, cx - side / 2))), int(max(0, min(h - side, cy - side / 2)))
    part = cv2.resize(upright(img[y:y + side, x:x + side]), (128, 128), interpolation=cv2.INTER_AREA)
    cv2.imwrite(out, part, [cv2.IMWRITE_WEBP_QUALITY, 82])

if __name__ == "__main__":
    picks = {}
    order = sorted(slabs, key=lambda p: -len(slabs[p]))
    for n, p in enumerate(order):
        c = choose(slabs[p])
        if c:
            picks[p] = c
        if n % 100 == 0:
            print(n, "of", len(order), "players,", len(picks), "faces", flush=True)
    # two names with the same face means one of them is wrong: drop the weaker one
    keys, drop = list(picks), set()
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if float(picks[a][2] @ picks[b][2]) > .55:
                weak = a if picks[a][3] < picks[b][3] else b
                drop.add(weak)
                print("same face:", d["players"][a], "/", d["players"][b], "- dropped", d["players"][weak])
    # "Erling Haaland" and "Erling Braut Haaland" are one person: the dropped spelling borrows the face
    alias = {}
    for p in drop:
        gone = picks.pop(p)
        words = d["players"][p].split()
        for q, v in picks.items():
            other = d["players"][q].split()
            if float(gone[2] @ v[2]) > .55 and (words[0] == other[0] or words[-1] == other[-1]):
                alias[p] = v[0]
    os.makedirs("faces", exist_ok=True)
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda v: crop(v[0], v[1], f"faces/{v[0]}.webp"), picks.values()))
    json.dump({d["players"][p]: c for p, c in [*((p, v[0]) for p, v in picks.items()), *alias.items()]}, open("faces.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(len(picks), "faces for", len(slabs), "players with their own cards")
