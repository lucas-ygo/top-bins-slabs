#!/usr/bin/env python3
"""Squad lists outside the Premier League, from ESPN's public team rosters, so EFL and European cards get a club.

Usage: python3 squads.py   writes squads.json: {season start year: {league: [[name, full name, club]]}}"""
import json, unicodedata, urllib.request
from concurrent.futures import ThreadPoolExecutor

LEAGUES = "eng.2 eng.3 eng.4 sco.1 esp.1 ger.1 ita.1 fra.1 por.1 ned.1 usa.1".split()
YEARS = (2024, 2025, 2026)
OURS = {"AFC Bournemouth": "Bournemouth", "Ajax Amsterdam": "Ajax", "Internazionale": "Inter Milan"}
API = "https://site.api.espn.com/apis/site/v2/sports/soccer/"


def get(url):
    for attempt in (1, 2):
        try:
            return json.loads(urllib.request.urlopen(url, timeout=60).read())
        except Exception as e:
            err = e
    print("skipped", url, type(err).__name__)
    return {}


def plain(s):
    return unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode()


def roster(job):
    year, league, team = job
    club = OURS.get(team["displayName"], plain(team["displayName"]))
    d = get(f"{API}{league}/teams/{team['id']}/roster?season={year}")
    return year, league, [[a.get("displayName", ""), a.get("fullName", ""), club] for a in d.get("athletes", [])]


jobs = []
for year in YEARS:
    for league in LEAGUES:
        d = get(f"{API}{league}/teams?season={year}")
        try:
            jobs += [(year, league, t["team"]) for t in d["sports"][0]["leagues"][0]["teams"]]
        except (KeyError, IndexError):
            print("no teams", year, league)
out = {}
with ThreadPoolExecutor(6) as ex:
    for year, league, rows in ex.map(roster, jobs):
        out.setdefault(str(year), {}).setdefault(league, []).extend(rows)
json.dump(out, open("squads.json", "w"), ensure_ascii=False, separators=(",", ":"))
print({y: sum(map(len, v.values())) for y, v in out.items()})
