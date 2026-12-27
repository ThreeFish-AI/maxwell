"""patrol.py 的自测，不联网，不碰真的工作区：python3 -I test_patrol.py。"""
import contextlib, datetime as dt, importlib.util, io, json, os, pathlib, subprocess, sys, tempfile, unittest
from unittest import mock

HOME = pathlib.Path(tempfile.mkdtemp(prefix="maxwell-patrol-")); os.environ["MAXWELL_HOME"] = str(HOME)
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("patrol", pathlib.Path(__file__).resolve().parents[1] / "action/scripts/patrol.py")
patrol = importlib.util.module_from_spec(spec); spec.loader.exec_module(patrol)
(HOME / "bot.json").write_text('{"id": "b1", "name": "Bot"}'); (HOME / "data/ledger").mkdir(parents=True)

NOW = dt.datetime(2026, 12, 27, 17, 0).timestamp()
ms = lambda minutes: (NOW - minutes * 60) * 1000
PR = {"number": 7, "title": "t", "url": "https://github.com/o/r/pull/7", "state": "MERGED", "isDraft": False, "mergeable": "UNKNOWN", "reviewDecision": "", "headRefOid": "h1", "updatedAt": "2026-12-26T00:00:00Z", "statusCheckRollup": []}
FACT = {"head": "h1", "dirty": [], "kept": [], "only": 0, "ahead": 3, "pr": PR}


def quiet(fn, *a):
    """跑一遍，回退出码和打印的话。"""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try: code = fn(*a)
        except SystemExit as e: code, _ = 1, print(e.code)
    return code, out.getvalue()


class Judge(unittest.TestCase):
    def no(self, idle=600, seen=(), pinned=False, **f): return patrol.why_not({"isPinned": pinned}, {**FACT, **f}, idle, seen)

    def test_合了而且停在同一个提交才算能清(self):
        self.assertEqual(self.no(), []); self.assertEqual(self.no(pr={**PR, "state": "CLOSED"}), ["PR 关了，没合进去"])
        for x in ({"head": "h2"}, {"pr": {**PR, "state": "OPEN"}}, {"dirty": ["a"]}, {"kept": [".temp/"]}, {"pinned": True}, {"pr": None, "only": 2}, {"pr": None}, {"pr": None, "ahead": None}): self.assertTrue(self.no(**x), x)

    def test_没提交过的停满一天才清(self):
        self.assertTrue(self.no(pr=None, ahead=0)); self.assertEqual(self.no(pr=None, ahead=0, idle=1440), [])

    def test_没进Git的要点名看过(self):
        self.assertEqual(self.no(kept=[".temp/"], seen=[".temp/"]), []); self.assertIn("out/", self.no(kept=[".temp/", "out/"], seen=[".temp/"])[0])
        for x in (".claude/", "a/__pycache__/", "apps/x/node_modules/", "src/a.egg-info/"): self.assertTrue(patrol.CACHE.search(x), x)
        for x in (".temp/", "out/", "dist/", ".env", "data/a.mp4"): self.assertFalse(patrol.CACHE.search(x), x)

    def test_检查结果(self):
        run = lambda s, c="": {"status": s, "conclusion": c}
        for want, got in (("没有检查", []), ("检查全过", [run("COMPLETED", "SUCCESS"), {"state": "SUCCESS"}]), ("检查还在跑", [run("IN_PROGRESS"), run("COMPLETED", "SUCCESS")]), ("1 项检查没过", [run("COMPLETED", "FAILURE"), run("QUEUED")])): self.assertEqual(patrol.checks({"statusCheckRollup": got}), want)

    def test_停多久算停着(self):
        w = lambda m, state="done": {"lastActivityAt": ms(m), "agents": [{"state": state, "updatedAt": ms(m)}], "botOwner": {"originChatSessionId": "c"}}
        self.assertIsNone(patrol.rested(w(20), {}, NOW)); self.assertEqual(patrol.rested(w(40), {}, NOW), 40)
        self.assertIsNone(patrol.rested(w(40), {"c": "working"}, NOW), "派活的聊天正忙，再等等"); self.assertEqual(patrol.rested(w(130), {"c": "working"}, NOW), 130)
        for s in ("working", "blocked", "waiting"): self.assertIsNone(patrol.rested(w(600, s), {}, NOW))

    def test_什么时候再看一眼(self):
        t = {"mark": "m"}; old = lambda who, hours, mark="m": {"mark": mark, "who": who, "at": NOW - hours * 3600}
        self.assertTrue(patrol.due(t, None, NOW)); self.assertTrue(patrol.due(t, old("完", 1, "别的"), NOW)); self.assertFalse(patrol.due(t, old("完", 99), NOW))
        self.assertFalse(patrol.due(t, old("我", 1), NOW)); self.assertTrue(patrol.due(t, old("我", 2), NOW))
        self.assertFalse(patrol.due(t, old("主人", 7), NOW), "今天 10 点说过"); self.assertTrue(patrol.due(t, old("主人", 8), NOW), "今天 9 点说的，9 点半要过一遍")


class Outsiders(unittest.TestCase):
    def test_fork开来的PR不带进来(self):
        mine, theirs = {"url": "a", "isCrossRepository": False}, {"url": "b", "isCrossRepository": True}
        self.assertEqual(patrol.ours([theirs, mine]), [mine])
        asked = []
        def gh(*a): asked.append(a); return [theirs] if a[1] == "list" else self.fail("看了别人的 PR")
        orca = lambda *a: {"ps": {"worktrees": []}, "list": {"worktrees": []}}[a[1]] if a[0] == "worktree" else {"items": []}
        with mock.patch.object(patrol, "orca", orca), mock.patch.object(patrol, "gh", gh): self.assertEqual(patrol.look(NOW)[0], [])
        self.assertIn("isCrossRepository", asked[0][-1])
        with mock.patch.object(patrol, "git", lambda p, *a: {"remote": "https://github.com/o/r.git", "status": "", "rev-parse": "h1", "log": "x", "rev-list": "0"}[a[0]]), mock.patch.object(patrol, "gh", lambda *a: [theirs]):
            self.assertIsNone(patrol.facts({"path": "p", "branch": "refs/heads/job"}, "main")["pr"])

    def test_工作区git设置里的命令不跑(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); mark = d / "跑过"
        subprocess.run(["git", "init", "-q", str(d / "r")], check=True, capture_output=True); subprocess.run(["git", "-C", str(d / "r"), "config", "core.fsmonitor", f"touch '{mark}'; false"], check=True)
        patrol.git(str(d / "r"), "status", "--porcelain"); self.assertFalse(mark.exists())


class Books(unittest.TestCase):
    """gate 和 done：没新情况不叫醒，每条都要有结论。"""
    def setUp(self):
        for f in (patrol.BOOK, patrol.LAST, patrol.LOG): f.unlink(missing_ok=True)
        self.things = [patrol.thing("k1", "甲", 60, ["x"], 1), patrol.thing("k2", "乙", 60, ["y"], 2)]
        for k, v in {"look": lambda now: (self.things, 0), "full": lambda: "", "stale": lambda now: []}.items():
            p = mock.patch.object(patrol, k, v); p.start(); self.addCleanup(p.stop)

    def round(self, *notes, now=NOW): self.assertEqual(quiet(patrol.scan, now)[0], 0); return quiet(patrol.done, notes, now)

    def test_看过没变就不叫醒(self):
        self.assertEqual(quiet(patrol.gate, NOW)[0], 0); self.assertEqual(quiet(patrol.gate, NOW + 1800)[0], 1, "上一次还没收尾")
        self.assertEqual(self.round("1 主人：合不合", "2 完：不用管")[0], 0); self.assertEqual(quiet(patrol.gate, NOW + 1800)[0], 1)
        self.things[1] = patrol.thing("k2", "乙", 60, ["y"], 3); code, out = quiet(patrol.gate, NOW + 1800); self.assertEqual(code, 0); self.assertIn("乙（变了）", out); self.assertNotIn("甲", out)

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


class Look(unittest.TestCase):
    """各种停法都认得出来，正常在跑的一条不报。"""
    def look(self, items=(), rows=(), agents=(), prs=()):
        ps = {"worktrees": [{"bot": "Bot", "botHome": True, "displayName": "Bot", "agents": list(agents)}, {"bot": "Other", "workspaceKind": "git", "displayName": "别人的", "agents": [{"orcaSessionId": "z", "state": "blocked", "updatedAt": ms(99)}]}]}
        base = {"links": [], "lastActivityAt": ms(300), "chat": {"id": "home"}, "title": "甲"}
        orca = lambda *a: {"ps": ps, "list": {"worktrees": []}}[a[1]] if a[0] == "worktree" else {"items": [{**base, "number": n, **i} for n, i in enumerate(items, 1)]} if a[1] == "item" else {"items": list(rows)}
        gh = lambda *a: [{"url": p["url"]} for p in prs] if a[1] == "list" else next(p for p in prs if p["url"] == a[2])
        with mock.patch.object(patrol, "orca", orca), mock.patch.object(patrol, "gh", gh): return patrol.look(NOW)[0]

    def test_事项(self):
        live, over = {"kind": "dispatch", "ref": "d1", "state": "working"}, {"kind": "dispatch", "ref": "d2", "state": "failed", "title": "修乙", "settledAt": ms(90), "report": {"subject": "卡住了"}}
        busy, idle = {"orcaSessionId": "home", "state": "working", "updatedAt": ms(1)}, {"orcaSessionId": "home", "state": "done", "updatedAt": ms(90)}
        self.assertEqual(self.look([{"status": "in_progress", "links": [live]}, {"status": "done"}, {"status": "needs_you", "lastActivityAt": ms(5)}], agents=[idle]), [])
        self.assertEqual(self.look([{"status": "in_progress", "links": [over]}], agents=[busy]), [], "派活的聊天正忙，它会接")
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
        for k, v in {"orca": self.orca, "gh": lambda *a: [self.pr] if self.pr else [], "git": lambda p, *a: "https://github.com/o/r.git" if a[0] == "remote" else real(p, *a)}.items():
            p = mock.patch.object(patrol, k, v); p.start(); self.addCleanup(p.stop)
        patrol.LOG.unlink(missing_ok=True)

    def orca(self, *a):
        self.calls.append(a)
        if a[:2] == ("worktree", "rm"): self.sh("worktree", "remove", str(self.wt), cwd=self.main)
        return {"worktrees": [{**self.w, "id": self.w["worktreeId"], "baseRef": "refs/remotes/origin/main"}]}

    def gone(self, *seen): code, out = quiet(patrol.clean, "job", seen, NOW); self.assertEqual(code == 0, not self.wt.exists(), out); self.assertEqual(any(c[:2] == ("worktree", "rm") for c in self.calls), code == 0); return code == 0, out

    def test_合了就清_分支留着_找得回来(self):
        ok, out = self.gone(); self.assertTrue(ok, out); row = json.loads(patrol.LOG.read_text()); self.assertEqual(row["head"], self.pr["headRefOid"])
        subprocess.run(row["back"].split(), check=True, capture_output=True); self.assertEqual((self.wt / "f").read_text(), "1")

    def test_没落盘的一律不动(self):
        (self.wt / "new").write_text("x"); self.assertIn("没提交", self.gone()[1]); (self.wt / "new").unlink()
        (self.wt / ".temp").mkdir(); (self.wt / ".temp/plan.md").write_text("x"); self.assertIn(".temp/", self.gone()[1]); self.assertIn("没有这些东西", self.gone("out/")[1])
        (self.wt / "f").write_text("2"); self.sh("commit", "-qam", "c", cwd=self.wt); self.assertIn("不一样", self.gone(".temp/")[1])
        self.pr = None; self.assertIn("2 个提交只在本机", self.gone(".temp/")[1])

    def test_看过临时文件夹就能清(self):
        (self.wt / ".temp").mkdir(); (self.wt / ".temp/plan.md").write_text("x"); ok, out = self.gone(".temp/"); self.assertTrue(ok, out)

    def test_不是我的_还在跑的不动(self):
        self.w["bot"] = "Other"; self.assertIn("0 个", self.gone()[1]); self.w["bot"] = "Bot"
        self.w["agents"] = [{"orcaSessionId": "a", "state": "working", "updatedAt": ms(1)}]; self.assertIn("还在跑", self.gone()[1])


if __name__ == "__main__": unittest.main()
