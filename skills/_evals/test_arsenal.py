"""法器（skills/arsenal/ 下自己维护的技能）自带的测试接进 run.py。只跑一条：python3 -I test_arsenal.py Arsenal.test_清单4_vibe_tts。
四个每次都过一遍几秒钟的快检；这次改到哪个的目录，再跑它自己的整套。跑没跑整套写在「法器」开头的行里，run.py 照打。
测试在一份没有 .git 的拷贝里跑，主目录是临时的，里面只有指过去的链接，跟装在家里时一样。
guided-learn 的闸门回归（gate_regression.py run）不在这里：一遍要七八分钟，改它的闸门脚本前后自己跑。"""
import contextlib, importlib.util, json, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, time, unittest, unittest.mock

sys.dont_write_bytecode = True
SKILLS = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILLS / "influence/scripts"))


def mod(path):
    spec = importlib.util.spec_from_file_location(pathlib.Path(path).stem, SKILLS / path)
    m = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = m
    spec.loader.exec_module(m)
    return m


home = mod("internalization/scripts/home.py"); home.HOME = SKILLS.parent  # 查的是这份测试旁边的法器，不管 MAXWELL_HOME 指着哪
AT, SELF = "skills/arsenal", "skills/_evals/test_arsenal.py"
NAMES = sorted(f.parent.name for f in (SKILLS / "arsenal").glob("*/SKILL.md"))
UNTIL = time.time() + 560  # 这条用例最晚跑到几点，每条开头重算

# 测试要的包，版本钉死：PyPI 上出了新版，不该让 PR 变红。只装现成的 wheel，不在本机编译
PINS = {"pytest": "9.2.0", "numpy": "2.6.0", "pillow": "13.0.0", "mutagen": "1.48.1", "soundfile": "0.14.0", "fastapi": "0.170.8", "httpx": "0.29.0", "pydantic": "2.14.4", "uvicorn": "0.58.0"}
WITH = {"vibe-video": "pytest numpy pillow mutagen soundfile", "vibe-tts": "pytest numpy mutagen soundfile fastapi httpx pydantic uvicorn"}
EMPTY = {"tests/test_record_archify_all.py", "tests/test_record_archify_session.py"}  # vibe-video 这两份要 playwright，没装就整份跳过
SLOW = {"approvals": 445, "tempo_audio": 143, "check_series": 93, "skeleton": 57, "check_script": 45, "pron_gate": 29, "check_archify_coverage": 27, "build_narration": 22, "deliver_captions": 19, "tts_lang_mirror": 16, "deliver": 14, "tts_stale_guard": 14}  # vibe-video 慢的几份一共几秒（2026-12-31 量的），别的按 6 秒算，只用来分摞
PILES = 24
LEAN = r"tests/test_(tts_[^/]*|vibe_tts_delegation)\.py"  # vibe-video 里靠 vibe-tts 的几份：只改了 vibe-tts 也要跑。靠 import 带进去的没列，坏了快检会先红
OWN = {  # 不用 pytest 的两个：自带的自检，一行一条命令。{tmp} 是临时目录
    "guided-learn": ["evals/scripts/lint_skill.py --repo .", "evals/scripts/lint_skill.py --selftest", "evals/scripts/stats.py --selftest", "evals/scripts/source_packet.py --selftest", *(f"evals/scripts/{n}.py --self-test" for n in ("reader_probe", "judge_pairwise", "checker_injection", "run_trigger_eval")),
                     *(f"evals/scripts/gate_regression.py {n} --out {{tmp}}/gates" for n in ("extract", "build-fixtures", "sr06-unit"))],
    "vibe-stock": [f"{n}.py --selftest" for n in ("scripts/adjudicate", "scripts/diagnose", "scripts/postmortem", "scripts/lens", "scripts/addon", "scripts/outlook", "scripts/agent_postmortem", "batch/monitor/rules", "batch/monitor/watch")]}
START = {"vibe-video": ["pipeline", "scaffold", "check_script", "tts"], "vibe-tts": ["vibe_tts"], "guided-learn": [], "vibe-stock": ["fetch", "adjudicate", "postmortem", "outlook"]}  # 快检时带 --help 起一遍的入口脚本


# ---------- 改到了哪几个 ----------

def git(root, *a):
    """git 打出来的；没跑成回 None。"""
    r = subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    return None if r.returncode else r.stdout


def touched(root, env=os.environ):
    """这次改到了哪几个法器，回（名字, 说明）。CI 上 PR 和推送触发的，检出的是合并结果，跟第一父提交比；本机跟 origin/main 的合并基比，没提交的也算。
    比不出来（家目录没有 .git、没有 origin/main）、CI 上手动触发的（检出的是分支头，前几笔改了什么看不出）和改了这份测试自己，都当全改到了。"""
    ci = env.get("GITHUB_ACTIONS") == "true"
    every = lambda why: ({f.parent.name for f in (root / AT).glob("*/SKILL.md")}, f"（{why}，当都改到了）")
    if os.path.realpath((git(root, "rev-parse", "--show-toplevel") or "/").strip()) != os.path.realpath(root): return every("这里不是 Git 仓库")
    if ci and env.get("GITHUB_EVENT_NAME") not in ("pull_request", "push"): return every("不是 PR 也不是推送触发的")
    base = "HEAD^1" if ci else (git(root, "merge-base", "origin/main", "HEAD") or "").strip()
    got = [git(root, "diff", "--name-only", "--no-renames", "-z", base, "--", AT, SELF), git(root, "ls-files", "--others", "--exclude-standard", "-z", "--", AT)] if base else [None]
    if None in got: return every("比不出改了什么")
    names = "".join(got).split("\0")
    return every("改了 test_arsenal.py") if SELF in names else ({n.split("/")[2] for n in names if n.startswith(f"{AT}/")}, "")


# ---------- 跑 ----------

@contextlib.contextmanager
def lived(*names):
    """一份没有 .git 的家，只放这几个法器；一个临时主目录，.claude/skills/ 下的链接指过去。回（放链接的目录, 环境, 临时目录）。令牌一类的环境变量一个不带。"""
    d = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="arsenal-"))); links, tmp = d / "user/.claude/skills", d / "tmp"
    try:
        links.mkdir(parents=True); tmp.mkdir()
        for n in names:
            for f in home.walk(home.HOME / AT / n): to = d / "home" / f.relative_to(home.HOME); to.parent.mkdir(parents=True, exist_ok=True); shutil.copy(f, to)
            (links / n).symlink_to(d / "home" / AT / n)
        said = lambda what: subprocess.run(["uv", what, "dir"], capture_output=True, text=True).stdout.strip()  # 主目录换了，uv 下好的包和 Python 还用原来的
        keep = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL", "USER", "LOGNAME", "SHELL", "TERM") if k in os.environ}
        yield links, {"LANG": "en_US.UTF-8", **keep, "HOME": str(d / "user"), "TMPDIR": str(tmp), "PYTHONDONTWRITEBYTECODE": "1", "UV_NO_PROGRESS": "1", "UV_CACHE_DIR": said("cache"), "UV_PYTHON_INSTALL_DIR": said("python")}, tmp
    finally: shutil.rmtree(d, ignore_errors=True)


def ran(cmd, at, env, until=None):
    """跑一条命令，回（退出码, 合在一起的输出）。到点了连它起的子进程一起掐。"""
    p = subprocess.Popen(list(map(str, cmd)), cwd=at, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", start_new_session=True)
    try: out = p.communicate(timeout=max(1, (until or UNTIL) - time.time()))[0]; return p.returncode, out
    except subprocess.TimeoutExpired: os.killpg(p.pid, signal.SIGKILL); return 124, p.communicate()[0] + "\n到点了还没跑完，掐了"
    finally:
        if p.poll() is None: os.killpg(p.pid, signal.SIGKILL)


def raw(name, what, links, env, until=None):
    return ran(["uv", "run", "--no-project", "--no-build", *(x for d in WITH[name].split() for x in ("--with", f"{d}=={PINS[d]}")), "python", "-m", "pytest", *what, "-p", "no:cacheprovider"], links / name, env, until)


def pytest(name, what, links, env, until=None):
    """跑 name 自己的 pytest，回（过了几条, 跳过几条, 问题）。标明了会失败的（xfail）不数进去；一条都没收到也算没过。"""
    code, out = raw(name, what, links, env, until)
    last = ([x for x in out.splitlines() if re.search(r"\b\d+ (x?passed|x?failed|skipped|errors?)\b.* in [\d.]+s", x)] or [""])[-1]
    n = lambda word: int(m[1]) if (m := re.search(rf"(\d+) {word}", last)) else 0
    if code == 0 and sum(map(n, ("passed", "skipped", "xfailed", "xpassed"))) or code == 5 and set(what) <= EMPTY: return n("passed"), n("skipped"), ""
    said = [x for x in out.splitlines() if re.match(r"FAILED |ERROR |E  ", x)] or out.splitlines()[-8:]
    return n("passed"), n("skipped"), f"{what[0].partition('::')[0]} 退出码 {code}：\n" + "\n".join(x[:200] for x in said[:8])


def whole(name):
    """跑它自己的整套，回（问题, 一句话的结果）。vibe-video 的整套在下面分摞跑。"""
    with lived(name) as (links, env, tmp):
        if name in WITH: ok, skipped, bad = pytest(name, ["tests"], links, env); return [bad] * bool(bad), f"过 {ok} 条，跳过 {skipped} 条"
        got = [(c, *ran([sys.executable, "-B", *c.format(tmp=tmp).split()], links / name, env)) for c in OWN[name]]
        return [f"{c} 退出码 {code}：\n{out.strip()[-600:]}" for c, code, out in got if code], f"{len(got)} 条自检都过"


LINK = re.compile(r"\]\(\s*<?([^()\s<>]+(?:\([^()\s]*\)[^()\s<>]*)?)>?(?:\s+[\"'][^)]*)?\)|(?:src|srcset|href)=[\"']([^\"'\s]+)[\"']")
CODE = re.compile(r"(?ms)^[ \t>]*(`{3,}|~{3,}).*?^[ \t>]*\1[ \t]*$|(`+)(?!`).*?(?<!`)\2(?!`)")


def quick(name, hit=()):
    """改没改到都先看一眼：说明书读得到、站内链接没断、脚本读得通、入口起得来。它自己的整套不一定查这些。回问题。"""
    at, bad = home.HOME / AT / name, []; every = list(home.walk(at)); rel = lambda f: f.relative_to(at).as_posix()
    if home.frontmatter_name(at / "SKILL.md") != name: bad.append("SKILL.md 里的 name 跟目录名不一样")
    for f in (f for f in every if f.suffix == ".md"):
        try: text = f.read_text()
        except UnicodeDecodeError: bad.append(f"{rel(f)} 不是 UTF-8，读不了"); continue
        for m in LINK.finditer(CODE.sub("", text)):
            to = re.sub(r"[#?].*", "", m[1] or m[2])
            if to and not re.match(r"[A-Za-z][\w+.-]*:|/|[{$]", to) and not (f.parent / to).exists(): bad.append(f"{rel(f)} 里的链接断了：{to}")
    for f in (f for f in every if f.suffix == ".py"):
        try: compile(f.read_bytes(), str(f), "exec")
        except SyntaxError as e: bad.append(f"{rel(f)}:{e.lineno} 语法错")
    more = ["vibe-tts"] if name == "vibe-video" else []  # 它的 tts.py 一起来就要找到 vibe-tts
    with lived(name, *more) as (links, env, tmp):
        for s in START[name]:
            code, out = ran([sys.executable, "-B", f"scripts/{s}.py", "--help"], links / name, env)
            if code: bad.append(f"scripts/{s}.py --help 退出码 {code}：{out.strip()[-300:]}")
        if name == "guided-learn" and name not in hit and (code := (got := ran([sys.executable, "-B", *OWN[name][0].split()], links / name, env))[0]): bad.append(f"{OWN[name][0]} 退出码 {code}：{got[1].strip()[-300:]}")
    return bad


def piles(files, k=PILES):
    """把 vibe-video 的测试文件分成 k 摞，每摞差不多久。慢的几份拆到用例。一摞是一串（文件, 第几份, 共几份）。"""
    cost = lambda f: SLOW.get(pathlib.PurePath(f).stem.removeprefix("test_"), 6); units = [(cost(f) / n, f, i, n) for f in files for n in [-(-cost(f) // 40)] for i in range(n)]
    got = [[0, i, []] for i in range(k)]
    for sec, *unit in sorted(units, key=lambda u: (-u[0], u[1:])): least = min(got, key=lambda p: p[:2]); least[0] += sec; least[2].append(tuple(unit))
    return [p[2] for p in got]


def say(text): print(f"法器 {text}", file=sys.stderr)


class Timed(unittest.TestCase):
    """run.py 一条用例给 600 秒，自己 560 秒先停，说得清是哪个法器。"""
    def setUp(self): global UNTIL; UNTIL = time.time() + 560


class Arsenal(Timed):
    """一个法器一条，坏了点的就是它。"""
    def one(self, name):
        hit, why = touched(home.HOME); t = time.time(); bad = quick(name, hit)
        if name not in hit: said = "这次没改到，没跑整套，只跑了快检"
        elif name == "vibe-video": said = f"改到了{why}，整套分 {PILES} 摞跑"
        else: more, said = whole(name); bad += more; said = f"改到了{why}，跑了整套：{said}"
        if bad: self.fail(f"法器 {name} 没过：" + "\n".join(bad)[:1100])
        say(f"{name} {said}，{time.time() - t:.0f} 秒")

    def test_清单4_guided_learn(self): self.one("guided-learn")
    def test_清单4_vibe_stock(self): self.one("vibe-stock")
    def test_清单4_vibe_tts(self): self.one("vibe-tts")
    def test_清单4_vibe_video(self): self.one("vibe-video")


class VibeVideo(Timed):
    """vibe-video 的整套加起来二十多分钟，分成 24 摞并行，一份文件一个进程。只改了 vibe-tts 的，只分靠它的那几份。run.py 照源码数用例，所以一摞写一行。"""
    def pile(self, k):
        hit, at = touched(home.HOME)[0], home.HOME / AT / "vibe-video"; own = "vibe-video" in hit
        which = r"tests/(.+/)?test_[^/]+\.py" if own else LEAN if "vibe-tts" in hit else "$"
        mine = piles(sorted(f for f in (f.relative_to(at).as_posix() for f in home.walk(at)) if re.fullmatch(which, f)))[k - 1]
        if not mine: return
        t, total, bad = time.time(), [0, 0], []
        with lived("vibe-video", "vibe-tts") as (links, env, tmp):
            for f, i, n in mine:
                what = [f]
                if n > 1:
                    code, out = raw("vibe-video", [f, "--collect-only"], links, env)
                    ids = [x for x in out.splitlines() if x.startswith(f"{f}::")]; what = ids[i::n]
                    if not ids: bad.append(f"{f} 收不到用例，退出码 {code}：{out.strip()[-300:]}")
                    if not what: continue
                ok, skipped, why = pytest("vibe-video", what, links, env); total[0] += ok; total[1] += skipped; bad += [why] * bool(why)
        if bad: self.fail("法器 vibe-video 没过：" + "\n".join(bad)[:1100])
        say(f"vibe-video {'整套' if own else '这次没改到，补跑靠 vibe-tts 的，'}第 {k} 摞：过 {total[0]} 条，跳过 {total[1]} 条，{time.time() - t:.0f} 秒（{'、'.join(pathlib.PurePath(f).stem.removeprefix('test_') + (f' {i + 1}/{n}' if n > 1 else '') for f, i, n in mine)}）")

    def test_清单4_第01摞(self): self.pile(1)
    def test_清单4_第02摞(self): self.pile(2)
    def test_清单4_第03摞(self): self.pile(3)
    def test_清单4_第04摞(self): self.pile(4)
    def test_清单4_第05摞(self): self.pile(5)
    def test_清单4_第06摞(self): self.pile(6)
    def test_清单4_第07摞(self): self.pile(7)
    def test_清单4_第08摞(self): self.pile(8)
    def test_清单4_第09摞(self): self.pile(9)
    def test_清单4_第10摞(self): self.pile(10)
    def test_清单4_第11摞(self): self.pile(11)
    def test_清单4_第12摞(self): self.pile(12)
    def test_清单4_第13摞(self): self.pile(13)
    def test_清单4_第14摞(self): self.pile(14)
    def test_清单4_第15摞(self): self.pile(15)
    def test_清单4_第16摞(self): self.pile(16)
    def test_清单4_第17摞(self): self.pile(17)
    def test_清单4_第18摞(self): self.pile(18)
    def test_清单4_第19摞(self): self.pile(19)
    def test_清单4_第20摞(self): self.pile(20)
    def test_清单4_第21摞(self): self.pile(21)
    def test_清单4_第22摞(self): self.pile(22)
    def test_清单4_第23摞(self): self.pile(23)
    def test_清单4_第24摞(self): self.pile(24)


class Wiring(Timed):
    """接线本身：改到哪个算哪个，坏了点得出名，跑不完停得下来。"""
    def small(self, files, git_=True):
        """一个小仓库当 maxwell，origin/main 指着头一笔；下面查的、跑的都换成它。"""
        d = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="arsenal-"))); self.addCleanup(shutil.rmtree, d, True); patch = unittest.mock.patch.object(home, "HOME", d); patch.start(); self.addCleanup(patch.stop)
        self.put(d, files)
        if git_: self.git(d, "init", "-q", "-b", "main"); self.save(d); self.git(d, "update-ref", "refs/remotes/origin/main", "HEAD")
        return d

    def put(self, d, files):
        for n, text in files.items(): (d / n).parent.mkdir(parents=True, exist_ok=True); (d / n).write_text(text)

    def git(self, d, *a): return subprocess.run(["git", "-C", str(d), "-c", "user.name=a", "-c", "user.email=a@b.c", "-c", "commit.gpgsign=false", *a], check=True, capture_output=True, text=True).stdout.strip()

    def save(self, d): self.git(d, "add", "-A"); self.git(d, "commit", "-q", "--no-verify", "-m", "x"); return self.git(d, "rev-parse", "HEAD")

    def test_清单8_改到哪个法器算哪个_比不出来当都改到(self):
        x = lambda n, f="SKILL.md": f"{AT}/{n}/{f}"; d = self.small({".gitignore": ".temp/\n", SELF: "", "docs/a.md": "x", **{x(n): n for n in "abcd"}, x("b", "旧 名.md"): "长一点的内容" * 9}); every = set("abcd")
        got = lambda by=None: touched(d, {"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": by} if by else {}); self.assertEqual(got(), (set(), ""))
        self.put(d, {"docs/a.md": "改", x("a", ".temp/a"): "跑出来的"}); self.assertEqual(got(), (set(), ""), "别处的、忽略的不算")
        self.put(d, {x("a"): "改"}); self.save(d); self.assertEqual(got()[0], {"a"}); self.git(d, "mv", x("b", "旧 名.md"), "docs/b.md"); self.assertEqual(got()[0], {"a", "b"}, "挪出去的也算改到，没提交的也算")
        self.put(d, {x("c", "新的.md"): "还没 add"}); self.assertEqual(got()[0], {"a", "b", "c"}); tip = self.save(d)
        self.git(d, "checkout", "-q", "--detach", "origin/main"); self.put(d, {x("d"): "main 上别人改的"}); main = self.save(d); self.git(d, "update-ref", "refs/remotes/origin/main", main); self.git(d, "merge", "-q", "--no-edit", tip); [self.assertEqual(got(by)[0], {"a", "b", "c"}, "CI 检出的合并结果，跟第一父提交比") for by in ("pull_request", "push")]
        self.git(d, "checkout", "-q", "--detach", tip); self.assertEqual(got()[0], {"a", "b", "c"}, "main 往前走了，跟合并基比"); self.assertEqual(got("workflow_dispatch"), (every, "（不是 PR 也不是推送触发的，当都改到了）"), "手动触发检出的是分支头，只跟上一笔比会漏掉前几笔改的 a")
        self.put(d, {SELF: "改"}); self.assertEqual(got(), (every, "（改了 test_arsenal.py，当都改到了）")); self.git(d, "checkout", "-q", "--", SELF)
        self.git(d, "update-ref", "-d", "refs/remotes/origin/main"); self.assertEqual(got(), (every, "（比不出改了什么，当都改到了）"))
        (d / ".git").rename(d / "g"); self.assertEqual(got()[0], every); self.git(d.parent, "init", "-q", str(d / "docs/外层")); shutil.copytree(d / AT, d / "docs/外层/家" / AT); self.assertEqual(touched(d / "docs/外层/家", {}), (every, "（这里不是 Git 仓库，当都改到了）"), "家目录恰好在别人的仓库里")

    def test_清单8_弄坏一条就红_点的是那一个_跑不完掐得掉(self):
        t = f"{AT}/vibe-tts"; d = self.small({f"{t}/SKILL.md": "---\nname: vibe-tts\n---\n", f"{t}/tests/test_a.py": "def test_ok(): pass\n", f"{t}/tests/test_none.py": "", f"{t}/tests/test_x.py": "import pytest\n@pytest.mark.xfail\ndef test_x(): assert 0\n", f"{t}/tests/test_slow.py": "import os, pathlib, time\ndef test_slow(): pathlib.Path('pid').write_text(str(os.getpid())); time.sleep(99)\n"})
        with lived("vibe-tts") as (links, env, tmp):
            run = lambda f, **k: pytest("vibe-tts", [f"tests/{f}.py"], links, env, **k); self.assertEqual(run("test_a"), (1, 0, "")); self.assertIn("tests/test_none.py 退出码 5", run("test_none")[2], "一条都没收到不算过"); self.assertEqual(run("test_x"), (0, 0, ""), "整份都标明了会失败，不算没过")
            t0 = time.time(); why = run("test_slow", until=time.time() + 6)[2]; self.assertIn("退出码 124", why); self.assertIn("到点了还没跑完", why); self.assertLess(time.time() - t0, 30)
            if (pid := links / "vibe-tts/pid").exists():
                with self.assertRaises(ProcessLookupError): [(os.kill(int(pid.read_text()), 0), time.sleep(0.1)) for _ in range(50)]  # 它起的 pytest 也没了
        for n in ("none", "slow", "x"): (d / t / f"tests/test_{n}.py").unlink()
        one = lambda: Arsenal("test_清单4_vibe_tts").one("vibe-tts")
        with unittest.mock.patch(f"{__name__}.say") as said, unittest.mock.patch.dict(START, {"vibe-tts": []}):
            with unittest.mock.patch(f"{__name__}.touched", lambda root: ({"vibe-tts"}, "")):
                one(); self.assertIn("vibe-tts 改到了，跑了整套：过 1 条，跳过 0 条", said.call_args[0][0])
                self.put(d, {f"{t}/tests/test_b.py": "def test_broken(): assert 1 == 2, '故意弄坏'\n"})
                with self.assertRaisesRegex(AssertionError, r"(?s)^法器 vibe-tts 没过：.*test_broken.*故意弄坏"): one()
            with unittest.mock.patch(f"{__name__}.touched", lambda root: (set(), "")): one(); self.assertIn("vibe-tts 这次没改到，没跑整套，只跑了快检", said.call_args[0][0])

    def test_清单8_谁弄坏的谁那个PR就红_断链_name改错_自检碰不到的脚本语法错(self):
        """它自己的整套查不出来（这里换成总是过的空壳）也一样：弄坏它的那个 PR 就要红，点名是它，不能等合进去，让下一个没碰它的 PR 红。"""
        d = self.small({**{f"{AT}/{n}/{f}": text for n in NAMES for f, text in (("SKILL.md", f"---\nname: {n}\n---\n"), ("README.md", "说明\n"))}, f"{AT}/guided-learn/{OWN['guided-learn'][0].split()[0]}": "", "docs/a.md": "x"}); good = self.git(d, "rev-parse", "HEAD")
        def pr(main, files): self.git(d, "checkout", "-q", "--detach", main); self.git(d, "update-ref", "refs/remotes/origin/main", main); self.put(d, files); return self.save(d)
        with unittest.mock.patch.dict(os.environ), unittest.mock.patch(f"{__name__}.whole", lambda name: ([], "空壳都过")), unittest.mock.patch.dict(START, {n: [] for n in NAMES}), unittest.mock.patch(f"{__name__}.say") as said:
            os.environ.pop("GITHUB_ACTIONS", None)  # 在 CI 上跑这条，也照本机的办法跟 origin/main 比
            for n in NAMES:
                one = Arsenal("test_清单4_vibe_tts").one; pr(good, {f"{AT}/{n}/README.md": "改了，没弄坏\n"}); one(n); self.assertIn(f"{n} 改到了，", said.call_args[0][0])
                for f, text, why in (("README.md", "[断了](没有.md)\n", "README.md 里的链接断了：没有.md"), ("SKILL.md", "---\nname: bie-de\n---\n", "SKILL.md 里的 name 跟目录名不一样"), ("batch/x.py", "x = (\n", "batch/x.py:1 语法错")):
                    red = lambda when: self.assertRaisesRegex(AssertionError, f"^法器 {n} 没过：{re.escape(why)}", msg=when)
                    with self.subTest(法器=n, 毛病=why):
                        merged = pr(good, {f"{AT}/{n}/{f}": text})
                        with red("弄坏它的那个 PR 没红"): one(n)
                        pr(merged, {"docs/a.md": "没碰法器"})
                        with red("合进去以后，下一个没碰它的 PR 没红"): one(n)

    def test_清单8_只改vibe_tts时_vibe_video里靠它的测试都补跑(self):
        """哪几份靠它，按文件名现数：换了默认音色这类事，当场就要红在 vibe-video 上。"""
        lean, other = ["tests/test_tts_a.py", "tests/test_tts_b.py", "tests/test_vibe_tts_delegation.py"], ["tests/test_langs.py", "tests/unit/test_c.py"]; self.small({f"{AT}/vibe-tts/SKILL.md": "", f"{AT}/vibe-video/SKILL.md": "", **{f"{AT}/vibe-video/{f}": "" for f in lean + other}}, git_=False)
        def piles_(hit):
            got, bad = [], []
            def fake(name, what, *a): got.extend(what); return 1, 0, "" if what != ["tests/test_tts_b.py"] else "tests/test_tts_b.py 退出码 1：音色对不上"
            with unittest.mock.patch(f"{__name__}.touched", lambda root: (hit, "")), unittest.mock.patch(f"{__name__}.pytest", fake), unittest.mock.patch(f"{__name__}.say"):
                for k in range(1, PILES + 1):
                    try: VibeVideo("test_清单4_第01摞").pile(k)
                    except AssertionError as e: bad.append(str(e))
            return sorted(got), bad
        red = ["法器 vibe-video 没过：tests/test_tts_b.py 退出码 1：音色对不上"]; self.assertEqual(piles_({"vibe-tts"}), (lean, red)); self.assertEqual(piles_({"vibe-video"}), (sorted(lean + other), red)); self.assertEqual(piles_({"guided-learn", "vibe-stock"}), ([], []))

    def test_清单8_一条用例一个期限_一份文件接着跑不会越到后面越短(self):
        global UNTIL; UNTIL = 0; self.setUp(); self.assertGreater(UNTIL - time.time(), 500)
        code, out = ran([sys.executable, "-c", "import time; time.sleep(1.5); print('跑完了')"], tempfile.gettempdir(), os.environ); self.assertEqual((code, out), (0, "跑完了\n"))

    def test_清单8_快检抓得到断链_语法错_name不对_起不来(self):
        t = f"{AT}/vibe-tts"; d = self.small({f"{t}/SKILL.md": "---\nname: bie-de\n---\n[在](a.md#x) [断了](b.md) [外面](https://a.b/c) ![图](x.png \"题\") `[代码](c.md)`\n```\n[代码](d.md)\n```\n", f"{t}/a.md": "<img src=\"e.svg\">", f"{t}/scripts/vibe_tts.py": "import sys; sys.exit('起不来')\n", f"{t}/scripts/b.py": "x = (\n", f"{t}/.temp/c.md": "[跑出来的不查](没有)"}, git_=False)
        [(d / t / f).write_bytes("# 中文".encode("gbk")) for f in ("g.md", "scripts/g.py")]  # 点得出是哪一份，不是抛个异常就完
        got = quick("vibe-tts"); self.assertEqual(sorted(got[:-1]), sorted(["g.md 不是 UTF-8，读不了", "scripts/g.py:1 语法错", "SKILL.md 里的 name 跟目录名不一样", "SKILL.md 里的链接断了：b.md", "SKILL.md 里的链接断了：x.png", "a.md 里的链接断了：e.svg", "scripts/b.py:1 语法错"])); self.assertIn("scripts/vibe_tts.py --help 退出码 1：起不来", got[-1])

    def test_清单8_分摞一块不少也不重_每个法器都接上了(self):
        files = sorted(f.relative_to(SKILLS / "arsenal/vibe-video").as_posix() for f in (SKILLS / "arsenal/vibe-video").glob("tests/**/test_*.py")); got = [u for p in piles(files) for u in p]
        self.assertEqual(len(got), len(set(got))); self.assertEqual({f for f, _, _ in got}, set(files)); [self.assertEqual(sorted(i for g, i, _ in got if g == f), list(range(n))) for f, _, n in got]
        self.assertEqual(sorted({f for f in got if f[2] == 1 and pathlib.PurePath(f[0]).stem == "test_approvals"}), [], "最慢的那份要拆"); self.assertEqual([p for p in piles([])], [[]] * PILES)
        self.assertEqual(sum(n.startswith("test_清单4_第") for n in dir(VibeVideo)), PILES, "摞数和上面写的用例要一样多"); self.assertEqual(set(SLOW) - {pathlib.PurePath(f).stem.removeprefix("test_") for f in files}, set())
        self.assertEqual(NAMES, sorted({*WITH, *OWN}), "新来的法器把它自己的测试接进 WITH 或 OWN，再加一条 test_清单4_…"); self.assertEqual(NAMES, sorted(START)); self.assertEqual(sum(n.startswith("test_清单4_") for n in dir(Arsenal)), len(NAMES))


class Moved(Timed):
    """搬进来以后的约定。"""
    def test_清单6_每份文件都推得出_留底只少图和图页(self):
        repo = mod("internalization/scripts/repo.py"); names = (git(home.HOME, "ls-files", "-z", "--", AT) or "\0".join(f.relative_to(home.HOME).as_posix() for f in home.walk(SKILLS / "arsenal"))).split("\0"); names = [n for n in names if n and (home.HOME / n).is_file()]
        self.assertGreater(len(names), 400); self.assertEqual([n for n in names if repo.never(n)], [], "同步脚本不带的名字，家里会缺：AGENTS.md 一类的换个名字")
        kept = {n: (home.HOME / n).read_bytes() for n in names if not home.BULKY.search(n)}; self.assertEqual([n for n, b in kept.items() if b"\0" in b], [], "图、音视频不进留底，扩展名加进 home.BULKY")
        self.assertEqual([n for n in names if n not in kept and not re.search(r"\.(png|gif|jpe?g|webp|html|svg)$", n)], [], "文字都要留底")

    def test_清单9_外部技能数得对_不把法器说成外部的(self):
        listed = {x["name"] for x in json.loads((SKILLS / "action/references/external-skills.json").read_text())["skills"]}; self.assertEqual(listed & set(NAMES), set(), "搬进来的不在外部技能清单里")
        top, bad, count = home.HOME, [], {c: i for i, c in enumerate("零一二三四五六七八九十")}; mine = re.compile(rf"(?<![\w-])({'|'.join(NAMES)})(?![\w-])")
        for f in [top / "README.md", *(top / "docs").rglob("*.md"), *home.walk(SKILLS)]:
            rel = f.relative_to(top).as_posix()
            if f.suffix not in (".md", ".json", ".py") or rel.startswith(("docs/research/", "docs/.agents/issue.md", f"{AT}/", "skills/_evals/")): continue
            text = f.read_text()
            for i, line in enumerate(text.splitlines(), 1):
                if not re.search("外部技能|external-skills", line): continue
                bad += [f"{rel}:{i} 说有{m[1]}个，清单里是 {len(listed)} 个" for m in re.finditer(r"(\d+|[一二三四五六七八九十]+) ?个(?:外部)?技能", line) if (int(m[1]) if m[1].isdigit() else count.get(m[1])) != len(listed)] + [f"{rel}:{i} 把 {m[1]} 说成外部技能" for m in mine.finditer(line)]
            if f.suffix == ".md": bad += [f"{rel} 里的链接断了：{to}" for m in LINK.finditer(CODE.sub("", text)) if "arsenal" in (to := (m[1] or m[2]).partition("#")[0]) and "://" not in to and not (f.parent / to).exists()]
        self.assertEqual(bad, [])

    def test_清单10_照抄README的命令装得上_只取用得着的(self):
        """GitHub 的地址换成这个仓库自己：一个临时裸仓库借它的对象，main 指着 HEAD。没提交的改动不算。"""
        hit, _ = touched(home.HOME); head = (git(home.HOME, "rev-parse", "HEAD") or "").strip()
        if not head: return say("的安装命令没试：这里不是 Git 仓库")
        whole_ = sum(int(r.split()[3]) for r in git(home.HOME, "ls-tree", "-r", "-l", "HEAD").splitlines() if r.split()[3].isdigit())
        for name in sorted(hit & set(NAMES)):
            blocks = [b for b in re.findall(r"(?ms)^```\w*\n(.*?)^```", (SKILLS / "arsenal" / name / "README.md").read_text()) if "ThreeFish-AI/maxwell" in b and "git clone" in b]; self.assertEqual(len(blocks), 1, f"{name} 的 README 里要有一段从 maxwell 装它的命令")
            with lived() as (links, env, tmp):
                up = tmp / "up.git"; subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(up)], check=True); (up / "objects/info/alternates").write_text(git(home.HOME, "rev-parse", "--path-format=absolute", "--git-common-dir").strip() + "/objects\n"); subprocess.run(["git", "--git-dir", str(up), "update-ref", "refs/heads/main", head], check=True)
                (tmp / "conf").write_text(f'[url "file://{up}"]\n\tinsteadOf = https://github.com/ThreeFish-AI/maxwell.git\n[uploadpack]\n\tallowFilter = true\n[protocol "file"]\n\tallow = always\n')
                code, out = ran(["bash", "-e", "-o", "pipefail", "-c", blocks[0]], tmp, {**env, "GIT_CONFIG_GLOBAL": str(tmp / "conf"), "GIT_CONFIG_NOSYSTEM": "1", "https_proxy": "http://127.0.0.1:9", "GIT_TERMINAL_PROMPT": "0"}); self.assertEqual(code, 0, f"{name}：{out[-600:]}")
                for n in [name] + ["vibe-tts"] * (name == "vibe-video"): self.assertEqual(home.frontmatter_name(links / n / "SKILL.md"), n, f"装 {name} 时 {n} 没装上")
                size = sum(f.lstat().st_size for f in (links.parents[1] / "projects").rglob("*") if f.is_file()); self.assertLess(size * 5, whole_, f"{name} 取下来 {size / 1e6:.0f} MB，整个仓库 {whole_ / 1e6:.0f} MB")


if __name__ == "__main__":
    unittest.main()
