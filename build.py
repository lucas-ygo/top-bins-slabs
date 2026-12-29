#!/usr/bin/env python3
"""Turn the scanner's football export (CSV) into data.json for the gallery.

Usage: python3 build.py ace_football_certs.csv [thumbs_folder]
Columns read: cert, card_name, set, year, card_number, language, grade, sport_guess
"""
import collections, csv, datetime, json, os, re, sys

from clubs import words

SRC = sys.argv[1]
THUMBS = sys.argv[2] if len(sys.argv) > 2 else "thumbs"

# Rows the scanner's keyword guess put in the wrong list (checked by hand).
FORCE_IN = {"1510719", "1436846"}
# People in Futera multi-sport sets who are not footballers.
NOT_FOOTBALL = {"TYSON FURY", "KHABIB NURMAGOMEDOV", "BEAU GREAVES", "LUKE HUMPHRIES", "RAYMOND VAN BARNEVELD",
                "EDDIE HALL", "EDDIE THE EAGLE", "TADAHIRO NOMURA", "ANNA MUZYCHUK"}
# Grade read as "Instagram" by the scanner; ACE's own cert pages say "Authenticated" (checked 28 Dec 2026).
GRADE_FIX = {"1489602": "A", "1505218": "A", "1505221": "A", "1505222": "A"}
# Same player, different spelling on the label. Only clear-cut cases.
ALIAS = {"LIONEL ANDRES MESSI": "LIONEL MESSI", "MESSI": "LIONEL MESSI", "VINI JR": "VINI JR.", "VINICIUS JR": "VINI JR.",
         "VINICIUS JR.": "VINI JR.", "VINICIUS JUNIOR": "VINI JR.", "ESTEVAO": "ESTEVAO WILLIAN", "NEYMAR JR": "NEYMAR JR.",
         "NEYMAR": "NEYMAR JR.", "SON HEUNG-MIN": "HEUNG-MIN SON", "HEUNGMIN SON": "HEUNG-MIN SON", "MBAPPE": "KYLIAN MBAPPE",
         "SAKA": "BUKAYO SAKA", "RONALDO NAZARIO": "RONALDO"}
UP = {"UEFA", "FIFA", "EFL", "MLS", "FC", "XL", "FX", "UCC", "SPFL", "UK", "USA", "AFC", "SP", "SL", "BP", "NSS", "A&BC", "EA", "II", "III",
      "JJ", "CJ", "TJ", "AJ", "DJ", "PSG", "U21", "INTL"}
LOW = {"de", "van", "der", "den", "da", "di", "dos", "ter", "la", "el", "of", "the", "to", "by", "and"}


def word(w):
    if w in UP or re.fullmatch(r"(F\.C\.|F\.A\.)", w):
        return w
    parts = re.split(r"(-)", w)
    out = []
    for p in parts:
        q = p[:1] + p[1:].lower()
        m = re.match(r"^(O'|D'|N')(.+)", p)
        if m:
            q = m[1] + m[2][:1] + m[2][1:].lower()
        elif re.match(r"^MC[A-Z]{3}", p):
            q = "Mc" + p[2] + p[3:].lower()
        out.append(q)
    return "".join(out)


def title(s, name=False):
    ws = s.split()
    out = []
    for i, w in enumerate(ws):
        t = word(w)
        if i and t.lower() in LOW and (name or t.lower() in {"of", "the", "to", "by", "and", "de"}) and ws[i - 1] not in "/&":
            t = t.lower()
        if t == "Intl":
            t = "Int'l"
        out.append(t)
    r = " ".join(out)
    return r.replace("Mcdonald", "McDonald") if not name else r


def season(y):
    m = re.fullmatch(r"(\d{4})-(\d{4})", y)
    return f"{m[1]}-{m[2][2:]}" if m else y


COMP = [("World Cup", r"WORLD CUP"), ("Women's football", r"WOMEN|LIONESSES"), ("Euros", r"\bEUROS?\b"),
        ("UEFA club football", r"UEFA|UCC|CHAMPIONS LEAGUE|EUROPA"), ("Premier League", r"PREMIER LEAGUE"), ("EFL", r"\bEFL\b"),
        ("La Liga", r"LA ?LIGA|MEGACRACKS"), ("Serie A", r"SERIE A"), ("Bundesliga", r"BUNDESLIGA"), ("Ligue 1", r"LIGUE 1"),
        ("MLS", r"\bMLS\b"), ("Scottish football", r"SPFL")]
CLUB = [("Arsenal", "ARSENAL"), ("Liverpool", "LIVERPOOL"), ("Barcelona", "BARCELONA|BARCA"), ("Real Madrid", "REAL MADRID"),
        ("Manchester United", "MANCHESTER UNITED"), ("Manchester City", "MANCHESTER CITY"), ("Chelsea", "CHELSEA"),
        ("Tottenham Hotspur", "TOTTENHAM"), ("West Ham United", "WEST HAM"), ("Newcastle United", "NEWCASTLE"),
        ("Paris Saint-Germain", "SAINT-GERMAIN"), ("Bayern Munich", "BAYERN"), ("Juventus", "JUVENTUS"), ("Benfica", "BENFICA"),
        ("Ajax", "AJAX"), ("Atletico Madrid", "ATLETICO"), ("Argentina", "ARGENTINA"), ("England", "ENGLAND"), ("Brazil", "BRAZIL(?! SOCCER)"),
        ("Japan", "JAPAN(?! EDITION)"), ("France", "FRANCE")]


def tag(table, s):
    return next((n for n, p in table if re.search(p, s)), "")


# Players the season data cannot place, where the card can only be one club. (club, competitions, first season)
PL, EU = {"Premier League"}, {"UEFA club football", "La Liga", "Bundesliga", "Ligue 1"}
HAND = {}
for club, comps, first, names in [
    ("Manchester United", PL, 0, "JJ GABRIEL|DAVID BECKHAM|CRISTIANO RONALDO|ZLATAN IBRAHIMOVIC|NEMANJA VIDIC"),
    ("Manchester United", PL | EU, 0, "RYAN GIGGS|PAUL SCHOLES|GARY NEVILLE"),
    ("Manchester United", PL | EU, 0, "RIO FERDINAND|ERIC CANTONA"), ("Liverpool", PL, 0, "ROBBIE FOWLER"),
    ("Liverpool", PL | EU, 0, "STEVEN GERRARD|JAMIE CARRAGHER"), ("Arsenal", PL, 0, "THIERRY HENRY|DENNIS BERGKAMP|ROBERT PIRES"),
    ("Tottenham Hotspur", PL, 0, "HARRY KANE|GARETH BALE"), ("Chelsea", PL, 0, "DIDIER DROGBA|JOHN TERRY|EDEN HAZARD|GIANFRANCO ZOLA"),
    ("Chelsea", PL | EU, 2025, "ESTEVAO WILLIAN"), ("Manchester City", PL, 0, "SERGIO AGUERO|YAYA TOURE|DAVID SILVA"),
    ("Leeds United", PL, 0, "HARRY GRAY|TONY YEBOAH|LUCAS RADEBE"),
    ("Barcelona", EU, 0, "LAMINE YAMAL|PEDRI|PAU CUBARSI|GAVI|FERMIN LOPEZ"), ("Barcelona", EU, 2022, "ROBERT LEWANDOWSKI|RAPHINHA"),
    ("Real Madrid", EU, 0, "VINI JR.|FEDERICO VALVERDE"), ("Real Madrid", EU, 2023, "JUDE BELLINGHAM|ARDA GULER"),
    ("Real Madrid", EU, 2024, "KYLIAN MBAPPE"), ("Real Madrid", EU, 2025, "DEAN HUIJSEN|FRANCO MASTANTUONO"),
    ("Bayern Munich", EU, 0, "LENNART KARL|JAMAL MUSIALA"), ("Bayern Munich", EU, 2023, "HARRY KANE"), ("Bayern Munich", EU, 2024, "MICHAEL OLISE"),
    ("Paris Saint-Germain", EU, 2024, "DESIRE DOUE|JOAO NEVES|BRADLEY BARCOLA|OUSMANE DEMBELE|VITINHA|SENNY MAYULU")]:
    for n in names.split("|"):
        HAND.setdefault(n, []).append((club, comps, first))
SEASONS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "clubs.json"))) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "clubs.json")) else {}
CLUBS = sorted({x[2] for v in SEASONS.values() for x in v})
SKIP = {"RONALDO", "RAUL"}  # the Brazilian and the Real Madrid striker, not Cristiano or Raul Jimenez
# Same words, different person: the season data's full names matched a legend or another player.
NOT_AT = {("JOAO NEVES", "Everton"), ("ROBERTO CARLOS", "Wolverhampton Wanderers"), ("XAVI", "Tottenham Hotspur")}
# Checked by eye on the slab photo.
CERT_CLUB = {"1734062": "Real Madrid", "1739225": "Newcastle United", "1218919": "Liverpool", "1488008": "Tottenham Hotspur",
             "1561643": "Tottenham Hotspur", "1696224": "Manchester United", "1746428": "Manchester United",
             "1734069": "Real Madrid", "1562299": "Manchester United", "1516839": "Manchester United",
             "1562479": "Benfica", "1509801": "Benfica","1610518": "Leeds United", "1702365": "Leeds United", "1723102": "Leeds United", "1549156": "Leeds United",
             "1498236": "Barcelona", "1613606": "Liverpool", "1438669": "Liverpool", "1577936": "Liverpool", "1487770": "Liverpool"}
# Throwback kits, national-team pairs and other cards the season data gets wrong, checked by eye (28 Dec 2026).
for clubs_, certs in [
    (["Leeds United"], "1733380 1461869 1461864 1439653 1459262 1685984 1702359 1511295 1511294 1511293 1511292 1511291 1723117 1456627 1439652"),
    (["Coventry City"], "1740129"), (["Southampton"], "1753504 1714213 1682173 1659180 1653822 1653814 1652315 1523983 1486615"),
    (["Liverpool"], "1801151 1548842"), (["Marseille"], "1550291 1464897"), (["Tottenham Hotspur"], "1706873 1424668"), ([], "1410982"),
    (["Sevilla"], "1524222"), (["Borussia Dortmund"], "1459204"), (["Liverpool", "Manchester City", "Real Madrid"], "1661617"),
    ([], "1416228 1733831 1731897 1731896 1726266 1701150 1676315 1664907 1658044 1651104 1585319 1554579 1460565")]:
    for c in certs.split():
        CERT_CLUB[c] = clubs_


# Club check of the Leeds slabs and the most graded players, read off the card photos (30 Dec 2026).
# An empty club means the card shows a national-team kit.
for club_, certs in [
    ("", "1118487 1410085 1410983 1416031 1429719 1431221 1443609 1451097 1459238 1462880 1467588 1467591 1467593 1489617 1497684 1507882 1529121 1543166 1550467 1556640 1562212 1598020 1612178 1614749 1641950 1641956 1660202 1668227 1703317 1703424 1706888 1728999 1731892 1749596 1771678 1771693 612187 655725 677257 783971 797433"),
    ("Arsenal", "1463650 1597940 1598012 1598063 1632645 1688380 1697197 1727171 1732989"),
    ("Aston Villa", "1328781 1518110 1555447 1571353 1573271 1703415"),
    ("Atletico Madrid", "1222081 1444360 634879"),
    ("Barcelona", "1488959 1491364 1491380 1527026 1540087 1548049 1645166 1732944 1745124"),
    ("Bayern Munich", "1277383 1710013 1729504 204286"),
    ("Brentford", "1439687 1467589 896911"),
    ("Brighton & Hove Albion", "1550970 1589516 1623567"),
    ("Borussia Dortmund", "1101990"),
    ("Cardiff City", "1393084"),
    ("Chelsea", "1408479 1455508 1618827"),
    ("Crystal Palace", "1352651 1461901 880810"),
    ("Everton", "1439166 1771813"),
    ("Juventus", "1406885 1460561 1540032 1540033 1747468 1784718"),
    ("Liverpool", "1501694 1544530"),
    ("Manchester City", "1374081 1451939 1697825 880828"),
    ("Manchester United", "1487783 1535148 1585321 1739892"),
    ("Marseille", "1460568 222630"),
    ("Newcastle United", "1083248 1516224 1575078 1679269"),
    ("Paris Saint-Germain", "1398482 1584629 1749600"),
    ("Real Madrid", "1394558 1415769 1415770 1422728 1422729 1422730 1444418 1450502 1475719 1573265 1573266 1623401 1661599 1661600 1734070 1745639 1745640 1745652"),
    ("Tottenham Hotspur", "1270840 1394363 1396892 1446167 1472560 1495471 1516646 1561644 1806422"),
]:
    for c in certs.split():
        CERT_CLUB[c] = [club_] if club_ else []

# The four the photo check was unsure of, named by Lucas (29 Dec 2026).
CERT_CLUB.update({"1566913": ["Aston Villa"], "1701175": [], "897594": [], "1707710": []})


def club_of(name, st):
    """Likely club on the card: the player's club in the set's season. National-team sets are never matched."""
    comp, y = st[3], st[1]
    base = re.sub(r" (FC|F\.C\.|AFC)$", "", name).lower()
    for c in CLUBS:
        if base == c.lower():
            return c
    if comp in ("World Cup", "Euros", "EFL", "Women's football", "MLS", "Scottish football") or not y or name in SKIP or re.search(r"LOST ROOKIES|SELECAO", st[0], re.I):   # Selecao mixes legends with current players
        return ""
    ss = [y] if "-" in y else [f"{int(y)-1}-{y[2:]}", f"{y}-{(int(y)+1) % 100:02d}"]
    w = set(words(name))
    for s in ss:
        rows = [x for x in SEASONS.get(s, []) if (name, x[2]) not in NOT_AT]
        hit = [x for x in rows if len(w) > 1 and w <= set(x[0]) | set(x[1])] or [x for x in rows if w == set(x[1])]
        if len({x[2] for x in hit}) > 1:
            hit = [x for x in hit if w == set(x[1])]
        if len({x[2] for x in hit}) == 1:
            return hit[0][2]
    for club, comps, first in HAND.get(name, []):
        if comp in comps and int(ss[0][:4]) >= first:
            return club
    return ""


# Squads outside the Premier League (squads.py, from ESPN's rosters): used only where nothing above places the card.
SQ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "squads.json")
SQUADS = json.load(open(SQ, encoding="utf-8")) if os.path.exists(SQ) else {}
LEAGUES = {"EFL": "eng.2 eng.3 eng.4", "La Liga": "esp.1", "Bundesliga": "ger.1", "Serie A": "ita.1", "Ligue 1": "fra.1", "MLS": "usa.1",
           "Scottish football": "sco.1", "UEFA club football": "esp.1 ger.1 ita.1 fra.1 por.1 ned.1 sco.1"}
SQUAD_CLUBS = {}
for v in SQUADS.values():
    for rows in v.values():
        for r in rows:
            SQUAD_CLUBS[" ".join(words(re.sub(r" (FC|AFC)$", "", r[2])))] = r[2]
WHO = {}      # (season, league) -> {name words: clubs}
for year, v in SQUADS.items():
    for lg, rows in v.items():
        m = WHO.setdefault((year, lg), {})
        for shown, full, club in rows:
            for n in (shown, full):
                m.setdefault(frozenset(words(n)), set()).add(club)


# Mid-season movers: the squad list has their later club, these sets show the earlier one (checked on the photos, 29 Dec 2026).
SET_CLUB = {("BARRY BANNAN", "2025-26 PANINI EFL STICKER COLLECTION"): "Sheffield Wednesday",
            ("KESHI ANDERSON", "2025-26 PANINI EFL STICKER COLLECTION"): "Birmingham City",
            ("ZAK VYNER", "2025-26 PANINI ETERNITY EFL SOCCER"): "Bristol City",
            ("BEN WILES", "2025-26 PANINI ETERNITY EFL SOCCER"): "Huddersfield Town",
            ("ANDY COOK", "2025-26 PANINI ETERNITY EFL SOCCER"): "Bradford City"}


def squad_club(name, st):
    """The club for a player outside the Premier League data: only a whole-name match (two words or more) at one club."""
    comp, y = st[3], st[1]
    team = SQUAD_CLUBS.get(" ".join(words(re.sub(r" (FC|F\.C\.|AFC|A\.F\.C\.)$", "", name, flags=re.I))))
    if team:
        return team                  # a club crest or team card
    w = frozenset(words(name))
    if comp not in LEAGUES or not y or len(w) < 2 or name in SKIP or re.search(r"LOST ROOKIES|SELECAO|LEGEND|HERITAGE", st[0], re.I):
        return ""
    ys = [y[:4]] if "-" in y else [str(int(y) - 1), y]
    hits = {c for yr in ys for lg in LEAGUES[comp].split() for c in WHO.get((yr, lg), {}).get(w, ())}
    return hits.pop() if len(hits) == 1 else ""


def maker(s):
    if "PANINI" in s: return "Panini"
    if "TOPPS" in s or "MERLIN" in s or "BOWMAN" in s: return "Topps"
    if "FUTERA" in s: return "Futera"
    if "LEAF" in s: return "Leaf"
    if "UPPER DECK" in s: return "Upper Deck"
    return "Other"


# Subgrades, version and population, read from ACE cert pages by get_details.py (optional)
DET = {}
DP = sys.argv[3] if len(sys.argv) > 3 else "details.jsonl"
if os.path.exists(DP):
    for line in open(DP, encoding="utf-8"):
        r = json.loads(line)
        if "err" not in r:
            DET[str(r["c"])] = r
have = {f[:-5] for f in os.listdir(THUMBS)} if os.path.isdir(THUMBS) else set()
if os.path.exists("linked.txt"):  # newer slabs: the photo is on ACE, we keep no copy
    have |= set(open("linked.txt").read().split())
# when each slab first appeared in the gallery, carried over from the last build (for "Recently added")
ADDED = {}
if os.path.exists("data.json"):
    ADDED = {str(i[0]): i[11] for i in json.load(open("data.json", encoding="utf-8"))["items"] if len(i) > 11}
NOW = int(datetime.datetime.now().timestamp())
sets, players, items, left = {}, {}, [], collections.Counter()
for r in csv.DictReader(open(SRC, encoding="utf-8")):
    c, raw = r["cert"], " ".join(r["card_name"].replace("’", "'").split())
    if r["sport_guess"] != "soccer" and c not in FORCE_IN:
        left[r["sport_guess"]] += 1
        continue
    if raw in NOT_FOOTBALL:
        left["not_football"] += 1
        continue
    s = " ".join(r["set"].replace("  ", " ").split())
    if s not in sets:
        # The scanner's file has no competition or club column: both are read from the words in the set name.
        sets[s] = [title(s), season(r["year"].strip()), maker(s), tag(COMP, s), "" if re.search(r"WORLD CUP|EURO 20", s) else tag(CLUB, s)]
    ks = []
    for p in re.split(r"\s*[/&]\s*", raw):
        p = ALIAS.get(p, p)
        if p and p not in ks:
            ks.append(p)
    ids = [players.setdefault(k, len(players)) for k in ks]
    st = sets[s]
    # club: 1 = named in the set, 2 = worked out from player and season
    cl = [st[4]] if st[4] else sorted({x for x in (SET_CLUB.get((k, st[0].upper())) or club_of(k, st) or squad_club(k, st) for k in ks) if x})
    if c in CERT_CLUB:
        cl = CERT_CLUB[c] if isinstance(CERT_CLUB[c], list) else [CERT_CLUB[c]]
    src = 0 if not cl else 1 if st[4] else 2
    items.append([int(c), title(raw, True), s, r["card_number"].strip(), r["language"].strip().title(),
                  GRADE_FIX.get(c, r["grade"].strip()), ids, 1 if c in have else 0, cl, src])
    r = DET.get(c)
    items[-1].append(r and [r.get("sg", []), " · ".join(x for x in (r.get("v"), r.get("x")) if x), r.get("pop"), r.get("hi"), r.get("lb", "")])
    items[-1].append(ADDED.get(c, NOW))
items.sort(key=lambda x: -x[0])
order = {s: i for i, s in enumerate(sets)}
for i in items:
    i[2] = order[i[2]]
out = {"built": datetime.date.today().strftime("%-d %b %Y") if os.name != "nt" else datetime.date.today().isoformat(), "sets": list(sets.values()), "players": [title(p, True) for p in players], "items": items}
j = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
with open("data.json", "w", encoding="utf-8") as f:
    f.write('{"built":%s,\n"sets":[\n%s\n],\n"players":%s,\n"items":[\n%s\n]}\n' % (
        j(out["built"]), ",\n".join(map(j, out["sets"])), j(out["players"]), ",\n".join(map(j, items))))
print(len(items), "slabs,", len(sets), "sets,", len(players), "names,", sum(i[7] for i in items), "with photo,", sum(bool(i[10]) for i in items), "with cert details. Left out:", dict(left))
exec(open("clubpages.py", encoding="utf-8").read())  # refresh the shareable club pages
