"""主会话和 worker 的钱花在哪：按 token 种类拆（重读上下文、写缓存、输出）；主会话按上下文大小分段。只读。"""
import json, collections, importlib.util, re, pathlib
src = open("sessions.py").read().split("rows = []")[0]
ns = {}; exec(src, ns); PRICE = ns["PRICE"]
def parts(model, u):
    p = next((v for k, v in PRICE.items() if model.startswith(k)), None)
    if not p: return None
    w = u.get("cache_creation") or {}; h = w.get("ephemeral_1h_input_tokens", 0)
    return dict(新输入=u.get("input_tokens", 0)*p[0]/1e6, 写缓存=((u.get("cache_creation_input_tokens", 0)-h)*p[1]+h*p[2])/1e6, 重读=u.get("cache_read_input_tokens", 0)*p[3]/1e6, 输出=u.get("output_tokens", 0)*p[4]/1e6)
R = [r for r in json.load(open("sessions3.json"))]
G = collections.defaultdict(collections.Counter); BIG = collections.Counter(); BIGN = collections.Counter()
for r in R:
    seen = {}
    for l in open(r["path"], errors="replace"):
        try: d = json.loads(l)
        except ValueError: continue
        m = d.get("message") or {}
        if d.get("type") == "assistant" and isinstance(m, dict) and m.get("usage"): seen[m.get("id") or d.get("uuid")] = (m.get("model", ""), m["usage"])
    for mo, u in seen.values():
        q = parts(mo, u)
        if not q: continue
        G[r["kind"]].update(q)
        if r["usd"] > 600:
            ctx = u.get("input_tokens", 0)+u.get("cache_read_input_tokens", 0)+u.get("cache_creation_input_tokens", 0)
            b = "<100k" if ctx < 1e5 else "100-200k" if ctx < 2e5 else "200-300k" if ctx < 3e5 else "300k+"
            BIG[b] += sum(q.values()); BIGN[b] += 1
for k, c in sorted(G.items(), key=lambda x: -sum(x[1].values())):
    s = sum(c.values()) or 1; print(f"{k:16} ${s:6.0f} ", {a: f"{v/s:.0%}" for a, v in c.most_common()})
print("最大那段主会话按上下文大小：", {k: (BIGN[k], round(BIG[k])) for k in ("<100k", "100-200k", "200-300k", "300k+")})
