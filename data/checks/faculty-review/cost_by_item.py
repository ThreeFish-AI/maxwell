"""子会话花在哪；主会话花在哪（按工具和每天）；动手会话里等待与重试。只读。"""
import json, collections, pathlib, re, statistics as st
R = json.load(open("sessions3.json"))
top = {r["id"]: r for r in R if not r["sub"]}
par = collections.defaultdict(lambda: [0, 0.0])
for r in R:
    if not r["sub"]: continue
    m = re.search(r"/([0-9a-f-]{36})/", r["path"]); p = top.get(m.group(1)) if m else None
    k = p["kind"] if p else "找不到上级"; par[k][0] += 1; par[k][1] += r["usd"]
print("子会话按上级：", {k: (n, round(u)) for k, (n, u) in par.items()})
desc = collections.Counter(); dc = collections.Counter()
for r in R:
    if r["sub"]:
        h = re.sub(r"\s+", " ", r["body"])[:60]; desc[h] += 1; dc[h] += r["usd"]
for h, n in dc.most_common(25): print(f"  ${n:.1f} x{desc[h]} {h}")
print()
main = sorted([r for r in R if r["kind"] == "主会话/其他对话"], key=lambda r: -r["usd"])
for r in main: print(r["t0"][:16], r["t1"][:16], f'${r["usd"]:.0f}', "回复", r["msgs"], "压缩", r["comp"], {k: v for k, v in sorted(r["tools"].items(), key=lambda x: -x[1])[:6]})
