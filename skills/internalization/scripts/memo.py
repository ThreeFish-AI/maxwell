"""记忆的查重、查得到和每周整理。只读：改 MEMORY.md 由会话自己动手，删行用 orca bot memory forget。

  memo.py find 词 词          在 MEMORY.md 和 memory/ 里找，按沾到的词数排
  memo.py check '要写的那一行'   写之前过一遍：密钥、相对日期、状态话、跟哪行重复
  memo.py weekly              列出要整理的候选：总大小、路径失效、互相重复、太久、太长、没人指向的专题、Skill 里对不上的命令
  memo.py said [--days 7]     主人亲口说过的话：聊天里打的字和 Item 上答的，按时间排，拿来跟规矩对
"""
import argparse, concurrent.futures as cf, datetime as dt, json, os, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve()
HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or HERE.parents[3])
sys.path[:0] = [str(HERE.parents[2] / "influence/scripts")]
sys.dont_write_bytecode = True
from public_check import hunt, secrets

CAP = 15  # KB
STATUS = re.compile(r"正在|进行中|待办|还没做|下一步|稍后|已派|等你回复|TODO", re.I)
RELATIVE = re.compile(r"今天|明天|昨天|刚刚|刚才|上周|下周|本周|这几天|最近几天")
ORCA = os.environ.get("ORCA_CLI_COMMAND") or "/Applications/Orca.app/Contents/Resources/bin/orca"
CHATS = pathlib.Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(HOME))  # Claude Code 存对话记录的地方
NOTE = re.compile(r"\[(?:Orca|Your|Since your|Conversation context)\b")  # Orca 塞在主人那句话前面的说明，都这么开头
OTHERS = ("[Orca sent this automation", "You are working inside Orca", "[Request interrupted", "[SYSTEM NOTIFICATION", "Base directory for this skill", "<")  # 定时、派活、系统通知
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


def orca(*args):
    r = subprocess.run([ORCA, *args, "--json"], capture_output=True, text=True, timeout=60)
    try: return json.loads(r.stdout)["result"]
    except (ValueError, KeyError, TypeError): sys.exit(f"读不到 orca {' '.join(args[:3])}：{(r.stderr or r.stdout).strip()[-200:]}")


def typed(text, end):
    """一条用户侧消息里主人自己打的字，不是主人说的回空。前面的说明可能叠好几层，一层层剥；end 是 SOUL.md 的最后一行。"""
    text = re.sub(r"<system-reminder>.*?</system-reminder>", "", text, flags=re.S).strip()
    if re.search(r"(?m)^──── From:", text): return ""  # 别的 agent 的信
    while NOTE.match(text) and not text.startswith(OTHERS):
        rows = text.split("\n"); first = next((i for i, x in enumerate(rows) if x.endswith("]")), 0)
        cut = max(i for i, x in enumerate(rows) if i == first or x in (">>>", end) or NOTE.match(x) and x.endswith("]") or x.startswith("If your owner's message"))
        text = "\n".join(rows[cut + 1:]).strip()
    return "" if text.startswith(OTHERS) else text


def chatted(since):
    """聊天里的。只看 Orca 往里塞过说明的对话，worker 和评测开的没有。"""
    soul = HOME / "SOUL.md"; end = soul.read_text().strip().split("\n")[-1] if soul.exists() else ""
    for f in sorted(CHATS.glob("*.jsonl")):
        if f.stat().st_mtime < since: continue
        got = []
        for line in f.open(errors="replace"):
            if '"user"' not in line: continue
            try: d = json.loads(line)
            except ValueError: continue
            if d.get("type") != "user" or d.get("isMeta") or d.get("isSidechain") or d.get("isCompactSummary"): continue
            c = (d.get("message") or {}).get("content")
            got.append((dt.datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")).timestamp(), c if isinstance(c, str) else "\n".join(x.get("text", "") for x in c or [] if x.get("type") == "text")))
        if any(NOTE.match(t.strip()) for _, t in got): yield from ((at, "聊天", x) for at, t in got if at >= since and (x := typed(t, end)))


def answered(since):
    """Item 上答的。谁写的由 Orca 记着，不用猜。"""
    def one(i):
        out, after = [], ()
        while got := orca("bot", "item", "show", str(i["number"]), *after).get("events"):
            if ("--after", got[-1]["id"]) == after: break
            out += got; after = ("--after", got[-1]["id"])
        return [(e["at"] / 1000, f"Item {i['number']}", e["data"].get("text", "")) for e in {e["id"]: e for e in out}.values() if e["kind"] == "commented" and (e.get("actor") or {}).get("kind") == "owner"]
    bot, items, more = json.loads((HOME / "bot.json").read_text())["name"], [], ()
    while more is not None:
        got = orca("bot", "item", "list", "--bot", bot, "--all", "--limit", "100", *more); items += got["items"]
        more = ("--cursor", got["nextCursor"]) if got.get("nextCursor") else None
    with cf.ThreadPoolExecutor(6) as ex: return [x for got in ex.map(one, (i for i in items if i["updatedAt"] / 1000 >= since)) for x in got if x[0] >= since]


def said(a):
    since, rs, seen = (dt.datetime.now() - dt.timedelta(days=a.days)).timestamp(), secrets(), set()
    for at, where, text in sorted([*chatted(since), *answered(since)]):
        if text in seen: continue
        seen.add(text); kind = next((k for k, _ in hunt(rs, text)), ""); line = re.sub(r"\s*\n\s*", " / ", text)
        print(f"{dt.datetime.fromtimestamp(at):%m-%d %H:%M}  {where}  " + (f"（命中「{kind}」，不显示，去原处看）" if kind else line[:600] + "…" * (len(line) > 600)))
    print(f"\n近 {a.days:g} 天 {len(seen)} 句。逐句想：以后还算数的，SOUL.md、MEMORY.md 和 Skill 里写了没有，写的跟它一不一样。" if seen else f"近 {a.days:g} 天没找到主人说的话")
    return 0 if seen else 1


def stale():
    """README、SOUL.md 和 Skill 里写的命令，脚本没了或没有那个子命令的。会话碰上了会自己绕过去，不报，所以在这里查。
    只认写了 `skills/…`、`${CLAUDE_SKILL_DIR}/…` 路径的和用简称的两种写法，光写 `memo.py weekly` 的不查。"""
    docs = {f: f.read_text().replace('"${CLAUDE_SKILL_DIR}"', "${CLAUDE_SKILL_DIR}") for f in [HOME / "README.md", HOME / "SOUL.md", *sorted((HOME / "skills").rglob("*.md"))] if f.exists()}
    command = r"""python3 (?:-\w )*["']?(?:<[^>\n]+>/)?((?:\$\{CLAUDE_SKILL_DIR\}|skills)/[^\s"'`]+?\.py)["']?"""
    script = lambda f, path: os.path.normpath(path.replace("${CLAUDE_SKILL_DIR}", "/".join((at := f.relative_to(HOME).parts)[:3 if at[1:2] == ("arsenal",) else 2])))  # 换成这份文档所在技能的目录，法器多一层
    alias = {k: script(f, v) for f, t in docs.items() for k, v in re.findall(rf"`([A-Z]{{2,}})` 指 `{command}`", t)}
    for f, t in docs.items():
        for m in re.finditer(rf"{command}(?: +([a-z][\w-]*))?|(?:`|^[ \t]*)([A-Z]{{2,}}) ([a-z][\w-]*)", t, re.M):
            path, sub = (script(f, m[1]), m[2]) if m[1] else (alias.get(m[3]), m[4])
            if not path: continue
            code = (HOME / path).read_text() if (HOME / path).exists() else None
            if code is None or sub and "add_parser(" in code and f'"{sub}"' not in code:
                yield f"{f.relative_to(HOME)}:{t.count(chr(10), 0, m.start()) + 1} {path}" + (" 没有这个脚本" if code is None else f" 没有 {sub}")


def weekly(a):
    rows = list(lines())
    facts = [(f, n, x) for f, n, x in rows if f.name == "MEMORY.md"]
    size = sum(f.stat().st_size for f in (HOME / "SOUL.md", HOME / "MEMORY.md") if f.exists()) / 1024  # 每段对话都要读的
    print(f"SOUL.md 加 MEMORY.md {size:.1f} KB，" + (f"超了 {CAP} KB，该减了" if size > CAP else f"没过 {CAP} KB") + f"；MEMORY.md {len(facts)} 行；memory/ 里 {len({f for f, _, _ in rows if f.name != 'MEMORY.md'})} 篇")
    today, groups = dt.date.today(), {k: [] for k in ("路径不存在", "互相重复", f"超过 {a.days} 天没更新", "太长", "没人指向的专题", "对不上的命令")}
    groups["对不上的命令"] = list(stale())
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
    q = s.add_parser("said"); q.add_argument("--days", type=float, default=7)
    a = p.parse_args()
    sys.exit({"find": find, "check": check, "weekly": weekly, "said": said}[a.cmd](a) or 0)
