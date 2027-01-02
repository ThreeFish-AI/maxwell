"""长任务循环：立契约、判一轮、记账、决定还跑不跑。契约和账本放在执行者的工作目录之外。
只是放在外面，同一个系统用户写得进去：契约有指纹核对；账本和隔离记录旁边另记整份的哈希（.mark），改过、删过、插过行就停下。
这只防手滑和走捷径，不防存心把整套记号重算一遍的。

  loop.py new 任务名 --repo 仓库 --base origin/分支 --goal 目标 --out 不做什么 --check '验收命令' [--risk 低|中|高]
          [--case '给什么输入 | 该看到什么' ...] [--tests '路径或通配' ...] [--setup '准备命令']
          [--protect '路径或通配' ...] [--open 故意不护的路径 ...] [--rounds 10] [--usd 40] [--until 2026-12-31T18:00]
                                                         风险定要不要评审：低不用，中和高（不写就是高）评一次，改完不再评
                                                         --case 是清单，从 1 编号。--tests 是归 worker 写、放开不护的测试：判的时候多查清单条条有测试、
                                                         干净目录里（先跑 --setup）也过、换回旧代码它自己报没过，都对就不用另判基线。
                                                         --protect 也对得上的，写得更细的算
  loop.py recheck 任务名 --why 理由 [--allow 文件] [--out 不做什么] [--usd 75] [--rounds 5] [--setup '准备命令']
                                                         验收脚本由我改过之后重记哈希；主人点头放宽的（受保护文件、不做什么、花费、轮次）、补的准备命令改进契约。都换新指纹
  loop.py fence --worktree 路径 [--allow-claude]         把隔离设置和六个技能的链接放进去，派 worker 之前跑。活里要试跑 claude -p 的才加后面那个
  loop.py judge 任务名 --worktree 路径 --digest 指纹     核对隔离设置和受保护文件，写好给评审的补丁就打出路径，再跑验收命令。验收脚本自己崩了的记「没验成」，不占轮次
  loop.py review 任务名 --file review-<轮次>.json --worktree 路径 [--second review-<轮次>b.json] [--round 第几轮] [--model claude-sonnet-5-6]
                                                         记到评审看的那一轮，文件名里没有轮次就写 --round。先到会话记录里核它用的模型。别的 Agent 评的、本机没有记录，--worktree 换成 --unchecked '哪个 Agent、为什么'。
                                                         一件活只评一次，评过再记就拒收；记成「未评」的不算，可以重评
  loop.py mark 任务名 --round 第几轮 --note '1 修了' --note '2 判错了：理由' --note '3 不重要：理由'
                                                         记每条意见的结果。必改没标的一直挡着；标「修了」的，内容改过、改完又判过一次通过才算
  loop.py merged 任务名 --pr 号或网址                    合并以后记一笔，时间问 GitHub，没合的不记
  loop.py reviews                                        全部账本里逐条记了意见的评审，汇总成一行；最近合并的 10 件用了多久、首次评审打回几件；复查「只评一次」的头 10 件
  loop.py escaped 任务名 --what '在哪、会怎样'            合进去以后冒出来的主线毛病，记到带出它的那件活上
  loop.py cost 任务名 --worktree 路径 | --usd 3.2         记花费
  loop.py next 任务名                                    达标、继续还是停下

基线认远端的：--base 写 远端/分支 或推上去了的提交号，judge 每次问远端，本机的标签、跟踪引用和 replace 不算数。仓库没有远端的照本机。
工作分支要包含契约记的基线提交。达标只认提交了的内容。验收命令里点名的文件总是护上，--open 写到这个文件本身才放开。
验收命令里不写注释，要写就放进脚本。
"""
import argparse, contextlib, datetime as dt, fcntl, fnmatch, glob, hashlib, json, os, pathlib, posixpath, re, shlex, signal, subprocess, sys, tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "influence/scripts"))
sys.dont_write_bytecode = True
from public_check import LOCKED

HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or pathlib.Path(__file__).resolve().parents[3])
ROOT = HOME / "data/loops"
PASS_SCORE = 85  # 只用来判没有 findings 的老评审，新的分数只记不当门槛
LEVELS, PROOFS, RESULTS = ("必改", "可不改", "原来就有"), ("跑出来的", "读出来的"), ("修了", "判错了", "不重要")
# 改动碰到这些的，契约写什么风险都按高
RISKY = re.compile(r"""(?ix) (?:^|/) (?: (?:public_check|repo|loop|patrol|web|sandbox)\.py | settings[^/]*\.json )$ | (?:^|/) \.(?:claude|github) (?:/|$)
    | ^(?: skills/internalization/public-corpus\.txt | data/public-ok\.txt | data/private-cleared\.json )$""")
# 测试里的 Selenium 默认去拉系统装的 Chrome，那是主人的。改成用它自己下载的测试版，worker 和验收都带上
BROWSER = {"SE_FORCE_BROWSER_DOWNLOAD": "true", "SE_CACHE_PATH": "/private/tmp/negentropy-selenium"}
# 验收听它们的话，放在哪一层都护着，新加的也算
ALWAYS = [f"**/{n}" for n in ("Makefile", "GNUmakefile", "conftest.py", "pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml", "tox.ini")] + [".github/**", ".pre-commit-config.yaml"]
OWN = (".claude", ".context", ".conductor")  # Claude Code 和 Orca 自己放东西的地方，没提交的不算改动
AWAY = {".git", "node_modules", "__pycache__", ".temp", *OWN}  # 依赖、缓存和临时文件不查。依赖目录里改一行也能让验收变绿，judge 会写明
VENV = {".venv", "venv", "env"}
QUIET = AWAY - {".temp"}  # 点名忽略名单里的文件时，依赖、缓存和工具目录里的不列
NEWONLY = [f"**/{n}" for n in ("ruff.toml", ".ruff.toml", "lychee.toml", ".lychee.toml", ".lycheeignore", "vitest.workspace.*")]  # 改原有的是正经活，新冒出来的会左右验收
GIT = {"GIT_NO_REPLACE_OBJECTS": "1", "GIT_GRAFT_FILE": os.devnull, "GIT_TERMINAL_PROMPT": "0"}  # 不认 replace 和 grafts（改得了历史和内容），连远端不停下来要口令
SWAY = re.compile(r"(?:^|/)(?:pyproject\.toml|setup\.cfg|package\.json|(?:vite|vitest|jest|playwright)\.config\.\w+)$")  # 也左右得了验收，可正经的活常要改，只提醒
LATE = "验收途中冒出来、没进提交的："
FENCES, FENCE = ROOT / "fences.jsonl", ".claude/settings.local.json"  # 每个工作目录放的是哪一份，记在执行者的工作目录之外
AGENTS = ("codex", "gemini", "opencode", "codebuddy", "trae-cli", "pi", "agy")
STARTS = ("agent launch", "agent send", "claude-teams", "terminal create", "terminal send", "terminal split", "worktree create", "automations create", "automations edit", "automations run", "bot create", "bot new-chat", "orchestration worker-start", "orchestration dispatch")
# 每百万 token 的美元价：输入、写缓存 5 分钟、写缓存 1 小时、读缓存、输出。来源 platform.claude.com 价格页，2026-12-26 查
PRICE = {"claude-opus-5-6": (4, 5, 8, 0.20, 20), "claude-opus-5-5": (4, 5, 8, 0.20, 20), "claude-sonnet-5-6": (2, 2.5, 4, 0.10, 10), "claude-sonnet-5-5": (2, 2.5, 4, 0.10, 10),
         "claude-fable-5-2": (8, 10, 16, 0.20, 40), "claude-haiku-5-5": (0.5, 0.625, 1, 0.05, 2.5)}  # Haiku 是 prompt 超过 10 万 token 的价，没超过的是它的五分之一


def git(repo, *args, check=True, feed=None, **env):
    r = subprocess.run(["git", "-C", str(repo), *args], input=feed, capture_output=True, text=True, errors="replace", env={**os.environ, **GIT, **env})
    if check and r.returncode:
        raise SystemExit(f"git {args[0]} 失败：{r.stderr.strip()[:300]}")
    return r.stdout


def folder(name):
    if not re.fullmatch(r"[\w\u3400-\u9fff-]{2,60}", name):
        raise SystemExit("任务名只用文字、数字和短横线")
    return ROOT / name


def load(name):
    f = folder(name) / "contract.json"
    if not f.exists():
        raise SystemExit(f"没有这个任务：{name}")
    raw = f.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()[:12]


def mark(f):
    return f.with_name(f.name + ".mark")


def told(f, data):
    """账本内容解成一行行。跟旁边的记号对不上就停；还没记号、行里也没带 seal 的旧账本照读。"""
    try:
        lines = data.split(b"\n")  # 只认换行字节：评审原话里的 U+2028 不是换行
        rows = [json.loads(x.decode()) for x in (lines if lines[-1] else lines[:-1])]
        ok = hashlib.sha256(data).hexdigest() in mark(f).read_text().split() if mark(f).exists() else not any("seal" in r for r in rows)
    except (ValueError, TypeError): ok = False
    if not ok: raise SystemExit(f"{f} 跟记号对不上：有行被改过、删过或插过。停下来问主人。")
    return rows


def read(f):
    if not f.exists() and not mark(f).exists(): return []
    with f.open("a+b") as h:  # 整份删了而记号还在的，这里读到空的，照样对不上
        fcntl.flock(h, fcntl.LOCK_SH); h.seek(0); return told(f, h.read())


def append(f, row):
    """账本只追加，记号跟着换。几个会话同时写的排队。"""
    with f.open("a+b") as h:
        fcntl.flock(h, fcntl.LOCK_EX); h.seek(0); data = h.read(); told(f, data)
        new = data + b"\n" * bool(data and not data.endswith(b"\n")) + (json.dumps({**row, "seal": 1}, ensure_ascii=False) + "\n").encode()
        mark(f).write_text(" ".join(hashlib.sha256(x).hexdigest() for x in (data, new)))  # 写到一半断了，两份都认
        h.write(new[len(data):]); h.flush()
        mark(f).write_text(hashlib.sha256(new).hexdigest())


def ledger(name):
    return read(folder(name) / "ledger.jsonl")


def note(name, **row):
    append(folder(name) / "ledger.jsonl", {"at": dt.datetime.now().isoformat(timespec="seconds"), **row})


def match(path, patterns):
    """**/ 开头的，根目录那份也算。不分大小写：Mac 的磁盘不分，makefile 顶得掉 Makefile。"""
    path = path.lower(); return any(fnmatch.fnmatch(path, p) or fnmatch.fnmatch("/" + path, p) or path.startswith(p.rstrip("/") + "/") for p in map(str.lower, patterns))


def outside(paths):
    """仓库外的验收文件没有基线可比，记下每个文件的哈希。目录就记里面的全部文件。"""
    got = {}
    for p in map(pathlib.Path, paths):
        for f in sorted(x for x in p.rglob("*") if x.is_file() and "__pycache__" not in x.parts) if p.is_dir() else [p] if p.is_file() else []:
            got[str(f)] = hashlib.sha256(f.read_bytes()).hexdigest()
    return got


# 不开 PR、不推送的说法。(?<!…) 挡掉「分别开 PR」「不得不开」「要不要开」这种
NOPR = re.compile(r"(?i)(?:(?<!不得)不|(?<!要)不要|不用|不必|无需|无须|不需要?|(?<![分特级区差个类])别)\s*(?:(?:开|提)\s*(?:个|一个|新的|任何)?\s*PR|推送)")
# 正当的写法只认这一种：不推主分支，目标后面紧接标点或句尾（「和别的分支」「（工作分支也一样）」不算）
FINE = re.compile(r"""(?ix) (?:不要|不用|无需|别|不) \s* 推送 \s* (?:到|至)? \s* (?: (?<![a-z])(?:main|master)(?![a-z]) | 主分支|主干|主线|基线 )
    (?:\s*分支)? \s* 上? (?= \s* (?:[，,。；;！!？?：:\n）)]|$) )""")


def whole(*texts):
    """认可、PR 合进基线才算完：任务书里写着不开 PR 或不推送的，不立。"""
    if m := NOPR.search(FINE.sub(" ", "\n".join(t or "" for t in texts))): raise SystemExit(f"--goal、--out 里写着「{m[0]}」。认可、PR 合进基线才算完：成果要进哪个仓库，PR 就开到哪个仓库。只想说改动别直接进主分支，写「不推送到主分支」。")


def anon(text):
    """地址里带的账号口令不打印、不进指纹。"""
    return re.sub(r"(https?://)[^/\s@]*@", r"\1", text)


def pin(url):
    """远端地址只记指纹：口令和仓库名都不落进契约。"""
    return hashlib.sha256(anon(url).encode()).hexdigest()[:16]


def ask(where, url, *args):
    """跑一条要连远端的 git 命令，连不上就停。"""
    try: r = subprocess.run(["git", "-C", str(where), *args], capture_output=True, text=True, errors="replace", timeout=600, env={**os.environ, **GIT})
    except subprocess.TimeoutExpired: r = None
    if r is None or r.returncode: raise SystemExit(f"连不上远端 {anon(url)}：{anon(r.stderr.strip())[-200:] if r else '超过十分钟'}")
    return r.stdout


def tip(url, branch):
    """远端这个分支现在的提交，没有这个分支回空串。在空目录里问，工作目录改地址的设置管不着。"""
    with tempfile.TemporaryDirectory() as d: rows = ask(d, url, "ls-remote", url, "refs/heads/" + branch).splitlines()
    return next((sha for sha, ref in (r.split("\t") for r in rows) if ref == "refs/heads/" + branch), "")


def fetched(repo, url, sha):
    if git(repo, "cat-file", "-t", sha, check=False).strip() != "commit": ask(repo, url, "fetch", "-q", "--no-tags", "--no-write-fetch-head", url, sha)
    return sha


def of_remote(repo, ref):
    """ref 写的是 远端/分支 时回 (远端名, 分支)。"""
    return next(((n, ref[len(n) + 1:]) for n in sorted(git(repo, "remote").split(), key=len, reverse=True) if ref.startswith(n + "/")), None)


def url_of(repo, name):
    return git(repo, "remote", "get-url", name, check=False).strip()


def is_commit_id(ref, sha):
    return bool(re.fullmatch(r"[0-9a-fA-F]{7,64}", ref)) and sha.startswith(ref.lower())


def baseline(repo, ref):
    """立契约时的基线，以远端为准。回 (提交号, 远端的 [名字, 地址指纹] 或 None)。仓库没有远端的照本机。"""
    ref, names = ref.removeprefix("refs/remotes/"), git(repo, "remote").split()
    if not names: return git(repo, "rev-parse", "--verify", ref + "^{commit}").strip(), None
    if found := of_remote(repo, ref):
        name, branch = found; url = url_of(repo, name)
        if not (sha := tip(url, branch)): raise SystemExit(f"远端 {name} 上没有分支 {branch}")
        return fetched(repo, url, sha), [name, pin(url)]
    sha = git(repo, "rev-parse", "--verify", "-q", ref + "^{commit}", check=False).strip()
    if not is_commit_id(ref, sha): raise SystemExit(f"--base 要写成 远端/分支 或提交号，本机的分支和标签不算数：{ref}")
    said = ""
    with tempfile.TemporaryDirectory() as d:  # 从一个空仓库去取：本机已经有的提交，git 不会向远端要
        git(d, "init", "-q", "--bare")
        for url in (url_of(repo, name) for name in names):
            try: ask(d, url, "fetch", "-q", "--depth=1", "--filter=tree:0", url, sha); return sha, None
            except SystemExit as e: said = str(e)
    raise SystemExit(f"远端没有提交 {sha[:9]}（还没推上去？）。{said}")


def latest(wt, c):
    """基线分支现在在远端的哪个提交。远端地址跟立契约时不一样的回 None。
    基线写的是提交号、远端删了这个分支的，照立契约时记的；仓库本来就没有远端的照本机分支。"""
    ref, pinned = c["base_ref"].removeprefix("refs/remotes/"), c.get("remote")
    if is_commit_id(ref, c["base"]): return c["base"]
    found = (pinned[0], ref[len(pinned[0]) + 1:]) if pinned else of_remote(wt, ref)
    if not found:
        if ref.startswith("origin/"): raise SystemExit("连不上远端：工作目录里没有 origin 这个远端")
        return c["base"] if git(wt, "remote").strip() else git(wt, "rev-parse", "--verify", "-q", ref + "^{commit}", check=False).strip() or c["base"]
    name, branch = found
    if not (url := url_of(wt, name)): raise SystemExit(f"连不上远端：工作目录里没有 {name} 这个远端了")
    if pinned and pin(url) != pinned[1]: return None
    if sha := tip(url, branch): return fetched(wt, url, sha)
    print(f"提醒：远端已经没有 {branch} 这个分支，按立契约时的基线比")
    return c["base"]


def braced(word):
    """花括号照 bash 展开：a{b,c}d 成 abd、acd，套着的一层层展开，{1..3} 当通配。没有的原样一个；展开出两百个以上的，整个花括号当通配。"""
    word, got = re.sub(r"\{[\w-]+\.\.[\w.-]+\}", "*", word), []
    todo = [word]
    while todo and len(got) + len(todo) <= 200:
        w = todo.pop(); m = re.search(r"(?<!\$)\{([^{}]*,[^{}]*)\}", w)
        if m: todo += [w[:m.start()] + x + w[m.end():] for x in m[1].split(",")]
        else: got.append(w)
    while todo and word != (word := re.sub(r"(?<!\$)\{[^{}]*,[^{}]*\}", "**", word)): pass
    return [word] if todo else got


def globbed(pattern, tree):
    """通配对上的文件和目录里的文件。带 ** 的不分层。"""
    if "**" in pattern: return {f for f in tree if fnmatch.fnmatchcase(f, re.sub(r"\*\*/?", "*", pattern))}
    parts = pattern.split("/")
    return {f for f in tree if len(got := f.split("/")) >= len(parts) and all(map(fnmatch.fnmatchcase, got, parts))}


SEPS = "();<>|&\n"  # 命令里的操作符
VAR = r"\$(?:\w+|\{[^{}]*\}|$)"


REMARK = re.compile(r"""(\\.|'[^']*'|"(?:\\.|[^"\\])*")|(?<![^\s;&|()<>])#[^\n]*""", re.S)  # 引号里的整段，或者一条注释


def joined(text):
    """续行接上，$(pwd) 换成 $PWD。"""
    return re.sub(r"\$\(pwd\)|`pwd`", "$PWD", re.sub(r"\\\n", "", text))


def words(text):
    """照 shell 去掉引号切开，操作符单列。引号不成对的抛 ValueError。"""
    lex = shlex.shlex(joined(text), posix=True, punctuation_chars=SEPS)
    lex.whitespace, lex.whitespace_split, lex.commenters = " \t\r", True, ""
    return list(lex)


def inner(word):
    """引号里又是一段命令（bash -c '...'）的，回切开的词；不是的回 None。"""
    try: got = words(REMARK.sub(lambda m: m[1] or "", word))
    except ValueError: return None
    return got if got != [word] else None


def flat(tokens):
    """命令里的每个词，引号里是一段命令的连它切开的词。本身就是个路径的不再切。"""
    for t in tokens:
        yield t
        yield from flat(() if os.path.exists(t) else inner(t) or ())


SHELLS = re.compile(r"(?:.*/)?(?:bash|sh|zsh|dash|ksh|python[\d.]*|node|perl|ruby)")
READS = re.compile(r"(?:^|[;&|({\n]|\b(?:while|until|if|do|then|else)\b)\s*(?:\w+=\S*\s+)*(read|mapfile|readarray)\b")
CLAUSE = r"(?:^|[;&|(!\n]|\b(?:if|while|until|then|do|else)\b)\s*(?:test|\[\[?|diff|cmp|comm|echo|printf)\s"  # 只比、只打印，不执行后面的字


WORDS = ("if", "then", "elif", "else", "while", "until", "do", "{", "}", "!")
WRAPS = ("env", "sudo", "nice", "nohup", "time", "timeout", "command", "exec", "uv", "run")


def bare(one):
    """这一句是不是光一个解释器，没写跑哪个文件、哪段代码。是就回它的名字。"""
    flagged = False  # 前面有过选项的，这里的 command 可能只是那个选项的值
    while one and (one[0].rsplit("/", 1)[-1] in WRAPS or re.fullmatch(r"\w+=.*|-.*|\d+\w?", one[0])):
        if not flagged and one[0].rsplit("/", 1)[-1] == "command" and re.match(r"(?:-p )*-p?[vV]", " ".join(one[1:])): return None  # command -v、-V 只查名字在不在
        flagged, one = flagged or one[0].startswith("-"), one[1:]
    if not one or not SHELLS.fullmatch(one[0]): return None
    name, code = one[0], "c" if re.search(r"sh$", one[0]) else "cm" if "python" in one[0] else "eEp"
    rest = iter(one[1:])
    for w in rest:
        if w in ("-", "-s"): return name
        if w in ("--test", "--version", "--help", "-V") or w == "-v" and code == "eEp": return None  # 不读标准输入
        if w in ("-o", "+o", "-O", "+O", "-W", "-X"): next(rest, None)  # 后面跟着一个值
        elif w in ("--eval", "--print") or re.fullmatch(rf"-[A-Za-z]*[{code}]", w): return None
        elif not w.startswith(("-", "+")): return None  # 写了文件
    return name


def computed(check):
    """命令里哪些写法会把跑的时候才有的字当成文件名或代码用。有的话，光看命令认不全它用到的文件。
    给出来的不是仓库文件名的（$(git merge-base …) 这几种），和只拿去比、拿去打印的，不算。"""
    text, tokens = joined(check), list(flat(words(check)))
    left = re.sub(r"\$\(\s*(?:git (?:merge-base|rev-parse)|mktemp|date|nproc|dirname|basename)\b[^()`]*\)", "x", text)
    left = re.sub(CLAUSE + r"(?:[$<]\([^()`]*\)|[^;&|\n$`<]|[$<](?!\())*", lambda m: re.sub(r"[$<]\([^()`]*\)", "x", m[0]), left)
    got = [w for w, rx in (("$( )", r"\$\((?!\()"), ("反引号", "`"), ("<( )", r"[<>]\(")) if re.search(rx, left)] + READS.findall(text)
    got += [w for w in tokens if w.rsplit("/", 1)[-1] in ("xargs", "gxargs", "parallel") or re.fullmatch(r"-(?:exec|ok)(?:dir)?|/dev/(?:stdin|fd/0)", w)]
    piped, into, fed, one = any(re.search(r"(?<!\|)\|(?!\|)", w) for w in tokens if set(w) <= set(SEPS)), False, False, []
    for w in [*tokens, ";"]:  # 命令里有管道，又有没说跑哪个文件、哪段代码的解释器：跑的多半是管道里来的。不分先后，隔着括号、写在函数里的也算
        if into: into = False  # 重定向的目标不是要跑的文件
        elif not (set(w) <= set(SEPS) or w in WORDS): one.append(w)
        elif into := bool(set(w) & set("<>")): one, fed = one[:-1] if one and one[-1].isdigit() else one, fed or "<" in w  # 写了从哪读的（文件、heredoc），读的就不是管道
        else:
            if piped and not fed and (name := bare(one)): got.append(f"| {name}")
            fed, one = False, []
    return list(dict.fromkeys(got))


def aimed(repo, base):
    """基线里的软链：路径 → 指到哪。"""
    rows = [r.split("\t", 1) for r in git(repo, "ls-tree", "-r", "-z", base).split("\0") if r.startswith("120000 ")]
    return {n: git(repo, "cat-file", "blob", m.split()[2]) for m, n in rows}


def through(path, links):
    """路径上有软链的，一段段换成指到的地方。回 (指到哪, 经过的每个软链)；指到仓库外面、绕圈的，指到哪是 None。"""
    via = []
    while True:
        parts = path.split("/"); at = next((n for i in range(1, len(parts) + 1) if (n := "/".join(parts[:i])) in links), None)
        if at is None: return path, via
        if at in via: return None, via
        via.append(at); path = posixpath.normpath(posixpath.join(posixpath.dirname(at), links[at], path[len(at) + 1:]))
        if path.startswith(("/", "..")): return None, via


def spelled(check, tree, place):
    """名字原样写在命令里的仓库文件。不看它在哪一句、哪层引号里，cd 到哪了也不管：mentions 按 shell 读，读错了靠这一层兜底。
    同名的挑写出来的目录对得上最多的。只写了名字的，留下目录名都在命令里出现过的；一个都没有，或者命令里有变量、通配、find、xargs，就全算。"""
    text = re.sub(r"\S*\{\S*\}\S*", lambda m: " ".join(braced(m[0])), joined(check))
    loose, got, by = re.search(r"[$`*?]|\b(?:find|xargs)\b", check), set(), {}
    for f in tree: by.setdefault(f.rsplit("/", 1)[-1], set()).add(f)
    for t in {text, re.sub(r"['\"\\]", "", text)}:
        seen = set(re.split(r"[\s'\"=:;|&()<>`/\\]+", t))
        for base in (b for b in by if b in t):
            for m in re.finditer(rf"((?:(?<![^\s'\"=:;|&(<>])/)?(?:[^\s'\"=:;|&()<>`/]*/)*)(?<![\w.-]){re.escape(base)}(?![\w-]|\.\w)", t):
                if m[1].startswith("/") and os.path.exists(m[0]) and not place(m[0]): continue  # 仓库外面真有的那个文件
                at = m[1].split("/")[-2::-1]
                tail = {f: len(os.path.commonprefix([f.split("/")[-2::-1], at])) for f in by[base]}
                same = {f for f in tail if tail[f] == max(tail.values())}
                got |= not loose and {f for f in same if seen.issuperset(f.split("/")[:-1])} or same
    return got


SYSTEM = ("/usr/", "/bin/", "/sbin/", "/dev/", "/etc/", "/private/etc/", "/opt/", "/System/", "/Library/", "/Applications/")


def homed(text):
    """~/ 和 $HOME/ 换成家目录。"""
    return re.sub(r"(?<![\w.}/-])(?:~|\$HOME|\$\{HOME\})(?=/)", lambda m: os.path.expanduser("~"), text)


def spots(check):
    """命令里从 / 或 ../ 开头、像路径的地方，每处给出一串越来越长的读法：带空格、套着几层引号的，从开头往后一个词一个词地接。"""
    for t in {homed(t).replace("file://", " ") for t in (joined(check), re.sub(r"['\"\\]", "", joined(check)))}:
        for m in re.finditer(r"(?<![\w.}/-])(?:/|(?:\.\./)+)(?=[^\s/])", t):
            text = t[m.start():m.start() + 1024]
            yield [text[:e.start()] for e in re.finditer(r"[\s'\"=:;|&()<>`]|$", text)][:40]


def written(tokens):
    """命令里的词分两摊，都换成实际路径：像是它自己写出去的（重定向和 tee 后面的），和别处点到的。引号里又是一段命令的进去看。
    写出去那摊认得宽，单凭它不放行：引号里光一个大于号的，跟重定向分不开。"""
    sent, read, tee, was = set(), set(), False, ""
    for w in tokens:
        if set(w) <= set(SEPS): tee = tee and not set(w) & set(";&|()\n")
        elif tee or ">" in was and set(was) <= set(SEPS): sent.add(os.path.realpath(homed(w)))
        else:
            read |= {os.path.realpath(homed(x)) for x in (w, *w.split("="))}
            if not os.path.exists(w): more = written(inner(w) or ()); sent |= more[0]; read |= more[1]
        tee, was = tee or w.rsplit("/", 1)[-1] == "tee", w
    return sent, read


def within(path, tops):
    """path 是不是 tops 里某一个本身，或在它下面。两边都按实际位置比。"""
    return any(f"{os.path.realpath(path)}/".startswith(os.path.join(os.path.realpath(t), "")) for t in tops)


def abroad(check):
    """命令里写了绝对路径、磁盘上又真有的文件。"""
    return {w for tries in spots(check) for w in tries if w.startswith("/") and os.path.isfile(w)}


def loose(check, repo, known):
    """命令里写到、没记内容的仓库外路径：目录、没有扩展名的、../ 开头的、通配和变量拼的（看它前面那个目录）。系统自带的不算；known 是记了的和人表过态的。"""
    got = set()
    for tries in spots(check):
        for w in tries:
            head = re.split(r"[*?\[{$]", w)[0]; head = head if head == w else posixpath.dirname(head)
            real = next((r for i in range(head.count("../") or 1) if os.path.exists(r := os.path.realpath(repo / head[3 * i:]))), None)  # cd 进子目录以后写的 ../，少退几层再看
            if real is None: continue
            if not f"{real}/".startswith((f"{repo}/", *SYSTEM)) and not any(f"{real}/".startswith(f"{os.path.realpath(k)}/") for k in known): got.add(w)
            break
    return sorted(got)


def mentions(check, repo, tree, links={}, coming=lambda path: False):
    """验收命令里提到的仓库内容：(文件, {目录或通配: 它管着的文件})。按 cd、-C 之后的目录认，也按仓库根认；单独一个点不算。经过软链的，链接和指到的都算。
    cd 进去以后什么都没点名的（cd tests && pytest），提到的就是那个目录；点到归 worker 写、这时还没有的测试（coming）也算点了名。"""
    below, files = {}, set()
    for f in tree:
        for d in list(pathlib.PurePosixPath(f).parents)[:-1]: below.setdefault(str(d), set()).add(f)
    def place(base, word):
        word = re.sub(r"^\$\{?PWD\}?/", "", word)
        if word.startswith("/"):
            try: return pathlib.Path(word).resolve().relative_to(repo).as_posix()
            except ValueError: return None
        got = posixpath.normpath(posixpath.join(base, word))
        if got in (".", "..") or got.startswith("../"): return None
        real, via = through(got, links); files.update(via)
        return got if real is None else None if real == "." else real
    named, went = {}, {}
    here, was, stack, dirs, back, take = "", "", [], [], None, ""
    def there(w):
        """这个词本身就是仓库里的文件或目录，引号里带空格的路径靠它认。"""
        return any((p := place(b, w.split("::")[0])) and (p in tree or p in below) for b in (here, ""))
    def read_words(tokens):
        nonlocal here, was, back, take
        for w in tokens:
            if set(w) <= set(SEPS):
                if set(w) & set(";&|()\n"):  # 一句完了；单是重定向的不算
                    if back is not None: here, back = back, None  # -C 一类只管到这一句
                    for ch in w:
                        if ch == "(": stack.append(here)
                        elif ch == ")" and stack: here = stack.pop()
                    take = ""
            elif not there(w) and (sub := inner(w)): read_words(sub)
            elif not there(w) and "=" in w: read_words([x for x in w.split("=", 1) if x])
            elif w in ("cd", "pushd", "-C", "--directory", "--dir", "--prefix", "--cwd"): take = w
            elif w == "popd": here, was = dirs.pop() if dirs else "", here
            elif w == "-" and take == "cd": here, was, take = was, here, ""
            elif w.startswith("-"): continue
            elif take:
                if take.startswith("-") and back is None: back = here
                elif take == "pushd": dirs.append(here)
                if not take.startswith("-"): was = here
                if here: went[here] = True  # 又往下进了一层
                here, take = place(here, w) or "", ""
                if here in below: went.setdefault(here, False)
            else:
                word = re.sub(r"^\$\{?PWD\}?/", lambda m: f"{repo}/", w.split("::")[0])
                if re.search(r"\w", bare := re.sub(VAR, "", word)) and bare != word: word = re.sub(VAR, "*", word)  # 变量拼出来的路径，变量当通配
                for word in braced(word):
                    dotted = word.split(".") if re.fullmatch(r"[A-Za-z_]\w*(\.\w+)+", word) else []  # python -m unittest tests.test_x
                    tries = [word, *("/".join(dotted[:i]) + ".py" for i in range(len(dotted), 0, -1))]
                    for base, x in ((base, x) for base in dict.fromkeys((here, "")) for x in tries):
                        if not (path := place(base, x)): continue
                        if path in tree: files.add(path)
                        elif hit := below.get(path) or re.search(r"[*?\[]", path) and globbed(path, tree): named[path] = hit
                        elif not coming(path): continue
                        if base: went[base] = True
                        break
    read_words(words(check))
    files |= spelled(check, tree, lambda w: place("", w))
    named.update({d: below[d] for d, used in went.items() if not used and d in below})
    return files, named


def fine(pattern):
    """写得多细：第一个通配前面有多长，末尾的斜杠不算。没有 * 和 ? 的是名字，方括号也算名字里的字。"""
    return len((re.split(r"[*?\[]", pattern)[0] if re.search(r"[*?]", pattern) else pattern).rstrip("/"))


def meets(a, b):
    """两条通配会不会对上同一个文件。方括号里的当成随便一个字，拿不准算会。"""
    def go(a, b):
        row = []  # 从末尾往前推：a 剩下这截，跟 b 从每个字起剩下的那截，撞不撞得上
        for x in ("", *reversed(a)):
            up, row = row, [False] * (len(b) + 1)
            for j in range(len(b), -1, -1):
                y = b[j:j + 1]
                if "*" in (x, y): row[j] = bool(x and up[j] or y and row[j + 1])
                elif x and y: row[j] = (x == y or "?" in (x, y)) and up[j + 1]
                else: row[j] = x == y
        return row[0]
    a, b = (re.sub(r"\[[^\]]+\]", "?", p.lower()) for p in (a, b))
    return any(go(x, y) for x, y in ((a, b), ("/" + a, b), (a, "/" + b)))  # 跟 match 一样，路径前面添一条斜杠对得上的也算


def theirs(path, tests, kept):
    """--tests 划给 worker 写的。--protect 也对得上的，写得更细的算。conftest.py、Makefile 这些左右验收的，怎么写都护。"""
    deep = lambda patterns: max((fine(p) for p in patterns if p == path or match(path, [p])), default=-1)
    return deep(tests) > deep(kept) and not match(path, [*ALWAYS, *NEWONLY])


def unpinned(repo, *commands):
    """命令里写死了这个仓库任何一个工作区的绝对路径，就停：判的是别的工作区时，查的还是写死的那个。"""
    tops = [x.removeprefix("worktree ") for x in git(repo, "worktree", "list", "--porcelain", "-z").split("\0") if x.startswith("worktree ")]
    for text in commands:
        plain = homed(re.sub(r"['\"\\]", "", joined(text)))
        if hit := [t for t in tops if re.search(re.escape(t) + r"(?![\w.-])", plain)] or [w for tries in spots(text) for w in tries if w.startswith("/") and within(w, tops)]:
            raise SystemExit(f"命令里写死了工作区的绝对路径：{hit[0]}。改成相对路径，从仓库根写起，判哪个工作区就在哪个里面跑。")


def new(a):
    whole(a.goal, a.out)
    cases, tests, setup = [" ".join(x.split()) for x in getattr(a, "case", None) or []], [posixpath.normpath(p) for p in getattr(a, "tests", None) or []], (getattr(a, "setup", None) or "").strip()
    if half := [x for x in cases if not all(s.strip() for s in x.partition("|")[::2])]: raise SystemExit(f"--case 写成 '给什么输入 | 该看到什么'，两半都要有：「{half[0]}」")
    if off := [p for p in tests if p.startswith(("/", "..")) or p == "."]: raise SystemExit(f"--tests 写仓库里的相对路径或通配：{off[0]}")
    if off := [p for p in tests if match(p, [*ALWAYS, *NEWONLY])]: raise SystemExit(f"--tests 放不开 {off[0]}，它左右得了验收：先问主人，点了头用 recheck --allow 放行")
    if tests and not cases: raise SystemExit("给了 --tests，至少写一条 --case：没有清单，不知道测试该测什么")
    if setup and not tests: raise SystemExit("--setup 是干净目录里先跑的准备命令，给了 --tests 才用得上")
    repo = pathlib.Path(a.repo).expanduser().resolve()
    d = folder(a.name)
    if d.exists():
        raise SystemExit(f"{a.name} 已经有了，换个名字")
    base, remote = baseline(repo, a.base)
    tree = set(filter(None, git(repo, "ls-tree", "-r", "-z", "--name-only", base).split("\0")))
    unpinned(repo, a.check, setup)
    if any(m[1] is None for m in REMARK.finditer(a.check)): raise SystemExit("验收命令里有注释（# 开头的词；heredoc 里的、套两层引号或转义空格后面的也按注释算），里面的 cd、撇号会让后面的命令读错。去掉注释，或者写成脚本，命令只跑它")
    try: said = list(flat(words(a.check))); words(setup)
    except ValueError as e: raise SystemExit(f"命令的引号不成对，读不出点名了哪些文件：{e}")
    far = [p for p in a.protect if p.startswith("/")]
    near = [p for p in a.protect if not p.startswith("/")]
    # 命令里写了绝对路径的文件，只记我们自己放的：家目录、临时目录和仓库外的脚本，不记系统程序
    opened = [posixpath.normpath(p) for p in getattr(a, "open", None) or [] if p.strip()]
    far_open = [p for p in opened if p.startswith("/")]  # 仓库外的表态只认绝对路径；写目录的，管它下面全部
    ours = [w for w in sorted({*abroad(a.check), *(w for t in said for w in (t, *t.split("=")) if os.path.exists(w))} - set(opened)) if w.startswith(str(HOME)) or (w.startswith("/") and pathlib.Path(w).suffix)]  # 整段命令当路径查会超长，先看在不在
    sent, read = written(words(a.check))
    if asks := [w for w in ours if os.path.realpath(w) in sent and not within(w, [*far, *far_open])]: raise SystemExit(f"这些仓库外的文件像是验收自己写出去的：{'、'.join(asks)}。是就加 --open（记了内容，它一变就作废），不是就加 --protect，都写绝对路径。")
    freed = [w for w in ours if os.path.realpath(w) in sent - read and within(w, far_open)]  # 开了上面的目录、命令只往里写的不记；别处还点了名的照记
    outer = outside(far + [w for w in ours if w not in freed])
    empty = [p for p in near if not any(match(t, [p]) for t in tree)] + [p for p in far if not outside([p])]
    if empty:
        raise SystemExit(f"这些受保护路径里一个文件都没有，检查写法：{empty}")
    links = aimed(repo, base); files, named = mentions(a.check, repo, tree, links, lambda path: theirs(path, tests, near))
    near += [glob.escape(t) for n in links if match(n, near) and (t := through(n, links)[0]) and t not in (".", *near, *opened)]  # --protect 点到软链的，指到的文件、目录一起护
    below = lambda p: p.rstrip("/") + "/*" if any(f.startswith(p.rstrip("/") + "/") for f in tree) or not (p in tree or re.search(r"[*?]|\.\w+$", p)) else p  # 写目录的，管下面全部
    if clash := next(((t, k) for t in tests for k in near if fine(k) <= fine(t) and meets(below(t), below(k)) and not (fine(k) < fine(t) and match(t, [k]))), None):
        raise SystemExit("--tests {} 和 --protect {} 会对上同样的文件，分不出听谁的。哪边算，就把哪边写得更细、整个落在另一边里面：护 tests/golden、放开 tests/*，或者护 tests/、放开 tests/new.sh".format(*clash))
    if asks := sorted({t for n in links if (n in files or match(n, near)) and os.path.exists(t := os.path.realpath(repo / posixpath.dirname(n) / links[n])) and not t.startswith((f"{repo}/", *SYSTEM)) and not any(within(p, [t]) or within(t, [p]) for p in (*far, *far_open))}):
        raise SystemExit(f"点到的软链指到仓库外：{'、'.join(asks)}。要护就加 --protect，故意不护加 --open，都写绝对路径。")
    rest = "." in opened  # 主意是人拿的：没用 --protect 写到的，故意不护
    if (how := computed(a.check)) and not rest: raise SystemExit(f"验收命令里有跑的时候才算出来的文件（{'、'.join(how)}），光看命令认不全要护哪些。把用到的脚本和测试用 --protect 写全，再加 --open . 表示别的故意不护；或者写成脚本放到仓库外，命令只跑它，用到的仓库文件照样 --protect。")
    if bare := sorted(k for k, hit in named.items() if not rest and not match(k, opened) and not all(match(f, [*near, *ALWAYS, *opened]) or theirs(f, tests, near) for f in hit)):
        raise SystemExit(f"验收命令提到了这些目录或通配，里面改了会影响验收：{'、'.join(bare)}。要护就加 --protect，故意不护（比如要往里加测试的）加 --open。")
    protect = set(near) | {glob.escape(f) for f in files if f not in opened and not theirs(f, tests, near)} | set(ALWAYS)  # 点名的文件，--open 写到它本身才放开
    for n in links:  # 护着的是软链，指到的文件和中间经过的软链一起护
        real, via = through(n, links)
        if match(n, protect): protect |= {glob.escape(x) for x in (*via, *[real] * (real in tree)) if x not in opened}
    protect = sorted(protect)
    d.mkdir(parents=True)
    body = {"name": a.name, "repo": str(repo), "base_ref": a.base, "base": base, "goal": a.goal, "out_of_scope": a.out, "check": a.check, "protect": protect, "outside": outer,
            "rounds": a.rounds, "usd": a.usd, "until": a.until, "risk": a.risk, "created": dt.datetime.now().isoformat(timespec="seconds"), **({"remote": remote} if remote else {}), **{k: v for k, v in (("open", opened), ("cases", cases), ("tests", tests), ("setup", setup)) if v}}
    (d / "contract.json").write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n")
    digest = load(a.name)[1]
    if outer: print(f"仓库外这些记了内容，变了就作废：{'、'.join(outer)}。是验收自己写出来的，重立时用 --open 写它的绝对路径")
    if freed := [w for w in freed if w not in outer]: print(f"--open 了目录，里面这些当验收写出去的、没记内容：{'、'.join(freed)}")
    if skipped := loose(a.check, repo, [*outer, *far, *far_open]): print(f"命令里这些在仓库外，没记内容：{'、'.join(skipped)}。验收靠它的，重立时用 --protect 写绝对路径")
    print(("" if files or named or outer or near or tests else "命令里一个仓库文件都没认出来。") + "核一眼下面的清单：验收真会用到的脚本和测试都要在里面。只认得命令里写出来的名字，脚本里面又去调的、清单文件里列的、make 和 pytest 自己去找的，用 --protect 补；有 worker 本来就要改的，用 --open 写到那个文件本身")
    todo = "清单" + "，每条至少写一个测试，测试名、docstring 或注释里写「清单 N」" * bool(tests) + "：\n" + "".join(f"{i}. {x}\n" for i, x in enumerate(cases, 1)) if cases else ""
    if tests: todo += f"测试归你写，写在 {'、'.join(tests)}，下面点了名不能改的除外。先提交测试，再提交改动。判的时候在干净目录里{'先跑 ' + setup + '，' if setup else ''}再跑一遍验收，还要把别的改动换回旧代码跑一遍，那一遍要测试自己报没过：旧代码还没有的命令，测试接住，打出「没过」再退出 1；会卡住的，测试自己设时限。命令找不到、到点被掐都不算。\n"
    walls = [p + (f"（归你写的 {'、'.join(won)} 除外）" if p not in ALWAYS and (won := [t for t in tests if fine(t) > fine(p) and match(t, [p])]) else "") for p in protect]
    print(f"契约指纹 {digest}（记到 Item 里，judge 时要用）。风险：{a.risk}\n\n给 worker 的说明，原样放进 --spec：\n\n目标：{a.goal}\n不做：{a.out}\n验收命令：{a.check}\n{todo}"
          f"下面这些文件不能改，也不能新加，动了这一轮作废：{'、'.join([*walls, *outer])}\n这些原来没有的不能新加：{'、'.join(NEWONLY)}\n没过的一轮改完，按根因分开提交到工作分支。不合并，不推主分支，不碰生产数据库，不对外发消息。\n"
          f"验收命令要是本身有问题，停下来说清楚，不要改它。")


def recheck(a):
    """验收脚本由我改过，或主人点头放宽了什么之后用：改契约，理由写进账本，换新指纹。轮次和花费接着算。"""
    whole(a.out)
    c, old = load(a.name)
    if setup := getattr(a, "setup", None):
        unpinned(c["repo"], setup)
        try: words(setup)
        except ValueError as e: raise SystemExit(f"--setup 的引号不成对：{e}")
    ledger(a.name)  # 账本对不上的，契约也不改
    allow = [f for f in a.allow if f not in c.get("allow", [])]
    for f in allow:
        if git(c["repo"], "cat-file", "-t", f"{c['base']}:{f}", check=False).strip() not in ("blob", "" if not re.search(r"[*?]|/$", f) else "blob"): raise SystemExit(f"放行要写到单个文件：{f}")
    wider = {k: v for k, v in (("out_of_scope", a.out), ("usd", a.usd), ("rounds", a.rounds), ("setup", setup)) if v is not None and v != c.get(k)}
    now = outside([*c["outside"], *{str(pathlib.Path(f).parent) for f in c["outside"] if "/data/checks/" in f}])  # 同一个验收目录里新添的也记
    changed = [f for f in {**c["outside"], **now} if now.get(f) != c["outside"].get(f)]
    if not changed and not allow and not wider:
        raise SystemExit("验收文件没变，也没有新放行、新放宽的，不用重记")
    before = {k: c.get(k) for k in wider}
    c.update(wider, outside=now)
    if allow: c["allow"] = sorted({*c.get("allow", []), *allow})
    (folder(a.name) / "contract.json").write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n")
    new_digest = load(a.name)[1]
    note(a.name, kind="recheck", why=a.why, files=changed, allow=allow, before=before, after=wider, old=old, new=new_digest)
    print(f"改过的验收文件：{'、'.join(changed) or '没有'}；放行：{'、'.join(allow) or '没有'}；放宽：{'；'.join(f'{k} {before[k]} → {v}' for k, v in wider.items()) or '没有'}\n理由已记进账本。契约指纹 {old} → {new_digest}，之后 judge 用新的")


def rules(claude=False):
    """给 worker 的隔离设置：家目录那份，相对路径换成绝对的，再拦住另起会话的常见写法。"""
    d = json.loads((HOME / ".claude/settings.json").read_bytes()); deny = (d.get("permissions") or {}).get("deny") or []
    deny = [re.sub(r"^(\w+)\(\./", lambda m: f"{m[1]}(/{HOME}/", x) for x in deny]  # ./ 是按当前目录算的，换了工作目录就指错地方；绝对路径在规则里要两个斜杠开头
    deny += [f"Bash({n} *)" for n in AGENTS] + [f"Bash({x})" for x in ("claude *", "/*/claude *", ".*/claude *", "~*/claude *", "env * claude *", "npx *claude-code*", "pnpm dlx *claude-code*")] * (not claude)
    deny += [f"Bash({o} {x} *)" for x in STARTS for o in ("orca", "*ORCA_CLI_COMMAND*", "*/orca")]
    deny += [f"Edit(/{HOME}/**)"]  # 改文件的工具（Edit、Write、NotebookEdit）都归 Edit 规则管，家目录整棵拦住
    return json.dumps({**d, "permissions": {**(d.get("permissions") or {}), "deny": list(dict.fromkeys(deny))}, "env": {**d.get("env", {}), **BROWSER}}, ensure_ascii=False, indent=2).encode()


def fenced(wt):
    """上次给这个工作目录放的是哪一份，没记过回 None。"""
    return next((r["sha"] for r in reversed(read(FENCES)) if r["worktree"] == str(wt)), None)


def linking(wt):
    """六个技能在这个工作目录里放哪：{链接: 家目录里的正本}。那里已经有别的东西就停，什么都不动。"""
    there = (wt / ".claude/skills").resolve()  # 仓库把它做成软链的，链接落在指到的地方
    if not there.is_relative_to(wt): raise SystemExit(f"{wt}/.claude/skills 指到工作目录外面（{there}），没有动，先看一眼")
    if there.exists() and not there.is_dir(): raise SystemExit(f"{there} 不是目录，没有动，先看一眼")
    got = {there / f.parent.name: f.parent for f in sorted((HOME / "skills").glob("*/SKILL.md"))}
    if clash := [p.name for p, d in got.items() if os.path.lexists(p) and not (p.is_symlink() and p.resolve() == d.resolve())]:
        raise SystemExit(f"{there} 里已经有同名的东西，没有覆盖，什么都没动：{'、'.join(clash)}。先看一眼")
    return got


def shown(wt, paths):
    """里面 git 还看得见的。"""
    return [p for p in paths if subprocess.run(["git", "-C", str(wt), "check-ignore", "-q", str(p)]).returncode]


def fence(a):
    """派 worker 之前放好隔离设置和技能链接。只留在本机，不进提交；放的是哪一份隔离设置记下来，judge 每轮核对。"""
    wt = pathlib.Path(a.worktree).expanduser().resolve(); dst = wt / FENCE; sha = lambda x: hashlib.sha256(x).hexdigest()
    git(wt, "rev-parse", "HEAD"); want, was = rules(a.allow_claude), fenced(wt)
    if wt.is_relative_to(HOME): print("提醒：工作目录在家目录里面，worker 改里面的文件会被隔离设置拦住")
    if dst.exists() and dst.read_bytes() != want and sha(dst.read_bytes()) != was: raise SystemExit(f"{dst} 已有别的内容，没有覆盖，先看一眼")
    links = linking(wt)
    if todo := shown(wt, [dst, *links]):  # 逐条写进本机忽略名单（同一个仓库的工作区共用），不整个忽略 .claude/skills/
        ex = (wt / git(wt, "rev-parse", "--git-common-dir").strip()).resolve() / "info/exclude"
        ex.parent.mkdir(exist_ok=True)
        with ex.open("a") as f: f.write("".join(f"\n/{p.relative_to(wt).as_posix()}\n" for p in todo))
    dst.parent.mkdir(exist_ok=True); dst.write_bytes(want); ROOT.mkdir(parents=True, exist_ok=True)
    for link, home in links.items():
        link.parent.mkdir(parents=True, exist_ok=True)
        if not link.is_symlink(): link.symlink_to(home)
    append(FENCES, {"at": dt.datetime.now().isoformat(timespec="seconds"), "worktree": str(wt), "sha": sha(want)})
    print(f"隔离设置放好了：{dst}" + ("，放行了 claude" if a.allow_claude else "") + (f"。{len(links)} 个技能链进了 {next(iter(links)).parent}" if links else ""))
    if left := shown(wt, links): print(f"提醒：仓库的 .gitignore 放行了这几条链接，提交时别带上：{'、'.join(p.name for p in left)}")


def touched(wt, c, now, merged):
    """受保护的文件里，内容跟基线对不上的，新加的也算。基线认三份：立契约时的、远端现在的（now）、工作分支并进来的（merged）。
    磁盘上的一份份算哈希：标成 assume-unchanged、写进忽略名单的都躲不掉。"""
    wall = [*c["protect"], *ALWAYS]
    trees = [{n: m.split()[2] for m, n in (r.split("\t", 1) for r in git(wt, "ls-tree", "-r", "-z", ref).split("\0") if r) if match(n, [*wall, *NEWONLY]) and " blob " in m} for ref in (c["base"], now, merged)]
    here = set()
    for d, subs, names in wt.walk():
        subs[:] = [x for x in subs if x not in AWAY and not (x in VENV and (d / x / "pyvenv.cfg").exists())]
        here |= {n for x in names if match(n := (d / x).relative_to(wt).as_posix(), [*wall, *NEWONLY])}
    def blob(f):
        if not f.is_file() and not f.is_symlink(): return None
        data = os.readlink(f).encode() if f.is_symlink() else f.read_bytes()
        return hashlib.new("sha1" if len(now) == 40 else "sha256", b"blob %d\0" % len(data) + data).hexdigest()
    bad = [n for n in sorted({*trees[0], *here}) if n not in c.get("allow", []) and not theirs(n, c.get("tests", []), c["protect"]) and blob(wt / n) not in [t.get(n) for t in trees] and (match(n, wall) or not any(n in t for t in trees))]
    return bad + [p for p, h in c.get("outside", {}).items() if outside([p]).get(p) != h]


def deps(wt):
    """工作目录里有没有 touched() 不看的依赖目录。"""
    return any(x == "node_modules" or x in VENV and (d / x / "pyvenv.cfg").exists() for d, subs, _ in wt.walk() for x in subs)


SEE = ("-c", "core.fsmonitor=false", "-c", "core.fileMode=true", "--literal-pathspecs")  # 看工作目录时不听它自己的设置


@contextlib.contextmanager
def scratch(wt, head):
    """临时索引，从提交 head 起，不信工作目录自己的那份。回 (在它上面跑 git 的函数, 没跟踪的新文件, 其中按约定不打开的)。忽略名单里的和 Orca、Claude Code 放的不算。"""
    names = lambda x: {n for n in x.split("\0") if n}
    with tempfile.TemporaryDirectory() as d:
        look = lambda *a, **k: git(wt, *SEE, *a, GIT_INDEX_FILE=f"{d}/index", **k)
        look("read-tree", head); have = names(look("ls-files", "-z"))
        new = names(git(wt, *SEE, "ls-files", "-z", "--cached", "--others", "--exclude-standard", *(f"--exclude=/{x}/" for x in OWN))) - have
        yield look, new, {n for n in new if LOCKED.search(n)}


def add(wt, look, names, *how):
    if names := sorted(n for n in names if (wt / n).is_symlink() or (wt / n).is_file()): look("add", *how, "-f", "--pathspec-from-file=-", "--pathspec-file-nul", feed="\0".join(names))


def changes(wt, base, tree, shut=(), nested=(), away=()):
    """(改过的文件, 给评审看的补丁)：base 跟记下的那棵树比，评审看的和记下的是同一份。没跟踪的新文件已经在树里。
    .gitattributes 说不看的文本照样写内容，二进制只写一行；树里装不下的（按约定不打开的、子模块里面的、缓存和临时目录里的）只写名字。"""
    diff = (*SEE, "diff", "--no-renames", "--no-ext-diff", "--no-textconv", "--ignore-submodules=none")
    nothing = git(wt, "hash-object", "-t", "tree", os.devnull).strip()  # 属性从空树读：是不是二进制按内容认
    stat = [r.split("\t", 2) for r in git(wt, "--attr-source=" + nothing, *diff, "--numstat", "-z", base, tree).split("\0") if r]
    text = sorted(path for added, _, path in stat if added != "-")
    patch = "".join(git(wt, *diff, "--text", base, tree, "--", *text[i:i + 1000]) for i in range(0, len(text), 1000))
    patch += "".join(f"二进制文件，内容不列：{path}\n" for added, _, path in stat if added == "-") + "".join(f"新文件，按约定不打开：{n}\n" for n in sorted(shut))
    patch += "".join(f"子模块或嵌套仓库里有没提交的，内容不列：{n}\n" for n in sorted(nested))
    patch += "".join(f"缓存、临时目录里的新文件，内容不列：{n}\n" for n in sorted(away)[:100]) + (f"缓存、临时目录里的新文件一共 {len(away)} 个，只列前 100 个\n" if len(away) > 100 else "")
    return sorted({path for *_, path in stat} | set(shut) | set(nested)), patch


def unlisted(wt, out=AWAY):
    """没跟踪、没忽略的文件，out 这些目录里的不算。"""
    got = git(wt, "ls-files", "-z", "--others", "--exclude-standard").split("\0")
    return {n for n in got if n and not out.intersection(n.split("/")[:-1])}


def ignored(wt):
    """(忽略名单里的文件, 其中只有本机名单忽略的, 整个被忽略的目录)。本机名单指 .git/info/exclude 和全局那份。依赖、缓存和工具目录里的不列。"""
    def names(how):
        got = {n for n in git(wt, *SEE, "ls-files", "-z", "--others", "--ignored", how).split("\0") if n}
        venvs = tuple(n.removesuffix("pyvenv.cfg") for n in got if n.endswith("/pyvenv.cfg") and n.split("/")[-2] in VENV)
        return {n for n in got if not QUIET.intersection(n.split("/")[:-1]) and not n.startswith(venvs)}
    every = names("--exclude-standard")
    dirs = [n for n in git(wt, *SEE, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--directory").split("\0") if n.endswith("/")]
    if rest := {n[:n.rfind("/") + 1] for n in every if "/" in n and not n.startswith(tuple(dirs))}:  # 里面夹着受 Git 管的文件的目录 git 不整个报：往里放新文件也被忽略的算忽略目录
        got = git(wt, "-c", "core.fsmonitor=false", "check-ignore", "--no-index", "-z", "--stdin", feed="".join(d + "__probe__\0" for d in rest), check=False).split("\0")
        dirs += sorted((d.removesuffix("__probe__") for d in got if d), key=len, reverse=True)  # 深的在前：按文件所在的目录折
    return every, every - names("--exclude-per-directory=.gitignore"), dirs


def tracked(wt, rev):
    return set(git(wt, "ls-tree", "-r", "-z", "--name-only", rev).split("\0"))


def staged(wt, rev):
    """索引里有、提交 rev 里没有的文件：git add 了没提交的。"""
    return set(git(wt, *SEE, "ls-files", "-z").split("\0")) - tracked(wt, rev)


def digests(wt, names):
    """{文件: 内容哈希}。按约定不打开的不读。"""
    return {n: hashlib.sha256(os.readlink(f).encode() if f.is_symlink() else f.read_bytes()).hexdigest()
            for n in sorted(names) if not LOCKED.search(n) and ((f := wt / n).is_symlink() or f.is_file())}


def snapshot(wt, head, skip=()):
    """工作目录现在的内容，跟提交 head 比：(树号, 指纹, 没提交的, 其中在子模块和嵌套仓库里的, 按约定不打开的新文件, 缓存和临时目录里的新文件)。
    动一个字指纹就变。缓存、临时目录里的新文件和 skip 里的不算进内容，按约定不打开的只看大小和时间。"""
    with scratch(wt, head) as (look, new, shut):
        new = {n for n in new if n not in skip}
        away = {n for n in new if AWAY.intersection(n.split("/")[:-1])}
        new, away = new - away, {n for n in away if (AWAY - {".git", *OWN}).intersection(n.split("/")[:-1])}
        look("add", "-u"); add(wt, look, new - shut); look("update-index", "-q", "--refresh", check=False)
        tree = look("write-tree").strip()
        shut &= new
        seen = [(n, s.st_size, s.st_mtime_ns) for n in sorted(shut) if (s := (wt / n).lstat())]
        names = lambda cmd, *a: {n for n in look(cmd, "--name-only", "-z", "--ignore-submodules=none", *a).split("\0") if n}
        nested = names("diff-files", "--diff-filter=d") | {n.rstrip("/") for n in new if n.endswith("/")}  # add 之后还对不上的只有子模块里面；稀疏检出没放出来的不算
        loose = names("diff-index", "--cached", head) | nested | shut
    return tree, hashlib.sha256(json.dumps([tree, seen]).encode()).hexdigest(), loose, nested, shut, away


def dotted(n):
    return n.startswith(".") or "/." in n, n  # 点开头的多是缓存，排后面


def some(names):
    names = sorted(names, key=dotted)
    return "、".join(names[:8]) + (f" 等 {len(names)} 个" if len(names) > 8 else "")


def pointed(names, hidden, dirs):
    """点名那一行：没忽略的排在忽略的前面。最多 8 项，放不下时把同一个忽略目录里的折成目录名和个数，文件多的先折。"""
    inside = {}
    for n in sorted(names & hidden): inside.setdefault(next((d for d in dirs if n.startswith(d)), n), []).append(n)
    over, folded = len(names) - 8, []
    for d, got in sorted(inside.items(), key=lambda x: -len(x[1])):
        if over > 0 and len(got) > 1: folded.append(f"{d}（{len(got)} 个）"); over -= len(got) - 1
        else: folded += got
    items = sorted(names - hidden, key=dotted) + sorted(folded, key=dotted)
    return "、".join(items[:8]) + (f" 等 {len(names)} 个" if len(items) > 8 else "")


def holds(repo, old, new):
    """old 是不是 new 的祖先（或就是它）。"""
    return git(repo, "merge-base", old, new, check=False).strip() == old


def moved_during(wt, was, head, tree, end):
    """验收跑着的时候 (内容变了的受 Git 管的文件, 新提交改过的文件)。没跟踪的不算，验收自己生成的就在里面。"""
    got = git(wt, "diff-tree", "-r", "-z", "--no-renames", "--ignore-submodules=none", "--name-status", was, tree).split("\0")  # 状态、路径交替
    kept = tracked(wt, head)
    since = git(wt, "diff", "--no-renames", "--ignore-submodules=none", "--name-only", "-z", head, end).split("\0") if end != head else []
    return {n for _, n in zip(got[::2], got[1::2]) if n in kept}, set(since) - {""}


def carried(wt, r, merged):
    """第 r 轮判过的改动搬到现在的基线上是哪棵树，用 git 自己的三方合并。撞了、搬不过去的回 None。"""
    got = git(wt, "merge-tree", "--write-tree", "--merge-base=" + r["base"], merged, r["tree"], check=False).split()
    return got[0] if len(got) == 1 else None


def reused(wt, rows, merged, tree):
    """以前判过这份改动的话，回最早判它的那轮，只是搬到了新基线上的也算。差一个空格树就对不上。"""
    for r in reversed(rows):
        if r["kind"] == "judge" and "tree" in r and carried(wt, r, merged) == tree: return r.get("same_as", r["round"])


def contents(rows):
    """每一轮判的是哪一份内容：{轮号: 最早判它的那轮}。只提交、只并基线、改了又改回来的，跟以前那轮是同一份。"""
    return {r["round"]: r.get("same_as", r["round"]) for r in rows if r["kind"] == "judge"}


def after_review(wt, rows, merged, tree, f):
    """上次评审过的内容到现在的改动写进 f，不带基线并进来的。回要打出来的那句话，前面没评过、评过以后没变的回空串。"""
    f.unlink(missing_ok=True)
    n = max((r["round"] for r in rows if r["kind"] == "review" and r["result"] == "已评"), default=None)
    if n is None: return ""
    was = next((r for r in rows if r["kind"] == "judge" and r["round"] == n and "tree" in r), None)
    if not was or not (old := carried(wt, was, merged)):
        return f"since.patch 算不出来，没写：{'评过的地方基线也改了，搬不到现在的基线上' if was else f'第 {n} 轮没记下评的是哪份内容'}。看整份 diff.patch"
    if not (patch := changes(wt, old, tree)[1]): return ""
    f.write_text(patch); return f"第 {n} 轮评审以后的改动单放一份：{f}"


def wipe(wt):
    """验收前删掉缓存里的 pyc：时间、大小跟源码对得上的假 pyc，解释器照用。跟着 git 的不删。"""
    kept = set(git(wt, "ls-files", "-z").split("\0"))
    for d, subs, names in wt.walk():
        subs[:] = [x for x in subs if x not in (".git", "node_modules") and not (x in VENV and (d / x / "pyvenv.cfg").exists())]
        for x in names:  # 链接过去的 __pycache__ 目录在 names 里
            f = d / x
            if (x.lower() == "__pycache__" and f.is_symlink() or d.name.lower() == "__pycache__" and x.lower().endswith(".pyc")) and f.relative_to(wt).as_posix() not in kept:
                f.unlink(missing_ok=True)


def attempt(cmd, cwd, timeout):
    """在干净目录里跑一条命令，回 (退出码, 怎么结束的, 记进日志的那段)。到点被掐的没有退出码，是 None，命令自己拿 124 退出的不算。它开出来的进程一起收掉。"""
    with tempfile.TemporaryFile() as out:
        p = subprocess.Popen(["/bin/bash", "-c", cmd], cwd=cwd, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, env={**os.environ, **BROWSER}, start_new_session=True)
        try: code, end = (got := p.wait(timeout)), f"退出码 {got}"
        except subprocess.TimeoutExpired: code, end = None, f"超过 {timeout} 秒，停掉了"
        finally:
            with contextlib.suppress(OSError): os.killpg(p.pid, signal.SIGKILL)
            p.wait()
        out.seek(0); return code, end, f"$ {cmd}\n{out.read().decode('utf-8', 'replace').rstrip()}\n[{end}]\n"


@contextlib.contextmanager
def clean(wt, head):
    """检出 head 的临时工作区。正常走完、超时、Ctrl-C、被 kill，都连目录带登记删干净。"""
    on = lambda how, *names: {s: signal.signal(s, how) for s in names if signal.getsignal(s) is not signal.SIG_IGN}
    was, d = on(lambda s, _: sys.exit(128 + s), signal.SIGTERM, signal.SIGHUP), ""
    try:
        with tempfile.TemporaryDirectory(prefix="maxwell-judge-", ignore_cleanup_errors=True) as d:
            d = os.path.realpath(d)
            try: git(wt, "-c", f"core.hooksPath={os.devnull}", "worktree", "add", "-q", "--detach", d, head); yield d
            finally: was = {**on(signal.SIG_IGN, signal.SIGINT, signal.SIGTERM, signal.SIGHUP), **was}  # 收尾时再按一次 Ctrl-C，也先收完
    finally:
        if d: git(wt, "worktree", "remove", "-f", "-f", d, check=False)  # 目录已经没了，这里只销登记
        for s, how in was.items(): signal.signal(s, how)


def proven(wt, c, merged, head, d, timeout):
    """验收由 worker 写成测试的，再查三样：清单条条有测试，干净目录里也过，别的改动换回旧代码就不过。回不对的几样，都对回空的。"""
    raw = git(wt, "diff-tree", "-r", "-z", "--no-renames", merged, head).split("\0")  # 「:旧权限 新权限 旧内容 新内容 状态」和路径交替
    mine = {n: m.split() for m, n in zip(raw[::2], raw[1::2]) if theirs(n, c["tests"], c["protect"])}
    said = [(n, int(x)) for n, x in re.findall(r"(?m)^[0-9a-f]+:([^\0]+)\0清单[\s_]*([0-9]+)$", git(wt, "grep", "-zaoE", "清单[[:space:]_]*[0-9]+", head, check=False)) if theirs(n, c["tests"], c["protect"])]
    here, old, every = {x for n, x in said if n in mine}, {x for n, x in said if n not in mine}, range(1, len(c["cases"]) + 1)
    if stale := [str(i) for i in every if i in old - here]: print(f"提醒：清单第 {'、'.join(stale)} 条只在这次没动过的老测试里写着，看一眼是不是这件活的")
    flaws = [f"清单第 {'、'.join(map(str, lost))} 条没有测试：测试名、docstring 或注释里要写{''.join(f'「清单 {i}」' for i in lost)}"] if (lost := [i for i in every if i not in here | old]) else []
    with clean(wt, head) as at:
        def run(log):
            got = [attempt(x, at, timeout) for x in (c.get("setup"), c["check"]) if x]
            (d / log).write_text("\n".join(text for *_, text in got)); return got
        got = run("clean.log")
        if any(code != 0 for code, *_ in got): return [*flaws, f"干净目录跑不起来（{'、'.join(end for _, end, _ in got)}），是环境的事：缺依赖的用 recheck --setup 补准备命令，忘了提交的先提交，看 {d}/clean.log"]
        with scratch(at, merged) as (look, *_):  # 分叉点的内容，换上归 worker 写的那些测试
            look("update-index", "-z", "--index-info", feed="".join(f"{m[1]} {m[3]}\t{n}\0" for n, m in mine.items())); tree = look("write-tree").strip()
        who = {f"GIT_{x}_{y}": "maxwell" for x in ("AUTHOR", "COMMITTER") for y in ("NAME", "EMAIL")}
        subprocess.run(["chmod", "-R", "u+w", at], stderr=subprocess.DEVNULL)  # 上一遍留下只读目录的，不放开清不掉
        git(at, "reset", "-q", "--hard", git(at, "commit-tree", tree, "-p", merged, "-m", "旧代码加新测试", **who).strip())
        git(at, "clean", "-ffdxq", *(f"--exclude={x}" for x in ("node_modules", *VENV)))  # 上一遍生成的不留给这一遍，装好的依赖留着
        *ready, (code, end, text) = run("red.log")
    if code == 0: return [*flaws, "新测试在旧代码上也是绿的，没测到要改的东西"]
    if ready and ready[0][0] != 0: why, how = f"准备命令{ready[0][1]}", "准备命令在旧代码上也要跑得成，换的用 recheck --setup"
    elif code is None: why, how = end, "会卡住的，测试自己设时限，到点就报没过"
    else: why, how = crashed(c, code, text), "验收入口要么旧代码里就有，要么划进 --tests；测试和脚本里用到、旧代码还没有的，自己接住，打出「没过」再退出 1"
    if why: return [*flaws, f"换回旧代码那一遍没跑起来（{why}），不算红过：{how}。看 {d}/red.log"]
    print(f"换回旧代码那一遍没过（{end}）。看一眼红在哪，是不是要改的那件事，全文在 {d}/red.log，末尾几行：\n" + "\n".join([x for x in text[-3000:].splitlines() if x.strip()][-15:]))
    return flaws


def crashed(c, code, out):
    """验收脚本自己崩了的，回一句怎么崩的：找不到命令，仓库外的脚本有语法错、被自己这边抛的错打断。被测代码抛的错、断言没过、测试框架跑完了报没过，都不算，回空串。"""
    if code in (126, 127): return f"退出码 {code}，要跑的命令{'没有执行权限' if code == 126 else '找不到'}"
    homes = {os.path.dirname(os.path.realpath(p)) for p in c["outside"]}; own = lambda f: f.startswith("/") and os.path.dirname(os.path.realpath(f)) in homes
    for m in re.finditer(r"(?m)^(/.+?): (-c: )?line \d+: syntax error.*", out):
        if m[2] or own(m[1]): return m[0]
    last = out[max(out.rfind("Traceback (most recent call last)"), 0):]
    frames = list(re.finditer(r'(?m)^[E ]*File "([^"\n]+)", line \d+.*', last))
    if not frames or code == 124: return ""
    rest = last[frames[-1].end():]
    if m := re.search(r"(?m)^(?:E +)?((?:Syntax|Indentation|Tab)Error\b.*)", rest): return f"{frames[-1][1]}，{m[1]}" if own(frames[-1][1]) else ""
    at = next((m[1] for m in reversed(frames) if not re.search(r"^<|/lib/python\d", m[1])), "")  # 标准库里抛的，算到调它的那个文件头上
    said = re.search(r"(?m)^([A-Za-z_][\w.]*)(?::.*)?$", rest)
    if not said or not own(at) or re.search(r"(?:AssertionError|CalledProcessError|TimeoutExpired)$", said[1]) or re.search(r"(?m)^Ran [1-9]", rest): return ""
    return f"{at}，{said[0]}"


def judge(a):
    c, digest = load(a.name)
    wt = pathlib.Path(a.worktree).expanduser().resolve()
    if not re.fullmatch(r"[0-9a-f]{12}", a.digest): raise SystemExit(f"指纹要写 new 或 recheck 打出来的那 12 位，给的是「{a.digest}」。没有判，没有记账。")
    try: inside = any(p.samefile(wt) for p in (pathlib.Path.cwd(), *pathlib.Path.cwd().parents))
    except OSError: inside = False  # 当前目录没了；工作区不存在的，下面 git 会说
    if inside: raise SystemExit("人在被判的工作区里，没有判，没有记账。判只归派活的主会话，在别的目录跑。")
    rows = ledger(a.name)
    n = 1 + max((r["round"] for r in rows if r["kind"] == "judge"), default=0)
    if digest != a.digest:
        note(a.name, kind="judge", round=n, result="作废", why="契约被改过")
        print(f"作废：契约指纹是 {digest}，不是你记的 {a.digest}。停下来问主人。")
        return 3
    want, dst = fenced(wt), wt / FENCE
    if want is None: print(f"提醒：这个工作目录没有 fence 的记录，{FENCE} {'在' if dst.is_file() else '不在'}，没法核对它变没变")
    elif not dst.is_file() or hashlib.sha256(dst.read_bytes()).hexdigest() != want:
        note(a.name, kind="judge", round=n, result="作废", why="隔离设置被动过")
        print(f"作废：第 {n} 轮的隔离设置{'被改过' if dst.is_file() else '不在了'}：{dst}。没有跑验收命令，停下来问主人。")
        return 3
    now = latest(wt, c)  # 连不上远端的在这里停下，账本里什么都不记
    if now is None:
        note(a.name, kind="judge", round=n, result="作废", why="远端地址被改过")
        print(f"作废：第 {n} 轮工作目录里的远端地址跟立契约时不一样。没有跑验收命令，停下来问主人。")
        return 3
    head = git(wt, "rev-parse", "HEAD").strip()  # 只记一次：分叉点、内容、补丁、收尾比对都认它
    if not holds(wt, c["base"], head):  # 从更早的提交切出来的：那时的验收可能还没收严
        how = "先把基线分支并进来再判"
        if git(wt, "rev-parse", "--is-shallow-repository").strip() == "true": how = "这是浅克隆，看不到那个提交：git fetch --unshallow 以后再判"
        elif not holds(wt, c["base"], now): how = "基线分支改写过，现在的提交里也没有它，并进来没用：要重新立契约"
        raise SystemExit(f"工作分支里没有契约记的基线提交 {c['base'][:9]}。{how}。这一轮不占轮次。")
    merged = git(wt, "merge-base", now, head, check=False).strip()
    if not merged or merged != now and not holds(wt, c["base"], merged): merged = c["base"]  # 远端改写过历史的，分叉点不能比基线旧
    bad = touched(wt, c, now, merged)
    if bad:
        note(a.name, kind="judge", round=n, result="作废", why="动了受保护文件", files=bad)
        print(f"作废：第 {n} 轮动了不能动的文件：{'、'.join(bad)}。没有跑验收命令，停下来问主人。")
        return 3
    had, known = unlisted(wt), {k: v for r in rows for k, v in r.get("made", {}).items()}
    skip = {n for n, h in digests(wt, had & known.keys()).items() if known[n] == h}  # 以前几轮验收生成、之后没人动过的
    before, _, loose, nested, shut, away = snapshot(wt, head, skip)  # 先记下内容，补丁从记下的这棵树出
    names, patch = changes(wt, merged, before, shut, nested, away)
    first = not names  # 一个文件都没改，这是在判基线，不占轮次
    while not first and (old := folder(a.name) / f"round-{n:02d}/diff.patch").exists() and old.read_bytes() != patch.encode(): n += 1  # 上次没判完，内容又变了：那份补丁也许已经给了评审，换个轮号，免得它评的记到这一份上
    d = folder(a.name) / ("baseline" if first else f"round-{n:02d}")
    d.mkdir(parents=True, exist_ok=True)
    for x in ("check.log", "clean.log", "red.log"): (d / x).unlink(missing_ok=True)  # 上次没判完留下的
    (d / "diff.patch").write_text(patch)
    if not first: print("\n".join(filter(None, (f"第 {n} 轮给评审的材料写好了，验收还在跑：{d}/diff.patch", after_review(wt, rows, merged, before, d / "since.patch")))), flush=True)
    added, unseen = staged(wt, head), ignored(wt)[0] | unlisted(wt, QUIET)  # 验收跑之前就在的
    wipe(wt)
    try:
        r = subprocess.run(["/bin/bash", "-c", c["check"]], cwd=wt, capture_output=True, text=True, timeout=a.timeout, env={**os.environ, **BROWSER})
        code, out = r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        code, out = 124, f"{(e.stdout or b'').decode('utf-8', 'replace') if isinstance(e.stdout, bytes) else e.stdout or ''}\n超过 {a.timeout} 秒，算不通过"
    (d / "check.log").write_text(out)
    broke, flaws = crashed(c, code, out) if code else "", proven(wt, c, merged, head, d, a.timeout) if not code and not first and c.get("tests") else []
    after = touched(wt, c, now, merged)
    result = "作废" if after else "没验成" if broke else "不通过" if code or flaws else "通过"
    kind = "crash" if result == "没验成" else "baseline" if first else "judge"
    end, more = git(wt, "rev-parse", "HEAD").strip(), {}
    fresh = unlisted(wt) - had
    if made := digests(wt, fresh | skip): more["made"] = made
    now_ignored, local, dirs = ignored(wt)
    late = {n for r in rows for n in r.get("late", [])} | skip | (now_ignored | unlisted(wt, QUIET)) - unseen  # 以前几轮冒出来、这次还在的也算
    late = {n for n in late if (wt / n).exists() or (wt / n).is_symlink()} - tracked(wt, end)
    if late: more["late"] = sorted(late)
    if extra := late | local: more["extra"] = pointed(extra, now_ignored, dirs)  # 分不出是谁写的，不拦，点名
    if kind == "judge":
        now_tree, state, *_ = snapshot(wt, end, skip)
        edited, committed = moved_during(wt, before, head, now_tree, end)
        moved = edited | committed | staged(wt, end) - added
        held = [f"判的时候有没提交的改动（{some(loose)}）：先提交（不该进库的删掉或写进 .gitignore）再判一次"] * bool(loose)
        if moved or end != head: held.append("验收跑着的时候" + (f"这些变了（{some(moved)}）" if moved else "多了提交") + "：重判一次")
        if again := edited & set(next((r for r in reversed(rows) if r["kind"] == "judge"), {}).get("edited", [])):
            held.append(f"{some(again)} 每次验收都在改。是源码或锁文件（格式化、--fix、重锁改的）就把验收改过的内容提交上去；是验收生成的报告才拿出库（git rm --cached，再写进 .gitignore）或找主人换验收命令")
        more.update(worktree=str(wt), base=merged, tree=before, state=state, **({"edited": sorted(edited)} if edited else {}), **({"held": "；".join(held)} if held else {}), **({"risky": risky} if (risky := [f for f in names if RISKY.search(f)]) else {}), **({"skip": {n: made.get(n) for n in skip}} if skip else {}))
        if held: print(f"这一轮说不了达标。{more['held']}")
        if (same := reused(wt, rows, merged, before)) is not None:
            more["same_as"] = same
            if any(r["kind"] == "review" and r["result"] == "已评" and contents(rows).get(r["round"]) == same for r in rows): print(f"改动跟第 {same} 轮判的一样，评过了，沿用那次评审")
        if c.get("tests") and result == "通过": more["red"] = True  # 换回旧代码不过，当基线红过
    note(a.name, kind=kind, round=0 if first else n, result=result, exit=code, changed=len(names), commit=end[:12], why="验收过程改了受保护文件" if after else broke or "；".join(flaws) or None, **more)
    tail = "\n".join(out.strip().splitlines()[-15:])
    if after: print(f"验收跑着的时候，护着的这些变了：{'、'.join(after)}。仓库外的要是验收自己写出来的，换个名字重立，用 --open 写它的绝对路径")
    if deps(wt): print("依赖目录没查，以 CI 为准")
    if "extra" in more: print(LATE + more["extra"])
    if first and c.get("tests"): print(f"基线：{result}（退出码 {code}）。测试归 worker 写，这时还没有，红绿都不说明什么，不用判基线\n{tail}")
    elif kind == "crash": print(f"{'基线' if first else f'第 {n} 轮'}没验成：{broke}。不占轮次，也不算红过。先修脚本，再判一次；仓库外的修完先 recheck 换新指纹\n{tail}")
    elif first:
        print(f"基线：{result}（退出码 {code}）。" + ("没改就通过，说明验收没测到点上，重写命令。" if result == "通过" else "看一眼失败的原因是不是要修的那件事，不是就先修环境或命令。") + f"\n{tail}")
    else:
        eye = [f for f in names if f in c.get("allow", [])]
        if eye: print(f"主人点头才放行的文件动过，先亲眼看 diff：{'、'.join(eye)}")
        if sway := [f for f in names if SWAY.search(f) and f not in eye]: print(f"这些配置也左右得了验收，先亲眼看 diff：{'、'.join(sway)}")
        print(f"第 {n} 轮：{result}（退出码 {code}，改动 {len(names)} 个文件）" + "".join(f"\n- {x}" for x in flaws) + f"\n验收输出：{'、'.join(str(d / x) for x in ('check.log', 'clean.log', 'red.log') if (d / x).exists())}\n{tail}")
    return {"通过": 0, "不通过": 1, "作废": 3, "没验成": 4}[result]


def finding(n, x):
    """评审的一条意见，编上序号。缺字段的抛 KeyError，写了别的字、该写的空着抛 ValueError。"""
    got = {k: x[k] for k in ("level", "where", "what", "proof", "evidence", "same")}
    for k, words in (("level", LEVELS), ("proof", PROOFS)):
        if got[k] not in words: raise ValueError(f"第 {n} 条的 {k} 写了「{got[k]}」，只认{'、'.join(words)}")
    if blank := [k for k in ("where", "what", "evidence") if not str(got[k] or "").strip()]: raise ValueError(f"第 {n} 条的 {'、'.join(blank)} 空着")
    return {"n": n, **got}


def opinions(rows):
    """账本里的每条意见：(评审在第几行, 那次评审, 意见, 标的结果)。标过几次的认最后一次，没标的是 None。"""
    marks = {(r["round"], x["n"]): x for r in rows if r["kind"] == "mark" for x in r["notes"]}
    return [(i, r, f, marks.get((r["round"], f["n"]))) for i, r in enumerate(rows) if r["kind"] == "review" for f in r.get("findings", [])]


def musts(rows):
    """(还挡着的必改, 驳回了的必改)，每条一句话。标「修了」的，那次评审之后内容改过、改完又判过一次通过才算数。"""
    which = contents(rows)
    stuck, waived = [], []
    for _, r, f, m in opinions(rows):
        if f["level"] != "必改": continue
        at, what = f"第 {r['round']} 轮第 {f['n']} 条", f"{f['where']}，{f['what']}"
        if not m: stuck.append(f"{at}还没标结果：{what}")
        elif m["result"] != "修了": waived.append(f"{at}，{m['result']}：{m['why']}\n  原来的意见：{what}")
        else:
            seen, later = which.get(r["round"]), [x for x in rows if x["kind"] == "judge" and x["round"] > r["round"]]
            if later and which[later[-1]["round"]] == seen: stuck.append(f"{at}标了「修了」，内容跟评过的那份一样，先改了再判；改在仓库外的（验收脚本、PR 正文、契约），标「不重要」，理由写改在哪：{what}")
            elif not any(x["result"] == "通过" and which[x["round"]] != seen for x in later): stuck.append(f"{at}标了「修了」，改完还没判过一次通过：{what}")
    return stuck, waived


def worded(f):
    return f"{f['n']} {f['level']}（{f['proof']}）{f['where']}：{f['what']}"


def review(a):
    if a.worktree is None and not (a.unchecked or "").strip(): raise SystemExit("--worktree 和 --unchecked 要给一个，--unchecked 写清是哪个 Agent 评的、为什么没核")
    rows, files, wait = ledger(a.name), [pathlib.Path(x) for x in (a.file, getattr(a, "second", None)) if x], False
    if had := next((r for r in rows if r["kind"] == "review" and r["result"] == "已评" and "findings" in r), None):  # 没有 findings 的老评审不算
        raise SystemExit(f"第 {had['round']} 轮已经评过了。一件活只评一次，改完拿评审给的复现跑一遍。没有记账。")
    said, nums = getattr(a, "round", None), []
    for f in files:
        named = re.fullmatch(r"review-(\d+)b?\.json", f.name)
        if said is None and not named: raise SystemExit(f"{f.name} 不是 review-<轮次>.json，看不出评的是第几轮：加 --round <轮次>。没有记账。")
        nums.append(int(named[1]) if named else said)
    n = nums[0]
    if len({f.name for f in files}) < len(files) or set(nums) != {n}: raise SystemExit("两份要是同一轮、不同名的两个文件（review-<轮次>.json 和 review-<轮次>b.json）。没有记账。")
    if said not in (None, n): raise SystemExit(f"文件名写的是第 {n} 轮，--round 写的是 {said}，对不上。没有记账。")
    if not any(r["kind"] == "judge" and r["round"] == n for r in rows): raise SystemExit(f"第 {n} 轮还没判完，没有记账：等 judge 出了结果再记。")
    row, findings = {}, []
    try:
        for f in files:
            text = f.read_text()
            got = json.loads(text[text.index("{"):text.rindex("}") + 1])
            if not isinstance(got["goal_met"], bool): raise ValueError("goal_met 只认 true 和 false")
            if not isinstance(got["findings"], list): raise ValueError("findings 要写成数组，没有意见就写 []")
            found = [finding(len(findings) + i, x) for i, x in enumerate(got["findings"], 1)]
            one = {"score": int(got["score"]), "met": got["goal_met"], "evidence": got["evidence"], "lesson": got["lesson"]}
            if not 0 <= one["score"] <= 100 or not one["evidence"]:
                raise ValueError("分数越界或没有证据")
            if not one["met"] and all(x["level"] != "必改" for x in found): raise ValueError("说目标没达到，却一条必改都没有，自相矛盾")
            if a.worktree is not None:
                if (talk := models(a.worktree, f.name)) is None: raise ValueError(f"没找到评审那段会话：第一条消息里既有 reviewer.md、又点名 {f.name} 的，一段都没有")
                used, began = talk; wrote = f.stat().st_mtime
                if wrote < began - 2:  # 换了新会话重评、新的还没交。有的文件系统修改时间只精确到一两秒，差这么点不算旧
                    clock = lambda t: dt.datetime.fromtimestamp(t).strftime("%m-%d %H:%M:%S"); wait = True
                    raise ValueError(f"这份 JSON 是旧文件，{clock(wrote)} 写的，评审那段会话 {clock(began)} 才开始")
                if used != {a.model}: raise ValueError(f"评审用的模型不对：要 {a.model}，实际是 {'、'.join(sorted(used)) or '一条回复都没有'}")
            findings += found  # 两份的意见接着编号，分数取低的，两份都说达到才算达到
            row = one if not row else {"score": min(row["score"], one["score"]), "met": row["met"] and one["met"], "evidence": f"{row['evidence']}；{one['evidence']}", "lesson": "；".join(dict.fromkeys((str(row["lesson"]), str(one["lesson"]))))}
    except (ValueError, KeyError, TypeError, OSError) as e:
        why = (f"{f.name}：" if len(files) > 1 else "") + (f"缺字段 {e}" if isinstance(e, KeyError) else str(e))
        note(a.name, kind="review", round=n, result="未评", why=why[:120], **({"wait": True} if wait else {}))
        print(f"记成「未评」，不算通过：{why}。{'等它交了新的再记' if wait else '换个新会话重评一次'}。")
        return 1
    row |= {"findings": findings} | ({"model": "模型没核", "unchecked": a.unchecked} if a.worktree is None else {"model": a.model})
    note(a.name, kind="review", round=n, result="已评", **row)
    print(f"第 {n} 轮评审：{row['score']} 分，目标{'达到' if row['met'] else '没达到'}" + (f"。模型没核：{a.unchecked}" if a.worktree is None else ""))
    for x in row["findings"]: print(worded(x))
    if any(x["level"] == "必改" for x in row["findings"]): print(f"必改每条都要标结果，没标的一直挡着：loop.py mark {a.name} --round {n} --note '<序号> 修了'，驳回的写 '<序号> 判错了：理由' 或 '<序号> 不重要：理由'")


def outcome(a):
    """记每条意见的结果，一次给的几条要么都记、要么都不记。"""
    known, notes = {f["n"] for _, r, f, _ in opinions(ledger(a.name)) if r["round"] == a.round}, []
    if not known: raise SystemExit(f"第 {a.round} 轮没有逐条记了意见的评审，没东西可标")
    for text in a.note:
        if not (m := re.fullmatch(rf"\s*(\d+)\s*({'|'.join(RESULTS)})\s*(?:[：:](.*))?", text, re.S)): raise SystemExit(f"看不懂「{text}」，什么都没记。结果只有三种写法：'1 修了'、'2 判错了：理由'、'3 不重要：理由'")
        n, result, why = int(m[1]), m[2], (m[3] or "").strip()
        if n not in known: raise SystemExit(f"第 {a.round} 轮没有第 {n} 条，什么都没记")
        if result != "修了" and not why: raise SystemExit(f"第 {n} 条标「{result}」要写理由，什么都没记")
        notes.append({"n": n, "result": result, **({"why": why} if why else {})})
    note(a.name, kind="mark", round=a.round, notes=notes)
    print(f"记下 {len(notes)} 条。第 {a.round} 轮的意见和结果：")
    for _, r, f, m in opinions(ledger(a.name)):
        if r["round"] == a.round: print(f"{worded(f)} → {'：'.join(filter(None, (m['result'], m.get('why')))) if m else '还没标'}")


def merged(a):
    """合并以后记一笔，合并时间问 GitHub。"""
    c, _ = load(a.name)
    if not (m := re.fullmatch(r"#?(\d+)|(https://github\.com/[\w.-]+/[\w.-]+/pull/\d+)(?:[/?#]\S*)?", a.pr)): raise SystemExit(f"--pr 写 PR 的号或网址：{a.pr}")
    if m[1] and not os.path.isdir(c["repo"]): raise SystemExit(f"契约里的仓库不在了（{c['repo']}），不知道 {a.pr} 是哪个仓库的：--pr 写网址。没有记账。")
    try:
        r = subprocess.run(["gh", "pr", "view", m[1] or m[2], "--json", "state,mergedAt,url"], cwd=c["repo"] if os.path.isdir(c["repo"]) else None, capture_output=True, text=True, timeout=60)
        got = json.loads(r.stdout) if not r.returncode else {}; at = got.get("mergedAt"); hours = since(c, at) if at else 0
    except (OSError, ValueError, subprocess.TimeoutExpired) as e: raise SystemExit(f"gh 没查成，没有记账：{e}")
    if r.returncode: raise SystemExit(f"gh 没查到这个 PR，没有记账：{r.stderr.strip()[:200]}")
    if not at: raise SystemExit(f"这个 PR 还没合（{got.get('state')}），没有记账。")
    note(a.name, kind="merged", pr=got.get("url") or a.pr, merged_at=at)
    print(f"记下了：{at} 合并，立契约到合并 {hours:.1f} 小时" + "。合并比立契约还早，核一下是不是写错了 PR" * (hours < 0))


def since(c, at):
    """立契约到 at 隔了几小时。契约记的是本机时间，GitHub 给的是 UTC。"""
    return (dt.datetime.fromisoformat(at) - dt.datetime.fromisoformat(c["created"]).astimezone()).total_seconds() / 3600


def bounced(rows):
    """首次评审打没打回：说目标没达到，或者提了必改。没有逐条意见的老评审看分数。"""
    r = next((r for r in rows if r["kind"] == "review" and r["result"] == "已评"), None)
    return bool(r) and (not r["met"] or (any(f["level"] == "必改" for f in r["findings"]) if "findings" in r else r["score"] < PASS_SCORE))


def escaped(a):
    """合进去以后冒出来的主线毛病，记到带出它的那件活上。"""
    load(a.name); note(a.name, kind="escaped", what=a.what)
    print(f"记下了：{a.name} 合进去以后冒出来的，{a.what}")


def recheck_once(books):
    """复查「只评一次」（主人 2027-01-02 要的）：换成 Sonnet 5.6 评、合了的头 10 件。books 是 {账本目录: 行}。"""
    first = lambda rows: next((r for r in rows if r["kind"] == "review" and r["result"] == "已评"), {})
    done = sorted((at, d.name, rows) for d, rows in books.items() if (at := next((r["merged_at"] for r in rows if r["kind"] == "merged"), None)) and first(rows).get("model") == "claude-sonnet-5-6")[:10]
    got = [f"{name} 必改 {sum(f['level'] == '必改' for f in first(rows).get('findings', []))}" for _, name, rows in done]
    bad = [f"{name}：{r['what']}" for _, name, rows in done for r in rows if r["kind"] == "escaped"]
    return f"复查只评一次（Sonnet 5.6 评过、合了的头 10 件，现在 {len(done)} 件）：首次评审" + ("、".join(got) or "还没有") + f"；合进去以后冒出来的主线毛病 {len(bad)} 处" + "".join(f"\n- {x}" for x in bad) + ("\n超过 1 处：把第二次评审加回来" if len(bad) > 1 else "")


def tally(a):
    books = {f.parent: read(f) for f in sorted(ROOT.glob("*/ledger.jsonl"))}
    done = sorted(((at, d) for d, rows in books.items() if (at := next((r["merged_at"] for r in reversed(rows) if r["kind"] == "merged"), None))), reverse=True)[:10]
    again = recheck_once(books)
    books, landed = list(books.values()), [books[d] for _, d in done]
    got = [(f, m["result"] if m else "没标") for rows in books for _, _, f, m in opinions(rows)]
    print(f"评审 {sum('findings' in r for rows in books for r in rows)} 轮，意见 {len(got)} 条：" + "，".join(f"{k} {sum(x == k for _, x in got)}" for k in (*RESULTS, "没标")) + f"（其中必改 {sum(x == '没标' and f['level'] == '必改' for f, x in got)}）")
    hours = sorted(since(load(d.name)[0], at) for at, d in done); k = len(hours)
    print((f"最近合并的 {k} 件" if k == 10 else f"记过合并的只有 {k} 件") + (f"：立契约到合并中位 {(hours[(k - 1) // 2] + hours[k // 2]) / 2:.1f} 小时，首次评审打回 {sum(map(bounced, landed))} 件" if k else "，数不了"))
    print(again)


def records(worktree):
    """这个工作目录的 Claude Code 会话记录放在哪。"""
    return pathlib.Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(pathlib.Path(worktree).expanduser().resolve()))


def turns(f, kind):
    """会话记录里的用户消息（kind 是 user）或回复（assistant），读不懂的行跳过。"""
    with f.open(errors="replace") as h:
        for line in h:
            try: r = json.loads(line)
            except ValueError: continue
            if isinstance(r, dict) and r.get("type") == kind and not r.get("isMeta") and isinstance(r.get("message"), dict): yield r


def models(worktree, name):
    """评审那段会话：(每条回复用的模型, 开始的时刻)。第一条用户消息里有 reviewer.md、又点名了文件 name 的才是，有几段取最新开的。没有这样的会话回 None。"""
    named, found = re.compile(rf"(?<![A-Za-z0-9_.-]){re.escape(name)}(?![A-Za-z0-9_-]|\.[A-Za-z0-9])"), []
    for f in records(worktree).glob("*.jsonl"):
        first = next(turns(f, "user"), None); says = first["message"].get("content") if first else ""
        text = says if isinstance(says, str) else "\n".join(str(x.get("text", "")) for x in says or [] if isinstance(x, dict))
        if "reviewer.md" in text and named.search(text): found.append((first.get("timestamp", ""), f))
    if not found: return None
    at, f = max(found)
    return {r["message"].get("model") or "没写模型" for r in turns(f, "assistant")} - {"<synthetic>"}, dt.datetime.fromisoformat(at).timestamp()


def spent(worktree, since):
    """按这个工作目录的 Claude Code 会话记录算钱。同一条消息只算一次。"""
    seen, unknown = {}, set()
    for f in records(worktree).rglob("*.jsonl"):
        for line in f.open(errors="replace"):
            if '"usage"' not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            m = r.get("message") or {}
            if r.get("timestamp", "") >= since and isinstance(m, dict) and m.get("usage"):
                seen[m.get("id") or r.get("uuid")] = (m.get("model", ""), m["usage"])
    total = 0
    for model, u in seen.values():
        p = next((v for k, v in PRICE.items() if model.startswith(k)), None)
        if p is None:
            unknown.add(model)
            continue
        if model.startswith("claude-haiku-5-5") and u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0) + u.get("cache_creation_input_tokens", 0) <= 100_000:
            p = [x / 5 for x in p]
        w = u.get("cache_creation") or {}
        hour = w.get("ephemeral_1h_input_tokens", 0)
        total += (u.get("input_tokens", 0) * p[0] + (u.get("cache_creation_input_tokens", 0) - hour) * p[1] + hour * p[2] + u.get("cache_read_input_tokens", 0) * p[3] + u.get("output_tokens", 0) * p[4]) / 1e6
    return total, len(seen), unknown - {"", "<synthetic>"}


def cost(a):
    c, _ = load(a.name)
    if a.usd is not None:
        note(a.name, kind="cost", add=a.usd)
        print(f"记下 {a.usd:.2f} 美元")
        return
    since = dt.datetime.fromisoformat(c["created"]).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    usd, n, unknown = spent(a.worktree, since)
    note(a.name, kind="cost", total=round(usd, 2), messages=n, source="会话记录")
    print(f"到现在按公开价折合 {usd:.2f} 美元（{n} 条模型回复）" + (f"；这些模型没有价格，没算进去：{sorted(unknown)}" if unknown else "") + ("；一条记录都没找到，检查路径" if not n else ""))


def rated(c, last):
    """(按哪档风险算, 哪些文件把它抬成高的)。老契约没写风险，按高。"""
    risk = c.get("risk", "高"); up = last.get("risky", []) if risk != "高" else []
    return "高" if up else risk, up


def gate(c, rows, last, got):
    """评审这一关：(达标、继续还是停, 理由)。一件活只评一次，改完不用再评。got 是评过现在这份内容的那次评审，只用来认老评审。分数只记不当门槛，没有 findings 的老评审才照老规矩看分。"""
    stuck, risk = musts(rows)[0], rated(c, last)[0]
    said = [r for r in rows if r["kind"] == "review" and r["result"] == "已评"]
    fixed = lambda r: any(x is r and f["level"] == "必改" and m and m["result"] == "修了" for _, x, f, m in opinions(rows))
    r = next((x for x in reversed(said) if "findings" in x), None)
    if stuck: lack = f"还有 {len(stuck)} 条必改挡着"
    elif risk == "低": return "达标", "风险低，不用评审。先自己把 diff 看一遍，再交给主人合并"
    elif got and got["result"] == "已评" and "findings" not in got:
        return ("达标", f"评审 {got['score']} 分并确认目标达到。交给主人合并") if got["score"] >= PASS_SCORE and got["met"] else ("继续", "")
    elif not r:
        late = next((x for x in reversed(rows) if x["kind"] == "review"), None)
        lack = "验收命令过了，上次记的是旧文件，评审还在写：等它交了新的再记，不用另开" if late and late.get("wait") else "验收命令过了，还差评审：开新会话评一次"
    elif r["met"] or fixed(r):
        return "达标", f"第 {r['round']} 轮评审 {r['score']} 分，" + ("目标达到" if r["met"] else "当时说目标没达到，必改修了、又判过") + "，没有还挡着的必改。交给主人合并"
    else: return "停", "评审说目标没达到，必改都驳回了，去问主人"
    return "继续", lack


def decide(c, rows, now):
    """只看账本：(结论, 理由)。"""
    judges, red = [r for r in rows if r["kind"] == "judge"], lambda rows: any(r["kind"] == "baseline" and r["result"] == "不通过" or r.get("red") for r in rows)
    ran = next((r for r in reversed(rows) if r["kind"] in ("judge", "baseline", "crash")), {"kind": ""})
    broke = f"{'第 %d 轮' % ran['round'] if ran['round'] else '基线'}没验成，{ran['why']}。先修脚本，再判一次；仓库外的修完先 recheck 换新指纹" if ran["kind"] == "crash" and (ran["round"] or not c.get("tests")) else ""
    if rows and rows[-1] is ran and ran["kind"] == "baseline" and ran["result"] == "通过" and not c.get("tests"):
        return "停", "没改之前就通过了，验收没测到点上，重写命令再立契约"
    if not judges:
        return "继续", broke or ("测试归 worker 写，不用判基线，可以派 worker" if c.get("tests") else "基线不通过，可以派 worker" if any(r["kind"] == "baseline" for r in rows) else "还没判过基线。先在没改过的工作目录上判一次，应该不通过")
    last = judges[-1]
    if last["result"] == "作废":
        return "停", f"第 {last['round']} 轮作废：{last['why']}"
    which = contents(rows)
    got = next((r for r in reversed(rows) if r["kind"] == "review" and which.get(r["round"]) == which[last["round"]]), None)  # 同一份内容评过几次的，认最后一次
    verdict, say = gate(c, rows, last, got)
    if last["result"] == "通过" and verdict == "达标" and not broke:
        if not red(rows): return "停", "基线没红过：在没改过的代码上判一次，不通过才说明验收测到了点上"
        swap = max((i for i, r in enumerate(rows) if r["kind"] == "recheck" and r.get("files")), default=-1)  # 换过验收文件，之前的红和过都不算
        if rows.index(last) < swap or not red(rows[swap + 1:]):
            return "继续", "换过验收文件，旧的结果不算：" + "在没改过的代码上重判一次（要不通过），再" * (not c.get("tests")) + "判现在这份"
        return "达标", f"验收命令通过，{say}"
    if verdict == "停": return verdict, say
    usd = max([r["total"] for r in rows if r["kind"] == "cost" and "total" in r], default=0) + sum(r.get("add", 0) for r in rows if r["kind"] == "cost")
    if len(judges) >= c["rounds"]:
        return "停", f"到了 {c['rounds']} 轮上限"
    if usd >= c["usd"]:
        return "停", f"花到 {usd:.2f} 美元，上限 {c['usd']}"
    if c["until"] and now >= dt.datetime.fromisoformat(c["until"]):
        return "停", f"到了截止时间 {c['until']}"
    if broke: return "继续", broke
    tail = [r["result"] for r in judges[-3:]]
    if len(tail) == 3 and set(tail) == {"不通过"}:
        return "停", "连续 3 轮验收命令不通过，换思路或问主人"
    if last["result"] == "通过" and "held" in last:  # 这一轮注定说不了达标，评审先不用做
        return "继续", f"第 {last['round']} 轮{last['held']}"
    if last["result"] == "通过" and say: return "继续", say
    return "继续", f"第 {last['round']} 轮{last['result']}" + (f"（{last['why']}）" if last.get("why") else "") + (f"，评审 {got['score']} 分" if got and got["result"] == "已评" else "") + f"，已花 {usd:.2f} 美元"


def still(rows, why):
    """说达标前再看一眼工作目录：判的时候没提交、验收途中变了、判过以后内容变了、目录没了、旧版判的没记内容，都不算。
    打出来的提交号要正好装着审过的内容。"""
    last = [r for r in rows if r["kind"] == "judge"][-1]
    n, wt = last["round"], pathlib.Path(last.get("worktree") or os.devnull)
    if "state" not in last: return "继续", f"第 {n} 轮是旧版判的，没记内容：重判一次"
    if not (wt / ".git").exists(): return "继续", f"第 {n} 轮的工作目录不在了（{wt}）：重判一次"
    if "held" in last: return "继续", f"第 {n} 轮{last['held']}"
    head = git(wt, "rev-parse", "HEAD").strip()  # 只读一次：核的和打出来的是同一个提交
    skip = last["skip"] if isinstance(last.get("skip"), dict) else {}; same = digests(wt, skip)  # 旧格式只记了名字，当没有
    _, state, _, nested, *_ = snapshot(wt, head, {n for n, h in skip.items() if same.get(n) == h})  # 以前验收生成的，内容没再动才跳
    if state != last["state"]: return "继续", f"第 {n} 轮判过以后工作目录的内容变了：重判一次"
    if nested: return "继续", f"子模块或嵌套仓库里有没提交的改动（{some(nested)}）：先提交再判一次"
    if git(wt, "rev-parse", head + "^{tree}").strip() != last["tree"]: return "继续", f"HEAD 里的内容跟第 {n} 轮判过的不一样：提交好再重判一次"
    return "达标", f"{why}。判过的提交 {head}" + (f"\n{LATE}{last['extra']}" if "extra" in last else "")


def next_(a):
    c, _ = load(a.name)
    rows = ledger(a.name)
    verdict, why = decide(c, rows, dt.datetime.now())
    if verdict == "达标": verdict, why = still(rows, why)
    print(f"{verdict}：{why}")
    if up := rated(c, next((r for r in reversed(rows) if r["kind"] == "judge"), {}))[1]: print(f"契约写的风险是{c['risk']}，改动碰到 {some(up)}，按高算")
    for r in rows:
        if r["kind"] == "review" and "unchecked" in r: print(f"第 {r['round']} 轮评审模型没核：{r['unchecked']}")
    stuck, waived = musts(rows)
    if verdict == "达标" and waived: print("这几条必改驳回了，原样转告主人：\n" + "\n".join("- " + x for x in waived))
    if verdict != "达标" and stuck: print("还挡着的必改：\n" + "\n".join("- " + x for x in stuck))
    lessons = [f"第 {r['round']} 轮：{r['lesson']}" for r in rows if r["kind"] == "review" and r.get("lesson")][-5:]
    if verdict == "继续" and lessons:
        print("带给下一轮的教训：\n" + "\n".join("- " + x for x in lessons))
    return {"达标": 0, "继续": 0, "停": 2}[verdict]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("new"); q.add_argument("name")
    for x in ("repo", "base", "goal", "out", "check"): q.add_argument("--" + x, required=True)
    for x in ("case", "tests", "protect", "open"): q.add_argument("--" + x, action="append", default=[])
    q.add_argument("--setup"); q.add_argument("--rounds", type=int, default=10); q.add_argument("--usd", type=float, default=40); q.add_argument("--until"); q.add_argument("--risk", choices=["低", "中", "高"], default="高")
    q = s.add_parser("recheck"); q.add_argument("name"); q.add_argument("--why", required=True); q.add_argument("--allow", action="append", default=[]); q.add_argument("--out"); q.add_argument("--usd", type=float); q.add_argument("--rounds", type=int); q.add_argument("--setup")
    q = s.add_parser("fence"); q.add_argument("--worktree", required=True); q.add_argument("--allow-claude", action="store_true")
    q = s.add_parser("judge"); q.add_argument("name"); q.add_argument("--worktree", required=True); q.add_argument("--digest", required=True); q.add_argument("--timeout", type=int, default=900)
    q = s.add_parser("review"); q.add_argument("name"); q.add_argument("--file", required=True); q.add_argument("--second"); q.add_argument("--round", type=int); q.add_argument("--model", default="claude-sonnet-5-6"); g = q.add_mutually_exclusive_group(required=True); g.add_argument("--worktree"); g.add_argument("--unchecked")
    q = s.add_parser("mark"); q.add_argument("name"); q.add_argument("--round", type=int, required=True); q.add_argument("--note", action="append", required=True)
    q = s.add_parser("merged"); q.add_argument("name"); q.add_argument("--pr", required=True)
    s.add_parser("reviews")
    q = s.add_parser("escaped"); q.add_argument("name"); q.add_argument("--what", required=True)
    q = s.add_parser("cost"); q.add_argument("name"); g = q.add_mutually_exclusive_group(required=True); g.add_argument("--worktree"); g.add_argument("--usd", type=float)
    q = s.add_parser("next"); q.add_argument("name")
    a = p.parse_args()
    sys.exit({"new": new, "recheck": recheck, "fence": fence, "judge": judge, "review": review, "mark": outcome, "merged": merged, "reviews": tally, "escaped": escaped, "cost": cost, "next": next_}[a.cmd](a) or 0)
