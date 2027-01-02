"""主聊天里每次回主人，时间花在哪：等模型（想加写）还是等工具。第一个参数是会话文件"""
import json,sys,datetime as dt
T=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00')).astimezone()
keys=['看看 TTS 配音走前几天阿里','停掉所有 TTS 进程','你看看是直接使用阿里 Qwen-Audio','与其他同类 SOTA 模型对比','目前你处理任务的效率还是太低了','如图所示，worker 头部','你现在又把执行该任务的角色弄丢了','评审中的源稿对账过于浪费']
ev=[]; start={}; ends=[]
for l in open(sys.argv[1]):
    try:o=json.loads(l)
    except Exception:continue
    if not o.get('timestamp'):continue
    t=T(o['timestamp']); ty=o.get('type'); m=o.get('message') or {}
    if ty!='assistant' and not o.get('isCompactSummary') and len(l)<60000:
        for k in keys:
            if k in l and k not in start: start[k]=t
    if ty=='assistant':
        ev.append((t,'a',m.get('id'),(m.get('usage') or {}).get('output_tokens',0)))
        if m.get('stop_reason')=='end_turn': ends.append(t)
    elif ty=='user': ev.append((t,'u',None,0))
ev.sort(key=lambda x:x[0]); tm=tt=0
for k,a in sorted(start.items(),key=lambda x:x[1]):
    b=next((e for e in ends if e>a),ev[-1][0]); model=tool=0; ids={}; prev=a; pk='u'
    for t,ty,i,o in ev:
        if t<=a or t>b: continue
        d=(t-prev).total_seconds()
        if ty=='a': model+=d; ids[i]=max(ids.get(i,0),o)
        else: tool+=d
        prev=t; pk=ty
    tm+=model; tt+=tool
    print(f'{a:%H:%M} 到 {b:%H:%M}  {(b-a).total_seconds()/60:4.0f} 分钟  等模型 {model/60:4.0f}  等工具 {tool/60:4.0f}  来回 {len(ids):3d} 次  写 {sum(ids.values()):6d} token  {k}')
print(f'合计 等模型 {tm/60:.0f} 分钟，等工具 {tt/60:.0f} 分钟，模型占 {tm/(tm+tt):.0%}')
