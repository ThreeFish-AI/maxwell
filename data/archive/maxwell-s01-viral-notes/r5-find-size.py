"""在会话记录里找 series.json 早先的大小（ls -la、stat、wc 的输出），只看工作区那份。"""
import json, re, sys
seen = {}
for line in open(sys.argv[1], encoding="utf-8", errors="replace"):
    if "series.json" not in line:
        continue
    for m in re.finditer(r"[^\\n\"]{0,90}series\.json[^\\n\"]{0,60}", line):
        t = m.group(0)
        if re.search(r"\b\d{5,6}\b", t):
            ts = re.search(r'"timestamp":"([^"]+)"', line)
            seen.setdefault(t.strip()[:170], ts.group(1) if ts else "?")
for t, ts in list(seen.items())[:25]:
    print(ts, "|", t)
print("共", len(seen))
