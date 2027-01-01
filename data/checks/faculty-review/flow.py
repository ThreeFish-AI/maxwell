"""每件活从写验收到合并，每一段多久。只读。"""
import json,re,pathlib,datetime as dt,statistics as st,collections
from todone import P
H=pathlib.Path('/Users/cm.huang/.orca/bots/attention'); S=[r for r in json.load(open('sessions3.json')) if not r['sub']]
PR=json.load(open('prfiles.json')); L=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone().replace(tzinfo=None)
enc=lambda p:re.sub(r'[^A-Za-z0-9]','-',p)
def done(path):
    for l in open(path,errors='replace'):
        if 'worker_done' not in l: continue
        try: d=json.loads(l)
        except ValueError: continue
        c=(d.get('message') or {}).get('content')
        if d.get('type')=='assistant' and isinstance(c,list) and any(isinstance(x,dict) and x.get('type')=='tool_use' and 'worker_done' in json.dumps(x.get('input') or {}) for x in c): return L(d['timestamp'])
out=[]
for d in sorted((H/'data/loops').iterdir()):
    f=d/'ledger.jsonl'
    if not f.exists(): continue
    rows=[json.loads(x) for x in f.open()]; c=json.loads((d/'contract.json').read_text()); at=lambda r:dt.datetime.fromisoformat(r['at'][:19])
    chk=set(re.findall(r'data/checks/([\w-]+)/',c['check'])); wts={r['worktree'] for r in rows if r.get('worktree')}
    w=[r for r in S if r['kind']=='写验收' and any(f'data/checks/{x}' in r['body'][:6000] for x in chk)]
    m=sorted((r for r in S if r['kind'] in('动手（代码、文档、搬迁）','影响') and any(r['dir'].replace('~','-Users-cm-huang')==enc(x) for x in wts)),key=lambda r:r['t0'])
    j=[r for r in rows if r['kind']=='judge']; v=[r for r in rows if r['kind']=='review']
    names={pathlib.Path(x).name for x in wts}; pr=[p for ps in PR.values() for p in ps if any(p['headRefName'].endswith(n) for n in names) and L(p['mergedAt'])>dt.datetime.fromisoformat(c['created'][:19])]
    x=dict(t=d.name,created=dt.datetime.fromisoformat(c['created'][:19]),w0=min((L(r['t0']) for r in w),default=None),w1=next((done(r['path']) for r in sorted(w,key=lambda r:r['t0'])),None),m0=L(m[0]['t0']) if m else None,m1=done(m[0]['path']) if m else None,
      j0=at(j[0]) if j else None,j1=at(j[-1]) if j else None,v0=at(v[0]) if v else None,end=at([r for r in rows if r['kind'] in('judge','review')][-1]) if j else None,nj=len(j),nv=len(v),merged=L(min(pr,key=lambda p:p['mergedAt'])['mergedAt']) if pr else None,size=sum(p['additions']+p['deletions'] for p in pr[:1]))
    out.append(x)
h=lambda a,b:round((b-a).total_seconds()/3600,1) if a and b else None
print('任务                     写验收 立约到开工 动手 交活到判 判到首评 首评到定稿 定稿到合  合计  轮 改动行')
G=[]
for x in sorted(out,key=lambda x:x['created']):
    s0=x['w0'] if x['w0'] and x['w0']<x['created'] else x['created']; seg=[h(x['w0'],x['w1']) if x['w0'] else 0,h(x['created'],x['m0']),h(x['m0'],x['m1']),h(x['m1'],x['j0']),h(x['j0'],x['v0']),h(x['v0'],x['end']),h(x['end'],x['merged']),h(s0,x['merged'] or x['end'])]
    G.append((x,seg)); print(f"{x['created']:%m-%d %H} {x['t']:22}",*(f'{str(a):>7}' for a in seg),x['nj'],x['nv'],x['size'])
json.dump([(x['t'],str(x['created']),s,x['nj'],x['nv'],x['size']) for x,s in G],open('flow.json','w'),ensure_ascii=False)
for name,sel in (('全部',G),('12-26 到 12-28',[g for g in G if g[0]['created']<dt.datetime(2026,12,29)]),('12-29 起',[g for g in G if g[0]['created']>=dt.datetime(2026,12,29)])):
    print(name,len(sel),'件，各段中位（小时）',[ (round(st.median(v),1),len(v)) if (v:=[g[1][i] for g in sel if g[1][i] is not None and g[1][i]>=0]) else None for i in range(8)])
