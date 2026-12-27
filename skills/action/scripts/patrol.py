"""巡检：我名下停着的活，哪些能清，哪些没人接，哪些在等主人。只用标准库，在家目录里跑。

  patrol.py gate                        定时的前置检查：有新情况退出码 0，没有就 1。不开会话，不花额度
  patrol.py scan                        列出停着的活，每条带证据和上次的结论
  patrol.py clean 工作区 [--seen 名字]     从头再核一遍，全过才删；分支留着，记进 data/ledger/patrol.jsonl
  patrol.py clean --chats               关掉定时留下的旧会话，随时能再打开
  patrol.py done --note '1 主人：…' …      每条记一句结论，状态没变就不再为它开会话
"""
import argparse, concurrent.futures as cf, datetime as dt, hashlib, json, os, pathlib, re, subprocess, sys, time

HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or pathlib.Path(__file__).resolve().parents[3])
BOOK, LAST, LOG = (HOME / "data/ledger" / n for n in ("patrol.json", "patrol-scan.json", "patrol.jsonl"))
ORCA = os.environ.get("ORCA_CLI_COMMAND") or "/Applications/Orca.app/Contents/Resources/bin/orca"
SELF = "ThreeFish-AI/maxwell"  # 同步家目录的 PR 不在哪个工作区里，单独看
REST, BUSY, HUNG, AGAIN, EMPTY = 30, 120, 60, 120, 24 * 60  # 分钟：停多久算停着；派活的聊天正忙时放宽到；跑着没动静多久算卡住；说了去推多久再看；没有提交的工作区停多久才清
DAILY = dt.time(9, 30)  # 还没完的，每天这个点以后的第一次过一遍
FULL = 97  # 额度用到百分之几就不开会话
OVER = ("completed", "stopped", "failed", "canceled", "cancelled")
FIELDS = "number,title,url,state,isDraft,mergeable,reviewDecision,headRefOid,updatedAt,statusCheckRollup"
CACHE = re.compile(r"(^|/)(\.claude|__pycache__|\.venv|node_modules|\.(pytest|ruff|mypy)_cache|\.next|\.turbo|\.DS_Store|[^/]+\.egg-info|[^/]+\.tsbuildinfo)/?$")  # 删了能重来的，别的都要人看过
os.environ["PATH"] = os.environ.get("PATH", "") + ":/opt/homebrew/bin:/usr/local/bin"  # 前置检查不一定带着终端里的 PATH


class Blind(Exception):
    """有一样读不到。不猜，原样报出来。"""


# ---------- 读 ----------

def run(*cmd, timeout=45):
    try: return subprocess.run(cmd, cwd=HOME, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e: return subprocess.CompletedProcess(cmd, 127, "", str(e))


def orca(*args):
    r = run(ORCA, *args, "--json")
    try: return json.loads(r.stdout)["result"]
    except (ValueError, KeyError, TypeError): raise Blind(f"orca {' '.join(args[:3])}：{(r.stderr or r.stdout).strip()[-200:]}")


def gh(*args):
    r = run("gh", *args)
    if r.returncode: raise Blind(f"gh {' '.join(args[:4])}：{r.stderr.strip()[-200:]}")
    return json.loads(r.stdout)


def ours(prs):
    """从 fork 开来的 PR 是别人的：标题和留言不带进会话，也不拿它判能不能清。"""
    return [p for p in prs if not p.get("isCrossRepository")]


def git(path, *args):
    r = run("git", "--no-optional-locks", "-c", "core.quotePath=false", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", "-C", path, *args)  # 工作区的 git 设置 worker 改得动，里面的命令不跑
    if r.returncode: raise Blind(f"git {args[0]}（{path}）：{r.stderr.strip()[-200:]}")
    return r.stdout.rstrip("\n")


def load(f):
    try: return json.loads(f.read_text())
    except FileNotFoundError: return {}


def save(f, x):
    f.parent.mkdir(parents=True, exist_ok=True); tmp = f.with_suffix(".part")
    tmp.write_text(json.dumps(x, ensure_ascii=False, indent=1)); tmp.replace(f)


def me():
    return json.loads((HOME / "bot.json").read_text())


# ---------- 判 ----------

def quiet(now, *ms):
    """离最后一次动静过了几分钟。"""
    return int((now - max([0, *(m for m in ms if m)]) / 1000) / 60)


def rested(w, states, now):
    """工作区停了几分钟；还在跑或者刚停的回 None。派活的聊天正忙时多等一会儿，它多半自己会来收。"""
    if w.get("status") == "working" or any(a.get("state") in ("working", "blocked", "waiting") for a in w.get("agents") or []): return None
    idle = quiet(now, w.get("lastActivityAt"), w.get("lastOutputAt"), *(a.get("updatedAt") for a in w.get("agents") or []))
    return idle if idle >= (BUSY if states.get(boss(w)) == "working" else REST) else None


def boss(w):
    return (w.get("botOwner") or {}).get("originChatSessionId")


def facts(w, base):
    """工作区里的东西落到哪一步了。"""
    p, branch = w["path"], (w.get("branch") or "").removeprefix("refs/heads/")
    rows = git(p, "status", "--porcelain", "--ignored").splitlines()
    repo = re.search(r"github\.com[:/](.+?)(?:\.git)?$", git(p, "remote", "get-url", "origin"))
    if not repo: raise Blind(f"{p} 的 origin 不在 GitHub 上")
    pr = ours(gh("pr", "list", "-R", repo[1], "--head", branch, "--state", "all", "--limit", "20", "--json", FIELDS + ",isCrossRepository")) if branch else []
    return {"branch": branch, "repo": repo[1], "head": git(p, "rev-parse", "HEAD"), "last": git(p, "log", "-1", "--format=%s"),
            "dirty": [r[3:] for r in rows if not r.startswith("!!")], "kept": [r[3:] for r in rows if r.startswith("!!") and not CACHE.search(r[3:])],
            "only": int(git(p, "rev-list", "--count", "HEAD", "--not", "--remotes")), "ahead": int(git(p, "rev-list", "--count", "HEAD", f"^{base}")) if base else None, "pr": pr[0] if pr else None}


def why_not(w, f, idle, seen=()):
    """现在不能清的原因。一条都没有，才说明活完了、东西都在 GitHub 上。"""
    pr, out = f["pr"], []
    if w.get("isPinned"): out.append("主人把它置顶了")
    if f["dirty"]: out.append(f"{len(f['dirty'])} 个文件没提交")
    if pr and pr["state"] != "MERGED": out.append("PR 还没合" if pr["state"] == "OPEN" else "PR 关了，没合进去")
    elif pr and pr["headRefOid"] != f["head"]: out.append("本机停在的提交跟 PR 最后那个不一样")
    elif not pr and f["ahead"] != 0: out.append(f"没有 PR，{f['only']} 个提交只在本机" if f["only"] else "没有 PR，提交推上去了")
    elif not pr and idle < EMPTY: out.append("还没有提交，停了不到一天，可能是刚备好的")
    if left := [k for k in f["kept"] if k not in seen]: out.append("有没进 Git 的东西，先看要不要留：" + "、".join(left[:8]))
    return out


def checks(p):
    got = p.get("statusCheckRollup") or []
    word = [c.get("state") or (c.get("conclusion") if c.get("status") == "COMPLETED" else "PENDING") for c in got]
    bad = [w for w in word if w not in ("SUCCESS", "NEUTRAL", "SKIPPED", "PENDING", "EXPECTED")]
    if bad: return f"{len(bad)} 项检查没过"
    return "没有检查" if not got else "检查还在跑" if set(word) & {"PENDING", "EXPECTED"} else "检查全过"


def pr_line(p):
    bits = [f"PR #{p['number']} " + {"OPEN": "草稿" if p["isDraft"] else "开着", "MERGED": "合了", "CLOSED": "关了，没合"}[p["state"]]]
    if p["state"] == "OPEN":
        bits += [checks(p), {"CONFLICTING": "有冲突", "MERGEABLE": "没有冲突"}.get(p["mergeable"], "冲突还没算出来")]
        bits += [x for x in [{"CHANGES_REQUESTED": "评审要求改", "APPROVED": "评审通过"}.get(p.get("reviewDecision"))] if x]
    return "，".join(bits) + f"  {p['url']}"


def pr_mark(p):
    return p and [p["number"], p["state"], p["isDraft"], checks(p), p["mergeable"] == "CONFLICTING", p.get("reviewDecision"), p["headRefOid"], p["updatedAt"]]


def thing(key, name, idle, say, mark, **more):
    return {"key": key, "name": name, "idle": idle, "say": [s for s in say if s], "mark": hashlib.sha1(json.dumps(mark, ensure_ascii=False).encode()).hexdigest()[:12], **more}


def ago(m):
    return f"{m} 分钟" if m < 120 else f"{m // 60} 小时" if m < 48 * 60 else f"{m // 1440} 天"


def daily(now):
    """最近一次 DAILY 的时间戳。"""
    d = dt.datetime.fromtimestamp(now); at = dt.datetime.combine(d.date(), DAILY)
    return (at if d >= at else at - dt.timedelta(days=1)).timestamp()


def due(t, old, now):
    """这一条为什么要再看一眼，空的就是不用。"""
    if not old: return "新冒出来的"
    if old["mark"] != t["mark"]: return "变了"
    if old["who"] == "我" and now - old["at"] >= AGAIN * 60: return "说了去推，还没动静"
    return "每天过一遍" if old["who"] != "完" and old["at"] < daily(now) else ""


# ---------- 找停着的活 ----------

def mine(ps, name):
    return [w for w in ps["worktrees"] if w.get("bot") == name and w.get("workspaceKind") == "git" and not w.get("isMainWorktree") and not w.get("isArchived")]


def look(now):
    who = me()["name"]
    asks = (("worktree", "ps"), ("worktree", "list"), ("bot", "item", "list", "--bot", who, "--all", "--limit", "100"), ("bot", "work", "list", "--bot", who))
    with cf.ThreadPoolExecutor(8) as ex:
        ps, trees, items, work = ex.map(lambda a: orca(*a), asks)
        trees, rows, links = {t["id"]: t for t in trees["worktrees"]}, work["items"], [l for i in items["items"] for l in i["links"]]
        own, homes = mine(ps, who), [w for w in ps["worktrees"] if w.get("bot") == who and w.get("botHome")]
        states = {a["orcaSessionId"]: a["state"] for w in ps["worktrees"] for a in w.get("agents") or [] if a.get("orcaSessionId")}
        report = {l.get("latest") or l["ref"]: (l.get("report") or {}).get("subject") for l in links if l["kind"] == "dispatch"}
        still = [(w, m) for w in own if (m := rested(w, states, now)) is not None]
        known = list(ex.map(lambda x: facts(x[0], trees.get(x[0]["worktreeId"], {}).get("baseRef")), still))
        # 开着的 PR 里，没有工作区对着的那几个
        urls = {p["url"] for p in [r.get("pr") for r in rows] + [l.get("pr") for l in links] if p and p.get("state") in ("open", "draft")}
        urls |= {p["url"] for p in ours(gh("pr", "list", "-R", SELF, "--state", "open", "--json", "url,isCrossRepository"))}
        urls -= {(w.get("linkedPR") or {}).get("url") for w in own} | {(f["pr"] or {}).get("url") for f in known}
        alone = list(ex.map(lambda u: gh("pr", "view", u, "--json", FIELDS), sorted(urls)))
    out = []
    for (w, idle), f in zip(still, known):
        last = next((r for r in rows if r.get("workspace") == w["displayName"]), None)
        no = why_not(w, f, idle)
        out.append(thing(f"工作区/{w['repo']}/{w['displayName']}", f"工作区 {w['repo']}/{w['displayName']}", idle, [
            pr_line(f["pr"]) if f["pr"] else f"没有 PR，分支 {f['branch'] or '（不在分支上）'}", f"最后一个提交：{f['last'][:80]}",
            last and f"最后一个 worker：{last['title']}（{last['state']}）{report.get(last['dispatchId']) or ''}",
            "能清：活完了，东西都在 GitHub 上" if not no else "不能清：" + "；".join(no),
            boss(w) and f"派活的聊天：{boss(w)}（{'正忙' if states.get(boss(w)) == 'working' else '闲着'}）"],
            [f["head"], len(f["dirty"]), f["only"], pr_mark(f["pr"]), not no]))
    for p in alone:
        m = quiet(now, dt.datetime.fromisoformat(p["updatedAt"].replace("Z", "+00:00")).timestamp() * 1000)
        if p["state"] == "OPEN" and m >= REST: out.append(thing(f"PR/{p['url'].split('github.com/')[1]}", f"PR {p['title'][:60]}", m, [pr_line(p), "没有工作区对着它"], pr_mark(p)))
    for i in items["items"]:
        live = [l for l in i["links"] if l["kind"] == "dispatch" and l.get("state") not in OVER]
        chat = (i.get("chat") or {}).get("id"); busy = states.get(chat) == "working"
        done = sorted((l for l in i["links"] if l["kind"] == "dispatch" and l.get("settledAt")), key=lambda l: -l["settledAt"])
        m = quiet(now, i.get("lastActivityAt"), *(l["settledAt"] for l in done))
        if i["status"] not in ("in_progress", "needs_you", "waiting", "planned") or m < REST or i["status"] == "in_progress" and (live or busy): continue
        wakes = [l for l in i["links"] if l["kind"] == "automation" and l.get("active")]
        out.append(thing(f"事项/{i['number']}", f"事项 {i['title']}", m, [
            {"in_progress": "写着在做，其实没有 worker 在跑，派活的聊天也停了", "needs_you": f"等主人答：{json.dumps(i.get('question'), ensure_ascii=False)[:300]}",
             "waiting": f"在等：{json.dumps(i.get('wait'), ensure_ascii=False)[:200]}" + ("" if wakes else "。没有东西会叫醒它"), "planned": "排着，还没开工"}[i["status"]],
            f"做到什么算完：{i.get('doneMeans') or '没写'}", *(f"worker {l['state']}：{l['title']}。{(l.get('report') or {}).get('subject') or ''}" for l in done[:4]),
            f"细节：orca bot item show {i['number']}；聊天 {chat}（{'正忙' if busy else '闲着'}）"], [i["status"], i.get("question"), i.get("wait"), [l["ref"] for l in done], len(live)]))
    for w in own + homes:
        for a in w.get("agents") or []:
            m, stuck = quiet(now, a.get("updatedAt")), a.get("state") in ("blocked", "waiting")
            if stuck and m >= 5 or a.get("state") == "working" and m >= HUNG:
                out.append(thing(f"会话/{a['orcaSessionId']}", f"会话 {a.get('taskTitle') or a.get('conversationName') or w['displayName']}", m, [
                    "停下来等人点" if stuck else f"说是在跑，{ago(m)}没动静", f"最后一句：{(a.get('lastAssistantMessage') or '')[:200]}", f"细节：orca agent read {a.get('address')}"], [a["state"], a.get("stateStartedAt")]))
    held = {x for l in links if l["kind"] == "dispatch" for x in (l["ref"], l.get("latest"))}
    for r in rows:
        if r["state"] in OVER[1:] and r["dispatchId"] not in held:
            out.append(thing(f"worker/{r['dispatchId']}", f"worker {r['title']}", quiet(now, r["startedAt"]), [f"没做完就停了（{r['state']}），也没挂在哪个事项上"], r["state"]))
    return out, sum(r["state"] == "working" for r in rows)


def full():
    """额度见底就不开会话：开了也是半路断掉，或者被本机代理换成别家模型来跑。"""
    try: got = orca("account", "list")["rateLimits"]["claude"]
    except (Blind, KeyError, TypeError): return ""
    return next((f"{n}额度用了 {got[k]['usedPercent']}%" for k, n in (("session", "5 小时"), ("weekly", "周")) if (got.get(k) or {}).get("usedPercent", 0) >= FULL), "")


# ---------- 命令 ----------

def gate(now):
    book = load(BOOK)
    if now - book.get("running", 0) < 3600: print("上一次巡检还没收尾"); return 1
    if why := full(): print(f"{why}，清零前不开会话"); return 1
    try: things, _ = look(now)
    except Blind as e:
        print(f"读不到：{e}")
        if now - book.get("blind", 0) < 3 * 3600: return 1  # 三小时只为这个叫醒一次
        save(BOOK, {**book, "blind": now, "running": now}); return 0
    hot = [f"{t['name']}（{w}）" for t in things if (w := due(t, book.get("seen", {}).get(t["key"]), now))]
    print("；".join(hot) or f"停着的 {len(things)} 条都看过了，没有变化")
    save(BOOK, {**book, "blind": 0, "running": now if hot else 0})
    return 0 if hot else 1


def scan(now):
    seen = load(BOOK).get("seen", {}); things, busy = look(now)
    for t in things: t["due"] = due(t, seen.get(t["key"]), now)
    save(LAST, {"at": now, "things": things})
    print(f"停着的 {len(things)} 条，● 是这次要看的；另有 {busy} 个 worker 在跑")
    for n, t in enumerate(things, 1):
        print(f"\n{'●' if t['due'] else ' '} {n}  {t['name']}  停了 {ago(t['idle'])}" + (f"  [{t['due']}]" if t["due"] else ""))
        for s in t["say"]: print(f"     {s}")
        if old := seen.get(t["key"]): print(f"     上次 {dt.datetime.fromtimestamp(old['at']):%m-%d %H:%M} [{old['who']}] {old['note']}" + (f"（同一个状态催过 {old['pushed']} 次）" if old.get("pushed") else ""))
    if n := len(stale(now)): print(f"\n定时留下的旧会话 {n} 个，可以关：patrol.py clean --chats")
    return 0


def stale(now):
    """定时开过的、早就说完了的会话。照运行记录找，定时改了名也认得。巡检自己的一小时就关，别的留一天。"""
    keep = {}
    for a in orca("automations", "list")["automations"]:
        if (a.get("bot") or {}).get("botId") != me()["id"] or a["bot"].get("runsIn") != "new": continue
        for r in orca("automations", "runs", "--id", a["id"])["runs"]: keep[r.get("chatSessionId")] = 60 if "patrol.py" in ((a.get("precheck") or {}).get("command") or "") else 24 * 60
    return [c["id"] for c in orca("bot", "chats", "--bot", me()["name"])["chats"] if c["id"] in keep and quiet(now, c.get("lastActivityAt")) >= keep[c["id"]]]


def clean(name, seen, now):
    ps = orca("worktree", "ps"); hit = [w for w in mine(ps, me()["name"]) if name in (w["displayName"], f"{w['repo']}/{w['displayName']}")]
    if len(hit) != 1: sys.exit(f"我名下叫 {name} 的工作区有 {len(hit)} 个，没有动")
    w = hit[0]; states = {a["orcaSessionId"]: a["state"] for x in ps["worktrees"] for a in x.get("agents") or [] if a.get("orcaSessionId")}
    if (idle := rested(w, states, now)) is None: sys.exit(f"{name} 还在跑，或者刚停下，没有动")
    git(w["path"], "fetch", "-q", "origin")
    f = facts(w, next((t.get("baseRef") for t in orca("worktree", "list")["worktrees"] if t["id"] == w["worktreeId"]), None))
    if odd := set(seen) - set(f["kept"]): sys.exit(f"没有这些东西：{'、'.join(sorted(odd))}。现有的是：{'、'.join(f['kept']) or '没有'}")
    if no := why_not(w, f, idle, seen): sys.exit(f"{name} 没有动：" + "；".join(no))
    root = pathlib.Path(git(w["path"], "rev-parse", "--path-format=absolute", "--git-common-dir")).parent
    back = f"git -C {root} worktree add {w['path']} {f['branch']}"
    try: orca("worktree", "rm", "--worktree", f"id:{w['worktreeId']}")
    except Blind as e: sys.exit(f"没删成：{e}")
    if pathlib.Path(w["path"]).exists(): sys.exit(f"Orca 说删了，{w['path']} 还在，去看一眼")
    with LOG.open("a") as o: o.write(json.dumps({"at": dt.datetime.fromtimestamp(now).isoformat(timespec="seconds"), "act": "清工作区", "name": f"{w['repo']}/{w['displayName']}", "branch": f["branch"], "head": f["head"], "pr": (f["pr"] or {}).get("url"), "seen": list(seen), "back": back}, ensure_ascii=False) + "\n")
    last = load(LAST)
    for t in last.get("things", []):
        if t["key"] == f"工作区/{w['repo']}/{w['displayName']}": t["due"] = ""
    save(LAST, last)
    print(f"清掉了 {w['repo']}/{w['displayName']}，分支 {f['branch']} 还在，停在 {f['head'][:9]}。要回来：{back}")
    return 0


def chats(now):
    ids = stale(now)
    if not ids: print("没有要关的旧会话"); return 0
    r = run(ORCA, "bot", "chats", "close", *ids, "--bot", me()["name"]); print((r.stdout + r.stderr).strip()); return r.returncode


def done(notes, now):
    things, book, got = load(LAST).get("things", []), load(BOOK), {}
    for n in notes:
        m = re.match(r"(\d+)\s*(主人|我|外面|完)\s*[:：]\s*(\S.*)$", n, re.S)
        if not m or not 1 <= int(m[1]) <= len(things): sys.exit(f"这条看不懂，都没有记：{n}\n写成 '1 主人：#130 合不合'。序号照 scan 的，谁只能是 主人、我、外面、完")
        got[int(m[1])] = m[2], m[3].strip()
    if left := [f"{i} {t['name']}" for i, t in enumerate(things, 1) if t.get("due") and i not in got]: sys.exit("这几条还没有结论，都没有记：" + "；".join(left))
    seen = {k: v for k, v in book.get("seen", {}).items() if now - v["at"] < 14 * 86400}
    for i, (who, note) in got.items():
        t = things[i - 1]; old = seen.get(t["key"], {})
        seen[t["key"]] = {"mark": t["mark"], "who": who, "note": note, "at": now, "pushed": (old.get("pushed", 0) if old.get("mark") == t["mark"] else 0) + (who == "我")}
    save(BOOK, {**book, "seen": seen, "running": 0})
    print(f"记了 {len(got)} 条")
    return 0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest="do", required=True)
    s.add_parser("gate"); s.add_parser("scan")
    q = s.add_parser("clean"); q.add_argument("name", nargs="?"); q.add_argument("--seen", action="append", default=[]); q.add_argument("--chats", action="store_true")
    s.add_parser("done").add_argument("--note", action="append", default=[])
    a, now = p.parse_args(), time.time()
    if a.do == "clean" and bool(a.name) == a.chats: p.error("clean 后面写一个工作区的名字，或者 --chats")
    try: return {"gate": lambda: gate(now), "scan": lambda: scan(now), "clean": lambda: chats(now) if a.chats else clean(a.name, a.seen, now), "done": lambda: done(a.note, now)}[a.do]()
    except Blind as e: sys.exit(f"读不到，停在这里：{e}")


if __name__ == "__main__": sys.exit(main())
