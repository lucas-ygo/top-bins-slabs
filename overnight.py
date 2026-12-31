#!/usr/bin/env python3
"""Football history scan: ask ACE's API about every cert from 1,411,800 down to 189,000 and add the football slabs.

Runs for days, unattended (launchd, com.topbins.history). Uses no Claude. No images are stored: the site links to
ACE's photo (linked.txt). No eBay. The API limit (120 a minute, per account whichever token) is shared with the Yu-Gi-Oh! scanner: this takes only
what the scanner is not using (both together aim for 108 a minute), slows down and waits on any 429 (its own or the scanner's), and stops for good if ACE refuses the
token. Progress is kept in ../history/, so a crash or restart carries on where it left off.

Certs sent in on the site jump the queue: the topic they are posted to is read once a minute, the cert is checked
next and, if it is football, so are the certs around it (a customer's cards are numbered in a row), then published
straight away. After the history scan ends the script stays running for these.

  stop:  launchctl bootout gui/$(id -u)/com.topbins.history
  look:  tail ~/top-bins-daily/history/overnight.log"""
import fcntl, json, os, re, sys, time, urllib.error, urllib.request

import daily_update as D

HI, LO = 1_411_800, 189_000
TOP_RATE, LOW_RATE = 108, 6                   # calls a minute
BUDGET = 108                                   # this scan and the scanner together; the rest of the 120 is headroom
PUBLISH_EVERY, BAR_EVERY = 600, 3600          # finds go up every 10 minutes; with none, the progress bar hourly
H = D.REPO.parent / "history"
STATE, FOUND = H / "scan_state.json", H / "found.jsonl"
ALL = H / "all"       # ACE's whole answer for every cert asked, football or not, so none ever needs asking again


def fetch(c):
    """(certificate or None, calls left this minute). Raises HTTPError for anything but 404."""
    q = urllib.request.Request(f"https://acegrading.com/api/v1/certification/{c}", headers={
        "Authorization": "Bearer " + D.token(), "Accept": "application/json", "User-Agent": "ace-ygo-gallery-scanner/1.0"})
    try:
        with urllib.request.urlopen(q, timeout=30, context=D.CTX) as res:
            left = int(res.headers.get("x-ratelimit-remaining") or 120)
            d = json.load(res)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None, int(e.headers.get("x-ratelimit-remaining") or 120)
        raise
    d = d.get("data", d)
    return (d if str(d.get("certification_number")) == str(c) else None), left


class Pacer:
    """Takes only what the scanner leaves. ACE's "calls left this minute" falls by one for each of ours; anything
    more is the scanner's. Its recent rate comes off the budget, and near the end of the
    allowance this waits, keeping back what the scanner is likely to use before the minute turns over."""

    def __init__(self):
        self.seen, self.prev, self.began = [], None, 0       # seen: (seconds, calls by others)

    def after(self, now, left, ceiling):
        """Seconds from the start of the call just made to the start of the next one."""
        if self.prev:
            then, was = self.prev
            if left > was:                                   # a new minute's allowance: nothing to compare with
                self.began = now
            elif now - then < 30:
                self.seen.append((now, now - then, max(0, was - left - 1)))
        self.prev = (now, left)
        self.seen = [x for x in self.seen if now - x[0] <= 20]
        def rate(secs):                                      # the scanner's calls a second, lately
            xs = [x for x in self.seen if now - x[0] <= secs]
            span = sum(x[1] for x in xs)
            return sum(x[2] for x in xs) / span if span > 2 else None
        long, short = rate(20), rate(4)
        others = 1.6 if long is None else max(long, short or 0)      # not known yet: assume it is busy
        mine = max(LOW_RATE, min(ceiling, BUDGET - others * 60))
        reserve = others * max(0, 60 - (now - self.began)) + 10
        return max(60 / mine, 3 if left < reserve else 0)


def scanner_429s():
    """How many times the Yu-Gi-Oh! scanner has logged being told to slow down (its last such line)."""
    try:
        lines = [x for x in (D.SCANNER / "api_log.txt").read_text(errors="replace").splitlines() if "429 rate limit" in x]
        return lines[-1] if lines else ""
    except OSError:
        return ""


def row_for(c, d):
    col = d.get("collectible") or {}
    s = D.norm(col.get("set_name") or "")
    if col.get("tcg") != "Football" or D.NEVER.search(s) or not s or not col.get("name"):
        return None
    lead = re.match(r"\d{4}(-\d{2,4})?", s)
    return {"cert": str(c), "card_name": D.norm(col["name"]), "set": s,
            "year": lead[0] if lead else str(col.get("set_release_date") or "")[:4],
            "card_number": (col.get("number") or "").upper(), "language": (col.get("language") or "").upper(),
            "grade": str(d.get("grade")), "sport_guess": "soccer"}


LEADS = "ygo-slab-leads-de80f655be"          # where the site sends submitted certs (shared with the Yu-Gi-Oh! site)
NEAR, FAR = 10, 30                           # certs checked each side of a football one; never further than FAR


def read_leads(st):
    """Put newly submitted certs at the back of the priority queue. Each entry is [cert, the submitted cert]."""
    seen = st.setdefault("leads_seen", [])
    for host in ("https://ntfy.envs.net", "https://ntfy.mzte.de"):
        try:
            with urllib.request.urlopen(f"{host}/{LEADS}/json?poll=1&since=12h", timeout=20, context=D.CTX) as res:
                lines = res.read().decode("utf-8", "replace").splitlines()
        except Exception as e:
            continue
        for line in lines:
            try:
                m = json.loads(line)
                hit = re.match(r"\s*(\d{6,7})(?!\d)", m.get("message") or "")
            except ValueError:
                continue
            if m.get("event") != "message" or not hit or m["id"] in seen:
                continue
            seen.append(m["id"])
            st.setdefault("queue", []).append([int(hit[1]), int(hit[1])])
            D.log(f"submitted: {hit[1]}, checking it next")
    del seen[:-1000]


def around(st, c, origin, known):
    """c is a football card: queue the certs beside it that we don't have."""
    queued = {q[0] for q in st["queue"]}
    for n in (c + d * side for d in range(1, NEAR + 1) for side in (1, -1)):
        if abs(n - origin) <= FAR and n not in queued and str(n) not in known:
            st["queue"].append([n, origin])
            queued.add(n)


def publish_found():
    """Publish everything found so far that the site doesn't have. Safe to repeat."""
    have = D.site_rows()
    items = [json.loads(x) for x in FOUND.read_text(encoding="utf-8").splitlines() if x.strip()] if FOUND.exists() else []
    new = {i["row"]["cert"]: i for i in items if i["row"]["cert"] not in have}
    try:
        D.publish({c: i["row"] for c, i in new.items()}, {c: i["det"] for c, i in new.items()},
                  [c for c, i in new.items() if i["photo"]])
    except BaseException as e:                 # a failed push is tried again next hour; the finds are on disk
        D.log(f"publish failed: {type(e).__name__}: {str(e)[:200]}")


def record(c, d):
    """One line per cert: {"c": number, "t": when, "d": ACE's answer, or null if there is no such cert}."""
    ALL.mkdir(exist_ok=True)
    with open(ALL / f"{c // 100000}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"c": c, "t": int(time.time()), "d": d}, ensure_ascii=False, separators=(",", ":")) + "\n")


def waiting():
    """Is there a find the site doesn't have yet?"""
    if not FOUND.exists():
        return False
    have = D.site_rows()
    return any(json.loads(x)["row"]["cert"] not in have for x in FOUND.read_text(encoding="utf-8").splitlines() if x.strip())


def main():
    H.mkdir(exist_ok=True)
    lock = open(H / "lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return D.log("already running")
    st = json.loads(STATE.read_text()) if STATE.exists() else {"next": HI, "asked": 0, "exist": 0, "football": 0}

    def save():
        tmp = STATE.with_suffix(".tmp")
        tmp.write_text(json.dumps(st))
        os.replace(tmp, STATE)

    skip = set(D.site_rows())
    try:
        skip |= {c for c, r in D.scanner_rows().items() if int(c) <= HI and D.NEVER.search(D.norm(r["Set"]))}
    except OSError as e:
        D.log(f"scanner file not readable: {e}")
    rate, errors, c, pacer = TOP_RATE, 0, st["next"], Pacer()
    last_pub = last_full = last_log = last_check = last_trouble = time.time()
    seen429, asked_at_log = scanner_429s(), st["asked"]
    D.log(f"scanning from {c:,} down to {LO:,}")
    st.setdefault("queue", [])
    known, last_leads, urgent = set(), 0, False      # urgent: a submitted or nearby find is waiting to go up
    while True:
        now = time.time()
        if now - last_leads > 60:
            last_leads, before = now, len(st["queue"])
            read_leads(st)
            if len(st["queue"]) > before:
                known = set(D.site_rows())
                save()
        if urgent and not st["queue"]:
            save()
            publish_found()
            last_pub = last_full = time.time()
            urgent = False
        if now - last_check > 20:
            last_check, latest = now, scanner_429s()
            if latest != seen429:
                seen429, rate, last_trouble = latest, max(LOW_RATE, rate - 20), now
                D.log(f"the Yu-Gi-Oh scanner was told to slow down: waiting 7 min, then {rate}/min")
                time.sleep(420)
        if rate < TOP_RATE and now - last_trouble > 600:
            rate, last_trouble = min(TOP_RATE, rate + 10), now
        if now - last_log > 600:
            D.log(f"at {c:,}: {round((st['asked'] - asked_at_log) / (now - last_log) * 60)}/min, "
                  f"{st['asked']:,} checked, {st['football']:,} football")
            last_log, asked_at_log = now, st["asked"]
        if now - last_pub > PUBLISH_EVERY:
            save()
            if waiting() or now - last_full > BAR_EVERY:
                publish_found()
                last_full = time.time()
            last_pub = time.time()
        ask, origin = st["queue"][0] if st["queue"] else (None, None)
        if ask is None:
            if c < LO:
                time.sleep(20)                                   # history done: only submitted certs from now on
                continue
            if str(c) in skip:
                c -= 1
                continue
            ask = c
        elif str(ask) in known:                                  # already on the site
            st["queue"].pop(0)
            around(st, ask, origin, known) if ask == origin else None
            continue
        start = time.time()
        try:
            d, left = fetch(ask)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                D.log(f"ACE refused (HTTP {e.code}): stopping for good, nothing is worked around")
                break
            if e.code == 429:
                wait = max(int(e.headers.get("Retry-After") or 60), 60) + 300
                rate, last_trouble = max(LOW_RATE, rate - 20), time.time()
                D.log(f"ACE said slow down: waiting {wait}s, then {rate}/min")
                time.sleep(wait)
                continue
            d, left, errors = e, 120, errors + 1
        except Exception as e:
            d, left, errors = e, 120, errors + 1
        if isinstance(d, Exception):
            D.log(f"cert {ask}: {type(d).__name__}")
            time.sleep(600 if errors >= 10 else 10)       # offline or ACE down: wait, then try the same cert again
            continue
        errors = 0
        st["asked"] += 1
        record(ask, d)
        if d:
            st["exist"] += 1
            row = row_for(ask, d)
            if row:
                st["football"] += 1
                with open(FOUND, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"row": row, "det": D.details(ask, d), "photo": D.photo(str(ask))}, ensure_ascii=False) + "\n")
        if origin is None:
            c -= 1
            st["next"] = c
        else:
            st["queue"].pop(0)
            if d and row_for(ask, d):
                known.add(str(ask))
                around(st, ask, origin, known)
                urgent = True
        if st["asked"] % 50 == 0:
            save()
        time.sleep(max(0, pacer.after(time.time(), left, rate) - (time.time() - start)))


if __name__ == "__main__":
    main()
