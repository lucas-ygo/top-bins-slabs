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


# Slabs that had no club, read off the card photos (29-30 Dec 2026). One photo per player, set and card group.
for club_, certs in [
    ("AC Milan", "1063068 1262887 1396890 1414608 1416050 1416051 1421761 1422640 1425245 1425696 1459213 1459217 1459254 1460549 1460553 1460574 1466017 1467634 1470576 1470579 1470581 1477760 1477761 1495557 1509605 1529106 1540027 1540164 1562387 1568135 1632605 1651784 1654096 1688676 1695687 1697127 1707844 1714133 1723122 1726267 1771578 1785234"),
    ("AS Monaco", "1421838 1609335 1734025 1778870 218835 907301"),
    ("AS Roma", "1332312 1460542 1543851 1595454 1706890 1734009"),
    ("Ajax", "1440301 1739490"),
    ("Al Nassr", "1737905"),
    ("Arsenal", "1202599 1202603 1377485 1387630 1390310 1391993 1394745 1404943 1405002 1405906 1416233 1421552 1422268 1436875 1440380 1446178 1449885 1463272 1463612 1463636 1464403 1481127 1484803 1490135 1501696 1509036 1516580 1523789 1523790 1548659 1548660 1551496 1566916 1590690 1591716 1595728 1597945 1598125 1598132 1613218 1613222 1623669 1623670 1642422 1659731 1660730 1667234 1686917 1695863 1697198 1705109 1712217 1714787 1723071 1727163 1727189 1727574 1731504 1747230 1758757 1758758 1780427 1780899 1789526 1799795 1803767 1803768 1808278 1808280 500834"),
    ("Aston Villa", "1439499 1440378 1440888 1510247 1523872 1603757 1625240 1648559 1705671 1747899"),
    ("Atalanta", "1651793 1665202"),
    ("Athletic Club", "1595950"),
    ("Atletico Madrid", "1405902 1410933 1410934 1410935 1410936 1410937 1429722 1459215 1463283 1509803 1545156 1548860 1661464 210125 859987"),
    ("Augsburg", "1438346"),
    ("Barcelona", "1048825 1093268 1265696 1378237 1382588 1387895 1387904 1390688 1390689 1390690 1390691 1390692 1391054 1391864 1391984 1391985 1392156 1393770 1393771 1393776 1393829 1398500 1401904 1402341 1407220 1410938 1410939 1410940 1410941 1410942 1411440 1414358 1416109 1416110 1422716 1424998 1426611 1431211 1431212 1431213 1431214 1431215 1431216 1431217 1432603 1436881 1436898 1438003 1438670 1445988 1450460 1450468 1450537 1451081 1451085 1451093 1452992 1453641 1456226 1456227 1459241 1460554 1461368 1463270 1464669 1464693 1464701 1464733 1468478 1469079 1475936 1486610 1490464 1498402 1506448 1507536 1507815 1509889 1516526 1524021 1524330 1526116 1526117 1527032 1527035 1531488 1538013 1539059 1539349 1540023 1540030 1540054 1540077 1540143 1540184 1543641 1544531 1544620 1545090 1545093 1547807 1547977 1548840 1550289 1551800 1551801 1561991 1562331 1563007 1564441 1567364 1569194 1569195 1571355 1584903 1584904 1596934 1603152 1604098 1604650 1604836 1609280 1617607 1618200 1618224 1624384 1624385 1624976 1629753 1629756 1629758 1632646 1632666 1637333 1639233 1644465 1646404 1651776 1655231 1658450 1659238 1661601 1661604 1661605 1661606 1661611 1663177 1667005 1675174 1677173 1686623 1687678 1688669 1691217 1694301 1695565 1695568 1695688 1695870 1697126 1697128 1697821 1702595 1702914 1705617 1707324 1711902 1713445 1714135 1714511 1716563 1721543 1723042 1723059 1731874 1731875 1731876 1731877 1731880 1731881 1732968 1734033 1734150 1739487 1747469 1753422 1755763 1756771 1759076 1761375 1762490 1762629 1765235 1766372 1771710 1772916 1777252 1782544 1786080 1786082 1789842 1802296 1811876 1820781 205350 231824 237540 237541 267691 283975 634913 654013 797434 860091"),
    ("Bayern Munich", "1390693 1390694 1390695 1390696 1390697 1459252 1486242 1550481 1706866 1728998 1731598 1733986 1733988 1734099 1779582 953000"),
    ("Benfica", "1424997"),
    ("Birmingham City", "1455211 1507077 1508900 1703159"),
    ("Bologna", "1524221"),
    ("Bolton Wanderers", "1421553"),
    ("Borussia Dortmund", "1393041 1407808 1438804 1500826 1508940 1562462 1564585 1631847 1635271 1653860 1653861 1665224 1703416 1733982 1734004 1734101 1739477 1740670"),
    ("Bournemouth", "1550013"),
    ("Brentford", "1416240"),
    ("Bristol City", "1149262 1485498 1485499 1485502"),
    ("Burnley", "1543871"),
    ("Cardiff City", "1702760 1702761"),
    ("Chelsea", "1096156 1378368 1378370 1378371 1387532 1387533 1392259 1393028 1394613 1394614 1394615 1397606 1397608 1405178 1408475 1408476 1408478 1410981 1430981 1431197 1431200 1439498 1441596 1443569 1450540 1451092 1451094 1451099 1451100 1451109 1453904 1457212 1457213 1459269 1460540 1462871 1464152 1464949 1466119 1472444 1477758 1481137 1483401 1485090 1489662 1500068 1500069 1508455 1515892 1515982 1518006 1533811 1539172 1541036 1547352 1547627 1547961 1550011 1550451 1550971 1552292 1552293 1552296 1555602 1558038 1561148 1561149 1561153 1562298 1562313 1567067 1567068 1578782 1591721 1591757 1595026 1595029 1597065 1608003 1608004 1608005 1618836 1618837 1623108 1623110 1625894 1625895 1625896 1625897 1648568 1650987 1651001 1665381 1682555 1687447 1691666 1691667 1691668 1692743 1708973 1709008 1710543 1711466 1713433 1713444 1714134 1720241 1727590 1733834 1733841 1740122 1751722 1767545 1767547 1793434 1793498 1793499 1793501 1797934 1797937 1797939 1797940 1797942 1797943"),
    ("Club Brugge", "1508920 1508922 1508923"),
    ("Crystal Palace", "1393768 1490934 1503196 1518112 1542910 1550972 1608922 1659807 1678360 1678361 1690056 1690058 1714176 1723123"),
    ("Derby County", "1046444 1046448 1393055 1393056 1393057 1393059 1393060 1393061 1393062 1393063 1393064 1393087 1393121 1393122 1393123 1393124 1482267 1527073 1527077 1527080 1735613 1754634 1754636 1754639"),
    ("Eintracht Frankfurt", "1459270"),
    ("Everton", "1119868 1405921 1424670 1435961 1439172 1440391 1452156 1466359 1525957 1530604 1550016 1607240 1607241 1752428 1782536"),
    ("FC Copenhagen", "1384317 1384321 1384322 1661566"),
    ("FC Porto", "1536494 1772920"),
    ("Flamengo", "1734018"),
    ("Fulham", "1393410 1518158 1566906 1574891 1690059"),
    ("Genk", "1377509 1391028 1391029 1396891 1411439 1425296 1444386 1444387 1450554 1459210 1459236 1459260 1464721 1501787 1530705 1540049 1540195 1558490 1616678 1630101 1651801 1651805 1666617 1812968"),
    ("Genoa", "1581862"),
    ("Huddersfield Town", "1379964 1421437 1524196"),
    ("Hull City", "1442391 1442392 1442394 1442395 1442396 1442397 1442399 1715899 1731888 1731889 1731890"),
    ("Inter Milan", "1388666 1393856 1405139 1411443 1439349 1452991 1453371 1459196 1459230 1460545 1460550 1464405 1464410 1464713 1464915 1490132 1513980 1513982 1526109 1533956 1543149 1564587 1606691 1651803 1653387 1701258 1706885 1707565 1738937 1739670 1801303 1801304"),
    ("Ipswich Town", "1476029 1586788"),
    ("Jagiellonia Bialystok", "1486438 1516847 1734002 1734148"),
    ("Juventus", "1247708 1396593 1396607 1396625 1416055 1416056 1416057 1416058 1416059 1433579 1444417 1450466 1459237 1463251 1482742 1509600 1528044 1540059 1540060 1540070 1540167 1623395 1628907 1651779 1695685 457613 823410"),
    ("Lazio", "1459249 1539068"),
    ("Leicester City", "1393071 1393072 1393073 1393074 1398497 1461870 1563338 1607500 1697285"),
    ("Liverpool", "1108087 1116642 1190249 1273484 1377463 1382228 1390884 1393814 1394575 1396601 1410721 1421313 1424851 1432606 1433591 1440763 1446205 1446217 1449893 1453217 1453774 1455167 1459100 1462898 1464905 1464906 1470845 1486596 1487764 1487765 1487767 1487768 1487772 1487773 1498403 1515773 1516603 1524109 1540156 1540183 1541065 1544503 1544504 1550973 1550975 1550977 1555469 1555493 1561477 1562194 1562268 1562316 1570732 1571741 1572923 1572925 1578164 1578165 1597871 1597873 1597878 1597883 1597887 1597898 1597920 1597921 1597922 1597924 1597949 1597959 1597974 1598018 1598074 1598096 1607197 1610447 1610448 1623160 1623408 1623409 1633344 1643361 1645089 1648578 1654966 1654967 1654970 1654971 1655194 1660336 1662025 1665200 1665374 1666710 1666833 1667807 1667808 1667811 1681662 1681666 1681684 1681712 1686530 1686532 1687210 1687476 1688407 1694860 1696919 1697308 1698557 1700259 1702317 1702510 1703436 1704488 1707768 1710661 1711426 1712781 1713699 1713703 1714457 1721545 1722149 1722151 1723649 1727579 1732970 1732991 1755783 1758918 1777093 1785882 1790243 1790247 1790249 1790255 1800082 1801804 1802254 1811870 630364"),
    ("Mainz 05", "1333951 1416191 1659564"),
    ("Manchester City", "1124624 1271026 1273486 1377508 1382236 1393844 1396642 1398948 1420234 1424660 1425267 1440344 1459247 1470568 1470589 1506470 1510249 1539185 1539186 1541069 1547994 1550010 1550012 1550070 1550979 1551798 1562327 1562382 1562463 1589642 1590829 1605526 1609707 1626117 1627803 1630855 1630856 1642566 1703264 1703439 1743818"),
    ("Manchester United", "1034972 1065803 1245416 1294103 1377452 1377462 1377505 1379981 1392836 1393840 1394680 1394797 1396370 1398493 1401885 1405904 1410722 1412855 1412856 1412857 1418773 1421045 1421814 1428383 1432159 1434186 1436876 1439496 1440399 1440964 1443968 1449901 1450481 1450484 1450564 1451544 1451558 1451559 1452157 1453469 1454613 1456620 1461020 1461315 1463062 1471712 1471713 1475718 1481124 1481134 1487782 1501403 1501476 1503315 1505223 1507295 1509040 1510468 1510469 1514215 1515654 1518803 1524229 1530725 1535059 1535145 1544173 1550018 1550976 1558285 1562297 1562314 1569252 1577986 1581478 1585316 1585495 1590832 1590849 1591718 1600516 1613080 1613435 1616408 1616676 1616682 1630273 1633346 1642529 1642530 1642647 1646278 1654250 1657428 1657429 1657430 1657431 1657432 1657435 1657436 1659122 1659740 1690057 1690948 1690956 1695571 1696854 1700423 1702553 1702554 1702555 1703433 1703437 1704167 1706531 1706534 1706537 1706541 1708787 1710005 1710663 1710664 1710796 1715018 1723096 1723109 1726313 1726726 1728540 1728926 1731508 1739491 1740106 1745646 1745647 1749498 1759531 1759533 1771571 1772370 1773122 1780426 1811664 260861 903922"),
    ("Marseille", "1459220 1556637 1618823"),
    ("Middlesbrough", "1393027 1393413 1393414 1393417 1393419 1393420"),
    ("Millwall", "1393070 1438695 1438696 1438697 1438698 1438699 1438701 1438702 1438732 1438733 1602687 1602716 1602719 1702558"),
    ("Napoli", "1392261 1406890 1421751 1491621 1609331 878694"),
    ("Newcastle United", "1027457 1377481 1395044 1396591 1397010 1398332 1411401 1421550 1436899 1439494 1440321 1440402 1440957 1450486 1451244 1491761 1492194 1541148 1589517 1603756 1697307 1697310 1697312 1700268 1702548 1702560 1702562 1710084 1710085 1710086 1710087 1710088 1710089 1710090 1710091 1710092 1723030 1728942 1733977 1747471 1755704 1801406 645051"),
    ("Norwich City", "1524202 1524203 1524204 1524215 1524216"),
    ("Nottingham Forest", "1377480 1393021 1550311 1725742 1807043"),
    ("Oldham Athletic", "1410038 1498716"),
    ("Olympiacos", "1393766"),
    ("Orlando City SC", "1444323 1585296 1605592"),
    ("Oxford United", "1506347 1709063"),
    ("PAOK", "1683630"),
    ("PSV Eindhoven", "1508759 1544475 1544476 1552304 1739486"),
    ("Palmeiras", "1394767 1558271 1558277 1607889 1724220 1724222 233302"),
    ("Paris Saint-Germain", "1029523 1107473 1378147 1390683 1390684 1390685 1390686 1390687 1398479 1411441 1416060 1416061 1416062 1416063 1416064 1424661 1431751 1459227 1466065 1488505 1502221 1512425 1516843 1539348 1552305 1556635 1584627 1659147 1688677 1698567 1722150 1740675 1740676 1784784 1811875"),
    ("Plymouth Argyle", "1694866 1694877"),
    ("Port Vale", "1509033 1548237 1548238"),
    ("Portsmouth", "1506449 1572093"),
    ("RB Leipzig", "1416213"),
    ("RB Salzburg", "1425782 1488501 1502217 1632640 1632641"),
    ("Rangers", "1429917 1440963 1490102 1490103 1623568 1626105 1694538 1694539 1694541 1694547 1697309 1705108 1705110 1705112 1739228 1740677 258175"),
    ("Real Madrid", "1026306 1029859 1214665 1222037 1388662 1391058 1391860 1392851 1393838 1396610 1396634 1397605 1398487 1425771 1428388 1431188 1431723 1431754 1435657 1438002 1439440 1440623 1440634 1440644 1450541 1456233 1459212 1459218 1459267 1460569 1464720 1475966 1482550 1497684 1508489 1508941 1509804 1512540 1516838 1523357 1525795 1529111 1531489 1531490 1531492 1533750 1540024 1540044 1547473 1547474 1547963 1550292 1552543 1552610 1552619 1552649 1556638 1563005 1563011 1564762 1597397 1623400 1642413 1661603 1665234 1667320 1685981 1687648 1688460 1700151 1703302 1703303 1703304 1703305 1703310 1708335 1714219 1725740 1726540 1732956 1734027 1734028 1734051 1734056 1734066 1734088 1734091 1734093 1734094 1734111 1738066 1739485 1746543 1749450 1749452 1755708 1761013 1782545 1784782 1802264 1802295 849514"),
    ("Sevilla", "1394673 1681994"),
    ("Sheffield United", "1561378 1657845"),
    ("Sheffield Wednesday", "1411430 1704523"),
    ("Southampton", "1393026 1393037 1393038 1393039 1393115 1393447 1394358 1396632 1396792 1539392 1550014 1653812 1653818 1659119"),
    ("Sporting CP", "1416111 1486204 292662"),
    ("St. Pauli", "1723598"),
    ("Stade Rennais", "1405739 1440757"),
    ("Stoke City", "1393034 1594368"),
    ("Strasbourg", "1551651"),
    ("Sunderland", "1393030 1439497 1548028 1562321"),
    ("Tottenham Hotspur", "1065527 1065534 1381608 1393020 1394366 1394371 1396600 1410080 1466296 1506526 1526112 1541906 1544175 1544536 1545499 1547415 1547416 1547417 1549088 1549647 1559323 1561645 1561646 1562384 1701390 1714215 1714217 1743815 1751254 1763986"),
    ("West Bromwich Albion", "1393044 1419631 1443499 1443501 1443505 1443506 1506374 1524173 1524174 1557179 1577218 1577224 1577227 1596206 1625219 1625220 1625224 1718086 1732143 1732150 1732151 1732152 1732153 1732154 1732156 1792259 1792262 1798886 1798887 1798890"),
    ("West Ham United", "1202062 1393384 1462890 1464460 1481123 1623614 1654098 1665199 1708625 1712576 1761391 1770606"),
    ("Wolverhampton Wanderers", "1065500"),
]:
    for c in certs.split():
        CERT_CLUB[c] = [club_]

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
