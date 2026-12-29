"""Downloads club crests for the Clubs page from ESPN's public team lists: badges/<slug>.png and badges.json.
Crests are the clubs' trademarks. To take one down, add the club to REMOVED and run this again (it shows
initials instead). Usage: python3 badges.py"""
import io, json, os, re, shutil, unicodedata, urllib.request
from PIL import Image

REMOVED = set()
LEAGUES = "eng.1 eng.2 eng.3 eng.4 esp.1 ger.1 fra.1 ita.1 por.1 ned.1 fifa.world uefa.nations sco.1 usa.1 eng.5 esp.2 ger.2 ita.2".split()
NAMES = {"Ajax": "Ajax Amsterdam", "Bournemouth": "AFC Bournemouth", "Inter Milan": "Internazionale"}  # our name -> ESPN's

def fold(s):
    return unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", fold(s).replace("'", "")).strip("-")

def get(url):
    return urllib.request.urlopen(url, timeout=60).read()

teams = {}
for lg in LEAGUES:
    for t in json.loads(get(f"https://site.api.espn.com/apis/site/v2/sports/soccer/{lg}/teams"))["sports"][0]["leagues"][0]["teams"]:
        if t["team"].get("logos"):
            teams.setdefault(fold(t["team"]["displayName"]), t["team"]["logos"][0]["href"])

shutil.rmtree("badges", ignore_errors=True)
os.makedirs("badges")
out, missing = {}, []
for club in sorted({c for i in json.load(open("data.json", encoding="utf-8"))["items"] for c in i[8]}):
    url = teams.get(fold(NAMES.get(club, club)))
    if not url or club in REMOVED:
        missing.append(club)
        continue
    im = Image.open(io.BytesIO(get(url))).convert("RGBA")
    im = im.crop(im.getbbox())
    side = max(im.size)
    sq = Image.new("RGBA", (side, side))
    sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
    sq.resize((128, 128), Image.LANCZOS).save(f"badges/{slug(club)}.png", optimize=True)
    out[club] = slug(club)
json.dump(out, open("badges.json", "w"), separators=(",", ":"))
print(len(out), "crests; initials for:", ", ".join(missing) or "none")
