#!/usr/bin/env python3
"""Instagram handles for tagging, saved in handles.json.

Source: Wikidata's "Instagram username" (P2003), found through the English Wikipedia article of the same name.
A player is only kept if that article is about a footballer. A name with no article, an unclear name or no
handle is left out: never guessed. Run again after new players appear.
ACE's handle is the one linked from acegrading.com.
"""
import json, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "social" / "handles.json"
FOOTBALLER = "Q937857"
# clubs whose Wikipedia title is not "<name> F.C."
CLUB_TITLES = {"Barcelona": "FC Barcelona", "Real Madrid": "Real Madrid CF", "Bayern Munich": "FC Bayern Munich",
    "Paris Saint-Germain": "Paris Saint-Germain FC", "Inter Miami CF": "Inter Miami CF", "Juventus": "Juventus FC",
    "Atletico Madrid": "Atlético Madrid", "Sporting CP": "Sporting CP", "Inter Milan": "Inter Milan",
    "AC Milan": "AC Milan", "FC Porto": "FC Porto", "Benfica": "S.L. Benfica", "Napoli": "SSC Napoli",
    "Borussia Dortmund": "Borussia Dortmund", "Ajax": "AFC Ajax", "AS Roma": "AS Roma", "AS Monaco": "AS Monaco FC",
    "Marseille": "Olympique de Marseille", "Bayer Leverkusen": "Bayer 04 Leverkusen", "RB Leipzig": "RB Leipzig",
    "Athletic Club": "Athletic Bilbao", "Celtic": "Celtic F.C.", "Rangers": "Rangers F.C.", "LAFC": "Los Angeles FC"}
OTHER = {"Topps": "Topps", "Panini": "Panini Group", "Premier League": "Premier League",
         "UEFA club football": "UEFA Champions League", "Bundesliga": "Bundesliga", "La Liga": "La Liga",
         "Serie A": "Serie A", "MLS": "Major League Soccer"}

def get(host, **params):
    url = f"https://{host}/w/api.php?" + urllib.parse.urlencode({**params, "format": "json", "maxlag": 5})
    req = urllib.request.Request(url, headers={"User-Agent": "TopBinsSlabs/1.0 (fan card gallery)"})
    for wait in (5, 20, 60, 120, 0):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.load(r)
            if "error" not in d: time.sleep(1.5); return d
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503): raise
        if not wait: raise SystemExit(f"{host} keeps refusing: try later")
        time.sleep(wait)

def batches(xs, n=50):
    for i in range(0, len(xs), n): yield xs[i:i + n]

def items(titles):
    """{title asked for: Wikidata id} through Wikipedia, following redirects."""
    out = {}
    for part in batches(titles):
        q = get("en.wikipedia.org", action="query", prop="pageprops", redirects=1, titles="|".join(part))["query"]
        step = {m["from"]: m["to"] for m in q.get("normalized", [])}
        hop = {m["from"]: m["to"] for m in q.get("redirects", [])}
        pages = {p["title"]: p.get("pageprops", {}) for p in q["pages"].values()}
        for t in part:
            end = hop.get(step.get(t, t), step.get(t, t))
            props = pages.get(end, {})
            if "wikibase_item" in props and "disambiguation" not in props: out[t] = props["wikibase_item"]
    return out

def claims(ids):
    out = {}
    for part in batches(ids):
        out.update(get("www.wikidata.org", action="wbgetentities", props="claims", ids="|".join(part))["entities"])
    return out

def handle(entity):
    """The current handle: not deprecated, not ended, the preferred one if marked."""
    found = [c for c in entity.get("claims", {}).get("P2003", [])
             if c["rank"] != "deprecated" and "P582" not in c.get("qualifiers", {}) and "datavalue" in c["mainsnak"]]
    best = [c for c in found if c["rank"] == "preferred"] or (found if len(found) == 1 else [])
    return best[0]["mainsnak"]["datavalue"]["value"] if best else None

def footballer(entity):
    return any(c["mainsnak"].get("datavalue", {}).get("value", {}).get("id") == FOOTBALLER
               for c in entity.get("claims", {}).get("P106", []))

def look_up(names, title, keep=lambda e: True):
    ids = items([title(n) for n in names])
    ents = claims(sorted(set(ids.values())))
    out = {}
    for n in names:
        e = ents.get(ids.get(title(n)))
        if e and keep(e) and handle(e): out[n] = handle(e)
    return out

def main():
    data = json.loads((ROOT / "data.json").read_text())
    clubs = sorted({c for i in data["items"] for c in i[8]})
    result = {"ace": "ace.grading",
              "clubs": look_up(clubs, lambda c: CLUB_TITLES.get(c, c + " F.C.")),
              "other": look_up(list(OTHER), OTHER.get),
              "players": look_up(sorted(set(data["players"])), lambda p: p, footballer)}
    if OUT.exists():          # entries already checked by hand win over the look-up
        old = json.loads(OUT.read_text())
        for k in ("players", "clubs", "other"): result[k] = {**result[k], **old.get(k, {})}
        result["note"] = old.get("note", "")
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    print({k: len(v) for k, v in result.items() if k != "ace"}, "of", len(clubs), "clubs and", len(data["players"]), "players")

if __name__ == "__main__":
    main()
