#!/usr/bin/env python3
"""careers.json: every club (and senior national team) each player in the gallery has played for, using the
gallery's own club names. From careers_raw.json (Wikidata) and careers_wiki.json (Wikipedia infoboxes), both on
the careers-raw branch: python3 careers_build.py careers_raw.json careers_wiki.json
Players it cannot identify for certain are left out; the site then goes by the clubs on their cards."""
import json, re, sys, unicodedata, collections

R = json.load(open(sys.argv[1])); W = json.load(open(sys.argv[2])); d = json.load(open("data.json"))
P = d["players"]; T = R["teams"]
ours = sorted({k for i in d["items"] for k in i[8]})

def fold(s):
    s = unicodedata.normalize("NFD", s.replace("ø", "o")); s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = s.replace("&", " and ").replace("'", "").replace("’", "")
    s = re.sub(r"[^a-z0-9]+", " ", re.sub(r"\.", "", s))
    drop = "fc afc cf sc ac as ssc ss ca cd ud rcd rc the club football futbol futebol association calcio 1899 1909 04 05 09 de bk sv vfl kv krc rsc fk sk ogc ssd acf bc sad clube".split()
    return " ".join(w for w in s.split() if w not in drop)

# names that do not reduce to the gallery's own
ALSO = {"Inter Milan": ["FC Internazionale Milano"], "Athletic Club": ["Athletic Bilbao"], "Atletico Madrid": ["Atlético de Madrid"], "Sevilla": ["Sevilla FC"],
  "Marseille": ["Olympique de Marseille"], "Lyon": ["Olympique Lyonnais"], "Lille": ["Lille OSC"], "Genk": ["K.R.C. Genk"], "LAFC": ["Los Angeles FC"], "Como": ["Como 1907"],
  "Lens": ["RC Lens"], "Mainz 05": ["1. FSV Mainz 05"], "Red Star Belgrade": ["FK Crvena zvezda"], "Osasuna": ["Club Atlético Osasuna", "CA Osasuna"], "Strasbourg": ["RC Strasbourg Alsace"],
  "Benfica": ["S.L. Benfica"], "Bordeaux": ["FC Girondins de Bordeaux", "Girondins de Bordeaux"], "River Plate": ["Club Atlético River Plate"], "Flamengo": ["CR Flamengo", "Clube de Regatas do Flamengo"],
  "New York Red Bulls": ["Red Bull New York"], "Parma": ["Parma Calcio 1913"], "Angers": ["Angers SCO"], "Real Betis": ["Real Betis Balompié"], "Espanyol": ["RCD Espanyol de Barcelona"],
  "FC Cologne": ["1. FC Köln"], "Palmeiras": ["Sociedade Esportiva Palmeiras", "SE Palmeiras"], "RB Salzburg": ["FC Red Bull Salzburg"], "Boca Juniors": ["Club Atlético Boca Juniors"],
  "Jagiellonia Bialystok": ["Jagiellonia Białystok"], "Genoa": ["Genoa CFC"], "Rangers": ["Rangers F.C."], "Celtic": ["Celtic F.C."], "Napoli": ["SSC Napoli"], "Wimbledon": ["Wimbledon F.C."]}
exact = {fold(a): n for n, l in ALSO.items() for a in l}
key = {fold(n): n for n in ours}
key.pop("wimbledon", None); key["wimbledon"] = "Wimbledon"  # "AFC Wimbledon" reduces to the same word
youth = re.compile(r"\bunder[- ]?\d|\bU-?\d\d|reserve|academy|youth|juvenil|\bB$|(?<!Willem) II\b|olympic football|futsal|beach|amateur", re.I)

women = re.compile(r"\s+(W\.F\.C\.|L\.F\.C\.|WFC|W\.F\.C|Women F\.C\.|F\.C\. Women|Women|Femen[ií]|Ladies F\.C\.|Ladies|Féminines?|\(women\)|Frauen)(?=$| )")

def ourname(label):
    if not label or youth.search(label): return None
    label = women.sub("", label.replace(" women's national", " national")).strip()
    nat = re.match(r"^(.*?)(?: men's)? national (?:association )?(?:football|soccer) team$", label)
    if nat: return nat.group(1) if nat.group(1) in ours else None
    if label == "AFC Wimbledon": return "AFC Wimbledon" if "AFC Wimbledon" in ours else None
    if label == "Wimbledon F.C.": return "Wimbledon"
    return exact.get(fold(label)) or key.get(fold(label))

def from_page(title):
    pg = W["pages"].get(title) or {"clubs": [], "national": []}
    return {ourname(t) for t in pg["clubs"] + pg["national"]} - {None}

def of(f):  # one Wikidata footballer: both sources together
    return ({ourname(T.get(t, {}).get("label")) for t in f["teams"]} - {None}) | from_page(W["titles"].get(f["q"], ""))

# common names the lookup cannot settle, for the player the gallery's cards show
BY_HAND = {"Ronaldo": ["PSV Eindhoven", "Barcelona", "Inter Milan", "Real Madrid", "AC Milan", "Brazil"],
  "Luis Suarez": ["Ajax", "Liverpool", "Barcelona", "Atletico Madrid", "Inter Miami CF", "Uruguay"],
  "Alisson": ["AS Roma", "Liverpool", "Brazil"], "Xavi": ["Barcelona", "Spain"], "Andrew Robertson": ["Hull City", "Liverpool", "Tottenham Hotspur", "Scotland"],
  "Luis Diaz": ["FC Porto", "Liverpool", "Bayern Munich"], "Marcelo": ["Real Madrid", "Olympiacos", "Brazil"], "Lewandowski": ["Borussia Dortmund", "Bayern Munich", "Barcelona"]}

nations = {n for n in ours if any(ourname(x) == n for x in [f"{n} national football team", f"{n} men's national soccer team"])}
cards = collections.defaultdict(collections.Counter)
for it in d["items"]:
    if len(it[6]) == 1:
        for k in it[8]: cards[P[it[6][0]]][k] += 1
national_names = {"Argentina", "Brazil", "England", "France", "Spain", "Portugal", "Germany", "Italy", "Netherlands", "Belgium", "Uruguay", "Scotland", "Wales"}
out, unsure = {}, []
for name in P:
    mine = {k: v for k, v in cards[name].items() if k not in national_names}
    if name in BY_HAND:
        out[name] = [c for c in BY_HAND[name] if c in ours]; continue
    found = R["players"].get(name, {}).get("found", [])
    cands = []
    for c in [of(f) for f in found] + [from_page(name), from_page(name + " (footballer)")]:
        if c and not any(c <= o for o in cands): cands = [o for o in cands if not o <= c] + [c]  # one person seen twice counts once
    if mine:
        score = [sum(v for k, v in mine.items() if k in c) for c in cands]
        best = max(score, default=0)
        pick = [c for c, s in zip(cands, score) if s == best] if best else []
    else:
        pick = cands if len(cands) == 1 else []
    if len(pick) == 1 and pick[0]:
        out[name] = sorted(pick[0])
    else:
        unsure.append(name)
json.dump(out, open("careers.json", "w"), ensure_ascii=False, separators=(",", ":"))
print(len(out), "players with a career,", len(unsure), "left to their cards")
if "-v" in sys.argv:
    odd = [(n, dict(cards[n]), [k for k in cards[n] if k not in out[n]]) for n in out]
    odd = [o for o in odd if o[2]]
    print("card clubs that the career does not have:", len(odd))
    for n, c, x in sorted(odd, key=lambda o: -sum(o[1].values())):
        print(n, "|", ", ".join(f"{k} {c[k]}" for k in x), "| career:", ", ".join(out[n])[:110])
    print("unsure:", ", ".join(sorted(unsure, key=lambda n: -sum(cards[n].values()))[:80]))
