"""Cuts club badges out of card photos in the gallery, for the Clubs page: badges/<slug>.webp and badges.json.
Each cut was picked and checked by eye: cert, then centre and width as fractions of the photo, and any turn
needed for cards printed sideways. Clubs with no clear badge show initials. Badges belong to the clubs:
delete a line here (and its file) if a club objects. Usage: python3 badges.py"""
import io, json, re, unicodedata, urllib.request
from PIL import Image, ImageDraw

def slug(s):
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s.replace("'", "")).strip("-")

# positions were read off 4-wide contact sheets: x, y, width in sheet pixels, with the card's column and row
def at(cert, x, y, d, turn=0):
    col, row = int((x - 100) // 200), int(y // (1000 / 3))
    return cert, (x - 100 - 200 * col) / 200, (y - row * 1000 / 3) / (1000 / 3), d / 200, turn

CUTS = {
    "Argentina": at(1567166, 198, 170, 92), "Arsenal": at(1577724, 400, 525, 82), "Chelsea": at(1451102, 399, 1522, 128),
    "England": at(1544628, 200, 212, 72), "Everton": at(1530605, 199, 541, 122), "Leeds United": at(1723119, 199, 1522, 108),
    "Leicester City": at(1698932, 198, 1857, 126), "Liverpool": at(1555458, 199, 197, 140),
    "Manchester United": at(1706544, 200, 532, 112), "Middlesbrough": at(1726605, 598, 866, 134),
    "West Ham United": at(1490910, 598, 195, 128), "Huddersfield Town": at(1468152, 177, 1139, 42, -90),
    "West Bromwich Albion": at(1577221, 177, 1806, 44, -90), "Tottenham Hotspur": at(1707651, 147, 1538, 30, -90),
    "Paris Saint-Germain": at(1523894, 457, 1297, 32, -90), "Aston Villa": at(1428421, 457, 965, 32, -90),
    "Barcelona": at(1734097, 455, 627, 32), "Atletico Madrid": at(1698558, 144, 121, 32),
    "Bayern Munich": at(1671706, 454, 781, 36), "Benfica": at(1603507, 256, 1113, 30),
    "Bournemouth": at(1763580, 150, 1954, 38), "Brentford": at(1709431, 347, 283, 42),
    "Brighton & Hove Albion": at(1756690, 458, 627, 36), "Burnley": at(1440384, 455, 954, 40),
    "Coventry City": at(1740129, 147, 1288, 34), "Fulham": at(1793275, 148, 1622, 36), "Hull City": at(1802722, 147, 1954, 36),
    "Ipswich Town": at(1761008, 147, 282, 36), "Juventus": at(1657819, 254, 455, 36),
    "Manchester City": at(1488031, 657, 1118, 34), "Newcastle United": at(1702566, 146, 1780, 42),
    "Norwich City": at(1683633, 547, 122, 38), "Nottingham Forest": at(1579467, 655, 450, 32),
    "Real Madrid": at(1734121, 345, 955, 36), "Sheffield United": at(1657842, 744, 1622, 40),
    "Southampton": at(1682173, 253, 1929, 34), "Sunderland": at(1785881, 258, 627, 34),
    "Wolverhampton Wanderers": at(1695928, 455, 1115, 34),
}

if __name__ == "__main__":
    out = {}
    for club, (c, u, v, w, turn) in CUTS.items():
        url = f"https://collectible-images.ams3.cdn.digitaloceanspaces.com/public/collectible/{c}/{c}_front.webp"
        im = Image.open(io.BytesIO(urllib.request.urlopen(url, timeout=60).read())).convert("RGB")
        x, y, d = u * im.width, v * im.height, w * im.width
        cut = im.crop((round(x - d / 2), round(y - d / 2), round(x + d / 2), round(y + d / 2))).rotate(turn).resize((128, 128), Image.LANCZOS)
        cut.save(f"badges/{slug(club)}.webp", quality=88)
        out[club] = slug(club)
    json.dump(out, open("badges.json", "w"), separators=(",", ":"))
    print(len(out), "badges")
