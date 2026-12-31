#!/usr/bin/env python3
"""Once a day: add the football slabs the Yu-Gi-Oh scanner has seen since the last run, then publish.

Reads the scanner's all_certs.csv (never writes to it). A card counts when ACE's API says its game is "Football"
(American Football, Sidemen, darts and so on have other labels or are filtered out). Only new certs are looked up,
slowly, because the API limit is shared with the scanner. Run from its own clone: it resets to origin/main first.

  python3 daily_update.py             update and push
  python3 daily_update.py --dry-run   show what it would look up, change nothing
Environment: SCANNER_DIR (folder with all_certs.csv and ace_api_token.txt)."""
import collections, csv, fcntl, io, json, os, pathlib, re, ssl, subprocess, sys, time, urllib.error, urllib.request

REPO = pathlib.Path(__file__).resolve().parent
SCANNER = pathlib.Path(os.environ.get("SCANNER_DIR", pathlib.Path.home() / "Documents" / "ACE Yu-Gi-Oh Scraper"))
STATE = REPO.parent / "state.json"
CTX = ssl.create_default_context(cafile="/etc/ssl/cert.pem") if os.path.exists("/etc/ssl/cert.pem") else None
CDN = "https://collectible-images.ams3.cdn.digitaloceanspaces.com/public/collectible/"
GAP, FLOOR = 2.0, 60        # one API call every 2 s; wait if the shared 120/min has fewer than FLOOR left
COLUMNS = ["cert", "card_name", "set", "year", "card_number", "language", "grade", "sport_guess"]
# Sets with these words are never asked about.
NEVER = re.compile(r"POKEMON|SIDEMEN|DARTS|BASKETBALL|BASEBALL|FORMULA|\bF1\b|\bWWE\b|MARVEL|DISNEY|STAR WARS|\bUFC\b|HOCKEY|RUGBY|CRICKET")


def log(*a):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)


def norm(s):
    return " ".join(s.upper().split())


def token():
    """The football scripts' own ACE token if there is one (beside the repo, never in it), else the scanner's."""
    f = REPO.parent / "ace_api_token.txt"
    t = (f if f.exists() else SCANNER / "ace_api_token.txt").read_text().strip().splitlines()[0].strip()
    if t.lower().startswith("bearer "):
        t = t[7:]
    return t.strip().strip("\"' ")


def api(cert):
    """The certificate from ACE, or None if there is no such cert / it could not be read."""
    q = urllib.request.Request(f"https://acegrading.com/api/v1/certification/{cert}", headers={
        "Authorization": "Bearer " + token(), "Accept": "application/json",
        "User-Agent": "ace-ygo-gallery-scanner/1.0"})
    for attempt in range(3):
        time.sleep(GAP)
        try:
            with urllib.request.urlopen(q, timeout=30, context=CTX) as res:
                left = int(res.headers.get("x-ratelimit-remaining") or 120)
                d = json.load(res)
            if left < FLOOR:
                time.sleep(30)
            d = d.get("data", d)
            return d if str(d.get("certification_number")) == str(cert) else None
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise SystemExit(f"ACE refused the API token (HTTP {e.code}); nothing changed")
            if e.code == 404:
                return None
            if e.code == 429:
                wait = max(int(e.headers.get("Retry-After") or 60), 60) + 300
                log(f"ACE said slow down: waiting {wait}s")
                time.sleep(wait)
        except Exception as e:
            log(f"cert {cert}: {type(e).__name__}")
            time.sleep(10)
    return None


def details(c, d):
    """One details.jsonl line, in the same shape as get_details.py writes."""
    col = d.get("collectible") or {}
    sg = [d.get(k) for k in ("surface_grade", "centering_grade", "edges_grade", "corners_grade")]
    r = {"c": int(c), "sg": [] if None in sg else [str(v) for v in sg]}
    rep, g = col.get("collectible_population_report") or {}, d.get("grade")
    at = lambda n: (rep.get(f"grade_{n}") or 0) + (rep.get(f"qualifier_{n}") or 0)
    every = (rep.get("total") or 0) + (rep.get("qualifier_total") or 0)
    if rep and g == "A":
        r["pop"], r["hi"], r["tot"] = 0, 0, every
    elif rep and isinstance(g, int):
        r["pop"], r["hi"], r["tot"] = at(g), sum(at(n) for n in range(g + 1, 11)), every
    for key, val in (("lb", (d.get("label_name") or "").title()), ("v", col.get("variant")), ("x", col.get("additional_information"))):
        if val and str(val).strip():
            r[key] = str(val).strip()
    return r


def photo(c):
    """True if ACE has a front photo. The site links to it, so nothing is stored; the cert goes in linked.txt."""
    if (REPO / "thumbs" / f"{c}.webp").exists():
        return True
    try:
        q = urllib.request.Request(f"{CDN}{c}/{c}_front.webp", method="HEAD")
        urllib.request.urlopen(q, timeout=40, context=CTX).close()
        return True
    except Exception as e:
        log(f"no photo for {c}: {type(e).__name__}")
        return False


def git(*a):
    return subprocess.run(["git", "-C", str(REPO), *a], check=True, capture_output=True, text=True, timeout=600).stdout


def sync():
    git("fetch", "-q", "origin", "main")
    git("reset", "-q", "--hard", "origin/main")


def site_rows():
    with open(REPO / "certs.csv", encoding="utf-8", newline="") as f:
        return {r["cert"]: r for r in csv.DictReader(f)}


def scanner_rows():
    """Latest good, non-Yu-Gi-Oh row per cert in the scanner's export (read only)."""
    last = {}
    with open(SCANNER / "all_certs.csv", encoding="utf-8", errors="replace", newline="") as f:
        for r in csv.DictReader(f):
            last[r["cert"]] = r
    return {c: r for c, r in last.items() if c.isdigit() and r.get("status") == "ok" and r.get("is_yugioh") == "0" and r.get("Name") and r.get("Set")}


def save(state):
    STATE.write_text(json.dumps(state, indent=1))


def alert_club(certs, club="Leeds United", topic_file="ntfy_topic"):
    """Phone alert through ntfy when new slabs go up: one summary per publish, for one club or (club=None) all of
    them. The topic name lives in a file beside the clone, not in this public repo; no file, no alert. Never stops
    a publish."""
    try:
        topic = (REPO.parent / topic_file).read_text().strip()
        d = json.loads((REPO / "data.json").read_text(encoding="utf-8"))
        hits = [i for i in d["items"] if str(i[0]) in certs and (club is None or club in i[8])]
        if not topic or not hits:
            return
        lines = [f"{' / '.join(d['players'][p] for p in i[6])}, ACE {i[5]} (#{i[0]})" for i in hits[:8]]
        if len(hits) > 8:
            lines.append(f"and {len(hits) - 8} more")
        site = "https://lucas-ygo.github.io/top-bins-slabs/"
        req = urllib.request.Request("https://ntfy.sh/" + topic, data="\n".join(lines).encode(), headers={
            "Title": f"{len(hits)} new {club + ' ' if club else ''}slab{'s' if len(hits) > 1 else ''}",
            "Click": site + (f"#cert-{hits[0][0]}" if len(hits) == 1 else "#club-leeds-united" if club else "")})
        urllib.request.urlopen(req, timeout=20, context=CTX).read()
        log(f"alert sent: {len(hits)} {club or 'new'}")
    except FileNotFoundError:
        pass
    except Exception as e:
        log(f"alert failed: {type(e).__name__}")


def publish(rows, det, photos):
    """Add the new cards on top of the latest site and push. Retries if someone else pushed meanwhile."""
    gl = open(REPO.parent / "git.lock", "w")             # for_sale.py publishes from the same clone
    fcntl.flock(gl, fcntl.LOCK_EX)
    for attempt in range(4):
        sync()
        have = site_rows()
        new = [r for c, r in rows.items() if c not in have]
        with open(REPO / "certs.csv", "a", encoding="utf-8", newline="") as f:
            csv.DictWriter(f, COLUMNS, lineterminator="\r\n" if b"\r\n" in (REPO / "certs.csv").read_bytes()[:200] else "\n").writerows(new)
        with open(REPO / "details.jsonl", "a", encoding="utf-8") as f:
            f.write("".join(json.dumps(det[r["cert"]], ensure_ascii=False) + "\n" for r in new if r["cert"] in det))
        with open(REPO / "linked.txt", "a", encoding="utf-8") as f:
            f.write("".join(f"{c}\n" for c in photos))
        state = REPO.parent / "history" / "scan_state.json"   # how far the older-cert scan has got, for the site's bar
        if state.exists():
            (REPO / "scan.json").write_text(json.dumps({"next": json.loads(state.read_text())["next"], "t": int(time.time())}))
        out = subprocess.run([sys.executable, "build.py", "certs.csv", "thumbs", "details.jsonl"], cwd=REPO, check=True, capture_output=True, text=True, timeout=600).stdout
        log(out.strip()[:400])
        git("add", "certs.csv", "details.jsonl", "data.json", "club", "linked.txt", "scan.json")
        if not git("status", "--porcelain", "--untracked-files=no").strip():
            return log("nothing to publish")
        git("commit", "-q", "-m", f"Daily update: {len(new)} new football slabs\n\nCo-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>")
        try:
            git("push", "-q", "origin", "HEAD:main")
            alert_club({r["cert"] for r in new})
            alert_club({r["cert"] for r in new}, None, "ntfy_topic_all")
            return log(f"pushed {len(new)} new football slabs, {len(photos)} photos")
        except subprocess.CalledProcessError as e:
            log(f"push failed (try {attempt + 1}): {(e.stderr or '').strip()[-200:]}")
            time.sleep(20)
    raise SystemExit("could not push; it will try again next run")


def main(dry):
    lock = open(REPO.parent / "lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return log("already running")
    if not dry:
        with open(REPO.parent / "git.lock", "w") as gl:
            fcntl.flock(gl, fcntl.LOCK_EX)
            sync()
    have, scan = site_rows(), scanner_rows()
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    verdict, rejected, nophoto = state.setdefault("sets", {}), set(state.setdefault("rejected", [])), state.setdefault("nophoto", [])

    seen = collections.defaultdict(collections.Counter)     # sets already on the site
    years = {}
    for r in have.values():
        seen[norm(r["set"])][r["sport_guess"]] += 1
        years[norm(r["set"])] = r["year"]
    football = {s for s, c in seen.items() if c.most_common(1)[0][0] == "soccer"}
    new = {c: r for c, r in scan.items() if c not in have and c not in rejected and not NEVER.search(norm(r["Set"]))}
    unknown = {}
    for c, r in new.items():
        s = norm(r["Set"])
        if s not in seen and s not in verdict:
            unknown.setdefault(s, c)
    log(f"{len(scan)} non-Yu-Gi-Oh certs in the scan; {len(unknown)} unfamiliar sets to check")
    if dry:
        return log(f"{sum(norm(r['Set']) in football for r in new.values())} new certs in sets already known to be football")

    for n, (s, c) in enumerate(unknown.items(), 1):          # one card per unfamiliar set tells us its game
        d = api(c)
        if d:
            verdict[s] = (d.get("collectible") or {}).get("tcg") or ""
        if n % 50 == 0:
            save(state)
            log(f"checked {n}/{len(unknown)} sets")
    save(state)
    football |= {s for s, t in verdict.items() if t == "Football"}

    rows, det, photos = {}, {}, []
    todo = sorted((c for c, r in new.items() if norm(r["Set"]) in football), key=int)
    log(f"{len(todo)} new certs to look up")
    for c in todo:
        r, d = new[c], api(c)
        if not d:
            continue                                         # tried again next run
        col = d.get("collectible") or {}
        if col.get("tcg") != "Football":
            state["rejected"].append(c)
            continue
        s = norm(r["Set"])
        lead = re.match(r"\d{4}(-\d{2,4})?", s)
        rows[c] = {"cert": c, "card_name": r["Name"], "set": r["Set"], "year": years.get(s) or (lead[0] if lead else str(col.get("set_release_date") or "")[:4]),
                   "card_number": r.get("Number", ""), "language": r.get("Language", ""), "grade": r.get("Grade", ""), "sport_guess": "soccer"}
        det[c] = details(c, d)
        if photo(c):
            photos.append(c)
        else:
            nophoto.append(c)
    for c in list(nophoto):                                  # photos ACE did not have last time
        if c not in photos and photo(c):
            photos.append(c)
    log(f"{len(rows)} new football cards found")
    if rows or photos:
        publish(rows, det, photos)
    state["nophoto"] = [c for c in dict.fromkeys(nophoto) if c not in photos]
    save(state)
    log("done")


if __name__ == "__main__":
    main("--dry-run" in sys.argv)
