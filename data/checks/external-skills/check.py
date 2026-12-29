#!/usr/bin/env python3
"""外部技能接入验收：九个 ThreeFish-AI 技能和全局规约 agents.md 只链接不拷贝，这份逐条验。

验的是本仓库提交过的 HEAD（git show / git ls-tree / git diff），基线是 HEAD 跟 origin/main
的合并基点；没提交的不看，家目录里的同名文件也不当被测对象。家目录只读链接和它指到的
仓库 HEAD，不联网（home.py doctor 自查 gh 登录和额度，算它自己的）。

用法：在 Maxwell 仓库的工作目录里跑
  python3 -B check.py [编号 …]    # 不带编号验全部 1-12；全过退出 0，有没过退出 1，脚本自己出错退出 2
"""
import atexit, json, os, pathlib, pwd, re, shutil, signal, subprocess, sys, tempfile

SKILLS = ["commit", "pr-feature", "preening-substrate", "guided-learn", "vibe-video",
          "vibe-tts", "vibe-stock", "review-once", "rsi"]
FACULTY = ["👁️ 慧眼 · 感知", "💎 本心 · 内化", "🧠 元神 · 坐照", "✋ 妙手 · 知行", "🗣️ 喉舌 · 影响", "通用"]
NAMES = {1: "清单列全了", 2: "版本对得上", 3: "文档链接齐", 4: "SOUL 写了先后", 5: "派活模板写了",
         6: "规矩补 commit 和 rsi", 7: "自检多一样", 8: "证据在仓库里", 9: "只动该动的",
         10: "能公开", 11: "写法合规", 12: "踩坑记录的索引没断"}
OWN_FILES = ["SOUL.md", "skills/action/SKILL.md", "skills/internalization/scripts/home.py", "docs/.agents/issue.md"]
OWN_DIRS = ["skills/action/references/", "skills/_evals/", "docs/concepts/", "data/checks/external-skills/"]
MANIFEST = "skills/action/references/external-skills.json"
HEX9 = re.compile(r"[0-9a-f]{9}")
HOME = pathlib.Path.home()
# public_check 的词表在 Bot 家目录：认 MAXWELL_HOME，没有就落到部署位置；
# 用 pwd 取真实家目录，不跟 HOME 环境变量走，免得测试换 HOME 时找错
USER_HOME = pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir)
MAXWELL = pathlib.Path(os.environ["MAXWELL_HOME"]) if "MAXWELL_HOME" in os.environ \
    else USER_HOME / ".orca/bots/attention"
ctx = {}


def git(*args, binary=False):
    r = subprocess.run(["git", *args], capture_output=True, timeout=60)
    if r.returncode:
        raise subprocess.CalledProcessError(r.returncode, "git " + args[0])
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")


def head_file(path, binary=False):
    try:
        return git("show", f"HEAD:{path}", binary=binary)
    except subprocess.CalledProcessError:
        return None


def paras(text):
    """段落或列表项：空行分段；整段多数行是列表符号的按行拆成一项一条。"""
    out = []
    for block in re.split(r"\n\s*\n", text):
        lines = [l for l in block.splitlines() if l.strip()]
        listed = sum(l.lstrip().startswith(("-", "*", "+")) for l in lines)
        out.extend(lines if listed and listed > len(lines) / 2 else [block])
    return out


def changed():
    got = {}
    for line in git("diff", "--name-status", "-M", ctx["base"], "HEAD").splitlines():
        parts = line.split("\t")
        for name in parts[1:]:
            got.setdefault(name, set()).add(parts[0][0])
    return got


def manifest():
    raw = head_file(MANIFEST)
    if raw is None:
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def pin_ok(p):
    return isinstance(p, str) and HEX9.fullmatch(p)


def link_head(link):
    """链接指到的仓库 HEAD 短号；不是链接、断链、不是仓库都说明原因。"""
    if not link.is_symlink():
        return None, "不是链接"
    target = pathlib.Path(os.path.realpath(link))
    d = target if target.is_dir() else target.parent
    try:
        git("-C", str(d), "rev-parse", "--verify", "HEAD")
    except subprocess.CalledProcessError:
        return None, f"指到的 {d} 不是 Git 仓库"
    except (OSError, subprocess.TimeoutExpired):
        return None, f"指到的 {d} 读不了"
    return git("-C", str(d), "rev-parse", "HEAD").strip()[:9], None


def c1():
    raw = head_file(MANIFEST)
    if raw is None:
        return [f"{MANIFEST} 在 HEAD 里没有，该交这份清单"]
    try:
        data = json.loads(raw)
    except ValueError as e:
        return [f"{MANIFEST} 读不通（{e}），该是合法 JSON"]
    if not isinstance(data, dict):
        return [f"{MANIFEST} 顶层不是对象，该是 JSON 对象"]
    f = []
    ss = data.get("skills")
    if not isinstance(ss, list):
        return ["skills 不是数组，该是九项的数组"]
    names = [x.get("name") for x in ss if isinstance(x, dict)]
    if len(ss) != 9:
        f.append(f"skills 有 {len(ss)} 项，该正好 9 项")
    for n in SKILLS:
        c = names.count(n)
        if c == 0:
            f.append(f"skills 里缺 {n}")
        elif c > 1:
            f.append(f"skills 里 {n} 重复了 {c} 次")
    extra = sorted({n for n in names if n not in SKILLS})
    if extra:
        f.append(f"skills 里多了 {'、'.join(map(str, extra))}，该只有那九个")
    by = {x.get("name"): x for x in ss if isinstance(x, dict)}
    for n in SKILLS:
        it = by.get(n)
        if not isinstance(it, dict):
            continue
        if it.get("faculty") not in FACULTY:
            f.append(f"{n} 的 faculty 是 {it.get('faculty')!r}，该是六个系部取值之一")
        if not pin_ok(it.get("pinned")):
            f.append(f"{n} 的 pinned 是 {it.get('pinned')!r}，该是 9 位小写十六进制提交短号")
        u = it.get("use")
        if not (isinstance(u, str) and u.strip()):
            f.append(f"{n} 的 use 是空的，该写一句话什么时候用")
    rules = data.get("rules")
    if not isinstance(rules, list):
        f.append("rules 不是数组")
    else:
        hit = next((r for r in rules if isinstance(r, dict) and r.get("name") == "agents.md"), None)
        if hit is None:
            f.append("rules 里没有 agents.md 这一项")
        elif not pin_ok(hit.get("pinned")):
            f.append(f"agents.md 的 pinned 是 {hit.get('pinned')!r}，该是 9 位小写十六进制提交短号")
    return f


def c2():
    data = manifest()
    if data is None:
        return [f"{MANIFEST} 在 HEAD 里读不到或读不通，版本没得对"]
    pins = {x.get("name"): x.get("pinned") for x in data.get("skills", []) if isinstance(x, dict)}
    agents = next((r.get("pinned") for r in data.get("rules", [])
                   if isinstance(r, dict) and r.get("name") == "agents.md"), None)
    f = []
    for n in SKILLS:
        h, why = link_head(HOME / ".claude/skills" / n)
        if why:
            f.append(f"~/.claude/skills/{n} {why}，该链到这个技能的 Git 仓库")
        elif not pin_ok(pins.get(n)):
            f.append(f"{n} 在清单里没有合规的 pinned，该钉上链接仓库的 HEAD 短号")
        elif h != pins[n]:
            f.append(f"{n} 清单钉的 {pins[n]}，链接指到的仓库 HEAD 是 {h}，该钉当前 HEAD")
    h, why = link_head(HOME / ".codex/AGENTS.md")
    if why:
        f.append(f"~/.codex/AGENTS.md {why}，该链到规约仓库")
    elif not pin_ok(agents):
        f.append("agents.md 在清单里没有合规的 pinned，该钉上规约仓库的 HEAD 短号")
    elif h != agents:
        f.append(f"agents.md 清单钉的 {agents}，链接指到的仓库 HEAD 是 {h}，该钉当前 HEAD")
    return f


def c3():
    h, why = link_head(HOME / ".codex/AGENTS.md")
    if why:
        return [f"~/.codex/AGENTS.md {why}，规约仓库定位不了"]
    target = pathlib.Path(os.path.realpath(HOME / ".codex/AGENTS.md"))
    d = target if target.is_dir() else target.parent
    try:
        top = pathlib.Path(git("-C", str(d), "rev-parse", "--show-toplevel").strip())
    except subprocess.CalledProcessError:
        return [f"~/.codex/AGENTS.md 指到的 {d} 不是 Git 仓库"]
    docs = top / "docs"
    if not docs.is_dir():
        return [f"规约仓库 {top} 里没有 docs/，该有一批规约文档"]
    # 只看 docs/ 顶层：sync.sh 只链接 docs/*.md，子目录里的不分发
    mds = sorted(p.name for p in docs.glob("*.md"))
    if not mds:
        return [f"规约仓库 {top}/docs 下没有 .md，该有一批规约文档"]
    f = []
    for name in mds:
        t = HOME / ".agents/docs" / name
        if not t.is_symlink():
            f.append(f"~/.agents/docs/{name} 不是链接，该链到规约仓库这份文档")
            continue
        try:
            with open(t, "rb") as fh:
                fh.read(4096)
        except OSError:
            f.append(f"~/.agents/docs/{name} 链接断了，读不通")
    return f


def c4():
    soul = head_file("SOUL.md")
    if soul is None:
        return ["SOUL.md 在 HEAD 里没有"]
    f = [f"SOUL.md 里没有「{s}」" for s in
         ["external-skills.json", "以 Maxwell 为准", "技能自带的检验", "vibe-stock", ".vibe-stock/"]
         if s not in soul]
    hit = [b for b in re.split(r"\n\s*\n", soul) if "技能自带的检验" in b]
    if hit and not any("PR 的评审" in b for b in hit):
        f.append("「技能自带的检验」那段里没有「PR 的评审」，该写明 PR 的评审照旧单开 worker")
    if not any(l.lstrip().startswith("|") and "vibe-stock" in l and any(x in l for x in FACULTY)
               for l in soul.splitlines()):
        f.append("路由表里没有一行同时有 vibe-stock 和一个系部名")
    return f


def c5():
    w = head_file("skills/action/references/worker.md")
    if w is None:
        return ["skills/action/references/worker.md 在 HEAD 里没有"]
    f = [f"worker.md 里没有「{s}」" for s in
         ["agents.md", "以 Maxwell 为准", "Playwright", "扫", "Orca 事项"] if s not in w]
    try:
        old = git("show", f"{ctx['base']}:skills/action/references/worker.md").splitlines()
    except subprocess.CalledProcessError:
        old = []
    # 这两类行可以不在：说不用会话里的子代理的，和派 worker 时写 claude-sonnet-5-6 的命令
    spare = ("不用会话里的子代理", "claude-sonnet-5-6")
    now = set(w.splitlines())
    gone = [l for l in old if l.strip() and not any(x in l for x in spare) and l not in now]
    f.extend(f"基线里的一行没了：「{l.strip()[:60]}」" for l in gone)
    return f


def c6():
    s = head_file("skills/action/SKILL.md")
    if s is None:
        return ["skills/action/SKILL.md 在 HEAD 里没有"]
    f = []
    if "commit" not in s:
        f.append("SKILL.md 里没有「commit」，该写明外部技能的 commit 怎么用")
    elif not any("commit" in u and "public_check.py" in u for u in paras(s)):
        f.append("提到 commit 的段落或列表项里没有 public_check.py，该在同一块里写明推送前照旧扫")
    if "rsi" not in s:
        f.append("SKILL.md 里没有「rsi」，该写明自改进回路怎么走")
    return f


def c7():
    # 去掉 MAXWELL_HOME 再跑：带着它，doctor 会去读 Bot 家目录的清单，不是这份工作目录里的
    env = {k: v for k, v in os.environ.items() if k != "MAXWELL_HOME"}
    try:
        r = subprocess.run([sys.executable, "-B", "skills/internalization/scripts/home.py", "doctor"],
                           capture_output=True, timeout=45, cwd=ctx["cwd"], env=env)
    except subprocess.TimeoutExpired:
        return ["home.py doctor 45 秒没跑完，看不到那一行"]
    out = r.stdout.decode("utf-8", "replace")
    if any(l.startswith("好") and "外部技能" in l for l in out.splitlines()):
        return []
    seen = "／".join(l.strip()[:30] for l in out.splitlines()[:3]) or "没有任何输出"
    return [f"doctor 输出里没有以「好」开头、含「外部技能」的一行（开头几行是：{seen}），该有一条外部技能自检且这会儿是好的"]


def c8():
    d = "data/checks/external-skills/"
    f = []
    mp3 = head_file(d + "vibe-tts-edge.mp3", binary=True)
    size = len(mp3) if mp3 is not None else 0
    if mp3 is None or size <= 10240:
        f.append(f"{d}vibe-tts-edge.mp3 在 HEAD 里没有或不超过 10 KB（{size} 字节），该放一段真配出来的音频")
    elif not (mp3[:3] == b"ID3" or (mp3[0] == 0xFF and mp3[1] & 0xE0 == 0xE0)):
        f.append(f"{d}vibe-tts-edge.mp3 开头既不是 ID3 也不是 MPEG 帧同步，不像 mp3")
    for name in ("review-once.md", "report.md"):
        b = head_file(d + name, binary=True)
        size = len(b) if b is not None else 0
        if b is None or size <= 300:
            f.append(f"{d}{name} 在 HEAD 里没有或不超过 300 字节（{size} 字节），该放真跑过的记录")
    rev = head_file(d + "review-once.md")
    if rev and not [m for m in re.findall(r"`([^`\n]+)`", rev) if m in ctx["tree"]]:
        f.append(f"{d}review-once.md 里反引号包的路径没有一个在 HEAD 里存在，该写明被评的文件")
    return f


def allowed(p):
    return p in OWN_FILES or any(p.startswith(d) for d in OWN_DIRS)


def c9():
    f = []
    for p, kinds in sorted(ctx["changed"].items()):
        if not allowed(p):
            f.append(f"{p} 是基线之后{'删掉' if 'D' in kinds else '动了'}的，不在该动的范围里")
    for name in ("README.md", ".claude/settings.json"):
        try:
            a = git("rev-parse", f"{ctx['base']}:{name}").strip()
            b = git("rev-parse", f"HEAD:{name}").strip()
        except subprocess.CalledProcessError:
            continue
        if a != b:
            f.append(f"{name} 基线之后动过，该一个字节都不变")
    return f


def c10():
    texts = sorted(p for p, k in ctx["changed"].items() if "D" not in k and not p.endswith(".mp3"))
    if not texts:
        return []
    paths = []
    for i, p in enumerate(texts):
        b = head_file(p, binary=True)
        if b is None:
            continue
        t = ctx["tmp"] / f"{i:02d}-{pathlib.Path(p).name}"
        t.write_bytes(b)
        paths.append(str(t))
    if not paths:
        return []
    env = dict(os.environ, MAXWELL_HOME=str(MAXWELL))
    try:
        r = subprocess.run([sys.executable, "-B", "skills/influence/scripts/public_check.py", *paths],
                           capture_output=True, timeout=30, cwd=ctx["cwd"], env=env)
    except subprocess.TimeoutExpired:
        return ["public_check.py 30 秒没扫完"]
    if r.returncode == 0:
        return []
    out = [l.strip() for l in (r.stdout + r.stderr).decode("utf-8", "replace").splitlines() if l.strip()]
    return ["public_check.py 有命中，该清干净再交：" + "；".join(l[:80] for l in out[:2])]


def code_mask(lines):
    mask, on = [], False
    for l in lines:
        fence = l.strip().startswith("```")
        mask.append(on or fence)
        if fence:
            on = not on
    return mask


def plain(line):
    s = line.strip()
    return bool(s) and not s.startswith(("#", "|", ">", "`", "~", "- ", "* ", "+ ")) \
        and not re.match(r"\d+[.)]\s", s) and line[:1] not in (" ", "\t")


def added_lines(path):
    """基线以来新加的行：最终文件行号 → 那一行的字。"""
    try:
        diff = git("diff", "-U0", ctx["base"], "HEAD", "--", path)
    except subprocess.CalledProcessError:
        return {}
    added, new, seen = {}, 0, False
    for l in diff.splitlines():
        if l.startswith("@@"):
            seen = True
            new = int(re.search(r"\+(\d+)", l).group(1)) - 1
        elif seen and l.startswith("+"):
            new += 1
            added[new] = l[1:]
        elif seen and not l.startswith("-"):
            new += 1
    return added


def c11():
    f = []
    for p in sorted(ctx["changed"]):
        if not p.endswith(".md") or "D" in ctx["changed"][p] or p == "docs/.agents/issue.md":
            continue
        body = head_file(p)
        if body is None:
            continue
        lines = body.splitlines()
        added = added_lines(p)
        for n, t in sorted(added.items()):
            if "——" in t:
                f.append(f"{p} 新加的第 {n} 行有「——」，该不用破折号")
        mask = code_mask(lines)

        def plain_at(i):
            return not mask[i] and plain(lines[i])

        for i in range(len(lines) - 1):
            if plain_at(i) and plain_at(i + 1) and (i + 1 in added or i + 2 in added):
                f.append(f"{p} 第 {i + 2} 行跟上一段连着排，像手动折行，该一段占一行")
        h2 = sum(1 for l in lines if re.match(r"##(?!#)\s", l))
        if h2 > 8:
            f.append(f"{p} 有 {h2} 个 ## 章节标题，该不超过 8 个")
        hs = [(len(m.group(1)), i) for i, l in enumerate(lines)
              if (m := re.match(r"^(#{1,6})\s", l)) and not mask[i]]
        for (a, i), (b, j) in zip(hs, hs[1:]):
            if b > a + 1:
                f.append(f"{p} 第 {j + 1} 行标题从 {a} 级跳到 {b} 级，中间该有 {a + 1} 级")
    return f


IDX = re.compile(r"^\|\s*(I-\d+)\s*\|")  # 踩坑记录索引表的一行
BLOCK = re.compile(r'<a id="(I-\d+)"></a>')  # 详情块的开头
DETAIL = re.compile(r"\[详情\]\(#(I-\d+)\)")
LEDGER = "docs/.agents/issue.md"


def ledger(text):
    """踩坑记录：索引行的 ID → 详情链接指到的 ID（没链接是 None），和详情块的 ID。"""
    rows, blocks = {}, set()
    for line in text.splitlines():
        if (m := IDX.match(line)):
            link = DETAIL.search(line)
            rows[m.group(1)] = link.group(1) if link else None
        blocks.update(m.group(1) for m in BLOCK.finditer(line))
    return rows, blocks


def row_bad(i, t, blocks):
    """索引行断了的说明，该怎样；没断返回 None。"""
    if t is None:
        return f"索引行 {i} 没有 [详情](#{i}) 这样的链接，该链到自己的详情块"
    if t != i:
        return f"索引行 {i} 的详情链接指到 {t}，该链到自己的详情块 {i}"
    return None if i in blocks else f"索引行 {i} 的详情链接指到 {i}，HEAD 里没有这个详情块，该补上"


def c12():
    try:
        old_rows, old_blocks = ledger(git("show", f"{ctx['base']}:{LEDGER}"))
    except subprocess.CalledProcessError:
        old_rows, old_blocks = {}, set()
    rows, blocks = ledger(head_file(LEDGER) or "")
    # 基线里本来就断着的不让人补旧账：这些索引行和详情块在 HEAD 里照旧断着也算过
    old_bad = {i for i, t in old_rows.items() if row_bad(i, t, old_blocks)} | (old_blocks - old_rows.keys())
    num = lambda i: int(i[2:])
    f = [f"基线索引表里的 {i} 那一行没了，HEAD 的索引表里该留着同一 ID 的行"
         for i in sorted(old_rows.keys() - rows.keys(), key=num)]
    f += [f"详情块 {i} 没有同 ID 的索引行，该在索引表里补一行"
          for i in sorted((blocks - rows.keys()) - old_bad, key=num)]
    f += [why for i, t in sorted(rows.items(), key=lambda kv: num(kv[0]))
          if i not in old_bad and (why := row_bad(i, t, blocks))]
    return f


CHECKS = {1: c1, 2: c2, 3: c3, 4: c4, 5: c5, 6: c6, 7: c7, 8: c8, 9: c9, 10: c10, 11: c11, 12: c12}


def main(argv):
    nums = []
    for a in argv:
        if not a.isdigit() or not 1 <= int(a) <= 12:
            print(f"编号不认：{a}，该是 1 到 12", file=sys.stderr)
            return 2
        nums.append(int(a))
    nums = sorted(set(nums)) or list(range(1, 13))
    try:
        ctx["cwd"] = os.getcwd()
        ctx["head"] = git("rev-parse", "HEAD").strip()
        ctx["base"] = git("merge-base", "HEAD", "origin/main").strip()
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError) as e:
        print(f"这里不是带 origin/main 的 Git 仓库，验不了：{e}", file=sys.stderr)
        return 2
    ctx["tree"] = set(git("ls-tree", "-r", "--name-only", "HEAD").splitlines())
    ctx["changed"] = changed()
    atexit.register(lambda: shutil.rmtree(ctx.get("tmp", ""), ignore_errors=True))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(2))
    try:
        ctx["tmp"] = pathlib.Path(tempfile.mkdtemp(prefix="maxwell-check-", dir="/private/tmp"))
        bad = False
        for n in nums:
            try:
                found = CHECKS[n]()
            except Exception as e:
                found = [f"这一项查不了：{type(e).__name__} {e}"]
            bad = bad or bool(found)
            out = f"{n} {NAMES[n]}：{'没过：' if found else '过'}"
            if found:
                out += "；".join(found[:12])
                if len(found) > 12:
                    out += f"；还有 {len(found) - 12} 处"
            print(out)
        return 1 if bad else 0
    finally:
        shutil.rmtree(ctx.get("tmp", ""), ignore_errors=True)


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        shutil.rmtree(ctx.get("tmp", ""), ignore_errors=True)
        print("被停掉了，临时目录已清", file=sys.stderr)
        sys.exit(2)
    except SystemExit:
        raise
    except Exception as e:
        shutil.rmtree(ctx.get("tmp", ""), ignore_errors=True)
        print(f"脚本自己出错：{type(e).__name__} {e}", file=sys.stderr)
        sys.exit(2)
