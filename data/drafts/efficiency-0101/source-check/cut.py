"""把待核表的每一行配上出处那几行原文，拼成一份能一次读完的单子。用法：cut.py 264|265 > 单子"""
import re,sys,pathlib
R=pathlib.Path('/Users/cm.huang/orca/workspaces/maxwell')
which=sys.argv[1]
if which=='264':
    L=R/'read-qwen-audio-4/.temp/qwen-audio4-tts-lab'; S=L/'sources'
    rows=[r for b in(1,2) for r in (L/f'polish/checker/batch-{b}.md').read_text().split('\n') if re.match(r'\| K\d',r)]
    logs=L/'logs'
else:
    L=R/'read-voicestudio/.temp/voicestudio-lab'; S=L/'sources'
    rows=[r for r in (L/'pending.r1.md').read_text().split('\n') if re.match(r'\| K\d',r)]
    logs=L/'runs'
src={p.stem:p.read_text(errors='replace').split('\n') for p in S.glob('S*.txt')}
def near(name,a,b,pad):
    t=src.get(name) or []; lo,hi=max(1,a-pad),min(len(t),b+pad)
    out=[]
    for n in range(lo,hi+1):
        x=t[n-1].strip()
        if x: out.append(f'  {name} L{n}: {x[:420]}')
    return out
total=0; miss=[]
for r in rows:
    c=[x.strip() for x in r.strip().strip('|').split('|')]
    k,where,sent,loc=c[0],c[1],c[2],c[3]
    print(f'### {k} {where}\n句子：{sent}\n出处：{loc}')
    got=[]; cur=None; loc=re.sub(r'第 ?(\d+) ?号快照',r'S\1',loc)
    facts=(logs/'facts_check.txt').read_text().split('\n') if 'facts_check' in loc else []
    for t in re.findall(r'\b(\d[a-z])\b',loc) if facts else []: got+=[f'  日志 {x.strip()[:420]}' for x in facts if x.strip().startswith(t)]
    for m in re.finditer(r'(S\d+)?\s*(?:([\w./-]+\.\w+)\s+)?L(\d+)(?:\s*[-–到]\s*L?(\d+))?',loc):
        cur=m[1] or cur
        if not cur: continue
        a=int(m[3]); b=int(m[4] or a); got+=near(cur,a,b,2)
    seen=set(); got=[g for g in got if not(g in seen or seen.add(g))]
    if not got: miss.append(k)
    print('\n'.join(got[:40]) or '  （没有行号锚点：实测、推断或范围声明）'); print()
print('没切出原文的：',len(miss),' '.join(miss),file=sys.stderr)
