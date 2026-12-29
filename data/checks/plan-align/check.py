"""验收：迁移方案跟实际对得上。

用法：python3 -B check.py <底稿> [编号 …] [--online]
在被验仓库的工作目录里跑，只看已提交的 HEAD。不带编号就全查；--online 另查外链。全过退出 0，否则退出 1。
"""
import collections, concurrent.futures as cf, json, os, pathlib, posixpath, re, signal, subprocess, sys, tempfile, urllib.parse, urllib.request
from functools import cache

HOME = pathlib.Path(__file__).resolve().parents[3]  # 本脚本在 <家目录>/data/checks/<名字>/
MAIN, ATTACH, VIDEOS = "data/plan/replace-negentropy.md", "data/plan/replace-negentropy-附件.md", "data/videos/README.md"
ISSUES, TEMPLATE = "docs/.agents/issue.md", "skills/influence/scripts/videos.py"
NAME = {MAIN: "正文", ATTACH: "附件"}
WORDS, IN_MAIN = ("照做", "改了", "没做", "没验", "验过"), ("改了", "没做", "没验")
URL = r"https?://[^\s)\]>|\u3000-\uffef]+"
Fact = collections.namedtuple("Fact", "approved verdict now evidence")

def git(*args):
    r = subprocess.run(["git", *args], capture_output=True)
    if r.returncode: raise RuntimeError(f"git {' '.join(args)} 失败：{r.stderr.decode(errors='replace').strip()[:200]}")
    return r.stdout.decode()

@cache
def blob(path): return git("show", f"HEAD:{path}")

@cache
def tree(): return set(git("ls-tree", "-r", "-t", "-z", "--full-tree", "--name-only", "HEAD").split("\0")) - {""}

def lines(text):
    """代码块以外的 (行号, 行)。"""
    fence = False
    for n, line in enumerate(text.split("\n"), 1):
        if re.match(r"\s*(```|~~~)", line): fence = not fence
        elif not fence: yield n, line

def cells(line):
    s = line.strip().removeprefix("|")
    if s.endswith("|") and not s.endswith("\\|"): s = s[:-1]
    return [c.strip() for c in re.split(r"(?<!\\)\|", s)]

def plain(s): return re.sub(r"[*`]", "", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", s)).strip()

def table_rows(text):
    """第一格是编号的表格行：(编号, 行号, 各格)。"""
    for n, line in lines(text):
        if line.lstrip().startswith("|") and (first := plain(cells(line)[0])).isdecimal():
            yield int(first), n, cells(line)

@cache
def entries():
    got = collections.defaultdict(list)
    for path in (MAIN, ATTACH):
        for i, n, row in table_rows(blob(path)): got[i].append((path, n, row))
    return dict(got)

def verdicts(row): return [w for c in row[1:-1] if (w := plain(c)) in WORDS]

def numbers(text):
    """数字、日期、时刻；链接地址不算。"""
    text = re.sub(rf"\]\([^)]*\)|{URL}", "] ", text)
    return list(dict.fromkeys(re.findall(r"\d+(?:[.,:/\-]\d+)*", re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", text))))

def written(row):
    """这一行（不算编号格和依据格）写了的数字；带年份的日期也认它的月-日。"""
    got = numbers(" | ".join(row[1:-1]))
    return set(got) | {re.sub(r"^20\d\d-(?=\d\d-\d\d$)", "", t) for t in got}

def links(line):
    line = re.sub(r"`[^`]*`", "", line)
    return re.findall(r"\]\(\s*<?([^\s<>()]+(?:\([^\s()]*\)[^\s<>()]*)?)>?(?:\s+\"[^\"]*\")?\s*\)", line) + re.findall(rf"(?<!\]\()({URL})", line)

def resolve(src, path):
    if not path: return src
    return posixpath.normpath(path[1:] if path.startswith("/") else posixpath.join(posixpath.dirname(src), path))

@cache
def anchors(path):
    text, seen = blob(path), collections.Counter()
    got = set(re.findall(r"<a\s+(?:id|name)=[\"']([^\"']+)[\"']", text))
    for _, line in lines(text):
        if m := re.match(r"#{1,6}\s+(.*?)\s*$", line):
            slug = re.sub(r"[^\w\- ]", "", plain(m[1]).lower()).replace(" ", "-")
            got.add(f"{slug}-{seen[slug]}" if seen[slug] else slug)
            seen[slug] += 1
    return got

def broken(src, target):
    path, _, anchor = target.partition("#")
    dest, anchor = resolve(src, urllib.parse.unquote(path.partition("?")[0])), urllib.parse.unquote(anchor)
    if dest != "." and dest not in tree(): return f"指到 {dest}，HEAD 上没有"
    if anchor and not re.fullmatch(r"L\d+(-L\d+)?", anchor) and anchor not in anchors(dest): return f"的锚点在 {dest} 里没有"

def c1(facts):
    bad = []
    for i, f in facts.items():
        got, home = entries().get(i, []), MAIN if f.verdict in IN_MAIN else ATTACH
        if not got: bad.append(f"第 {i} 条没有行（该在{NAME[home]}，结论{f.verdict}）")
        elif len(got) > 1: bad.append(f"第 {i} 条出现 {len(got)} 次，该只有一次")
        else:
            path, _, row = got[0]
            if path != home: bad.append(f"第 {i} 条在{NAME[path]}，该在{NAME[home]}")
            if verdicts(row) != [f.verdict]: bad.append(f"第 {i} 条结论格是「{'、'.join(verdicts(row)) or '无'}」，该单独一格写「{f.verdict}」")
    return bad + [f"第 {i} 条不在底稿里，不该有这一行" for i in entries() if i not in facts]

def c2(facts):
    bad = []
    for i, f in facts.items():
        if not (need := numbers(f.now)): continue
        if i not in entries(): bad.append(f"第 {i} 条没有行（该带 {'、'.join(need)}）")
        for _, _, row in entries().get(i, []):
            if miss := [t for t in need if t not in written(row)]: bad.append(f"第 {i} 条缺 {'、'.join(miss)}")
    return bad

def c3(facts):
    bad = []
    for i, f in facts.items():
        if i not in entries(): bad.append(f"第 {i} 条没有行，依据没处点")
        for _, _, row in entries().get(i, []):
            if f.evidence.startswith("只在本机"):
                if "只在本机" not in " ".join(row): bad.append(f"第 {i} 条该写明「只在本机」")
            elif not links(row[-1]): bad.append(f"第 {i} 条最后一格是「{row[-1][:20]}」，该是链接")
    return bad + [f"{NAME[path]}第 {n} 行链接 {t} {why}" for path in (MAIN, ATTACH) for n, line in lines(blob(path))
                  for t in links(line) if not re.match(r"[A-Za-z][\w+.\-]*:", t) and (why := broken(path, t))]

def c4(facts):
    corpus = len({p.split("/")[1] for p in tree() if p.startswith("corpus/") and p.count("/") > 1})
    research = sum(p.startswith("docs/research/") and p.endswith(".md") and posixpath.basename(p).lower() != "readme.md" for p in tree())
    skills = [blob(p).count("\n") for p in tree() if re.fullmatch(r"skills/[^/]+/SKILL\.md", p)]
    pages = len(json.loads(blob("data/wiki/last-push.json"))["pages"])
    runs = [json.loads(blob(f"data/evals/triggers/2026-12-27-{t}.json")) for t in ("191444", "191501")]
    total, good = sum(r["all"] for r in runs), sum(r["good"] for r in runs)
    each = {len(v) for r in runs for v in r["rows"].values()}
    search = re.findall(r"^合计\s+(\d+) 题：第 1 名 (\d+)，前 3 (\d+)", blob("data/evals/search-2026-12-27.txt"), re.M)[-1]
    judge = lambda name: [(str(x["skill"]), str(x["base"])) for x in json.loads(blob(f"data/evals/tasks/{name}/judge.json"))]
    rounds, usd = (re.search(rf'"--{k}"[^)]*default=(\d+)', blob("skills/action/scripts/loop.py"))[1] for k in ("rounds", "usd"))
    need = [  # (条目, 该写的数, {单位: 这个单位前面只能是哪些数}, 该有的「甲比乙」)
        (15, [corpus], {}, []), (29, [corpus], {}, []), (1, [research], {}, []), (9, [min(skills), max(skills)], {}, []),
        (17, [pages], {}, []), *((i, [total, good], {"次": {total, good, *each}}, []) for i in (12, 57)),
        (15, search, {}, []), (56, [], {}, judge("report")), (48, [], {}, judge("papers")),
        (11, [rounds, usd], {"轮": {rounds}, "美元": {usd}}, []),
    ]
    bad = []
    for i, values, units, pairs in need:
        want = list(dict.fromkeys([str(v) for v in values] + [x for p in pairs for x in p]))
        shown = "、".join(f"{a} 比 {b}" for a, b in pairs) or "、".join(want)
        if i not in entries(): bad.append(f"第 {i} 条没有行，没得比（仓库现算 {shown}）")
        for _, _, row in entries().get(i, []):
            text = plain(" | ".join(row[1:-1]))
            wrong = [f"没写 {v}" for v in want if v not in written(row)]
            wrong += [f"写着 {m} {u}" for u, ok in units.items() for m in re.findall(rf"(\d+)\s*{u}", text) if m not in map(str, ok)]
            wrong += [f"写着 {a} 比 {b}" for a, b in re.findall(r"(\d+)\s*比\s*(\d+)", text) if pairs and (a, b) not in pairs]
            if wrong: bad.append(f"第 {i} 条{'、'.join(wrong)}（仓库现算 {shown}）")
    return bad

def c5(facts):
    opening = "".join(re.split(r"(?m)^(?=## )", blob(MAIN))[:2])  # 标题加第 1 节
    text = plain(" ".join(line for _, line in lines(opening) if not line.lstrip().startswith("|")))
    count = collections.Counter(w for got in entries().values() for w in verdicts(got[0][2])[:1])
    join, word = r"\s*(?:或者|或|和|、|/|及)\s*", "(?:照做|改了|没做|没验|验过)"
    both = f"(?:照做{join}验过|验过{join}照做)"
    asks = {"一共几条": (rf"(?:一共|总共|合计|共|定的)\s*(\d+)\s*条(?!\s*{word})|(\d+)\s*条(?:里|中)", len(entries())),
            "照做或验过几条": (rf"(\d+)\s*条(?:是)?{both}|{both}(?:的)?(?:有|共|一共)?\s*(\d+)\s*条", count["照做"] + count["验过"]),
            **{f"{w}几条": (rf"(\d+)\s*条(?:是)?{w}|{w}(?:的)?(?:有|共)?\s*(\d+)\s*条(?!\s*{word})", count[w]) for w in IN_MAIN}}
    bad = []
    for label, (pattern, n) in asks.items():
        said = [int("".join(m)) for m in re.findall(pattern, text)]
        if not said: bad.append(f"正文开头没写「{label}」（两份表里数出 {n}）")
        elif n not in said if label == "一共几条" else set(said) != {n}:
            bad.append(f"正文开头「{label}」写的是 {'、'.join(map(str, said))}，两份表里数出 {n}")
    return bad

def c6(facts):
    bad, paras = [], [line for _, line in lines(blob(MAIN)) if "MinerU" in line]
    clauses = [c for p in paras for c in re.split(r"[。；;，,|]", p)]
    neg = [c for c in clauses if re.search("[没未]", c)]
    done = r"(?<![没未])(?<![没未].)(?<![没未]..)(?<![没未]...)[转跑][出通成]?[过了]"  # 前几个字里没有「没、未」的「转出过」
    if not any(re.search(done, p) for p in paras):
        bad.append(f"正文讲 MinerU 处是「{paras[0].strip('- ')[:40] if paras else '无'}」，该写明它真转出过结果")
    if not any(resolve(MAIN, urllib.parse.unquote(t.partition('#')[0])) == ISSUES and t.partition("#")[2].lower().startswith("i-280")
               for p in paras for t in links(p)):
        bad.append(f"正文讲 MinerU 处没链到 I-280，该链 ../../{ISSUES}#I-280")
    if miss := [w for w in ("vlm", "Marker", "OpenDataLoader", "smart") if w.lower() not in " ".join(neg).lower()]:
        bad.append(f"正文「没真转过」的那句没点到 {'、'.join(miss)}")
    if any(re.search(r"MinerU(?!\s*的?\s*`?(?:vlm|pipeline))", c, re.I) and re.search("[没未][^。；，]{0,6}?[转跑]|vlm|Marker|OpenDataLoader|smart", c, re.I) for c in neg):
        bad.append("正文把整个 MinerU 算作没真转过，该只写 MinerU 的 vlm 后端")
    readme, template = blob(VIDEOS), blob(TEMPLATE)
    if "去原仓改" in readme: bad.append("视频说明还写着「去原仓改」，该照 videos.py 的模板写")
    for label, start, cut in (("讲怎么改的那句", r".*主人点名", None), ("source/ 那一行", r"\| `source/` \|", 3)):
        want, got = (next((" | ".join(cells(line)[:cut]) if cut else line for line in t.split("\n") if re.match(start, line)), "") for t in (template, readme))
        if not want or got != want:
            at = max(next((i for i, (a, b) in enumerate(zip(want, got)) if a != b), 0) - 6, 0)  # 从第一个不一样的字前几个字起摘
            bad.append(f"视频说明{label}是「…{got[at:at + 40]}」，videos.py 模板是「…{want[at:at + 40]}」")
    for n, line in lines(blob(ATTACH)):
        for part in cells(line) if line.lstrip().startswith("|") else re.split("[。；]", line):
            if re.search(r"去原仓改|改\s*\[?视频说明|视频说明[^。；]{0,30}[要待该]改", part) and not re.search("已做完|已改|改了|改完|改掉了", part):
                bad.append(f"附件第 {n} 行还挂着待办「{plain(part)[:30]}」，该写已做完")
    return bad

def c7(facts):
    bad = []
    for path in (MAIN, ATTACH):
        text, level, last, prev = blob(path), 0, 0, ("blank", "")
        heads = [(n, len(m[1])) for n, line in lines(text) if (m := re.match(r"(#{1,6})\s", line))]
        if (top := sum(h == 2 for _, h in heads)) > 8: bad.append(f"{NAME[path]}有 {top} 个一级章节，该不超过 8")
        for n, h in heads:
            if h > level + 1: bad.append(f"{NAME[path]}第 {n} 行标题从 {level} 级跳到 {h} 级，该逐级")
            level = h
        body = re.sub(rf"\]\([^)]*\)|{URL}", "]", "\n".join(line for _, line in lines(text)))
        size = len(re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]|[A-Za-z]+(?:['’\-][A-Za-z]+)*", body))
        if size > 6000: bad.append(f"{NAME[path]}中文字加英文词 {size} 个，该不超过 6000")
        bad += [f"{NAME[path]}第 {n} 行有「——」，该换成冒号、括号或逗号" for n, line in enumerate(text.split("\n"), 1) if "——" in line]
        for n, line in lines(text):
            kinds = (("blank", r"\s*$"), ("item", r"\s*([-*+]|\d+[.)])\s"), ("quote", r"\s*>"), ("block", r"\s*(#{1,6}\s|\||<|([-*_]\s*){3,}$)"))
            kind = next((k for k, p in kinds if re.match(p, line)), "text")
            joined = kind == "text" and prev[0] in ("text", "item", "quote") or kind == prev[0] == "quote" and all(
                s.strip(" >") for s in (line, prev[1])) and not re.match(r"[\s>]*([-*+]|\d+[.)])\s", line)
            if joined and n == last + 1 and not prev[1].endswith(("\\", "<br>", "  ")):
                bad.append(f"{NAME[path]}第 {n} 行接着上一行折了行，该一段占一行")
            last, prev = n, (kind, line)
    return bad

def c8(facts):
    base = git("merge-base", "HEAD", "origin/main").strip()
    changed = set(git("-c", "diff.relative=false", "diff", "--name-only", "--no-renames", "-z", base, "HEAD").split("\0")) - {""}
    if not changed & {MAIN, ATTACH, VIDEOS}: return [f"跟合并基点 {base[:9]} 比，正文、附件、视频说明一份都没改，没得比"] + [f"改了不该动的 {p}" for p in sorted(changed - {ISSUES})]
    return [f"改了不该动的 {p}，该只动正文、附件、视频说明（和 {ISSUES}）" for p in sorted(changed - {MAIN, ATTACH, VIDEOS, ISSUES})]

def c9(facts):
    scanner = HOME / "skills/influence/scripts/public_check.py"
    with tempfile.TemporaryDirectory(prefix="plan-align-", dir="/private/tmp") as tmp:
        for path in (MAIN, ATTACH, VIDEOS):
            out = pathlib.Path(tmp, path)
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(blob(path), encoding="utf-8")
        r = subprocess.run([sys.executable, "-B", str(scanner), tmp], capture_output=True, encoding="utf-8", timeout=60, env={**os.environ, "MAXWELL_HOME": str(HOME)})
    out = re.sub(rf"\S*{re.escape(os.path.basename(tmp))}/", "", r.stdout + r.stderr)
    return [f"public_check 退出 {r.returncode}，该没有命中：{line.strip()}" for line in out.splitlines() if line.strip()] or ["public_check 没有输出就失败了"] if r.returncode else []

def online(facts):
    def why(url):
        url = urllib.parse.quote(url.partition("#")[0], safe=":/?=&%+,;@!$'()*-._~")
        for _ in range(3):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "plan-check"}), timeout=15): return None
            except Exception as e: error = f"{type(e).__name__} {getattr(e, 'code', '')}".strip()
        return error
    urls = list(dict.fromkeys(t for path in (MAIN, ATTACH) for _, line in lines(blob(path)) for t in links(line) if re.match(URL, t)))
    with cf.ThreadPoolExecutor(8) as pool:
        return [f"{u} 打不开（{e}），该打得开" for u, e in zip(urls, pool.map(why, urls)) if e] if urls else ["两份文件里一个外链都没有，没得比"]

CHECKS = {1: ("条目齐", c1), 2: ("数字没丢", c2), 3: ("依据点得开", c3), 4: ("数字跟仓库对得上", c4), 5: ("正文开头的合计", c5),
          6: ("三处旧说法改掉了", c6), 7: ("写法", c7), 8: ("只动该动的", c8), 9: ("能公开", c9), 10: ("外链打得开", online)}

def main(argv):
    args = [a for a in argv if a != "--online"]
    if not args or not all(a.isdecimal() and 0 < int(a) < 10 for a in args[1:]): sys.exit(__doc__)
    facts = {i: Fact(*row[1:]) for i, _, row in table_rows(pathlib.Path(args[0]).read_text(encoding="utf-8")) if len(row) == 5}
    if not facts: sys.exit(f"底稿 {args[0]} 里没认出条目，该是五格的表格行")
    git("rev-parse", "--verify", "HEAD")
    failed, nums = False, sorted({int(a) for a in args[1:]}) or list(range(1, 10))
    for num in nums + [10] * ("--online" in argv):
        name, check = CHECKS[num]
        try: bad = check(facts)
        except Exception as e: bad = [f"查不下去：{type(e).__name__} {e}"]
        failed = failed or bool(bad)
        more = f"；还剩 {len(bad) - 12} 处" if len(bad) > 12 else ""
        print(f"{num} {name}：" + (f"没过：{'；'.join(bad[:12])}{more}" if bad else "过"), flush=True)
    return 1 if failed else 0

if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # 让临时目录照样删掉
    sys.exit(main(sys.argv[1:]))
