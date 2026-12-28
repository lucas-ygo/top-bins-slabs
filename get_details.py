#!/usr/bin/env python3
"""Read subgrades, version and population from each slab's public ACE cert page.
Usage: python3 get_details.py data.json details.jsonl   (safe to stop and run again: it carries on)
One page at a time with a pause (GAP seconds, default 20). If ACE says slow down, it waits as long as ACE asks."""
import concurrent.futures as F, html, json, os, re, sys, threading, time, urllib.error, urllib.request

PARTS = ["Surface", "Centering", "Edges", "Corners"]
LABELS = {"Label": "lb", "Variant": "v", "Additional Information": "x"}
hold = [0.0]


def parse(t):
    a = t.find("Subgrades</h3>")
    b = t.find("Card Details</h3>") if "Card Details</h3>" in t else t.find("Card Details")
    text = lambda s: [html.unescape(x).strip() for x in re.sub(r"<[^>]+>", "\n", s).split("\n") if x.strip()]
    r = {}
    if a > 0:
        s = text(t[a:a + 6000])
        r["sg"] = [s[s.index(p) + 1] if p in s else "" for p in PARTS]
        if not all(re.fullmatch(r"\d+(\.\d)?", v) for v in r["sg"]):
            r["raw"] = s[:12]
            r["sg"] = []
    m = re.search(r'wire:snapshot="([^"]*totalPopulation[^"]*)"', t)
    if m:
        d = json.loads(html.unescape(m[1]))["data"]
        r["pop"], r["hi"], r["tot"] = d["sameGradeCount"], d["higherGradeCount"], d["totalPopulation"]
    s = text(t[b:t.find("Population Highlights")]) if b > 0 else []
    names = {"Label", "Name", "Release Year", "Set", "Number", "Language", "Variant", "Additional Information"}
    for i, x in enumerate(s[:-1]):
        if x in LABELS and s[i + 1] not in names:
            r.setdefault(LABELS[x], s[i + 1])
    return r


def one(c):
    err = ""
    for k in range(4):
        time.sleep(max(0, hold[0] - time.time()))
        try:
            q = urllib.request.Request(f"https://acegrading.com/cert/{c}", headers={"User-Agent": "Mozilla/5.0 (fan gallery cert reader)"})
            return {"c": c, **parse(urllib.request.urlopen(q, timeout=40).read().decode("utf-8", "replace"))}
        except urllib.error.HTTPError as e:
            err = str(e.code)
            if e.code == 404: break
            hold[0] = time.time() + max(int(e.headers.get("Retry-After") or 0), 30 * (k + 1))
        except Exception as e:
            err = type(e).__name__
            time.sleep(2 + 3 * k)
    return {"c": c, "err": err}


if __name__ == "__main__":
    src, out = sys.argv[1:3]
    done = set()
    if os.path.exists(out):
        done = {j["c"] for j in map(json.loads, open(out, encoding="utf-8")) if "err" not in j}
    todo = [i[0] for i in json.load(open(src))["items"] if i[0] not in done]
    limit = float(os.environ.get("SECONDS", "1e9")); t0 = time.time(); n = bad = 0; it = iter(todo); lk = threading.Lock()
    with open(out, "a", encoding="utf-8") as f:
        streak, stop = [0], threading.Event()
        def work():
            global n, bad
            while time.time() - t0 < limit and not stop.is_set():
                with lk: c = next(it, None)
                if c is None: return
                r = one(c); time.sleep(float(os.environ.get("GAP", "20")))
                with lk:
                    n += 1; bad += "err" in r
                    f.write(json.dumps(r, ensure_ascii=False) + "\n"); f.flush()
                    streak[0] = streak[0] + 1 if "err" in r and r["err"] != "404" else 0
                    if streak[0] >= 8: stop.set()
        with F.ThreadPoolExecutor(1) as ex:
            for w in [ex.submit(work) for _ in range(1)]: w.result()
    if stop.is_set(): print("stopped: 8 pages in a row failed; ACE may be blocking this computer")
    print("read", n, "failed", bad, "left", len(todo) - n, "in", round(time.time() - t0), "s")
