#!/usr/bin/env python3
"""Turn eBay UK sold search results into sales.json (the Sales tab). Rows come from sold_collect.js.

A sale is kept only if the cert number on its first photo is a football slab and the player's name agrees with the
title, the same checks as for_sale.py. Sales add up over time, because eBay removes old sold pages.

  python3 sold.py raw.json [--known-only]
raw.json: [{"id", "t" (title), "p" (GBP), "d" (YYYY-MM-DD sold), "ty" ("auction", "offer" or "fixed"), "img", "paid" (1 = accepted Best Offer price read off the item page)}]"""
import datetime, fcntl, json, pathlib, subprocess, sys, time

import daily_update as D
import for_sale as F


def matched(rows, certs, have):
    out = []
    for r in rows:
        c = next((c for c in certs.get(r["id"], []) if c in have and F.agrees(have[c], r["t"])), 0)
        if c and r.get("p", 0) > 0 and r.get("d"):
            out.append({"id": r["id"], "t": " ".join(r["t"].split())[:140], "p": round(r["p"], 2), "c": c, "d": r["d"], "ty": "paid" if r.get("paid") else r.get("ty", "fixed")})
    return out


def read(name):
    f = D.REPO / name
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"t": 0, "a": []}


def write(name, data):
    (D.REPO / name).write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def publish(found):
    with open(D.REPO.parent / "git.lock", "w") as gl:
        fcntl.flock(gl, fcntl.LOCK_EX)
        for attempt in range(4):
            D.sync()
            sales = {x["id"]: x for x in read("sales.json")["a"]}
            for x in found:
                # a later run that skipped the item page only has the listed price: keep the accepted one
                if not (sales.get(x["id"], {}).get("ty") == "paid" and x["ty"] != "paid"):
                    sales[x["id"]] = x
            # what a buyer told us they paid (id "buyer-<cert>") beats eBay's sold page for the same sale: after an
            # accepted offer the page can still show the listed price
            for x in found:
                b = sales.get(f"buyer-{x['c']}")
                if b and abs((datetime.date.fromisoformat(x["d"]) - datetime.date.fromisoformat(b["d"])).days) <= 3:
                    sales.pop(x["id"], None)
            write("sales.json", {"t": int(time.time()), "a": sorted(sales.values(), key=lambda x: x["d"], reverse=True)})
            # a listing we only remember from an earlier check, now known sold, leaves For sale
            live = read("listings.json")
            live["a"] = [x for x in live["a"] if not (x.get("u") and x["id"] in sales)]
            write("listings.json", live)
            D.git("add", "sales.json", "listings.json")
            D.git("commit", "-q", "-m", f"Sales: {len(sales)} eBay UK sold listings\n\nCo-Authored-By: Claude Sonnet 5.6 <noreply@anthropic.com>")
            try:
                D.git("push", "-q", "origin", "HEAD:main")
                return D.log(f"pushed sales.json: {len(found)} matched this time, {len(sales)} in total")
            except subprocess.CalledProcessError as e:
                D.log(f"push failed: {(e.stderr or '').strip()[-200:]}")
                time.sleep(15)
    raise SystemExit("could not push sales.json")


def main():
    rows = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    if not rows:
        return D.log("no sold rows; nothing changed")
    F.WORK.mkdir(parents=True, exist_ok=True)
    certs = F.read_certs(rows)
    D.log(f"{sum(bool(certs.get(r['id'])) for r in rows)} of {len(rows)} sold listings show a cert number")
    if "--known-only" not in sys.argv:
        F.add_unknown(rows, certs, F.gallery())
    publish(matched(rows, certs, F.gallery()))


if __name__ == "__main__":
    main()
