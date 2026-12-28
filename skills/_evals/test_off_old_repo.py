"""挡住旧仓以后照样能用的两样：精读验收和视频登记。python3 -I test_off_old_repo.py。全用临时目录。"""
import atexit, contextlib, importlib.util, io, json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest, unittest.mock

HOME = pathlib.Path(tempfile.mkdtemp(prefix="maxwell-off-")).resolve(); os.environ["MAXWELL_HOME"] = str(HOME)
atexit.register(shutil.rmtree, HOME, ignore_errors=True)  # 临时家目录跑完就删
sys.dont_write_bytecode = True
os.environ["GIT_CONFIG_GLOBAL"] = "/dev/null"  # 不用跑测试那个人的 git 设置：签名和钩子会让提交失败
SKILLS = pathlib.Path(__file__).resolve().parents[1]


def mod(path):
    spec = importlib.util.spec_from_file_location(pathlib.Path(path).stem, SKILLS / path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def quiet(fn, *a):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): code = fn(*a)
    return code or 0, out.getvalue()


def put(root, files):
    for name, body in files.items():
        f = root / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes(body if isinstance(body, bytes) else body.encode())


def git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout


class Reading(unittest.TestCase):
    """精读入库的验收：在 maxwell 的工作目录里跑，基线默认 origin/main。"""
    NOTE = """---
title: 甲
description: 乙
sidebar_position: 1
as-of: 2026-12-27
---
命中率 42.5%，见[原型](./assets/x_lab.py)。
"""
    LAB = "import sys\nif __name__ == '__main__' and sys.argv[1:] in (['--selftest'], ['--experiments']): print('42.5')\n"
    NEW = {"docs/research/g/001-x.md": NOTE, "docs/research/g/assets/x_lab.py": LAB, "docs/diagrams/x/x.finalize-summary.json": json.dumps({"gates": {"validate": "pass"}}),
           "docs/research/readme.md": "[甲](./g/001-x.md)\n", "docs/.agents/knowledge-map.md": "[甲](../research/g/001-x.md)\n"}

    def setUp(self):
        put(HOME, {"corpus/demo/doc.md": "命中率 42.5%\n"})
        self.d = pathlib.Path(tempfile.mkdtemp(dir=HOME))
        git(self.d, "init", "-q", "-b", "main"); put(self.d, {"docs/research/readme.md": "索引\n", "docs/.agents/knowledge-map.md": "索引\n"}); self.commit()
        git(self.d, "update-ref", "refs/remotes/origin/main", "HEAD"); git(self.d, "checkout", "-q", "-b", "note")

    def commit(self): git(self.d, "add", "-A"); git(self.d, "commit", "-qm", "x")

    def check(self, **more):
        put(self.d, {**self.NEW, **more}); self.commit()
        r = subprocess.run([sys.executable, "-I", "-B", str(SKILLS / "internalization/scripts/reading_check.py"), "--number", "001", "--group", "g", "--corpus", "demo"], cwd=self.d, capture_output=True, text=True, env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null"})
        return r.returncode, r.stdout + r.stderr

    def test_在maxwell里跑_默认基线origin_main_不查旧仓才有的东西(self):
        code, out = self.check(); self.assertEqual(code, 0, out); self.assertIn("全部通过", out); self.assertIn("没有新加音频、视频和动图", out)
        for gone in ("CHANGELOG", "check_media_assets", "check_series", "check_"): self.assertNotIn(gone, out)

    def test_知识索引在docs_agents里_漏登记拦下(self):
        code, out = self.check(**{"docs/.agents/knowledge-map.md": "索引\n"}); self.assertEqual(code, 1, out); self.assertIn("knowledge-map.md", out)

    def test_docs外的改动拦下_CHANGELOG也算(self):
        code, out = self.check(**{"CHANGELOG.md": "x\n"}); self.assertEqual(code, 1, out); self.assertIn("只动了 docs/", out)

    def test_新加的音频视频动图拦下_中文文件名也认(self):
        media = {"docs/assets/a.mp3": b"ID3", "docs/assets/片头.MP4": b"\0\0", "docs/assets/b.gif": b"GIF89a", "docs/assets/c.png": b"\x89PNG"}
        code, out = self.check(**media); self.assertEqual(code, 1, out)
        line = out.split("不通过  没有新加音频、视频和动图", 1)[1].split("\n通过", 1)[0]
        for name in ("a.mp3", "片头.MP4", "b.gif"): self.assertIn(name, line)
        self.assertNotIn("c.png", line)


class Videos(unittest.TestCase):
    """家目录里的视频登记：成片和配音素材照收，source/ 是正本，不从旧仓取。"""
    def setUp(self):
        d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); self.films, self.takes, out = d / "films", d / "takes", d / "videos"
        self.v = mod("influence/scripts/videos.py"); self.v.OUT, self.v.FILMS, self.v.TAKES = out, self.films, self.takes
        series = {"seriesList": [{"episodes": [{"slug": "ep1", "path": "episodes/s/ep1", "title": "第一集"}, {"slug": "ep2", "path": "episodes/s/ep2", "title": "第二集"}]}]}
        put(out, {"source/series.json": json.dumps(series), "source/episodes/s/ep1/narration.md": "一", "source/episodes/s/ep2/video/package.json": "{}", "takes/旧集/a.wav": "旧"})
        put(self.films, {"agent-infra/第一集.mp4": "片"})
        put(self.takes, {"ep1/a.wav": "声", "ep2-video/b.wav": "声", "旧集/a.wav": "旧", "旧集/b.wav": "家里还没有", "别的项目/c.wav": "不收"})
        (self.takes / "ep2").symlink_to("ep2-video")

    def tree(self, root): return {f.relative_to(root).as_posix(): (f.read_bytes(), f.stat().st_mtime_ns) for f in root.rglob("*") if f.is_file()}

    def test_pull不动source_集名从它的目录里认_收过的接着收(self):
        put(self.v.OUT, {"source/.DS_Store": "x"}); was = self.tree(self.v.OUT / "source")
        code, said = quiet(self.v.pull); self.assertEqual(code, 0, said)
        self.assertEqual(self.tree(self.v.OUT / "source"), was)
        self.assertEqual(sorted(p.name for p in (self.v.OUT / "takes").iterdir()), ["ep1", "ep2", "ep2-video", "旧集"])
        self.assertTrue((self.v.OUT / "takes/旧集/b.wav").is_file(), "只在素材库里的旧系列也要收")
        self.assertTrue((self.v.OUT / "finished/agent-infra/第一集.mp4").is_file())
        self.assertEqual(quiet(self.v.check)[0], 0)
        readme = (self.v.OUT / "README.md").read_text(); self.assertIn("正本", readme); self.assertNotIn("提交 `", readme); self.assertNotIn("去原仓改", readme)


class Scores(unittest.TestCase):
    def test_问答打分读的地方跟kb一样(self):
        put(HOME, {"corpus/demo/doc.md": "甲 文", "docs/research/g/001-x.md": "乙 文", "docs/.agents/issue.md": "丙 文"})
        got = dict(mod("_evals/score_qa.py").texts())
        self.assertEqual((got["demo"], got["docs/research/g/001-x.md"], got["docs/.agents/issue.md"]), ("甲文", "乙文", "丙文"))


if __name__ == "__main__":
    unittest.main(verbosity=1)
