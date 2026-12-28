#!/usr/bin/env python3
"""Work out which Premier League club a player was at in each season, from public Fantasy Premier League data.
Usage: python3 clubs.py fpl_folder   (files <season>_players_raw.csv and <season>_teams.csv from github.com/vaastav/Fantasy-Premier-League)
Writes clubs.json: {season: [[name words...], [short-name words...], club]}"""
import csv, glob, json, os, re, sys, unicodedata
FULL = {"Man City": "Manchester City", "Man Utd": "Manchester United", "Spurs": "Tottenham Hotspur", "Nott'm Forest": "Nottingham Forest",
        "Leeds": "Leeds United", "Leicester": "Leicester City", "Newcastle": "Newcastle United", "West Ham": "West Ham United", "Wolves": "Wolverhampton Wanderers",
        "Brighton": "Brighton & Hove Albion", "Norwich": "Norwich City", "Ipswich": "Ipswich Town", "Luton": "Luton Town", "Sheffield Utd": "Sheffield United",
        "West Brom": "West Bromwich Albion", "Hull": "Hull City", "Coventry": "Coventry City"}
CODE = {"97": "Cardiff City", "38": "Huddersfield Town", "110": "Stoke City", "80": "Swansea City", "88": "Hull City", "25": "Middlesbrough",
        "56": "Sunderland", "35": "West Bromwich Albion", "57": "Watford"}
TR = str.maketrans({"ø": "o", "Ø": "o", "ß": "ss", "ł": "l", "đ": "d", "ð": "d", "æ": "ae", "ı": "i", "þ": "th"})


def words(s):
    s = unicodedata.normalize("NFD", s.translate(TR))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return [w for w in re.split(r"[\s\-.]+", re.sub(r"['’]", "", s)) if w and w != "jr"]


if __name__ == "__main__":
    d = sys.argv[1]
    code = dict(CODE)
    for f in glob.glob(d + "/*_teams.csv"):
        if os.path.getsize(f) > 100:
            for r in csv.DictReader(open(f, encoding="utf-8")):
                code[r["code"]] = FULL.get(r["name"], r["name"])
    out = {}
    for f in sorted(glob.glob(d + "/*_players_raw.csv")):
        raw = open(f, "rb").read()
        try: t = raw.decode("utf-8")
        except UnicodeDecodeError: t = raw.decode("latin-1")
        out[os.path.basename(f)[:7]] = [[words(r["first_name"] + " " + r["second_name"] + " " + r.get("known_name", "")), words(r["web_name"]), code[r["team_code"]]]
                                        for r in csv.DictReader(t.splitlines()) if r.get("element_type") != "5"]
    json.dump(out, open("clubs.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print({k: len(v) for k, v in out.items()}, sorted(set(code.values())))
