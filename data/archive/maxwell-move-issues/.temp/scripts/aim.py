"""带行号的旧仓链接：比对钉住版本和条目完成日版本里，被引的那几行是否一样。"""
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


def main(show_all=False):
    lines = BOOK.read_text().split("\n")
    info, bodies, total = entries(lines), {}, 0

    def body(ref, p):
        if (ref, p) not in bodies:
            bodies[ref, p] = git("show", f"{ref}:{p}").split("\n")
        return bodies[ref, p]

    for i, l in enumerate(lines, 1):
        for m in LINK.finditer(l):
            text, ref, p, a, b = m.groups()
            p = urllib.parse.unquote(p)
            rng = cited(text, l[m.end():m.end() + 40], a, b)
            if not rng:
                continue
            total += 1
            entry, date = info[i]
            then = git("log", HEAD, f"--before={date}T23:59:59+08:00", "-1", "--format=%h", "--", p).strip() if date else ""
            now_seg = body(ref, p)[rng[0] - 1:rng[1]]
            then_seg = body(then, p)[rng[0] - 1:rng[1]] if then else []
            same = now_seg == then_seg and len(body(ref, p)) >= rng[1]
            if same and not show_all:
                continue
            first = lambda s: (next((x.strip() for x in s if x.strip()), "") or "(无)")[:70]
            print(f"{i} {entry} {date} {p.rsplit('/', 1)[-1]} {rng[0]}-{rng[1]} 钉={ref[:9]}({len(body(ref, p))}行) 当时={then}({len(body(then, p)) if then else 0}行)")
            print(f"    句: {l[max(0, m.start() - 50):m.start()]}【{text[:60]}】{l[m.end():m.end() + 40]}")
            print(f"    钉: {first(now_seg)}")
            print(f"    时: {first(then_seg)}")
    print("带行号的链接", total, file=sys.stderr)


main(len(sys.argv) > 1)
