"""把带进来的全部提交说明交给 GitHub 的 markdown 接口，按这个仓库的上下文渲染，数它连出去的东西。说明本来就公开在老仓库里。"""
import json, re, subprocess, sys, collections
raw = subprocess.run(["git", "log", "--format=%B%x00", "8c304de..HEAD"], capture_output=True, check=True).stdout.decode().split("\0")
parts, buf = [], ""
for x in raw:
    if len((buf + x).encode()) > 250_000: parts.append(buf); buf = ""
    buf += x + "\n\n"
parts.append(buf); c, links = collections.Counter(), collections.Counter()
for p in parts:
    r = subprocess.run(["gh", "api", "markdown", "--input", "-"], input=json.dumps({"mode": "gfm", "context": "ThreeFish-AI/maxwell", "text": p}), capture_output=True, text=True, check=True).stdout
    for k in ("issue-link", "user-mention", "commit-link", "team-mention"): c[k] += len(re.findall(rf'class="[^"]*{k}[^"]*"', r))
    links.update(re.findall(r'class="[^"]*(?:issue-link|user-mention|commit-link|team-mention)[^"]*"[^>]*?href="([^"]+)"', r))
print(len(raw) - 1, "笔，分", len(parts), "段；连出去的：", dict(c)); [print("  ", n, u) for u, n in links.most_common(40)]
