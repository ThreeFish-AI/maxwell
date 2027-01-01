"""旧做法在 264 上的账：两个核对员，首遍（交出 batch-N.out.md 之前）和改后复判分开算。单价是 API 标价，美元每百万 token"""
import json,glob,os,datetime as dt
B='/Users/cm.huang/Library/Application Support/orca/claude-profiles/38468ddc-8d3a-4227-b8c7-cf40fb8131a5/home/projects/-Users-cm-huang-orca-workspaces-maxwell-read-qwen-audio-4'
C='/Users/cm.huang/orca/workspaces/maxwell/read-qwen-audio-4/.temp/qwen-audio4-tts-lab/polish/checker/'
def usd(u):
    c=u.get('cache_creation') or {}
    a,b=(c.get('ephemeral_5m_input_tokens') or 0,c.get('ephemeral_1h_input_tokens') or 0) if c else (u.get('cache_creation_input_tokens') or 0,0)
    return ((u.get('input_tokens') or 0)*4+a*5+b*8+(u.get('cache_read_input_tokens') or 0)*.20+(u.get('output_tokens') or 0)*20)/1e6
tot=[0,0]; out=[0,0]; t0=os.stat(C+'batch-1.md').st_mtime; ends=[]
for tag in('agent-a4474584','agent-a59d2977'):
    f=[x for x in glob.glob(B+'/**/*.jsonl',recursive=True) if os.path.basename(x).startswith(tag)][0]; seen={}; end=None
    for l in open(f):
        try: o=json.loads(l)
        except Exception: continue
        m=o.get('message') or {}; t=dt.datetime.fromisoformat(o['timestamp'].replace('Z','+00:00')).timestamp() if o.get('timestamp') else 0
        if o.get('type')=='assistant' and m.get('usage'): seen[(m.get('id'),o.get('requestId'))]=(t,m['usage'])
    cand=[os.stat(C+f'batch-{n}.out.md').st_mtime for n in(1,2)]
    txt=open(f).read(400000); n=1 if 'batch-1' in txt and 'batch-2.md' not in txt[:200000] else 2 if 'batch-2' in txt else 1
    end=cand[n-1]+90; ends.append((n,cand[n-1]))
    for t,u in seen.values(): k=0 if t<=end else 1; tot[k]+=usd(u); out[k]+=u.get('output_tokens') or 0
print('首遍 %.2f 美元，写了 %d token；改后复判 %.2f 美元，写了 %d token'%(tot[0],out[0],tot[1],out[1]))
for n,e in ends: print('第 %d 份：派出到交回 %.0f 分钟'%(n,(e-t0)/60))
