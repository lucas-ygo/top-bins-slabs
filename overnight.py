#!/usr/bin/env python3
"""Football history scan: ask ACE's API about every cert from 1,411,800 down to 189,000 and add the football slabs.

Runs for days, unattended (launchd, com.topbins.history). Uses no Claude. No images are stored: the site links to
ACE's photo (linked.txt). No eBay. The API limit (120 a minute) is shared with the Yu-Gi-Oh! scanner: this asks at
most 60 a minute, only from spare allowance, slows down and waits on any 429 (its own or the scanner's), and stops for good if ACE refuses the
token. Progress is kept in ../history/, so a crash or restart carries on where it left off.

  stop:  launchctl bootout gui/$(id -u)/com.topbins.history
  look:  tail ~/top-bins-daily/history/overnight.log"""
import fcntl, json, os, re, sys, time, urllib.error, urllib.request

import daily_update as D

HI, LO = 1_411_800, 189_000
TOP_RATE, LOW_RATE = 60, 15                    # calls a minute
SPARE = 45                                     # leave this much of each minute's allowance for the scanner
PUBLISH_EVERY = 3600
H = D.REPO.parent / "history"
STATE, FOUND = H / "scan_state.json", H / "found.jsonl"


def token():
    t = (D.SCANNER / "ace_api_token.txt").read_text().strip().splitlines()[0].strip()
    if t.lower().startswith("bearer "):
        t = t[7:]
    return t.strip().strip("\"' ")


def fetch(c):
    """(certificate or None, calls left this minute). Raises HTTPError for anything but 404."""
    q = urllib.request.Request(f"https://acegrading.com/api/v1/certification/{c}", headers={
        "Authorization": "Bearer " + token(), "Accept": "application/json", "User-Agent": "ace-ygo-gallery-scanner/1.0"})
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


def publish_found():
    """Publish everything found so far that the site doesn't have. Safe to repeat."""
    if not FOUND.exists():
        return
    have = D.site_rows()
    items = [json.loads(x) for x in FOUND.read_text(encoding="utf-8").splitlines() if x.strip()]
    new = {i["row"]["cert"]: i for i in items if i["row"]["cert"] not in have}
    if not new:
        return
    try:
        D.publish({c: i["row"] for c, i in new.items()}, {c: i["det"] for c, i in new.items()},
                  [c for c, i in new.items() if i["photo"]])
    except BaseException as e:                 # a failed push is tried again next hour; the finds are on disk
        D.log(f"publish failed: {type(e).__name__}: {str(e)[:200]}")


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
    rate, errors, c = 40, 0, st["next"]
    last_pub = last_log = last_check = last_trouble = time.time()
    seen429, asked_at_log = scanner_429s(), st["asked"]
    D.log(f"scanning from {c:,} down to {LO:,}")
    while c >= LO:
        now = time.time()
        if now - last_check > 20:
            last_check, latest = now, scanner_429s()
            if latest != seen429:
                seen429, rate, last_trouble = latest, max(LOW_RATE, rate - 20), now
                D.log(f"the Yu-Gi-Oh scanner was told to slow down: waiting 7 min, then {rate}/min")
                time.sleep(420)
        if rate < TOP_RATE and now - last_trouble > 1800:
            rate, last_trouble = min(TOP_RATE, rate + 10), now
        if now - last_log > 600:
            D.log(f"at {c:,}: {round((st['asked'] - asked_at_log) / (now - last_log) * 60)}/min, "
                  f"{st['asked']:,} checked, {st['football']:,} football")
            last_log, asked_at_log = now, st["asked"]
        if now - last_pub > PUBLISH_EVERY:
            save()
            publish_found()
            last_pub = time.time()
        if str(c) in skip:
            c -= 1
            continue
        start = time.time()
        try:
            d, left = fetch(c)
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
            D.log(f"cert {c}: {type(d).__name__}")
            time.sleep(600 if errors >= 10 else 10)       # offline or ACE down: wait, then try the same cert again
            continue
        errors = 0
        st["asked"] += 1
        if d:
            st["exist"] += 1
            row = row_for(c, d)
            if row:
                st["football"] += 1
                with open(FOUND, "a", encoding="utf-8") as f:
                    f.write(json.dumps({"row": row, "det": D.details(c, d), "photo": D.photo(str(c))}, ensure_ascii=False) + "\n")
        c -= 1
        st["next"] = c
        if st["asked"] % 50 == 0:
            save()
        if left < SPARE:
            time.sleep(20)                       # the scanner is busy: let it go first
        time.sleep(max(0, 60 / rate - (time.time() - start)))
    st["next"] = c
    save()
    publish_found()
    D.log(f"finished at {c:,}: {st['asked']:,} checked, {st['football']:,} football")


if __name__ == "__main__":
    main()
