"""worker 自己跑验收命令：每段会话跑了几次、红几次；红的里哪些是改过东西以后还红（可能拦下了毛病）。只读。"""
import json,re,collections,concurrent.futures as cf,datetime as dt
R=[r for r in json.load(open('sessions3.json')) if not r['sub'] and r['kind'] in ('动手（代码、文档、搬迁）','影响')]
RED=re.compile(r'没过|不通过|未通过|✗|Traceback|退出码 [12]\b')
def one(r):
    out=[]; pend={}; edits=0
    for l in open(r['path'],errors='replace'):
        try: d=json.loads(l)
        except ValueError: continue
        c=(d.get('message') or {}).get('content')
        if not isinstance(c,list): continue
        for x in c:
            if not isinstance(x,dict): continue
            if x.get('type')=='tool_use':
                n=x['name']; cmd=(x.get('input') or {}).get('command','')
                if n in('Edit','Write','NotebookEdit') or n=='Bash' and re.search(r"sed -i|<<'?E|git commit|open\(.*'w'",cmd): edits+=1
                m=re.search(r'data/checks/([\w-]+)/',cmd)
                if n=='Bash' and m and re.search(r'(python3?|bash|sh)\b[^|;&]*data/checks/',cmd): pend[x['id']]=(m[1],edits,cmd[:160])
            elif x.get('type')=='tool_result' and x.get('tool_use_id') in pend:
                t,e,cmd=pend.pop(x['tool_use_id']); s=x.get('content'); s=s if isinstance(s,str) else ' '.join(y.get('text','') for y in s or [] if isinstance(y,dict))
                bad=[z.strip()[:230] for z in s.split('\n') if RED.search(z)]
                out.append((t,e,bool(bad) or 'Exit code' in s[:40],bad[:4],d.get('timestamp','')[5:16]))
    return r['id'][:8],r['first'][:60] if r.get('first') else '',out
if __name__=='__main__':
    with cf.ProcessPoolExecutor(8) as ex: G=list(ex.map(one,R,chunksize=3))
    T=collections.Counter(); per=collections.defaultdict(lambda:[0,0,0]); S=[]
    for i,f,o in G:
        for t,e,red,bad,at in o:
            per[t][0]+=1; per[t][1]+=red; per[t][2]+=red and e>0
            if red and e>0: S.append((t,at,e,bad))
    print('跑过验收的任务',len(per),'次数',sum(v[0] for v in per.values()),'红',sum(v[1] for v in per.values()),'动过手以后还红',sum(v[2] for v in per.values()))
    for t,v in sorted(per.items(),key=lambda x:-x[1][0]): print(f'{t:24} 跑{v[0]} 红{v[1]} 改过以后还红{v[2]}')
    json.dump(S,open('checkruns.json','w'),ensure_ascii=False)
