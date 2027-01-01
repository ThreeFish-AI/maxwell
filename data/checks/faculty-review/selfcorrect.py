"""主会话对主人说过的话里，自己认错和更正的句子。只读。"""
import json, re
R = [r for r in json.load(open("sessions3.json")) if r["kind"] == "主会话/其他对话"]
P = re.compile(r"更正|说错|我错|搞错|弄错|看错|记错|我的漏|是我漏|我漏|没照|没做到|误报|估低|估少|估错|超时|晚了|比说好的|延期|没按|不该我|走了弯路|白[跑花占]|返工|我没先问|没问你|搞丢|怪我|我的错|是我的")
seen = set()
for r in sorted(R, key=lambda r: r["t0"]):
    for l in open(r["path"], errors="replace"):
        if '"assistant"' not in l: continue
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("type") != "assistant" or d.get("isSidechain"): continue
        for x in (d.get("message") or {}).get("content") or []:
            if isinstance(x, dict) and x.get("type") == "text":
                for s in re.split(r"(?<=[。！？\n])", x["text"]):
                    s = s.strip()
                    if P.search(s) and s not in seen and 12 < len(s) < 260: seen.add(s); print(d.get("timestamp", "")[5:16], s)
