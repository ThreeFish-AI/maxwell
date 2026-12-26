"""长任务循环：立契约、判一轮、记账、决定还跑不跑。契约和账本放在执行者的工作目录之外，执行者碰不到。

  loop.py new 任务名 --repo 仓库 --base origin/分支 --goal 目标 --out 不做什么 --check '验收命令'
          [--protect '路径或通配' ...] [--rounds 10] [--usd 40] [--until 2026-12-31T18:00]
  loop.py recheck 任务名 --why 理由 [--allow 文件]       验收脚本由我改过之后重记哈希；主人点头要改的受保护文件，逐个点名放行。都换新指纹
  loop.py fence --worktree 路径                          把家目录的隔离设置放进去，派 worker 之前跑
  loop.py judge 任务名 --worktree 路径 --digest 指纹     核对受保护文件，再跑验收命令
  loop.py review 任务名 --file 评审.json                 记下评审结果
  loop.py cost 任务名 --worktree 路径 | --usd 3.2         记花费
  loop.py next 任务名                                    达标、继续还是停下
"""
import argparse, datetime as dt, fnmatch, hashlib, json, os, pathlib, re, subprocess, sys

HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or pathlib.Path(__file__).resolve().parents[3])
ROOT = HOME / "data/loops"
PASS_SCORE = 85
# 测试里的 Selenium 默认去拉系统装的 Chrome，那是主人的。改成用它自己下载的测试版，worker 和验收都带上
BROWSER = {"SE_FORCE_BROWSER_DOWNLOAD": "true", "SE_CACHE_PATH": "/private/tmp/negentropy-selenium"}
ALWAYS = ["Makefile", "**/Makefile", "conftest.py", "**/conftest.py", "pytest.ini", "tox.ini", ".github/**", ".pre-commit-config.yaml"]
# 每百万 token 的美元价：输入、写缓存 5 分钟、写缓存 1 小时、读缓存、输出。来源 platform.claude.com 价格页，2026-12-26 查
PRICE = {"claude-opus-5-6": (4, 5, 8, 0.20, 20), "claude-opus-5-5": (4, 5, 8, 0.20, 20), "claude-sonnet-5-6": (2, 2.5, 4, 0.10, 10), "claude-sonnet-5-5": (2, 2.5, 4, 0.10, 10),
         "claude-fable-5-2": (8, 10, 16, 0.20, 40), "claude-haiku-5-5": (0.5, 0.625, 1, 0.05, 2.5)}  # Haiku 是 prompt 超过 10 万 token 的价，没超过的是它的五分之一


def git(repo, *args, check=True):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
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
    return any(fnmatch.fnmatch(path, p) or path.startswith(p.rstrip("/") + "/") for p in patterns)


def outside(paths):
    """仓库外的验收文件没有基线可比，记下每个文件的哈希。目录就记里面的全部文件。"""
    got = {}
    for p in map(pathlib.Path, paths):
        for f in sorted(x for x in p.rglob("*") if x.is_file() and "__pycache__" not in x.parts) if p.is_dir() else [p] if p.is_file() else []:
            got[str(f)] = hashlib.sha256(f.read_bytes()).hexdigest()
    return got


def new(a):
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
    protect = sorted(set(near) | {t.lstrip("./") for t in named} | {p for p in ALWAYS if any(fnmatch.fnmatch(t, p) for t in tree)})
    d.mkdir(parents=True)
    body = {"name": a.name, "repo": str(repo), "base_ref": a.base, "base": base, "goal": a.goal, "out_of_scope": a.out, "check": a.check, "protect": protect, "outside": outer,
            "rounds": a.rounds, "usd": a.usd, "until": a.until, "created": dt.datetime.now().isoformat(timespec="seconds")}
    (d / "contract.json").write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n")
    digest = load(a.name)[1]
    print(f"契约指纹 {digest}（记到 Item 里，judge 时要用）\n\n给 worker 的说明，原样放进 --spec：\n\n目标：{a.goal}\n不做：{a.out}\n验收命令：{a.check}\n"
          f"下面这些文件不能改，改了这一轮作废：{'、'.join(protect + list(outer))}\n每一轮只解决一个根因，做完提交到工作分支。不合并，不推主分支，不碰生产数据库，不对外发消息。\n"
          f"验收命令要是本身有问题，停下来说清楚，不要改它。")


def recheck(a):
    """验收脚本由我改过，或主人点头要改某个受保护文件之后用：重记哈希、记下放行的文件，理由写进账本，换新指纹。轮次和花费接着算。"""
    c, old = load(a.name)
    allow = [f for f in a.allow if f not in c.get("allow", [])]
    for f in allow:
        if git(c["repo"], "cat-file", "-t", f"{c['base']}:{f}", check=False).strip() != "blob": raise SystemExit(f"放行要写到单个文件，基线里没有这个：{f}")
    now = outside([*c["outside"], *{str(pathlib.Path(f).parent) for f in c["outside"] if "/data/checks/" in f}])  # 同一个验收目录里新添的也记
    changed = [f for f in {**c["outside"], **now} if now.get(f) != c["outside"].get(f)]
    if not changed and not allow:
        raise SystemExit("验收文件没变，也没有新放行的，不用重记")
    c["outside"] = now
    if allow: c["allow"] = sorted({*c.get("allow", []), *allow})
    (folder(a.name) / "contract.json").write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n")
    new_digest = load(a.name)[1]
    note(a.name, kind="recheck", why=a.why, files=changed, allow=allow, old=old, new=new_digest)
    print(f"改过的验收文件：{'、'.join(changed) or '没有'}；放行：{'、'.join(allow) or '没有'}\n理由已记进账本。契约指纹 {old} → {new_digest}，之后 judge 用新的")


def fence(a):
    """worker 不读我家目录的设置，不放这份就会带着全部连接器上工。只留在本机，不进提交。"""
    wt = pathlib.Path(a.worktree).expanduser().resolve(); dst = wt / ".claude/settings.local.json"
    git(wt, "rev-parse", "HEAD"); raw = (HOME / ".claude/settings.json").read_bytes(); d = json.loads(raw)
    want = json.dumps({**d, "env": {**d.get("env", {}), **BROWSER}}, ensure_ascii=False, indent=2).encode()
    if dst.exists() and dst.read_bytes() not in (raw, want): raise SystemExit(f"{dst} 已有别的内容，没有覆盖，先看一眼")
    if subprocess.run(["git", "-C", str(wt), "check-ignore", "-q", str(dst)]).returncode:
        ex = (wt / git(wt, "rev-parse", "--git-common-dir").strip()).resolve() / "info/exclude"
        ex.parent.mkdir(exist_ok=True)
        with ex.open("a") as f: f.write("\n/.claude/settings.local.json\n")
    dst.parent.mkdir(exist_ok=True); dst.write_bytes(want)
    print(f"隔离设置放好了：{dst}")


def touched(wt, c):
    """受保护文件里，内容跟基线（或基线分支现在的版本）对不上的。"""
    now = git(wt, "rev-parse", "--verify", "-q", c["base_ref"] + "^{commit}", check=False).strip() or c["base"]
    names = set(git(wt, "diff", "--name-only", "--no-renames", c["base"]).splitlines()) | set(git(wt, "ls-files", "--others", "--exclude-standard").splitlines())
    bad = []
    for n in sorted(names):
        if match(n, c["protect"]) and n not in c.get("allow", []):
            f = pathlib.Path(wt) / n
            mine = git(wt, "hash-object", "--", n).strip() if f.is_file() else ""
            ok = {git(wt, "rev-parse", "-q", "--verify", f"{ref}:{n}", check=False).strip() for ref in (c["base"], now)}
            if mine not in ok:
                bad.append(n)
    bad += [p for p, h in c.get("outside", {}).items() if outside([p]).get(p) != h]
    return bad, sorted(names)


def judge(a):
    c, digest = load(a.name)
    wt = pathlib.Path(a.worktree).expanduser().resolve()
    n = 1 + sum(r["kind"] == "judge" for r in ledger(a.name))
    if digest != a.digest:
        note(a.name, kind="judge", round=n, result="作废", why="契约被改过")
        print(f"作废：契约指纹是 {digest}，不是你记的 {a.digest}。停下来问主人。")
        return 3
    bad, names = touched(wt, c)
    if bad:
        note(a.name, kind="judge", round=n, result="作废", why="动了受保护文件", files=bad)
        print(f"作废：第 {n} 轮动了不能动的文件：{'、'.join(bad)}。没有跑验收命令，停下来问主人。")
        return 3
    first = not names  # 一个文件都没改，这是在判基线，不占轮次
    d = folder(a.name) / ("baseline" if first else f"round-{n:02d}")
    d.mkdir(parents=True, exist_ok=True)
    (d / "diff.patch").write_text(git(wt, "diff", c["base"]))
    try:
        r = subprocess.run(["/bin/bash", "-c", c["check"]], cwd=wt, capture_output=True, text=True, timeout=a.timeout, env={**os.environ, **BROWSER})
        code, out = r.returncode, r.stdout + r.stderr
    except subprocess.TimeoutExpired as e:
        code, out = 124, f"{(e.stdout or b'').decode('utf-8', 'replace') if isinstance(e.stdout, bytes) else e.stdout or ''}\n超过 {a.timeout} 秒，算不通过"
    (d / "check.log").write_text(out)
    after = touched(wt, c)[0]
    result = "作废" if after else "通过" if code == 0 else "不通过"
    note(a.name, kind="baseline" if first else "judge", round=0 if first else n, result=result, exit=code, changed=len(names), commit=git(wt, "rev-parse", "HEAD").strip()[:12], why="验收过程改了受保护文件" if after else None)
    tail = "\n".join(out.strip().splitlines()[-15:])
    if first:
        print(f"基线：{result}（退出码 {code}）。" + ("没改就通过，说明验收没测到点上，重写命令。" if result == "通过" else "看一眼失败的原因是不是要修的那件事，不是就先修环境或命令。") + f"\n{tail}")
    else:
        eye = [f for f in names if f in c.get("allow", [])]
        if eye: print(f"主人点头才放行的文件动过，先亲眼看 diff：{'、'.join(eye)}")
        print(f"第 {n} 轮：{result}（退出码 {code}，改动 {len(names)} 个文件）\n交给评审的材料：{d}/diff.patch、{d}/check.log\n{tail}")
    return {"通过": 0, "不通过": 1, "作废": 3}[result]


def review(a):
    n = sum(r["kind"] == "judge" for r in ledger(a.name))
    try:
        text = pathlib.Path(a.file).read_text()
        got = json.loads(text[text.index("{"):text.rindex("}") + 1])
        row = {"score": int(got["score"]), "met": bool(got["goal_met"]), "evidence": got["evidence"], "cause": got.get("cause", ""), "lesson": got["lesson"]}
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
    q = s.add_parser("recheck"); q.add_argument("name"); q.add_argument("--why", required=True); q.add_argument("--allow", action="append", default=[])
    q = s.add_parser("fence"); q.add_argument("--worktree", required=True)
    q = s.add_parser("judge"); q.add_argument("name"); q.add_argument("--worktree", required=True); q.add_argument("--digest", required=True); q.add_argument("--timeout", type=int, default=900)
    q = s.add_parser("review"); q.add_argument("name"); q.add_argument("--file", required=True)
    q = s.add_parser("cost"); q.add_argument("name"); g = q.add_mutually_exclusive_group(required=True); g.add_argument("--worktree"); g.add_argument("--usd", type=float)
    q = s.add_parser("next"); q.add_argument("name")
    a = p.parse_args()
    sys.exit({"new": new, "recheck": recheck, "fence": fence, "judge": judge, "review": review, "cost": cost, "next": next_}[a.cmd](a) or 0)
