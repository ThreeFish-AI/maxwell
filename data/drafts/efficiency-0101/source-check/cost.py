import json,sys,glob,os,datetime,re
base='/Users/cm.huang/Library/Application Support/orca/claude-profiles/38468ddc-8d3a-4227-b8c7-cf40fb8131a5/home/projects/-Users-cm-huang--orca-bots-attention/'
src=open('/private/tmp/maxwell-mail-1231/eff/out/recon.py').read()
m=re.search(r'(?m)^(P|PRICE|PRICES|price)\s*=.*(?:\n[ \t].*)*',src)
print('沿用的单价行:',m.group(0)[:300] if m else '没找到，看文件')
for tag in ('1fd96e9c','36f04864'):
    f=glob.glob(base+tag+'*.jsonl')[0]; seen={}; ts=[]; tools=0
    for l in open(f):
        try: d=json.loads(l)
        except: continue
        if d.get('timestamp'): ts.append(d['timestamp'])
        if d.get('type')=='assistant':
            u=d['message'].get('usage') or {}; seen[d['message'].get('id')]=u
            tools+=sum(1 for c in d['message'].get('content',[]) if isinstance(c,dict) and c.get('type')=='tool_use')
    t={'in':0,'w5':0,'w1h':0,'r':0,'o':0}
    for u in seen.values():
        t['in']+=u.get('input_tokens',0); cc=u.get('cache_creation') or {}
        t['w5']+=cc.get('ephemeral_5m_input_tokens',0); t['w1h']+=cc.get('ephemeral_1h_input_tokens',0)
        if not cc: t['w5']+=u.get('cache_creation_input_tokens',0)
        t['r']+=u.get('cache_read_input_tokens',0); t['o']+=u.get('output_tokens',0)
    print(tag,'high' if tag=='1fd96e9c' else 'max',min(ts)[11:19],max(ts)[11:19],'来回',len(seen),'工具',tools,t)
