import hashlib, json, sys
p = "docs/diagrams/maxwell--faculties/maxwell--faculties.json"; s = "docs/assets/architecture/maxwell/maxwell--faculties.finalize-summary.json"
d = json.load(open(p)); inside = int(sys.argv[1])
nodes = [dict(c, lane="eng" if i < inside else "foe") for i, c in enumerate(d["components"])]
json.dump({"diagram_type": "workflow", "nodes": nodes, "edges": d["connections"], "lanes": [{"id": "eng", "label": d["boundaries"][0]["label"]}, {"id": "foe", "label": "对抗目标"}]}, open(p, "w"), ensure_ascii=False)
r = json.load(open(s)); r["specification"]["sha256"] = hashlib.sha256(open(p, "rb").read()).hexdigest(); json.dump(r, open(s, "w"))
