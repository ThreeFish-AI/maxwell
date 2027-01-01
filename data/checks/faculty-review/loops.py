import json, pathlib, datetime as dt, collections, statistics as st
L = pathlib.Path("/Users/cm.huang/.orca/bots/attention/data/loops")
P = lambda s: dt.datetime.fromisoformat(s)
tot = collections.Counter(); rows = []
for d in sorted(L.iterdir()):
    f = d/"ledger.jsonl"
    if not f.exists(): continue
    r = [json.loads(x) for x in f.read_text().split("\n") if x.strip()]
    j = [x for x in r if x["kind"]=="judge"]; v = [x for x in r if x["kind"]=="review"]
    ok = [x for x in v if x["result"]=="已评"]
    cost = max([x["total"] for x in r if x["kind"]=="cost" and "total" in x], default=0) + sum(x.get("add",0) for x in r if x["kind"]=="cost")
    c = json.loads((d/"contract.json").read_text())
    span = (P(r[-1]["at"])-P(c["created"][:19])).total_seconds()/3600 if r else 0
    rc = sum(x["kind"]=="recheck" for x in r)
    rows.append(dict(name=d.name, repo=pathlib.Path(c["repo"]).name, j=[x["result"] for x in j], s=[(x["score"], x["met"]) for x in ok], un=len(v)-len(ok), rc=rc, cost=cost, span=span, first=c["created"]))
for x in sorted(rows, key=lambda x: x["first"]):
    print(f'{x["first"][5:16]} {x["name"]:<22}{x["repo"]:<14} 判{len(x["j"])} {"".join({"通过":"✓","不通过":"✗","作废":"废"}.get(k,"?") for k in x["j"]):<9} 评{len(x["s"])} {" ".join(f"{a}{"+" if b else "-"}" for a,b in x["s"]):<34} 未评{x["un"]} 改验收{x["rc"]} ${x["cost"]:.0f} {x["span"]:.1f}h')
print(len(rows))
rev = [x for x in rows if x["s"]]
print("有评审", len(rev), "首评过", sum(x["s"][0][0]>=85 and x["s"][0][1] for x in rev), "评审次数", sum(len(x["s"]) for x in rev))
print("首判通过", sum(bool(x["j"]) and x["j"][0]=="通过" for x in rows), "/", sum(bool(x["j"]) for x in rows), "改过验收", sum(x["rc"]>0 for x in rows), "作废", sum(x["j"].count("作废") for x in rows))
