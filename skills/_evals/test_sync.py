"""家目录和公开仓库来回同步：推哪些、扫什么、拿回家、远端被动过。python3 -I test_sync.py。本地裸仓库当 GitHub，PR 是假的，不碰真的仓库。"""
import contextlib, hashlib, importlib.util, io, json, os, pathlib, subprocess, sys, tempfile, unittest, unittest.mock

HOME = tempfile.mkdtemp(prefix="maxwell-sync-")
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
PNG = b"\x89PNG\r\n\x1a\n" + bytes(range(256))
LIST = "data/drafts/maxwell/data-releasable.tsv"  # 清点名单：blob 号<Tab>路径
CORPUS = "skills/internalization/public-corpus.txt"  # 主人点过头、能公开全文的语料目录


def run(cwd, *args):
    return subprocess.run(args, cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


class Sync(unittest.TestCase):
    def setUp(self):
        self.d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); self.up, self.h = self.d / "up.git", self.d / "home"
        run(self.d, "git", "init", "-q", "--bare", "-b", "main", str(self.up))
        (pathlib.Path(HOME) / "data").mkdir(exist_ok=True); (pathlib.Path(HOME) / "data/private-terms.txt").write_text("某公司\n")
        self.prs = {}
        for obj, name, value in ((home, "HOME", self.h), (home, "SNAPS", self.h / "data/archive/snapshots"), (repo, "URL", str(self.up)),
                                 (repo, "open_pr", lambda: next((b for b, p in self.prs.items() if any(s == "OPEN" for s, _ in p)), None)),
                                 (repo, "states", lambda b: list(self.prs.get(b, [])))):
            patch = unittest.mock.patch.object(obj, name, value, create=True); patch.start(); self.addCleanup(patch.stop)
        ignore = (SKILLS.parent / ".gitignore").read_text()
        self.base = {".gitignore": ignore, "LICENSE": "MIT", "README.md": "说明", "SOUL.md": "甲", "MEMORY.md": "记一笔", "skills/a/SKILL.md": "丙", ".claude/agents/r.md": "丁",
                     "data/brand/icon-7c.svg": "<svg/>", "corpus/x/doc.md": "x", CORPUS: "x\n", "data/brief/config/horizon.json": "{}"}
        for name, body in {**self.base, "data/private-hold.json": "{}"}.items(): self.put(name, body)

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

    def releasable(self, *names):
        """写清点名单：这些文件现在的 blob 号。不给名字就列家里 data、memory、MEMORY.md 现有的全部。"""
        names = names or [p.relative_to(self.h).as_posix() for top in ("data", "memory", "MEMORY.md") for p in [self.h / top, *(self.h / top).rglob("*")] if p.is_file() and not p.is_symlink()]
        self.put(LIST, "".join(f"{hashlib.sha1(b'blob %d' % len(b) + bytes(1) + b).hexdigest()}\t{n}\n" for n in names for b in [(self.h / n).read_bytes()]))

    def all(self):
        """整批点名推：清点名单先按现在的样子写好。"""
        self.releasable()
        return self.push("data", "memory", "MEMORY.md", "docs", "apps", "skills", "corpus", ".claude", "README.md", "SOUL.md", "LICENSE", ".gitignore")

    def pull(self):
        return self.quiet(repo.pull)

    def ok(self, got):
        self.assertEqual(got[0], 0, got[1]); return got[1]

    def stop(self, got, *says):
        self.assertEqual(got[0], 1, got[1])
        for s in says: self.assertIn(s, got[1])
        return got[1]

    # ---------- GitHub ----------
    def seed(self, files):
        """仓库里原来就有的：直接在 GitHub 那头做出 main。"""
        index = self.d / "seed.index"; env = {**os.environ, "GIT_INDEX_FILE": str(index), "GIT_AUTHOR_NAME": "o", "GIT_AUTHOR_EMAIL": "o@x.y", "GIT_COMMITTER_NAME": "o", "GIT_COMMITTER_EMAIL": "o@x.y"}
        git = lambda *a, **k: subprocess.run(["git", "--git-dir", str(self.up), *a], check=True, capture_output=True, text=True, env=env, **k).stdout.strip()
        for name, body in files.items(): git("update-index", "--add", "--cacheinfo", f"100644,{git('hash-object', '-w', '--stdin', input=body)},{name}")
        git("update-ref", "refs/heads/main", git("commit-tree", git("write-tree"), "-m", "x")); index.unlink()

    def bare(self, *a):
        return run(self.d, "git", "--git-dir", str(self.up), *a)

    def head(self, branch="main"):
        return self.bare("rev-parse", branch)

    def branches(self):
        return [b for b in self.bare("for-each-ref", "--format=%(refname:lstrip=2)", "refs/heads").split() if b.startswith("rules/")]

    def names(self, rev="main"):
        return set(self.bare("-c", "core.quotePath=false", "ls-tree", "-r", "--name-only", rev).splitlines())

    def show(self, rev, name):
        return self.bare("cat-file", "-p", f"{rev}:{name}")

    def commit(self, branch, files={}, drop=(), modes={}, on="main"):
        """在 GitHub 那一头提交：branch 上没有就从 on 起。modes 给软链一类的特殊模式。"""
        index = self.d / "gh.index"; env = {**os.environ, "GIT_INDEX_FILE": str(index), "GIT_AUTHOR_NAME": "o", "GIT_AUTHOR_EMAIL": "o@x.y", "GIT_COMMITTER_NAME": "o", "GIT_COMMITTER_EMAIL": "o@x.y"}
        git = lambda *a, **k: subprocess.run(["git", "--git-dir", str(self.up), *a], check=True, capture_output=True, text=True, env=env, **k).stdout.strip()
        start = branch if self.bare("for-each-ref", f"refs/heads/{branch}") else on
        git("read-tree", start)
        if drop: git("update-index", "--index-info", input="".join(f"0 {'0' * 40}\t{name}\n" for name in drop))
        for name, body in files.items():
            blob = git("hash-object", "-w", "--stdin", input=body)
            git("update-index", "--add", "--cacheinfo", f"{modes.get(name, '100644')},{blob},{name}")
        done = git("commit-tree", git("write-tree"), "-p", start, "-m", "x")
        git("update-ref", f"refs/heads/{branch}", done); index.unlink()
        return done

    def mine(self):
        """推上去的那条还没合的分支。"""
        got = self.branches(); self.assertEqual(len(got), 1, got); return got[0]

    def open(self, branch):
        self.prs[branch] = [("OPEN", "")]

    def merge(self, branch, squash=False):
        """在 GitHub 上合一个 PR。"""
        env = {**os.environ, "GIT_AUTHOR_NAME": "o", "GIT_AUTHOR_EMAIL": "o@x.y", "GIT_COMMITTER_NAME": "o", "GIT_COMMITTER_EMAIL": "o@x.y"}
        git = lambda *a: subprocess.run(["git", "--git-dir", str(self.up), *a], check=True, capture_output=True, text=True, env=env).stdout.strip()
        tree = git("merge-tree", "--write-tree", "main", branch).split("\n")[0]
        parents = ["-p", "main"] + ([] if squash else ["-p", branch])
        done = git("commit-tree", tree, *parents, "-m", "merge")
        git("update-ref", "refs/heads/main", done); self.prs[branch] = [("MERGED", done)]
        return done

    def settled(self):
        """第一次推进空仓库，再推一次进分支开 PR 并合掉，家里和仓库是一样的。"""
        self.ok(self.all())
        return self.head()


class Push(Sync):
    """除了排除的都推。"""
    IN = ["MEMORY.md", "memory/t.md", "data/ledger/a.md", "data/drafts/x/y.md", "data/reports/r.md", "docs/.agents/x.md", "docs/research/.agents/y.md", "data/ledger/other.json", "data/brief/briefs/b.md", "data/brief/config/x.json", "data/brief/state/seen.json", "data/brief/runs/daily/d.md", "data/evals/tasks/t.md", "data/videos/README.md", "data/videos/source/s.md",
          "data/archive/2026.txt", "data/archive/legacy/l.md", "data/wiki/wiki.json", "data/checks/c/run.sh", "data/public-ok.md", "data/privately.md",
          "skills/_evals/queries.jsonl", "skills/_evals/questions.jsonl", "skills/_evals/triggers.jsonl"]
    OUT = ["data/private-notes.md", "data/private-x/y.md", "data/public-ok.txt", "data/evals/cases/c.md", "data/settings-must.json", "data/index/i.json", "data/repos/r/x.md", "data/videos/finished/v.md", "data/videos/takes/t.md",
           "data/brief/sandbox/s/x.md", "memory/journal/2026-12-27.md", "data/ledger/patrol.json", "data/ledger/patrol-2.json", "data/drafts/maxwell/data-releasable.tsv", "data/archive/plan/p.md", "data/archive/backup-2026/x.md", "data/archive/snapshots/s.tar.gz", "data/drafts/a.zip", "data/drafts/a.tar.gz", "data/drafts/a.7z", "data/ledger/l.jsonl", "skills/a/other.jsonl",
           ".claude/settings.json", ".claude/settings.local.json", "data/checks/.claude/settings.json", ".agents/s.md", "data/checks/.agents/s.md", "data/x/.agents/x.md", "apps/.agents/z.md", "docs/.claude/settings.json", "docs/AGENTS.md", "AGENTS.md", "CLAUDE.md", "bot.json", "data/checks/AGENTS.md", "data/checks/CLAUDE.md",
           "data/checks/bot.json", "data/checks/__pycache__/x.pyc", "data/checks/.DS_Store", "data/checks/.env", "data/checks/a.pem", "data/checks/node_modules/m.js", "data/checks/.next/n.js", "data/checks/.venv/v.py"]

    def test_固定规则里的一个不带_别的都带(self):
        for n in self.IN + self.OUT: self.put(n, "内容")
        outside = self.d / "outside"; outside.mkdir(); (outside / "secret.md").write_text("外面的")
        (self.h / "data/drafts/link.md").symlink_to(outside / "secret.md"); (self.h / "data/linked").symlink_to(outside); (self.h / "memory/dir").symlink_to(outside)
        self.ok(self.all())
        self.assertEqual(self.names(), set(self.base) | set(self.IN), "只差在这里的就是规则漏了或多了")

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
        for n in ("data/drafts/s.md", "data/drafts/dir/a.md", "data/drafts/dir/deep/b.md", "data/drafts/keep.md", "data/drafts/dirx.md"): self.put(n, "内容")
        self.put("data/private-hold.json", json.dumps({"data/drafts/s.md": "理由甲乙丙", "Data/Drafts/DIR/": "理由丁", "data/drafts/nope.md": "理由戊"}, ensure_ascii=False))
        out = self.ok(self.all())
        self.assertEqual({n for n in self.names() if n.startswith("data/drafts/")}, {"data/drafts/keep.md", "data/drafts/dirx.md"})
        self.assertNotIn("理由", out); self.assertIn("data/drafts/nope.md", out)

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
        out = self.stop(self.push("data"), "data/drafts/a.png  没扫", "data/drafts/a.pdf  没扫", "data/drafts/a.mp4  没扫")
        self.assertNotIn("放行", out)
        clear("data/drafts/a.png", "data/drafts/a.pdf", "data/drafts/a.mp4")
        self.ok(self.push("data")); self.assertIn("data/drafts/a.png", self.names(self.mine()))
        self.put("data/drafts/a.png", PNG + b"changed"); self.stop(self.push("data"), "data/drafts/a.png  没扫")
        clear("data/drafts/a.png", "data/drafts/a.pdf", "data/drafts/a.mp4"); self.ok(self.push("data"))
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
        self.seed({n: b for n, b in self.base.items() if not n.startswith("MEMORY")})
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
        self.stop(self.push(), "别人的改动", "repo.py pull")
        self.assertFalse((self.h / "docs").exists())
        out = self.ok(self.pull()); self.assertIn("写了 4 个", out)
        self.assertEqual((self.read("docs/a.md"), self.read("apps/wiki/x.ts")), ("精读", "let x = 1"))
        self.assertEqual(run(self.d, "git", "--git-dir", str(self.h / "data/repos/maxwell.git"), "rev-parse", "refs/sync/last"), self.head())
        self.ok(self.push()); self.assertIn("没有要推的", self.push()[1])
        self.put("docs/a.md", "改过"); self.put("apps/wiki/content/built.md", "构建出来的"); self.put("docs/new.md", "新的")
        self.stop(self.push(), "docs/new.md"); self.ok(self.push("docs/new.md"))
        branch = self.mine(); self.assertEqual(self.show(branch, "docs/a.md"), "改过"); self.assertNotIn("apps/wiki/content/built.md", self.names(branch))
        self.assertIn("docs/assets/f.png", self.names(branch))

    def test_没拿回家之前_推送不把它们从仓库里删掉(self):
        base = self.settled(); docs = self.commit("main", {"docs/a.md": "精读", "data/held.md": "别人放的"}, on=base)
        self.quiet(repo.saw, docs[:9])
        self.put("SOUL.md", "乙"); self.ok(self.push())
        branch = self.mine(); self.assertEqual(self.names(branch) - self.names(base), {"docs/a.md", "data/held.md"})
        self.assertFalse((self.h / "docs").exists())
        self.open(branch); self.ok(self.pull()); self.assertEqual(self.read("docs/a.md"), "精读")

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
        self.stop(self.push(), "别人的改动"); self.assertEqual(self.head(), before)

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


class Remote(Sync):
    """远端被倒回、PR 关掉、别人改过：停下来让主人看。我们推过又合进去的，不算别人改的。"""
    def branch(self, text="乙"):
        base = self.settled(); self.put("SOUL.md", text); self.ok(self.push()); branch = self.mine(); self.open(branch); return base, branch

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
        self.quiet(repo.saw, first[:9]); self.ok(self.push("MEMORY.md")); self.assertNotEqual(self.head(branch), first)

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
                self.put("MEMORY.md", "又改"); self.ok(self.push("MEMORY.md")); new = [b for b in self.branches() if b != branch]; self.assertEqual(len(new), 1)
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
                self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "别人的改动", "SOUL.md")
                self.ok(self.pull()); self.assertEqual(self.read("SOUL.md"), "甲")

    def test_别人在我们的分支上提交_停_看过才走(self):
        base, branch = self.branch(); theirs = self.commit(branch, {"SOUL.md": "评审直接改的"}, on=branch)
        self.put("MEMORY.md", "又改"); self.stop(self.push("MEMORY.md"), "别人的改动", "SOUL.md", branch); self.assertEqual(self.head(branch), theirs)
        self.put("SOUL.md", "评审直接改的"); self.quiet(repo.saw, theirs[:9]); self.ok(self.push("MEMORY.md")); self.assertEqual(self.show(branch, "MEMORY.md"), "又改")

    def test_拿回家以后接着推_分支里合进main_PR只剩自己的改动(self):
        base, branch = self.branch(); self.commit("main", {"docs/a.md": "精读", "data/private-notes.md": "别人放的"}, on=base); self.ok(self.pull())
        self.put("MEMORY.md", "又改"); self.ok(self.push("MEMORY.md")); tip = self.head(branch)
        self.assertEqual(len(self.bare("rev-list", "--parents", "-n", "1", tip).split()), 3, "两个父提交")
        self.assertEqual(sorted(self.bare("diff", "--name-only", f"main...{branch}").split()), ["MEMORY.md", "SOUL.md"])
        self.assertIn("data/private-notes.md", self.names(branch), "本机不管的原样留着")

    def test_拿回家以后分支跟main冲突_照家里的做合并提交_PR合得了(self):
        base, branch = self.branch(); self.commit("main", {"SOUL.md": "丙", "docs/a.md": "精读"}, on=base)
        self.stop(self.pull(), "SOUL.md"); self.put("SOUL.md", "丙"); self.ok(self.pull())  # 主人先认远端的
        self.put("SOUL.md", "两边合起来的"); out = self.ok(self.push()); self.assertNotIn("docs/a.md", out.split("\n")[0])
        tip = self.head(branch); self.assertEqual(len(self.bare("rev-list", "--parents", "-n", "1", tip).split()), 3, "两个父提交")
        self.assertEqual((self.show(branch, "SOUL.md"), self.show(branch, "docs/a.md")), ("两边合起来的", "精读"))
        self.assertEqual(self.bare("diff", "--name-only", f"main...{branch}").split(), ["SOUL.md"])
        self.merge(branch)

    def test_冲突里data和MEMORY的新内容照样要点名(self):
        base, branch = self.branch(); self.put("MEMORY.md", "分支上的"); self.ok(self.push("MEMORY.md")); self.commit("main", {"MEMORY.md": "main上的"}, on=base)
        self.stop(self.pull(), "MEMORY.md"); self.put("MEMORY.md", "main上的"); self.ok(self.pull())
        self.put("MEMORY.md", "合起来的"); self.stop(self.push(), "MEMORY.md"); self.ok(self.push("MEMORY.md")); self.assertEqual(self.show(branch, "MEMORY.md"), "合起来的"); self.merge(branch)

    def test_冲突里家里删掉的_合并时一起删(self):
        self.put("data/reports/r.md", "原来的"); base, branch = self.branch(); self.put("data/reports/r.md", "分支上改的"); self.ok(self.push("data/reports")); self.commit("main", drop=["data/reports/r.md"], on=base)
        self.stop(self.pull(), "data/reports/r.md"); (self.h / "data/reports/r.md").unlink(); self.ok(self.pull())
        print(self.push()[1]); self.assertNotIn("data/reports/r.md", self.names(branch)); self.merge(branch)

    def test_老版本的同步记录接得上(self):
        """升级前的脚本只记了 refs/sync/last 和 scanned：推过的不当没拿过，没合的分支接着推，删掉的照样删掉。"""
        base, branch = self.branch(); self.prs[branch] = [("OPEN", "")]
        sync = self.h / "data/repos/maxwell.git"
        (sync / "sync.json").unlink()
        for name in ("base", "head", "main", "seen", "pulling"): subprocess.run(["git", "--git-dir", str(sync), "update-ref", "-d", f"refs/sync/{name}"], check=True)
        self.commit("main", {"docs/a.md": "精读"}, on=base); (self.h / "skills/a/SKILL.md").unlink(); self.put("skills/a/b.md", "新")
        self.ok(self.push("skills")); names = self.names(branch)
        self.assertNotIn("skills/a/SKILL.md", names, "家里删了的"); self.assertNotIn("docs/a.md", names, "只在 main 上、从没拿过的不动")
        self.assertIn("skills/a/b.md", names)


if __name__ == "__main__":
    unittest.main()
