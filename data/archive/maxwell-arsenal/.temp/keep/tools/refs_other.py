"""找出不是指本仓 PR 的 #数字：前面 14 个字里没有 PR/合并/request/（#/ (# 一类的字样，或者号码比本仓最大的 PR 还大。"""
import re, subprocess, sys
for r in ("vibe-video", "vibe-tts", "guided-learn", "vibe-stock"):
    raw = subprocess.run(["git", "-C", f"{sys.argv[1]}/{r}", "log", "--format=%H%x01%s%x01%b%x00"], capture_output=True).stdout.decode()
    merged = [int(n) for n in re.findall(r"Merge pull request #(\d+)", raw)] + [int(n) for n in re.findall(r"\(#(\d+)\);?\x01", raw)]
    top = max(merged); print("==", r, "合过的最大号", top)
    for rec in raw.split("\0"):
        if "\x01" not in rec: continue
        h, s, b = rec.strip().split("\x01")
        for where, t in (("标题", s), ("正文", b)):
            for m in re.finditer(r"(?<![A-Za-z0-9_])#(\d+)", t):
                pre = t[max(0, m.start()-16):m.start()]
                plain = re.search(r"(PR|request|pull) ?$|[（(]$|PR #\d+[/、~ 至-]*$|#\d+ ?[/、~和与至,，-]+ ?$", pre)
                if int(m[1]) > top or not plain: print(f"  {h[:7]} {where} 号{m[1]:>5} …{t[max(0, m.start()-34):m.end()+22]!r}")
