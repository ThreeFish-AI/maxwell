"""每天一次：记技能用量、查上游、备份锁文件、升级、拉个人仓库、清缓存、记版本表、写总结。只用标准库。

  tooling.py             跑一遍，结果在 data/tooling/summary.txt
  tooling.py --dry-run   只读：打印升级、拉取、清缓存会做什么，一个文件都不写
  tooling.py --answer 名字=保留 …   只记主人对「建议删除」的答复，不跑每天的流程

本机文件，不进仓库：data/tooling/repos.txt 一行一个要拉的仓库；data/tooling/skip-prefixes.txt 一行一个路径或网址前缀，命中的只数个数；
data/tooling/remove-answers.json 记着建议删除的每个候选哪天问过、主人答了什么：问过的不再问。
外部命令的报错只记退出码：原文里可能带着网址参数和环境变量的值。
"""
import argparse, datetime as dt, json, mmap, os, pathlib, re, shutil, subprocess, sys, tempfile, time, urllib.parse

ROOT = pathlib.Path(os.environ.get("MAXWELL_HOME") or pathlib.Path(__file__).resolve().parents[3])
DATA = ROOT / "data/tooling"
PROJECTS = pathlib.Path.home() / ".claude/projects"
SKILLS = pathlib.Path.home() / ".claude/skills"
PLUGINS = pathlib.Path.home() / ".claude/plugins"
CONFIG = pathlib.Path.home() / ".claude.json"
AGENTS = pathlib.Path.home() / ".agents/skills"
LOCK = pathlib.Path.home() / ".agents/.skill-lock.json"
ORCA = os.environ.get("ORCA_CLI_COMMAND") or "orca"
RECENT, STALE, LEARN, TRASH_DAYS, BACKUPS, VERSIONS, ASK_AGAIN = 30, 90, 7, 30, 7, 2, 30  # 天、天、天、天、份、个、天
NAME = re.compile(r"[^\W_][\w.:-]{0,99}")  # 能当命令参数和目录名的技能名
RUNNERS, YES = ("npx", "uvx", "bunx"), ("-y", "--yes", "-q", "--quiet", "--prefer-offline", "--prefer-online", "-p", "--package", "--from")
PACKAGE = re.compile(r"(@[a-z0-9~][\w.~-]*/)?[A-Za-z0-9][\w.-]*(\[[\w,.-]+\])?((@|==)[\w.^~-]+)?")
SECRET = re.compile(r"(?i)key|token|secret|password")
ANSWERS = ("保留", "删除", "没回")  # 主人对「建议删除」能给的答复
LOCKED = re.compile(r"(?i)waiting for (the |cache )?lock")  # uv 报错里的这一句：缓存锁被别的 uv 占着
KINDS = ("技能", "插件", "MCP")  # 版本表按这个先后排，再按名字


def run(*cmd, timeout=600, env=None):
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "DISABLE_TELEMETRY": "1", "DO_NOT_TRACK": "1", **(env or {})}
    try: return subprocess.run(cmd, cwd=pathlib.Path.home(), env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired: return subprocess.CompletedProcess(cmd, 124, "", "")
    except OSError: return subprocess.CompletedProcess(cmd, 127, "", "")


def why(r): return {124: "超时", 127: "找不到命令"}.get(r.returncode, f"退出码 {r.returncode}")


def load(f, default):
    """没有这个文件回 default；有但读不懂就抛 ValueError，不当成空的。"""
    try: x = json.loads(f.read_text())
    except FileNotFoundError: return default
    if not isinstance(x, dict): raise ValueError(f.name)
    return x


def save(f, text):
    f = pathlib.Path(os.path.realpath(f)); f.parent.mkdir(parents=True, exist_ok=True)
    part = f.with_name(f.name + ".part"); part.write_text(text); part.replace(f)


def short(p):
    home, p = os.path.realpath(pathlib.Path.home()), os.path.realpath(p)  # macOS 的 /var 链到 /private/var，两边都按真实路径比
    return "~" + p[len(home):] if p == home or p.startswith(home + os.sep) else p


def scrub(s):
    """网址里的账号、参数、锚点去掉。"""
    s = str(s or "")
    if "://" not in s: return s.split("?")[0]
    u = urllib.parse.urlsplit(s)
    return urllib.parse.urlunsplit((u.scheme, u.netloc.rpartition("@")[2], u.path, "", ""))


def since(day, today): return (today - dt.date.fromisoformat(day)).days


def hops(path):
    """软链接每一跳指到哪，加上真实路径。"""
    p, out = pathlib.Path(path), [str(path)]
    for _ in range(20):
        if not p.is_symlink(): break
        p = pathlib.Path(os.path.normpath(p.parent / os.readlink(p))); out.append(str(p))
    return out + [os.path.realpath(path)]


class Company:
    """公司相关的只数个数。认法只有一个：路径或网址以清单里某一行开头。"""

    def __init__(self):
        f = DATA / "skip-prefixes.txt"
        self.missing, self.prefixes, self.seen = not f.is_file(), set(), set()
        for line in [] if self.missing else f.read_text().splitlines():
            if not (line := line.strip()) or line.startswith("#"): continue
            p = os.path.expanduser(line); self.prefixes.add(p)
            if os.path.isabs(p): self.prefixes.add(os.path.realpath(p) + ("/" if p.endswith("/") else ""))

    def hit(self, key, *values):
        found = any(str(v).startswith(p) for v in values if v for p in self.prefixes)
        if found: self.seen.add(key)
        return found


# ---------- 1 用量 ----------

def loads(f, limit=None):
    """一份会话记录里 Skill 工具的每次加载：(技能名, 调用 id, 时间戳秒)。只认前 limit 个字节里写完了的行，别的内容一概不取。"""
    try:
        with f.open("rb") as fh, mmap.mmap(fh.fileno(), 0, access=mmap.ACCESS_READ) as m:
            limit = len(m) if limit is None else min(limit, len(m))
            whole = limit == len(m) or m[limit:limit + 1] == b"\n"  # 扫完为止，或者后来接上的正好是换行：边上的那行是写完的
            end_of_lines = limit + 1 if whole and limit < len(m) else limit if whole else m.rfind(b"\n", 0, limit) + 1  # 不然最后一行没写完，不算
            at = m.find(b'"Skill"', 0, end_of_lines)
            while at >= 0:
                end = m.find(b"\n", at, end_of_lines); end = end_of_lines if end < 0 else end
                try:
                    o = json.loads(m[m.rfind(b"\n", 0, at) + 1:end])
                    when = dt.datetime.fromisoformat(o["timestamp"].replace("Z", "+00:00")).timestamp()
                    for b in o["message"]["content"] if o.get("type") == "assistant" else []:
                        if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Skill":
                            name = str(b["input"]["skill"]).lstrip("/")
                            if re.fullmatch(r"[\w.:/-]{1,100}", name): yield name, str(b["id"]), when
                except (ValueError, KeyError, TypeError, AttributeError): pass  # 半行、别的格式
                at = m.find(b'"Skill"', end, end_of_lines)
    except (OSError, ValueError): return  # 空文件 mmap 不了


def usage(now):
    """第一次全扫，以后只扫上次开扫之后改过的文件，只数上次开扫之后的调用。存下来的只有技能名、次数、日期。
    续上的会话会把之前的记录原样带进新文件：同一次调用按调用 id 在这一轮里只数一回，早于上次开扫的在那一轮就滤掉了。"""
    today = dt.date.fromtimestamp(now)
    u = load(DATA / "usage.json", {})
    last, skills, seen, oldest = u.get("scanned", 0), u.setdefault("skills", {}), set(), now
    files = []
    for f in PROJECTS.rglob("*.jsonl"):
        try: st = f.stat()
        except OSError: continue
        if st.st_mtime >= last: files.append((f, st.st_size))  # 先记下每个文件多大，等下只读这么多：扫的那会儿还在写的，留给下次
    for f, size in files:
        for name, key, when in loads(f, size):
            if key in seen or last and when < last: continue  # 只数上次开扫之后的
            seen.add(key); day = dt.date.fromtimestamp(when).isoformat()
            s = skills.setdefault(name, {"count": 0, "last": day, "days": {}})
            s["count"] += 1; s["last"] = max(s["last"], day); s["days"][day] = s["days"].get(day, 0) + 1
            oldest = min(oldest, when)
    for s in skills.values(): s["days"] = {d: n for d, n in s["days"].items() if since(d, today) <= RECENT}
    u.setdefault("started", today.isoformat())  # 开始记的那天
    u.setdefault("since", dt.date.fromtimestamp(oldest).isoformat())  # 记录往前够到哪天：最早一次调用
    u["scanned"] = now
    return u


def used(u, today, names):
    """这几个名字合起来：最后用的日期、近 30 天次数。"""
    got = [u["skills"][n] for n in names if n in u["skills"]]
    return max((s["last"] for s in got), default=""), sum(n for s in got for d, n in s["days"].items() if since(d, today) <= RECENT)


# ---------- 2 查 ----------

def check():
    """回 {技能名: 那一行}；整个没查成回 None 和原因。有落后的时候 skills 退出码是 1，所以只看输出。"""
    r = run("npx", "--yes", "skills", "check", "-g", "--json")
    try: return {x["name"]: x for x in json.loads(r.stdout)}, ""
    except (ValueError, KeyError, TypeError): return None, why(r)


def upstream_state(row):
    if not row: return "没查上游"
    if row.get("status") == "up_to_date": return "已最新"
    if row.get("status") in ("outdated", "missing"): return "落后"
    say = f"{row.get('reason')} {row.get('error')}"
    return "上游没了" if "Deleted upstream" in say or "No longer in" in say else "没查上游"


def inventory(lock, company):
    """装着的技能：锁文件里的，加两个技能目录里的。回 {名字: (锁里那条, [目录])}。"""
    found = {}
    for root in (SKILLS, AGENTS):
        for d in sorted(root.iterdir()) if root.is_dir() else []:
            if not d.name.startswith(".") and (d.is_dir() or d.is_symlink()): found.setdefault(d.name, []).append(d)
    out = {}
    for name in sorted({*found, *lock}):
        entry, paths = lock.get(name) or {}, found.get(name, [])
        if not entry and not present(paths): continue  # 不在锁文件里、又没有 SKILL.md 的目录不是技能（比如装同步技能用的那个目录），不列
        if not company.hit(("技能", name), *(h for p in paths for h in hops(p)), entry.get("source"), entry.get("sourceUrl")): out[name] = (entry, paths)
    return out


def present(paths): return any((p / "SKILL.md").is_file() for p in paths)


def busy():
    """名下自己的工作区里，除自己以外有没有会话在跑。没有回空串，否则回原因；读不到、看不懂都算有。
    Bot 的会话不算：Bot 自己的工作区、Bot 派出去的活（公司仓库里的也在里面）不等这个脚本，worktree 里带着 bot 名。"""
    r = run(ORCA, "worktree", "ps", "--limit", "1000", "--json", timeout=60)
    mine, pane, n = os.environ.get("ORCA_AGENT_SESSION_ID"), os.environ.get("ORCA_PANE_KEY"), 0
    try:
        got = json.loads(r.stdout)["result"]
        if r.returncode or got.get("truncated") or got.get("hostScope", {}).get("omittedHostIds"): return f"orca worktree ps 看不全（{why(r)}），当作有 worker 在跑"
        for w in got["worktrees"]:
            if w.get("bot") or w.get("botHome") or w.get("botOwner"): continue  # Bot 的会话：不等它
            for a in w["agents"]:
                if mine and mine in str(a.get("orcaSessionId")) or pane and a.get("paneKey") == pane: continue
                n += a["state"] != "done"
            n += not w["agents"] and w["status"] == "working"
    except (ValueError, KeyError, TypeError, AttributeError): return f"orca worktree ps 读不出来（{why(r)}），当作有 worker 在跑"
    return "有 worker 在跑" if n else ""


# ---------- 3、4 备份和升级 ----------

def backup():
    if not LOCK.is_file(): return None
    f = DATA / "lock-backups" / f"skill-lock-{dt.datetime.now():%Y%m%d-%H%M%S-%f}.json"
    f.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(LOCK, f)
    for old in sorted(f.parent.glob("skill-lock-*.json"))[:-BACKUPS]: old.unlink()
    return f


def upgrade(name, paths, kept):
    """升一个。回 (升成了没有, 要写进总结的行)。SKILL.md 丢了就把目录和锁文件里那一条放回去。"""
    with tempfile.TemporaryDirectory(prefix="tooling-") as tmp:
        saved = []
        for i, p in enumerate(paths):
            if not present([p]): continue
            copy = pathlib.Path(tmp) / str(i); shutil.copytree(p, copy, symlinks=True)
            saved.append((p, os.readlink(p) if p.is_symlink() else None, copy))
        r = run("npx", "--yes", "skills", "update", name, "-g", "-y")
        said = [f"失败：升级 {name}（{why(r)}）"] if r.returncode else []
        lost = [s for s in saved if not present([s[0]])]
        if not lost: return not said, said
        try:
            for p, link, copy in sorted(lost, key=lambda s: s[1] is not None):  # 先放实目录，再接软链接
                if link is not None and not p.is_symlink() and not p.exists(): os.symlink(link, p)
                if not present([p]): shutil.copytree(copy, os.path.normpath(p.parent / link) if link is not None else p, symlinks=True, dirs_exist_ok=True)
            now, old = load(LOCK, {"skills": {}}), load(kept, {"skills": {}})
            if name in old["skills"]:
                now.setdefault("skills", {})[name] = old["skills"][name]; save(LOCK, json.dumps(now, ensure_ascii=False, indent=2) + "\n")
            return False, [f"恢复了 {name}：升完 SKILL.md 不在，放回了升级前的那份，没升成", *said]  # 放回的是旧的那份，不算升成，按失败停下
        except (OSError, shutil.Error, ValueError, KeyError) as e: return False, [*said, f"失败：{name} 的 SKILL.md 丢了，没恢复成（{type(e).__name__}）"]


# ---------- 5 拉 ----------

def git(repo, *args): return run("git", "--no-optional-locks", "-C", str(repo), *args)


def listed(company):
    """repos.txt 里的仓库。清单里没有的一律不碰。"""
    f = DATA / "repos.txt"
    for line in f.read_text().splitlines() if f.is_file() else []:
        if not (line := line.strip()) or line.startswith("#"): continue
        p = pathlib.Path(os.path.expanduser(line))
        if not company.hit(("仓库", line), *hops(p)): yield line, p


def unready(p):
    """不能拉的原因；能拉回空串。"""
    if not p.is_absolute() or not (p / ".git").exists(): return "不是仓库根目录"
    if git(p, "symbolic-ref", "-q", "HEAD").returncode: return "不在分支上"
    r = git(p, "status", "--porcelain")
    if r.returncode: return f"读不出状态（{why(r)}）"
    return "工作区不干净" if r.stdout.strip() else ""


def pull(line, p):
    """line 是清单里写的那一行，总结里照它写；p 是展开后的路径。"""
    if reason := unready(p): return f"跳过仓库 {line}：{reason}"
    old = git(p, "rev-parse", "HEAD").stdout.strip()
    r = git(p, "pull", "--ff-only")
    if r.returncode: return f"跳过仓库 {line}：拉取报错（{why(r)}），没有强行合"
    return f"拉了 {line}：进了 {git(p, 'rev-list', '--count', f'{old}..HEAD').stdout.strip() or '?'} 个提交"


# ---------- 6 清 ----------

def size(d): return sum(os.lstat(os.path.join(top, f)).st_size for top, _, files in os.walk(d) for f in files)


def mb(n): return f"{n / 1e6:.1f} MB"


def old_trash(now):
    trash = SKILLS / ".trash"
    if trash.is_symlink() or not trash.is_dir(): return []
    return [d for d in sorted(trash.iterdir()) if d.is_dir() and not d.is_symlink() and now - d.stat().st_mtime > TRASH_DAYS * 86400]


def in_use(version):
    """Claude Code 在版本目录里按进程号放记号。进程还在，或记号看不懂，都算在用。"""
    mark = version / ".in_use"
    if not mark.exists(): return False
    if not mark.is_dir() or not any(mark.iterdir()): return True
    for m in mark.iterdir():
        if not m.name.isdigit() or int(m.name) <= 0: return True
        try: os.kill(int(m.name), 0); return True
        except ProcessLookupError: pass
        except PermissionError: return True
    return False


def old_plugins():
    """cache/<市场>/<插件>/ 下没装着、没人用的版本，每个插件留最近 2 个。清单读不懂就抛，一个不删。"""
    got = load(PLUGINS / "installed_plugins.json", {}).get("plugins")
    if not got: return []  # 一份装着的清单都没有：说不出哪些没装着，一个不删
    keep = [os.path.realpath(e["installPath"]) for entries in got.values() for e in entries]
    markets = {k.rpartition("@")[2] for k in got} | set(load(PLUGINS / "known_marketplaces.json", {}))
    cache, out = PLUGINS / "cache", []
    within = lambda a, b: a == b or a.startswith(b + os.sep)
    for market in sorted(markets):
        top = cache / market
        if market in ("", ".", "..") or os.sep in market or cache.is_symlink() or top.is_symlink() or not top.is_dir(): continue
        for plugin in sorted(top.iterdir()):
            if plugin.is_symlink() or not plugin.is_dir(): continue
            free = [v for v in plugin.iterdir() if v.is_dir() and not v.is_symlink() and not any(within(k, r) or within(r, k) for r in [os.path.realpath(v)] for k in keep)]
            free = [v for v in free if not in_use(v)]  # 在用的先摘出去，不占「留最近 2 个」的名额
            free.sort(key=lambda v: v.stat().st_mtime, reverse=True)
            out += free[VERSIONS:]
    return out


def clean(now, dry):
    lines = []
    for label, find in (("回收站", lambda: old_trash(now)), ("插件旧版本", old_plugins)):
        try:
            dirs, freed = find(), 0
            for d in dirs:
                n = size(d)
                if not dry: shutil.rmtree(d)
                freed += n
            lines.append(f"{'会删' if dry else '清'}{label}：{len(dirs)} 个目录，{mb(freed)}")
            if dry: lines += [f"  {short(d)}" for d in dirs]
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e: lines.append(f"失败：清{label}（{type(e).__name__}），剩下的没删")
    for label, cmd, pattern, env in (("uv 缓存", ("uv", "cache", "prune"), r"Removed [^\n]*", {"UV_LOCK_TIMEOUT": "60"}), ("npm 缓存", ("npm", "cache", "verify"), r"Content garbage-collected: [^\n]*", None)):
        if dry: lines.append(f"会跑 {' '.join(cmd)}"); continue
        r = run(*cmd, env=env)
        found = re.search(pattern, r.stdout + r.stderr)
        if r.returncode and LOCKED.search(r.stderr): lines.append(f"清 {label}：缓存忙，这次没清")  # 等缓存锁等到头：别的 uv 正占着，不算失败，也不硬抢
        else: lines.append(f"失败：清 {label}（{why(r)}）" if r.returncode else f"清 {label}：{found[0].strip() if found else '没有要清的'}")
    return lines


# ---------- 7 记 ----------

def row(kind, name, source, installed, upstream, status, last="", calls=0):
    return {"种类": kind, "名字": name, "来源": source, "装着的": installed, "上游最新": upstream, "状态": status, "最后用": last, "近30天次数": calls}


def version(entry): return ((entry.get("commit") or entry.get("skillFolderHash") or "") or "?")[:7]  # 版本行里的提交号取 7 位


def skill_rows(inv, checked, upgraded, u, today):
    rows, repos = [], {}
    for name, (entry, paths) in inv.items():
        got = checked.get(name) or {}
        if entry:
            installed = (entry.get("commit") or entry.get("skillFolderHash") or "")[:12]
            status = "已最新" if name in upgraded else upstream_state(got)
            new = re.search(r"\.\.\.([0-9a-f]{7,40})", str(got.get("compareUrl")))
            upstream = installed if status == "已最新" else (new[1] if new else str(got.get("latestHash") or ""))[:12]
            source = scrub(entry.get("source"))
        else:
            real = pathlib.Path(os.path.realpath(paths[0]))
            top = next((d for d in (real, *real.parents) if d != pathlib.Path.home() and (d / ".git").exists()), None)
            if top and top not in repos: repos[top] = [r.stdout.strip()[:12] if not r.returncode else "" for r in (git(top, "rev-parse", ref) for ref in ("HEAD", "@{upstream}"))]
            installed, upstream = repos.get(top, ["", ""])
            status, source = "不在锁文件里", short(real)
        if not present(paths): status = "启动失败"  # 连 SKILL.md 都没有，别的状态都谈不上；上游没了由建议删除那一步另看
        rows.append(row("技能", name, source, installed, upstream, status, *used(u, today, [name])))
    return rows


def plugin_rows(company, u, today):
    got, markets = load(PLUGINS / "installed_plugins.json", {}), load(PLUGINS / "known_marketplaces.json", {})
    rows = []
    for key, entries in got.get("plugins", {}).items():
        plugin, _, market = key.partition("@")
        at = markets.get(market, {}).get("source", {})
        source = at.get("repo") or at.get("url") or at.get("path") or ""
        dirs = [e.get("installPath") for e in entries]
        if company.hit(("插件", key), source, *(h for d in dirs if d for h in hops(d))): continue
        installed = "、".join(sorted({f"{e.get('version', '')} {str(e.get('gitCommitSha') or '')[:12]}".strip() for e in entries}))
        ok = all(d and os.path.isdir(d) for d in dirs)  # 装着的目录不在了才算坏；清单文件各插件放的地方不一样，不拿它判
        rows.append(row("插件", key, scrub(source), installed, "", "没查上游" if ok else "启动失败", *used(u, today, [n for n in u["skills"] if n.startswith(plugin + ":")])))
    return rows


def package(args):
    """npx、uvx 要装的包名。包名前面出现不认识的选项就空着：它后面那个值可能是密钥。"""
    for a in args:
        if a in YES: continue
        return "" if a.startswith("-") or not PACKAGE.fullmatch(a) else a
    return ""


def mcp_rows(company):
    rows = []
    for name, c in load(CONFIG, {}).get("mcpServers", {}).items():
        command, args = str(c.get("command") or ""), [str(a) for a in c.get("args") or []]
        words = command.split()
        values = [os.path.expanduser(str(v)) for v in (command, *args, c.get("url"), c.get("cwd")) if v]
        if company.hit(("MCP", name), *values, *(h for v in values if os.path.isabs(v) for h in hops(v))): continue
        kind = c.get("type") if c.get("type") in ("stdio", "http", "sse") else "stdio" if command else "http"
        first = os.path.basename(words[0]) if words else ""
        if "=" in first or SECRET.search(first): first = "***"
        pkg = package(words[1:] + args) if first in RUNNERS else ""
        broken = kind == "stdio" and not (words and shutil.which(os.path.expanduser(words[0])))
        pin = re.search(r"(?<=.)(@|==)([\w.^~-]+)$", pkg)
        rows.append(row("MCP", name, " ".join(x for x in (kind, first, pkg) if x), pin[2] if pin else "", "", "启动失败" if broken else "没查上游", "", None))
    return rows


def candidates(rows, inv, checked, u, today):
    """只写清单，不删。用量记录满 7 天才出。"""
    if since(u["started"], today) < LEARN: return []
    out = []
    for r in rows:
        if r["种类"] != "技能": continue
        entry, paths = inv[r["名字"]]
        why_ = ["上游没了"] if upstream_state(checked.get(r["名字"])) == "上游没了" else []
        if not present(paths): why_.append("SKILL.md 不在")
        if r["最后用"]: quiet = since(r["最后用"], today) > STALE
        else:  # 一次没见过：记录要够到 90 天前，技能装了也超过 90 天
            added = str(entry.get("installedAt") or "")[:10] or min((dt.date.fromtimestamp(os.lstat(p).st_mtime).isoformat() for p in paths), default=today.isoformat())
            quiet = since(u["since"], today) >= STALE and since(added, today) > STALE
        if quiet: why_.append(f"{STALE} 天没调用")
        if why_: out.append({"名字": r["名字"], "理由": why_, "最后用": r["最后用"], "来源": r["来源"]})
    return out


def unasked(gone, today):
    """去掉问过的，回 (还要问的, 要存回去的记录)。每个候选第一次问的那天记在 data/tooling/remove-answers.json，主人答了什么也记在那里：答过的不再问；
    问过却一直没记下答复的（那次提问没送到主人手上），隔 ASK_AGAIN 天再问一回。文件读不懂就抛 ValueError，那天一个都不问。"""
    got, out = load(DATA / "remove-answers.json", {}), []
    for c in gone:
        old = got.get(c["名字"])
        if isinstance(old, dict) and ("答案" in old or since(old["问的"], today) < ASK_AGAIN): continue
        got[c["名字"]] = {"问的": today.isoformat()}; out.append(c)
    return out, got


def answer(pairs):
    """--answer 名字=保留、名字=删除，主人没等到答复的记 名字=没回。写进 data/tooling/remove-answers.json。"""
    try: got = load(DATA / "remove-answers.json", {})
    except ValueError: print("失败：读 data/tooling/remove-answers.json，没记下答复"); return 1
    bad, today = [], dt.date.today().isoformat()
    for pair in pairs:
        name, _, said = pair.partition("=")
        if NAME.fullmatch(name) and said in ANSWERS: got[name] = {**got.get(name, {}), "问的": today, "答的": today, "答案": said}
        else: bad.append(pair)
    if bad: print("没记。要写成 名字=保留、名字=删除 或 名字=没回，不对的有：" + "、".join(bad)); return 2
    save(DATA / "remove-answers.json", json.dumps(got, ensure_ascii=False, indent=1) + "\n"); print(f"记下了 {len(pairs)} 个"); return 0


# ---------- 主流程 ----------

def main(argv=None):
    ap = argparse.ArgumentParser(description="升技能、拉仓库、清缓存、记版本")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--answer", nargs="+", metavar="名字=保留|删除|没回", help="只记主人对建议删除的答复，不跑别的")
    args = ap.parse_args(argv)
    if args.answer: return answer(args.answer)
    dry = args.dry_run
    now = time.time(); today = dt.date.fromtimestamp(now)
    if not dry: save(DATA / "summary.txt", "失败：脚本没跑完\n")  # 中途崩了，读到的不会是昨天那份
    company, lines, failed = Company(), [], False
    u = usage(now)
    if not dry: save(DATA / "usage.json", json.dumps(u, ensure_ascii=False, indent=1))

    try: lock = load(LOCK, {}).get("skills", {})
    except ValueError: lock, failed = {}, True; lines.append("失败：锁文件读不懂")
    checked, reason = check()
    if checked is None: checked, failed = {}, True; lines.append(f"失败：查上游（{reason}）")
    inv = inventory(lock, company)
    targets = [n for n, (e, paths) in inv.items() if e and NAME.fullmatch(n) and upstream_state(checked.get(n)) == "落后"
               and (last := used(u, today, [n])[0]) and since(last, today) <= RECENT]
    kept = None
    if not dry and not failed:
        try: kept = backup()
        except OSError as e: failed = True; lines.append(f"失败：备份锁文件（{type(e).__name__}）")

    wait, upgraded = busy(), []
    if wait: lines.append(f"跳过：{wait}" if wait == "有 worker 在跑" else f"跳过：升级和拉取。{wait}")
    if dry:
        lines += ["第 4 步 升级" + ("（现在真跑会跳过；空闲时是下面这些）" if wait else "") + f"：{len(targets)} 个", *(f"  npx skills update {n} -g -y" for n in targets)]
        lines += ["第 5 步 拉取" + ("（现在真跑会跳过）" if wait else "") + "：",
                  *(f"  跳过仓库 {p}：{why_}" if (why_ := unready(p)) else f"  git -C {p} pull --ff-only" for line, p in listed(company))]
        lines += ["第 6 步 清缓存：", *clean(now, True)]
    else:
        for name in targets if not (failed or wait) else []:
            ok, said = upgrade(name, inv[name][1], kept)
            lines += said
            if not ok: failed = True; break
            upgraded.append(name)
        old = {n: inv[n][0] for n in upgraded}  # 升级前锁文件里的那一条
        lines.insert(0, f"升了 {len(upgraded)} 个" + (f"：{'、'.join(upgraded)}" if upgraded else ""))
        if not (failed or wait): lines += [pull(line, p) for line, p in listed(company)]
        lines += ["跳过：前面有失败，缓存没清"] if failed else clean(now, False)
        if upgraded or failed:
            try: lock = load(LOCK, {}).get("skills", {})
            except ValueError: pass
            inv = {n: (lock.get(n) or e, paths) for n, (e, paths) in inv.items()}
            lines[1:1] = [f"升级 {n}" + (f"（{s}）" if (s := scrub(old[n].get('source'))) else "") + f"：{version(old[n])} → {version(inv[n][0])}" for n in upgraded]  # 真升了的每个一行：旧版本 → 新版本

    rows = skill_rows(inv, checked, upgraded, u, today)
    outside = sum(not inv[r["名字"]][0] for r in rows)
    for label, get in (("插件", lambda: plugin_rows(company, u, today)), ("MCP", lambda: mcp_rows(company))):
        try: rows += get()
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as e: lines.append(f"失败：读{label}清单（{type(e).__name__}）")
    rows.sort(key=lambda r: (KINDS.index(r["种类"]), r["名字"]))
    gone, asked = [] if company.missing else candidates(rows, inv, checked, u, today), 0
    if gone:
        asked = len(gone)
        try: gone, answers = unasked(gone, today)
        except (ValueError, TypeError, KeyError): gone, failed = [], True; lines.append("失败：读 data/tooling/remove-answers.json，今天不出建议删除")
        else:
            if gone and not dry: save(DATA / "remove-answers.json", json.dumps(answers, ensure_ascii=False, indent=1) + "\n")  # 记下今天问了谁；演练不写
    lines += [f"落后 {sum(r['状态'] == '落后' for r in rows)} 个", f"不在锁文件里 {outside} 个", f"坏掉的 {sum(r['状态'] == '启动失败' for r in rows)} 个",
              f"建议删除 {len(gone)} 个" + (f"（问过的 {asked - len(gone)} 个不再问）" if asked > len(gone) else ""), f"公司相关的 {len(company.seen)} 项没看"]
    if company.missing: lines.append("缺 data/tooling/skip-prefixes.txt：认不出公司相关的，建议删除没出（没有公司相关的就建个空文件）")

    if dry: print("\n".join(["只读演练，什么都没改", *lines])); return 0
    save(DATA / "versions.jsonl", "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    save(DATA / "remove-candidates.json", json.dumps(gone, ensure_ascii=False, indent=1) + "\n")
    text = "\n".join([f"{dt.datetime.fromtimestamp(now):%F %H:%M}", *lines]) + "\n"
    save(DATA / "summary.txt", text); print(text, end="")
    return int(failed or any(l.startswith("失败") for l in lines))


if __name__ == "__main__":
    sys.exit(main())
