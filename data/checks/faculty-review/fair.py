"""剔掉发版（基线往主干合）和同一批活被重复数的 PR，再比两段时间。只读。"""
import statistics as st,collections,datetime as dt,re
from size import A,B
REL=re.compile(r'^(feature/\d+\.x\.x|main|master|release.*)$')
def go(name,g):
    rel=[x for x in g if REL.match(x['b'])]; k=[x for x in g if not REL.match(x['b'])]
    h=[x['h'] for x in k if x['h'] is not None]; v=sorted(h)
    print(f"{name}：{len(g)} 个，发版 {len(rel)}，算活的 {len(k)}；第一个提交到合并中位 {st.median(h):.2f}，中间一半 {v[len(v)//4]:.2f}-{v[3*len(v)//4]:.2f}；代码行合计 {sum(x['c'] for x in k)}，单个 5000 内 {sum(x['c'] for x in k if x['c']<5000)}；有代码的 {sum(x['c']>0 for x in k)} 个，中位 {st.median([x['c'] for x in k if x['c']]):.0f} 行")
    for lo,hi in ((0,1),(1,100),(100,500),(500,10**9)):
        v=sorted(x['h'] for x in k if lo<=x['c']<hi and x['h'] is not None)
        if v: print(f'   代码 {lo}-{hi if hi<10**9 else "以上"}：{len(v)} 个，中位 {st.median(v):.2f} 小时，中间一半 {v[len(v)//4]:.2f}-{v[3*len(v)//4]:.2f}')
    d=collections.defaultdict(list)
    for x in k: d[x['m'].strftime('%m-%d')].append(x)
    print('   按天',{a:(len(b),round(st.median([x['h'] for x in b]),2)) for a,b in sorted(d.items())})
    return k
a=go('以前 12-01 到 12-05',A); b=go('现在 12-26 到 12-30',B)
print('以前 12-05 那天的',collections.Counter(x['r'] for x in a if x['m'].day==5))
for x in [x for x in a if x['m'].day==5][:14]: print('  ',x['r'],x['n'],x['c'],round(x['h'],2),x['b'][:30],x['t'][:50])
