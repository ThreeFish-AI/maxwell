"""作者没引的那几行，按关键词能不能自动补进单子：看三句漏网的，证据行排第几"""
import re,math,collections,pathlib
S=pathlib.Path('/Users/cm.huang/orca/workspaces/maxwell/read-qwen-audio-4/.temp/qwen-audio4-tts-lab/sources')
def tok(s):
    s=s.lower(); out=re.findall(r'[a-z][a-z0-9_]+',s)
    for r in re.findall(r'[\u4e00-\u9fff]+',s): out+=[r[i:i+2] for i in range(len(r)-1)]
    return out
packet=open('/private/tmp/maxwell-mail-1231/eff/recon/264-packet.txt').read(); sent={}
for b in re.split(r'(?m)^(?=### K\d+ )',packet):
    m=re.match(r'### (K\d+) .*\n句子：(.*)',b)
    if m: sent[m[1]]=(m[2],{int(x) for x in re.findall(r'(?m)^  S\d+ L(\d+):',b)})
def rank(src,k,targets,top=5):
    lines=(S/f'{src}.txt').read_text(errors='replace').split('\n'); docs=[(i+1,tok(x)) for i,x in enumerate(lines) if len(x.strip())>12]
    df=collections.Counter(t for _,d in docs for t in set(d)); N=len(docs); av=sum(len(d) for _,d in docs)/N
    q=set(tok(sent[k][0])); sc=[]
    for i,d in docs:
        if i in sent[k][1]: continue
        c=collections.Counter(d); s=sum(math.log(1+(N-df[t]+.5)/(df[t]+.5))*c[t]*2.2/(c[t]+1.2*(.25+.75*len(d)/av)) for t in q if t in c)
        if s: sc.append((s,i))
    sc.sort(reverse=True); pos={i:n+1 for n,(s,i) in enumerate(sc)}
    print(k,src,'证据行排第',{t:pos.get(t) for t in targets},'前 5：',[(i,lines[i-1].strip()[:46]) for s,i in sc[:top]])
rank('S0','K80',[404,3302,837]); rank('S0','K154',[404,837,3302]); rank('S5','K46',[104,165])
