"""列出四个仓库提交说明里所有 #数字 和 @名字，看前后各是什么字。"""
import re, subprocess, sys, collections
for r in ("vibe-video", "vibe-tts", "guided-learn", "vibe-stock"):
    raw = subprocess.run(["git", "-C", f"{sys.argv[1]}/{r}", "log", "--format=%B%x00"], capture_output=True).stdout.decode()
    c = collections.Counter(); odd = []
    for m in re.finditer(r"#\d+", raw):
        before = raw[m.start()-1:m.start()]; after = raw[m.end():m.end()+1]
        kind = ("字母数字" if re.match(r"[A-Za-z0-9_]", before) else "汉字" if re.match(r"[\u4e00-\u9fff]", before) else repr(before))
        c[kind] += 1
        if kind in ("字母数字",) or before in "&[/-" or re.match(r"[A-Za-z0-9_]", after): odd.append(raw[max(0, m.start()-30):m.end()+20].replace("\n", "⏎"))
    print(r, sum(c.values()), dict(c)); [print("   ", x) for x in odd]
    for m in re.finditer(r"@", raw):
        line = raw[raw.rfind("\n", 0, m.start())+1:(raw+"\n").find("\n", m.start())]
        if not re.match(r"(?i)co-authored-by:|signed-off-by:", line): print("   @", raw[max(0, m.start()-25):m.end()+20].replace("\n", "⏎"))
    print("   零宽/奇怪井号:", [hex(ord(x)) for x in set(raw) if x in "＃﹟"], "HTML 实体:", re.findall(r"&#?\w+;", raw)[:5])
