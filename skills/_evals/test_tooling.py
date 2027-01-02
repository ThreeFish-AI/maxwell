"""tooling.py 自测：python3 -B test_tooling.py。全用临时家目录；npx、git、uv、npm、orca 换成假的，每次被调用都记进一个文件。"""
import datetime as dt, hashlib, importlib.util, json, os, pathlib, shutil, subprocess, sys, tempfile, time, types, unittest

sys.dont_write_bytecode = True
SKILLS = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = SKILLS / "action/scripts/tooling.py"
PROMPT = SKILLS / "action/references/tooling-automation.txt"  # 定时用的提示词：总结里哪些行要告诉主人
FAKE = r'''
import json, os, sys, time
me, args = os.path.basename(sys.argv[0]), sys.argv[1:]  # 只导入这几个：假命令起得快，整套测试才跑得进 30 秒
if me == "uv" and os.environ.get("UV_LOCK_TIMEOUT"): args.append("UV_LOCK_TIMEOUT=" + os.environ["UV_LOCK_TIMEOUT"])  # 等锁最多等几秒：记进调用记录，好核对
cfg, log = json.load(open(os.environ["FAKE_SETUP"])), os.environ["FAKE_LOG"]
with open(log, "a") as f: f.write(json.dumps([me, *args]) + "\n")  # 每次调用都先记下来，再干活
def emit(s): print(s); sys.exit(0)
def same(a, b): return os.path.expanduser(a).rstrip("/") == os.path.expanduser(b).rstrip("/").removesuffix("/.git")

if me == "npx" and args[:2] == ["--yes", "skills"]:
    if args[2:4] == ["check", "-g"]:  # 查上游：清单读不出来的时候什么都不打、退出 1
        for path, text in cfg.get("append", []):  # 脚本扫完用量以后，会话又写了一行
            t = time.time()
            with open(path, "a") as h: h.write(text.replace("{now}", time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(t)) + ".%03dZ" % int(t % 1 * 1000)))
        if cfg.get("check") != "": emit(json.dumps(cfg.get("check", [])))
    if args[2] == "update":  # 升级：可以配成报错、把真目录里的 SKILL.md 删掉
        name = args[3]; real = os.path.join(cfg["home"], ".agents/skills", name)
        if name in cfg.get("fail", []): sys.exit(1)
        if name in cfg.get("drop", []) and os.path.isdir(real): os.remove(os.path.join(real, "SKILL.md"))
        if name in cfg.get("bump", {}):  # 升完，锁文件里那一条记上新的提交
            f = os.path.join(cfg["home"], ".agents/.skill-lock.json"); book = json.load(open(f)); book["skills"][name]["commit"] = cfg["bump"][name]; json.dump(book, open(f, "w"))
if me == "git":  # 脚本调的是 git --no-optional-locks -C <仓库> <子命令>…
    rest = args[args.index("-C") + 1:] if "-C" in args else []
    repo = next((cfg["git"][k] for k in cfg.get("git", {}) if rest and same(rest[0], k)), None)
    if repo:
        cmd = rest[1:]
        if cmd == ["symbolic-ref", "-q", "HEAD"]: sys.exit(1 if repo.get("detached") else 0)
        if cmd == ["status", "--porcelain"]: emit(" M x\n" if repo.get("dirty") else "")
        if cmd == ["pull", "--ff-only"]: sys.exit(1 if repo.get("fail") else 0)
        if cmd == ["rev-parse", "HEAD"]: emit(repo.get("after", repo["head"]))
        if cmd[:2] == ["rev-list", "--count"]: emit(str(repo.get("n", 0)))
if me == "orca" and args[:2] == ["worktree", "ps"]:
    ps = cfg.get("ps", [])
    if ps == "garbage": emit("不是 JSON")
    if ps == "truncated": emit(json.dumps({"ok": True, "result": {"worktrees": [], "truncated": True, "hostScope": {"hostIds": ["h"], "omittedHostIds": []}}}))
    mine = {"paneKey": "p:mine", "orcaSessionId": "me", "state": "working", "children": []}  # 自己这个会话：在跑也不算
    bots = [{"status": "working", "bot": "other", **({"botOwner": {"botId": "b-other"}} if kind == "派出去的活" else {"botHome": "/x/.orca/bots/other"}),  # 别的 Bot 的两种：派出去的活、Bot 自己的工作区
             "agents": [{"paneKey": f"p:{name}{kind}", "orcaSessionId": f"s-{name}{kind}", "state": state, "children": []}]} for name, state in cfg.get("bots", []) for kind in ("派出去的活", "自己的工作区")]
    emit(json.dumps({"ok": True, "result": {"worktrees": [{"status": "inactive", "agents": [mine, *ps]}, *bots], "truncated": False, "hostScope": {"hostIds": ["h"], "omittedHostIds": []}}}))
if me == "uv":  # 等缓存锁等到头：退出码不是 0，报错里有 waiting for lock；也可以报别的错
    if cfg.get("uv") == "busy": sys.stderr.write("Waiting for cache lock: /x/.cache/uv/.lock\nTimed out waiting for lock after 60 seconds\n"); sys.exit(2)
    if cfg.get("uv") == "error": sys.stderr.write("error: 盘写不进去\n"); sys.exit(1)
    emit("Removed 12 files (3.4 MB)\n")
if me == "npm": emit("Content garbage-collected: 5.6 MB\n")
emit("")
'''

SECRET = "zk" + hashlib.sha256(b"tooling-test").hexdigest()[:20]  # 假密钥，现拼：写死的密钥不让进仓库
TODAY = dt.date.today()
SKILL, PLUGIN, MCP = "技能", "插件", "MCP"
spec = importlib.util.spec_from_file_location("tooling", SCRIPT); tooling = importlib.util.module_from_spec(spec); spec.loader.exec_module(tooling)  # 只为单测读会话记录的那一个函数


def iso(n): return (TODAY - dt.timedelta(days=n)).isoformat()


def call(n, skill, key=None, file="1"):  # 一行会话记录：Skill 工具加载了一次。key 省略时按 天数+技能+文件名 编号；续上的会话原样带着同一条，所以同一个 key 就是同一次调用
    return json.dumps({"type": "assistant", "timestamp": f"{iso(n)}T08:00:00.000Z", "message": {"content": [{"type": "tool_use", "id": key or f"k{n}{skill}{file}", "name": "Skill", "input": {"skill": skill}}]}})


def row(name, **x): return {"name": name, "scope": "global", "status": "up_to_date", **x}


def alone(method): method.alone = True; return method  # 这条测试直接改脚本模块的全局变量：别的测试同时跑的时候不能跑它


class Tooling(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp(prefix="tooling-test-")); self.addCleanup(shutil.rmtree, self.d, True)
        self.home, self.root, self.data = self.d / "h", self.d / "home", self.d / "home/data"  # 家目录和 Maxwell 家目录各一个
        self.home.mkdir(); (self.root / "skills").mkdir(parents=True); (self.data / "tooling").mkdir(parents=True)
        (self.d / "bin").mkdir(); fake = self.d / "bin/fake"; fake.write_text(f"#!{sys.executable}\n" + FAKE); os.chmod(fake, 0o755)
        for name in ("npx", "git", "uv", "npm", "orca", "uvx", "node"): os.symlink(fake.name, self.d / "bin" / name)
        self.cfg, self.log = {"home": str(self.home), "git": {}}, self.d / "calls.log"
        self.put = lambda p, text: (pathlib.Path(p).parent.mkdir(parents=True, exist_ok=True), pathlib.Path(p).write_text(text))[1] and pathlib.Path(p)
        self.read = lambda p: (self.data / "tooling" / p).read_text()
        self.lines = lambda p: [json.loads(l) for l in (self.data / "tooling" / p).read_text().splitlines()]
        self.everything = lambda: {p for p in self.home.rglob("*")} | {p for p in self.root.rglob("*")}  # 家目录和 Maxwell 家目录里的每一样东西

    def all_calls(self):  # 假命令记下的每一次调用：[命令名, 参数…]
        return [json.loads(l) for l in self.log.read_text().splitlines()] if self.log.exists() else []

    def calls(self, name): return [c[1:] for c in self.all_calls() if c[0] == name]  # 去掉命令名，剩下参数

    def changing(self):  # 会改东西的调用：升级、拉取、清缓存
        return [c for c in self.all_calls() if c[0] in ("uv", "npm") or c[0] == "npx" and "update" in c or c[0] == "git" and "pull" in c]

    def updates(self): return [c[c.index("update") + 1:] for c in self.calls("npx") if "update" in c]  # 升级了哪些：[技能名, -g, -y]

    def pulls(self): return [c[c.index("-C") + 1] for c in self.calls("git") if "pull" in c]  # 对哪些仓库跑了 pull

    def ran(self, dry=False, args=()):
        """跑一遍脚本，回 (退出码, 总结文本, 报错输出)。演练和 --answer 回的是它打出来的字。"""
        self.put(self.d / "setup.json", json.dumps(self.cfg))
        env = {"HOME": str(self.home), "PATH": str(self.d / "bin"), "FAKE_SETUP": str(self.d / "setup.json"), "FAKE_LOG": str(self.log),
               "ORCA_AGENT_SESSION_ID": "me", "ORCA_PANE_KEY": "p:mine", "MAXWELL_HOME": str(self.root), "TMPDIR": str(self.d), "LANG": "en_US.UTF-8"}
        r = subprocess.run([sys.executable, "-B", str(SCRIPT), *(["--dry-run"] if dry else []), *args], env=env, cwd=self.root, capture_output=True, text=True, timeout=90)
        return r.returncode, r.stdout if dry or args else self.read("summary.txt"), r.stderr

    def touch(self, p, days): os.utime(p, (time.time() - days * 86400,) * 2)

    def repo(self, name, **x):  # 一个仓库：git 的假回答记在 cfg 里
        (self.d / name / ".git").mkdir(parents=True); self.cfg["git"][str(self.d / name)] = {"head": "1" * 40, **x}
        return str(self.d / name)

    # 一台样例机器：alpha 最新；beta 落后、在用；idle 落后、40 天没用；gone 上游没了；corp-skill 是公司链接过来的。
    # 插件：beta@market 装着（装着的目录里没有 .claude-plugin/plugin.json，各插件放的地方不一样，不能拿它判好坏）；gamma@market 装着的目录不在了；corp-plugin 是公司的
    def machine(self):
        (self.home / ".claude/skills").mkdir(parents=True)
        for n in ("alpha", "beta", "idle", "gone"): self.put(self.home / f".agents/skills/{n}/SKILL.md", f"---\nname: {n}\n---\n")
        for n in ("alpha", "beta"): os.symlink(self.home / f".agents/skills/{n}", self.home / ".claude/skills" / n)
        self.put(self.d / "corp/skills-internal/SKILL.md", "---\nname: corp-skill\n---\n"); os.symlink(self.d / "corp/skills-internal", self.home / ".claude/skills/corp-skill")
        self.put(self.home / ".agents/.skill-lock.json", json.dumps({"version": 1, "skills": {
            "alpha": {"source": "https://github.com/o/r", "commit": "a" * 40}, "beta": {"source": "https://github.com/o/r", "commit": "b" * 40},
            "idle": {"source": "https://github.com/o/r", "commit": "d" * 40}, "gone": {"source": "https://github.com/o/r", "commit": "e" * 40},
            "corp-skill": {"source": "https://github.com/corp/internal/tree/main/skills/x", "commit": "f" * 40}}}))
        self.cfg["check"] = [row("alpha", hash="a" * 64), row("beta", status="outdated", hash="b" * 64, latestHash="c" * 64, compareUrl="https://github.com/o/r/compare/bbbbbbbbbbbb...cccccccccccc"),
                             row("idle", status="outdated", hash="d" * 64, latestHash="9" * 64), row("gone", status="skipped", reason="Deleted upstream"), row("corp-skill")]
        self.put(self.data / "tooling/skip-prefixes.txt", f"{self.d}/corp\n")
        self.put(self.home / ".claude/projects/p/1.jsonl", "\n".join(["半行", json.dumps({"type": "user", "message": {"content": "提到 Skill 工具"}}), call(1, "alpha"), call(2, "beta"), call(40, "idle"), call(40, "idle", "k2")]) + "\n")
        self.put(self.home / ".claude/projects/p/2.jsonl", "\n".join([call(40, "beta", "k40beta1"), call(40, "beta", file="2"), call(3, "/beta", "k3"), call(3, "beta", "k4")]) + "\n")
        for name, days in (("old", 31), ("new", 29)): self.put(self.home / f".claude/skills/.trash/{name}/x", "x"); self.touch(self.home / ".claude/skills/.trash" / name, days)
        os.symlink(self.d / "corp", self.home / ".claude/skills/.trash/link")  # 链接不删
        base = self.home / ".claude/plugins"
        self.put(base / "installed_plugins.json", json.dumps({"version": 2, "plugins": {"beta@market": [{"version": "2.0.0", "installPath": str(base / "cache/market/beta/2.0.0"), "gitCommitSha": "1" * 40}],
                                                                                                   "corp-plugin@market": [{"version": "9", "installPath": str(self.d / "corp/plugin/9")}],
                                                                                                   "gamma@market": [{"version": "1", "installPath": str(self.d / "没有这个目录")}]}}))
        self.put(base / "known_marketplaces.json", json.dumps({"market": {"source": {"source": "github", "repo": "o/market"}}, "corp-market": {"source": {"source": "github", "repo": f"{self.d}/corp"}}}))
        for v, days in (("2.0.0", 0), ("1.9.0", 40), ("1.8.0", 50)): (base / "cache/market/beta" / v).mkdir(parents=True); self.touch(base / "cache/market/beta" / v, days)
        for v, days in (("c1", 40), ("c2", 45), ("c3", 60)): (base / "cache/market/other" / v).mkdir(parents=True); self.touch(base / "cache/market/other" / v, days)
        for v, days in (("3.0.0", 100), ("2.0.0", 50), ("2.5.0", 60), ("1.0.0", 80)): (base / "cache/market/busy" / v).mkdir(parents=True); self.touch(base / "cache/market/busy" / v, days)
        (base / "cache/market/busy/3.0.0/.in_use" / str(os.getpid())).mkdir(parents=True)  # 最老的那个还有会话在用（进程活着）：不占「留最近 2 个」的名额，删的是 1.0.0
        for v, days in (("5.0.0", 100), ("4.0.0", 50), ("4.5.0", 60), ("3.0.0", 80)): (base / "cache/market/empty" / v).mkdir(parents=True); self.touch(base / "cache/market/empty" / v, days)
        (base / "cache/market/empty/5.0.0/.in_use").mkdir(parents=True)  # 记号是空的，看不穿：当在用，删的是 3.0.0
        for v, days in (("4.0.0", 80), ("3.0.0", 90), ("5.0.0", 100)): (base / "cache/market/free" / v).mkdir(parents=True); self.touch(base / "cache/market/free" / v, days)  # 每个插件留最近 2 个：删 5.0.0
        (base / "cache/market/free/4.0.0/.in_use/999999").mkdir(parents=True)  # 记号里的进程早没了：不算在用
        (base / "cache/.claude-plugin-marketplace").mkdir(parents=True); self.touch(base / "cache/.claude-plugin-marketplace", 80)  # 市场的克隆目录，不是版本
        self.put(self.home / ".claude.json", json.dumps({"mcpServers": {
            "one": {"type": "stdio", "command": "npx", "args": ["-y", "@scope/pkg@2.3.4", "--api-key", SECRET], "env": {"TOKEN": SECRET}},
            "two": {"type": "stdio", "command": "uvx", "args": ["mcp-server==1.0", "--password", SECRET], "env": {"A": "B"}},
            "web": {"type": "http", "url": f"https://mcp.example.com/x?token={SECRET}#{SECRET}"},
            "corp-mcp": {"type": "stdio", "command": "node", "args": [f"{self.d}/corp/mcp/server.js"]}}}))

    def test_会改东西的调用认得出(self):
        """输入：调用记录里一条升级、一条拉取、一条清缓存，夹着只读的查上游、看状态、看 worker。期望：只有前三条算会改东西。"""
        self.put(self.log, "".join(json.dumps(c) + "\n" for c in [["npx", "--yes", "skills", "check", "-g", "--json"], ["npx", "--yes", "skills", "update", "beta", "-g", "-y"], ["git", "--no-optional-locks", "-C", "/x", "status", "--porcelain"],
                                                                   ["git", "--no-optional-locks", "-C", "/x", "pull", "--ff-only"], ["uv", "cache", "prune"], ["orca", "worktree", "ps", "--json"]]))
        self.assertEqual([c[0] for c in self.changing()], ["npx", "git", "uv"])

    def test_会话记录只认写完了的行(self):
        """输入：一份记录三行，第三行只写了一半；之后补全，又多一行；文件后来还长了，长出来的那行也只写了一半。期望：第一次只数前两行；补全后三行各数一回；只读上次记下的大小，后来长出来的不读，读到尾也不数没写完的。"""
        f, whole, cut = self.d / "a.jsonl", call(1, "alpha", "k1"), call(2, "beta", "k2")
        f.write_text(whole + "\n" + cut[:40]); size = f.stat().st_size
        self.assertEqual([x[0] for x in tooling.loads(f, size)], ["alpha"])  # 写了一半的那行不数
        with f.open("a") as h: h.write(cut[40:] + "\n" + call(3, "idle", "k3"))  # 补全，后面又多一行（末尾没有换行）
        size = f.stat().st_size; self.assertEqual([x[0] for x in tooling.loads(f, size)], ["alpha", "beta", "idle"])
        with f.open("a") as h: h.write("\n" + cut[:30])  # 文件后来又长了：只读到上次记下的大小
        self.assertEqual([x[0] for x in tooling.loads(f, size)], ["alpha", "beta", "idle"]); self.assertEqual(len(list(tooling.loads(f))), 3)  # 不限大小读到尾，写了一半的那行也不数

    @alone
    def test_扫描开始以后才写进来的调用_这次不算_下次算(self):
        """输入：脚本记下第一份会话记录有多大以后、还没读它的时候，这份记录又被追加了一次调用（时间不早于开扫）。记完存盘，再扫一次。期望：第一次不数这一次；第二遍算的是累计次数，它恰好一回（没改过的那份不重数，重读的那份里旧的调用不再数）。"""
        d = self.d / "p"; first, late = self.put(d / "a.jsonl", call(1, "alpha", "k1") + "\n"), []
        self.put(d / "b.jsonl", call(1, "idle", "ki") + "\n")
        def rglob(pattern):  # 第一份记下大小以后、第二份还没记的时候，第一份被追加了一行
            for i, p in enumerate(sorted(d.glob(pattern))):
                if i == 1:
                    with first.open("a") as h: h.write(late[0])
                yield p
        saved, tooling.PROJECTS, tooling.DATA = (tooling.PROJECTS, tooling.DATA), types.SimpleNamespace(rglob=rglob), self.d / "data"
        try:
            now = time.time(); late.append(call(0, "beta", "k-late").replace(f"{iso(0)}T08:00:00.000Z", dt.datetime.fromtimestamp(now + 0.002, dt.UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")[:-4] + "Z") + "\n")
            one = tooling.usage(now); self.put(self.d / "data/usage.json", json.dumps(one)); two = tooling.usage(time.time())
        finally:
            tooling.PROJECTS, tooling.DATA = saved
        self.assertEqual([{k: v["count"] for k, v in run["skills"].items()} for run in (one, two)], [{"alpha": 1, "idle": 1}, {"alpha": 1, "idle": 1, "beta": 1}])

    @alone
    def test_第二遍只读上次开扫以后改过的文件(self):
        """输入：三份会话记录，第一遍都读。之后往一份里追加一次调用，再碰一份（只改修改时间、内容不变），第三份没动。第二遍。第二遍（记完存盘再扫）。期望：第一遍读三份，第二遍只读前两份。"""
        d = self.d / "p"; files = [self.put(d / f"{n}.jsonl", call(1, n, n) + "\n") for n in ("alpha", "beta", "idle")]
        read, original = [], tooling.loads
        def spy(f, limit=None): read.append(f.name); return original(f, limit)
        saved, tooling.PROJECTS, tooling.DATA, tooling.loads = (tooling.PROJECTS, tooling.DATA), d, self.d / "data", spy
        try:
            one = tooling.usage(time.time()); self.put(self.d / "data/usage.json", json.dumps(one))
            with files[0].open("a") as h: h.write(call(0, "alpha", "k-new").replace(f"{iso(0)}T08:00:00.000Z", dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")[:-4] + "Z") + "\n")
            os.utime(files[1], None); tooling.usage(time.time())
        finally:
            tooling.PROJECTS, tooling.DATA, tooling.loads = *saved, original
        self.assertEqual([sorted(read[:3]), sorted(read[3:])], [["alpha.jsonl", "beta.jsonl", "idle.jsonl"], ["alpha.jsonl", "beta.jsonl"]])

    def test_演练只读_升级拉取清缓存只说不做(self):
        """输入：样例机器、一个干净仓库、一个脏仓库，加 --dry-run。期望：打印会升 beta（不升 idle）、会拉哪个、会删哪些目录；假命令的记录里只有查上游、看 worker、看仓库状态这几样只读的，没有升级、拉取、清缓存；家目录和 Maxwell 家目录里一样东西没多没少。"""
        self.machine(); a, b = self.repo("repo-a", n=3), self.repo("repo-b", dirty=True); self.put(self.data / "tooling/repos.txt", f"{a}\n{b}\n")
        before = self.everything(); code, out, err = self.ran(dry=True)
        self.assertEqual((code, err), (0, ""), out); step = lambda n, m: out.split(n)[1].split(m)[0]
        self.assertEqual(step("第 4 步", "第 5 步").strip().splitlines(), ["升级：1 个", "  npx skills update beta -g -y"])
        self.assertEqual(step("第 5 步", "第 6 步").strip().splitlines(), ["拉取：", f"  git -C {a} pull --ff-only", f"  跳过仓库 {b}：工作区不干净"])
        self.assertEqual(step("第 6 步", "落后").strip().splitlines(), ["清缓存：", "会删回收站：1 个目录，0.0 MB", "  ~/.claude/skills/.trash/old", "会删插件旧版本：4 个目录，0.0 MB",
                         "  ~/.claude/plugins/cache/market/busy/1.0.0", "  ~/.claude/plugins/cache/market/empty/3.0.0", "  ~/.claude/plugins/cache/market/free/5.0.0", "  ~/.claude/plugins/cache/market/other/c3", "会跑 uv cache prune", "会跑 npm cache verify"])
        self.assertEqual(self.all_calls(), [["npx", "--yes", "skills", "check", "-g", "--json"], ["orca", "worktree", "ps", "--limit", "1000", "--json"],
                                            *[["git", "--no-optional-locks", "-C", r, *c] for r in (a, b) for c in (["symbolic-ref", "-q", "HEAD"], ["status", "--porcelain"])]])
        self.assertEqual(self.changing(), []); self.assertEqual(self.everything(), before)

    def test_跑一遍_升在用的_不升没用的_拉仓库_清三处_记表(self):
        """输入：样例机器，干净仓库 a、脏仓库 b、不是仓库的 c。期望：只升 beta；a 进了 3 个提交，b、c 各写一行原因；.trash/old、other/c3、free/5.0.0 删了，其余都在；三个文件的内容如下。"""
        self.machine(); a, b = self.repo("repo-a", n=3), self.repo("repo-b", dirty=True); self.put(self.data / "tooling/repos.txt", f"{a}\n# 注释\n{b}\n{self.d}/repo-c\n")
        code, out, err = self.ran()
        self.assertEqual((code, err), (0, ""), out)
        self.assertEqual(out.splitlines()[1:], ["升了 1 个：beta", "升级 beta（https://github.com/o/r）：bbbbbbb → bbbbbbb", f"拉了 {a}：进了 3 个提交",  # 假的 npx 升完不改锁文件，新旧是同一个
                         f"跳过仓库 {b}：工作区不干净", f"跳过仓库 {self.d}/repo-c：不是仓库根目录",
                         "清回收站：1 个目录，0.0 MB", "清插件旧版本：4 个目录，0.0 MB", "清 uv 缓存：Removed 12 files (3.4 MB)", "清 npm 缓存：Content garbage-collected: 5.6 MB",
                         "落后 1 个", "不在锁文件里 0 个", "坏掉的 1 个", "建议删除 0 个", "公司相关的 3 项没看"])
        self.assertEqual(self.updates(), [["beta", "-g", "-y"]]); self.assertEqual(self.pulls(), [a])
        self.assertEqual(sorted(p.relative_to(self.home).as_posix() for p in (self.home / ".claude/skills/.trash").iterdir()), [".claude/skills/.trash/link", ".claude/skills/.trash/new"])
        cache = self.home / ".claude/plugins/cache"
        self.assertEqual(sorted(p.relative_to(cache).as_posix() for p in cache.rglob("*") if p.is_dir() and ".in_use" not in p.parts), [".claude-plugin-marketplace", "market", "market/beta", "market/beta/1.8.0", "market/beta/1.9.0", "market/beta/2.0.0", "market/busy", "market/busy/2.0.0", "market/busy/2.5.0", "market/busy/3.0.0", "market/empty", "market/empty/4.0.0", "market/empty/4.5.0", "market/empty/5.0.0", "market/free", "market/free/3.0.0", "market/free/4.0.0", "market/other", "market/other/c1", "market/other/c2"])
        self.assertEqual([(r["种类"], r["名字"]) for r in self.lines("versions.jsonl")], [(SKILL, "alpha"), (SKILL, "beta"), (SKILL, "gone"), (SKILL, "idle"), (PLUGIN, "beta@market"), (PLUGIN, "gamma@market"), (MCP, "one"), (MCP, "two"), (MCP, "web")])
        by = {(r["种类"], r["名字"]): r for r in self.lines("versions.jsonl")}
        self.assertEqual({k: by[SKILL, k] for k in ("alpha", "beta", "gone", "idle")}, {
            "alpha": {"种类": SKILL, "名字": "alpha", "来源": "https://github.com/o/r", "装着的": "a" * 12, "上游最新": "a" * 12, "状态": "已最新", "最后用": iso(1), "近30天次数": 1},
            "beta": {"种类": SKILL, "名字": "beta", "来源": "https://github.com/o/r", "装着的": "b" * 12, "上游最新": "b" * 12, "状态": "已最新", "最后用": iso(2), "近30天次数": 3},  # 升完了，装着的就是最新的
            "gone": {"种类": SKILL, "名字": "gone", "来源": "https://github.com/o/r", "装着的": "e" * 12, "上游最新": "", "状态": "上游没了", "最后用": "", "近30天次数": 0},
            "idle": {"种类": SKILL, "名字": "idle", "来源": "https://github.com/o/r", "装着的": "d" * 12, "上游最新": "9" * 12, "状态": "落后", "最后用": iso(40), "近30天次数": 0}})
        self.assertEqual(by[PLUGIN, "beta@market"], {"种类": PLUGIN, "名字": "beta@market", "来源": "o/market", "装着的": "2.0.0 " + "1" * 12, "上游最新": "", "状态": "没查上游", "最后用": "", "近30天次数": 0})
        self.assertEqual((by[PLUGIN, "gamma@market"]["状态"], by[PLUGIN, "gamma@market"]["装着的"]), ("启动失败", "1"))
        self.assertEqual([by[MCP, k] for k in ("one", "two", "web")], [
            {"种类": MCP, "名字": "one", "来源": "stdio npx @scope/pkg@2.3.4", "装着的": "2.3.4", "上游最新": "", "状态": "没查上游", "最后用": "", "近30天次数": None},
            {"种类": MCP, "名字": "two", "来源": "stdio uvx mcp-server==1.0", "装着的": "1.0", "上游最新": "", "状态": "没查上游", "最后用": "", "近30天次数": None},
            {"种类": MCP, "名字": "web", "来源": "http", "装着的": "", "上游最新": "", "状态": "没查上游", "最后用": "", "近30天次数": None}])
        self.assertEqual(json.loads(self.read("remove-candidates.json")), [])
        u = json.loads(self.read("usage.json"))
        self.assertEqual(set(u), {"skills", "started", "since", "scanned"}); self.assertEqual({tuple(sorted(v)) for v in u["skills"].values()}, {("count", "days", "last")})
        self.assertEqual({k: (v["count"], v["last"]) for k, v in u["skills"].items()}, {"alpha": (1, iso(1)), "beta": (5, iso(2)), "idle": (2, iso(40))})
        self.assertEqual({k: sum(v["days"].values()) for k, v in u["skills"].items()}, {"alpha": 1, "beta": 3, "idle": 0})  # idle 那两次在 30 天外，不进 days
        self.assertEqual((u["started"], u["since"]), (TODAY.isoformat(), iso(40)))
        for text in ("半行", "Skill 工具", str(self.d), ".jsonl", "projects"): self.assertNotIn(text, self.read("usage.json"))
        saved = list((self.data / "tooling/lock-backups").glob("skill-lock-*.json"))
        self.assertEqual(len(saved), 1); self.assertEqual(json.loads(saved[0].read_text()), json.loads((self.home / ".agents/.skill-lock.json").read_text()))

    def test_升级后SKILL_md丢了_从升级前的拷贝恢复_锁文件那一条放回去(self):
        """输入：alpha 落后，假的 npx 升 alpha（实目录）时把 SKILL.md 删了；beta 排在它后面也该升。期望：alpha 的 SKILL.md 放回原处，锁文件一个字没变；alpha 不算升成，没升成就停，beta 没轮到，仓库不拉、缓存不清。"""
        self.machine(); self.cfg["drop"] = ["alpha"]; self.cfg["check"][0]["status"] = "outdated"; self.cfg["check"][0]["latestHash"] = "8" * 64; before = (self.home / ".agents/.skill-lock.json").read_text()
        code, out, err = self.ran()
        self.assertEqual((code, err), (1, ""), out)
        self.assertIn("升了 0 个", out); self.assertIn("恢复了 alpha：升完 SKILL.md 不在，放回了升级前的那份，没升成", out); self.assertIn("跳过：前面有失败，缓存没清", out); self.assertIn("落后 3 个", out)  # alpha、beta、idle 都还落后
        self.assertEqual(self.updates(), [["alpha", "-g", "-y"]]); self.assertIn("name: alpha", (self.home / ".agents/skills/alpha/SKILL.md").read_text())
        self.assertEqual(json.loads((self.home / ".agents/.skill-lock.json").read_text()), json.loads(before)); self.assertEqual(self.pulls(), [])
        self.assertEqual([p.name for p in self.d.iterdir() if p.name.startswith("tooling-")], [], "升级前的拷贝跑完就清")

    def test_升完SKILL_md不在_恢复了也不算升成(self):
        """输入：假的 npx 升 beta（软链接）时把真目录里的 SKILL.md 删了；清单里一个干净仓库。期望：总结写「升了 0 个」「恢复了 beta」「跳过：前面有失败，缓存没清」，仓库不拉、缓存不清，退出码 1；表里 beta 落后、上游最新是新哈希；SKILL.md 回到真目录，软链接还在，锁文件一个字没变。"""
        self.machine(); self.cfg["drop"] = ["beta"]; a = self.repo("repo-a", n=3); self.put(self.data / "tooling/repos.txt", a + "\n"); before = (self.home / ".agents/.skill-lock.json").read_text()
        code, out, err = self.ran()
        self.assertEqual((code, err), (1, ""), out)
        self.assertEqual(out.splitlines()[1:4], ["升了 0 个", "恢复了 beta：升完 SKILL.md 不在，放回了升级前的那份，没升成", "跳过：前面有失败，缓存没清"]); self.assertIn("落后 2 个", out)
        self.assertEqual((self.updates(), self.pulls(), self.calls("uv")), ([["beta", "-g", "-y"]], [], [])); self.assertTrue((self.home / ".claude/skills/.trash/old").is_dir())
        beta = {(r["种类"], r["名字"]): r for r in self.lines("versions.jsonl")}[SKILL, "beta"]
        self.assertEqual((beta["状态"], beta["装着的"], beta["上游最新"]), ("落后", "b" * 12, "c" * 12))  # 放回去的是旧的那份，上游最新的照旧记新哈希
        self.assertIn("name: beta", (self.home / ".claude/skills/beta/SKILL.md").read_text()); self.assertTrue((self.home / ".claude/skills/beta").is_symlink())
        self.assertEqual(json.loads((self.home / ".agents/.skill-lock.json").read_text()), json.loads(before))
        self.assertEqual([p.name for p in self.d.iterdir() if p.name.startswith("tooling-")], [], "升级前的拷贝跑完就清")

    def test_升级或拉取被跳过的每种原因_提示词都让主人看得到(self):
        """输入：提示词一份；再跑四遍脚本：orca 找不到命令；有 worker 在跑；四个仓库各因为一种原因不能拉（不在分支上、工作区不干净、拉取报错、不是仓库根目录），另一个干净；升级报错。
        期望：四遍总结里说升级或拉取没做的行一共 7 行，内容如下；每一行都按提示词的上报清单要告诉主人，不然定时天天回 NO_REPLY，主人不知道升级和拉取停了。"""
        rules = [l.split("「")[1].split("」")[0] for l in PROMPT.read_text().splitlines() if l.startswith("- 「")]  # 上报清单：每条是行首该有的字（「建议删除 N 个」那条带条件，这里用不上）
        self.machine(); a = self.repo("repo-a"); b, c, e = self.repo("repo-b", detached=True), self.repo("repo-c", dirty=True), self.d / "repo-e"
        d = self.repo("repo-d", fail=True); self.put(self.data / "tooling/repos.txt", f"{a}\n{b}\n{c}\n{d}\n{e}\n")
        (self.d / "bin/orca").unlink(); lost = self.ran()[1]; os.symlink(self.d / "bin/fake", self.d / "bin/orca")
        self.cfg["ps"] = [{"orcaSessionId": "s2", "paneKey": "p:2", "state": "working", "children": []}]; worker = self.ran()[1]
        self.cfg["ps"] = []; repos = self.ran()[1]
        self.cfg["fail"] = ["beta"]; broke = self.ran()[1]
        skipped = [l for l in (lost + worker + repos + broke).splitlines() if any(n in l for n in ("orca worktree ps", "有 worker 在跑", "跳过仓库", "前面有失败"))]
        self.assertEqual(skipped, [
            "跳过：升级和拉取。orca worktree ps 读不出来（找不到命令），当作有 worker 在跑", "跳过：有 worker 在跑",
            f"跳过仓库 {b}：不在分支上", f"跳过仓库 {c}：工作区不干净", f"跳过仓库 {d}：拉取报错（退出码 1），没有强行合", f"跳过仓库 {e}：不是仓库根目录", "跳过：前面有失败，缓存没清"])
        self.assertEqual([l for l in skipped if not any(l.startswith(r) for r in rules)], [], "有哪种没做，没让主人看到")

    def test_uv缓存忙_这次没清_不算失败(self):
        """输入：uv cache prune 等缓存锁等到头（退出码 2，报错里有 waiting for lock）。期望：总结写「清 uv 缓存：缓存忙，这次没清」，行首不是失败也不是跳过，退出码 0；等锁最多 60 秒，没加 --force。"""
        self.machine(); self.cfg["uv"] = "busy"
        code, out, err = self.ran()
        self.assertEqual((code, err), (0, ""), out); self.assertIn("清 uv 缓存：缓存忙，这次没清", out); self.assertFalse([l for l in out.splitlines() if l.startswith(("失败", "跳过"))], out)
        self.assertEqual(self.calls("uv"), [["cache", "prune", "UV_LOCK_TIMEOUT=60"]])

    def test_uv别的报错_照旧记失败(self):
        """输入：uv cache prune 报别的错（退出码 1，报错里没有 waiting for lock）。期望：总结写「失败：清 uv 缓存（退出码 1）」，退出码 1，不写缓存忙。"""
        self.machine(); self.cfg["uv"] = "error"
        code, out, err = self.ran()
        self.assertEqual((code, err), (1, ""), out); self.assertIn("失败：清 uv 缓存（退出码 1）", out); self.assertNotIn("缓存忙", out)

    def test_真升了的_总结里多一行旧版本到新版本(self):
        """输入：假的 npx 升 beta，升完锁文件里那一条记上新提交；alpha 本来就是最新的，没升。期望：「升了 1 个：beta」下面多一行「升级 beta（来源）：旧提交 7 位 → 新提交 7 位」，没升的没有这种行；提示词里简报那一条认得这种行。"""
        self.machine(); self.cfg["bump"] = {"beta": "c" * 40}
        out = self.ran()[1]
        self.assertEqual(out.splitlines()[1:3], ["升了 1 个：beta", "升级 beta（https://github.com/o/r）：bbbbbbb → ccccccc"]); self.assertEqual(len([l for l in out.splitlines() if l.startswith("升级 ")]), 1)
        self.assertIn("「升级 」开头的行原样", PROMPT.read_text())

    def test_升级失败就停_不拉仓库_不清缓存(self):
        """输入：beta 升的时候 npx 报错，清单里有一个干净仓库。期望：总结写失败，仓库不拉、缓存不清，退出码 1；beta 在表里仍落后。"""
        self.machine(); self.cfg["fail"] = ["beta"]; a = self.repo("repo-a", n=3); self.put(self.data / "tooling/repos.txt", a + "\n")
        code, out, err = self.ran()
        self.assertEqual((code, err), (1, ""), out)
        self.assertIn("失败：升级 beta（退出码 1）", out); self.assertIn("跳过：前面有失败，缓存没清", out); self.assertIn("落后 2 个", out)
        self.assertEqual(self.pulls(), []); self.assertEqual(self.calls("uv"), []); self.assertTrue((self.home / ".claude/skills/.trash/old").is_dir())

    def test_查上游没成_不升级_不拉_不清缓存(self):
        """输入：npx skills check 没打出东西。期望：总结写「失败：查上游」，不升级、不拉、不清，表里每个技能都是没查上游。"""
        self.machine(); self.cfg["check"] = ""; a = self.repo("repo-a"); self.put(self.data / "tooling/repos.txt", a + "\n")
        code, out, err = self.ran()
        self.assertIn("失败：查上游（退出码 0）", out); self.assertIn("跳过：前面有失败，缓存没清", out)
        self.assertEqual([c for c in self.calls("npx")], [["--yes", "skills", "check", "-g", "--json"]]); self.assertEqual(self.pulls(), []); self.assertEqual(self.calls("uv"), [])
        self.assertEqual({r["状态"] for r in self.lines("versions.jsonl") if r["种类"] == SKILL}, {"没查上游"})

    def test_有worker在跑_不升级_不拉取_照常清缓存(self):
        """输入：orca 报有一个别的会话在 working，清单里有一个干净仓库。期望：不升级、不拉仓库，总结写「跳过：有 worker 在跑」，缓存照清；演练里也写会跳过。"""
        self.machine(); self.cfg["ps"] = [{"orcaSessionId": "s2", "paneKey": "p:2", "state": "working", "children": []}]; a = self.repo("repo-a"); self.put(self.data / "tooling/repos.txt", a + "\n")
        code, out, err = self.ran()
        self.assertEqual((code, err), (0, ""), out)
        self.assertIn("跳过：有 worker 在跑", out); self.assertIn("升了 0 个", out); self.assertIn("清回收站：1 个目录", out)
        self.assertEqual([c for c in self.calls("npx")], [["--yes", "skills", "check", "-g", "--json"]]); self.assertEqual(self.calls("git"), []); self.assertFalse((self.home / ".claude/skills/.trash/old").exists())
        self.assertIn("第 4 步 升级（现在真跑会跳过；空闲时是下面这些）：1 个", self.ran(dry=True)[1])

    def test_认谁算在跑_别的Bot不算_自己的工作区算_done不算(self):
        """输入：样例机器、一个干净仓库，连跑三遍。一：别的 Bot 派出去的活（公司仓库里的）在跑，别的 Bot 自己的工作区里也有会话在跑。二：名下自己的工作区里有一个会话在跑。三：自己的、别的 Bot 的会话全是 done。
        期望：一和三不忙：照常升 beta、拉仓库、清缓存，总结里没有「跳过」。二算忙：不升级、不拉取，总结写「跳过：有 worker 在跑」，缓存照清。"""
        self.machine(); a = self.repo("repo-a", n=2); self.put(self.data / "tooling/repos.txt", a + "\n")
        def go(bots, mine):  # 换一种机器再跑一遍，回总结的各行
            self.cfg["bots"], self.cfg["ps"] = bots, mine; return self.ran()[1].splitlines()
        other = {"orcaSessionId": "s2", "paneKey": "p:2", "state": "working", "children": []}
        one = go([["worker-a", "working"]], []); two = go([], [other]); three = go([["worker-a", "done"]], [{**other, "state": "done"}])
        for out in (one, two, three): self.assertIn("清 uv 缓存：Removed 12 files (3.4 MB)", out)  # 三遍缓存都照清
        for out in (one, three): self.assertFalse([l for l in out if l.startswith("跳过")], out); self.assertIn("升了 1 个：beta", out); self.assertIn(f"拉了 {a}：进了 2 个提交", out)
        self.assertTrue([l for l in two if l.startswith("跳过：有 worker 在跑")], two); self.assertIn("升了 0 个", two); self.assertFalse([l for l in two if "仓库" in l], two)

    def test_orca看不懂或看不全_当作有worker在跑(self):
        """输入：orca 输出不是 JSON、被截断、找不到命令。期望：都不升级不拉取，总结写原因。只有自己这个会话、或别的会话做完了，照常升级。"""
        self.machine(); a = self.repo("repo-a"); self.put(self.data / "tooling/repos.txt", a + "\n")
        for mode, said in (("garbage", "读不出来（退出码 0）"), ("truncated", "看不全（退出码 0）"), ("none", "读不出来（找不到命令）")):
            with self.subTest(mode=mode):
                self.cfg["ps"] = mode
                if mode == "none": (self.d / "bin/orca").unlink()
                code, out, err = self.ran()
                self.assertIn(f"跳过：升级和拉取。orca worktree ps {said}，当作有 worker 在跑", out); self.assertEqual(self.updates(), []); self.assertEqual(self.pulls(), [])
                if mode == "none": os.symlink(self.d / "bin/fake", self.d / "bin/orca")
        self.cfg["ps"] = [{"orcaSessionId": "s3", "paneKey": "p:3", "state": "done", "children": []}]; self.assertIn("升了 1 个：beta", self.ran()[1])  # 做完停在那儿的不算在跑

    def test_最后使用超过30天的_不在升级范围(self):
        """输入：idle 落后、最后一次用是 31 天前；beta 落后、最后一次正好 30 天。期望：只升 beta；没升的仍是落后。"""
        self.machine(); self.put(self.home / ".claude/projects/p/1.jsonl", call(31, "idle", "ki31") + "\n"); self.put(self.home / ".claude/projects/p/2.jsonl", call(30, "beta", "kb30") + "\n")
        out = self.ran()[1]
        self.assertEqual(self.updates(), [["beta", "-g", "-y"]]); self.assertIn("落后 1 个", out)

    def test_从没用过的落后技能_不升级(self):
        """输入：beta 落后，会话记录里一次都没加载过它。期望：不升级，表里最后用是空的。"""
        self.machine(); (self.home / ".claude/projects/p/2.jsonl").unlink(); self.put(self.home / ".claude/projects/p/1.jsonl", call(1, "alpha", "ka1") + "\n"); self.ran()
        self.assertEqual(self.updates(), []); self.assertEqual({(r["名字"], r["最后用"]) for r in self.lines("versions.jsonl") if r["种类"] == SKILL}, {("alpha", iso(1)), ("beta", ""), ("gone", ""), ("idle", "")})

    def test_名字不像技能名的_不拿去升级(self):
        """输入：锁文件里有一条名字是 --all 的，落后、昨天用过。期望：不拿它去升级（会被当成选项），别的照升。"""
        self.machine(); lock = json.loads((self.home / ".agents/.skill-lock.json").read_text()); lock["skills"]["--all"] = {"source": "https://github.com/o/r", "commit": "1" * 40}
        (self.home / ".agents/.skill-lock.json").write_text(json.dumps(lock)); self.cfg["check"].append(row("--all", status="outdated"))
        self.put(self.home / ".claude/projects/p/1.jsonl", call(1, "--all", "kall") + "\n" + call(2, "beta", "kb2") + "\n"); self.ran()
        self.assertEqual(self.updates(), [["beta", "-g", "-y"]])

    def test_没在锁文件里的技能_不升级_记来源(self):
        """输入：local 只在 ~/.agents/skills 里，没进锁文件；~/.claude/skills 下另有一个 just-a-folder 目录，里面没有 SKILL.md（不是技能，比如装同步技能用的那个目录）。期望：local 不升级，表里写「不在锁文件里」，总结写 1 个；just-a-folder 不列，也不算坏掉的。"""
        self.machine(); self.put(self.home / ".agents/skills/local/SKILL.md", "---\nname: local\n---\n"); self.put(self.home / ".claude/skills/just-a-folder/bucket/x.txt", "x")
        out = self.ran()[1]
        self.assertEqual(self.updates(), [["beta", "-g", "-y"]]); self.assertNotIn("just-a-folder", self.read("versions.jsonl")); self.assertIn("坏掉的 1 个", out)  # 坏掉的只有底子上那个插件
        r = {(x["种类"], x["名字"]): x for x in self.lines("versions.jsonl")}[SKILL, "local"]
        self.assertEqual((r["状态"], r["来源"], r["装着的"], r["上游最新"], r["近30天次数"]), ("不在锁文件里", "~/.agents/skills/local", "", "", 0)); self.assertIn("不在锁文件里 1 个", out)

    def test_SKILL_md不在的记启动失败(self):
        """输入：gone 的目录还在、SKILL.md 没了；底子上 gamma 这个插件装着的目录也不在。期望：技能 gone 和插件 gamma 是启动失败，总结写坏掉的 2 个。"""
        self.machine(); (self.home / ".agents/skills/gone/SKILL.md").unlink()
        out = self.ran()[1]
        self.assertEqual({(x["种类"], x["名字"]) for x in self.lines("versions.jsonl") if x["状态"] == "启动失败"}, {(SKILL, "gone"), (PLUGIN, "gamma@market")}); self.assertIn("坏掉的 2 个", out)

    def test_密钥不进三个文件_也不打印(self):
        """输入：MCP 的 env、--api-key、--password、网址的参数和锚点里，命令写成 KEY=值，锁文件的 source 里，各放一个假密钥。期望：versions.jsonl、summary.txt、remove-candidates.json、标准输出里都没有它；别的网址参数也不带。"""
        self.machine()
        lock = json.loads((self.home / ".agents/.skill-lock.json").read_text()); lock["skills"]["gone"]["source"] = f"https://user:{SECRET}@github.com/o/r.git?x=1#y"
        (self.home / ".agents/.skill-lock.json").write_text(json.dumps(lock))
        self.put(self.home / ".claude.json", json.dumps({"mcpServers": {"one": {"type": "stdio", "command": f"KEY={SECRET}", "args": []}, "two": {"type": "stdio", "command": "npx", "args": ["--token", SECRET, "pkg"]},
                                                                                     "web": {"type": "http", "url": f"https://user:{SECRET}@mcp.example.com/x?token={SECRET}#{SECRET}"}}}))
        out, dry = self.ran()[1], self.ran(dry=True)[1]
        for text in (self.read("versions.jsonl"), self.read("summary.txt"), self.read("remove-candidates.json"), out, dry): self.assertNotIn(SECRET, text)
        got = {x["名字"]: x for x in self.lines("versions.jsonl")}
        self.assertEqual([got[k]["来源"] for k in ("one", "two", "web")], ["stdio ***", "stdio npx", "http"])
        self.assertEqual(got["gone"]["来源"], "https://github.com/o/r.git")

    def test_公司相关的只数个数_名字和路径不出现(self):
        """输入：公司链接过来的技能、插件、MCP、仓库各一个，skip-prefixes.txt 里一行前缀。期望：三个文件和标准输出里没有公司的名字和路径，总结写「公司相关的 4 项没看」；公司仓库不拉；清单外的照常列。"""
        self.machine(); a = self.repo("repo-a", n=2); c = self.repo("corp/tooling", n=5); self.put(self.data / "tooling/repos.txt", f"{c}\n{a}\n")
        out, dry = self.ran()[1], self.ran(dry=True)[1]
        for text in (self.read("versions.jsonl"), self.read("summary.txt"), self.read("remove-candidates.json"), out, dry, self.read("usage.json")):
            self.assertNotIn("corp", text); self.assertNotIn(str(self.d / "corp"), text)
        self.assertIn("公司相关的 4 项没看", out); self.assertIn(f"拉了 {a}：进了 2 个提交", out)
        self.assertEqual([x["名字"] for x in self.lines("versions.jsonl")], ["alpha", "beta", "gone", "idle", "beta@market", "gamma@market", "one", "two", "web"])
        self.assertEqual(self.pulls(), [a])

    def test_缺skip_prefixes_认不出公司相关的_建议删除不出_总结里说(self):
        """输入：没有 skip-prefixes.txt。期望：总结写缺文件，建议删除 0 个，文件是空的，公司相关的 0 项没看。"""
        self.machine(); (self.data / "tooling/skip-prefixes.txt").unlink()
        out = self.ran()[1]
        self.assertIn("缺 data/tooling/skip-prefixes.txt：认不出公司相关的，建议删除没出", out); self.assertIn("建议删除 0 个", out); self.assertIn("公司相关的 0 项没看", out); self.assertEqual(json.loads(self.read("remove-candidates.json")), [])

    def test_清缓存只碰说好的目录_别处的缓存和旧目录不动(self):
        """输入：家目录里另放着 uv、npm、pnpm 的缓存，data/ 下一个 300 天没动的目录，.trash 里一个链接、一个不够旧的，插件在用、记号空、装着的版本。期望：这些一个都在；少的只有 .trash/old、other/c3、free/5.0.0 和里面的东西，别的一样没多没少。"""
        self.machine()
        keep = [self.home / ".cache/uv/archive-old", self.home / ".npm/_cacache", self.home / "Library/pnpm/store", self.root / "data/elsewhere", self.home / ".agents/skills/gone", self.d / "corp"]  # 别处的缓存和旧目录：放个文件，改成 300 天前
        for p in keep: p.mkdir(parents=True, exist_ok=True); self.put(p / "x", "x"); self.touch(p, 300)
        market = self.home / ".claude/plugins/cache/market"; live = [market / "busy/3.0.0", market / "empty/5.0.0", market / "free/4.0.0", market / "beta/2.0.0"]  # 进程在用、记号是空的、记号里的进程没了、装着的
        before = {p for p in self.home.rglob("*")}
        code, out, err = self.ran()
        self.assertEqual((code, err), (0, ""), out)
        for p in keep: self.assertEqual((p / "x").read_text(), "x")
        for p in live: self.assertTrue(p.is_dir(), p)
        after = {p for p in self.home.rglob("*")}
        self.assertEqual({p.relative_to(self.home).as_posix() for p in before - after}, {".claude/skills/.trash/old", ".claude/skills/.trash/old/x", ".claude/plugins/cache/market/busy/1.0.0", ".claude/plugins/cache/market/empty/3.0.0", ".claude/plugins/cache/market/other/c3", ".claude/plugins/cache/market/free/5.0.0"})
        self.assertEqual(after - before, set(), "清缓存不往别处写东西")

    def test_插件清单读不懂_一个版本都不删_别的照清(self):
        """输入：installed_plugins.json 是坏 JSON。期望：总结写两行失败，cache 下的版本目录都在，回收站和 uv、npm 照清。"""
        self.machine(); (self.home / ".claude/plugins/installed_plugins.json").write_text("{坏")
        out = self.ran()[1]
        self.assertIn("失败：读插件清单（JSONDecodeError）", out); self.assertIn("失败：清插件旧版本（JSONDecodeError），剩下的没删", out)
        self.assertTrue((self.home / ".claude/plugins/cache/market/other/c3").is_dir()); self.assertFalse((self.home / ".claude/skills/.trash/old").exists()); self.assertIn("清回收站：1 个目录", out)

    def test_仓库清单里没有的不碰_不在分支上和拉取报错的跳过(self):
        """输入：repos.txt 列了 a（游离 HEAD）、b（拉取报错）、一个相对路径、一个家目录里没有的，c 没列。期望：各写一行原因，c 连 git 都没对它跑；没有 repos.txt 时不拉任何仓库。"""
        self.machine(); a, b = self.repo("repo-a", detached=True), self.repo("repo-b", fail=True); self.repo("repo-c")
        self.put(self.data / "tooling/repos.txt", f"  {a} \n{b}\nrelative/thing\n~/.nope\n")
        out = self.ran()[1]
        self.assertEqual([l for l in out.splitlines() if "仓库" in l], [f"跳过仓库 {a}：不在分支上", f"跳过仓库 {b}：拉取报错（退出码 1），没有强行合", "跳过仓库 relative/thing：不是仓库根目录", "跳过仓库 ~/.nope：不是仓库根目录"])
        self.assertFalse(a in self.pulls()); self.assertFalse(any(str(self.d / "repo-c") in c for c in self.calls("git")))
        self.assertEqual(sorted(p.name for p in (self.d / "repo-b").iterdir()), [".git"])
        (self.data / "tooling/repos.txt").unlink(); (self.d / "repo-a/.git").rmdir(); (self.d / "repo-b/.git").rmdir(); (self.d / "repo-c/.git").rmdir(); self.log.unlink(); self.ran(); self.assertEqual(self.calls("git"), [])

    def test_用量第二次只扫改过的文件_追加的不重复数(self):
        """输入：第一次脚本扫完用量以后，会话又写了一次 beta（假的 npx 查上游时替它写）。之后 1.jsonl 追加一次 alpha；另起一份 3.jsonl，是 1.jsonl 续上的会话：旧的照抄，再多一次 beta；2.jsonl 没动。
        期望：第一次的用量里没有那一次；第二次 alpha 2 次、beta 7 次（跑着的时候写的 1 次，续上的会话新写的 1 次），3.jsonl 抄来的不重复数，2.jsonl 的旧调用不再数。"""
        self.machine(); one = self.home / ".claude/projects/p/1.jsonl"
        self.cfg["append"] = [[str(one), call(0, "beta", "k-mid").replace(f"{iso(0)}T08:00:00.000Z", "{now}") + "\n"]]; self.ran()
        self.assertEqual({k: v["count"] for k, v in json.loads(self.read("usage.json"))["skills"].items()}, {"alpha": 1, "beta": 5, "idle": 2})
        fresh = lambda skill, key: call(0, skill, key).replace(f"{iso(0)}T08:00:00.000Z", dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%S.%fZ")[:-4] + "Z") + "\n"  # 跟会话记录一样记到毫秒
        with one.open("a") as h: h.write(fresh("alpha", "k9"))
        shutil.copy(one, one.with_name("3.jsonl"))
        with one.with_name("3.jsonl").open("a") as h: h.write(fresh("beta", "k-new"))
        self.ran()
        u = json.loads(self.read("usage.json"))
        self.assertEqual({k: (v["count"], v["last"]) for k, v in u["skills"].items()}, {"alpha": (2, TODAY.isoformat()), "beta": (7, TODAY.isoformat()), "idle": (2, iso(40))})
        self.assertEqual(set(u), {"skills", "started", "since", "scanned"}); self.assertEqual({r["最后用"] for r in self.lines("versions.jsonl") if r["名字"] == "alpha"}, {TODAY.isoformat()})

    def test_建议删除_记录满7天才出_够90天没调用的才进(self):
        """输入：gone 上游没了、SKILL.md 也不在；idle 落后、40 天没用。把用量记录的开始日改成 6 天前跑一次，再改成 8 天前。期望：6 天不出；8 天只出 gone 一个（理由两条），idle 不够 90 天不进；只写清单，不删。"""
        self.machine(); (self.home / ".agents/skills/gone/SKILL.md").unlink(); out = self.ran()[1]
        self.assertEqual(json.loads(self.read("remove-candidates.json")), []); self.assertIn("建议删除 0 个", out)
        u = json.loads(self.read("usage.json"))
        for back, n in ((6, 0), (8, 1)):
            u["started"] = iso(back); (self.data / "tooling/usage.json").write_text(json.dumps(u)); out = self.ran()[1]
            self.assertEqual(len(json.loads(self.read("remove-candidates.json"))), n, out); self.assertIn(f"建议删除 {n} 个", out)
        got = json.loads(self.read("remove-candidates.json"))
        self.assertEqual([(g["名字"], g["理由"], g["最后用"]) for g in got], [("gone", ["上游没了", "SKILL.md 不在"], "")]); self.assertNotIn("idle", self.read("remove-candidates.json"))
        self.assertEqual(sorted(got[0]), ["名字", "最后用", "来源", "理由"]); self.assertTrue((self.home / ".agents/skills/gone").is_dir(), "只写清单，不删")

    def test_建议删除_问过的不再问_只问新来的(self):
        """输入：用量记录满 8 天，gone 上游没了、SKILL.md 也不在。演练一遍；真跑一遍，再跑一遍；主人答「保留」，用 --answer 记下；然后 idle 的 SKILL.md 也没了（新来的候选），再跑一遍。
        之后把两条记录都改成 31 天前问的，再跑一遍；另外试一次答复写成别的词。
        期望：演练不写记录；第一遍问 gone，脚本记下今天问过；第二遍不问，总结写「问过的 1 个不再问」；第三遍只问 idle。隔 31 天：答过的 gone 还是不问，问过没答的 idle 再问一回。答复记在本机 data/tooling/ 下；答复不是保留、删除、没回的不记，退出码 2。"""
        self.machine(); (self.home / ".agents/skills/gone/SKILL.md").unlink(); self.put(self.data / "tooling/usage.json", json.dumps({"skills": {}, "started": iso(8), "since": "2020-01-01", "scanned": 0}))
        asked, book = lambda: [g["名字"] for g in json.loads(self.read("remove-candidates.json"))], self.data / "tooling/remove-answers.json"
        self.assertIn("建议删除 1 个", self.ran(dry=True)[1]); self.assertFalse(book.exists())
        self.assertIn("建议删除 1 个", self.ran()[1]); self.assertEqual(asked(), ["gone"]); self.assertEqual(json.loads(book.read_text()), {"gone": {"问的": TODAY.isoformat()}})
        self.assertIn("建议删除 0 个（问过的 1 个不再问）", self.ran()[1]); self.assertEqual(asked(), [])
        self.assertEqual(self.ran(args=["--answer", "gone=也许"])[0], 2); self.assertEqual(json.loads(book.read_text()), {"gone": {"问的": TODAY.isoformat()}})
        self.assertEqual(self.ran(args=["--answer", "gone=保留"])[:2], (0, "记下了 1 个\n"))
        (self.home / ".agents/skills/idle/SKILL.md").unlink(); out = self.ran()[1]
        self.assertEqual([(g["名字"], g["理由"]) for g in json.loads(self.read("remove-candidates.json"))], [("idle", ["SKILL.md 不在"])]); self.assertIn("建议删除 1 个（问过的 1 个不再问）", out)
        old = json.loads(book.read_text()); self.assertEqual(old, {"gone": {"问的": TODAY.isoformat(), "答的": TODAY.isoformat(), "答案": "保留"}, "idle": {"问的": TODAY.isoformat()}})
        book.write_text(json.dumps({k: {**v, "问的": iso(31)} for k, v in old.items()})); out = self.ran()[1]
        self.assertEqual(asked(), ["idle"]); self.assertIn("建议删除 1 个（问过的 1 个不再问）", out)  # 答过的不再问；问过没答的隔 30 天再问一回

    def test_没调用过的技能_记录够不到90天就不进建议(self):
        """输入：记录满 100 天、够到 40 天前；alpha 的目录是 200 天前建的，从没调用。期望：记录够不到 90 天前，alpha 不因为没调用进建议，只出上游没了的 gone。"""
        self.machine(); self.ran(); u = json.loads(self.read("usage.json")); u["started"] = iso(100); (self.data / "tooling/usage.json").write_text(json.dumps(u))
        self.touch(self.home / ".agents/skills/gone", 200); self.ran()
        self.assertEqual([(g["名字"], g["理由"]) for g in json.loads(self.read("remove-candidates.json"))], [("gone", ["上游没了"])])

    def test_锁文件备份只留最近7份(self):
        """输入：lock-backups 里已经留着以前 8 份（12 月 1 日到 8 日）。跑一次。期望：剩 7 份：最旧的两份没了，新的一份是今天锁文件的内容。"""
        self.machine(); old = [self.put(self.data / f"tooling/lock-backups/skill-lock-2025-12-{d:02d}-000000-000000.json", "{}") for d in range(1, 9)]
        self.ran()
        names = sorted(p.name for p in (self.data / "tooling/lock-backups").iterdir())
        self.assertEqual(names, [p.name for p in old[2:]] + names[-1:]); self.assertEqual(len(names), 7)
        self.assertEqual(json.loads((self.data / "tooling/lock-backups" / names[-1]).read_text()), json.loads((self.home / ".agents/.skill-lock.json").read_text()))

    def test_没有装任何技能和插件的新机器_也跑得完(self):
        """输入：家目录里只有 .claude/skills 空目录，没有锁文件、没有会话记录、没有 .claude.json。期望：退出码 0，各写 0 个，三个文件都写出来了。"""
        code, out, err = self.ran()
        self.assertEqual((code, err), (0, ""), out)
        self.assertEqual(out.splitlines()[1:], ["升了 0 个", "清回收站：0 个目录，0.0 MB", "清插件旧版本：0 个目录，0.0 MB", "清 uv 缓存：Removed 12 files (3.4 MB)", "清 npm 缓存：Content garbage-collected: 5.6 MB",
                         "落后 0 个", "不在锁文件里 0 个", "坏掉的 0 个", "建议删除 0 个", "公司相关的 0 项没看", "缺 data/tooling/skip-prefixes.txt：认不出公司相关的，建议删除没出（没有公司相关的就建个空文件）"])
        self.assertEqual((self.lines("versions.jsonl"), json.loads(self.read("remove-candidates.json"))), ([], [])); self.assertEqual(self.ran(dry=True)[0], 0)


if __name__ == "__main__":
    import concurrent.futures, threading

    class Together(unittest.TextTestResult):  # 几条测试同时跑，往同一个结果里记的时候排队
        lock = threading.RLock()

    def queued(method):
        def in_turn(self, *a, **k):
            with self.lock: return method(self, *a, **k)
        return in_turn

    for name in ("startTest", "stopTest", "addFailure", "addError", "addSubTest", "addSkip", "addExpectedFailure", "addUnexpectedSuccess"):
        setattr(Together, name, queued(getattr(unittest.TextTestResult, name)))

    class SideBySide(unittest.TestSuite):  # 每条测试各用各的临时家目录和假命令，互不相干，几条一起跑，整份才跑得进 30 秒；标了 alone 的等它们跑完再跑
        def run(self, result, debug=False):
            mine = [t for t in self if isinstance(t, unittest.TestCase) and getattr(getattr(t, t._testMethodName, None), "alone", False)]
            with concurrent.futures.ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as pool: list(pool.map(lambda t: t(result), [t for t in self if t not in mine]))
            for t in mine: t(result)
            return result

    class Runner(unittest.TextTestRunner): resultclass = Together

    loader = unittest.TestLoader(); loader.suiteClass = SideBySide
    unittest.main(testLoader=loader, testRunner=Runner)
