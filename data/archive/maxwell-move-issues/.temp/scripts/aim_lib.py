"""aim.py 和 pick.py 共用的部分。"""
import pathlib, re, subprocess, sys, urllib.parse

NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"
HEAD = "291b2f864c"
BOOK = pathlib.Path("docs/.agents/issue.md")
LINK = re.compile(r"\[((?:[^\[\]]|\[[^\]]*\])*)\]\(https://github\.com/ThreeFish-AI/negentropy/blob/([0-9a-f]{7,40})/([^)#\s]+)(?:#L(\d+)(?:-L(\d+))?)?\)")


def git(*a):
    r = subprocess.run(["git", "-C", NEG, "-c", "core.quotePath=false", *a], capture_output=True, text=True, errors="replace")
    return r.stdout if r.returncode == 0 else ""


def entries(lines):
    """行号 -> (条目, 日期)。日期取索引表的完成日，没有就取标题括号里的。"""
    done = {m[1]: m[2] for l in lines if (m := re.match(r"\| (I-\d+) \|.*?\| (\d{4}-\d\d-\d\d) \|", l))}
    out, cur = {}, ("head", None)
    for i, l in enumerate(lines, 1):
        if m := re.match(r"## (I-\d+)", l):
            d = done.get(m[1]) or (re.findall(r"\d{4}-\d\d-\d\d", l) or [None])[-1]
            cur = (m[1], d)
        out[i] = cur
    return out


def cited(text, after, a, b):
    nums = [int(x) for x in (a, b) if x]
    for g in re.findall(r":(\d{1,5})(?:-(\d{1,5}))?", text):
        nums += [int(x) for x in g if x]
    m = re.match(r"^`?[:：](\d{1,5})(?:-(\d{1,5}))?", after)
    if m:
        nums += [int(x) for x in m.groups() if x]
    return (min(nums), max(nums)) if nums else None



_LINES = BOOK.read_text().split("\n")
INFO = entries(_LINES)


def links():
    for i, l in enumerate(_LINES, 1):
        for m in LINK.finditer(l):
            text, ref, p, a, b = m.groups()
            rng = cited(text, l[m.end():m.end() + 40], a, b)
            if rng:
                yield i, m, urllib.parse.unquote(p), rng
