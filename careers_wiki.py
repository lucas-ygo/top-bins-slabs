#!/usr/bin/env python3
"""Clubs from the English Wikipedia infobox for every matched player (CC BY-SA facts). Writes careers_wiki.json.
Run in the folder holding careers_raw.json and data.json."""
import json, re, time, urllib.request, urllib.parse, urllib.error

def api(host, **q):
    q.update(format="json", formatversion=2, maxlag=5)
    data = urllib.parse.urlencode(q).encode()
    req = urllib.request.Request(f"https://{host}/w/api.php", data=data, headers={"User-Agent": "gallery-career-lookup/1.0 (static fan site build script)"})
    for attempt in range(8):
        time.sleep(2)
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                j = json.load(r)
            if j.get("error", {}).get("code") != "maxlag":
                return j
            wait = 10
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                raise
            wait = int(e.headers.get("Retry-After") or 60)
        print("asked to wait", wait, "s", flush=True)
        time.sleep(min(wait, 600))
    raise SystemExit("Refused too many times; run again later.")

def clubs(text):
    """senior clubs and national teams from the infobox: the [[link targets]] of clubsN / nationalteamN"""
    out = {"clubs": [], "national": []}
    for kind, key in (("clubs", "clubs"), ("national", "nationalteam")):
        for m in re.finditer(r"\|\s*" + key + r"\d+\s*=([^\n]*)", text):
            v = re.split(r"\n|\|\s*(?:caps|goals|years|youth|nationalcaps)\d", m.group(1))[0]
            v = re.sub(r"<ref.*?(</ref>|/>)|<!--.*?-->", "", v)
            out[kind] += [t.split("#")[0].strip() for t in re.findall(r"\[\[([^\]|]+)", v)]
    return out

raw = json.load(open("careers_raw.json"))["players"]
players = json.load(open("data.json"))["players"]
qids = sorted({f["q"] for v in raw.values() for f in v["found"]})
title = {}
for i in range(0, len(qids), 50):
    j = api("www.wikidata.org", action="wbgetentities", ids="|".join(qids[i:i + 50]), props="sitelinks", sitefilter="enwiki")
    for q, e in j.get("entities", {}).items():
        t = e.get("sitelinks", {}).get("enwiki", {}).get("title")
        if t:
            title[q] = t
    print("links", i + 50, "of", len(qids), flush=True)
# names Wikidata did not settle: try the plain title and "(footballer)"
extra = [t for p in players if not raw.get(p, {}).get("found") and "|" not in p for t in (p, p + " (footballer)")]
want = sorted(set(title.values()) | set(extra))
pages = {}
for i in range(0, len(want), 40):
    batch, cont = want[i:i + 40], {}
    while True:
        j = api("en.wikipedia.org", action="query", prop="revisions", rvprop="content", rvslots="main", redirects=1, titles="|".join(batch), **cont)
        q = j.get("query", {})
        back = {}
        for r in q.get("normalized", []) + q.get("redirects", []):
            back.setdefault(r["to"], []).append(r["from"])
        for pg in q.get("pages", []):
            if "revisions" not in pg:
                continue
            text = pg["revisions"][0]["slots"]["main"]["content"]
            if not re.search(r"\{\{\s*infobox (football|soccer)", text, re.I):
                continue
            names, todo = [], [pg["title"]]
            while todo:
                n = todo.pop()
                names.append(n)
                todo += [f for f in back.get(n, []) if f not in names]
            c = clubs(text)
            for n in names:
                pages[n] = c
        if "continue" not in j:
            break
        cont = j["continue"]
    print("pages", min(i + 40, len(want)), "of", len(want), flush=True)
json.dump({"titles": title, "pages": pages}, open("careers_wiki.json", "w"), ensure_ascii=False, separators=(",", ":"))
print("done:", len(pages), "pages with a football infobox")
