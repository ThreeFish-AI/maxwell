import json, re, collections, statistics as st
R = json.load(open("sessions2.json"))
def kind(r):
    b, f = r["body"], r["first"]
    if r["sub"]: return "子会话"
    h = b[:700]
    if "automation run" in f[:200]:
        return "定时·巡检" if "巡检" in h else "定时·简报" if "简报" in h else "定时·每周" 
    if not r["worker"]:
        if "试跑" in h or "下面 10 个问题" in h or "两份成品" in h or r["mins"] < 2: return "测评试跑"
        return "主会话/其他对话"
    if "reviewer.md" in h or "护道人" in h[:80] or "只读看稿" in h: return "评审"
    if "验收脚本" in h[:500] and re.search(r"只写(验收)?脚本|只验不改|写一份验收脚本|新建一个验收脚本|先写好|写验收脚本|三个验收脚本|只写验收脚本", h): return "写验收"
    if "慧眼" in h[:80] or "只读核查" in h: return "查资料"
    if "喉舌" in h[:80] or r["main"] == "influence": return "影响"
    return "动手（代码、文档、搬迁）"
for r in R: r["kind"] = kind(r)
json.dump(R, open("sessions3.json","w"), ensure_ascii=False)
g = collections.defaultdict(list)
for r in R: g[r["kind"]].append(r)
print(f'{"类":<22}{"段":>4}{"美元":>9}{"中位$":>7}{"中位分":>7}{"总时":>7}{"压缩":>5}{"工具错":>6}{"峰值k中位":>9}')
for k, v in sorted(g.items(), key=lambda x: -sum(r["usd"] for r in x[1])):
    paid = [r["usd"] for r in v if r["usd"]]
    print(f'{k:<22}{len(v):>4}{sum(r["usd"] for r in v):>9.0f}{st.median(paid or [0]):>7.1f}{st.median(r["mins"] for r in v):>7.0f}{sum(r["mins"] for r in v)/60:>7.0f}{sum(r["comp"] for r in v):>5}{sum(r["errs"] for r in v):>6}{st.median(r["peak"] for r in v)/1000:>9.0f}')
print()
mc = collections.Counter()
for r in R:
    for m, n in r["models"].items(): mc[m] += n
print(mc)
# models by day
d = collections.defaultdict(collections.Counter)
for r in R:
    for m, n in r["models"].items(): d[r["t0"][:10]][m] += n
for k in sorted(d): print(k, dict(d[k]))
