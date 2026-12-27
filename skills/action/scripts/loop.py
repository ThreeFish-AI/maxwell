"""长任务循环：立契约、判一轮、记账、决定还跑不跑。契约和账本放在执行者的工作目录之外。
只是放在外面：同一个系统用户写得进去，契约有指纹核对，账本和隔离记录没有。

  loop.py new 任务名 --repo 仓库 --base origin/分支 --goal 目标 --out 不做什么 --check '验收命令'
          [--protect '路径或通配' ...] [--rounds 10] [--usd 40] [--until 2026-12-31T18:00]
  loop.py recheck 任务名 --why 理由 [--allow 文件] [--out 不做什么] [--usd 75] [--rounds 5]
                                                         验收脚本由我改过之后重记哈希；主人点头放宽的（受保护文件、不做什么、花费、轮次）改进契约。都换新指纹
  loop.py fence --worktree 路径 [--allow-claude]         把隔离设置放进去，派 worker 之前跑。活里要试跑 claude -p 的才加后面那个
  loop.py judge 任务名 --worktree 路径 --digest 指纹     核对隔离设置和受保护文件，再跑验收命令
  loop.py review 任务名 --file 评审.json                 记下评审结果
  loop.py cost 任务名 --worktree 路径 | --usd 3.2         记花费
  loop.py next 任务名                                    达标、继续还是停下
"""
import argparse, datetime as dt, fnmatch, hashlib, json, os, pathlib, re, subprocess, sys, tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "influence/scripts"))
sys.dont_write_bytecode = True
from public_check import LOCKED

HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or pathlib.Path(__file__).resolve().parents[3])
ROOT = HOME / "data/loops"
PASS_SCORE = 85
# 测试里的 Selenium 默认去拉系统装的 Chrome，那是主人的。改成用它自己下载的测试版，worker 和验收都带上
BROWSER = {"SE_FORCE_BROWSER_DOWNLOAD": "true", "SE_CACHE_PATH": "/private/tmp/negentropy-selenium"}
# 验收听它们的话，放在哪一层都护着，新加的也算
ALWAYS = [f"**/{n}" for n in ("Makefile", "GNUmakefile", "conftest.py", "pytest.ini", ".pytest.ini", "pytest.toml", ".pytest.toml", "tox.ini")] + [".github/**", ".pre-commit-config.yaml"]
OWN = (".claude", ".context", ".conductor")  # Claude Code 和 Orca 自己放东西的地方，没提交的不算改动
AWAY = {".git", "node_modules", "__pycache__", ".temp", *OWN}  # 依赖、缓存和临时文件不查。依赖目录里改一行也能让验收变绿，judge 会写明
VENV = {".venv", "venv", "env"}
SWAY = re.compile(r"(?:^|/)(?:pyproject\.toml|setup\.cfg|package\.json|(?:vite|vitest|jest|playwright)\.config\.\w+)$")  # 也左右得了验收，可正经的活常要改，只提醒
FENCES, FENCE = ROOT / "fences.jsonl", ".claude/settings.local.json"  # 每个工作目录放的是哪一份，记在执行者的工作目录之外
AGENTS = ("codex", "gemini", "opencode", "codebuddy", "trae-cli", "pi", "agy")
STARTS = ("agent launch", "agent send", "claude-teams", "terminal create", "terminal send", "terminal split", "worktree create", "automations create", "automations edit", "automations run", "bot create", "bot new-chat", "orchestration worker-start", "orchestration dispatch")
# 每百万 token 的美元价：输入、写缓存 5 分钟、写缓存 1 小时、读缓存、输出。来源 platform.claude.com 价格页，2026-12-26 查
PRICE = {"claude-opus-5-6": (4, 5, 8, 0.20, 20), "claude-opus-5-5": (4, 5, 8, 0.20, 20), "claude-sonnet-5-6": (2, 2.5, 4, 0.10, 10), "claude-sonnet-5-5": (2, 2.5, 4, 0.10, 10),
         "claude-fable-5-2": (8, 10, 16, 0.20, 40), "claude-haiku-5-5": (0.5, 0.625, 1, 0.05, 2.5)}  # Haiku 是 prompt 超过 10 万 token 的价，没超过的是它的五分之一


def git(repo, *args, check=True, feed=None, **env):
    r = subprocess.run(["git", "-C", str(repo), *args], input=feed, capture_output=True, text=True, errors="replace", env={**os.environ, **env})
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


def ledger(name):
    f = folder(name) / "ledger.jsonl"
    return [json.loads(x) for x in f.read_text().splitlines()] if f.exists() else []


def note(name, **row):
    """账本只追加。"""
    with (folder(name) / "ledger.jsonl").open("a") as f:
        f.write(json.dumps({"at": dt.datetime.now().isoformat(timespec="seconds"), **row}, ensure_ascii=False) + "\n")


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
# 正当的写法不算：扫出东西就不推；不推主分支。推主分支那种，目标后面得紧接标点或句尾，还接着别的（「和别的分支」「（工作分支也一样）」）不算；
# 扫描那种，中间有「与否都没」「扫不」的不算
FINE = re.compile(r"""(?ix)
      (?:命中|扫到) (?: (?!扫不) [^，,。；;\n与否都没] ){0,10}? (?:不要|不用|无需|别|不) \s* 推送
    | (?:不要|不用|无需|别|不) \s* 推送 \s* (?:到|至)? \s* (?: (?<![a-z])(?:main|master)(?![a-z]) | 主分支|主干|主线|基线 )
      (?:\s*分支)? (?= \s* (?:[，,。；;！!？?\n）)]|$) )""")


def whole(*texts):
    """认可、PR 合进基线才算完：任务书里写着不开 PR 或不推送的，不立。"""
    if m := NOPR.search(FINE.sub(" ", "\n".join(t or "" for t in texts))): raise SystemExit(f"--goal、--out 里写着「{m[0]}」。认可、PR 合进基线才算完：成果要进哪个仓库，PR 就开到哪个仓库。")


def new(a):
    whole(a.goal, a.out)
    repo = pathlib.Path(a.repo).expanduser().resolve()
    d = folder(a.name)
    if d.exists():
        raise SystemExit(f"{a.name} 已经有了，换个名字")
    base = git(repo, "rev-parse", "--verify", a.base + "^{commit}").strip()
    tree = set(git(repo, "ls-tree", "-r", "--name-only", base).splitlines())
    words = re.split(r"[\s;&|<>()\"'=]+", a.check)
    named = [t for t in words if t.lstrip("./") in tree]
    far = [p for p in a.protect if p.startswith("/")]
    near = [p for p in a.protect if not p.startswith("/")]
    # 命令里写了绝对路径的文件，只记我们自己放的：家目录、临时目录和仓库外的脚本，不记系统程序
    ours = [w for w in words if w.startswith(str(HOME)) or (w.startswith("/") and pathlib.Path(w).suffix)]
    outer = outside(far + ours)
    empty = [p for p in near if not any(match(t, [p]) for t in tree)] + [p for p in far if not outside([p])]
    if empty:
        raise SystemExit(f"这些受保护路径里一个文件都没有，检查写法：{empty}")
    protect = sorted(set(near) | {t.lstrip("./") for t in named} | set(ALWAYS))
    d.mkdir(parents=True)
    body = {"name": a.name, "repo": str(repo), "base_ref": a.base, "base": base, "goal": a.goal, "out_of_scope": a.out, "check": a.check, "protect": protect, "outside": outer,
            "rounds": a.rounds, "usd": a.usd, "until": a.until, "created": dt.datetime.now().isoformat(timespec="seconds")}
    (d / "contract.json").write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n")
    digest = load(a.name)[1]
    print(f"契约指纹 {digest}（记到 Item 里，judge 时要用）\n\n给 worker 的说明，原样放进 --spec：\n\n目标：{a.goal}\n不做：{a.out}\n验收命令：{a.check}\n"
          f"下面这些文件不能改，也不能新加，动了这一轮作废：{'、'.join(protect + list(outer))}\n没过的一轮改完，按根因分开提交到工作分支。不合并，不推主分支，不碰生产数据库，不对外发消息。\n"
          f"验收命令要是本身有问题，停下来说清楚，不要改它。")


def recheck(a):
    """验收脚本由我改过，或主人点头放宽了什么之后用：改契约，理由写进账本，换新指纹。轮次和花费接着算。"""
    whole(a.out)
    c, old = load(a.name)
    allow = [f for f in a.allow if f not in c.get("allow", [])]
    for f in allow:
        if git(c["repo"], "cat-file", "-t", f"{c['base']}:{f}", check=False).strip() not in ("blob", "" if not re.search(r"[*?]|/$", f) else "blob"): raise SystemExit(f"放行要写到单个文件：{f}")
    wider = {k: v for k, v in (("out_of_scope", a.out), ("usd", a.usd), ("rounds", a.rounds)) if v is not None and v != c[k]}
    now = outside([*c["outside"], *{str(pathlib.Path(f).parent) for f in c["outside"] if "/data/checks/" in f}])  # 同一个验收目录里新添的也记
    changed = [f for f in {**c["outside"], **now} if now.get(f) != c["outside"].get(f)]
    if not changed and not allow and not wider:
        raise SystemExit("验收文件没变，也没有新放行、新放宽的，不用重记")
    before = {k: c[k] for k in wider}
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
    return json.dumps({**d, "permissions": {**(d.get("permissions") or {}), "deny": list(dict.fromkeys(deny))}, "env": {**d.get("env", {}), **BROWSER}}, ensure_ascii=False, indent=2).encode()


def fenced(wt):
    """上次给这个工作目录放的是哪一份，没记过回 None。"""
    return next((r["sha"] for r in map(json.loads, reversed(FENCES.read_text().splitlines() if FENCES.exists() else [])) if r["worktree"] == str(wt)), None)


def fence(a):
    """派 worker 之前放好。只留在本机，不进提交；放的是哪一份记下来，judge 每轮核对。"""
    wt = pathlib.Path(a.worktree).expanduser().resolve(); dst = wt / FENCE; sha = lambda x: hashlib.sha256(x).hexdigest()
    git(wt, "rev-parse", "HEAD"); want = rules(a.allow_claude)
    if dst.exists() and dst.read_bytes() != want and sha(dst.read_bytes()) != fenced(wt): raise SystemExit(f"{dst} 已有别的内容，没有覆盖，先看一眼")
    if subprocess.run(["git", "-C", str(wt), "check-ignore", "-q", str(dst)]).returncode:
        ex = (wt / git(wt, "rev-parse", "--git-common-dir").strip()).resolve() / "info/exclude"
        ex.parent.mkdir(exist_ok=True)
        with ex.open("a") as f: f.write(f"\n/{FENCE}\n")
    dst.parent.mkdir(exist_ok=True); dst.write_bytes(want); ROOT.mkdir(parents=True, exist_ok=True)
    with FENCES.open("a") as f: f.write(json.dumps({"at": dt.datetime.now().isoformat(timespec="seconds"), "worktree": str(wt), "sha": sha(want)}) + "\n")
    print(f"隔离设置放好了：{dst}" + ("，放行了 claude" if a.allow_claude else ""))


def touched(wt, c):
    """受保护的文件里，内容跟基线（或基线分支现在的版本）对不上的，新加的也算。磁盘上的一份份算哈希：标成 assume-unchanged、写进忽略名单的都躲不掉。拿来比的两份基线还是问工作目录里的 git 要的。"""
    now = git(wt, "rev-parse", "--verify", "-q", c["base_ref"] + "^{commit}", check=False).strip() or c["base"]; wall = [*c["protect"], *ALWAYS]
    old, new = ({n: m.split()[2] for m, n in (r.split("\t", 1) for r in git(wt, "ls-tree", "-r", "-z", ref).split("\0") if r) if match(n, wall) and " blob " in m} for ref in (c["base"], now))
    here = set()
    for d, subs, names in wt.walk():
        subs[:] = [x for x in subs if x not in AWAY and not (x in VENV and (d / x / "pyvenv.cfg").exists())]
        here |= {n for x in names if match(n := (d / x).relative_to(wt).as_posix(), wall)}
    def blob(f):
        if not f.is_file() and not f.is_symlink(): return None
        data = os.readlink(f).encode() if f.is_symlink() else f.read_bytes()
        return hashlib.new("sha1" if len(now) == 40 else "sha256", b"blob %d\0" % len(data) + data).hexdigest()
    bad = [n for n in sorted({*old, *here}) if n not in c.get("allow", []) and blob(wt / n) not in (old.get(n), new.get(n))]
    return bad + [p for p, h in c.get("outside", {}).items() if outside([p]).get(p) != h]


def deps(wt):
    """工作目录里有没有 touched() 不看的依赖目录。"""
    return any(x == "node_modules" or x in VENV and (d / x / "pyvenv.cfg").exists() for d, subs, _ in wt.walk() for x in subs)


def changes(wt, base):
    """(改过的文件, 给评审看的补丁)，没跟踪的新文件也在里面，仓库 .gitignore 忽略的不在。用临时索引从头比，不信工作目录自己的那份。"""
    see = ("-c", "core.fsmonitor=false", "-c", "core.fileMode=true", "--literal-pathspecs"); split = lambda x: {n for n in x.split("\0") if n}
    with tempfile.TemporaryDirectory() as d:
        look = lambda *a, **k: git(wt, *see, *a, GIT_INDEX_FILE=f"{d}/index", **k)
        look("read-tree", "HEAD"); have = split(look("ls-files", "-z"))
        new = split(git(wt, *see, "ls-files", "-z", "--cached", "--others", "--exclude-per-directory=.gitignore", *(f"--exclude=/{x}/" for x in OWN))) - have
        shut = {n for n in new if LOCKED.search(n)}; look("add", "-N", "-f", "--pathspec-from-file=-", "--pathspec-file-nul", feed="\0".join(sorted(n for n in new - shut if (wt / n).is_file()))) if new else None
        look("update-index", "-q", "--refresh", check=False); diff = ("diff", "--no-renames", "--no-ext-diff", "--no-textconv")
        return sorted(split(look(*diff, "--name-only", "-z", base)) | new), look(*diff, base) + "".join(f"新文件，按约定不打开：{n}\n" for n in sorted(shut))


def judge(a):
    c, digest = load(a.name)
    wt = pathlib.Path(a.worktree).expanduser().resolve()
    n = 1 + sum(r["kind"] == "judge" for r in ledger(a.name))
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
    bad = touched(wt, c)
    if bad:
        note(a.name, kind="judge", round=n, result="作废", why="动了受保护文件", files=bad)
        print(f"作废：第 {n} 轮动了不能动的文件：{'、'.join(bad)}。没有跑验收命令，停下来问主人。")
        return 3
    names, patch = changes(wt, c["base"])
    first = not names  # 一个文件都没改，这是在判基线，不占轮次
    d = folder(a.name) / ("baseline" if first else f"round-{n:02d}")
    d.mkdir(parents=True, exist_ok=True)
    (d / "diff.patch").write_text(patch)
    try:
        r = subprocess.run(["/bin/bash", "-c", c["check"]], cwd=wt, capture_output=True, text=True, timeout=a.timeout, env={**os.environ, **BROWSER})
        code, out = r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        code, out = 124, f"{(e.stdout or b'').decode('utf-8', 'replace') if isinstance(e.stdout, bytes) else e.stdout or ''}\n超过 {a.timeout} 秒，算不通过"
    (d / "check.log").write_text(out)
    after = touched(wt, c)
    result = "作废" if after else "通过" if code == 0 else "不通过"
    note(a.name, kind="baseline" if first else "judge", round=0 if first else n, result=result, exit=code, changed=len(names), commit=git(wt, "rev-parse", "HEAD").strip()[:12], why="验收过程改了受保护文件" if after else None)
    tail = "\n".join(out.strip().splitlines()[-15:])
    if deps(wt): print("依赖目录没查，以 CI 为准")
    if first:
        print(f"基线：{result}（退出码 {code}）。" + ("没改就通过，说明验收没测到点上，重写命令。" if result == "通过" else "看一眼失败的原因是不是要修的那件事，不是就先修环境或命令。") + f"\n{tail}")
    else:
        eye = [f for f in names if f in c.get("allow", [])]
        if eye: print(f"主人点头才放行的文件动过，先亲眼看 diff：{'、'.join(eye)}")
        if sway := [f for f in names if SWAY.search(f) and f not in eye]: print(f"这些配置也左右得了验收，先亲眼看 diff：{'、'.join(sway)}")
        print(f"第 {n} 轮：{result}（退出码 {code}，改动 {len(names)} 个文件）\n交给评审的材料：{d}/diff.patch、{d}/check.log\n{tail}")
    return {"通过": 0, "不通过": 1, "作废": 3}[result]


def review(a):
    n = sum(r["kind"] == "judge" for r in ledger(a.name))
    try:
        text = pathlib.Path(a.file).read_text()
        got = json.loads(text[text.index("{"):text.rindex("}") + 1])
        if not isinstance(got["goal_met"], bool): raise ValueError("goal_met 只认 true 和 false")
        row = {"score": int(got["score"]), "met": got["goal_met"], "evidence": got["evidence"], "cause": got.get("cause", ""), "lesson": got["lesson"]}
        if not 0 <= row["score"] <= 100 or not row["evidence"]:
            raise ValueError("分数越界或没有证据")
    except (ValueError, KeyError, TypeError, OSError) as e:
        note(a.name, kind="review", round=n, result="未评", why=str(e)[:120])
        print(f"评审结果读不出来，记成「未评」，不算通过：{e}。换个新会话重评一次。")
        return 1
    note(a.name, kind="review", round=n, result="已评", **row)
    print(f"第 {n} 轮评审：{row['score']} 分，目标{'达到' if row['met'] else '没达到'}")


def spent(worktree, since):
    """按这个工作目录的 Claude Code 会话记录算钱。同一条消息只算一次。"""
    base = pathlib.Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", str(pathlib.Path(worktree).expanduser().resolve()))
    seen, unknown = {}, set()
    for f in base.rglob("*.jsonl"):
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


def decide(c, rows, now):
    """只看账本：(结论, 理由)。"""
    judges, red = [r for r in rows if r["kind"] == "judge"], any(r["kind"] == "baseline" and r["result"] == "不通过" for r in rows)
    if any(r["kind"] == "baseline" and r["result"] == "通过" for r in rows[-1:]):
        return "停", "没改之前就通过了，验收没测到点上，重写命令再立契约"
    if not judges:
        return "继续", "基线不通过，可以派 worker" if any(r["kind"] == "baseline" for r in rows) else "还没判过基线。先在没改过的工作目录上判一次，应该不通过"
    last = judges[-1]
    reviews = {r["round"]: r for r in rows if r["kind"] == "review"}
    if last["result"] == "作废":
        return "停", f"第 {last['round']} 轮作废：{last['why']}"
    got = reviews.get(last["round"])
    if last["result"] == "通过" and got and got["result"] == "已评" and got["score"] >= PASS_SCORE and got["met"]:
        if not red: return "停", "基线没红过：在没改过的代码上判一次，不通过才说明验收测到了点上"
        return "达标", f"验收命令通过，评审 {got['score']} 分并确认目标达到。交给主人合并"
    usd = max([r["total"] for r in rows if r["kind"] == "cost" and "total" in r], default=0) + sum(r.get("add", 0) for r in rows if r["kind"] == "cost")
    if len(judges) >= c["rounds"]:
        return "停", f"到了 {c['rounds']} 轮上限"
    if usd >= c["usd"]:
        return "停", f"花到 {usd:.2f} 美元，上限 {c['usd']}"
    if c["until"] and now >= dt.datetime.fromisoformat(c["until"]):
        return "停", f"到了截止时间 {c['until']}"
    tail = [r["result"] for r in judges[-3:]]
    if len(tail) == 3 and set(tail) == {"不通过"}:
        return "停", "连续 3 轮验收命令不通过，换思路或问主人"
    scores = [reviews[j["round"]]["score"] for j in judges if reviews.get(j["round"], {}).get("result") == "已评"]
    if len(scores) >= 4:
        a, b, x, y = scores[-4:]
        if (a - b) * (b - x) < 0 and (b - x) * (x - y) < 0 and min(abs(a - b), abs(b - x), abs(x - y)) >= 5:
            return "停", f"分数来回摆动：{scores[-4:]}"
        if max(scores[-3:]) <= max(scores[:-3]):
            return "停", f"最近 3 轮没超过之前的最高分 {max(scores[:-3])}"
    if last["result"] == "通过" and (not got or got["result"] == "未评"):
        return "继续", "验收命令过了，还差评审：开新会话评一次"
    return "继续", f"第 {last['round']} 轮{last['result']}" + (f"，评审 {got['score']} 分" if got and got["result"] == "已评" else "") + f"，已花 {usd:.2f} 美元"


def next_(a):
    c, _ = load(a.name)
    rows = ledger(a.name)
    verdict, why = decide(c, rows, dt.datetime.now())
    print(f"{verdict}：{why}")
    lessons = [f"第 {r['round']} 轮：{r['lesson']}" for r in rows if r["kind"] == "review" and r.get("lesson")][-5:]
    if verdict == "继续" and lessons:
        print("带给下一轮的教训：\n" + "\n".join("- " + x for x in lessons))
    return {"达标": 0, "继续": 0, "停": 2}[verdict]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("new"); q.add_argument("name")
    for x in ("repo", "base", "goal", "out", "check"): q.add_argument("--" + x, required=True)
    q.add_argument("--protect", action="append", default=[]); q.add_argument("--rounds", type=int, default=10); q.add_argument("--usd", type=float, default=40); q.add_argument("--until")
    q = s.add_parser("recheck"); q.add_argument("name"); q.add_argument("--why", required=True); q.add_argument("--allow", action="append", default=[]); q.add_argument("--out"); q.add_argument("--usd", type=float); q.add_argument("--rounds", type=int)
    q = s.add_parser("fence"); q.add_argument("--worktree", required=True); q.add_argument("--allow-claude", action="store_true")
    q = s.add_parser("judge"); q.add_argument("name"); q.add_argument("--worktree", required=True); q.add_argument("--digest", required=True); q.add_argument("--timeout", type=int, default=900)
    q = s.add_parser("review"); q.add_argument("name"); q.add_argument("--file", required=True)
    q = s.add_parser("cost"); q.add_argument("name"); g = q.add_mutually_exclusive_group(required=True); g.add_argument("--worktree"); g.add_argument("--usd", type=float)
    q = s.add_parser("next"); q.add_argument("name")
    a = p.parse_args()
    sys.exit({"new": new, "recheck": recheck, "fence": fence, "judge": judge, "review": review, "cost": cost, "next": next_}[a.cmd](a) or 0)
