"""「跟主人说错」逐条回原文：主会话里原来那句和更正那句，带时间和是不是在问主人拍板。只读。"""
import json, re, datetime as dt
R=[r for r in json.load(open("sessions3.json")) if r["kind"]=="主会话/其他对话"]
P={ "漏洞清零":r"清零", "临时文件都删":r"临时文件也删", "README 没丢":r"(没丢|一条不丢|都没丢|不丢)", "依赖 65":r"65 (条|个)", "方案条数":r"11:50 报给你的数|67 条|66 条", "排队 10 分钟":r"10 分钟上下",
 "花费 10 美元":r"大约 10 美元|约 10 美元", "脚本那格超时":r"(超时|15 分钟).{0,40}(脚本|那格)|(脚本|那格).{0,40}超时", "主页仓库失败":r"1 月 1 日", "不进 maxwell":r"之前说好的不进|按之前说好", "用户名要拦":r"用户名和本机路径不用拦|本机路径.{0,20}(要|得)(先)?(拦|去掉|清)", "PDF 缺页":r"PDF 缺页", "9.9GB":r"9\.9 ?GB", "可以先合":r"可以先合"}
out={k:[] for k in P}
for r in R:
    for l in open(r["path"],errors="replace"):
        try:d=json.loads(l)
        except ValueError:continue
        if d.get("type")!="assistant":continue
        for x in (d.get("message") or {}).get("content") or []:
            if not isinstance(x,dict):continue
            t=x.get("text") if x.get("type")=="text" else None
            ask=False
            if x.get("type")=="tool_use" and x.get("name")=="Bash":
                c=(x.get("input") or {}).get("command","")
                if re.search(r"bot (item (set|comment|add)|reply)",c): t=c; ask="--ask" in c or "needs-you" in c
            if not t:continue
            for k,p in P.items():
                for m in re.finditer(p,t):
                    a=max(0,m.start()-70); s=t[a:m.end()+80].replace("\n"," ")
                    out[k].append((d["timestamp"],("问" if ask else "说"),s)); break
for k,v in out.items():
    v.sort(); print("==",k,len(v))
    for ts,w,s in v[:5]: print("  ",(dt.datetime.fromisoformat(ts.replace("Z","+00:00")).astimezone()).strftime("%m-%d %H:%M"),w,s[:230])
