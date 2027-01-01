import re, subprocess, sys
NAMES = r"negentropy|vibe-tts|vibe-video|guided-learn|vibe-stock|rsi\b|review-once|agents\.md|archify|skills|remotion|memory|to-video|stock-trading|DSA|上游|宿主|index-tts|edge-tts|hyperframes|Verifier|试听|evals|issue|Issue|问题|claim|例|题|条"
for r in ("vibe-video", "vibe-tts", "guided-learn", "vibe-stock"):
    raw = subprocess.run(["git", "-C", f"{sys.argv[1]}/{r}", "log", "--format=%H%x01%B%x00"], capture_output=True).stdout.decode()
    for rec in raw.split("\0"):
        if "\x01" not in rec: continue
        h, t = rec.strip().split("\x01")
        for m in re.finditer(r"(?<![A-Za-z0-9_])#(\d+)", t):
            pre = t[max(0, m.start()-22):m.start()]
            if re.search(NAMES, pre) and not re.search(r"Merge pull request $", pre): print(f"{r} {h[:7]} {t[max(0, m.start()-40):m.end()+14]!r}")
