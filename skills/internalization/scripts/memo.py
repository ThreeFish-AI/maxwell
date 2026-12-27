"""记忆的查重、查得到和每周整理。只读：改 MEMORY.md 由会话自己动手，删行用 orca bot memory forget。

  memo.py find 词 词          在 MEMORY.md 和 memory/ 里找，按沾到的词数排
  memo.py check '要写的那一行'   写之前过一遍：密钥、相对日期、状态话、跟哪行重复
  memo.py weekly              列出要整理的候选：路径失效、互相重复、太久、太长、没人指向的专题
"""
import argparse, datetime as dt, os, pathlib, re, sys

HERE = pathlib.Path(__file__).resolve()
HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or HERE.parents[3])
sys.path[:0] = [str(HERE.parents[2] / "influence/scripts")]
sys.dont_write_bytecode = True
from public_check import hunt, secrets

STATUS = re.compile(r"正在|进行中|待办|还没做|下一步|稍后|已派|等你回复|TODO", re.I)
RELATIVE = re.compile(r"今天|明天|昨天|刚刚|刚才|上周|下周|本周|这几天|最近几天")
PATHS = re.compile(r"`((?:~|/Users|skills|data|memory|corpus)/[^`*<>{}\s]+)`")


def lines():
    """产出 (文件, 行号, 文字)。MEMORY.md 只看以短横线开头的事实行。"""
    for f in [HOME / "MEMORY.md", *sorted((HOME / "memory").rglob("*.md"))]:
        if f.exists():
            for n, x in enumerate(f.read_text().splitlines(), 1):
                if x.strip() and (f.name != "MEMORY.md" or x.startswith("- ")):
                    yield f.relative_to(HOME), n, x.strip()


def bare(text):
    return re.sub(r"^- |\d{4}-\d{2}-\d{2}|· from: .*$", "", text).strip()


def grams(text):
    text = re.sub(r"[^a-z0-9\u3400-\u9fff]", "", bare(text).lower())
    return {text[i:i + 2] for i in range(len(text) - 1)}


def alike(a, b):
    """较短的那行有多少落在较长的那行里。"""
    x, y = sorted((grams(a), grams(b)), key=len)
    return len(x & y) / len(x) if x else 0


def find(a):
    words, hits = " ".join(a.words).lower().split(), []
    for f, n, x in lines():
        ok = [w for w in words if w in x.lower()]
        if ok:
            hits.append((len(ok), str(f), n, x))
    for k, f, n, x in sorted(hits, key=lambda h: -h[0])[:a.k]:
        print(f"{f}:{n}  沾到 {k}/{len(words)}\n  {x[:400]}")
    if not hits:
        print("没找到。换个说法再搜一次；还没有，就是没记过。")
    return 0 if hits else 1


def check(a):
    bad, look = [], []
    for kind in dict.fromkeys(k for k, _ in hunt(secrets(), a.line)):
        bad.append(f"像密钥（{kind}），不能写进记忆")
    if m := RELATIVE.search(a.line):
        bad.append(f"有相对日期「{m.group(0)}」，换成具体日期")
    if m := STATUS.search(a.line):
        look.append(f"有「{m.group(0)}」，像工作状态，该去 Item 或 Issue")
    if not re.search(r"\d{4}-\d{2}-\d{2}", a.line):
        look.append("没有日期")
    if len(a.line) > 300:
        look.append(f"{len(a.line)} 个字符，拆开，或写进 memory/ 只留一行指针")
    for f, n, x in lines():
        if (r := alike(a.line, x)) >= 0.5:
            look.append(f"跟 {f}:{n} 有 {r:.0%} 重合，同义就别写，矛盾就替换：{x[:160]}")
    for b in bad:
        print("不行：" + b)
    for s in look:
        print("要看：" + s)
    if not bad and not look:
        print("没有问题")
    return 1 if bad else 0


def weekly(a):
    rows = list(lines())
    facts = [(f, n, x) for f, n, x in rows if f.name == "MEMORY.md"]
    size = (HOME / "MEMORY.md").stat().st_size
    print(f"MEMORY.md {len(facts)} 行，{size / 1024:.1f} KB；memory/ 里 {len({f for f, _, _ in rows if f.name != 'MEMORY.md'})} 篇")
    today, groups = dt.date.today(), {k: [] for k in ("路径不存在", "互相重复", f"超过 {a.days} 天没更新", "太长", "没人指向的专题")}
    for i, (f, n, x) in enumerate(facts):
        for p in PATHS.findall(x):
            q = pathlib.Path(p.rstrip("，。；、")).expanduser()
            if not (q if q.is_absolute() else HOME / q).exists():
                groups["路径不存在"].append(f"{n} 行：{p}")
        for _, n2, y in facts[i + 1:]:
            if (r := alike(x, y)) >= 0.5:
                groups["互相重复"].append(f"{n} 行和 {n2} 行，{r:.0%}：{bare(x)[:60]}")
        if (m := re.search(r"\d{4}-\d{2}-\d{2}", x)) and (today - dt.date.fromisoformat(m.group(0))).days > a.days:
            groups[f"超过 {a.days} 天没更新"].append(f"{n} 行：{bare(x)[:80]}")
        if len(x) > 400:
            groups["太长"].append(f"{n} 行 {len(x)} 字符：{bare(x)[:60]}")
    text = "\n".join(x for _, _, x in facts)
    for f in sorted((HOME / "memory").rglob("*.md")):
        rel = str(f.relative_to(HOME))
        if rel not in text and not re.fullmatch(r"\d{4}-\d{2}(-\d{2})?", f.stem):  # 按日、按月的流水是 Orca 自己记的
            groups["没人指向的专题"].append(rel)
    for k, v in groups.items():
        if v:
            print(f"\n{k}（{len(v)}）\n" + "\n".join("- " + x for x in v))
    if not any(groups.values()):
        print("没有要整理的")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("find"); q.add_argument("words", nargs="+"); q.add_argument("-k", type=int, default=5)
    q = s.add_parser("check"); q.add_argument("line")
    q = s.add_parser("weekly"); q.add_argument("--days", type=int, default=90)
    a = p.parse_args()
    sys.exit({"find": find, "check": check, "weekly": weekly}[a.cmd](a) or 0)
