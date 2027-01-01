"""合并后又被 fix 的比例，两段时间用一样长的观察期；每件活花多少。只读。"""
import json,datetime as dt,re,statistics as st,collections
from size import D,L,lines,CODE,SKIP,A,B
from fair import REL
ALL=[dict(r=r,n=p['number'],t=p['title'],b=p['headRefName'],m=L(p['mergedAt']),f={q for q,n in lines(r,p) if CODE.search(q) and not SKIP.search(q)}) for r,ps in D.items() for p in ps if p.get('mergedAt') and not REL.match(p['headRefName'])]
FIX=re.compile(r'^(fix|hotfix|bugfix)\b',re.I)
def rate(g,days,until):
    n=k=0
    for x in g:
        if REL.match(x['b']) or x['m']+dt.timedelta(days=days)>until: continue
        f=next(y['f'] for y in ALL if y['r']==x['r'] and y['n']==x['n'])
        if not f: continue
        n+=1; k+=any(y['r']==x['r'] and y['n']!=x['n'] and FIX.match(y['t']) and x['m']<y['m']<=x['m']+dt.timedelta(days=days) and y['f']&f for y in ALL)
    return k,n,f'{k/n*100:.0f}%' if n else None
now=dt.datetime(2026,12,31,0,10)
for d in (0.5,1,2,3,5): print(d,'天内 以前',rate(A,d,dt.datetime(2026,12,25)),'现在',rate(B,d,now))
O=[r for r in json.load(open('old.json')) if '2026-11-30T16'<=r['t0']<'2026-12-05T16']
print('以前五天美元',round(sum(r['usd'] for r in O)),'段',len(O),'主会话',sum(not r['sub'] for r in O))
S=json.load(open('sessions3.json')); print('现在五天美元',round(sum(r['usd'] for r in S)),'段',len(S), S[0]['t0'],S[-1]['t0'])
rv=[r for r in O if 'evolution-e2e' in r['dir']]; print('其中技能评测的',len(rv),round(sum(r['usd'] for r in rv)))
