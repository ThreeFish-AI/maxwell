"""在所有分支的全部历史版本里，找指定行段正好含指定片段的版本。用法: find_ver.py 路径 起 止 片段 [片段...]"""
import subprocess, sys

NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"


SCOPE = ["--remotes"]  # 只看推到远端的提交，GitHub 上才打得开


def git(*a, data=None):
    return subprocess.run(["git", "-C", NEG, *a], input=data, capture_output=True, check=True).stdout


def versions(path):
    """[(日期, 提交, blob)]，同一内容只留最早的提交。"""
    log = git("log", *SCOPE, "--full-history", "--format=%H %cs", "--", path).decode().split("\n")
    rows = [l.split() for l in log if l]
    blobs = git("cat-file", "--batch-check=%(objectname)", data="".join(f"{h}:{path}\n" for h, _ in rows).encode()).decode().split("\n")
    first = {}
    for (h, day), blob in zip(rows, blobs):
        if " missing" not in blob:
            if blob not in first or (day, h) < first[blob][:2]:
                first[blob] = (day, h)
    return sorted((day, h, blob) for blob, (day, h) in first.items())


def main(path, a, b, *words):
    a, b = int(a), int(b)
    rows = versions(path)
    out = git("cat-file", "--batch", data="".join(f"{r[2]}\n" for r in rows).encode())
    pos, bodies = 0, []
    for _ in rows:
        end = out.index(b"\n", pos)
        size = int(out[pos:end].split()[-1])
        bodies.append(out[end + 1:end + 1 + size].decode(errors="replace").split("\n"))
        pos = end + 2 + size
    hits, near = [], []
    for (day, h, _), body in zip(rows, bodies):
        seg = "\n".join(body[a - 1:b])
        if len(body) >= b and all(w in seg for w in words):
            hits.append((day, h[:10]))
        else:
            at = [i for i, l in enumerate(body, 1) if words[0] in l]
            if at:
                i = min(at, key=lambda i: abs(i - a))
                near.append((abs(i - a), day, h[:10], i))
    print(f"版本 {len(rows)}，行段吻合 {len(hits)}: {hits[:6]}")
    if not hits:
        print("  最近:", sorted(near)[:4])


main(*sys.argv[1:])
