import json,glob,re,collections,statistics as st,math
exec(open('/private/tmp/maxwell-mail-1231/eff/split.py').read().split("PR={'site")[0])
PR={'site-leftovers':46,'arsenal':47,'work-report':49,'viral-style-2':51,'render-reuse':53,'s01-own-voice':54,'render-speed':55,'viral-kit':56,'s01-own-voice-en':58,'render-tail':59}
WT={'s01-own-voice':'s01-own-voice','s01-own-voice-en':'s01-own-voice','render-speed':'render-reuse','render-tail':'render-reuse','viral-style-2':'viral-style'}
P='/private/tmp/maxwell-mail-1231/eff/'
def act(x):
    n=x['name']; i=x.get('input') or {}; c=str(i.get('command') or ''); p=str(i.get('file_path') or '')
    s=c+' '+p
    if n in('Skill',) or re.search(r'(SKILL|worker|lead|reviewer|AGENTS|CLAUDE)\.md|references/',s) and n!='Edit' and not re.search(r'pytest|python3? .*test',s): return '读规矩和技能'
    if re.search(r'public_check|quotes\.md|kb\.py|cite',s): return '扫描和引用核对'
    if re.search(r'gh pr (create|edit|comment)|pr-body|CHANGELOG|issue\.md|README|docs/|\.temp/report',s): return '写文档和 PR 正文'
    if re.search(r'git (commit|push|add|pull|merge|fetch)',s): return '提交推送'
    if WAIT.search(c): return '等 CI/别人'
    if re.search(r'render|remotion|ffmpeg|deliver|tts\.py|still',c) and not re.search(r'pytest|test_',c): return '渲染/配音'
    if TEST.search(c): return '跑测试和检查'
    if n in('Edit','Write','NotebookEdit') or re.search(r"<<'?EOF|sed -i|write_text|\.replace\(",c): return '写代码'
    if n in('Agent','Task'): return '开子代理'
    return '读代码查情况'
A=collections.Counter(); N=collections.Counter(); out=sec=calls=0; rows=[]; push=[]; eff=collections.Counter()
for n in start:
    pr=json.load(open(P+f'pr-{PR[n]}.json')); S,O,M=F(start[n]),loc(pr['createdAt']),loc(pr['mergedAt'])
    fs=[f for f in glob.glob(B+'-Users-cm-huang-orca-workspaces-maxwell-'+WT.get(n,n)+'/*.jsonl')]
    best=max(((f,sorted(load(f),key=lambda e:e[0])) for f in fs),key=lambda x:sum(S<=e[0]<=M for e in x[1]))
    last=None; pend={}; ids={}
    for at,o in best[1]:
        if at<S: last=at; continue
        if at>O: break
        c=o['message'].get('content'); c=c if isinstance(c,list) else []
        if o['type']=='assistant':
            m=o['message']; i=m.get('id'); d=min(600,(at-last).total_seconds()) if last and not pend else 0
            ids[i]=max(ids.get(i,0),(m.get('usage') or {}).get('output_tokens') or 0)
            tu=[x for x in c if x.get('type')=='tool_use']
            k=act(tu[0]) if tu else None
            if k: A[k]+=d+ (carry if (carry:=0) else 0); N[k]+=1
            else: A['想和说明']+=d
            for x in tu: pend[x['id']]=(at,act(x))
        else:
            for x in c:
                if x.get('type')=='tool_result':
                    p=pend.pop(x.get('tool_use_id'),None)
                    if p: A[p[1]]+=max(0,(at-max(p[0],last)).total_seconds()); last=at
        last=at
    calls+=len(ids); out+=sum(ids.values())
    cm=[loc(x['committedDate']) for x in pr['commits']]; push.append(((M-max(cm)).total_seconds()/60,n)); rows.append((n,(O-S).total_seconds()/60,(M-S).total_seconds()/60,pr['additions'],pr['changedFiles']))
s=sum(A.values()); print('开 PR 之前，worker 的时间（合计 %.1f 小时，%d 次回复，输出 %dk）'%(s/3600,calls,out/1000))
for k,v in A.most_common(): print(f'  {k} {100*v/s:.0f}%  {v/60:.0f} 分')
print('点头到开 PR',[(r[0],round(r[1])) for r in rows],'中位',round(st.median(r[1] for r in rows)))
print('最后一笔提交到合并',[(b,round(a)) for a,b in push],'中位',round(st.median(a for a,b in push)))
xs=[math.log(r[3]) for r in rows]; ys=[r[2] for r in rows]; mx,my=st.mean(xs),st.mean(ys)
print('改动行数跟用时相关',round(sum((a-mx)*(b-my) for a,b in zip(xs,ys))/math.sqrt(sum((a-mx)**2 for a in xs)*sum((b-my)**2 for b in ys)),2))
R=[r for r in json.load(open(P+'runs.json')) if r['event']=='pull_request' and r['status']=='completed' and r['createdAt']>='2026-12-30T22']
d=[(loc(r['updatedAt'])-loc(r['createdAt'])).total_seconds()/60 for r in R if r['conclusion'] in('success','failure')]
print('12-31 以来 PR 检查',len(R),'次',dict(collections.Counter(r['conclusion'] for r in R)),'中位',round(st.median(d),1),'分')
print('没过的',[(r['headBranch'],r['databaseId'],r['createdAt'][5:16]) for r in R if r['conclusion']=='failure'])
