"""家目录自检和留底：这里不是 Git 仓库，改坏了只能靠这份退。只用标准库。

  home.py doctor                  逐样查，有坏的退出码 1，平时一两秒，网络慢时要半分钟
  home.py snap --why '改 X'        改 Skill、SOUL.md、MEMORY.md 之前存一份；跟上一份一样就不存，留最近 30 份
  home.py diff [时间戳]            现在跟那一份差在哪，默认最近一份
  home.py restore 时间戳 文件       把一个文件退回那一份；动手前先把现在的存一份
"""
import argparse, datetime as dt, difflib, hashlib, io, json, os, pathlib, pwd, re, shutil, subprocess, sys, tarfile, time

HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or pathlib.Path(__file__).resolve().parents[3])
SNAPS = HOME / "data/archive/snapshots"
KEEP = 30
WATCH = ["SOUL.md", "MEMORY.md", "memory", "skills", ".claude/settings.json", ".claude/agents", "data/brief/config", "data/private-reports", "data/wiki", "data/checks", "data/ledger", "data/private-terms.txt", "data/private-patterns.txt", "data/settings-must.json", "data/index/public-refs.json"]
SKIP = re.compile(r"(^|/)(__pycache__|pending|\.DS_Store|\.env[^/]*|credentials[^/]*|secrets\.[^/]*|[^/]*\.(pem|key|p12|pfx|pyc))(/|$)"
                  r"|(^|/)(\.venv|node_modules)(/|$)|^skills/(.*/)?(\.temp|\.pytest_cache|\.ruff_cache|\.vs[^/]*|\.archify|\.playwright-mcp)(/|$)|^skills/arsenal/(.*/)?out(/|$)")  # 这一行是装进来的和技能跑过留下的。repo.py 推哪些也看 SKIP
BULKY = re.compile(r"(?i)^skills/arsenal/(.*\.(png|jpe?g|gif|webp|mp[34]|m4[av]|wav|webm|mov|avi|mkv|flac|ogg|opus|aac|aiff?)$|[^/]+/(docs/(diagrams|assets|prototypes)|assets/architecture)/.*\.(html|svg)$)")  # 法器的图、图页和音视频：留底不带，仓库里有；文字都带
ORCA = os.environ.get("ORCA_CLI_COMMAND") or "orca"
MANIFEST = pathlib.Path(__file__).resolve().parents[3] / "skills/action/references/external-skills.json"  # 不取 MAXWELL_HOME：在工作区里跑，读的就是工作区那份


# ---------- 留底 ----------

def walk(top):
    """top 底下的文件。SKIP 里的目录整个不进去：一个 node_modules 就有上万份。"""
    for root, dirs, names in os.walk(top):
        at = pathlib.Path(root).relative_to(HOME).as_posix()
        dirs[:] = [d for d in dirs if not SKIP.search(f"{at}/{d}")]
        yield from (pathlib.Path(root, n) for n in names if not SKIP.search(f"{at}/{n}"))


def files(names=WATCH):
    """要留底的文件：相对路径 → 内容。"""
    got = {}
    for name in names:
        p = HOME / name
        for f in sorted(walk(p)) if p.is_dir() else [p]:
            rel = f.relative_to(HOME).as_posix()
            if f.is_file() and not f.is_symlink() and not SKIP.search(rel) and not BULKY.search(rel):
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


def snap(why, more=()):
    """more 是平时不留底、这次要动的文件。"""
    now = files([*WATCH, *more])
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
    now, n = files([*WATCH, *(k for k in was if not any(k == w or k.startswith(w + "/") for w in WATCH))]), 0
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
    r = run(sys.executable, "skills/perception/scripts/kb.py", "status"); out = (r.stdout + r.stderr).strip().splitlines() or ["索引读不了"]
    return out[-1] == "索引是新的", f"语料库{out[-1]}"


def memory():
    text = (HOME / "MEMORY.md").read_text()
    n, kb = len(text.splitlines()), len(text.encode()) / 1000
    return n <= 150 and kb <= 25, f"MEMORY.md {n} 行、{kb:.0f} KB" + ("" if n <= 150 and kb <= 25 else "，超过 150 行或 25 KB，后面的可能读不到，要整理")


def scripts():
    bad = []
    for f in sorted(x for x in walk(HOME / "skills") if x.suffix == ".py"):
        try: compile(f.read_text(), str(f), "exec")
        except SyntaxError as e: bad.append(f"{f.relative_to(HOME)}:{e.lineno}")
    return not bad, "脚本都读得通" if not bad else "脚本有语法错：" + "、".join(bad)


def lacking(want, got, at=""):
    """want 里写了、got 里没有或不一样的，一条一条列出来。"""
    show = lambda x: json.dumps(x, ensure_ascii=False)
    if isinstance(want, dict): return [x for k, v in want.items() for x in lacking(v, got.get(k) if isinstance(got, dict) else None, f"{at}.{k}".lstrip("."))]
    if isinstance(want, list): return [f"{at} 少了 {show(x)}" for x in want if not isinstance(got, list) or x not in got]
    return [] if type(got) is type(want) and got == want else [f"{at} 该是 {show(want)}，现在是 {show(got)}"]


def undone(want, local, at=""):
    """settings.local.json 盖得过 settings.json 的开关。列表是合在一起的，盖不掉，不用看。"""
    if isinstance(want, dict): return [x for k, v in want.items() if isinstance(local, dict) and k in local for x in undone(v, local[k], f"{at}.{k}".lstrip("."))]
    return [] if isinstance(want, list) or local == want else [f"settings.local.json 把 {at} 改成了 {json.dumps(local, ensure_ascii=False)}"]


def fence():
    """隔离设置跟主人确认过的清单逐条对：清单在 data/settings-must.json，写法跟 settings.json 一样，只写必须有的。"""
    got = {}
    for name in ("data/settings-must.json", ".claude/settings.json", ".claude/settings.local.json"):
        try: got[name] = json.loads((HOME / name).read_text())
        except FileNotFoundError: got[name] = {}
        except (OSError, ValueError): return False, f"{name} 读不了，先别读外部网页，告诉主人"
    want, now, local = got.values(); rules = (want.get("permissions") or {}).get("deny") or []
    if not rules: return False, "data/settings-must.json 没有或者是空的，隔离设置没法逐条对，告诉主人"
    bad = lacking(want, now) + undone(want, local)
    return not bad, f"隔离设置在，{len(rules)} 条拦截规则都对得上" if not bad else f"隔离设置被改松了 {len(bad)} 处，先别读外部网页，告诉主人：" + "；".join(bad)


def tools():
    gone = [t for t in ("uv", "git", "gh", "pdftotext", "pdftoppm", "pnpm", "node", "lychee") if not shutil.which(t)]
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); sys.dont_write_bytecode = True
    import intake
    said = (["找不到：" + "、".join(gone)] if gone else []) + [why for why in [intake.env_problem(HOME)] if why]
    return not said, "；".join(said) or "要用的程序都在"


def brief():
    r = run(sys.executable, "skills/daily-brief/scripts/brief.py", "tools")
    return r.returncode == 0, "简报的两个第三方工具版本对得上" if r.returncode == 0 else "简报工具不对：" + (r.stdout + r.stderr).strip().splitlines()[-1][:120]


def github():
    r = run("gh", "auth", "status")
    if r.returncode and "not logged" not in r.stderr.lower(): r = run("gh", "auth", "status")  # 它要联网核对，机器忙时会超时，别急着叫主人重新登录
    if not r.returncode: return True, "gh 登录有效"
    out = r.stdout + r.stderr
    return False, "gh 没登录，查公开仓库和开 PR 会失败，要主人重新登录" if re.search(r"not logged|token .*invalid|bad credentials", out, re.I) else "gh 这次没核对成，多半是网络，再跑一次"


def quota():
    got = orca("account", "list")
    try:
        week = got["rateLimits"]["claude"]["weekly"]; used, back = week["usedPercent"], dt.datetime.fromtimestamp(week["resetsAt"] / 1000)
    except (TypeError, KeyError):
        return False, "读不到周额度"
    return used < 95, f"周额度用了 {used}%，{back:%m-%d %H:%M} 清零" + ("" if used < 95 else "，剩得不多，先做快完的和便宜的")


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


def real_home():
    """真实主目录，不看 HOME 和 MAXWELL_HOME：外部技能的链接装在那里。"""
    return pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir)


def frontmatter_name(skill_md):
    """SKILL.md 开头写的 name。读不了、没写的回空串。"""
    try: lines = skill_md.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError: return ""
    if not lines or lines[0].strip() != "---": return ""
    for line in lines[1:]:
        if line.strip() == "---": break
        if m := re.match(r"^name:\s*(.+?)\s*$", line): return m[1].strip("\"'")
    return ""


def external():
    """外部技能和全局规约只链接、不拷贝，有几个、钉在哪一版都以清单为准：链接都在、指得到对的那一份，清单钉的版本跟克隆此刻的 HEAD 对得上，规约文档都有链接、读得通。不联网。"""
    def git(at, *args):
        try: return subprocess.run(["git", *args], cwd=at, capture_output=True, text=True, timeout=10).stdout.strip()
        except (OSError, subprocess.TimeoutExpired): return ""
    def pointed(link):
        """链接指到的真实路径。不是链接、断了或没有，回（None, 原因和该怎么办）。"""
        if not link.is_symlink(): return None, "没有链接，重新链接" if not link.exists() else "是拷进来的，不是链接，换成链接"
        at = pathlib.Path(os.path.realpath(link))
        return (at, "") if at.exists() else (None, "链接断了，重新链接")
    home, bad = real_home(), []
    try: listed = json.loads(MANIFEST.read_text())
    except (OSError, ValueError): return False, f"外部技能的清单 {MANIFEST.name} 读不了，它在 skills/action/references/ 里，告诉主人"
    if not isinstance(listed, dict) or not isinstance(listed.get("skills"), list): return False, "外部技能的清单里没有 skills 列表，告诉主人"

    def check(item, link, is_skill=False):
        """清单的一条：回链接指到的目录，坏处记进 bad。"""
        target, why = pointed(link)
        if why: bad.append(f"{link.relative_to(home)} {why}"); return None
        at = target if target.is_dir() else target.parent
        now = git(at, "rev-parse", "--verify", "HEAD")[:9]
        if not now: bad.append(f"{item['name']} 链到的不是 Git 仓库，重新链接"); return None
        if is_skill:
            skill_md = target / "SKILL.md" if target.is_dir() else None
            fm = frontmatter_name(skill_md) if skill_md and skill_md.is_file() else ""
            if not target.is_dir() or target.name != item["name"] or (fm and fm != item["name"]):
                bad.append(f"{item['name']} 链接指到了 {target}{f'（它的 SKILL.md 里 name 是 {fm}）' if fm and fm != item['name'] else ''}，应该指到 {item['name']} 技能自己的目录（目录名和 SKILL.md 里的 name 都是 {item['name']}），重新链接"); return None
        elif target.is_dir() or target.name != "AGENTS.md":
            bad.append(f"{item['name']} 链接指到了 {target}，应该指到 {item['name']} 仓库根目录的 AGENTS.md，重新链接"); return None
        if now != item.get("pinned"): bad.append(f"{item['name']} 清单钉的是 {item.get('pinned')}，克隆现在是 {now}，链接指到的是 {target}：仓库没指错就更新清单里的 pinned，指错了就重新链接")
        return at
    skills = [x for x in listed["skills"] if isinstance(x, dict) and x.get("name")]
    for item in skills: check(item, home / ".claude/skills" / item["name"], is_skill=True)
    if len(skills) < len(listed["skills"]): bad.append(f"清单 skills 里有 {len(listed['skills']) - len(skills)} 项没有名字，没法查，告诉主人")
    rules = [x for x in listed.get("rules") or [] if isinstance(x, dict) and x.get("name") == "agents.md"]
    repo = check(rules[0], home / ".codex/AGENTS.md") if rules else None
    top = git(repo, "rev-parse", "--show-toplevel") if repo else ""
    docs = sorted(pathlib.Path(top).glob("docs/*.md")) if top else []
    if not rules: bad.append("清单的 rules 里没有 agents.md，告诉主人")
    if repo and not docs: bad.append("agents.md 的仓库里找不到 docs/ 下的 .md，告诉主人")
    for doc in docs:
        at, why = pointed(home / ".agents/docs" / doc.name)
        if not why and at != (right := pathlib.Path(os.path.realpath(doc))): why = f"链接指到了 {at}，应该指到 {right}，重新链接"
        if not why:
            try: at.open("rb").close()
            except OSError: why = "读不通，看链接指到的那份文件"
        if why: bad.append(f"规约文档 {doc.name} {why}")
    if not bad: return True, f"外部技能 {len(skills)} 个技能和 agents.md 都链着，版本跟清单对得上，{len(docs)} 份规约文档读得通"
    return False, f"外部技能 {len(bad)} 处要看：" + "；".join(bad)


PLACES = (".claude/skills", ".agents/skills", ".gemini/skills", ".gemini/config/skills")  # 各家 Agent 找技能的地方：头一处必查，后三处有那个目录才查


def arsenal():
    """法器（skills/arsenal/ 下自己维护的技能）靠主目录里的链接加载：SKILL.md 里的 name 跟目录名一样，每一处的链接都指到家里这一份。有哪几个从目录现数，不另记名单；家里那份没了的数不到，再从链接反过来看。不联网。"""
    user, bad = real_home(), []
    found = sorted(f.parent for f in (HOME / "skills/arsenal").glob("*/SKILL.md"))
    if not found: return False, "法器一个都没有：skills/arsenal/ 下找不到 SKILL.md，看是不是没从 GitHub 拿全"
    for at in found:
        if (name := frontmatter_name(at / "SKILL.md")) != at.name: bad.append(f"{at.name} 的 SKILL.md 里 name 是 {name or '空的'}，要跟目录名一样")
        for place in PLACES:
            if place != PLACES[0] and not (user / place).is_dir(): continue
            link = user / place / at.name
            if not link.is_symlink(): now = "放的是拷贝，不是链接" if link.exists() else "没有链接"
            elif not link.exists(): now = f"链接断了，指着 {os.path.realpath(link)}"
            elif not os.path.samefile(link, at): now = f"链接指到了 {os.path.realpath(link)}"
            else: continue
            bad.append(f"{at.name} 在主目录的 {place} {now}，该指到 {at}")
    here, known = pathlib.Path(os.path.realpath(HOME / "skills/arsenal")), {at.name for at in found}
    for place in PLACES:
        for link in sorted((user / place).iterdir()) if (user / place).is_dir() else ():
            to = pathlib.Path(os.path.realpath(link))
            if not link.is_symlink() or link.name in known or here not in to.parents or os.path.isfile(to / "SKILL.md"): continue
            bad.append(f"{link.name} 在主目录的 {place} 指着 {to}，那里读不到 SKILL.md，看是不是没从 GitHub 拿全，或者法器撤了、链接没删")
    return not bad, f"法器 {len(found)} 个都链着，指的是家里这一份" if not bad else f"法器 {len(bad)} 处要看：" + "；".join(bad)


CLONE_REL = ("Documents", "projects", "aurelius", "maxwell")


def clone():
    """本机克隆有没有未提交的改动，或者没推到远端的提交。路径从真实主目录算。"""
    at = real_home().joinpath(*CLONE_REL)
    if not (at / ".git").exists():
        return False, f"本机克隆不在 {'/'.join(CLONE_REL)}"
    def git(*args):
        try: return subprocess.run(["git", *args], cwd=at, capture_output=True, text=True, timeout=10)
        except (OSError, subprocess.TimeoutExpired) as e: return subprocess.CompletedProcess(args, 127, "", str(e))
    st = git("--no-optional-locks", "status", "--porcelain")
    lg = git("log", "--ignore-missing", "HEAD", "--branches", "--not", "--remotes", "--oneline", "--")  # HEAD 不在分支上时，它上面的提交 --branches 看不到；一笔都没有的新分支，HEAD 认不出，跳过
    if st.returncode or lg.returncode:
        err = (st.stderr + lg.stderr).strip() or "git 命令没走通"
        return False, f"本机克隆查不了：{err[:120]}"
    dirty = [x for x in st.stdout.splitlines() if x.strip()]
    ahead = [x for x in lg.stdout.splitlines() if x.strip()]
    if not dirty and not ahead:
        return True, "本机克隆干净，没有未提交的改动，也没有未推送的提交"
    parts = ([f"{len(dirty)} 个文件有未提交的改动"] if dirty else []) + ([f"{len(ahead)} 笔提交未推送"] if ahead else [])
    return False, "本机克隆：" + "，".join(parts)


CHECKS = [disk, index, memory, scripts, fence, tools, brief, github, quota, jobs, leftovers, backup, external, arsenal, clone]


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
