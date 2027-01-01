"""每段 worker 会话从开工到第一次交活（worker_done）用了多久，其中停着（两条记录隔 15 分钟以上）多久。只读。"""
import json,re,datetime as dt,statistics as st,concurrent.futures as cf,collections
def P(s): return dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone()
R=[r for r in json.load(open('sessions3.json')) if not r['sub'] and r['kind'] in ('动手（代码、文档、搬迁）','写验收','影响','评审')]
def one(r):
    t0=last=None; idle=0; done=None
    for l in open(r['path'],errors='replace'):
        try: d=json.loads(l)
        except ValueError: continue
        if d.get('type') not in('assistant','user') or not d.get('timestamp'): continue
        t=P(d['timestamp']); t0=t0 or t
        if last and (t-last).total_seconds()>900: idle+=(t-last).total_seconds()
        last=t
        c=(d.get('message') or {}).get('content')
        if d['type']=='assistant' and isinstance(c,list):
            for x in c:
                if isinstance(x,dict) and x.get('type')=='tool_use' and 'worker_done' in json.dumps(x.get('input') or {}): done=t
        if done: break
    return r['kind'],r['t0'][:10],(done-t0).total_seconds()/60 if done else None,idle/60,re.sub(r'\s+',' ',r['body'])[:0]+(re.search(r'data/checks/([\w-]+)',r['body']) or re.search(r'workspaces/[\w-]+/([\w-]+)',r['dir'].replace('-orca-workspaces-','workspaces/x/')) or [None,'?'])[1]
if __name__=='__main__':
    with cf.ProcessPoolExecutor(8) as ex: G=list(ex.map(one,R,chunksize=4))
    for k in ('写验收','动手（代码、文档、搬迁）','评审','影响'):
        v=sorted(x[2] for x in G if x[0]==k and x[2]); w=sorted(x[2]-x[3] for x in G if x[0]==k and x[2])
        if v: print(k,len(v),'段到第一次交活：中位',round(st.median(v)),'分，中间一半',round(v[len(v)//4]),'到',round(v[3*len(v)//4]),'；去掉停着的：中位',round(st.median(w)),'；没交过活的',sum(1 for x in G if x[0]==k and not x[2]))
    for x in sorted((x for x in G if x[0]=='写验收'),key=lambda x:x[1]): print('  ',x[1],x[4],x[2] and round(x[2]),'停着',round(x[3]))
