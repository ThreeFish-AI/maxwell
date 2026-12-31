"""家目录和公开仓库来回同步：推哪些、扫什么、拿回家、远端被动过。python3 -I test_sync.py。本地裸仓库当 GitHub，PR 是假的，不碰真的仓库。"""
import atexit, contextlib, functools, hashlib, importlib.util, io, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time, unittest, unittest.mock

HOME = tempfile.mkdtemp(prefix="maxwell-sync-")
atexit.register(shutil.rmtree, HOME, ignore_errors=True)  # 临时家目录跑完就删
os.environ["MAXWELL_HOME"] = HOME
sys.dont_write_bytecode = True
os.environ["GIT_CONFIG_GLOBAL"] = "/dev/null"
SKILLS = pathlib.Path(__file__).resolve().parents[1]


def mod(path):
    spec = importlib.util.spec_from_file_location(pathlib.Path(path).stem, SKILLS / path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


sys.path.insert(0, str(SKILLS / "influence/scripts"))
home = mod("internalization/scripts/home.py")
repo = mod("internalization/scripts/repo.py")

# 现编的 PDF：一页，正文是 {}
PDF = "%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 900 200]/Contents 4 0 R/Resources<</Font<</F<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>>>>>>>endobj\n4 0 obj<</Length 99>>stream\nBT /F 12 Tf 10 100 Td ({}) Tj ET\nendstream endobj\ntrailer<</Root 1 0 R>>\n"
KEY = "sk-ant-" + "a1" * 20
NOTE = "- 2026-01-01 现编的清单，公开词：Zorblat Tide Table（潮汐表）。\n"  # 有词表就得有项目名清单
PNG = b"\x89PNG\r\n\x1a\n" + bytes(range(256))
LIST = "data/drafts/maxwell/data-releasable.tsv"  # 清点名单：blob 号<Tab>路径
CORPUS = "skills/internalization/public-corpus.txt"  # 主人点过头、能公开全文的语料目录


def run(cwd, *args, feed=None):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True, input=feed).stdout.strip()


class Sync(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); self.up, self.h = self.d / "up.git", self.d / "home"
        run(self.d, "git", "init", "-q", "--bare", "-b", "main", str(self.up))
        (pathlib.Path(HOME) / "data").mkdir(exist_ok=True); (pathlib.Path(HOME) / "data/private-terms.txt").write_text("某公司\n"); (pathlib.Path(HOME) / "data/private-notes.md").write_text(NOTE)
        self.prs = {}
        for obj, name, value in ((home, "HOME", self.h), (home, "SNAPS", self.h / "data/archive/snapshots"), (repo, "URL", str(self.up)),
                                 (repo, "open_pr", lambda: next((b for b, p in self.prs.items() if any(x[0] == "OPEN" for x in p)), None)),
                                 (repo, "states", lambda b: self.listed(b))):
            patch = unittest.mock.patch.object(obj, name, value, create=True); patch.start(); self.addCleanup(patch.stop)
        ignore = (SKILLS.parent / ".gitignore").read_text()
        self.base = {".gitignore": ignore, "LICENSE": "MIT", "README.md": "说明", "SOUL.md": "甲", "MEMORY.md": "记一笔", "skills/a/SKILL.md": "丙", ".claude/agents/r.md": "丁",
                     "data/brand/icon-7c.svg": "<svg/>", "corpus/x/doc.md": "x", CORPUS: "x\n", "data/brief/config/horizon.json": "{}"}
        for name, body in {**self.base, "data/private-hold.json": "{}"}.items(): self.put(name, body)

    def listed(self, branch):
        """假 PR：测试里只写 (状态, 合出来的提交[, 分支头])，补成 repo.states 那样的四项；没写分支头的取现在的。"""
        tip = self.tip(branch)
        return [(p[0], p[1], p[2] if len(p) > 2 else tip, i + 1) for i, p in enumerate(self.prs.get(branch, []))]

    # ---------- 家里 ----------
    def put(self, name, body):
        f = self.h / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(body if isinstance(body, bytes) else body.encode())

    def read(self, name):
        return (self.h / name).read_text()

    def quiet(self, fn, *a):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): code = fn(*a)
        return code or 0, out.getvalue()

    def push(self, *named):
        return self.quiet(repo.push, "feat(Bot): 试;", list(named))

    def saw(self, commit, *mine):
        return self.quiet(repo.saw, commit[:9], list(mine))

    def releasable(self, *names):
        """写清点名单：这些文件现在的 blob 号。不给名字就列家里 data、memory、MEMORY.md 现有的全部。"""
        names = names or [p.relative_to(self.h).as_posix() for top in ("data", "memory", "MEMORY.md") for p in [self.h / top, *(self.h / top).rglob("*")] if p.is_file() and not p.is_symlink()]
        self.put(LIST, "".join(f"{hashlib.sha1(b'blob %d' % len(b) + bytes(1) + b).hexdigest()}\t{n}\n" for n in names for b in [(self.h / n).read_bytes()]))

    def all(self):
        """整批点名推：清点名单先按现在的样子写好。"""
        self.releasable()
        return self.push("data", "memory", "MEMORY.md", "docs", "apps", "skills", "corpus", ".claude", "README.md", "SOUL.md", "LICENSE", ".gitignore")

    def pull(self, *mine):
        return self.quiet(repo.pull, False, list(mine))

    def ok(self, got):
        self.assertEqual(got[0], 0, got[1]); return got[1]

    def stop(self, got, *says):
        self.assertEqual(got[0], 1, got[1])
        for s in says: self.assertIn(s, got[1])
        return got[1]

    # ---------- GitHub ----------
    def seed(self, files):
        """仓库里原来就有的：直接在 GitHub 那头做出 main。"""
        self.feed("main", "", files)

    def bare(self, *a):
        return run(self.d, "git", "--git-dir", str(self.up), *a)

    def tip(self, branch):
        """GitHub 那头 branch 现在指着哪，没有这个分支回空串。ref 是 git 目录里的一份文件，直接读，不起进程；读出来不是提交号的（并进 packed-refs 了）再问 git。"""
        f = self.up / "refs/heads" / branch
        got = f.read_text().strip() if f.is_file() else ""
        return got if re.fullmatch(r"[0-9a-f]{40}", got) else self.bare("for-each-ref", "--format=%(objectname)", f"refs/heads/{branch}")

    def head(self, branch="main"):
        return self.tip(branch) or self.bare("rev-parse", branch)

    def branches(self):
        return [b for b in self.bare("for-each-ref", "--format=%(refname:lstrip=2)", "refs/heads").split() if b.startswith("rules/")]

    def names(self, rev="main"):
        return set(self.bare("-c", "core.quotePath=false", "ls-tree", "-r", "--name-only", rev).splitlines())

    def show(self, rev, name):
        return self.bare("cat-file", "-p", f"{rev}:{name}")

    def commit(self, branch, files={}, drop=(), modes={}, on="main"):
        """在 GitHub 那一头提交：branch 上没有就从 on 起。modes 给软链一类的特殊模式。"""
        return self.feed(branch, self.tip(branch) or on, files, drop, modes)

    def feed(self, branch, on, files, drop=(), modes={}):
        """git fast-import 一个进程做完：在 GitHub 那头接在 on 后面（on 空着就是头一个提交）加上 files、去掉 drop，再让 branch 指着这个提交。回提交号。
        GitHub 上的路径分大小写：macOS 上 git 默认不分，docs/A.md 和 docs/a.md 会被并成一份，所以关掉。"""
        now = int(time.time()); out = [f"commit refs/heads/{branch}", f"author o <o@x.y> {now} +0000", f"committer o <o@x.y> {now} +0000", "data 2", "x"] + [f"from {on}^0"] * bool(on)
        for n in drop: out.append(f"D {n}")
        for name, body in files.items(): out += [f"M {modes.get(name, '100644')} inline {name}", f"data {len(body.encode())}", body]
        run(self.d, "git", "--git-dir", str(self.up), "-c", "core.ignorecase=false", "fast-import", "--force", "--quiet", feed="\n".join(out) + "\n")
        return self.tip(branch)

    def mine(self):
        """推上去的那条还没合的分支。"""
        got = self.branches(); self.assertEqual(len(got), 1, got); return got[0]

    def open(self, branch):
        self.prs[branch] = [("OPEN", "")]

    SQUASH = False  # 没指明怎么合的用例按这个合

    def merge(self, branch, squash=None):
        """在 GitHub 上合一个 PR。"""
        squash = self.SQUASH if squash is None else squash
        env = {**os.environ, "GIT_AUTHOR_NAME": "o", "GIT_AUTHOR_EMAIL": "o@x.y", "GIT_COMMITTER_NAME": "o", "GIT_COMMITTER_EMAIL": "o@x.y"}
        git = lambda *a, **k: subprocess.run(["git", "--git-dir", str(self.up), *a], check=True, capture_output=True, text=True, env=env, **k).stdout.strip()
        tree, tip = git("merge-tree", "--write-tree", "main", branch).split("\n")[0], self.head(branch)
        parents = ["-p", "main"] + ([] if squash else ["-p", branch])
        done = git("commit-tree", tree, *parents, "-m", "merge")
        git("update-ref", "--stdin", input=f"update refs/heads/main {done}\nupdate refs/pull/1/head {tip}\n"); self.prs[branch] = [("MERGED", done, tip)]
        return done

    def settled(self):
        """第一次推进空仓库，再推一次进分支开 PR 并合掉，家里和仓库是一样的。"""
        self.ok(self.all())
        return self.head()

    def branch(self, text="乙"):
        """第一次推完，再改一处推进分支，PR 开着。"""
        base = self.settled(); self.put("SOUL.md", text); self.ok(self.push()); branch = self.mine(); self.open(branch); return base, branch


class Push(Sync):
    """除了排除的都推。"""
    IN = ["MEMORY.md", "memory/t.md", "data/ledger/a.md", "data/drafts/x/y.md", "data/reports/r.md", "docs/.agents/x.md", "docs/research/.agents/y.md", "data/ledger/other.json", "data/brief/briefs/b.md", "data/brief/config/x.json", "data/brief/state/seen.json", "data/brief/runs/daily/d.md", "data/evals/tasks/t.md", "data/videos/README.md", "data/videos/source/s.md",
          "data/archive/2026.txt", "data/archive/legacy/l.md", "data/wiki/wiki.json", "data/checks/c/run.sh", "data/public-ok.md", "data/privately.md",
          "skills/_evals/queries.jsonl", "skills/_evals/questions.jsonl", "skills/_evals/triggers.jsonl",
          "skills/arsenal/x/docs/.agents/issue.md", "skills/arsenal/x/scripts/out.py", "skills/arsenal/x/references/output/a.md", "skills/a/out/a.md", "data/archive/x/.temp/a.md"]  # 清单 6：法器自己的文档目录要带；跑出来的东西只在 skills/ 下认
    OUT = ["data/private-notes.md", "data/private-x/y.md", "data/public-ok.txt", "data/evals/cases/c.md", "data/settings-must.json", "data/index/i.json", "data/repos/r/x.md", "data/videos/finished/v.md", "data/videos/takes/t.md",
           "data/brief/sandbox/s/x.md", "data/private-held.json", "memory/journal/2026-12-27.md", "data/ledger/patrol.json", "data/ledger/patrol-2.json", "data/drafts/maxwell/data-releasable.tsv", "data/archive/plan/p.md", "data/archive/backup-2026/x.md", "data/archive/snapshots/s.tar.gz", "data/drafts/a.zip", "data/drafts/a.tar.gz", "data/drafts/a.7z", "data/ledger/l.jsonl", "skills/a/other.jsonl",
           ".claude/settings.json", ".claude/settings.local.json", "data/checks/.claude/settings.json", ".agents/s.md", "data/checks/.agents/s.md", "data/x/.agents/x.md", "apps/.agents/z.md", "docs/.claude/settings.json", "docs/AGENTS.md", "AGENTS.md", "CLAUDE.md", "bot.json", "data/checks/AGENTS.md", "data/checks/CLAUDE.md",
           "data/checks/bot.json", "data/checks/__pycache__/x.pyc", "data/checks/.DS_Store", "data/checks/.env", "data/checks/a.pem", "data/checks/node_modules/m.js", "data/checks/.next/n.js", "data/checks/.venv/v.py",
           *(f"skills/arsenal/x/{n}" for n in (".agents/s.md", "scripts/.agents/s.md", "AGENTS.md", ".venv/a.py", "node_modules/p/i.js", ".temp/n.md", ".pytest_cache/README.md", ".ruff_cache/0.1/a", ".vs/a.json", ".vs-hk/a.json", ".archify/a.json", ".playwright-mcp/a.md", "out/a.md", "projects/e/out/a.srt", "audio/seg-001.wav")), "skills/a/.temp/n.md"]  # 清单 6：技能跑过留下的

    def test_固定规则里的一个不带_别的都带(self):
        for n in self.IN + self.OUT: self.put(n, "[]" if n == "data/private-held.json" else "内容")
        outside = self.d / "outside"; outside.mkdir(); (outside / "secret.md").write_text("外面的")
        (self.h / "data/drafts/link.md").symlink_to(outside / "secret.md"); (self.h / "data/linked").symlink_to(outside); (self.h / "memory/dir").symlink_to(outside)
        self.ok(self.all())
        self.assertEqual(self.names(), set(self.base) | set(self.IN), "只差在这里的就是规则漏了或多了")

    LEDGERS = ["data/ledger/parts/knowledge.jsonl", "data/loops/move-docs/ledger.jsonl", "data/loops/fences.jsonl"]  # 自己的账本
    NOT_LEDGERS = ["data/ledger/l.jsonl", "data/ledger/parts/sub/a.jsonl", "data/loops/move-docs/trace.jsonl", "data/loops/move-docs/round-01/ledger.jsonl", "data/loops/ledger.jsonl", "data/loops/a/fences.jsonl", "skills/data/loops/fences.jsonl", "data/drafts/fences.jsonl", "memory/ledger.jsonl"]

    def test_账本能进_别的jsonl照旧挡_照样要清单和点名(self):
        for n in self.LEDGERS + self.NOT_LEDGERS: self.put(n, "{}\n")
        self.releasable("MEMORY.md"); self.stop(self.push("data", "memory", "MEMORY.md"), LIST, *self.LEDGERS)
        self.ok(self.all()); got = self.names()
        self.assertEqual({n for n in got if n.endswith(".jsonl")}, set(self.LEDGERS))
        for n in self.LEDGERS: self.assertFalse(repo.never(n), n); self.assertEqual(repo.ignored([n]), set(), n)
        for n in self.NOT_LEDGERS: self.assertTrue(repo.never(n), n); self.assertEqual(repo.ignored([n]), {n}, n)
        self.put(self.LEDGERS[0], '{"改": 1}\n'); self.stop(self.push(), self.LEDGERS[0]); self.ok(self.push(self.LEDGERS[0]))
        self.put(self.LEDGERS[1], f'{{"k": "{KEY}"}}\n'); self.stop(self.push("data"), "扫到不该公开的")

    def test_固定规则和gitignore对得上(self):
        self.ok(self.all())  # 建好同步仓库
        for n in self.IN: self.assertFalse(repo.never(n), n); self.assertEqual(repo.ignored([n]), set(), n)
        for n in self.OUT: self.assertTrue(repo.never(n), n); self.assertEqual(repo.ignored([n]), {n}, n)

    def test_仓库空着的第一次推也认清点名单(self):
        self.put("data/drafts/a.md", "甲"); self.stop(self.push(), LIST); self.assertEqual(self.bare("for-each-ref"), "")

    def test_新文件照样要点名(self):
        self.ok(self.all()); self.put("data/ledger/b.md", "新的"); self.put("memory/n.md", "新的")
        self.stop(self.push(), "要用 --new 点到名", "data/ledger/b.md", "memory/n.md")
        self.ok(self.push("data", "memory"))

    def test_扣下名单里的不带_理由不打印_写错的路径点名(self):
        for n in ("data/drafts/s.md", "data/drafts/dir/a.md", "data/drafts/dir/deep/b.md", "data/drafts/keep.md", "data/drafts/dirx.md"): self.put(n, f"内容 {n}")
        hold = {"data/drafts/s.md": "理由甲乙丙", "Data/Drafts/DIR/": "理由丁", "data/drafts/nope.md": "理由戊"}
        self.put("data/private-hold.json", json.dumps(hold, ensure_ascii=False))
        out = self.stop(self.all(), "data/drafts/nope.md"); self.assertNotIn("理由", out); self.assertEqual(self.bare("for-each-ref"), "")
        del hold["data/drafts/nope.md"]; self.put("data/private-hold.json", json.dumps(hold, ensure_ascii=False))
        out = self.ok(self.all())
        self.assertEqual({n for n in self.names() if n.startswith("data/drafts/")}, {"data/drafts/keep.md", "data/drafts/dirx.md"})
        self.assertNotIn("理由", out)

    def test_没有扣下名单就停_写法不对也停(self):
        self.put("data/drafts/s.md", "内容"); f = self.h / "data/private-hold.json"
        for body, says in ((None, "没有 data/private-hold.json"), ("{", "读不了"), ("[]", "要写成"), ('{"../x": "a"}', "写法不对"), ('{"./data/drafts/s.md": "a"}', "写法不对"), ('{"/etc": "a"}', "写法不对"), ('{"data/drafts/s.md": 1}', "要写成")):
            f.unlink() if body is None else f.write_text(body)
            with self.assertRaisesRegex(SystemExit, says, msg=body): self.all()
            with self.assertRaisesRegex(SystemExit, says, msg=body): self.pull()
            self.assertEqual(self.bare("for-each-ref"), "", body)

    def test_推过以后扣下的从最新版里去掉(self):
        self.put("data/drafts/s.md", "内容"); self.settled()
        self.put("data/private-hold.json", '{"data/drafts/s.md": "a"}')
        out = self.ok(self.push()); self.assertIn("会从仓库里去掉", out); self.assertIn("data/drafts/s.md", out)
        self.assertNotIn("data/drafts/s.md", self.names(self.mine())); self.assertEqual(self.read("data/drafts/s.md"), "内容")

    def test_图和PDF和大文件照旧拦_放行名单按blob记_内容一变重看(self):
        done = {}
        def clear(*names):
            done.update({repo.hashed([n])[n][1]: "看过" for n in names}); self.put("data/private-cleared.json", json.dumps(done, ensure_ascii=False))
        self.settled()
        self.put("data/drafts/a.png", PNG); self.put("data/drafts/a.pdf", PDF.format("clean")); self.put("data/drafts/a.mp4", b"\0\1\2" * 99)
        out = self.stop(self.push("data"), "data/drafts/a.png  没扫", "data/drafts/a.pdf  没扫")
        self.assertNotIn("a.mp4", out)
        self.assertNotIn("放行", out)
        clear("data/drafts/a.png", "data/drafts/a.pdf", "data/drafts/a.mp4")
        self.ok(self.push("data")); self.assertIn("data/drafts/a.png", self.names(self.mine())); self.assertNotIn("data/drafts/a.mp4", self.names(self.mine()))
        self.put("data/drafts/a.png", PNG + b"changed"); self.stop(self.push("data"), "data/drafts/a.png  没扫")
        clear("data/drafts/a.png", "data/drafts/a.pdf"); self.ok(self.push("data"))
        self.put("data/drafts/b.pdf", PDF.format(KEY)); clear("data/drafts/b.pdf"); self.stop(self.push("data"), "data/drafts/b.pdf:1  Anthropic")
        (self.h / "data/drafts/b.pdf").unlink(); self.put("data/drafts/c.png", KEY); clear("data/drafts/c.png"); self.stop(self.push("data"), "data/drafts/c.png:1  Anthropic")
        (self.h / "data/drafts/c.png").unlink()
        with unittest.mock.patch.object(repo.public_check, "BIG", 99):
            self.put("data/drafts/big.md", "干净" * 200); self.stop(self.push("data"), "data/drafts/big.md  没扫  太大")
            clear("data/drafts/big.md"); self.ok(self.push("data"))
            self.put("data/drafts/big.md", "干净" * 200 + KEY); clear("data/drafts/big.md"); self.stop(self.push("data"), "data/drafts/big.md:1  Anthropic")
        for bad in ("{", "[]"):
            self.put("data/private-cleared.json", bad)
            with self.assertRaisesRegex(SystemExit, "private-cleared"): self.push("data")


class Gate(Sync):
    """data、memory、MEMORY.md：第一次推只认清点名单里的（blob 一致），以后新增和改过的都要点名。"""
    def setUp(self):
        super().setUp()
        self.seed({n: b for n, b in self.base.items() if not n.startswith("MEMORY")}); self.ok(self.pull())
        self.put("data/drafts/a.md", "甲"); self.put("memory/t.md", "乙")

    def test_名单外的和清点以后改过的停下点名_一个都不推(self):
        self.releasable("MEMORY.md", "data/drafts/a.md", "memory/t.md")
        self.put("data/drafts/b.md", "没人看过"); self.put("memory/t.md", "清点以后改了")
        said = self.stop(self.push("data", "memory", "MEMORY.md"), LIST).split("先别推", 1)[1]
        self.assertIn("data/drafts/b.md", said); self.assertIn("memory/t.md", said); self.assertNotIn("data/drafts/a.md", said)
        self.assertEqual(self.branches(), [])

    def test_没有名单或写法不对就停(self):
        self.stop(self.push("data", "memory", "MEMORY.md"), "先别推", LIST)
        for body in ("坏的", "abc\tMEMORY.md\n", "0" * 40 + "\t../x\n", "0" * 40 + " MEMORY.md\n"):
            self.put(LIST, body)
            with self.assertRaisesRegex(SystemExit, "data-releasable", msg=body): self.push("data", "memory", "MEMORY.md")
        self.assertEqual(self.branches(), [])

    def test_对上名单才推得上_名单本身不进(self):
        self.releasable("MEMORY.md", "data/drafts/a.md", "memory/t.md")
        self.ok(self.push("data", "memory", "MEMORY.md")); names = self.names(self.mine())
        self.assertLessEqual({"MEMORY.md", "data/drafts/a.md", "memory/t.md", "data/brand/icon-7c.svg"}, names); self.assertNotIn(LIST, names)

    def test_第一次以后_新增和改过的都要点名_别处照旧(self):
        self.releasable("MEMORY.md", "data/drafts/a.md", "memory/t.md"); self.ok(self.push("data", "memory", "MEMORY.md")); self.open(self.mine()); (self.h / LIST).unlink()
        self.put("SOUL.md", "改了"); self.ok(self.push())
        self.put("data/drafts/a.md", "改了"); self.stop(self.push(), "data/drafts/a.md"); self.ok(self.push("data/drafts/a.md"))
        self.put("MEMORY.md", "改了"); self.stop(self.push(), "MEMORY.md"); self.ok(self.push("MEMORY.md"))
        self.put("data/drafts/c.md", "新的"); self.stop(self.push(), "data/drafts/c.md"); self.ok(self.push("data"))
        (self.h / "data/drafts/c.md").unlink(); self.ok(self.push()); self.assertNotIn("data/drafts/c.md", self.names(self.mine()))

    def test_data_brief可以推_只挡sandbox(self):
        self.put("data/brief/briefs/b.md", "简报"); self.put("data/brief/sandbox/s.md", "采集原始数据"); self.releasable()
        self.ok(self.push("data", "memory", "MEMORY.md")); names = self.names(self.mine())
        self.assertIn("data/brief/briefs/b.md", names); self.assertNotIn("data/brief/sandbox/s.md", names)

    def test_没点头的语料_别人改了不挡推送_也不往家里写(self):
        self.releasable(); self.ok(self.push("data", "memory", "MEMORY.md")); branch = self.mine(); self.open(branch)
        self.commit(branch, {"corpus/new/doc.md": "别人改的"}, on=branch)
        self.put("SOUL.md", "改了"); self.ok(self.push()); self.assertEqual(self.show(branch, "corpus/new/doc.md"), "别人改的")
        self.assertFalse((self.h / "corpus/new").exists())


class Corpus(Sync):
    """语料库里只有主人点过头的目录才推：没点头的跳过并点名，不挡别的文件。"""
    def test_没点头的不推_点名_不挡别的_写进名单才推(self):
        self.put("corpus/new/doc.md", "新收录"); self.put("corpus/new/meta.json", "{}"); self.put("corpus/loose.md", "散放的")
        out = self.ok(self.all()); self.assertIn("corpus/new", out); self.assertIn("corpus/loose.md", out)
        self.assertEqual({n for n in self.names() if n.startswith("corpus/")}, {"corpus/x/doc.md"})
        self.put(CORPUS, "x\n# 主人点过头\nnew\n"); self.ok(self.push("corpus", "skills")); self.assertIn("corpus/new/doc.md", self.names(self.mine()))

    def test_没点头的超过页数也不挡(self):
        self.put("corpus/big/meta.json", '{"pages": 900}'); self.ok(self.all())

    def test_名单里拿掉的不再更新_也不从仓库删_扣下的照样去掉(self):
        self.ok(self.all()); self.put(CORPUS, "# 空\n"); self.put("corpus/x/doc.md", "改过了"); self.put("SOUL.md", "乙")
        self.ok(self.push("skills")); branch = self.mine(); self.assertEqual(self.show(branch, "corpus/x/doc.md"), "x")
        self.open(branch); self.put("data/private-hold.json", '{"corpus/x": "a"}'); self.ok(self.push()); self.assertNotIn("corpus/x/doc.md", self.names(branch))

    def test_没有名单就停(self):
        (self.h / CORPUS).unlink()
        with self.assertRaisesRegex(SystemExit, "public-corpus"): self.all()
        self.assertEqual(self.bare("for-each-ref"), "")


class Books(Sync):
    """在售的书：公开的文本里不能有它的大段原文。"""
    BOOK = "".join(f"第{i}章讲第{i}个道理，说的是硅谷公司怎么在浪潮里起落，每一次都有新的主角登场，旧的主角退场。" for i in range(80))

    def setUp(self):
        super().setUp(); self.put(CORPUS, "x\nlangchao-zhidian-4e\nagentic-design-patterns\n"); self.put("corpus/langchao-zhidian-4e/source.txt", self.BOOK[:1500]); self.put("corpus/agentic-design-patterns/doc.md", "An agent plans, acts, observes and reflects on the outcome before it decides what to do next in the loop. " * 3)
        self.settled()

    def test_抄了三处就停并点名_两处放过(self):
        cut = lambda i: self.BOOK[i * 200:i * 200 + 45]
        self.put("data/drafts/q.md", f"引一段：{cut(0)}。\n我自己的话。\n再引：{cut(1)}。"); self.ok(self.push("data"))
        self.put("data/drafts/q.md", f"引一段：{cut(0)}。\n我自己的话。\n再引：{cut(1)}。\n三引：{cut(2)}。"); out = self.stop(self.push("data"), "data/drafts/q.md", "在售的书")
        self.assertIn("有 3 处", out); self.assertNotIn(cut(1), out)
        self.put("data/drafts/q.md", "\n".join(f"> {c[:20]}\n> {c[20:]}" for c in (cut(0), cut(1), cut(2)))); self.stop(self.push("data"), "有 3 处")  # 折行、引用符号不算
        self.put("data/drafts/q.md", "abc " + "AN AGENT plans, acts, observes and reflects on the outcome before it decides what to do next in the loop. " * 3); self.stop(self.push("data"), "data/drafts/q.md")

    def test_抄了书又带项目名的文件_那一行也打码(self):
        note = pathlib.Path(HOME) / "data/private-notes.md"; self.addCleanup(note.write_text, NOTE); note.write_text("- 公开词：Wicker（藤编）。\n")
        self.put("data/drafts/Wicker-q.md", "。\n".join(self.BOOK[i * 200:i * 200 + 45] for i in range(3))); out = self.stop(self.push("data"), "在售的书", "data/drafts/＊ #"); self.assertNotIn("Wicker", out)

    def test_一段抄得长算几处_短引文和两份摘要不算(self):
        cut = lambda n: next(self.BOOK[100:j] for j in range(101, 900) if len(repo.letters(self.BOOK[100:j])) == n)
        self.put("data/drafts/q.md", cut(120)); self.stop(self.push("data"), "有 3 处")
        self.put("data/drafts/q.md", cut(119)); self.ok(self.push("data"))
        self.put("data/drafts/q.md", "\n".join(self.BOOK[i:i + 39] for i in (0, 100, 200, 300))); self.ok(self.push("data"))
        self.put("corpus/langchao-zhidian-4e/summary.md", self.BOOK[:400]); self.ok(self.push("corpus"))

    def test_原文一变全部重扫(self):
        self.put("data/drafts/q.md", "".join(self.BOOK[i * 200 + 1500:i * 200 + 1545] for i in range(3))); self.ok(self.push("data"))
        self.put("corpus/langchao-zhidian-4e/doc.md", self.BOOK); self.stop(self.push(), "data/drafts/q.md")


class Home(Sync):
    """拿回家：三方比，只写远端改过的。"""
    def test_第一次拿docs和apps_拿回来以后改了能推(self):
        base = self.settled(); self.commit("main", {"docs/a.md": "精读", "docs/assets/f.png": "PNG", "apps/wiki/x.ts": "let x = 1", "apps/wiki/.gitignore": "content/\n"}, on=base)
        self.stop(self.push(), "main 往前走了", "repo.py pull")
        self.assertFalse((self.h / "docs").exists())
        out = self.ok(self.pull()); self.assertIn("写了 4 个", out)
        self.assertEqual((self.read("docs/a.md"), self.read("apps/wiki/x.ts")), ("精读", "let x = 1"))
        self.assertEqual(run(self.d, "git", "--git-dir", str(self.h / "data/repos/maxwell.git"), "rev-parse", "refs/sync/last"), self.head())
        self.ok(self.push()); self.assertIn("没有要推的", self.push()[1])
        self.put("docs/a.md", "改过"); self.put("apps/wiki/content/built.md", "构建出来的"); self.put("docs/new.md", "新的")
        self.stop(self.push(), "docs/new.md"); self.ok(self.push("docs/new.md"))
        branch = self.mine(); self.assertEqual(self.show(branch, "docs/a.md"), "改过"); self.assertNotIn("apps/wiki/content/built.md", self.names(branch))
        self.assertIn("docs/assets/f.png", self.names(branch))

    def test_清单6_法器从main拉回家_马上看要推0份_跑过以后还是0份(self):
        base = self.settled(); files = {f"skills/arsenal/{n}/{f}": f"{n} 的 {f}" for n in ("x", "y") for f in ("SKILL.md", "docs/.agents/issue.md", "docs/diagrams/a/a.html", "docs/diagrams/a/a-dark.png", "assets/hello.gif", "evals/a.json", ".github/ISSUE_TEMPLATE/a.md", ".pre-commit-config.yaml")}
        self.commit("main", files, on=base); self.ok(self.pull()); self.assertEqual({n: self.read(n) for n in files}, files)
        said = lambda: self.quiet(lambda: int(repo.alone(repo.look)().bad)); self.assertIn("跟 main 一样，没有要推的", self.ok(said()))
        for n in Push.OUT:
            if n.startswith("skills/arsenal/x/"): self.put(n, "跑出来的"); self.put(n.replace("/x/", "/y/"), "跑出来的")
        self.assertIn("跟 main 一样，没有要推的", self.ok(said()))
        self.put("skills/arsenal/x/docs/.agents/issue.md", "家里改过"); (self.h / "skills/arsenal/y/evals/a.json").unlink(); self.ok(self.push()); branch = self.mine()
        self.assertEqual(self.show(branch, "skills/arsenal/x/docs/.agents/issue.md"), "家里改过"); self.assertEqual(self.names() - self.names(branch), {"skills/arsenal/y/evals/a.json"}, "不是因为压根不看这个目录")

    def test_没拿回家之前_推送不把它们从仓库里删掉(self):
        base = self.settled(); docs = self.commit("main", {"docs/a.md": "精读", "data/held.md": "别人放的"}, on=base)
        self.put("SOUL.md", "乙"); self.stop(self.push(), "main 往前走了", "repo.py pull"); self.stop(self.saw(docs), "没有要认的状态", "repo.py pull"); self.stop(self.push(), "repo.py pull")
        self.assertEqual((self.head(), self.branches()), (docs, []))
        self.ok(self.pull()); self.assertEqual(self.read("docs/a.md"), "精读")

    def test_分支上别人加的本机没有_认过以后原样带着(self):
        base, branch = self.branch(); theirs = self.commit(branch, {"docs/a.md": "评审加的"}, on=branch)
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "别人的改动", "docs/a.md"); self.ok(self.saw(theirs)); self.ok(self.push("MEMORY.md"))
        self.assertEqual(self.show(branch, "docs/a.md"), "评审加的"); self.assertFalse((self.h / "docs").exists())
        self.put("MEMORY.md", "再改"); self.ok(self.push("MEMORY.md")); self.assertEqual(self.show(branch, "docs/a.md"), "评审加的", "认过一次就不再拦")

    def test_只有远端改过的写回家_家里改过的不动_两边一样不算冲突(self):
        base = self.settled(); self.commit("main", {"SOUL.md": "远端改的", "README.md": "一样"}, on=base)
        self.put("README.md", "一样"); self.put("MEMORY.md", "家里改的")
        out = self.ok(self.pull()); self.assertIn("写了 1 个", out)
        self.assertEqual((self.read("SOUL.md"), self.read("README.md"), self.read("MEMORY.md")), ("远端改的", "一样", "家里改的"))
        self.ok(self.push("MEMORY.md")); branch = self.mine(); self.assertEqual(self.show(branch, "MEMORY.md"), "家里改的")

    def test_两边都改过就停_一个都不写_列出来(self):
        base = self.settled(); self.commit("main", {"SOUL.md": "远端", "README.md": "远端", "LICENSE": "远端", "docs/a.md": "x"}, on=base)
        self.put("SOUL.md", "家里"); self.put("README.md", "家里")
        before = self.head()
        out = self.stop(self.pull(), "SOUL.md", "README.md", "一个都没写"); self.assertNotIn("LICENSE", out)
        self.assertEqual((self.read("LICENSE"), self.read("SOUL.md"), (self.h / "docs").exists()), ("MIT", "家里", False))
        self.stop(self.push(), "main 往前走了"); self.assertEqual(self.head(), before)

    def test_远端删掉的_家里没改过就删_改过就停_删之前留底(self):
        self.put("data/reports/old/gone.md", "删我"); self.put("data/reports/old/edit.md", "别删"); base = self.settled()
        self.commit("main", drop=["data/reports/old/gone.md", "data/reports/old/edit.md"], on=base); self.put("data/reports/old/edit.md", "家里改过")
        self.stop(self.pull(), "data/reports/old/edit.md"); self.assertTrue((self.h / "data/reports/old/gone.md").exists())
        self.put("data/reports/old/edit.md", "别删")
        self.assertIn("删了 2 个", self.ok(self.pull()))
        self.assertFalse((self.h / "data/reports/old").exists(), "空目录一起收掉")
        saved = home.load()[1]; self.assertEqual((saved["data/reports/old/gone.md"].decode(), saved["data/reports/old/edit.md"].decode()), ("删我", "别删"))
        self.ok(self.push()); self.assertNotIn("data/reports/old/gone.md", self.names(self.mine()) if self.branches() else self.names())

    def test_写之前留底_docs和apps不进去(self):
        base = self.settled(); self.commit("main", {"docs/a.md": "旧", "apps/a.ts": "旧"}, on=base); self.ok(self.pull())
        self.commit("main", {"docs/a.md": "新", "apps/a.ts": "新", "data/brand/icon-7c.svg": "<svg>2</svg>", "corpus/x/doc.md": "新"}, on=self.head()); self.ok(self.pull())
        saved = home.load()[1]
        self.assertEqual((saved["data/brand/icon-7c.svg"].decode(), saved["corpus/x/doc.md"].decode(), saved["SOUL.md"].decode()), ("<svg/>", "x", "甲"))
        self.assertFalse([n for n in saved if n.startswith(("docs/", "apps/"))])
        code, out = self.quiet(home.diff, None); self.assertNotIn("没了", out, out)

    def test_名单外的绝不碰(self):
        base = self.settled()
        for n in ("data/private-notes.md", "data/drafts/held.md", "data/drafts/a.jsonl", "data/videos/finished/v.md"): self.put(n, "家里的")
        self.put("data/private-hold.json", '{"data/drafts/held.md": "a"}')
        self.commit("main", {n: "远端" for n in ("data/private-notes.md", "data/drafts/held.md", "data/drafts/a.jsonl", "data/videos/finished/v.md", "AGENTS.md", "data/drafts/new.md")}, on=base)
        out = self.ok(self.pull()); self.assertIn("不归同步管", out)
        self.assertEqual([self.read(n) for n in ("data/private-notes.md", "data/drafts/held.md", "data/drafts/a.jsonl", "data/videos/finished/v.md")], ["家里的"] * 4)
        self.assertFalse((self.h / "AGENTS.md").exists()); self.assertEqual(self.read("data/drafts/new.md"), "远端")

    def test_软链和撞名和往外跳的_停(self):
        base = self.settled()
        for label, files, modes in (("软链", {"docs/l": "/etc"}, {"docs/l": "120000"}), ("大小写", {"Readme.md": "y"}, {}), ("大小写", {"docs/a.md": "y", "DOCS/b.md": "y"}, {}), ("子模块", {}, {})):
            if label == "子模块": break
            bad = self.commit("main", files, modes=modes, on=base); self.assertEqual(self.stop(self.pull(), "一个都没写").count("写了"), 0, label)
            self.assertFalse((self.h / "docs").exists(), label); self.bare("update-ref", "refs/heads/main", base)
        # .. 和 .git 一类的路径 git 自己不肯做进索引，用 mktree 直接造
        blob = subprocess.run(["git", "--git-dir", str(self.up), "hash-object", "-w", "--stdin"], input="x", capture_output=True, text=True, check=True).stdout.strip()
        mk = lambda rows: subprocess.run(["git", "--git-dir", str(self.up), "mktree"], input=rows, capture_output=True, text=True, check=True).stdout.strip()
        old = self.bare("ls-tree", "main")
        for evil in ("..", ".git", ".GIT"):
            tree = mk(old + f"\n040000 tree {mk(f'100644 blob {blob}' + chr(9) + 'x' + chr(10))}\t{evil}\n")
            done = run(self.d, "git", "--git-dir", str(self.up), "-c", "user.name=o", "-c", "user.email=o@x.y", "commit-tree", tree, "-p", base, "-m", "x")
            self.bare("update-ref", "refs/heads/main", done)
            self.stop(self.pull(), "不该有的路径"); self.assertFalse((self.h.parent / "x").exists(), evil)
            self.bare("update-ref", "refs/heads/main", base)

    def test_家里的位置被别的东西占着_停(self):
        base = self.settled(); self.commit("main", {"docs/a.md": "x", "docs/b/c.md": "y", "data/drafts/Note.md": "z"}, on=base)
        outside = self.d / "outside"; outside.mkdir(); (self.h / "docs").symlink_to(outside)
        self.stop(self.pull(), "docs/a.md"); self.assertEqual(list(outside.iterdir()), [])
        (self.h / "docs").unlink(); self.put("docs/b", "占着"); self.stop(self.pull(), "docs/b/c.md")
        (self.h / "docs/b").unlink(); self.put("data/drafts/note.md", "家里的"); self.stop(self.pull(), "data/drafts/Note.md")
        self.assertEqual(self.read("data/drafts/note.md"), "家里的")
        (self.h / "data/drafts/note.md").unlink(); self.ok(self.pull()); self.assertEqual(self.read("docs/b/c.md"), "y")

    def test_断在一半_不让推_重跑接得上(self):
        base = self.settled(); files = {f"docs/{i}.md": f"第{i}份" for i in range(6)} | {"SOUL.md": "远端改的"}; self.commit("main", files, on=base)
        real, count = os.replace, []
        def cut(a, b):
            count.append(b)
            if len(count) > 3: raise KeyboardInterrupt
            real(a, b)
        with unittest.mock.patch.object(repo.os, "replace", cut), self.assertRaises(KeyboardInterrupt): self.pull()
        half = [n for n in files if (self.h / n).exists() and self.read(n) == files[n]]; self.assertTrue(0 < len(half) < len(files), half)
        self.assertFalse(list(self.h.rglob("*.part")) and any("data/repos" not in str(p) for p in self.h.rglob("*.part")))
        self.stop(self.push(), "断在一半")
        self.ok(self.pull()); self.assertEqual({n: self.read(n) for n in files}, files); self.ok(self.push()); self.assertIn("没有要推的", self.push()[1])

    def test_断在一半以后main又变了_接得上(self):
        base = self.settled(); files = {f"docs/{i}.md": f"第{i}份" for i in range(6)}; self.commit("main", files, on=base)
        real, count = os.replace, []
        def cut(a, b):
            count.append(b)
            if len(count) > 3: raise KeyboardInterrupt
            real(a, b)
        with unittest.mock.patch.object(repo.os, "replace", cut), self.assertRaises(KeyboardInterrupt): self.pull()
        self.commit("main", {f"docs/{i}.md": f"改过{i}" for i in range(6)}, drop=[], on=self.head())
        self.ok(self.pull()); self.assertEqual({f"docs/{i}.md": self.read(f"docs/{i}.md") for i in range(6)}, {f"docs/{i}.md": f"改过{i}" for i in range(6)})

    def test_写完比对不上_不往前挪(self):
        base = self.settled(); self.commit("main", {"SOUL.md": "远端改的"}, on=base)
        with unittest.mock.patch.object(repo, "write", lambda files: self.put("SOUL.md", "写坏了")): self.stop(self.pull(), "对不上")
        self.assertNotEqual(run(self.d, "git", "--git-dir", str(self.h / "data/repos/maxwell.git"), "rev-parse", "refs/sync/last"), self.head())
        self.stop(self.push(), "断在一半")
        self.put("SOUL.md", "甲"); self.ok(self.pull()); self.assertEqual(self.read("SOUL.md"), "远端改的")


class Peek(Sync):
    """pull --look 只看不动：列出会写、会删、会停的，家里和同步记录一样不改。"""
    def test_只列清单_一个都不写(self):
        base = self.settled(); self.commit("main", {"docs/a.md": "精读", "SOUL.md": "远端改的"}, drop=["skills/a/SKILL.md"], on=base)
        git = lambda *a: run(self.d, "git", "--git-dir", str(self.h / "data/repos/maxwell.git"), *a)
        before = (git("for-each-ref", "refs/sync"), (self.h / "data/repos/maxwell.git/sync.json").read_text(), len(home.snaps()))
        out = self.ok(self.quiet(repo.pull, True))
        for s in ("会写 2 个", "docs/a.md", "SOUL.md", "会删 1 个", "skills/a/SKILL.md"): self.assertIn(s, out)
        self.assertEqual((self.read("SOUL.md"), (self.h / "docs").exists(), (self.h / "skills/a/SKILL.md").exists()), ("甲", False, True))
        self.assertEqual((git("for-each-ref", "refs/sync"), (self.h / "data/repos/maxwell.git/sync.json").read_text(), len(home.snaps())), before)
        self.put("SOUL.md", "家里改的"); self.assertIn("SOUL.md", self.stop(self.quiet(repo.pull, True), "两边都改过"))

    def test_按顶层目录汇总(self):
        base = self.settled(); self.commit("main", {f"docs/{i}.md": "x" for i in range(30)} | {f"apps/w/{i}.ts": "y" for i in range(3)}, on=base)
        out = self.ok(self.quiet(repo.pull, True)); self.assertIn("docs 30", out); self.assertIn("apps 3", out)


class Kept(Sync):
    """每一种停下：照打出来的提示做完，推上去，把分支合进 main，别人在 main 上改过的文件（点过名的除外）一个都不变回旧版。"""
    OTHERS = {"README.md": "别人改的说明", "skills/a/SKILL.md": "别人改的技能", "docs/a.md": "别人写的"}

    def others(self, on, **more):
        return self.commit("main", {**self.OTHERS, **more}, on=on)

    def landed(self, *named, mine=()):
        """推上去、合进 main，核对别人改过的。"""
        before = set(self.branches()); self.put("MEMORY.md", "这次自己记的"); self.ok(self.push("MEMORY.md", *named))
        to = next(iter(set(self.branches()) - before), None) or next(b for b in self.branches() if self.show(b, "MEMORY.md") == "这次自己记的")
        self.merge(to)
        for name, body in self.OTHERS.items():
            if name not in mine: self.assertEqual(self.show("main", name), body, name)

    def test_分支倒回不加东西就合掉_推过的拿不准_不推回去(self):
        for new in (False, True):
            with self.subTest(new=new):
                self.setUp(); base, branch = self.branch(); v1 = self.head(branch); name = "docs/leak.md" if new else "SOUL.md"
                self.put(name, "第二次推"); self.ok(self.push(*[name] * new)); self.bare("update-ref", f"refs/heads/{branch}", v1); self.merge(branch)
                self.stop(self.pull(), name, "两边都改过"); self.assertEqual(self.read(name), "第二次推")
                if new: (self.h / name).unlink()
                else: self.put(name, "乙")
                self.ok(self.pull()); self.put("MEMORY.md", "收尾记的"); self.ok(self.push("MEMORY.md")); self.merge(next(b for b in self.branches() if b != branch))
                self.assertEqual(self.show("main", "MEMORY.md"), "收尾记的")
                if new: self.assertNotIn(name, self.names())
                else: self.assertEqual(self.show("main", name), "乙")

    def test_第二笔把第一笔撤回_倒回到第一笔再合掉_pull要问(self):
        for name, back in (("SOUL.md", "甲"), ("docs/leak.md", None)):  # 改了又改回去、加了又删掉：只比两头，净差是零
            for squash in (False, True):
                with self.subTest(name=name, squash=squash):
                    self.setUp(); self.settled(); self.put(name, "第一笔"); self.ok(self.push(name)); branch = self.mine(); self.open(branch); first = self.head(branch)
                    self.put(name, back) if back else (self.h / name).unlink()
                    self.ok(self.push()); self.bare("update-ref", f"refs/heads/{branch}", first); self.merge(branch, squash); self.stop(self.pull(), name, "两边都改过")

    def test_倒回掉的那笔main上本来就有了_家里又改_不问(self):
        self.setUp(); self.settled(); self.put("skills/a/SKILL.md", "第一笔"); self.ok(self.push("skills")); branch = self.mine(); self.open(branch); first = self.head(branch)
        self.put("SOUL.md", "丙"); self.ok(self.push()); self.commit("main", {"SOUL.md": "丙"}, on=self.head()); self.ok(self.pull())  # 别人在 main 上做了同样的改动
        self.bare("update-ref", f"refs/heads/{branch}", first); self.merge(branch); self.put("SOUL.md", "家里又改的"); self.ok(self.pull()); self.assertEqual((self.h / "SOUL.md").read_text(), "家里又改的")

    def test_倒回以后别人又加了一笔再合掉_撤回过的照样要问(self):
        for squash in (False, True):
            with self.subTest(squash=squash):
                self.setUp(); base, branch = self.branch("第一笔"); first = self.head(branch); self.put("SOUL.md", "甲"); self.ok(self.push())
                self.bare("update-ref", f"refs/heads/{branch}", first); self.commit(branch, {"README.md": "别人加的"}); self.merge(branch, squash); self.stop(self.pull(), "SOUL.md", "两边都改过")

    def test_别人在分支上新加的_存进家里又合掉_main撤销了就要问(self):
        self.setUp(); base, branch = self.branch(); self.commit(branch, {"docs/new.md": "别人加的"}); self.put("docs/new.md", "别人加的"); self.merge(branch, False)
        self.commit("main", {"SOUL.md": "甲"}, drop=("docs/new.md",), on=self.head()); self.stop(self.pull(), "docs/new.md", "两边都改过")

    def test_别人在分支上改的存进家里_推的时候没有要推的_分支又倒回去就要问(self):
        base, branch = self.branch(); ours = self.head(branch); self.commit(branch, {"SOUL.md": "别人改的"}); self.put("SOUL.md", "别人改的")
        self.assertIn("没有要推的", self.ok(self.push())); self.bare("update-ref", f"refs/heads/{branch}", ours)
        self.put("MEMORY.md", "又记一笔"); self.releasable(); self.stop(self.push("MEMORY.md"), "别人的改动", "SOUL.md")

    def left_behind(self, how, also={}):
        """别人在分支 b 上改的存进家里认下（push 或 saw），b 关掉、家里改回去，再开分支 c。回 c 的头。"""
        self.setUp(); self.settled(); self.ok(self.pull())
        self.commit("rules/b", {"SOUL.md": "别人改的", **also}); self.open("rules/b"); self.put("SOUL.md", "别人改的")
        for name, body in also.items(): self.put(name, body)
        self.ok(self.saw(self.head("rules/b")) if how == "saw" else self.push())
        self.prs["rules/b"] = [("CLOSED", "")]; self.put("SOUL.md", "甲")
        return lambda files: (self.commit("rules/c", files), self.open("rules/c"), self.put("docs/c.md", "c"), self.put("MEMORY.md", "又记一笔"), self.releasable(), self.head("rules/c"))[-1]

    def test_认过的分支关了_同样的改动又在另一条分支上_要问(self):
        for how in ("saw", "push"):
            with self.subTest(how=how):
                tip = self.left_behind(how)({"SOUL.md": "别人改的", "docs/c.md": "c"})
                self.stop(self.push("MEMORY.md", "docs"), "别人的改动", "SOUL.md"); self.assertEqual(self.head("rules/c"), tip)

    def test_只在旧分支上的文件_新分支从没碰过_不算别人改的(self):
        for how in ("saw", "push"):
            with self.subTest(how=how):
                self.left_behind(how, {"docs/b.md": "只在 b 上"})({"docs/c.md": "c"})
                self.ok(self.push("MEMORY.md", "docs"))

    def test_分支合进了main带来的没点头语料_不挡记看过_倒回了要问(self):
        base, branch = self.branch(); self.commit("main", {"corpus/y/doc.md": "x"}); self.ok(self.pull())
        made = self.bare("merge-tree", "--write-tree", branch, "main")
        self.bare("update-ref", f"refs/heads/{branch}", self.bare("-c", "user.name=o", "-c", "user.email=o@x.y", "commit-tree", made, "-p", branch, "-p", "main", "-m", "合")); back = self.head(branch)
        self.commit(branch, {"SOUL.md": "别人改的"}); self.put("SOUL.md", "别人改的"); self.assertIn("没有要推的", self.ok(self.push()))
        self.bare("update-ref", f"refs/heads/{branch}", back); self.put("MEMORY.md", "又记一笔"); self.releasable(); self.stop(self.push("MEMORY.md"), "别人的改动", "SOUL.md")

    def carried_on(self, how="saw"):
        """别人在分支 b 上改了 SOUL.md、又一笔加了 docs/b.md，家里存下认了（push 或 saw），b 关掉。回 b 第一笔的提交号。"""
        self.setUp(); self.settled(); self.ok(self.pull())
        self.commit("rules/b", {"SOUL.md": "别人改的"}); first = self.head("rules/b"); self.commit("rules/b", {"docs/b.md": "第二笔"}); self.open("rules/b")
        self.put("SOUL.md", "别人改的"); self.put("docs/b.md", "第二笔"); self.ok(self.saw(self.head("rules/b")) if how == "saw" else self.push()); self.prs["rules/b"] = [("CLOSED", "")]
        return first

    def onto_c(self):
        """分支 c 上的提交做好了：开 PR，家里记一笔再推。回 (推之前 c 的头, 推的结果)。"""
        self.open("rules/c"); self.put("MEMORY.md", "又记一笔"); self.releasable(); return self.head("rules/c"), self.push("MEMORY.md", "docs")

    def test_换了分支_新分支上撤回删掉的要问(self):
        def revert(first): self.commit("rules/c", {"SOUL.md": "甲"}, on="rules/b")
        def delete(first): self.commit("rules/c", drop=("docs/b.md",), on="rules/b")
        def middle(first): self.commit("rules/c", {"SOUL.md": "甲"}, on=first)
        def redone(first): self.commit("rules/c", {"SOUL.md": "别人改的"}); self.commit("rules/c", {"SOUL.md": "甲"})
        for how, make, name in (("saw", revert, "SOUL.md"), ("saw", delete, "docs/b.md"), ("push", delete, "docs/b.md"), ("saw", middle, "SOUL.md"), ("saw", redone, "SOUL.md")):
            with self.subTest(how=how, make=make.__name__):
                make(self.carried_on(how)); tip, got = self.onto_c(); self.stop(got, "别人的改动", name); self.assertEqual(self.head("rules/c"), tip)

    def test_换了分支_新分支没碰过认下的文件_照推(self):
        def fresh(): self.commit("rules/c", {"docs/c.md": "c"}); self.put("docs/c.md", "c")
        def kept(): self.commit("rules/c", on="rules/b"); self.put("SOUL.md", "认下以后家里又改")
        for make in (fresh, kept):
            with self.subTest(make=make.__name__):
                self.carried_on(); make(); self.ok(self.onto_c()[1])

    def test_分支合进了拿回家的main_main带来的不算别人改(self):
        self.setUp(); self.settled(); self.ok(self.pull()); self.commit("rules/c", {"docs/c.md": "c"}); self.commit("main", {"docs/m.md": "main 加的"}); self.ok(self.pull())
        made = self.bare("merge-tree", "--write-tree", "rules/c", "main")
        self.bare("update-ref", "refs/heads/rules/c", self.bare("-c", "user.name=o", "-c", "user.email=o@x.y", "commit-tree", made, "-p", "rules/c", "-p", "main", "-m", "合"))
        self.put("docs/m.md", "家里又改过"); self.put("docs/c.md", "c"); self.ok(self.onto_c()[1])

    def test_没点头的语料加了又删_照记看过_倒回了要问(self):
        self.settled(); self.ok(self.pull()); self.commit("rules/c", {"corpus/y/doc.md": "误传"}); self.commit("rules/c", drop=("corpus/y/doc.md",)); self.open("rules/c"); back = self.head("rules/c")
        self.commit("rules/c", {"SOUL.md": "别人改的"}); self.put("SOUL.md", "别人改的"); self.assertIn("没有要推的", self.ok(self.push()))
        self.bare("update-ref", "refs/heads/rules/c", back); self.put("MEMORY.md", "又记一笔"); self.releasable(); self.stop(self.push("MEMORY.md"), "别人的改动", "SOUL.md")

    def test_认过的分支关了_又认另一条_合掉又被撤销就要问(self):
        for how in ("saw", "push"):  # 照提示认下，或者存进家里再推、没有要推的
            with self.subTest(how=how):
                self.setUp(); self.settled(); self.ok(self.pull())
                for name in ("b", "c"):
                    branch, file = f"rules/{name}", f"docs/{name}.md"; self.commit(branch, {file: "别人的"}); self.open(branch); self.put(file, "别人的")
                    self.ok(self.saw(self.head(branch)) if how == "saw" else self.push())
                    if name == "b": self.prs[branch] = [("CLOSED", "")]; (self.h / file).unlink()
                self.merge(branch, True); self.commit("main", {"SOUL.md": "甲"}, drop=(file,)); self.stop(self.pull(), file, "两边都改过")

    def test_关过几次跟着分支走_换了分支重新数(self):
        base, first = self.branch(); self.prs[first] = [("CLOSED", ""), ("OPEN", "")]; tip = self.head(first); self.ok(self.saw(tip))
        done = self.merge(first); self.prs[first] = [("CLOSED", "", tip), ("MERGED", done, tip)]; self.ok(self.pull())
        self.commit("rules/b", {"docs/b.md": "别人的"}); self.open("rules/b"); self.put("docs/b.md", "别人的"); self.ok(self.saw(self.head("rules/b")))
        self.put("SOUL.md", "再改"); self.ok(self.push()); self.prs["rules/b"] = [("CLOSED", "")]; self.put("SOUL.md", "又改"); self.stop(self.push(), "关了没合")

    def test_没点头的语料被别人在分支上改过_没有要推的不算看过_点了头要问(self):
        base, branch = self.branch(); self.put(CORPUS, "y\n"); self.ok(self.push()); self.commit(branch, {"corpus/x/doc.md": "别人改的"})
        self.assertIn("没有要推的", self.ok(self.push())); self.put(CORPUS, "x\n"); self.releasable(); self.stop(self.push("corpus"), "别人的改动", "corpus/x/doc.md")

    def ready(self):
        """main 和我们都改了 SOUL.md，家里合好拿回家了，分支上还是我们自己那版，没再推。"""
        self.setUp(); self.settled(); self.put("skills/a/SKILL.md", "第一笔"); self.ok(self.push("skills")); branch = self.mine(); self.open(branch); first = self.head(branch)
        self.put("SOUL.md", "我们的"); self.ok(self.push()); self.commit("main", {"SOUL.md": "别人的"}, on=self.head()); self.stop(self.pull(), "SOUL.md")
        self.put("SOUL.md", "别人的，加上我们的"); self.ok(self.pull("SOUL.md")); return branch, first

    def without(self, to, branch):
        """main 和分支合成一个提交，放到 to 上，SOUL.md 照 main 那版：我们推过的被去掉了。"""
        made = self.commit("tmp", {"SOUL.md": "别人的"}, on=branch); a, b = (branch, "main") if to == branch else ("main", branch)
        made = self.bare("commit-tree", f"{made}^{{tree}}", "-p", a, "-p", b, "-m", "合"); self.bare("update-ref", f"refs/heads/{to}", made); self.bare("update-ref", "-d", "refs/heads/tmp"); return made

    def test_推过的在合掉时没进main_main也改过同一个文件_pull要问(self):
        for how in ("倒回再合", "倒回再合，压成一个", "解冲突时去掉"):
            with self.subTest(how=how):
                branch, first = self.ready(); head = self.head(branch)
                if how == "解冲突时去掉": self.prs[branch] = [("MERGED", self.without("main", branch), head, 1)]
                else: self.bare("update-ref", f"refs/heads/{branch}", first); self.merge(branch, "压" in how)
                self.stop(self.pull(), "SOUL.md", "两边都改过"); self.put("SOUL.md", "别人的"); self.ok(self.pull()); self.put("MEMORY.md", "收尾记的"); self.ok(self.push("MEMORY.md"))
                self.merge(next(b for b in self.branches() if b != branch)); self.assertEqual((self.show("main", "MEMORY.md"), self.show("main", "SOUL.md")), ("收尾记的", "别人的"))

    def test_别人把main合进分支时去掉了我们的_push停(self):
        branch, _ = self.ready(); self.without(branch, branch); self.stop(self.push(), "别人的改动", "SOUL.md"); self.stop(self.saw(self.head(branch)), "SOUL.md", "--mine")
        self.put("SOUL.md", "别人的"); self.ok(self.saw(self.head(branch))); self.put("MEMORY.md", "收尾记的"); self.ok(self.push("MEMORY.md")); self.assertEqual(self.show(branch, "SOUL.md"), "别人的")

    def updated(self, branch, files):
        """网页上点 Update branch：main 合进分支，files 是合出来跟分支不一样的那些。"""
        made = self.commit("tmp", files, on=branch)
        self.bare("update-ref", f"refs/heads/{branch}", self.bare("commit-tree", f"{made}^{{tree}}", "-p", branch, "-p", "main", "-m", "合")); self.bare("update-ref", "-d", "refs/heads/tmp")

    def test_分支合掉以后家里改我们没碰过的文件_不算两边都改过(self):
        for update in (False, True):  # update：别人先把 main 合进了分支
            with self.subTest(update=update):
                self.setUp(); self.settled(); self.put("skills/a/SKILL.md", "第一笔"); self.ok(self.push("skills")); branch = self.mine(); self.open(branch)
                self.commit("main", {"SOUL.md": "别人的"}, on=self.head()); self.ok(self.pull())
                if update: self.updated(branch, {"SOUL.md": "别人的"})
                self.merge(branch); self.put("SOUL.md", "家里又改的"); self.ok(self.pull()); self.assertEqual((self.h / "SOUL.md").read_text(), "家里又改的")

    def test_别人只把main合进分支_不算别人的改动(self):
        branch, _ = self.ready(); self.commit("main", {"MEMORY.md": "别人记的"}, on=self.head()); self.ok(self.pull()); self.put("MEMORY.md", "拿回来以后接着记")
        self.updated(branch, {"SOUL.md": "别人的，加上我们的", "MEMORY.md": "别人记的"})  # 冲突照合好的那版解
        self.ok(self.push("MEMORY.md")); self.assertEqual(self.show(branch, "MEMORY.md"), "拿回来以后接着记")

    def test_分支倒回到起点又关了PR_main往前走过_saw照样点名(self):
        for new in (False, True):
            with self.subTest(new=new):
                self.setUp(); base = self.settled(); name = "docs/leak.md" if new else "SOUL.md"; self.put(name, "我们的"); self.ok(self.push(*[name] * new)); branch = self.mine(); self.open(branch)
                self.commit("main", {"README.md": "别人的"}, on=base); self.ok(self.pull()); self.bare("update-ref", f"refs/heads/{branch}", base); self.prs[branch] = [("CLOSED", "")]
                self.stop(self.push(), name); self.stop(self.saw(self.head()), name, "--mine")
                if new: (self.h / name).unlink()
                else: self.put(name, "甲")
                self.ok(self.saw(self.head())); self.put("MEMORY.md", "收尾记的"); self.ok(self.push("MEMORY.md")); self.merge(next(b for b in self.branches() if b != branch))
                self.assertEqual(self.show("main", "MEMORY.md"), "收尾记的")
                if new: self.assertNotIn(name, self.names())
                else: self.assertEqual(self.show("main", name), "甲")

    def test_main倒回又关了PR_别人改回的跟倒回后的main一样_saw照样点名(self):
        base = self.settled(); self.commit("main", {"SOUL.md": "丙"}, on=base); self.ok(self.pull()); self.put("SOUL.md", "乙"); self.ok(self.push()); branch = self.mine(); self.open(branch)
        self.commit(branch, {"SOUL.md": "甲"}, on=branch); self.bare("update-ref", "refs/heads/main", base); self.prs[branch] = [("CLOSED", "")]
        self.stop(self.push(), "SOUL.md"); self.stop(self.saw(base), "SOUL.md", "--mine")
        self.put("SOUL.md", "甲"); self.ok(self.saw(base)); self.ok(self.pull()); self.put("MEMORY.md", "收尾记的"); self.ok(self.push("MEMORY.md"))
        self.merge(next(b for b in self.branches() if b != branch)); self.assertEqual((self.show("main", "MEMORY.md"), self.show("main", "SOUL.md")), ("收尾记的", "甲"))

    def test_pull冲突_合好点名_别的照写(self):
        base, branch = self.branch(); self.merge(branch); self.others(self.head(), **{"SOUL.md": "别人改的"}); self.put("SOUL.md", "家里也改了")
        out = self.stop(self.pull(), "SOUL.md", "--mine"); self.assertIn("git --git-dir data/repos/maxwell.git show", out); self.assertEqual(self.read("README.md"), "说明", "一个都不写")
        self.put("MEMORY.md", "又改"); self.assertNotIn("repo.py saw", self.stop(self.push("MEMORY.md"), "repo.py pull"))
        self.put("SOUL.md", "两边合起来的"); self.ok(self.pull("SOUL.md")); self.assertEqual((self.read("SOUL.md"), self.read("README.md")), ("两边合起来的", "别人改的说明"))
        self.landed("SOUL.md"); self.assertEqual(self.show("main", "SOUL.md"), "两边合起来的")

    def test_pull冲突没点全_一个都不写(self):
        base = self.settled(); self.others(base, **{"SOUL.md": "别人改的"}); self.put("SOUL.md", "家里也改了"); self.put("README.md", "家里的说明")
        out = self.stop(self.pull("SOUL.md"), "README.md"); self.assertEqual(self.read("skills/a/SKILL.md"), "丙")
        self.stop(self.pull("SOUL.md", "README.md", "LICENSE"), "LICENSE")

    def test_位置被别的东西占着_不能点名跳过(self):
        base = self.settled(); self.others(base); (self.h / "docs/a.md").mkdir(parents=True); self.put("docs/a.md/x", "1")
        self.stop(self.pull("docs/a.md"), "docs/a.md", "--mine 跳不过"); self.assertEqual(self.read("README.md"), "说明")
        self.put("data/drafts/note.md", "家里的"); self.commit("main", {"data/drafts/Note.md": "别人的"}, on=self.head())
        self.stop(self.pull("data/drafts/Note.md", "docs/a.md"), "data/drafts/Note.md", "--mine 跳不过"); (self.h / "data/drafts/note.md").unlink()
        (self.h / "docs/a.md/x").unlink(); (self.h / "docs/a.md").rmdir(); self.ok(self.pull()); self.landed()

    def test_PR关了没合_saw只认状态_main上的还得pull(self):
        base, branch = self.branch(); self.prs[branch] = [("CLOSED", "")]; tip = self.others(base)
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "关了没合"); self.ok(self.saw(tip))
        self.stop(self.push("MEMORY.md"), "repo.py pull"); self.ok(self.pull()); self.landed()

    def test_分支没了_saw以后main上的还得pull(self):
        base, branch = self.branch(); self.bare("update-ref", "-d", f"refs/heads/{branch}"); self.prs[branch] = []; tip = self.others(base)
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "不在了"); self.ok(self.saw(tip))
        self.stop(self.push("MEMORY.md"), "repo.py pull"); self.ok(self.pull()); self.landed()

    def test_main被倒回又往前走_saw退到分叉点(self):
        base = self.settled(); self.commit("main", {"docs/gone.md": "撤掉的"}, on=base); self.ok(self.pull())
        self.bare("update-ref", "refs/heads/main", base); tip = self.others(base)
        self.stop(self.pull(), "倒回"); self.ok(self.saw(tip))
        self.assertEqual(subprocess.run(["git", "--git-dir", str(self.h / "data/repos/maxwell.git"), "rev-parse", "refs/sync/base"], capture_output=True, text=True).stdout.strip(), base)
        self.ok(self.pull()); self.assertEqual(self.read("docs/gone.md"), "撤掉的", "不替主人删"); (self.h / "docs/gone.md").unlink(); self.landed()

    def test_别人在我们分支上改的_saw要逐个点名才算用家里的(self):
        base, branch = self.branch(); theirs = self.commit(branch, {"SOUL.md": "评审直接改的", "skills/a/SKILL.md": "评审也改了这个"}, on=branch); self.OTHERS = {"docs/a.md": "别人写的"}; self.others(base); self.ok(self.pull())
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "别人的改动")
        self.put("SOUL.md", "评审直接改的"); self.stop(self.saw(theirs), "skills/a/SKILL.md", "--mine"); self.stop(self.saw(theirs, "SOUL.md"), "skills/a/SKILL.md")
        self.stop(self.push("MEMORY.md"), "别人的改动"); self.ok(self.saw(theirs, "skills/a/SKILL.md"))
        self.ok(self.push("MEMORY.md")); self.merge(branch); self.ok(self.pull())
        self.assertEqual((self.show("main", "docs/a.md"), self.show("main", "SOUL.md"), self.show("main", "skills/a/SKILL.md"), self.read("docs/a.md")), ("别人写的", "评审直接改的", "丙", "别人写的"))

    def update_branch(self, branch, **resolved):
        """网页上点 Update branch，或解完冲突：把 main 合进分支。resolved 是解冲突时写下的内容。"""
        main = self.head(); side = self.commit(branch, {f"{n}.md": body for n, body in resolved.items()}, on=branch) if resolved else self.head(branch)
        env = {**os.environ, **{f"GIT_{w}_{k}": v for w in ("AUTHOR", "COMMITTER") for k, v in (("NAME", "o"), ("EMAIL", "o@x.y"))}}
        git = lambda *a: subprocess.run(["git", "--git-dir", str(self.up), *a], capture_output=True, text=True, env=env).stdout.strip()
        tree_ = git("merge-tree", "--write-tree", "-X", "ours", side, main).split("\n")[0]
        merged = git("commit-tree", tree_, "-p", side, "-p", main, "-m", "update"); git("update-ref", f"refs/heads/{branch}", merged)
        return merged

    def test_main合进了PR分支_没拿回家不许接着推(self):
        base, branch = self.branch(); self.others(base); merged = self.update_branch(branch)
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "repo.py pull"); self.assertEqual(self.head(branch), merged)
        self.ok(self.pull()); self.landed()

    def test_网页上解过冲突_没拿回家不许接着推(self):
        base, branch = self.branch(); self.OTHERS = {**Kept.OTHERS, "SOUL.md": "别人改的"}; self.others(base); merged = self.update_branch(branch, SOUL="网页上合的")
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "repo.py pull"); self.assertEqual(self.head(branch), merged)
        self.stop(self.pull(), "SOUL.md"); self.put("SOUL.md", "网页上合的"); self.ok(self.pull("SOUL.md")); self.landed(mine=("SOUL.md",)); self.assertEqual(self.show("main", "SOUL.md"), "网页上合的")

    def test_pull断在一半_重跑拿完再推(self):
        base = self.settled(); self.others(base)
        real, count = os.replace, []
        def cut(a, b):
            count.append(b)
            if len(count) > 2: raise KeyboardInterrupt
            real(a, b)
        with unittest.mock.patch.object(repo.os, "replace", cut), self.assertRaises(KeyboardInterrupt): self.pull()
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "断在一半"); self.ok(self.pull()); self.landed()

    def test_网页上解冲突选了main那版_拿回家按两边都改过(self):
        base, branch = self.branch(); self.commit("main", {"SOUL.md": "丙"}, on=base); self.stop(self.pull(), "SOUL.md"); self.ok(self.pull("SOUL.md"))
        self.commit(branch, {"SOUL.md": "丙"}, on=branch); self.merge(branch)
        self.stop(self.pull(), "SOUL.md", "两边都改过"); self.assertEqual(self.read("SOUL.md"), "乙"); self.put("SOUL.md", "丙"); self.ok(self.pull())
        self.put("MEMORY.md", "又改"); self.ok(self.push("MEMORY.md")); new = next(b for b in self.branches() if b != branch); self.merge(new); self.assertEqual(self.show("main", "SOUL.md"), "丙")

    def test_家里跟着main改过了_基线拿不准也直接拿(self):
        base, branch = self.branch(); self.commit("main", {"SOUL.md": "丙"}, on=base); self.stop(self.pull(), "SOUL.md"); self.put("SOUL.md", "丙"); self.ok(self.pull())
        self.commit(branch, {"SOUL.md": "丙"}, on=branch); self.merge(branch); self.commit("main", {"SOUL.md": "最后定的"}, on=self.head())
        self.ok(self.pull()); self.assertEqual(self.read("SOUL.md"), "最后定的")

    def test_main上撤掉过合过的改动以后才合PR_拿回家要主人定(self):
        base, branch = self.branch(); self.commit("main", {"SOUL.md": "丙"}, on=base); self.stop(self.pull(), "SOUL.md"); self.put("SOUL.md", "乙丙合"); self.ok(self.pull("SOUL.md"))
        self.commit("main", {"SOUL.md": "甲"}, on=self.head()); self.merge(branch); self.stop(self.pull(), "SOUL.md", "两边都改过")
        self.put("SOUL.md", self.show("main", "SOUL.md")); self.ok(self.pull()); self.assertEqual(self.read("SOUL.md"), self.show("main", "SOUL.md"))

    def test_分支里合进过main_先pull才认得分支上的改动(self):
        base, branch = self.branch(); self.others(base); self.update_branch(branch); theirs = self.head(branch)
        self.stop(self.saw(theirs, "README.md"), "先跑 repo.py pull"); self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "repo.py pull")
        self.merge(branch); self.ok(self.pull()); self.assertEqual(self.read("README.md"), "别人改的说明"); self.landed()

    def test_main上有别人的改动_只让跑pull(self):
        base = self.settled(); self.others(base)
        self.put("MEMORY.md", "又改"); self.assertNotIn("repo.py saw", self.stop(self.push("MEMORY.md"), "main 往前走了", "repo.py pull"))
        self.ok(self.pull()); self.landed()

    def test_合过的内容不在main上了_saw认过另开分支(self):
        base, branch = self.branch(); self.merge(branch); self.bare("update-ref", "refs/heads/main", base); tip = self.others(base)
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "不在 main 上了"); self.ok(self.saw(tip))
        self.stop(self.push("MEMORY.md"), "repo.py pull"); self.ok(self.pull()); self.landed()

    def test_关过PR又开着一个_saw认过接着推(self):
        base, branch = self.branch(); self.prs[branch] = [("CLOSED", ""), ("OPEN", "")]; self.others(base)
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "关过"); self.ok(self.saw(self.head(branch))); self.ok(self.pull()); self.landed()

    def test_分支被倒回_saw认过接着推_别人那一版还要点名(self):
        base, branch = self.branch(); theirs = self.commit(branch, {"skills/a/SKILL.md": "评审改的"}, on=branch); self.ok(self.saw(theirs, "skills/a/SKILL.md")); self.ok(self.push()); self.others(base)
        self.bare("update-ref", f"refs/heads/{branch}", theirs)
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "倒回"); self.stop(self.saw(theirs), "skills/a/SKILL.md")
        self.OTHERS = {"docs/a.md": "别人写的", "README.md": "别人改的说明"}; self.ok(self.saw(theirs, "skills/a/SKILL.md")); self.ok(self.pull()); self.landed()

    def test_main撤掉过提交_开着的分支还带着_先关PR才认(self):
        base = self.settled(); bad = self.commit("main", {"docs/gone.md": "撤掉的"}, on=base); self.ok(self.pull())
        self.put("SOUL.md", "乙"); self.ok(self.push()); branch = self.mine(); self.open(branch)
        self.bare("update-ref", "refs/heads/main", base); (self.h / "docs/gone.md").unlink()
        self.stop(self.push(), "倒回"); self.stop(self.saw(base), "撤掉的提交"); self.stop(self.push(), "倒回")
        self.prs[branch] = [("CLOSED", "")]; self.stop(self.push(), "关了没合"); self.ok(self.saw(base)); self.ok(self.push())
        new = next(b for b in self.branches() if b != branch); self.assertNotIn(bad, self.bare("rev-list", new).split())
        self.merge(new); self.assertEqual((self.show("main", "SOUL.md"), "docs/gone.md" in self.names()), ("乙", False))


class KeptSquashed(Kept):
    SQUASH = True


class Slips(Sync):
    """推送前那几道关的缺口。"""
    def test_说明是空的就停_什么都不推(self):
        base = self.settled(); self.put("data/drafts/unnamed.md", "新的"); self.put("MEMORY.md", "改了")
        for why in ("", "  \n "):
            with self.assertRaisesRegex(SystemExit, "--why"): self.quiet(repo.push, why, [])
        self.assertEqual((self.head(), self.branches()), (base, []))

    def test_文件名带引号反斜杠制表符_改过照样要点名(self):
        odd = ['data/drafts/a"b.md', "data/drafts/c d's.md", "data/drafts/e（f）.md"]
        for n in odd: self.put(n, "原来的")
        self.settled()
        for n in odd: self.put(n, "改过")
        self.stop(self.push(), *[repo.public_check.safe(n) for n in odd]); self.ok(self.push("data/drafts"))

    def test_扣下名单里的在家里找不到_停下点名(self):
        self.put("data/reports/秘.md", "这一份扣下，内容够长一点。"); self.put("data/private-hold.json", json.dumps({"data/reports/秘.md": "不给看"})); base = self.settled()
        (self.h / "data/reports/秘.md").rename(self.h / "data/reports/r.md")
        out = self.stop(self.push("data"), "data/reports/秘.md"); self.assertNotIn("不给看", out); self.assertEqual((self.head(), self.branches()), (base, []))

    def test_内容跟见过的扣下文件一字不差_停下点名(self):
        self.put("data/reports/x/秘.md", "这一份扣下，内容够长一点。"); self.put("data/private-hold.json", json.dumps({"data/reports/x": "不给看"})); base = self.settled()
        self.put("data/reports/抄.md", "这一份扣下，内容够长一点。"); (self.h / "data/reports/x/秘.md").unlink(); (self.h / "data/reports/x").rmdir(); self.put("data/private-hold.json", "{}")
        out = self.stop(self.push("data"), "data/reports/抄.md"); self.assertNotIn("不给看", out)
        self.put("data/reports/抄.md", "改写过的另一份"); self.ok(self.push("data"))

    def test_main上公开过的内容_跟扣下的一样也不拦(self):
        self.put("data/reports/秘.md", "这一份后来才扣下。"); self.settled()
        self.put("data/private-hold.json", json.dumps({"data/reports/秘.md": "不给看"})); self.put("data/reports/抄.md", "这一份后来才扣下。"); self.ok(self.push("data"))

    def test_只改大小写的改名_拿回家不把文件删没(self):
        self.put("docs/skill.md", "内容"); base = self.settled()
        self.commit("main", {"docs/SKILL.md": "内容"}, drop=["docs/skill.md"], on=base); self.ok(self.pull())
        self.assertEqual((sorted(os.listdir(self.h / "docs")), self.read("docs/SKILL.md")), (["SKILL.md"], "内容"))
        self.commit("main", {"docs/Skill.md": "内容改了"}, drop=["docs/SKILL.md"], on=self.head()); self.ok(self.pull())
        self.assertEqual((sorted(os.listdir(self.h / "docs")), self.read("docs/Skill.md")), (["Skill.md"], "内容改了"))

    def test_只有空子目录占着的位置_先说占着(self):
        base = self.settled(); self.commit("main", {"docs/a.md": "x"}, on=base); (self.h / "docs/a.md/空/更空").mkdir(parents=True)
        out = self.stop(self.pull(), "docs/a.md"); (self.h / "docs/a.md/空/更空").rmdir(); (self.h / "docs/a.md/空").rmdir(); (self.h / "docs/a.md").rmdir(); self.ok(self.pull())

    def test_另一个会话正在跑_直接停(self):
        self.settled()
        with repo.locked():
            for f in (self.push, self.pull, lambda: self.saw(self.head())):
                with self.assertRaisesRegex(SystemExit, "另一个"): f()
        self.ok(self.pull())


class Published(Sync):
    """main 上已经公开的原样文件不再扫：扫出来也收不回，只会挡住所有推送。改一个字就照扫。"""
    def test_main上原样公开的不挡_改过就照扫(self):
        base = self.settled(); key = "sk-ant-" + "a1" * 20
        self.commit("main", {"docs/a.md": f"示例 {key}", "docs/b.md": "仅内" + "部"}, on=base); self.ok(self.pull())
        self.put("SOUL.md", "乙"); self.ok(self.push("SOUL.md"))
        self.put("docs/a.md", f"示例改过 {key}"); self.stop(self.push("docs"), "docs/a.md")
        self.put("docs/a.md", f"示例 {key}"); self.put("docs/c.md", f"示例 {key}"); self.stop(self.push("docs"), "docs/c.md")

    def test_书比对也一样_main上原样的只打出来_改过就拦(self):
        book = "".join(f"第{i}章讲第{i}个道理，硅谷公司怎么在浪潮里起落，每一次都有新的主角登场。" for i in range(40))
        self.put("corpus/langchao-zhidian-4e/source.txt", book); base = self.settled()
        quote = "\n".join(book[i * 200:i * 200 + 45] for i in range(3))
        self.commit("main", {f"docs/q{i:02}.md": quote for i in range(25)}, on=base); self.ok(self.pull())
        out = self.ok(self.push()); self.assertEqual(out.count("公开着的 docs/q"), 25, "一处都不能省")
        self.put("docs/q07.md", quote + "\n改过"); got = self.stop(self.push("docs"), "docs/q07.md"); self.assertNotIn("docs/q08.md", got.split("先别推：", 1)[1])


class Sneaky(Sync):
    """放行按命中来自哪份文件认，名字起得像公开着的旧文件也不行。词表的词命中时不打原字。"""
    KEY = "sk-ant-" + "a1" * 20

    def test_名字像公开文件的新文件_密钥和抄书照拦(self):
        book = "".join(f"第{i}章讲第{i}个道理，硅谷公司怎么在浪潮里起落，每一次都有新的主角登场。" for i in range(40))
        self.put("corpus/langchao-zhidian-4e/source.txt", book); base = self.settled()
        quote = "\n".join(book[i * 200:i * 200 + 45] for i in range(3))
        for odd in ("skills/a/SKILL.md  2.md", "skills/a/SKILL.md:2.md"):
            for body in (f"钥匙 {self.KEY}", quote):
                with self.subTest(odd=odd, body=body[:2]):
                    self.put(odd, body); out = self.stop(self.push("skills"), "先别推"); self.assertIn(odd, out.split("先别推：", 1)[1]); self.assertEqual((self.head(), self.branches()), (base, [])); (self.h / odd).unlink()

    def test_词表里的词只打位置和字数_不打原字(self):
        base = self.settled(); self.commit("main", {"docs/a.md": "老早公开的某公司"}, on=base); self.ok(self.pull())
        (pathlib.Path(HOME) / "data/private-terms.txt").write_text("某公司\n戊庚\n"); self.put("SOUL.md", "新写的某公司和戊庚")
        out = self.stop(self.push(), "SOUL.md:1  词表里的词  （3 个字符", "docs/a.md"); self.assertNotIn("某公司", out); self.assertNotIn("戊庚", out)


class Remote(Sync):
    """远端被倒回、PR 关掉、别人改过：停下来让主人看。我们推过又合进去的，不算别人改的。"""
    def test_main被倒回_停(self):
        base = self.settled(); self.commit("main", {"docs/a.md": "漏出去的"}, on=base); self.ok(self.pull()); self.bare("update-ref", "refs/heads/main", base)
        self.stop(self.push(), "倒回"); self.stop(self.pull(), "倒回"); self.assertEqual((self.head(), self.branches()), (base, []))
        self.assertEqual(self.read("docs/a.md"), "漏出去的", "不替主人删")
        self.quiet(repo.saw, base[:9]); self.assertIn("没有要拿回家", self.ok(self.pull()))

    def test_合过的PR分支没删_main被倒回_停(self):
        base, branch = self.branch(); self.merge(branch); self.bare("update-ref", "refs/heads/main", base)
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "不在 main 上了"); self.assertEqual(self.head(branch), self.bare("rev-parse", branch))
        self.quiet(repo.saw, base[:9]); self.ok(self.push("MEMORY.md")); self.assertEqual(len(self.branches()), 2)

    def test_开着PR的分支被倒回_停_看过才接着推(self):
        base, branch = self.branch(); first = self.head(branch); self.put("SOUL.md", "丙"); self.ok(self.push()); self.bare("update-ref", f"refs/heads/{branch}", first)
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "倒回"); self.assertEqual(self.head(branch), first)
        self.stop(self.saw(first), "SOUL.md", "--mine"); self.ok(self.saw(first, "SOUL.md")); self.ok(self.push("MEMORY.md")); self.assertNotEqual(self.head(branch), first)

    def test_PR关掉没合_停_看过了另开分支(self):
        base, branch = self.branch(); closed = self.head(branch); self.prs[branch] = [("CLOSED", "")]
        self.put("MEMORY.md", "又改"); self.assertNotIn("接着它推", self.stop(self.push("MEMORY.md"), "关了没合")); self.assertEqual((self.head(branch), len(self.branches())), (closed, 1))
        self.quiet(repo.saw, base[:9]); self.ok(self.push("MEMORY.md")); self.assertEqual(len(self.branches()), 2); self.assertEqual(self.head(branch), closed)

    def test_同一分支关过PR又开着一个_也停_看过一次就接着推(self):
        base, branch = self.branch(); self.prs[branch] = [("CLOSED", ""), ("OPEN", "")]; tip = self.head(branch)
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "关过"); self.assertEqual(self.head(branch), tip)
        self.quiet(repo.saw, tip[:9]); self.ok(self.push("MEMORY.md")); self.put("MEMORY.md", "再改"); self.ok(self.push("MEMORY.md"))
        self.assertEqual((len(self.branches()), self.show(branch, "MEMORY.md")), (1, "再改"))

    def test_PR关掉以后拿回家_照样停(self):
        base, branch = self.branch(); self.prs[branch] = [("CLOSED", "")]; self.commit("main", {"docs/a.md": "x"}, on=base)
        self.ok(self.pull()); self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "关了没合")

    def test_分支没了又没合_停(self):
        base, branch = self.branch(); self.bare("update-ref", "-d", f"refs/heads/{branch}"); self.prs[branch] = []
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "不在了"); self.assertEqual(self.branches(), [])
        self.quiet(repo.saw, base[:9]); self.ok(self.push("MEMORY.md")); self.assertEqual(len(self.branches()), 1)

    def test_合掉了_合并提交和压成一个都接着走_不算别人改的(self):
        for squash in (False, True):
            with self.subTest(squash=squash):
                self.setUp(); base, branch = self.branch(f"乙{squash}"); self.merge(branch, squash)
                self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "main 往前走了"); self.ok(self.pull()); self.ok(self.push("MEMORY.md")); new = [b for b in self.branches() if b != branch]; self.assertEqual(len(new), 1)
                self.assertEqual(self.bare("diff", "--name-only", "main", new[0]), "MEMORY.md")

    def test_合掉以后家里又改过_拿回家不算冲突(self):
        for squash in (False, True):
            with self.subTest(squash=squash):
                self.setUp(); base, branch = self.branch(f"乙{squash}"); self.merge(branch, squash); self.put("SOUL.md", "合了以后又改的")
                self.commit("main", {"docs/a.md": "x"}, on=self.head()); self.ok(self.pull()); self.assertEqual(self.read("SOUL.md"), "合了以后又改的")
                self.ok(self.push())

    def test_合进main又改回去_看得出来(self):
        for squash in (False, True):
            with self.subTest(squash=squash):
                self.setUp(); base, branch = self.branch(f"乙{squash}"); self.merge(branch, squash); self.commit("main", {"SOUL.md": "甲"}, on=self.head())
                self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "main 往前走了")
                self.ok(self.pull()); self.assertEqual(self.read("SOUL.md"), "甲")

    def test_别人在我们的分支上提交_停_看过才走(self):
        base, branch = self.branch(); theirs = self.commit(branch, {"SOUL.md": "评审直接改的"}, on=branch)
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "别人的改动", "SOUL.md", branch); self.assertEqual(self.head(branch), theirs)
        self.put("SOUL.md", "评审直接改的"); self.ok(self.saw(theirs)); self.ok(self.push("MEMORY.md")); self.assertEqual(self.show(branch, "MEMORY.md"), "又改")

    def test_拿回家以后接着推_分支里合进main_PR只剩自己的改动(self):
        base, branch = self.branch(); self.commit("main", {"docs/a.md": "精读", "data/private-notes.md": "别人放的"}, on=base); self.ok(self.pull())
        self.put("MEMORY.md", "又改"); self.ok(self.push("MEMORY.md")); tip = self.head(branch)
        self.assertEqual(len(self.bare("rev-list", "--parents", "-n", "1", tip).split()), 3, "两个父提交")
        self.assertEqual(sorted(self.bare("diff", "--name-only", f"main...{branch}").split()), ["MEMORY.md", "SOUL.md"])
        self.assertIn("data/private-notes.md", self.names(branch), "本机不管的原样留着")

    def test_拿回家以后分支跟main冲突_照家里的做合并提交_PR合得了(self):
        base, branch = self.branch(); self.commit("main", {"SOUL.md": "丙", "docs/a.md": "精读"}, on=base)
        self.stop(self.pull(), "SOUL.md")
        self.put("SOUL.md", "两边合起来的"); self.ok(self.pull("SOUL.md")); out = self.ok(self.push()); self.assertNotIn("docs/a.md", out.split("\n")[0])
        tip = self.head(branch); self.assertEqual(len(self.bare("rev-list", "--parents", "-n", "1", tip).split()), 3, "两个父提交")
        self.assertEqual((self.show(branch, "SOUL.md"), self.show(branch, "docs/a.md")), ("两边合起来的", "精读"))
        self.assertEqual(self.bare("diff", "--name-only", f"main...{branch}").split(), ["SOUL.md"])
        self.merge(branch)

    def test_冲突里data和MEMORY的新内容照样要点名(self):
        base, branch = self.branch(); self.put("MEMORY.md", "分支上的"); self.ok(self.push("MEMORY.md")); self.commit("main", {"MEMORY.md": "main上的"}, on=base)
        self.stop(self.pull(), "MEMORY.md")
        self.put("MEMORY.md", "合起来的"); self.ok(self.pull("MEMORY.md")); self.stop(self.push(), "MEMORY.md"); self.ok(self.push("MEMORY.md")); self.assertEqual(self.show(branch, "MEMORY.md"), "合起来的"); self.merge(branch)

    def test_冲突里家里删掉的_合并时一起删(self):
        self.put("data/reports/r.md", "原来的"); base, branch = self.branch(); self.put("data/reports/r.md", "分支上改的"); self.ok(self.push("data/reports")); self.commit("main", drop=["data/reports/r.md"], on=base)
        self.stop(self.pull(), "data/reports/r.md"); (self.h / "data/reports/r.md").unlink(); self.ok(self.pull())
        self.ok(self.push()); self.assertNotIn("data/reports/r.md", self.names(branch)); self.merge(branch)

    def test_老版本的同步记录接得上(self):
        """升级前的脚本只记了 refs/sync/last 和 scanned：推过的不当没拿过，没合的分支接着推，删掉的照样删掉。"""
        base, branch = self.branch(); self.prs[branch] = [("OPEN", "")]
        sync = self.h / "data/repos/maxwell.git"
        (sync / "sync.json").unlink()
        for name in ("base", "head", "main", "seen", "pulling"): subprocess.run(["git", "--git-dir", str(sync), "update-ref", "-d", f"refs/sync/{name}"], check=True)
        self.commit("main", {"docs/a.md": "精读"}, on=base); (self.h / "skills/a/SKILL.md").unlink(); self.put("skills/a/b.md", "新")
        self.stop(self.push("skills"), "main 往前走了"); self.ok(self.pull()); self.ok(self.push("skills")); names = self.names(branch)
        self.assertNotIn("skills/a/SKILL.md", names, "家里删了的"); self.assertNotIn("docs/a.md", self.bare("diff", "--name-only", "main", branch).split(), "main 上的原样")
        self.assertIn("skills/a/b.md", names)


class Names(Sync):
    """文件名逐个扫：打出来的是盖掉命中字的名字加指纹和 blob 号；main 上已经有的不挡，新名字能按整行放行。"""
    def test_main上已有的文件名撞上新加的项目名_只打出来不挡(self):
        self.put("docs/Wicker.md", "讲编东西"); self.ok(self.all()); self.addCleanup((pathlib.Path(HOME) / "data/private-notes.md").write_text, NOTE)
        (pathlib.Path(HOME) / "data/private-notes.md").write_text("- 公开词：Wicker（藤编）。\n")
        self.put("SOUL.md", "乙"); out = self.ok(self.push()); self.assertIn("公开着的 文件名 docs/＊ #", out); self.assertNotIn("Wicker", out)
        self.put("docs/Wicker.md", "改过"); self.ok(self.push())
        self.put("docs/Wicker-2.md", "新的"); why = self.stop(self.push("docs"), "文件名 docs/＊ #").split("先别推：")[1]; self.assertNotIn("Wicker", why); self.assertEqual(why.count("文件名 docs/＊"), 1)
        line = next(l for l in why.splitlines() if l.startswith("文件名 docs/＊ "))
        self.put("data/public-ok.txt", line + "\n"); self.ok(self.push("docs")); self.assertIn("docs/Wicker-2.md", self.names(self.mine()))

    def test_文件名里的词和密钥_停下的话里不带原字(self):
        self.settled(); token = "ghp_" + "a1b2" * 10
        for n, bad in (("docs/zorblat-tide-table/x.md", "zorblat"), ("docs/某公司.md", "某公司"), (f"docs/{token}.md", token), ("docs/Zorblat**Tide**Table.md", "Zorblat")):
            with self.subTest(n[:20]):
                self.put(n, "正文"); why = self.stop(self.push("docs"), "扫到不该公开的", "文件名 ").split("先别推：扫到", 1)[1].split("先别推：")[0].split("data、memory")[0]
                self.assertNotIn(bad, why); self.assertNotIn(bad.lower(), why.lower()); (self.h / n).unlink()


class Exits(Sync):
    """停下以后照打出来的出路走到合进 main，再核 main 上是什么：合并提交、压成一个提交各走一遍。"""

    def both(self, case):
        for squash in (False, True):
            with self.subTest(squash=squash): self.setUp(); case(squash)

    def land(self, squash, *named, old=()):
        """接着推一次、合进 main。old 是这以前就在、不算这次的分支。"""
        old = set(old or self.branches()); self.put("MEMORY.md", "收尾记的"); self.ok(self.push("MEMORY.md", *named))
        to = next((b for b in self.branches() if b not in old), None) or next(b for b in self.branches() if self.show(b, "MEMORY.md") == "收尾记的")
        self.merge(to, squash); self.assertEqual(self.show("main", "MEMORY.md"), "收尾记的"); return to

    def test_扫到和扣下过一字不差_改掉或拿走以后推上去的不带它(self):
        def case(squash):
            self.settled(); self.put("docs/n.md", "钥匙 " + KEY); self.stop(self.push("docs/n.md"), "扫到不该公开"); self.put("docs/n.md", "钥匙不写进来")
            self.land(squash, "docs/n.md"); self.assertEqual(self.show("main", "docs/n.md"), "钥匙不写进来"); self.ok(self.pull())
            self.put("data/reports/s.md", "这一份扣下的，写得够长一点。"); self.put("data/private-hold.json", '{"data/reports/s.md": "不给看"}'); self.put("docs/c.md", "这一份扣下的，写得够长一点。")
            self.stop(self.push("docs/c.md"), "一字不差", "docs/c.md"); (self.h / "docs/c.md").unlink()
            self.land(squash, old=self.branches()); self.assertEqual({"docs/c.md", "data/reports/s.md"} & self.names(), set())
        self.both(case)

    def test_清点名单_名单里找不到_没点名_反斜杠_照提示办完合进main(self):
        def case(squash):
            (self.h / LIST).unlink(missing_ok=True); self.put("data/drafts/a.md", "稿"); self.stop(self.push(), "清点名单"); self.releasable(); self.put("data/drafts/a.md", "稿改了"); self.stop(self.push(), "清点以后改过")
            self.releasable(); self.ok(self.push()); self.assertEqual(self.show("main", "data/drafts/a.md"), "稿改了")
            self.put("data/private-hold.json", '{"docs/no.md": "扣"}'); self.put("docs/b\\c.md", "x"); self.put("docs/new.md", "新")
            self.stop(self.push("docs"), "找不到", "拿不回来"); self.put("data/private-hold.json", "{}"); (self.h / "docs/b\\c.md").rename(self.h / "docs/bc.md")
            self.stop(self.push(), "--new"); self.land(squash, "docs/new.md", "docs/bc.md"); self.assertEqual((self.show("main", "docs/new.md"), self.show("main", "docs/bc.md")), ("新", "x"))
        self.both(case)

    def test_main上有写不进家里的东西_main改好以后拿回家接着推(self):
        def case(squash):
            base = self.settled()
            for files, modes, why in (({"docs/l": "x"}, {"docs/l": "120000"}, "软链"), ({"docs/A.md": "1", "docs/a.md": "2"}, {}, "撞名"), ({"docs/a.md": "y", "DOCS/b.md": "y"}, {}, "撞名"), ({".git/x": "1"}, {}, "不该有的路径")):
                if why == "不该有的路径":
                    index = self.d / "bad.index"; env = {**os.environ, "GIT_INDEX_FILE": str(index)}
                    git = lambda *a, **k: subprocess.run(["git", "--git-dir", str(self.up), *a], check=True, capture_output=True, text=True, env=env, **k).stdout.strip()
                    blob = git("hash-object", "-w", "--stdin", input="1"); inner = git("mktree", input=f"100644 blob {blob}\tx\n"); root = git("mktree", input=git("ls-tree", self.head()) + f"\n040000 tree {inner}\t..\n")
                    env.update(GIT_AUTHOR_NAME="o", GIT_AUTHOR_EMAIL="o@x.y", GIT_COMMITTER_NAME="o", GIT_COMMITTER_EMAIL="o@x.y"); git("update-ref", "refs/heads/main", git("commit-tree", root, "-p", self.head(), "-m", "bad"))
                else: self.commit("main", files, modes=modes, on=self.head())
                self.stop(self.pull(), "一个都没写", why)
                index = self.d / "fix.index"; env = {**os.environ, "GIT_INDEX_FILE": str(index), "GIT_AUTHOR_NAME": "o", "GIT_AUTHOR_EMAIL": "o@x.y", "GIT_COMMITTER_NAME": "o", "GIT_COMMITTER_EMAIL": "o@x.y"}
                git = lambda *a: subprocess.run(["git", "--git-dir", str(self.up), *a], check=True, capture_output=True, text=True, env=env).stdout.strip()
                git("read-tree", base); git("update-ref", "refs/heads/main", git("commit-tree", git("write-tree"), "-p", self.head(), "-m", "fix"))
                self.ok(self.pull())
            self.put("SOUL.md", "乙"); self.land(squash); self.assertEqual(self.show("main", "SOUL.md"), "乙")
        self.both(case)

    def long_way(self, squash):
        base = self.settled(); self.commit("main", {"docs/gone.md": "撤掉的"}, on=base); self.ok(self.pull()); self.bare("update-ref", "refs/heads/main", base)
        self.stop(self.pull(), "倒回"); self.stop(self.push(), "倒回"); self.ok(self.saw(base)); self.ok(self.pull()); (self.h / "docs/gone.md").unlink()
        self.stop(self.saw(self.head()), "没有要认的状态"); self.ok(self.pull())
        self.put("SOUL.md", "乙"); self.ok(self.push()); branch = self.mine(); self.open(branch); self.prs[branch] = [("CLOSED", "")]
        self.stop(self.push(), "关了没合"); self.ok(self.saw(base)); to = self.land(squash, old=[branch]); self.assertEqual((self.show("main", "SOUL.md"), "docs/gone.md" in self.names()), ("乙", False))
        self.ok(self.pull()); self.put("SOUL.md", "丙丙"); old = self.branches(); self.ok(self.push()); branch = next(b for b in self.branches() if b not in old); self.open(branch)
        self.bare("update-ref", f"refs/heads/{branch}", self.head()); self.stop(self.push(), "倒回或改写"); self.stop(self.saw(self.head()), "--mine"); self.ok(self.saw(self.head(), "SOUL.md"))
        self.prs[branch] = [("OPEN", "")]; to = self.land(squash, old=[b for b in self.branches() if b != branch]); self.assertEqual(self.show("main", "SOUL.md"), "丙丙"); self.ok(self.pull()); self.put("SOUL.md", "丁丁"); old = self.branches(); self.ok(self.push()); branch = next(b for b in self.branches() if b not in old)
        self.bare("update-ref", "-d", f"refs/heads/{branch}"); self.stop(self.push(), "不在了"); self.ok(self.saw(self.head())); self.land(squash, old=old); self.assertEqual(self.show("main", "SOUL.md"), "丁丁")

    def test_main倒回和PR关了_分支没了和倒回_saw认了接着推_合并提交(self):
        self.long_way(False)

    def test_main倒回和PR关了_分支没了和倒回_saw认了接着推_压成一个(self):
        self.long_way(True)


class Masked(Sync):
    """名字带着项目名的文件：停下和列清单的话里哪儿都不带原字。"""

    def test_名字命中的文件_整段输出哪儿都不带原字(self):
        note = pathlib.Path(HOME) / "data/private-notes.md"; self.addCleanup(note.write_text, NOTE)
        hide = lambda: note.write_text("- 公开词：Wicker（藤编）、Glim Kilns。\n")
        had = ("docs/Wicker-a.md", "data/drafts/Wicker-b.md")  # GitHub 上已经有的，照打：收不回，还要照着点名
        clean = lambda got: self.assertNotRegex(functools.reduce(lambda s, n: s.replace(n, ""), had, got[1]), "(?i)wicker|glim kilns") or got[1]
        new = {"docs/Wicker-notes.md": "第一行\nWicker 的一句话\n", "docs/Glim Kilns/pic.png": PNG, "data/drafts/Wicker-d.md": "稿"}
        hide(); [self.put(n, b) for n, b in new.items()]
        out = clean(self.all()); [self.assertIn(x, out) for x in ("docs/＊ #", "docs/＊/pic.png #", "没扫")]  # 第一次推
        self.put("data/drafts/Wicker-d.md", "清点以后改过"); self.assertIn("清点以后改过", clean(self.push("docs", "data", "memory", "MEMORY.md")))
        for n in new: (self.h / n).unlink()
        note.write_text(NOTE); self.put("docs/Wicker-a.md", "一"); self.put("data/drafts/Wicker-b.md", "二"); self.ok(self.all()); hide()  # GitHub 上先有了带这个名字的
        self.put("docs/Wicker-a.md", "改了"); self.put("data/drafts/Wicker-b.md", "也改了"); [self.put(n, b) for n, b in new.items()]
        out = clean(self.quiet(repo.look)); [self.assertIn(x, out) for x in ("改了、去掉了 2 个文件", "新文件 3 个", "也要用 --new 点名", *(f"  {n}  +1 -1" for n in had))]
        self.assertRegex(out, r"(?m)^  data/drafts/Wicker-b\.md$")  # 改过的清单里照打
        clean(self.push("docs", "data")); (self.h / "docs/Glim Kilns/pic.png").unlink()  # 图放不了行，先拿走，剩下的放行了才走得到没点名那一步
        out = clean(self.push()); self.put("data/public-ok.txt", "".join(l + "\n" for l in out.splitlines() if repo.OKABLE.search(l)))
        self.assertRegex(clean(self.push()), "要用 --new 点到名：.*data/drafts/Wicker-b.md"); (self.h / "data/public-ok.txt").unlink(); self.put("docs/Glim Kilns/pic.png", PNG)
        self.put("data/private-hold.json", '{"docs/Wicker-a.md": "x", "docs/Wicker-gone.md": "y"}'); out = clean(self.quiet(repo.look)); [self.assertIn(x, out) for x in ("这次会从仓库里去掉", "在家里找不到")]
        self.assertRegex(out, r"(?m)^  docs/Wicker-a\.md$")  # 会去掉的清单里照打
        self.put("data/private-hold.json", '{"docs/Wicker-a.md": "x"}'); self.put("docs/Wicker-copy.md", "改了")
        out = clean(self.push("docs", "data")); [self.assertIn(x, out) for x in ("一字不差", "也写进扣下名单")]
        self.assertRegex(out, r"(?m)  同 docs/Wicker-a\.md$")  # 扣下的那份 GitHub 上有，照打
        (self.h / "data/drafts/Wicker-b.md").unlink(); self.put("data/private-hold.json", '{"data/drafts/Wicker-b.md": "x"}')
        self.assertRegex(clean(self.quiet(repo.look)), "在家里找不到.*data/drafts/Wicker-b\\.md")
        self.put("data/drafts/Wicker-b.md", "也改了"); self.put("data/private-hold.json", '{"docs/Wicker-a.md": "x"}')  # 放回去，接着走

    def test_别的几种停下和清单_名字带项目名也打码(self):
        note = pathlib.Path(HOME) / "data/private-notes.md"; self.addCleanup(note.write_text, NOTE); note.write_text("- 公开词：Wicker（藤编）。\n")
        clean = lambda got: self.assertNotRegex(got[1], "(?i)wicker") or got[1]
        self.put(CORPUS, "x\n"); self.settled()
        def release(*named):  # 清单文件和文件名本身会被扫到：照打出来的行放行
            for _ in range(2):  # 文件名放行了才轮到内容那几行
                rows = [l.strip() for l in clean(self.push(*named)).splitlines() if repo.OKABLE.search(l)]
                with open(self.h / "data/public-ok.txt", "a") as f: f.write("".join(l + "\n" for l in rows))
        self.put("corpus/Wicker-book/doc.md", "书"); self.assertIn("没有主人点头", clean(self.quiet(repo.look))); (self.h / "corpus/Wicker-book/doc.md").unlink()
        self.put(CORPUS, "x\nWicker-long\n"); self.put("corpus/Wicker-long/meta.json", '{"chars": 500000}'); release("corpus"); self.assertIn("超过", clean(self.push("corpus"))); (self.h / "corpus/Wicker-long/meta.json").unlink(); (self.h / "data/public-ok.txt").unlink(); self.put(CORPUS, "x\n")
        self.put("docs/Wicker\\b.md", "x"); self.assertIn("拿不回来", clean(self.push("docs"))); (self.h / "docs/Wicker\\b.md").unlink()
        self.put("docs/Wicker\nc.md", "x")
        with self.assertRaisesRegex(SystemExit, "换行") as got: self.quiet(repo.look)
        self.assertNotIn("Wicker", str(got.exception)); (self.h / "docs/Wicker\nc.md").unlink()
        note.write_text(NOTE); self.put("docs/Wicker.md", "一"); self.ok(self.push("docs")); branch = self.mine(); self.open(branch); note.write_text("- 公开词：Wicker（藤编）。\n")
        self.commit("main", {"docs/Wicker.md": "别人写的"}, on=self.head()); self.ok(self.pull("docs/Wicker.md")); self.put("docs/Wicker.md", "合起来的"); out = self.quiet(repo.look)[1]; self.assertIn("分支跟 main 冲突 1 个，照家里的版本合：docs/Wicker.md", out, "GitHub 上已经有的名字照打")

    def test_读不了的文件_停_不带出名字(self):
        note = pathlib.Path(HOME) / "data/private-notes.md"; self.addCleanup(note.write_text, NOTE); note.write_text("- 公开词：Wicker（藤编）。\n")
        self.settled(); self.put("docs/Wicker.md", "x"); (self.h / "docs/Wicker.md").chmod(0); self.addCleanup((self.h / "docs/Wicker.md").chmod, 0o644)
        with self.assertRaisesRegex(SystemExit, "读不了.*docs/＊ #") as got: self.quiet(repo.look)
        self.assertNotIn("Wicker", str(got.exception))
        with self.assertRaisesRegex(SystemExit, "git hash-object 失败.*＊") as got: repo.git("hash-object", str(self.h / "docs/Wicker-gone.md"))  # git 自己的报错带着名字
        self.assertNotIn("Wicker", str(got.exception))
        note.write_text("- 公开词：Glim Kilns。\n")
        for n in range(120, 185):  # 报错只留最后 400 字：路径长一截短一截地试，切口扫过整个名字，先截后打码认不出半个
            with self.assertRaises(SystemExit) as got: repo.git("hash-object", str(self.h / "docs/Glim Kilns" / ("a" * 200) / f"{'b' * n}.md"))
            self.assertNotRegex(str(got.exception), "(?i)glim|kilns", n)


class Again(Sync):
    """别人撤掉的东西不能被推回去；推之前 main 要先拿回家。每一种都照打出来的提示做完。"""
    def test_合掉A_B开着_撤销A再关B_照提示做完A不回来(self):
        base, a = self.branch(); self.merge(a)
        self.put("MEMORY.md", "B 的改动"); self.stop(self.push("MEMORY.md"), "repo.py pull"); self.ok(self.pull()); self.ok(self.push("MEMORY.md"))
        b = next(x for x in self.branches() if x != a); self.open(b)
        self.commit("main", {"SOUL.md": "甲"}, on=self.head()); self.prs[b] = [("CLOSED", "")]
        self.stop(self.push(), "关了没合"); self.ok(self.saw(self.head()))
        self.stop(self.push(), "repo.py pull"); self.ok(self.pull()); self.assertEqual(self.read("SOUL.md"), "甲")
        self.ok(self.push("MEMORY.md")); new = next(x for x in self.branches() if x not in (a, b)); self.merge(new); self.assertEqual(self.show("main", "SOUL.md"), "甲")

    def test_分支上撤回_停下以后照提示合进main再拿_撤掉的不回来(self):
        """三种撤法、两种合法；停下打的两条出路（合进 main 后 pull、saw 点名）第一条走到底，第二条在别处走。"""
        cases = (("改回原版", {"SOUL.md": "甲"}, [], "SOUL.md", "甲"), ("改回上一版", {"SOUL.md": "乙"}, [], "SOUL.md", "乙"), ("删掉新加的", {}, ["docs/leak.md"], "docs/leak.md", None))
        for (label, files, drop, name, want), squash in zip([cases[0], *cases], (False, True, False, True)):
                with self.subTest(label, squash=squash):
                    self.setUp(); base, branch = self.branch(); self.put("SOUL.md", "丙"); self.put("docs/leak.md", "新加的"); self.ok(self.push("docs/leak.md"))
                    tip = self.commit(branch, files, drop=drop, on=branch); self.put("MEMORY.md", "又改")
                    self.stop(self.push("MEMORY.md"), "别人的改动", name, "合进 main 以后跑 repo.py pull"); self.stop(self.saw(tip), name, "--mine"); self.assertEqual(self.head(branch), tip)
                    self.merge(branch, squash); self.ok(self.pull())
                    self.assertEqual((self.h / name).exists() and self.read(name), want or False); self.assertEqual(self.read("MEMORY.md"), "又改")
                    self.ok(self.push("MEMORY.md")); new = next(b for b in self.branches() if b != branch); self.merge(new, squash)
                    self.assertEqual(self.show("main", name) if name in self.names() else None, want); self.assertEqual(self.show("main", "MEMORY.md"), "又改")

    def test_分支上撤回_saw点名用家里的_合进main是家里的(self):
        for squash in (False, True):
            with self.subTest(squash=squash):
                self.setUp(); base, branch = self.branch(); tip = self.commit(branch, {"SOUL.md": "甲"}, on=branch)
                self.ok(self.saw(tip, "SOUL.md")); self.ok(self.push()); self.merge(branch, squash); self.assertEqual(self.show("main", "SOUL.md"), "乙")
                self.ok(self.pull()); self.assertEqual(self.read("SOUL.md"), "乙")

    def test_PR合了以后saw认别的_合掉的分支还记得(self):
        """合了以后 main 又被倒回过、重做过（合掉的提交还在历史里）：saw 认倒回这件事时不能把分支忘了，pull 定基线要用。"""
        base = self.settled(); old = self.commit("main", {"docs/gone.md": "撤掉的"}, on=base); self.ok(self.pull())
        self.put("SOUL.md", "乙"); self.ok(self.push()); branch = self.mine(); self.open(branch); self.commit(branch, {"SOUL.md": "甲"}, on=branch)
        self.bare("update-ref", "refs/heads/main", base); self.merge(branch, True)
        self.stop(self.pull(), "倒回"); self.ok(self.saw(self.head())); self.ok(self.pull()); self.assertEqual(self.read("SOUL.md"), "甲")

    def test_自己撤回过的那版_别人写回main_拿得回来(self):
        for label, name, first, then, squash in (("改过又改回", "skills/a/SKILL.md", "草稿版", "丙", False), ("加了又删", "docs/x.md", "新文件", None, True)):
                with self.subTest(label, squash=squash):
                    self.setUp(); self.settled(); self.put(name, first); self.ok(self.push(*([name] if then is None else []))); branch = self.mine(); self.open(branch)
                    (self.h / name).unlink() if then is None else self.put(name, then); self.put("SOUL.md", "乙"); self.ok(self.push()); self.merge(branch, squash)
                    if then is not None: self.ok(self.pull())  # 加了又删的那种，别人赶在主人 pull 之前写回
                    self.commit("main", {name: first}, on=self.head()); self.ok(self.pull()); self.assertEqual(self.read(name), first)
                    self.put("MEMORY.md", "又改"); self.ok(self.push("MEMORY.md")); new = next(b for b in self.branches() if b != branch); self.merge(new, squash); self.assertEqual(self.show("main", name), first)

    def test_合掉又撤销掉_家里那版不当别人没看过(self):
        for squash in (True,):
            with self.subTest(squash=squash):
                self.setUp(); base, branch = self.branch(); self.merge(branch, squash); self.commit("main", {"SOUL.md": "甲"}, on=self.head())
                self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "repo.py pull"); self.ok(self.pull()); self.assertEqual(self.read("SOUL.md"), "甲")
                self.ok(self.push("MEMORY.md")); new = next(b for b in self.branches() if b != branch); self.merge(new, squash); self.assertEqual(self.show("main", "SOUL.md"), "甲")

    def test_拿回家之前认了叠在上面的分支_推过的那条照样认得(self):
        base, branch = self.branch("第一笔"); self.commit("rules/b", {"docs/b.md": "别人的"}, on=branch); self.open("rules/b")
        self.merge(branch, True); self.ok(self.saw(self.head("rules/b")))
        self.commit("main", {"SOUL.md": "甲"}, on=self.head()); self.ok(self.pull()); self.assertEqual(self.read("SOUL.md"), "甲")  # main 撤掉的拿得回来，不照家里的再推上去

    def test_分支改写过才合掉_推过的拿不准_要主人定(self):
        for squash in (False, True):
            with self.subTest(squash=squash):
                self.setUp(); base, branch = self.branch(); self.put("skills/a/SKILL.md", "第二次推"); self.ok(self.push())
                self.bare("update-ref", f"refs/heads/{branch}", self.bare("rev-parse", f"{branch}^")); self.commit(branch, {"SOUL.md": "甲"}, on=branch); self.merge(branch, squash)
                self.stop(self.pull(), "skills/a/SKILL.md", "两边都改过"); self.assertEqual(self.read("skills/a/SKILL.md"), "第二次推")
                self.ok(self.pull("skills/a/SKILL.md")); self.assertEqual(self.read("SOUL.md"), "甲"); self.ok(self.push()); new = next(b for b in self.branches() if b != branch); self.merge(new, squash)
                self.assertEqual((self.show("main", "SOUL.md"), self.show("main", "skills/a/SKILL.md")), ("甲", "第二次推"))

    def test_分支上撤回又合了_main写回撤回的那版_不悄悄压掉(self):
        for squash, keep in ((False, "甲"), (True, "草稿")):
            with self.subTest(squash=squash, keep=keep):
                self.setUp(); base, branch = self.branch("草稿"); self.commit(branch, {"SOUL.md": "甲"}, on=branch); self.put("SOUL.md", "甲")
                self.merge(branch, squash); self.commit("main", {"SOUL.md": "草稿"}, on=self.head())
                self.stop(self.pull(), "SOUL.md", "两边都改过"); self.assertEqual(self.read("SOUL.md"), "甲")
                if keep == "草稿": self.put("SOUL.md", keep)
                self.ok(self.pull(*["SOUL.md"] * (keep == "甲"))); self.ok(self.push())
                for b in [b for b in self.branches() if b != branch]: self.merge(b, squash)
                self.assertEqual(self.show("main", "SOUL.md"), keep)

    def test_推了还没合的新文件家里删掉_中间pull过_合进去不写回来(self):
        for squash in (False, True):
            with self.subTest(squash=squash):
                self.setUp(); self.settled(); self.put("docs/new.md", "新"); self.ok(self.push("docs/new.md")); branch = self.mine(); self.open(branch)
                (self.h / "docs/new.md").unlink(); self.commit("main", {"docs/o.md": "别的"}, on=self.head()); self.ok(self.pull())
                self.merge(branch, squash); self.ok(self.pull()); self.assertFalse((self.h / "docs/new.md").exists())
                self.ok(self.push()); self.merge(next(b for b in self.branches() if b != branch), squash); self.assertNotIn("docs/new.md", self.names())

    def test_分支上别人删了_家里只改了大小写_saw要点名(self):
        for keep in (True, False):
            with self.subTest(keep=keep):
                self.setUp(); self.settled(); self.put("docs/Note.md", "新"); self.ok(self.push("docs/Note.md")); branch = self.mine(); self.open(branch)
                self.commit(branch, drop=["docs/Note.md"], on=branch); os.rename(self.h / "docs/Note.md", self.h / "docs/note.md")
                self.stop(self.push("docs/note.md"), "别人的改动", "docs/Note.md"); tip = self.head(branch)
                if keep:
                    self.stop(self.saw(tip), "docs/Note.md", "--mine"); self.ok(self.saw(tip, "docs/Note.md"))
                else:
                    (self.h / "docs/note.md").unlink(); self.ok(self.saw(tip))
                self.ok(self.push("docs/note.md")); self.merge(branch); self.assertEqual({n for n in self.names() if n.lower() == "docs/note.md"}, {"docs/note.md"} if keep else set())

    def forgot(self, cases):
        how_merge = {"关": None, "分支没了": None, "倒回": False}
        for how, deed, keep in cases:
            with self.subTest(how=how, deed=deed):
                self.setUp(); base = self.settled(); name = "docs/leak.md" if deed == "删" else "SOUL.md"
                self.put(name, "我们的"); self.ok(self.push(*[name] * (deed == "删"))); branch = self.mine(); self.open(branch)
                self.commit(branch, {} if deed == "删" else {name: "别人写的"}, drop=[name] if deed == "删" else [], on=branch); tip = self.head(branch)
                if how == "倒回": self.merge(branch, how_merge[how]); self.bare("update-ref", "refs/heads/main", base)
                elif how == "关": self.prs[branch] = [("CLOSED", "")]
                else: self.bare("update-ref", "refs/pull/1/head", tip); self.bare("update-ref", "-d", f"refs/heads/{branch}"); self.prs[branch] = [("CLOSED", "", tip)]
                self.stop(self.push(), name); self.stop(self.saw(base), name, "--mine"); self.stop(self.push(), name)
                if keep == "家里": self.ok(self.saw(base, name))
                else:
                    if deed == "删": (self.h / name).unlink()
                    else: self.put(name, "别人写的")
                    self.ok(self.saw(base))
                old = self.branches(); self.put("MEMORY.md", "收尾记的"); self.ok(self.push("MEMORY.md", *[name] * (deed == "删" and keep == "家里")))
                new_branch = next((b for b in self.branches() if b not in old), None) or next(b for b in self.branches() if self.show(b, "MEMORY.md") == "收尾记的")
                before = self.head()
                for squash in (False, True):
                    self.bare("update-ref", "refs/heads/main", before); self.merge(new_branch, squash); self.assertEqual(self.show("main", "MEMORY.md"), "收尾记的")
                    if deed == "删": self.assertEqual(name in self.names(), keep == "家里")
                    else: self.assertEqual(self.show("main", name), "我们的" if keep == "家里" else "别人写的")

    def test_saw忘掉分支之前_关了和倒回_别人在分支上改过删过的先点名(self):
        self.forgot((("关", "改", "家里"), ("关", "删", "别人"), ("倒回", "改", "别人")))

    def test_saw忘掉分支之前_倒回和分支没了_别人在分支上改过删过的先点名(self):
        self.forgot((("倒回", "删", "家里"), ("分支没了", "改", "家里"), ("分支没了", "删", "别人")))

    def test_合并时的头本机取不到_停下不猜(self):
        base, branch = self.branch(); self.merge(branch, True); state, done, _ = self.prs[branch][0]; self.prs[branch] = [(state, done, "f" * 40)]
        with self.assertRaisesRegex(SystemExit, "取不到"): self.pull()

    def test_扣下期间main上改过的_拿掉以后要先pull_按两边都改过(self):
        self.put("docs/x.md", "原来的"); self.settled()
        self.put("data/private-hold.json", '{"docs/x.md": "先扣着"}'); self.commit("main", {"docs/x.md": "别人改的"}, on=self.head()); self.ok(self.pull()); self.assertEqual(self.read("docs/x.md"), "原来的")
        self.put("data/private-hold.json", "{}")
        self.stop(self.push(), "本机没拿过", "docs/x.md", "repo.py pull"); self.stop(self.pull(), "docs/x.md", "两边都改过")
        self.ok(self.pull("docs/x.md")); self.put("docs/x.md", "合起来的"); self.ok(self.push("docs/x.md")); tip = self.head(self.mine())
        for squash in (False, True):
            with self.subTest(squash=squash):
                self.bare("update-ref", "refs/heads/main", self.bare("merge-base", "main", tip)); self.merge(self.mine(), squash); self.assertEqual(self.show("main", "docs/x.md"), "合起来的")

    def test_拿不回来的文件名_推之前就停下点名(self):
        self.settled()
        for n in ("data/drafts/c\\d.md", "data/drafts/e\tf.md", "data/drafts/g\x01.md"):
            self.put(n, "内容"); self.stop(self.push("data"), "拿不回来", repo.public_check.safe(n)); (self.h / n).unlink()
        self.assertEqual(self.branches(), [])

    def test_自己的PR合掉以后连推两次_只要求pull一次(self):
        for squash in (False, True):
            with self.subTest(squash=squash):
                self.setUp(); base, branch = self.branch(f"乙{squash}"); self.put("SOUL.md", f"丙{squash}"); self.ok(self.push()); self.merge(branch, squash)
                self.put("SOUL.md", "合了以后改的"); self.stop(self.push(), "repo.py pull"); self.assertNotIn("两边都改过", self.ok(self.pull()))
                self.ok(self.push()); new = next(x for x in self.branches() if x != branch); self.open(new)
                self.put("SOUL.md", "再改"); self.ok(self.push()); self.assertEqual(self.show(new, "SOUL.md"), "再改")

    def test_只改大小写_家里没推的改动哪一步断了都还在(self):
        def boom(*a, **k): raise KeyboardInterrupt
        def later(real):
            seen = []
            def go(*a):
                if seen: raise KeyboardInterrupt
                seen.append(1); real(*a)
            return go
        for label, obj, name, fake in (("一层都没改", repo.os, "rename", lambda r: boom), ("改了目录没改文件", repo.os, "rename", later), ("写的时候", repo, "write", lambda r: boom), ("比对的时候", repo, "exact", lambda r: boom)):
            with self.subTest(label):
                self.setUp(); self.put("docs/Dir/skill.md", "内容"); base = self.settled()
                self.put("docs/Dir/skill.md", "家里没推的"); self.commit("main", {"docs/DIR/SKILL.md": "内容", "docs/new.md": "新的"}, drop=["docs/Dir/skill.md"], on=base)
                with unittest.mock.patch.object(obj, name, fake(getattr(obj, name))), self.assertRaises(KeyboardInterrupt): self.pull()
                self.assertEqual(self.read("docs/DIR/SKILL.md"), "家里没推的")
                self.ok(self.pull()); self.assertEqual((sorted(os.listdir(self.h / "docs")), os.listdir(self.h / "docs/DIR"), self.read("docs/DIR/SKILL.md")), (["DIR", "new.md"], ["SKILL.md"], "家里没推的"))

    def test_只改大小写又两边都改过_点了名走得完(self):
        self.put("docs/skill.md", "内容"); base = self.settled()
        self.put("docs/skill.md", "家里改的"); self.commit("main", {"docs/SKILL.md": "main改的"}, drop=["docs/skill.md"], on=base)
        self.stop(self.pull(), "docs/SKILL.md", "两边都改过")
        with unittest.mock.patch.object(repo, "write", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt): self.pull("docs/SKILL.md")
        self.ok(self.pull("docs/SKILL.md")); self.assertEqual((os.listdir(self.h / "docs"), self.read("docs/SKILL.md")), (["SKILL.md"], "家里改的"))

    def test_没有要认的状态_saw什么都不记(self):
        base = self.settled(); tip = self.commit("main", {"docs/a.md": "x"}, on=base)
        sync = self.h / "data/repos/maxwell.git"; before = (sync / "sync.json").read_text()
        self.stop(self.saw(tip), "没有要认的状态", "repo.py pull"); self.assertEqual((sync / "sync.json").read_text(), before)
        self.ok(self.pull()); self.put("SOUL.md", "乙"); self.ok(self.push()); self.open(self.mine()); self.stop(self.saw(self.head(self.mine())), "没有要认的状态")

    def test_自己的PR合掉分支也删了_saw没有要认的(self):
        base, branch = self.branch(); self.merge(branch, True); self.bare("update-ref", "-d", f"refs/heads/{branch}")
        self.stop(self.saw(self.head()), "没有要认的状态", "repo.py pull"); self.ok(self.pull())

    def test_分支没合进main_look和pull都说出来(self):
        look = lambda: self.quiet(lambda: int(repo.alone(repo.look)().bad))
        base, branch = self.branch()
        out = self.ok(look()); self.assertIn(f"分支 {branch} 还没合进 main", out); self.assertNotIn("还没开 PR", out); self.assertNotIn("跟 main 一样", out)
        self.assertIn(f"没合进 main 的分支：{branch}", self.ok(self.pull()))
        self.prs[branch] = []; self.assertIn("还没开 PR", self.ok(look()))
        self.prs[branch] = [("CLOSED", "")]; out = look()[1]; self.assertIn("没有要推的", out); self.assertIn("关了没合", out); self.assertNotIn("还没开 PR", out); self.assertNotIn(branch, self.ok(self.pull()))
        self.prs[branch] = [("OPEN", "")]; self.commit("main", {"README.md": "别人改的"}, on=self.head()); out = self.ok(self.pull()); self.assertIn("写了 1 个", out); self.assertIn(f"没合进 main 的分支：{branch}", out)
        for squash in (False, True):
            with self.subTest(squash=squash):
                self.setUp(); base, branch = self.branch(); self.merge(branch, squash); self.assertNotIn(branch, self.ok(self.pull())); self.assertIn("跟 main 一样，没有要推的", self.ok(look()))

    def test_扣下过的内容记在本机名单里_重建同步仓库还认得(self):
        self.put("data/reports/秘.md", "这一份扣下的第一版，够长一点。"); self.put("data/private-hold.json", json.dumps({"data/reports/秘.md": "不给看"})); self.settled()
        self.put("data/reports/秘.md", "改成第二版了。"); self.ok(self.push("data"))
        shutil.rmtree(self.h / "data/repos/maxwell.git"); self.ok(self.pull())
        self.put("data/reports/抄.md", "这一份扣下的第一版，够长一点。"); self.stop(self.push("data"), "一字不差", "data/reports/抄.md")

    def test_老位置的扣下记录搬过来_合并不丢(self):
        self.settled(); old = self.h / "data/repos/maxwell.git/held.json"
        old.write_text(json.dumps([["data/old.md", "a" * 40]])); self.put("data/private-held.json", json.dumps([["data/new.md", "b" * 40]]))
        self.push()
        self.assertEqual({tuple(x) for x in json.loads(self.read("data/private-held.json"))}, {("data/old.md", "a" * 40), ("data/new.md", "b" * 40)}); self.assertFalse(old.exists())


if __name__ == "__main__":
    unittest.main()
