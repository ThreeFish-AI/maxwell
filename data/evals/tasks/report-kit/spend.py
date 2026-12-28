"""把一次带 Skill 的试跑按步骤分摊花费。用法：python3 -I spend.py <skill.jsonl>
价格取 loop.py 的 PRICE；会话记录里同一条消息会拆成几行，按 message id 去重，取最后一行的用量。"""
import json,sys,re,glob,os,collections
H=os.environ.get('MAXWELL_HOME') or os.path.dirname(os.path.abspath(__file__)).rsplit('/data/',1)[0]
src=open(f'{H}/skills/action/scripts/loop.py').read()
i=src.index('PRICE'); ns={}
exec(src[i:src.index('\n\n',i)],ns); PRICE=ns['PRICE']
def rate(m):
    for k,v in PRICE.items():
        if m.startswith(k) or k in m: return v
    return None
def cost(m,u):
    r=rate(m)
    if not r: return 0
    # 顺序跟 loop.py 一致，下面打印出来核对
    cc=u.get('cache_creation') or {}
    w5=cc.get('ephemeral_5m_input_tokens',0); w1=cc.get('ephemeral_1h_input_tokens',0)
    if not cc: w5=u.get('cache_creation_input_tokens',0)
    i,a,b,c,o=r
    return (u.get('input_tokens',0)*i+w5*a+w1*b+u.get('cache_read_input_tokens',0)*c+u.get('output_tokens',0)*o)/1e6
print('PRICE',PRICE)
sid=None
for l in open(sys.argv[1],errors='replace'):
    r=json.loads(l)
    if r.get('session_id'): sid=r['session_id']; break
fs=glob.glob(os.path.expanduser(f'~/.claude/projects/*/{sid}.jsonl'))
subs=glob.glob(os.path.expanduser(f'~/.claude/projects/*/{sid}/subagents/*.jsonl'))
print('会话',sid,len(fs),'子代理',len(subs))
def read(f):
    seen={}; order=[]
    for l in open(f,errors='replace'):
        r=json.loads(l)
        if r.get('type')!='assistant': continue
        m=r['message']; mid=m.get('id')
        if mid not in seen: seen[mid]={'tools':[],'u':None,'m':m.get('model','')}; order.append(mid)
        seen[mid]['u']=m.get('usage') or {}
        for c in m['content']:
            if c['type']=='tool_use': seen[mid]['tools'].append((c['name'],json.dumps(c['input'],ensure_ascii=False)))
    return [seen[x] for x in order]
tot=0; cum=0; rows=read(fs[0])
for n,x in enumerate(rows,1):
    c=cost(x['m'],x['u']); cum+=c
    names=','.join(t[0].replace('mcp__playwright__browser_','pw:') for t in x['tools'])
    print(f"{n:3d} {'' if rate(x['m']) else x['m']} {c:6.3f} {cum:7.3f} out={x['u'].get('output_tokens',0):6d} ctx={(x['u'].get('cache_read_input_tokens',0)+x['u'].get('cache_creation_input_tokens',0)+x['u'].get('input_tokens',0))//1000:4d}k {names[:70]} | {(x['tools'][0][1] if x['tools'] else '')[:90]}")
print('主会话',round(cum,2))
for f in subs: print('子代理',f.rsplit('/',1)[1],round(sum(cost(x['m'],x['u']) for x in read(f)),2))
