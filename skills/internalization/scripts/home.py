"""家目录自检和留底：这里不是 Git 仓库，改坏了只能靠这份退。只用标准库。

  home.py doctor                  逐样查，有坏的退出码 1，约 5 秒
  home.py snap --why '改 X'        改 Skill、SOUL.md、MEMORY.md 之前存一份；跟上一份一样就不存，留最近 30 份
  home.py diff [时间戳]            现在跟那一份差在哪，默认最近一份
  home.py restore 时间戳 文件       把一个文件退回那一份；动手前先把现在的存一份
"""
import argparse, datetime as dt, difflib, hashlib, io, json, os, pathlib, re, shutil, subprocess, sys, tarfile, time

HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or pathlib.Path(__file__).resolve().parents[3])
SNAPS = HOME / "data/archive/snapshots"
KEEP = 30
WATCH = ["SOUL.md", "MEMORY.md", "memory", "skills", ".claude/settings.json", ".claude/agents", "data/brief/config", "data/wiki", "data/checks", "data/ledger", "data/private-terms.txt"]
SKIP = re.compile(r"(^|/)(__pycache__|pending|\.DS_Store|\.env[^/]*|credentials[^/]*|secrets\.[^/]*|[^/]*\.(pem|key|p12|pfx|pyc))(/|$)")
ORCA = os.environ.get("ORCA_CLI_COMMAND") or "orca"


# ---------- 留底 ----------

def files(names=WATCH):
    """要留底的文件：相对路径 → 内容。"""
    got = {}
    for name in names:
        p = HOME / name
        for f in sorted(p.rglob("*")) if p.is_dir() else [p]:
            rel = f.relative_to(HOME).as_posix()
            if f.is_file() and not f.is_symlink() and not SKIP.search(rel):
                got[rel] = f.read_bytes()
    return got


def digest(got):
    return hashlib.sha256(b"".join(k.encode() + b"\0" + hashlib.sha256(v).digest() for k, v in sorted(got.items()))).hexdigest()[:12]


def snaps():
    return sorted(SNAPS.glob("*.tar.gz"))


def load(stamp=None):
    pick = [s for s in snaps() if s.name.startswith(stamp or "")]
    if not pick:
        raise SystemExit(f"没有这一份留底：{stamp or '还一份都没有'}")
    with tarfile.open(pick[-1]) as t:
        return pick[-1], {m.name: t.extractfile(m).read() for m in t if m.isfile()}


def snap(why):
    now = files()
    if snaps() and digest(load()[1]) == digest(now):
        print(f"跟上一份一样，没存：{snaps()[-1].name}")
        return snaps()[-1]
    SNAPS.mkdir(parents=True, exist_ok=True)
    slug = re.sub(r"[^\w-]+", "-", why).strip("-")[:40]
    out = SNAPS / f"{dt.datetime.now():%Y%m%d-%H%M%S}{'-' + slug if slug else ''}.tar.gz"
    tmp = out.with_suffix(".part")
    with tarfile.open(tmp, "w:gz") as t:
        for name, body in now.items():
            info = tarfile.TarInfo(name)
            info.size, info.mtime = len(body), int(time.time())
            t.addfile(info, io.BytesIO(body))
    tmp.replace(out)
    for old in snaps()[:-KEEP]:
        old.unlink()
    print(f"存好了：{out.name}，{len(now)} 个文件，{out.stat().st_size / 1000:.0f} KB")
    return out


def diff(stamp):
    name, was = load(stamp)
    now, n = files(), 0
    for rel in sorted(was.keys() | now.keys()):
        a, b = was.get(rel), now.get(rel)
        if a == b: continue
        n += 1
        if a is None or b is None:
            print(f"{'新增' if a is None else '没了'}  {rel}")
            continue
        try:
            lines = list(difflib.unified_diff(a.decode().splitlines(), b.decode().splitlines(), lineterm="", n=0))[2:]
        except UnicodeDecodeError:
            lines = []
        print(f"改了  {rel}（+{sum(x[0] == '+' for x in lines)} -{sum(x[0] == '-' for x in lines)}）")
    print(f"跟 {name.name} 比，{n} 个文件不同")


def restore(stamp, rel):
    name, was = load(stamp)
    if rel not in was:
        raise SystemExit(f"{name.name} 里没有 {rel}")
    snap(f"退回 {pathlib.PurePath(rel).name} 之前")
    target = (HOME / rel).resolve()
    if not target.is_relative_to(HOME.resolve()):
        raise SystemExit(f"不在家目录里：{rel}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(was[rel])
    print(f"{rel} 退回到 {name.name} 那一份")
    if rel == "MEMORY.md":
        print("MEMORY.md 里要去掉的行得用 orca bot memory forget，直接去掉会被 Orca 放回来")


# ---------- 自检 ----------

def run(*cmd, timeout=30):
    try:
        return subprocess.run(cmd, cwd=HOME, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(cmd, 127, "", str(e))


def orca(*args):
    r = run(ORCA, *args, "--json")
    try:
        return json.loads(r.stdout)["result"]
    except (ValueError, KeyError):
        return None


def disk():
    free = shutil.disk_usage(HOME).free / 1e9
    return free >= 20, f"磁盘还剩 {free:.0f} GB" + ("" if free >= 20 else "，不到 20 GB，转 PDF 和发布 Wiki 会失败")


def index():
    out = run(sys.executable, "skills/perception/scripts/kb.py", "status").stdout.strip().splitlines()
    return bool(out) and out[-1] == "索引是新的", "语料库" + (out[-1] if out else "索引读不了")


def memory():
    text = (HOME / "MEMORY.md").read_text()
    n, kb = len(text.splitlines()), len(text.encode()) / 1000
    return n <= 150 and kb <= 25, f"MEMORY.md {n} 行、{kb:.0f} KB" + ("" if n <= 150 and kb <= 25 else "，超过 150 行或 25 KB，后面的可能读不到，要整理")


def scripts():
    bad = []
    for f in sorted((HOME / "skills").rglob("*.py")):
        try: compile(f.read_text(), str(f), "exec")
        except SyntaxError as e: bad.append(f"{f.relative_to(HOME)}:{e.lineno}")
    return not bad, "脚本都读得通" if not bad else "脚本有语法错：" + "、".join(bad)


def fence():
    try:
        s = json.loads((HOME / ".claude/settings.json").read_text())
        ok = s.get("disableClaudeAiConnectors") is True and len(s.get("permissions", {}).get("deny", [])) >= 40
    except (OSError, ValueError):
        ok = False
    return ok, "隔离设置在" if ok else ".claude/settings.json 坏了或被改松了，先别读外部网页，告诉主人"


def tools():
    gone = [t for t in ("uv", "git", "gh", "pdftotext", "pnpm") if not shutil.which(t)]
    engine = HOME / "data/repos/negentropy/apps/negentropy-perceives/.venv"
    if not engine.is_dir(): gone.append("PDF 转换器的环境")
    return not gone, "要用的程序都在" if not gone else "找不到：" + "、".join(gone)


def brief():
    r = run(sys.executable, "skills/daily-brief/scripts/brief.py", "tools")
    return r.returncode == 0, "简报的两个第三方工具版本对得上" if r.returncode == 0 else "简报工具不对：" + (r.stdout + r.stderr).strip().splitlines()[-1][:120]


def github():
    ok = run("gh", "auth", "status").returncode == 0
    return ok, "gh 登录有效" if ok else "gh 没登录，查公开仓库和开 PR 会失败，要主人重新登录"


def quota():
    got = orca("account", "list")
    try:
        used = got["rateLimits"]["claude"]["weekly"]["usedPercent"]
    except (TypeError, KeyError):
        return False, "读不到周额度"
    return used < 80, f"周额度用了 {used}%" + ("" if used < 80 else "，先问主人再开大任务")


def jobs():
    got = orca("automations", "list")
    if got is None: return False, "读不到定时"
    me = json.loads((HOME / "bot.json").read_text()).get("id")
    mine = [a for a in got.get("automations", []) if (a.get("bot") or {}).get("botId") == me]
    now = time.time() * 1000
    bad = [a["name"] for a in mine if not a.get("enabled") or (a.get("rrule") and (a.get("nextRunAt") or 0) < now)]
    return bool(mine) and not bad, f"{len(mine)} 个定时都开着" if mine and not bad else "定时停了或过点没跑：" + ("、".join(bad) or "一个都没有")


def leftovers():
    """验收和发布脚本被中断时会留下几个 GB。只看我自己的脚本起的名字。"""
    mine = [p for pat in ("wiki-check-[a-z0-9_]*", "wiki-publish-*") for p in pathlib.Path("/private/tmp").glob(pat) if p.name != "wiki-check-cache" and time.time() - p.stat().st_mtime > 3600]
    return not mine, "没有留下的大临时目录" if not mine else "一小时前的临时目录还在：" + "、".join(p.name for p in mine)


def backup():
    last = snaps()[-1] if snaps() else None
    days = (time.time() - last.stat().st_mtime) / 86400 if last else 999
    return days < 8, f"最近一份留底是 {days:.0f} 天前" if last else "还没有留底，跑 home.py snap"


CHECKS = [disk, index, memory, scripts, fence, tools, brief, github, quota, jobs, leftovers, backup]


def doctor():
    from concurrent.futures import ThreadPoolExecutor
    def one(f):
        try: return f()
        except Exception as e: return False, f"{f.__name__} 查不了：{type(e).__name__} {e}"
    with ThreadPoolExecutor(6) as ex:
        got = list(ex.map(one, CHECKS))
    for ok, text in sorted(got, key=lambda x: x[0]):
        print(("好    " if ok else "要看  ") + text)
    bad = sum(not ok for ok, _ in got)
    print(f"{len(got)} 样，{bad} 样要看")
    return 1 if bad else 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("doctor")
    q = s.add_parser("snap"); q.add_argument("--why", default="")
    q = s.add_parser("diff"); q.add_argument("stamp", nargs="?")
    q = s.add_parser("restore"); q.add_argument("stamp"); q.add_argument("file")
    a = p.parse_args()
    if a.cmd == "doctor": sys.exit(doctor())
    if a.cmd == "snap": snap(a.why)
    if a.cmd == "diff": diff(a.stamp)
    if a.cmd == "restore": restore(a.stamp, a.file)
