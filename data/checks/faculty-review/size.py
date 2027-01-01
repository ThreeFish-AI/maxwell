"""两段时间合进基线的 PR：按改动大小对着比第一个提交到合并的时长；再按会话算从开口到合并。只读。"""
import json,statistics as st,datetime as dt,collections,re
L=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone().replace(tzinfo=None)
D=json.load(open('prfiles.json')); D2=json.load(open('prlines.json'))
CODE=re.compile(r'\.(py|ts|tsx|js|jsx|mjs|css|sh|toml|yml|yaml|sql)$')
SKIP=re.compile(r'(^|/)(docs/assets|docs/diagrams|corpus|data)/|pnpm-lock|uv\.lock')
def lines(r,p):
    q=next((q for q in D2.get(r,[]) if q['number']==p['number']),None); f=(q or p)['files']
    f=f.get('nodes') if isinstance(f,dict) else f
    out=[]
    for x in f or []:
        if isinstance(x,dict): out.append((x['path'],x.get('additions',0)+x.get('deletions',0)))
        elif isinstance(x,(list,tuple)): out.append((x[0],x[1]))
    return out
A=[];B=[]
for r,ps in D.items():
    for p in ps:
        if not p.get('mergedAt'): continue
        m=L(p['mergedAt']); f=lines(r,p)
        x=dict(r=r,n=p['number'],t=p['title'],b=p['headRefName'],m=m,f=L(p['first']) if p.get('first') else None,c=sum(n for q,n in f if CODE.search(q) and not SKIP.search(q)),has=bool(f),nc=p.get('ncommit'))
        x['h']=(m-x['f']).total_seconds()/3600 if x['f'] else None
        if dt.datetime(2026,12,1)<=m<dt.datetime(2026,12,6): A.append(x)
        if dt.datetime(2026,12,26)<=m<dt.datetime(2026,12,31): B.append(x)
if __name__=='__main__':
    for name,g in (('以前',A),('现在',B)):
        h=[x['h'] for x in g if x['h'] is not None]
        print(name,len(g),'个；有文件清单的',sum(x['has'] for x in g),'；第一个提交到合并中位',round(st.median(h),2),'；代码行中位',st.median([x['c'] for x in g]),'；只算有代码的中位',st.median([x['c'] for x in g if x['c']]),'；代码行合计(单个5000内)',sum(x['c'] for x in g if x['c']<5000),dict(collections.Counter(x['r'] for x in g)))
        for lo,hi in ((0,1),(1,100),(100,500),(500,10**9)):
            v=sorted(x['h'] for x in g if lo<=x['c']<hi and x['h'] is not None)
            if v: print(f'   代码 {lo}-{hi if hi<10**9 else "以上"} 行：{len(v)} 个，中位 {st.median(v):.2f} 小时，中间一半 {v[len(v)//4]:.2f}-{v[3*len(v)//4]:.2f}')
        d=collections.defaultdict(list)
        for x in g: d[x['m'].strftime('%m-%d')].append(x)
        print('   按天',{k:(len(v),round(st.median([x['h'] for x in v if x['h'] is not None]),2),st.median([x['c'] for x in v])) for k,v in sorted(d.items())})
