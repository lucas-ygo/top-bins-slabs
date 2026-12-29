#!/usr/bin/env python3
"""Turn eBay UK search results into listings.json (the For sale tab), and add slabs the gallery doesn't have yet.

eBay has no API key here, so the rows are collected by opening eBay UK's public search pages in a browser, logged
out, a few pages with long pauses (see forsale_collect.js). Stop if eBay refuses or shows a challenge. This script:
reads the ACE cert number off each listing's first photo (macOS text recognition, ocr.swift), keeps a cert only if
the player's name agrees with the listing, checks unknown certs with ACE's API, then writes and pushes.

  python3 for_sale.py raw.json [--known-only]
raw.json: [{"id", "t" (title), "p" (GBP, current bid for auctions), "a" (1 = auction), "e" (end, unix), "b" (Buy It Now), "img"}]. --known-only skips the unknown certs.
A check only reads a few pages, so a listing it did not see is kept for 2 days, marked "u" (not confirmed: the site
says so and gives a plain link without the partner tag, because it may have sold). Ended auctions drop out at once."""
import collections, csv, fcntl, json, pathlib, re, subprocess, sys, time, unicodedata, urllib.request
from concurrent.futures import ThreadPoolExecutor

import daily_update as D

WORK = D.REPO.parent / "forsale"
KEEP = 2 * 86400
CACHE = WORK / "certs_by_listing.json"      # listing id -> cert read off its photo (0 = none found)
# ACE cert numbers are 6 digits on older slabs, 7 (starting 1) on newer ones
CERT = re.compile(r"(?<![\d/#])(1\d{6}|[1-9]\d{5})(?![\d/])")


def fold(s):
    s = unicodedata.normalize("NFD", s.lower())
    return set(re.findall(r"[a-z]{3,}", "".join(c for c in s if not unicodedata.combining(c))))


def read_certs(rows):
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    todo = [r for r in rows if r["id"] not in cache and r.get("img", "").startswith("https://i.ebayimg.com/")]
    exe, img = WORK / "ocr", WORK / "img"
    img.mkdir(parents=True, exist_ok=True)
    if not exe.exists():
        subprocess.run(["swiftc", "-O", str(D.REPO / "ocr.swift"), "-o", str(exe)], check=True)

    refused = []                                # eBay said no: ask for nothing more this run

    def fetch(r):
        p = img / f"{r['id']}.jpg"
        if not p.exists():
            if refused:
                return None
            try:
                u = r["img"].rsplit("/", 1)[0] + "/s-l1600.jpg"
                p.write_bytes(urllib.request.urlopen(u, timeout=30, context=D.CTX).read())
                time.sleep(2)
            except Exception as e:
                D.log(f"photo {r['id']}: {type(e).__name__}")
                if getattr(e, "code", None) in (403, 429, 503):
                    refused.append(e.code)
                    D.log(f"eBay refused (HTTP {e.code}): no more photos this run")
                return None
        return p

    for n in range(0, len(todo), 100):
        batch = todo[n:n + 100]
        paths = [p for p in map(fetch, batch) if p]     # one at a time
        outs = ThreadPoolExecutor(4).map(lambda ps: subprocess.run([str(exe), *map(str, ps)], capture_output=True, text=True).stdout,
                                         [paths[i::4] for i in range(4) if paths[i::4]])
        for line in "".join(outs).splitlines():
            path, _, text = line.partition("\t")
            found = CERT.findall(text)
            cache[pathlib.Path(path).stem] = [int(c) for c in dict.fromkeys(found)][:3]
        CACHE.write_text(json.dumps(cache))
        for p in paths:
            p.unlink()                      # only the numbers are kept
        D.log(f"photos read: {min(n + 100, len(todo))}/{len(todo)}")
    return cache


def gallery():
    d = json.loads((D.REPO / "data.json").read_text(encoding="utf-8"))
    return {i[0]: " ".join(d["players"][p] for p in i[6]) for i in d["items"]}


def agrees(name, title):
    return bool(fold(name) & fold(title))


def add_unknown(rows, certs, have):
    """Ask ACE about certs not in the gallery; add the football ones the way daily_update does."""
    new, det, photos = {}, {}, []
    known = D.site_rows()
    wanted = {}
    for r in rows:
        for c in certs.get(r["id"], []):
            if c not in have and str(c) not in known:
                wanted.setdefault(str(c), r["t"])
    D.log(f"{len(wanted)} certs on listings are not in the gallery")
    for c, title in wanted.items():
        d = D.api(c)
        col = (d or {}).get("collectible") or {}
        if col.get("tcg") != "Football" or D.NEVER.search(D.norm(col.get("set_name") or "")) or not agrees(col.get("name") or "", title):
            continue
        s = D.norm(col.get("set_name") or "")
        lead = re.match(r"\d{4}(-\d{2,4})?", s)
        new[c] = {"cert": c, "card_name": D.norm(col.get("name") or ""), "set": s,
                  "year": lead[0] if lead else str(col.get("set_release_date") or "")[:4], "card_number": (col.get("number") or "").upper(),
                  "language": (col.get("language") or "").upper(), "grade": str(d.get("grade")), "sport_guess": "soccer"}
        det[c] = D.details(c, d)
        if D.photo(c):
            photos.append(c)
    D.log(f"{len(new)} new football slabs from listings")
    if new:
        D.publish(new, det, photos)


def remember(old, rows, t):
    """lastlisted.json keeps each slab's newest asking prices after its listings go: {cert: [seen, [[price, title]]]}.
    Buy It Now only, because a current bid is not an asking price."""
    now = {}
    for r in rows:
        p = r.get("b") if r.get("a") else r["p"]
        if p:
            now.setdefault(str(r["c"]), []).append([p, r["t"]])
    return {**old, **{c: [t, v] for c, v in now.items()}}


def log_changes(log, before, after, t):
    """listlog.json: {cert: [[time, "l" listed | "p" price changed | "e" no longer found, price, old price]]}.
    Buy It Now prices only; an auction is logged when first seen and when it goes, not on every bid."""
    was, now = {x["id"]: x for x in before}, {x["id"]: x for x in after}
    out = {c: list(v) for c, v in log.items()}

    def add(x, *event):
        out.setdefault(str(x["c"]), []).append([t, *event])

    for i, x in now.items():
        if i not in was:
            add(x, "l", x["p"])
        elif not x.get("a") and not was[i].get("a") and x["p"] != was[i]["p"]:
            add(x, "p", x["p"], was[i]["p"])
    for i, x in was.items():
        if i not in now:
            add(x, "e", x["p"])
    return {c: v[-40:] for c, v in out.items()}


def read_json(name, empty):
    try:
        return json.loads((D.REPO / name).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return empty


def carried(seen_now):
    """Listings from earlier checks that this one did not come across."""
    try:
        old = json.loads((D.REPO / "listings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    now, keep = time.time(), []
    for x in old.get("a", []):
        x.setdefault("s", old.get("t", 0))              # when it was last seen on eBay
        if x["id"] not in seen_now and now - x["s"] < KEEP and not (x.get("a") and x.get("e", now + 1) < now):
            keep.append({**x, "u": 1})
    return keep


def write_listings(rows, certs):
    have, out = gallery(), []
    for r in rows:
        c = next((c for c in certs.get(r["id"], []) if c in have and agrees(have[c], r["t"])), 0)
        if c and r.get("p", 0) > 0:
            row = {"id": r["id"], "t": " ".join(r["t"].split())[:140], "p": round(r["p"], 2), "c": c, "s": int(time.time())}
            if r.get("a"):
                row["a"] = 1
                if r.get("e"):
                    row["e"] = int(r["e"])              # auction end, unix seconds
                if r.get("b"):
                    row["b"] = round(r["b"], 2)         # Buy It Now price of an auction that has one
            out.append(row)
    why = collections.Counter()
    listed = {r["id"] for r in out}
    for r in rows:
        if r["id"] not in listed:
            found = certs.get(r["id"], [])
            why["no cert number readable on the first photo" if not found else
                "cert not a football slab ACE confirms (or number misread)" if not any(c in have for c in found) else
                "name on the slab does not match the title"] += 1
    D.log(f"left out: {dict(why)}")
    t = int(time.time())
    with open(D.REPO.parent / "git.lock", "w") as gl:
        fcntl.flock(gl, fcntl.LOCK_EX)
        for attempt in range(4):
            D.sync()
            old = carried({r["id"] for r in rows})      # read after the sync, so it is the latest
            log = log_changes(read_json("listlog.json", {}), read_json("listings.json", {}).get("a", []), out + old, t)
            (D.REPO / "listlog.json").write_text(json.dumps(log, separators=(",", ":")) + "\n", encoding="utf-8")
            body = json.dumps({"t": t, "a": out + old}, ensure_ascii=False, separators=(",", ":")) + "\n"
            (D.REPO / "listings.json").write_text(body, encoding="utf-8")
            f = D.REPO / "lastlisted.json"
            hist = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
            f.write_text(json.dumps(remember(hist, out, t), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
            D.git("add", "listings.json", "lastlisted.json", "listlog.json")
            D.git("commit", "-q", "-m", f"For sale: {len(out)} eBay UK listings\n\nCo-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>")
            try:
                D.git("push", "-q", "origin", "HEAD:main")
                return D.log(f"pushed listings.json with {len(out)} listings seen now and {len(old)} kept from earlier")
            except subprocess.CalledProcessError as e:
                D.log(f"push failed: {(e.stderr or '').strip()[-200:]}")
                time.sleep(15)
    raise SystemExit("could not push listings.json")


def main():
    rows = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    certs = read_certs(rows)
    D.log(f"{sum(bool(certs.get(r['id'])) for r in rows)} of {len(rows)} listings show a cert number")
    if "--known-only" not in sys.argv:
        add_unknown(rows, certs, gallery())
    write_listings(rows, certs)


if __name__ == "__main__":
    main()
