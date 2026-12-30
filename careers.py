#!/usr/bin/env python3
"""Career clubs for every player in data.json, from Wikidata (CC0). Writes careers_raw.json.
Run from a folder holding data.json. Resumable: answers are cached in careers_cache.json."""
import json, os, re, time, unicodedata, urllib.request, urllib.parse, urllib.error

def api(**q):
    q.update(format="json", maxlag=5)
    url = "https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode(q)
    req = urllib.request.Request(url, headers={"User-Agent": "gallery-career-lookup/1.0 (static fan site build script)"})
    for attempt in range(6):
        time.sleep(1)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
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
    raise SystemExit("Wikidata kept refusing; run again later (progress is saved).")

def fold(s):
    s = unicodedata.normalize("NFD", s.replace("ø", "o").replace("Ø", "O"))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", " ", re.sub(r"['’.]", "", s)).strip()

def ids(e, prop):
    out = []
    for c in e.get("claims", {}).get(prop, []):
        v = c.get("mainsnak", {}).get("datavalue", {}).get("value")
        if isinstance(v, dict) and v.get("id") and c.get("rank") != "deprecated":
            out.append(v["id"])
    return out

def footballer(e):  # association football player or manager-who-played
    return "Q937857" in ids(e, "P106")

def slim(e):
    return {"q": e["id"], "label": e.get("labels", {}).get("en", {}).get("value", ""), "teams": ids(e, "P54"),
            "links": len(e.get("sitelinks", {}))}

def main():
    players = json.load(open("data.json"))["players"]
    cache = json.load(open("careers_cache.json")) if os.path.exists("careers_cache.json") else {}
    save = lambda: json.dump(cache, open("careers_cache.json", "w"))
    todo = [p for p in players if p not in cache]
    # 1: exact English Wikipedia titles, 50 at a time
    for i in range(0, len(todo), 50):
        batch = [p for p in todo[i:i + 50] if "|" not in p]
        if not batch:
            continue
        j = api(action="wbgetentities", sites="enwiki", titles="|".join(batch), props="claims|labels|sitelinks", languages="en")
        by = {e["sitelinks"]["enwiki"]["title"]: e for e in j.get("entities", {}).values() if "sitelinks" in e and "enwiki" in e["sitelinks"]}
        for p in batch:
            e = by.get(p)
            if e and footballer(e):
                cache[p] = {"how": "title", "found": [slim(e)]}
        save()
        print("titles", min(i + 50, len(todo)), "of", len(todo), flush=True)
    # 2: the rest by search, keeping every footballer of exactly that name
    rest = [p for p in players if p not in cache]
    for n, p in enumerate(rest):
        hits = api(action="wbsearchentities", search=p, language="en", uselang="en", type="item", limit=10).get("search", [])
        found = []
        if hits:
            j = api(action="wbgetentities", ids="|".join(h["id"] for h in hits), props="claims|labels|aliases|sitelinks", languages="en")
            for e in j.get("entities", {}).values():
                names = [e.get("labels", {}).get("en", {}).get("value", "")] + [a["value"] for a in e.get("aliases", {}).get("en", [])]
                if footballer(e) and fold(p) in map(fold, names):
                    found.append(slim(e))
        cache[p] = {"how": "search", "found": found}
        if n % 20 == 0:
            save()
            print("search", n, "of", len(rest), flush=True)
    save()
    # names of all the teams
    teams = sorted({t for v in cache.values() for f in v["found"] for t in f["teams"]})
    names = {}
    for i in range(0, len(teams), 50):
        j = api(action="wbgetentities", ids="|".join(teams[i:i + 50]), props="labels|aliases|claims", languages="en")
        for k, e in j.get("entities", {}).items():
            names[k] = {"label": e.get("labels", {}).get("en", {}).get("value", ""),
                        "aliases": [a["value"] for a in e.get("aliases", {}).get("en", [])], "is": ids(e, "P31")}
        print("teams", i + 50, "of", len(teams), flush=True)
    json.dump({"players": cache, "teams": names}, open("careers_raw.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print("done:", sum(1 for v in cache.values() if v["found"]), "of", len(players), "names matched")

main()
