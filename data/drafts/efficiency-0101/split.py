import json,glob,os,re,pathlib,datetime as dt,collections,statistics as st,sys
H=pathlib.Path('/Users/cm.huang/.orca/bots/attention'); B='/Users/cm.huang/Library/Application Support/orca/claude-profiles/*/home/projects/'
src=open('/private/tmp/maxwell-mail-1231/ab/ten.py').read(); ns={}
exec('\n'.join(l for l in src.splitlines() if l.startswith(('start=','ask='))),ns); start,ask=ns['start'],ns['ask']
F=dt.datetime.fromisoformat
def loc(s): return F(s.replace('Z','+00:00')).astimezone().replace(tzinfo=None)
WAIT=re.compile(r'gh run watch|gh pr checks|sleep \d|until |while |--wait|worker-wait|tail -f')
TEST=re.compile(r'pytest|test_|vitest|check\.(py|sh)|unittest|pnpm .*test|tsc|ruff|public_check|check_|kb\.py|astro|pnpm (run )?build')
REND=re.compile(r'render|remotion|tts|ffmpeg|deliver|quick|still')
def cat(c): return '等 CI/别人' if WAIT.search(c) else '渲染/配音' if REND.search(c) and not re.search(r'pytest|test_',c) else '测试/检查' if TEST.search(c) else '别的命令'
def load(f):
    ev=[]
    for l in open(f,encoding='utf-8',errors='replace'):
        try: o=json.loads(l)
        except Exception: continue
        if o.get('isSidechain') or not o.get('timestamp') or o.get('type') not in('assistant','user'): continue
        ev.append((loc(o['timestamp']),o))
    return ev
cache={}
def split(ev,a,b):
    t=collections.Counter(); pend={}; last=None; kind=None; long=[]
    for at,o in ev:
        if at<a or at>b: 
            if at>b: break
            last=at; continue
        c=o['message'].get('content'); c=c if isinstance(c,list) else [{'type':'text','text':str(c)}]
        if o['type']=='assistant':
            if last and not pend: t['模型在想在写']+=(at-last).total_seconds()
            for x in c:
                if x.get('type')=='tool_use': pend[x['id']]=(at,x)
            kind='end' if o['message'].get('stop_reason')=='end_turn' else 'go'; last=at
        else:
            res=[x for x in c if x.get('type')=='tool_result']
            if res:
                for x in res:
                    p=pend.pop(x.get('tool_use_id'),None)
                    if p:
                        d=(at-max(p[0],last or p[0])).total_seconds(); cmd=str(p[1].get('input',{}).get('command') or p[1]['name'])
                        k=cat(cmd) if p[1]['name']=='Bash' else ('开的子代理' if p[1]['name'] in('Agent','Task') else '读写文件/网页')
                        t[k]+=max(0,d); 
                        if d>240: long.append((round(d/60,1),k,re.sub(r'\s+',' ',cmd)[:110]))
                last=at
            else:
                if last and kind=='end': t['停着等来信或后台']+=(at-last).total_seconds()
                elif last and not pend: t['模型在想在写']+=(at-last).total_seconds()
                last=at; kind='go'
    return t,long
PR={'site-leftovers':46,'arsenal':47,'work-report':49,'viral-style-2':51,'render-reuse':53,'s01-own-voice':54,'render-speed':55,'viral-kit':56,'s01-own-voice-en':58,'render-tail':59}
ph=collections.defaultdict(list); tot=collections.Counter(); alll=[]
for n in start:
    L=[json.loads(x) for x in (H/f'data/loops/{n}/ledger.jsonl').read_text().splitlines() if x.strip()]
    pr=json.load(open(f'/private/tmp/maxwell-mail-1231/eff/pr-{PR[n]}.json'))
    S,A,M,O=F(start[n]),F(ask[n]),loc(pr['mergedAt']),loc(pr['createdAt'])
    J=[r for r in L if r['kind']=='judge' and F(r['at'])>=S]; R=[r for r in L if r['kind']=='review' and r['result']=='已评' and F(r['at'])>=S]
    W={r.get('worktree') for r in J if r.get('worktree')}
    fs=[f for w in W for f in glob.glob(B+re.sub(r'[^A-Za-z0-9]','-',w)+'/*.jsonl')]
    best=None
    for f in fs:
        ev=cache.setdefault(f,load(f)); k=[e for e in ev if S<=e[0]<=M]
        if k and (best is None or len(k)>best[1]): best=(f,len(k),ev,k)
    first=best[3][0][0] if best else S
    j1=F(J[0]['at']) if J else None; r1=F(R[0]['at']) if R else None; jl=F(J[-1]['at']) if J else None
    seq=[('派活',S,first),('worker 做到开 PR',first,O),('开 PR 到第一次判完',O,j1),('等评审',j1,r1),('返工到最后判过',r1,max(jl,r1) if r1 and jl else None),('判过到问你',max(x for x in(jl,r1,j1,O) if x),A),('问你到合进去',A,M)]
    line=[]
    for k,a,b in seq:
        d=(b-a).total_seconds()/60 if a and b else 0; ph[k].append(max(0,d)); line.append(f'{k} {d:.0f}')
    t,lg=split(best[2],S,M) if best else ({},[]); tot.update(t); alll+=[(x[0],n,x[1],x[2]) for x in lg]
    print(f'{n:17} #{PR[n]} 共{(M-S).total_seconds()/60:.0f}分 改{pr["changedFiles"]}文件+{pr["additions"]} 推{len(pr["commits"])}次 判{len(J)} 评{len(R)} |',' | '.join(line)); print('      worker：',{k:round(v/60) for k,v in sorted(t.items(),key=lambda x:-x[1])})
print('\n各段中位（分）',{k:round(st.median(v)) for k,v in ph.items()}); s=sum(sum(v) for v in ph.values()); print('各段占比',{k:f'{100*sum(v)/s:.0f}%' for k,v in ph.items()},'合计',round(s/60,1),'小时')
s=sum(tot.values()); print('worker 时间占比',{k:f'{100*v/s:.0f}%' for k,v in tot.most_common()},round(s/3600,1),'小时')
print('超过 4 分钟的命令'); [print('  ',*x) for x in sorted(alll,reverse=True)[:22]]
