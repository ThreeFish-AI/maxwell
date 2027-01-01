import json,re,sys,datetime as dt
R=[r for r in json.load(open("sessions3.json")) if r["kind"]=="主会话/其他对话"]
def go(pat,lo,hi,n=8,w=150):
    k=0; seen=set()
    for r in R:
        for l in open(r["path"],errors="replace"):
            try:d=json.loads(l)
            except ValueError:continue
            if d.get("type")!="assistant":continue
            t0=dt.datetime.fromisoformat(d["timestamp"].replace("Z","+00:00")).astimezone().strftime("%m-%d %H:%M")
            if not(lo<=t0<=hi):continue
            for x in (d.get("message") or {}).get("content") or []:
                if not isinstance(x,dict):continue
                t=x.get("text") if x.get("type")=="text" else ((x.get("input") or {}).get("command","") if x.get("type")=="tool_use" and re.search(r"bot (item|reply)|cat >",(x.get("input") or {}).get("command","")) else None)
                if not t:continue
                m=re.search(pat,t)
                if m:
                    s=t[max(0,m.start()-w):m.end()+w].replace("\n"," ")
                    if s in seen: continue
                    seen.add(s); k+=1; print(t0,x["type"][:4],"|",s); 
                    if k>=n:return
print("== README 没丢"); go(r"(内容|旧内容|细节|步骤).{0,20}(没丢|不丢|一条不|都在|没少)","12-30 21:00","12-30 23:00")
print("== 漏洞清零"); go(r"漏洞.{0,14}(清零|归零|0 条|都清|全清)|(清零|归零).{0,14}漏洞","12-26 00:00","12-28 09:00")
print("== 没变好就删"); go(r"没变好.{0,6}删|带上更好","12-29 10:00","12-30 23:59",6,320)
