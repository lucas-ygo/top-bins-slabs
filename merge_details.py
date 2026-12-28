#!/usr/bin/env python3
"""Put the subgrades, version and population from details.jsonl into data.json (no CSV needed)."""
import json

det = {}
for line in open("details.jsonl", encoding="utf-8"):
    r = json.loads(line)
    if "err" not in r:
        det[r["c"]] = r
d = json.load(open("data.json", encoding="utf-8"))
for i in d["items"]:
    r = det.get(i[0])
    if r:
        del i[10:]
        i.append([r.get("sg", []), " · ".join(x for x in (r.get("v"), r.get("x")) if x), r.get("pop"), r.get("hi")])
j = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":"))
with open("data.json", "w", encoding="utf-8") as f:
    f.write('{"built":%s,\n"sets":[\n%s\n],\n"players":%s,\n"items":[\n%s\n]}\n' % (
        j(d["built"]), ",\n".join(map(j, d["sets"])), j(d["players"]), ",\n".join(map(j, d["items"]))))
print(sum(len(i) > 10 for i in d["items"]), "of", len(d["items"]), "slabs have cert details")
