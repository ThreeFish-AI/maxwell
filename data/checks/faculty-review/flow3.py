"""12-28 晚以后每件活的时间线，首尾相接切段，重叠的算给前一段。不含等主人看片的视频。只读。"""
import contextlib,io,datetime as dt,re,json
with contextlib.redirect_stdout(io.StringIO()):
    import flow
from flow import out,S,L,done
N=['写验收','脚本交了到开工','动手','交活到我判','判和首评','返工和再判','定稿到合并']
FIX_W=(dt.datetime(2026,12,29,22,14),dt.datetime(2026,12,29,23,12))
T=[0]*7; rows=[]
for x in sorted(out,key=lambda x:x['created']):
    if x['created']<dt.datetime(2026,12,28,18) or x['t'].startswith('s01-') or x['t'] in('reviewer-gate','faculty-icons'): continue
    if x['t']=='readme-home': x['w0'],x['w1']=FIX_W  # 按 data/checks/readme 会对到 leftovers-6 那段，改成它自己的
    if x['t']=='leftovers-6': x['m0'],x['m1']=x['created'],x['j0']  # 动手那段没被归进动手类，用立契约到第一次判定
    if not x['m0']:
        m=sorted((r for r in S if x['t'] in r['dir'] and r['kind'] not in('评审','写验收')),key=lambda r:r['t0'])
        if m: x['m0'],x['m1']=L(m[0]['t0']),done(m[0]['path'])
    t0=min(v for v in (x['w0'],x['created'],x['m0']) if v); b=[t0]
    for k in ('w1','m0','m1','j0','v0','end','merged'):
        v=x[k] or b[-1]; b.append(max(b[-1],v))
    if not x['w0']: b[1]=b[0]
    seg=[(b[i+1]-b[i]).total_seconds()/3600 for i in range(7)]
    rows.append((x['t'],[round(s,1) for s in seg],round(sum(seg),1),x['nj'],x['nv'],bool(x['m0']),bool(x['merged'])))
    for i,s in enumerate(seg): T[i]+=s
for r in rows: print(r)
print(len(rows),'件，合计',round(sum(T),1),'小时；',{n:f'{v:.1f}h {v/sum(T)*100:.0f}%' for n,v in zip(N,T)})
import statistics as st; print('每件合计中位',st.median([r[2] for r in rows]))
