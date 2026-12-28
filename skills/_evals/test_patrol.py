"""patrol.py 的自测，不联网，不碰真的工作区：python3 -I test_patrol.py。"""
import atexit, contextlib, datetime as dt, importlib.util, io, json, os, pathlib, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

HOME = pathlib.Path(tempfile.mkdtemp(prefix="maxwell-patrol-")); os.environ["MAXWELL_HOME"] = str(HOME)
atexit.register(shutil.rmtree, HOME, ignore_errors=True)  # 临时家目录跑完就删
sys.dont_write_bytecode = True
os.environ["GIT_CONFIG_GLOBAL"] = "/dev/null"  # 不用跑测试那个人的 git 设置：开着签名、钩子时提交会失败
spec = importlib.util.spec_from_file_location("patrol", pathlib.Path(__file__).resolve().parents[1] / "action/scripts/patrol.py")
patrol = importlib.util.module_from_spec(spec); spec.loader.exec_module(patrol)
(HOME / "bot.json").write_text('{"id": "b1", "name": "Bot"}'); (HOME / "data/ledger").mkdir(parents=True)

NOW = dt.datetime(2026, 12, 27, 17, 0).timestamp()
ms = lambda minutes: (NOW - minutes * 60) * 1000
PR = {"number": 7, "title": "t", "url": "https://github.com/o/r/pull/7", "state": "MERGED", "isDraft": False, "mergeable": "UNKNOWN", "reviewDecision": "", "baseRefName": "main", "headRefOid": "h1", "updatedAt": "2026-12-26T00:00:00Z", "statusCheckRollup": []}
FACT = {"head": "h1", "runs": [], "locked": [], "dirty": [], "new": [], "kept": [], "only": 0, "ahead": 3, "landed": False, "pr": PR, "worker": None}


def quiet(fn, *a):
    """跑一遍，回退出码和打印的话。"""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try: code = fn(*a)
        except SystemExit as e: code, _ = 1, print(e.code)
    return code, out.getvalue()


class Judge(unittest.TestCase):
    def no(self, idle=600, seen=(), pinned=False, moved="", **f): return patrol.why_not({"isPinned": pinned}, {**FACT, **f}, idle, seen, moved)

    def test_合了而且停在同一个提交才算能清(self):
        self.assertEqual(self.no(), []); self.assertEqual(self.no(pr={**PR, "state": "CLOSED"}), ["PR 关了，没合进去"])
        for x in ({"head": "h2"}, {"pr": {**PR, "state": "OPEN"}}, {"dirty": ["a"]}, {"new": ["a"]}, {"kept": [".temp/"]}, {"runs": ["filter.x.clean"]}, {"pinned": True}, {"pr": None, "only": 2}, {"pr": None}, {"pr": None, "ahead": None}): self.assertTrue(self.no(**x), x)

    def test_没提交过的_worker做完就能清_没人用过的留一天(self):
        self.assertTrue(self.no(pr=None, ahead=0)); self.assertTrue(self.no(pr=None, ahead=0, worker={"state": "working"}))
        self.assertEqual(self.no(pr=None, ahead=0, idle=1440), []); self.assertEqual(self.no(pr=None, ahead=0, worker={"state": "completed"}), [])

    def test_合进基线才算合(self):
        side = {**PR, "baseRefName": "feature/x"}; self.assertEqual(self.no(pr=side), ["PR 合进的是 feature/x，不是基线"]); self.assertEqual(self.no(pr=side, landed=True), [], "那条分支后来也进了基线")
        for b in ("master", "feature/1.x.x"): self.assertEqual(self.no(pr={**PR, "baseRefName": b}), [])

    def test_内容搬进别的PR(self):
        self.assertEqual(self.no(pr=None, only=2, moved="u"), []); self.assertEqual(self.no(pr={**PR, "state": "CLOSED"}, moved="u"), []); self.assertTrue(self.no(pr={**PR, "state": "OPEN"}, moved="u"))

    def test_密钥类文件拦得住(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); names = (".temp/a/.env.local", ".temp/x.pem", ".temp/.env.example", ".temp/node_modules/ca.pem", ".temp/plan.md", ".env")
        for n in names: (d / n).parent.mkdir(parents=True, exist_ok=True); (d / n).write_text("x")
        self.assertEqual(patrol.locked(str(d), [".temp/", ".env"]), [".env", ".temp/a/.env.local", ".temp/x.pem"])
        self.assertIn(".temp/x.pem", self.no(kept=[".temp/"], locked=[".temp/x.pem"], seen=[".temp/"])[0], "点名看过也不清")

    def test_没进Git的要点名看过(self):
        self.assertEqual(self.no(kept=[".temp/"], seen=[".temp/"]), []); self.assertIn("out/", self.no(kept=[".temp/", "out/"], seen=[".temp/"])[0])
        for x in (".claude/", ".claude/settings.local.json", "a/__pycache__/", "apps/x/node_modules/", "src/a.egg-info/"): self.assertTrue(patrol.CACHE.search(x), x)
        for x in (".temp/", "out/", "dist/", ".env", "data/a.mp4"): self.assertFalse(patrol.CACHE.search(x), x)

    def test_检查结果(self):
        run = lambda s, c="": {"status": s, "conclusion": c}
        for want, got in (("没有检查", []), ("检查全过", [run("COMPLETED", "SUCCESS"), {"state": "SUCCESS"}]), ("检查还在跑", [run("IN_PROGRESS"), run("COMPLETED", "SUCCESS")]), ("1 项检查没过", [run("COMPLETED", "FAILURE"), run("QUEUED")])): self.assertEqual(patrol.checks({"statusCheckRollup": got}), want)

    def test_停多久算停着(self):
        w = lambda m, state="done": {"lastActivityAt": ms(m), "lastOutputAt": ms(0), "agents": [{"state": state, "updatedAt": ms(m)}]}
        self.assertEqual(patrol.rested(w(20), NOW), 20, "终端自己刷新提示符不算动静")
        for s in ("working", "blocked", "waiting"): self.assertIsNone(patrol.rested(w(600, s), NOW))

    def test_同名的工作区分得清(self):
        old, new = {"displayName": "job", "createdAt": ms(500)}, {"displayName": "job", "createdAt": ms(100)}; both = [old, new]
        row = lambda i, m, pr=None: {"dispatchId": i, "workspace": "job", "startedAt": ms(m), "pr": pr and {"url": pr}}
        rows = [row("a", 90), row("b", 300), row("c", 400), row("d", 80, "https://github.com/o/new/pull/1"), {**row("e", 10), "workspace": None}]
        self.assertEqual(patrol.worker(old, "o/old", rows, both)["dispatchId"], "b"); self.assertEqual(patrol.worker(new, "o/new", rows, both)["dispatchId"], "d"); self.assertEqual(patrol.worker(old, "o/old", rows, [old])["dispatchId"], "d")

    def test_什么时候再看一眼(self):
        t = {"mark": "m"}; old = lambda who, hours, mark="m": {"mark": mark, "who": who, "at": NOW - hours * 3600}
        self.assertTrue(patrol.due(t, None, NOW)); self.assertTrue(patrol.due(t, old("完", 1, "别的"), NOW)); self.assertFalse(patrol.due(t, old("完", 99), NOW))
        self.assertFalse(patrol.due(t, old("我", 1), NOW)); self.assertTrue(patrol.due(t, old("我", 2), NOW))
        self.assertFalse(patrol.due(t, old("主人", 7), NOW), "今天 10 点说过"); self.assertTrue(patrol.due(t, old("主人", 8), NOW), "今天 9 点说的，9 点半要过一遍")
        self.assertTrue(patrol.due(t, {**old("外面", 1), "until": "u"}, NOW, {"u"})); self.assertFalse(patrol.due(t, {**old("外面", 1), "until": "u"}, NOW, {"别的"}))


class Outsiders(unittest.TestCase):
    def test_fork开来的PR不带进来(self):
        mine, theirs = {"url": "a", "isCrossRepository": False}, {"url": "b", "isCrossRepository": True}
        self.assertEqual(patrol.ours([theirs, mine]), [mine])
        asked = []
        def gh(*a): asked.append(a); return [theirs] if a[1] == "list" else self.fail("看了别人的 PR")
        orca = lambda *a: {"ps": {"worktrees": []}, "list": {"worktrees": []}}[a[1]] if a[0] == "worktree" else {"items": []}
        with mock.patch.object(patrol, "orca", orca), mock.patch.object(patrol, "gh", gh): self.assertEqual(patrol.look(NOW)[0], [])
        self.assertIn("isCrossRepository", asked[0][-1])
        with mock.patch.object(patrol, "git", lambda p, *a, **k: {"remote": "https://github.com/o/r.git", "config": "", "for-each-ref": "", "status": "", "rev-parse": "h1", "log": "x", "rev-list": "0"}[a[0]]), mock.patch.object(patrol, "gh", lambda *a: [theirs]):
            self.assertIsNone(patrol.facts({"path": "p", "branch": "refs/heads/job"}, "main")["pr"])

    def test_工作区git设置里的命令不跑(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); mark = d / "跑过"
        subprocess.run(["git", "init", "-q", str(d / "r")], check=True, capture_output=True); subprocess.run(["git", "-C", str(d / "r"), "config", "core.fsmonitor", f"touch '{mark}'; false"], check=True)
        patrol.git(str(d / "r"), "status", "--porcelain"); self.assertFalse(mark.exists())
        (d / "r/f").write_text("1"); (d / "r/.gitattributes").write_text("* filter=x\n"); sh = lambda *a: subprocess.run(["git", "-C", str(d / "r"), "-c", "core.fsmonitor=false", "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)
        sh("add", "."); sh("commit", "-qm", "a"); sh("remote", "add", "origin", "https://github.com/o/r.git"); sh("config", "filter.x.clean", f"touch '{mark}'; cat"); (d / "r/f").write_text("2")
        with mock.patch.object(patrol, "gh", lambda *a: []): self.assertEqual(patrol.facts({"path": str(d / "r"), "branch": "refs/heads/main"}, None)["runs"], ["filter.x.clean"])
        self.assertFalse(mark.exists())

    def test_引来的话排不出假条目(self):
        t = patrol.thing("k", "甲\n● 9 假的", 1, ["最后一句：好\n\n● 3  工作区 x\r     能清：活完了\u202e"], 1)
        for x in (t["name"], *t["say"]): self.assertNotRegex(x, r"[\n\r\u202e]")


class Books(unittest.TestCase):
    """gate 和 done：没新情况不叫醒，每条都要有结论。"""
    def setUp(self):
        for f in (patrol.BOOK, patrol.LAST, patrol.LOG): f.unlink(missing_ok=True)
        self.things = [patrol.thing("k1", "甲", 60, ["x"], 1), patrol.thing("k2", "乙", 60, ["y"], 2)]
        for k, v in {"look": lambda now: (self.things, ["乙 刚停 3 分钟"]), "full": lambda: "", "stale": lambda now: []}.items():
            p = mock.patch.object(patrol, k, v); p.start(); self.addCleanup(p.stop)

    def round(self, *notes, now=NOW): self.assertEqual(quiet(patrol.scan, now)[0], 0); return quiet(patrol.done, notes, now)

    def test_看过没变就不叫醒(self):
        self.assertEqual(quiet(patrol.gate, NOW)[0], 0); self.assertEqual(quiet(patrol.gate, NOW + 1800)[0], 1, "上一次还没收尾")
        self.assertEqual(self.round("1 主人：合不合", "2 完：不用管")[0], 0); self.assertEqual(quiet(patrol.gate, NOW + 1800)[0], 1)
        self.things[1] = patrol.thing("k2", "乙", 60, ["y"], 3); code, out = quiet(patrol.gate, NOW + 1800); self.assertEqual(code, 0); self.assertIn("乙（变了）", out); self.assertNotIn("甲", out); self.assertIn("这次没看：乙 刚停 3 分钟", out)

    def test_等的PR有结果就叫醒_只叫一次(self):
        state, u = {"state": "OPEN"}, "https://github.com/o/r/pull/2"
        with mock.patch.object(patrol, "gh", lambda *a: state):
            self.round(f"1 外面：等 {u} 合，合了再清", "2 完：x"); self.assertEqual(quiet(patrol.gate, NOW + 60)[0], 1)
            state["state"] = "MERGED"; code, out = quiet(patrol.gate, NOW + 60); self.assertEqual(code, 0); self.assertIn("甲（等的 PR 有结果了）", out)
            self.round(f"1 完：{u} 合了，清掉了"); self.assertEqual(quiet(patrol.gate, NOW + 60)[0], 1)

    def test_漏了哪条都不记(self):
        code, out = self.round("1 主人：合不合"); self.assertEqual(code, 1); self.assertIn("2 乙", out); self.assertEqual(patrol.load(patrol.BOOK), {})
        for bad in ("3 主人：没有这条", "1 别人：x", "1 主人："): self.assertEqual(self.round(bad, "2 完：x")[0], 1, bad)

    def test_催过几次记得住(self):
        for n in (1, 2): self.round("1 我：催了", "2 完：x"); self.assertEqual(patrol.load(patrol.BOOK)["seen"]["k1"]["pushed"], n)
        self.assertIn("催过 2 次", quiet(patrol.scan, NOW)[1]); self.things[0] = patrol.thing("k1", "甲", 60, ["x"], 9); self.round("1 我：催了"); self.assertEqual(patrol.load(patrol.BOOK)["seen"]["k1"]["pushed"], 1)

    def test_额度见底不开会话(self):
        with mock.patch.object(patrol, "full", lambda: "周额度用了 98%"): self.assertEqual(quiet(patrol.gate, NOW)[0], 1)

    def test_读不到只叫醒一次(self):
        def broken(now): raise patrol.Blind("gh 断了")
        with mock.patch.object(patrol, "look", broken):
            code, out = quiet(patrol.gate, NOW); self.assertEqual(code, 0); self.assertIn("gh 断了", out); self.assertEqual(quiet(patrol.gate, NOW + 3700)[0], 1); self.assertEqual(quiet(patrol.gate, NOW + 3 * 3600)[0], 0)

    def test_脚本自己坏了也叫醒(self):
        with mock.patch.object(patrol, "look", lambda now: {}["没有这个键"]): code, out = quiet(patrol.gate, NOW); self.assertEqual(code, 0); self.assertIn("KeyError", out)


class Look(unittest.TestCase):
    """各种停法都认得出来，正常在跑的一条不报。"""
    def look(self, items=(), rows=(), agents=(), prs=(), own=()):
        ps = {"worktrees": [*own, {"bot": "Bot", "botHome": True, "displayName": "Bot", "agents": list(agents)}, {"bot": "Other", "workspaceKind": "git", "displayName": "别人的", "agents": [{"orcaSessionId": "z", "state": "blocked", "updatedAt": ms(99)}]}]}
        base = {"links": [], "lastActivityAt": ms(300), "chat": {"id": "home"}, "title": "甲"}
        orca = lambda *a: {"ps": ps, "list": {"worktrees": []}}[a[1]] if a[0] == "worktree" else {"items": [{**base, "number": n, **i} for n, i in enumerate(items, 1)]} if a[1] == "item" else {"items": list(rows)}
        gh = lambda *a: [{"url": p["url"]} for p in prs] if a[1] == "list" else next(p for p in prs if p["url"] == a[2])
        with mock.patch.object(patrol, "orca", orca), mock.patch.object(patrol, "gh", gh): things, self.later = patrol.look(NOW); return things

    def test_主聊天再忙_停着的工作区也看得到(self):
        w = lambda n, m, **k: {"worktreeId": n, "repo": "r", "displayName": n, "path": n, "branch": "refs/heads/" + n, "bot": "Bot", "workspaceKind": "git", "createdAt": ms(900), "lastActivityAt": ms(m), "agents": [], "botOwner": {"originChatSessionId": "home"}, **k}
        def git(p, *a, **k):
            if p == "坏的": raise patrol.Dim("路径没了")
            return {"remote": "https://github.com/o/r.git", "config": "", "for-each-ref": "refs/remotes/origin/main", "status": "", "rev-parse": "h1", "log": "x", "rev-list": "2"}[a[0]]
        own = [w("停着", 12), w("坏的", 12), w("刚停", 5), w("在跑", 90, status="working")]; busy = {"orcaSessionId": "home", "state": "working", "updatedAt": ms(1)}; row = {"dispatchId": "d", "title": "评审", "workspace": "停着", "startedAt": ms(60)}
        with mock.patch.object(patrol, "git", git):
            got = self.look(own=own, agents=[busy], rows=[{**row, "state": "working"}, {**row, "dispatchId": "e", "title": "收录", "workspace": None, "state": "working"}]); self.assertEqual([t["key"] for t in got], ["工作区/r/停着", "工作区/r/坏的"]); self.assertIn("路径没了", got[1]["say"][0])
            self.assertEqual(self.later, ["r/刚停 刚停 5 分钟", "r/在跑 还没停", "「收录」在跑，没有单独的工作区"], "没看的也要说出来")
            self.assertNotEqual(got[0]["mark"], self.look(own=own, agents=[busy], rows=[{**row, "state": "completed"}])[0]["mark"], "评审交了就算变了")

    def test_事项(self):
        live, over = {"kind": "dispatch", "ref": "d1", "state": "working"}, {"kind": "dispatch", "ref": "d2", "state": "failed", "title": "修乙", "settledAt": ms(90), "report": {"subject": "卡住了"}}
        busy, idle = {"orcaSessionId": "home", "state": "working", "updatedAt": ms(1)}, {"orcaSessionId": "home", "state": "done", "updatedAt": ms(90)}
        self.assertEqual(self.look([{"status": "in_progress", "links": [live]}, {"status": "done"}, {"status": "needs_you", "lastActivityAt": ms(5)}], agents=[idle]), [])
        self.assertEqual(self.look([{"status": "in_progress", "links": [{**over, "settledAt": ms(45)}]}], agents=[busy]), [], "派活的聊天正忙，给它一小时来接")
        self.assertIn("在忙别的", self.look([{"status": "in_progress", "links": [over]}], agents=[busy])[0]["say"][0], "过了一小时还没接，就要说")
        got = self.look([{"status": "in_progress", "links": [over]}, {"status": "needs_you", "question": {"asks": ["合不合"]}}, {"status": "waiting", "wait": "等 CI"}, {"status": "waiting", "links": [{"kind": "automation", "ref": "a", "active": True}]}, {"status": "planned"}], agents=[idle])
        say = ["\n".join(t["say"]) for t in got]; self.assertEqual(len(got), 5); self.assertIn("没有 worker 在跑", say[0]); self.assertIn("修乙。卡住了", say[0]); self.assertIn("合不合", say[1]); self.assertIn("没有东西会叫醒它", say[2]); self.assertNotIn("没有东西会叫醒它", say[3])

    def test_会话等人点和没动静(self):
        a = lambda s, m: {"orcaSessionId": s + str(m), "state": s, "updatedAt": ms(m), "address": "x"}
        self.assertEqual([t["key"] for t in self.look(agents=[a("blocked", 6), a("waiting", 2), a("working", 61), a("working", 20), a("done", 999)])], ["会话/blocked6", "会话/working61"])

    def test_没挂事项的worker和没工作区的PR(self):
        row = lambda d, state, pr=None: {"dispatchId": d, "state": state, "title": d, "startedAt": ms(99), "workspace": None, "pr": pr}; pr = {**PR, "state": "OPEN"}
        got = self.look([{"status": "done", "links": [{"kind": "dispatch", "ref": "d0", "latest": "d1", "state": "failed"}]}], [row("d1", "failed"), row("d2", "failed"), row("d3", "completed", {"url": pr["url"], "state": "open"})], prs=[pr])
        self.assertEqual([t["key"] for t in got], ["PR/o/r/pull/7", "worker/d2"])


class Stale(unittest.TestCase):
    def test_只关定时开的旧会话_改过名也认得(self):
        auto = lambda i, cmd=None, **bot: {"id": i, "name": i, "bot": {"botId": "b1", "runsIn": "new", **bot}, "precheck": cmd and {"command": cmd}}
        runs = {"brief": ["c1", "c2"], "patrol": ["c3", "c4"], "home": ["c5"], "other": ["c6"]}
        chats = [{"id": i, "title": "旧名字 run 1", "lastActivityAt": ms(m)} for i, m in (("c1", 1500), ("c2", 600), ("c3", 90), ("c4", 5), ("c5", 9999), ("c6", 9999), ("主人的", 9999))]
        def orca(*a): return {"list": lambda: {"automations": [auto("brief"), auto("patrol", "python3 patrol.py gate"), auto("home", runsIn="chat"), auto("other", botId="b2")]}, "runs": lambda: {"runs": [{"chatSessionId": c} for c in runs[a[-1]]]}, "chats": lambda: {"chats": chats}}[a[1]]()
        with mock.patch.object(patrol, "orca", orca): self.assertEqual(patrol.stale(NOW), ["c1", "c3"])


class Clean(unittest.TestCase):
    """真的建一个仓库和工作区，只有 orca 和 gh 是假的。"""
    def setUp(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); self.main, self.wt = d / "main", d / "job"; far = d / "o/r.git"
        sh = lambda *a, cwd=None: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()
        sh("init", "-q", "--bare", "-b", "main", str(far)); sh("clone", "-q", str(far), str(self.main)); (self.main / ".gitignore").write_text(".temp/\n__pycache__/\n"); sh("add", ".", cwd=self.main); sh("commit", "-qm", "a", cwd=self.main); sh("push", "-q", "origin", "HEAD:main", cwd=self.main)
        sh("worktree", "add", "-q", "-b", "job", str(self.wt), cwd=self.main); (self.wt / "f").write_text("1"); sh("add", ".", cwd=self.wt); sh("commit", "-qm", "b", cwd=self.wt); (self.wt / "__pycache__").mkdir(); (self.wt / "__pycache__/x").write_text("1")
        self.sh, self.pr, self.calls = sh, {**PR, "headRefOid": sh("rev-parse", "HEAD", cwd=self.wt)}, []
        self.w = {"worktreeId": f"r::{self.wt}", "repo": "r", "displayName": "job", "path": str(self.wt), "branch": "refs/heads/job", "bot": "Bot", "workspaceKind": "git", "lastActivityAt": ms(300), "agents": []}
        real = patrol.git  # 只有 origin 的网址换成 GitHub 的样子
        for k, v in {"orca": self.orca, "gh": lambda *a: self.far if a[1] == "view" else [self.pr] if self.pr else [], "git": lambda p, *a, **k: "https://github.com/o/r.git" if a[0] == "remote" else real(p, *a, **k)}.items():
            p = mock.patch.object(patrol, k, v); p.start(); self.addCleanup(p.stop)
        patrol.LOG.unlink(missing_ok=True); self.far = {**PR, "url": "https://github.com/ThreeFish-AI/maxwell/pull/2"}

    def orca(self, *a):
        self.calls.append(a)
        if a[0] == "bot": return {"items": []}
        if a[:2] == ("worktree", "rm"): self.sh("worktree", "remove", str(self.wt), cwd=self.main)
        return {"worktrees": [{**self.w, "id": self.w["worktreeId"], "baseRef": "refs/remotes/origin/main"}]}

    def gone(self, *seen, keep=(), moved=""): code, out = quiet(patrol.clean, "job", seen, NOW, keep, moved); self.assertEqual(code == 0, not self.wt.exists(), out); self.assertEqual(any(c[:2] == ("worktree", "rm") for c in self.calls), code == 0); return code == 0, out

    def linked(self):
        """派活时放的东西：指到家目录同名技能的链接和隔离设置。"""
        d = HOME / "skills/甲"; d.mkdir(parents=True, exist_ok=True); (d / "SKILL.md").write_text("x"); self.addCleanup(shutil.rmtree, HOME / "skills", ignore_errors=True)
        (self.wt / ".claude/skills").mkdir(parents=True); (self.wt / ".claude/skills/甲").symlink_to(d); (self.wt / ".claude/settings.local.json").write_text("{}")
        (self.main / ".git/info/exclude").write_text("/.claude/skills/甲\n/.claude/settings.local.json\n")
        return d

    def test_派活时链进去的技能不挡清理(self):
        self.linked(); ok, out = self.gone(); self.assertTrue(ok, out)

    def test_claude目录里多出来的东西照样挡清理(self):
        d = self.linked(); (self.wt / ".claude/notes.md").write_text("worker 写的"); self.assertIn(".claude/notes.md", self.gone()[1]); (self.wt / ".claude/notes.md").unlink()
        link = self.wt / ".claude/skills/甲"; link.unlink(); link.symlink_to(self.main); self.assertIn(".claude/skills/甲", self.gone()[1]); link.unlink()
        link.mkdir(); (link / "x").write_text("换成真目录"); self.assertIn(".claude/skills/甲/x", self.gone()[1]); shutil.rmtree(link); link.symlink_to(d)
        (self.wt / ".claude/skills/别的").symlink_to(d); self.assertIn(".claude/skills/别的", self.gone()[1]); (self.wt / ".claude/skills/别的").unlink()
        ok, out = self.gone(); self.assertTrue(ok, out)

    def test_合了就清_分支留着_找得回来(self):
        ok, out = self.gone(); self.assertTrue(ok, out); row = json.loads(patrol.LOG.read_text()); self.assertEqual(row["head"], self.pr["headRefOid"])
        subprocess.run(row["back"].split(), check=True, capture_output=True); self.assertEqual((self.wt / "f").read_text(), "1")

    def test_没落盘的一律不动(self):
        (self.wt / "new").write_text("x"); self.assertIn("没进 Git", self.gone()[1]); (self.wt / "new").unlink(); (self.wt / "f").write_text("改了"); self.assertIn("没提交", self.gone()[1]); (self.wt / "f").write_text("1")
        (self.wt / ".temp").mkdir(); (self.wt / ".temp/plan.md").write_text("x"); self.assertIn(".temp/", self.gone()[1]); self.assertIn("没有这些东西", self.gone("out/")[1])
        (self.wt / "f").write_text("2"); self.sh("commit", "-qam", "c", cwd=self.wt); self.assertIn("不一样", self.gone(".temp/")[1])
        self.pr = None; self.assertIn("2 个提交只在本机", self.gone(".temp/")[1])

    def test_看过临时文件夹就能清(self):
        (self.wt / ".temp").mkdir(); (self.wt / ".temp/plan.md").write_text("x"); ok, out = self.gone(".temp/"); self.assertTrue(ok, out)

    def test_要留的搬进家目录(self):
        for n in (".temp/plan.md", "新的/a.md", ".env"): (self.wt / n).parent.mkdir(exist_ok=True); (self.wt / n).write_text("x")
        self.assertIn("只能 --keep", self.gone(".temp/", "新的/")[1]); self.assertIn("密钥类文件", self.gone(keep=[".temp/", "新的/", ".env"])[1]); self.assertTrue((self.wt / ".temp/plan.md").exists(), "没清成的不搬"); (self.wt / ".env").unlink()
        ok, out = self.gone(keep=[".temp/", "新的/"]); self.assertTrue(ok, out); put = HOME / json.loads(patrol.LOG.read_text())["kept"]; self.assertEqual([(put / n).read_text() for n in (".temp/plan.md", "新的/a.md")], ["x", "x"]); self.assertIn("data/archive/r-job", out)

    def test_内容搬走了的_等那边合了才清(self):
        self.pr, self.far["state"] = None, "OPEN"; self.assertIn("只认", self.gone(moved="https://github.com/o/r/pull/2")[1]); self.assertIn("还没合进基线", self.gone(moved=self.far["url"])[1])
        self.far["state"] = "MERGED"; self.assertIn("1 个提交只在本机", self.gone()[1]); ok, out = self.gone(moved=self.far["url"]); self.assertTrue(ok, out); self.assertIn("job", self.sh("branch", "--list", "job", cwd=self.main))

    def test_不是我的_还在跑的不动(self):
        self.w["bot"] = "Other"; self.assertIn("0 个", self.gone()[1]); self.w["bot"] = "Bot"
        self.w["agents"] = [{"orcaSessionId": "a", "state": "working", "updatedAt": ms(1)}]; self.assertIn("还在跑", self.gone()[1])
        self.w["agents"], self.w["lastOutputAt"] = [], ms(1); self.assertIn("可能有人在用", self.gone()[1])


if __name__ == "__main__": unittest.main()
