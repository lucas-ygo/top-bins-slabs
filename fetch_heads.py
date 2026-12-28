#!/usr/bin/env python3
"""Fetches freely licensed player photos from Wikipedia / Wikimedia Commons, with their credits.
Writes heads_raw/<n>.jpg and heads_raw/raw.json {player: {f, file, author, license, license_url, page}}.
Only free licences (CC, public domain) on Commons are kept. Standard library only; safe to re-run.
The faces are checked and cropped afterwards (headshots.py). Usage: python3 fetch_heads.py [how many players]"""
import collections, html, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

UA = {"User-Agent": "gallery-photo-lookup/1.0 (python-urllib)"}
FREE = re.compile(r"^(cc[ -]?by|cc0|cc[ -]zero|public domain|pd\b)", re.I)
FOOT = re.compile(r"football|soccer", re.I)

def get(url, raw=False):
    for k in range(5):
        time.sleep(1.2)
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
            return b if raw else json.loads(b)
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == 4:
                raise
            time.sleep(int(e.headers.get("Retry-After") or 0) + 15 * (k + 1))

def api(host, **q):
    return get(f"https://{host}/w/api.php?" + urllib.parse.urlencode({**q, "format": "json", "formatversion": 2}))["query"]

def lookup(titles):
    """{asked title: (page title, file name or None)} for pages described as football people."""
    q = api("en.wikipedia.org", action="query", titles="|".join(titles), redirects=1,
            prop="pageimages|description", piprop="name", pilicense="free", pilimit=50)
    moved = {m["from"]: m["to"] for k in ("normalized", "redirects") for m in q.get(k, [])}
    pages = {p["title"]: p for p in q["pages"]}
    out = {}
    for t in titles:
        u = t
        while u in moved:
            u = moved[u]
        p = pages.get(u, {})
        if FOOT.search(p.get("description", "")):
            out[t] = (p["title"], p.get("pageimage"))
    return out

def strip(s):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s or "")).split())[:120]

def main(limit):
    d = json.load(open("data.json", encoding="utf-8"))
    n = collections.Counter(p for it in d["items"] for p in it[6])
    names = [d["players"][p] for p, _ in n.most_common() if "/" not in d["players"][p] and " & " not in d["players"][p]][:limit]
    os.makedirs("heads_raw", exist_ok=True)
    out = "heads_raw/raw.json"
    done = json.load(open(out, encoding="utf-8")) if os.path.exists(out) else {}
    todo = [x for x in names if x not in done]
    found = {}
    for i in range(0, len(todo), 50):
        found.update(lookup(todo[i:i + 50]))
    again = [f"{x} (footballer)" for x in todo if x not in found]
    for i in range(0, len(again), 50):
        found.update({k[:-len(" (footballer)")]: v for k, v in lookup(again[i:i + 50]).items()})
    files = {x: v for x, v in found.items() if v[1]}
    print(len(todo), "players to look up,", len(files), "with a free photo", flush=True)
    keys = list(files)
    for i in range(0, len(keys), 40):
        part = keys[i:i + 40]
        q = api("commons.wikimedia.org", action="query", titles="|".join("File:" + files[x][1] for x in part),
                prop="imageinfo", iiprop="url|extmetadata", iiurlwidth=500)
        back = {m["to"]: m["from"] for m in q.get("normalized", [])}
        info = {back.get(p["title"], p["title"]): p["imageinfo"][0] for p in q["pages"] if p.get("imageinfo")}
        for x in part:
            v = info.get("File:" + files[x][1])
            if not v:
                continue
            m = {k: e.get("value") for k, e in v.get("extmetadata", {}).items()}
            lic = strip(m.get("LicenseShortName"))
            if not FREE.match(lic):
                continue
            name = f"{len(done)}.jpg"
            try:
                open("heads_raw/" + name, "wb").write(get(v.get("thumburl") or v["url"], raw=True))
            except Exception as e:
                print("skip", x, e, flush=True)
                continue
            done[x] = {"f": name, "file": files[x][1], "author": strip(m.get("Artist")) or "Unknown", "license": lic,
                       "license_url": m.get("LicenseUrl", ""), "page": v.get("descriptionurl", "")}
            if len(done) % 20 == 0:
                json.dump(done, open(out, "w", encoding="utf-8"), ensure_ascii=False)
                print(len(done), "photos", flush=True)
        json.dump(done, open(out, "w", encoding="utf-8"), ensure_ascii=False)
    print("finished:", len(done), "photos")

main(int(sys.argv[1]) if len(sys.argv) > 1 else 700)
