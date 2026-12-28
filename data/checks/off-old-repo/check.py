"""验收：旧仓 negentropy 整个挡住以后，检索、收 PDF、收网页、精读入库、视频登记照样能用，技能说明里不再照旧仓做。
在 maxwell 的工作目录里跑：python3 -B <家目录>/data/checks/off-old-repo/check.py，约两分钟。
程序和文章用 HEAD 里提交的，语料库和 data/videos/source 从真家目录克隆，在 /private/tmp 下拼成临时家目录，做完删掉，中途被停也删。
每条命令关在 sandbox-exec 里：读不到主人的 negentropy 克隆和它的工作区（借用的 .venv 除外），只写得进临时目录，不联网。现有单测例外，原因见 tests()。
SLOW=1 整篇转那份 PDF（默认只转前 3 页）；REAL_ENV=1 另用真装好的转换环境再收一遍 PDF 和网页、跑一遍 tools，这时借用的那份也读不到；
ONLY=index,pdf 只跑点到的几组；BASE=提交 换基线（默认 origin/main）。"""
import concurrent.futures as cf, ctypes, hashlib, json, os, pathlib, re, shutil, signal, sqlite3, subprocess, sys, tempfile, threading, time, urllib.parse
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; HOME = HERE.parents[2]; WT = pathlib.Path.cwd(); USER = pathlib.Path.home(); PY = sys.executable
OLD = HOME / "data/repos/negentropy"; OLD = OLD.resolve() if OLD.exists() else USER / "Documents/projects/aurelius/negentropy"
SPACES = USER / "orca/workspaces/negentropy"; VENV = SPACES / "converter-mineru/apps/negentropy-perceives/.venv"  # 借来转换的环境，只读
REAL = pathlib.Path(os.environ.get("MAXWELL_PERCEIVES_ENV") or USER / ".local/share/attention/perceives").expanduser()
BASE = os.environ.get("BASE") or "origin/main"
NODE = [str(p) for p in sorted((USER / ".nvm/versions/node").glob("v24.*/bin"))[-1:]]
PATH = ":".join([f"{USER}/.local/bin", *NODE, "/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"])
ME = os.environ | {f"GIT_{a}_{b}": v for a in ("AUTHOR", "COMMITTER") for b, v in (("NAME", "probe"), ("EMAIL", "probe@example.invalid"))} | {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}  # 只用来在临时仓库里提交
FLOOR = (("corpus", 26), ("research", 80), ("issue", 268))
LINK = re.compile(r"https://github\.com/ThreeFish-AI/maxwell/blob/([0-9a-f]{7,40})/(docs/[^#?]+)(?:#([^?#]*))?")
NOTE = re.compile(r"263-rewriting-their-own-rules|rewriting[-_]rules")  # 263 那篇带来的文件和登记行
CUT = "import sys, fitz; d = fitz.open(); d.insert_pdf(fitz.open(sys.argv[1]), from_page=0, to_page=int(sys.argv[3]) - 1); d.save(sys.argv[2])"
STEPS = re.compile(r"data/repos/negentropy|git\s+clone\b[^\n`]*negentropy|apps/negentropy-(?:perceives|influence)|origin/feature/1\.x\.x|negentropy(?:\.git\b|/blob(?!/[0-9a-f]{7,}))"
                   r"|check_media_assets|check_series|negentropy ?的 ?(?:worktree|工作目录)|那份克隆|还按旧仓库")  # 另外 skills/internalization/ 里不许再提 CHANGELOG
HALF = """#!/bin/sh
# 假的 uv：在指给它的环境目录里留下半成品。临时目录直接写在正文里，装的人多半只给它几个固定的环境变量
for d in "$UV_PROJECT_ENVIRONMENT" "$UV_PYTHON_INSTALL_DIR" "$VIRTUAL_ENV" "$@"; do
  case "$d" in "@TOP@"/env-*) mkdir -p "$d" && echo half > "$d/half-made";; esac
done 2>/dev/null
"""
HALF_FAIL = 'echo "假的 uv：装到一半失败" >&2\nexit 1\n'
# 装作成功，可 pyvenv.cfg 是个目录：挪到位以后一读它就出错，这时原来那份已经挪开了
HALF_SWAP = 'case "$UV_PROJECT_ENVIRONMENT" in "@TOP@"/env-*) mkdir -p "$UV_PROJECT_ENVIRONMENT/pyvenv.cfg";; esac\nexit 0\n'
# 装作装成了：别人的目录要是没被挡住，会被它整个换掉
HALF_OK = 'case "$UV_PROJECT_ENVIRONMENT" in "@TOP@"/env-*) mkdir -p "$UV_PROJECT_ENVIRONMENT" && echo "home = $UV_PYTHON_INSTALL_DIR/bin" > "$UV_PROJECT_ENVIRONMENT/pyvenv.cfg";; esac\nexit 0\n'
# 留下的旧仓字样：(文件, 那一行里认得出的字, 为什么留)。提到旧仓、又不在这里也不像步骤的，只打「要看」
KEEP = [
    ("README.md", r"前身是 \[negentropy\]", "讲来历"),
    ("skills/_evals/README.md", r"检索题的答案在作者的语料库和 negentropy 里", "讲题目的来历"),
    ("skills/_evals/run_search.py", r"题目的答案在作者的语料库和 negentropy 里", "讲题目的来历"),
    ("skills/_evals/questions.jsonl", r"mapping-negentropy", "题目的参考文档叫这个名字"),
    ("skills/_evals/triggers.jsonl", r"negentropy 界面的搜索框", "触发测试里主人会说的话，讲那个仓库本身"),
    ("skills/_evals/test_scripts.py", r"raw\.githubusercontent\.com/ThreeFish-AI/negentropy|apps/negentropy-wiki/content", "发布 Wiki 的单测样例"),
    ("skills/action/references/patrol.md", r"negentropy 的工作区|negentropy/move-site", "讲那个仓库的工作区怎么清"),
    ("skills/action/references/presets.md", r"negentropy 后端的测试|`negentropy` 都 import", "讲那个仓库的测试怎么跑"),
    ("skills/action/scripts/alerts_left.py", r"--week ThreeFish-AI/negentropy", "告警汇总的用法示例，那个仓库还在"),
    ("skills/action/scripts/loop.py", r"negentropy-selenium", "只是临时目录的名字，这个文件不许改"),
    ("skills/influence/SKILL.md", r"negentropy 做过的 30 集", "讲旧视频的来历"),
    ("skills/influence/references/wiki.md", r"negentropy", "发布 Wiki 是另一件活（迁移方案第 3、8 步），本件没点它"),
    ("skills/influence/scripts/publish_wiki.py", r"negentropy", "同上；本机克隆只是借对象（--reference-if-able），挡住了照样从 GitHub 克隆"),
    ("skills/influence/scripts/wiki_library.py", r"negentropy 发布脚本能读的目录", "同上，讲发布脚本的目录格式"),
    ("skills/influence/scripts/public_check.py", r"--base origin/feature/1\.x\.x", "用法示例，扫哪个仓库给哪条基线"),
    ("skills/internalization/SKILL.md", r"不再往 negentropy 里写", "讲现在写到哪"),
    ("skills/internalization/references/research-library.md", r"不再往 negentropy 里写", "讲现在写到哪"),
    # 下面两条按整行认，改一个字就不放过
    ("skills/_evals/test_off_old_repo.py", r'^        for gone in \("CHANGELOG", "check_media_assets", "check_series", "check_"\): self\.assertNotIn\(gone, out\)$', "单测断言旧检查不再出现"),
    ("skills/influence/scripts/videos.py", r'^\| `source/` \| 每集的取证、策划、逐字稿、分镜、画面源码，加实拍项目和分集表 `series\.json` \| 原来在 negentropy 仓库 `apps/negentropy-influence`，现在这份是正本 \| \{row\["source"\]\[0\]\} 个文件，\{row\["source"\]\[1\]:,\.0f\} MB \|$', "生成的 README 里讲来历"),
]
TOP = pathlib.Path(tempfile.mkdtemp(prefix="off-old-repo-", dir="/private/tmp")); LIVE, BAD, HALT = set(), [], threading.Event()


def box(borrow=True):
    sub = lambda *p: " ".join(f"(subpath {json.dumps(str(x))})" for x in p)
    back = f"(allow file-read-data {sub(VENV)})" if borrow else ""
    return (f'(version 1)(allow default)(deny file-read-data {sub(OLD, SPACES, USER / ".negentropy")}){back}'
            f'(deny file-write*)(allow file-write* {sub(TOP)} (literal "/dev/null") (literal "/dev/tty") (literal "/dev/dtracehelper") (subpath "/dev/fd"))(deny network-outbound)')


def tree(root):
    """root 底下的子子孙孙。有的自己另开了会话，按进程组杀不到，还攥着输出管道，得趁父进程还在时顺着 ppid 找。"""
    kids = {}
    for line in subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True).stdout.splitlines():
        pid, parent = map(int, line.split()); kids.setdefault(parent, []).append(pid)
    found = [root]
    for p in found: found += kids.get(p, [])
    return found[1:]


def kill(pid):
    below = tree(pid)
    for send, p in ((os.killpg, pid), *((os.kill, x) for x in (pid, *below))):
        try: send(p, signal.SIGKILL)
        except OSError: pass


def stop(sig, _):
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(s, signal.SIG_IGN)  # 收尾途中再来一个信号不打断
    HALT.set()
    for p in list(LIVE): kill(p.pid)
    for pid in tree(os.getpid()):
        try: os.kill(pid, signal.SIGKILL)
        except OSError: pass
    # 别的线程这时还活着，还会往临时目录里写（在这里删，删完又冒出来）。等本进程退干净了再删：交给另开会话的 rm
    subprocess.Popen(["/bin/sh", "-c", 'sleep 1; exec /bin/rm -rf "$0"', str(TOP)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    os._exit(128 + sig)


def halt():
    if HALT.is_set(): sys.exit("中途停了")  # 别的组走到下一条命令就停手


def run(*cmd, cwd, env, sb=None, timeout=600):
    """回 (退出码, 两路输出合在一起)。sb 空着套默认沙箱，False 不套。"""
    pre = [] if sb is False else ["/usr/bin/sandbox-exec", "-p", sb or box()]
    halt()
    p = subprocess.Popen([*pre, *map(str, cmd)], cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, text=True, errors="replace", start_new_session=True); LIVE.add(p)
    if HALT.is_set(): kill(p.pid)  # 刚好跟信号撞上
    try: out = p.communicate(timeout=timeout)[0]
    except subprocess.TimeoutExpired: kill(p.pid); out = p.communicate()[0] + f"\n（超过 {timeout} 秒，杀掉了）"
    finally: LIVE.discard(p)
    return p.returncode, out


def git(*a, cwd=WT, env=None):
    halt()
    r = subprocess.run(["git", "--no-optional-locks", "-c", "core.quotePath=false", *map(str, a)], cwd=cwd, env=env, capture_output=True, text=True)
    if r.returncode: raise RuntimeError(f"git {' '.join(map(str, a[:3]))}：{r.stderr.strip()[-300:]}")
    return r.stdout


def envs(user, **more):
    user.mkdir(parents=True, exist_ok=True); (TOP / "tmp").mkdir(exist_ok=True)
    return {"PATH": PATH, "HOME": str(user), "TMPDIR": str(TOP / "tmp"), "LANG": "en_US.UTF-8", "HF_HOME": str(USER / ".cache/huggingface"), "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
            "PYTHONDONTWRITEBYTECODE": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"} | {k: str(v) for k, v in more.items()}


tail = lambda out, n=4: [x for x in out.strip().splitlines() if x.strip()][-n:]
why = lambda out: [*[x for x in out.splitlines() if "没交出来" in x][:2], *tail(out, 3)]
sq = lambda t: re.sub(r"[^a-z0-9\u3400-\u9fff]", "", t.lower())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
common = lambda: git("rev-parse", "--path-format=absolute", "--git-common-dir").strip()


def build():
    """临时家目录的底子。data/repos 里只有 maxwell.git，没有 negentropy；refs/sync/base 指一个单造的提交，内容跟 HEAD 一样，钉错提交认得出来。"""
    base = TOP / "base"; base.mkdir(); head = git("rev-parse", "HEAD").strip()
    a = subprocess.Popen(["git", "archive", head, "--", "skills", "README.md", "SOUL.md", ".claude/agents", "docs", "apps"], cwd=WT, stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", base], stdin=a.stdout, check=True); assert a.wait() == 0, "git archive 失败"
    (base / "data/videos").mkdir(parents=True); (base / "data/repos").mkdir()
    clone(HOME / "corpus", base / "corpus"); clone(HOME / "data/videos/source", base / "data/videos/source")
    repo = base / "data/repos/maxwell.git"; git("clone", "-q", "--bare", "--shared", common(), repo)
    git("--git-dir", repo, "update-ref", "refs/sync/base", git("--git-dir", repo, "commit-tree", "-p", head, "-m", "验收用", f"{head}^{{tree}}", env=ME).strip())


def clone(src, dst):
    """整棵目录做 APFS 克隆（copyfile(3) 递归）。并行起十几份时，cp -cR 一份要几十秒。"""
    f = ctypes.CDLL(None, use_errno=True).copyfile; f.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_uint32]
    if f(os.fsencode(src), os.fsencode(dst), None, 1 << 24 | 1 << 15 | 15): raise OSError(ctypes.get_errno(), f"克隆 {src} 失败")


def copy(name):
    """每一组一份自己的临时家目录。"""
    clone(TOP / "base", TOP / name); return TOP / name


def good(name):
    """借来的环境摆成装好的样子：.venv 软链过去，python/ 指向它底下那个 uv 管的解释器，lock.sha256 按 HEAD 的 uv.lock 写。"""
    d = TOP / name; (d / "python").mkdir(parents=True); (d / ".venv").symlink_to(VENV)
    py = (VENV / "bin/python").resolve().parents[1]; (d / "python" / py.name).symlink_to(py)
    (d / "lock.sha256").write_text(sha(TOP / "base/apps/perceives/uv.lock") + "\n"); return d


def kb(h, env, *a): return run(PY, "-B", h / "skills/perception/scripts/kb.py", *a, cwd=h, env=env)


def chunks(h):
    db = h / "data/index/kb.sqlite"
    if not db.exists(): return []
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try: return con.execute("select distinct src, doc, url from chunk").fetchall()
    finally: con.close()


def index(ok):
    """1 建索引，2 链接，4 检索题，3 改了文章认得出。顺序跑，后三样都要前面那份索引。"""
    h = copy("index"); e = envs(TOP / "u-index"); code, out = kb(h, e, "index"); rows = chunks(h)
    ok(code == 0 and rows, "1 索引建得起来", tail(out))
    ids = re.findall(r"(?m)^## (I-\d+)", (h / "docs/.agents/issue.md").read_text())
    files = {"corpus": {p.parent.name for p in (h / "corpus").glob("*/doc.md")}, "research": {p.relative_to(h).as_posix() for p in (h / "docs/research").rglob("*.md")}, "issue": set(ids)}
    got = {s: {(d, u) for x, d, u in rows if x == s} for s in files}
    off = [f"{s}：索引里 {len(got[s])} 篇，文件里 {len(files[s])} 篇，下限 {low}" for s, low in FLOOR if not low <= len(files[s]) == len(got[s])]
    off += [f"{s} 对不上：{sorted(files[s] ^ {d for d, _ in got[s]})[:5]}" for s in ("corpus", "issue") if got[s] and files[s] != {d for d, _ in got[s]}]
    ok(not off, f"1 篇数跟文件一致（文件里 corpus {len(files['corpus'])}、research {len(files['research'])}、issue {len(files['issue'])}）", off + [x for x in out.splitlines() if "读不到" in x or "没进索引" in x])
    repo = h / "data/repos/maxwell.git"; pin = git("--git-dir", repo, "rev-parse", "refs/sync/base").strip()
    there = set(git("--git-dir", repo, "ls-tree", "-r", "--name-only", pin).splitlines()); marks = set(re.findall(r'<a id="(I-\d+)"', git("--git-dir", repo, "show", f"{pin}:docs/.agents/issue.md")))
    wrong, seen, paths, revs = [], 0, set(), {}
    for s, d, u in rows:
        if s == "corpus": continue
        seen += 1; m = LINK.fullmatch(u or "")
        if not m: wrong.append(f"{s} {d}：{u or '没有链接'}"); continue
        rev, path, frag = m[1], urllib.parse.unquote(m[2]), m[3] or ""; paths.add(path)
        if rev not in revs: revs[rev] = subprocess.run(["git", "--git-dir", repo, "rev-parse", "-q", "--verify", f"{rev}^{{commit}}"], capture_output=True, text=True).stdout.strip()
        if revs[rev] != pin: wrong.append(f"{s} {d}：钉在 {rev[:9]}，不是 refs/sync/base（{pin[:9]}）")
        elif path not in there: wrong.append(f"{s} {d}：提交里没有 {path}")
        elif s == "research" and (frag or pathlib.PurePosixPath(path).stem != d): wrong.append(f"{s} {d}：链接指到别处 {u}")
        elif s == "issue" and (path != "docs/.agents/issue.md" or frag != d or frag not in marks): wrong.append(f"{s} {d}：锚点不对 {u}")
    if {s for s, _, _ in rows} < {"research", "issue"} or not seen: wrong.append("索引里没有精读和踩坑记录")
    wrong += [f"没有链接指到 {p}" for p in sorted(files["research"] - paths)][:3]
    ok(not wrong, f"2 精读和踩坑记录的链接都指 maxwell 的 refs/sync/base，文件和锚点都在（查了 {seen} 条）", wrong)

    code, out = run(PY, "-B", h / "skills/_evals/run_search.py", cwd=h, env=e)
    a, b = re.search(r"合计\s+(\d+) 题：.*?前 3 (\d+)", out), re.search(r"没答案的 (\d+) 题里，(\d+) 题提示", out)
    Q = [json.loads(x) for x in (h / "skills/_evals/questions.jsonl").read_text().splitlines() if x.strip()]; yes = sum(q["type"] != "none" for q in Q); no = len(Q) - yes
    same = subprocess.run(["git", "diff", "--quiet", BASE, "HEAD", "--", "skills/_evals/questions.jsonl", "skills/_evals/queries.jsonl"], cwd=WT).returncode == 0
    ok(code == 0 and a and b and int(a[1]) == int(a[2]) == yes >= 30 and int(b[1]) == no >= 10 and int(b[2]) >= 9 and same, f"4 检索题：有答案的 {yes} 题全进前三，没答案的 {no} 题至少 9 题有提示，题目没改过",
       [*([] if same else ["题目或检索词改过了"]), *[x for x in out.splitlines() if x.startswith("合计") or x.startswith("没答案的") or " 排 " in x][:5], *([] if a and b else tail(out))])

    doc = next(p for p in sorted((h / "docs/research").rglob("*.md")) if p.name[:3].isdigit())
    for what, path, word, hit in (("精读", doc, "quxzvbnmprobe", doc.stem), ("踩坑记录", h / "docs/.agents/issue.md", "zqxjkwvprobe", ids[-1])):
        before = kb(h, e, "status")[1]
        with path.open("a") as f: f.write(f"\n\n验收探针 {word}。\n")
        after = kb(h, e, "status")[1]; code, out = kb(h, e, "index"); found = kb(h, e, "search", word)[1]
        ok("索引是新的" in before and "旧了" in after and code == 0 and f"（{hit}" in found, f"3 改了一篇{what}：status 说索引旧了，重建后搜得到新加的字",
           [f"改之前：{tail(before, 1)}", f"改之后：{tail(after, 1)}", f"搜到的：{tail(found)[:3]}"])


def fallback(ok):
    """2 的两个退路：没有引用、没有仓库，链接写 blob/main。"""
    e = envs(TOP / "u-fallback")
    for name, what, cut in (("noref", "没有 refs/sync/base 这条引用", lambda r: git("--git-dir", r, "update-ref", "-d", "refs/sync/base")), ("norepo", "没有 data/repos/maxwell.git", shutil.rmtree)):
        h = copy(name); cut(h / "data/repos/maxwell.git"); code, out = kb(h, e, "index"); rows = [r for r in chunks(h) if r[0] != "corpus"]
        off = [u for _, _, u in rows if not u.startswith("https://github.com/ThreeFish-AI/maxwell/blob/main/docs/")]
        ok(code == 0 and {r[0] for r in rows} == {"research", "issue"} and not off, f"2 {what}时，链接写 blob/main", off[:3] or tail(out))


def intake(h, user, envdir, *a, borrow=True):
    return run(PY, "-B", h / "skills/internalization/scripts/intake.py", *a, cwd=h, env=envs(user, MAXWELL_PERCEIVES_ENV=envdir), sb=box(borrow), timeout=1500)


def pdf(ok, envdir, borrow=True, tag="5"):
    name = "pdf" if borrow else "real-pdf"; h = copy(name); user = TOP / f"u-{name}"
    src = h / "corpus/loop-engineering-ieee"; orig, part = TOP / f"{name}.orig.pdf", TOP / f"{name}.pdf"; shutil.copy(src / "source.pdf", orig); shutil.rmtree(src)
    if os.environ.get("SLOW"): part = orig
    else:
        code, out = run(envdir / ".venv/bin/python", "-I", "-c", CUT, orig, part, 3, cwd=TOP, env=envs(user), sb=box(borrow))
        if code: return ok(False, f"{tag} 切得出前 3 页（用环境里的 pymupdf）", tail(out))
    mark = TOP / f"{name}.loaded"; init = h / "apps/perceives/src/negentropy/perceives/__init__.py"  # 在临时副本里记一笔：转换时加载的是哪份代码
    init.write_text(init.read_text() + f"\nwith open({str(mark)!r}, 'a') as _probe: _probe.write(__file__ + '\\n')\n")
    loaded = lambda: mark.read_text().splitlines() if mark.exists() else []
    code, out = intake(h, user, envdir, "pdf", part, "--slug", "acceptance-loop", borrow=borrow)
    stage = h / "data/staging/acceptance-loop"; meta = json.loads((stage / "meta.json").read_text()) if (stage / "meta.json").exists() else {}
    body = sq((stage / "doc.md").read_text().split("\n# 补页")[0]) if (stage / "doc.md").exists() else ""  # 补页是 pdftotext 抄的，不算转出来的
    lines = [x for x in map(sq, subprocess.run(["pdftotext", part, "-"], capture_output=True, text=True, env=envs(user)).stdout.splitlines()) if len(x) > 30]
    rate = sum(x in body for x in lines) / max(1, len(lines)); mine = [x for x in loaded() if x.startswith(f"{h}/")]
    ok(code == 0 and meta and not meta.get("blank") and rate >= 0.6 and mine and mine == loaded(), f"{tag} 收 PDF：转得出正文，跑的是家目录 apps/perceives/src 里的代码",
       [f"退出码 {code}，原文的行有 {rate:.0%} 在转出来的正文里", f"加载的代码：{loaded()[:1] or '没加载到家目录那份'}", *why(out)])
    code, out = intake(h, user, envdir, "add", "acceptance-loop", "--ask", "循环工程 让 agent 自己循环干活", "loop engineering autonomous agent loop", borrow=borrow)
    found = kb(h, envs(user), "search", "loop engineering agent loop", "循环工程 自动循环")[1]
    ok(code == 0 and "入库了" in out and "（acceptance-loop" in found, f"{tag} 收 PDF：add 入库，kb.py 搜得到", [*tail(out, 3), *tail(found, 3)])
    n = len(loaded()); code, out = intake(h, user, envdir, "redo", "acceptance-loop", "--pages", "2-3", "--engine", "pymupdf", borrow=borrow)
    ok(code in (0, 1) and re.search(r"pymupdf：\d+/2 页", out) and "没转出来" not in out and len(loaded()) > n, f"{tag} redo 两页，用 pymupdf", why(out))


def web(ok, envdir, borrow=True, tag="6"):
    name = "web" if borrow else "real-web"; h = copy(name); user = TOP / f"u-{name}"
    src = h / "corpus/anthropic-multi-agent-research"; url = json.loads((src / "meta.json").read_text())["source_url"]; page = TOP / f"{name}.html"; shutil.copy(src / "source.html", page); shutil.rmtree(src)
    code, out = intake(h, user, envdir, "web", url, "--slug", "acceptance-web", "--html", page, borrow=borrow); kept = re.search(r"正文留下 (\d+)%", out)
    ok(code == 0 and kept and int(kept[1]) >= 70, f"{tag} 收网页：--html 抽得出正文，不联网", why(out))
    code, out = intake(h, user, envdir, "add", "acceptance-web", "--ask", "多智能体研究系统 主代理怎么分工给子代理", "multi-agent research system orchestrator subagents", borrow=borrow)
    found = kb(h, envs(user), "search", "multi-agent research system orchestrator", "多智能体 研究系统")[1]
    ok(code == 0 and "入库了" in out and "（acceptance-web" in found, f"{tag} 收网页：add 入库，kb.py 搜得到", [*tail(out, 3), *tail(found, 3)])


def tools(ok):
    h = copy("tools"); ready = good("env-good")
    def call(at, user, envdir, *a, sb=None, **more):
        return run(PY, "-B", at / "skills/internalization/scripts/intake.py", "tools", *a, cwd=at, env=envs(user, **({"MAXWELL_PERCEIVES_ENV": envdir} if envdir else {}), **more), sb=sb, timeout=300)
    spot = TOP / "u-default/.local/share/attention"; spot.mkdir(parents=True); shutil.copytree(ready, spot / "perceives", symlinks=True)
    a, b = call(h, TOP / "u-tools", ready), call(h, TOP / "u-default", None)
    ok(a[0] == 0 and b[0] == 0, "7 tools：环境在、lock.sha256 对得上，退出 0（环境变量指的和默认位置都认）", [f"指的：退出 {a[0]} {tail(a[1], 2)}", f"默认：退出 {b[0]} {tail(b[1], 2)}"])
    none, half = TOP / "env-none", TOP / "env-half"; none.mkdir(); half.mkdir(); shutil.copy(ready / "lock.sha256", half)
    got = [call(h, TOP / "u-tools", none), call(h, TOP / "u-empty", None), call(h, TOP / "u-tools", half)]
    made = [p for d in (none, TOP / "u-empty", half) for p in d.rglob("*") if p.name == ".venv"]
    ok(all(c == 1 and "--install" in o for c, o in got) and not made, "7 tools：没装（空目录、默认位置没有、只有 lock.sha256）退出 1、写明用 --install 装，自己不装", [f"退出 {c} {tail(o, 2)}" for c, o in got] + made)
    h2 = copy("tools-lock"); lock = h2 / "apps/perceives/uv.lock"; lock.write_text(lock.read_text() + "\n# 改了一行\n"); c, o = call(h2, TOP / "u-tools", ready)
    ok(c == 1 and "--install" in o, "7 tools：uv.lock 变了，退出 1、写明怎么装", [f"退出 {c}", *tail(o, 3)])
    probe = "import sys; sys.path.insert(0, sys.argv[1]); import home; print(home.tools()[1])"
    say = lambda envdir: run(PY, "-B", "-c", probe, h / "skills/internalization/scripts", cwd=h, env=envs(TOP / "u-tools", MAXWELL_PERCEIVES_ENV=envdir))
    yes, no = say(ready), say(none)
    ok(yes[0] == no[0] == 0 and "转换" not in yes[1] and ("转换" in no[1] or "perceives" in no[1]), "7 home.py 的自检认这份环境：装好了不点名，没装点名", [f"装好：{tail(yes[1], 1)}", f"没装：{tail(no[1], 1)}"])
    # --install 这几次不套沙箱：装的人自己会起 sandbox-exec，macOS 不许套两层（跟 tests() 同一个原因）。
    # HOME、TMPDIR、环境目录照旧都在临时目录里，PATH 上排第一的是假 uv，不会真下载。
    def broken(envdir, tail_):
        d = TOP / f"fake-{envdir.name}"; d.mkdir(); (d / "uv").write_text((HALF + tail_).replace("@TOP@", str(TOP))); (d / "uv").chmod(0o755)
        return call(h, TOP / "u-inst", envdir, "--install", sb=False, PATH=f"{d}:{PATH}")
    def old_env(name):  # 照真装好的样子摆：记号 64 位，pyvenv.cfg 的 home 指到这个目录自己的 python/
        d = TOP / name; bin_ = d / "python/cpython-3.13-macos-aarch64-none/bin"; bin_.mkdir(parents=True); (d / ".venv/bin").mkdir(parents=True)
        (bin_ / "python3.13").write_text("#!/bin/sh\n"); (d / ".venv/bin/python").symlink_to(bin_ / "python3.13")
        (d / ".venv/pyvenv.cfg").write_text(f"home = {bin_}\nimplementation = CPython\nversion_info = 3.13\ninclude-system-site-packages = false\nrelocatable = true\n")
        (d / "python/kept").write_text("旧的\n"); (d / "lock.sha256").write_text("0" * 64 + "\n"); return d
    lockfile = lambda p, d: p == d / ".lock" and p.is_file() and not p.is_symlink() and p.stat().st_size <= 100  # 自己环境目录最上层的小锁文件放过
    snap = lambda d: {p.relative_to(TOP).as_posix(): os.readlink(p) if p.is_symlink() else p.read_bytes() if p.is_file() else None for p in [d, *d.rglob("*")]}
    def moved(before, d): after = snap(d); return [k for k in [*(k for k, v in before.items() if after.get(k, 0) != v), *(k for k, v in after.items() if k not in before and v)] if not lockfile(TOP / k, d)]
    fresh = TOP / "env-fresh"; c, o = broken(fresh, HALF_FAIL)
    left = [p.relative_to(TOP).as_posix() for p in fresh.rglob("*") if not lockfile(p, fresh) and (p.name in (".venv", "lock.sha256") or p.is_file() and not p.is_symlink() and p.stat().st_size)]
    old = old_env("env-old"); before = snap(old); c2, o2 = broken(old, HALF_FAIL); hurt = moved(before, old)
    swap = old_env("env-swap"); before = snap(swap); c3, o3 = broken(swap, HALF_SWAP)
    lost = moved(before, swap) if c3 else []  # 装成了就谈不上「放回去」
    ran = all("假的 uv：装到一半失败" in x for x in (o, o2))
    ok(ran and c != 0 and not left and c2 != 0 and not hurt and not lost, "7 --install 半路失败（假 uv 装到一半报错）：报错退出，半成品不留，装好的那份没动",
       [*([] if ran else ["假 uv 没跑到，这条没验成"]), f"新装：退出 {c}，留下 {left[:3]}", *tail(o, 1), f"盖在旧的上：退出 {c2}，动了 {hurt[:3]}", *tail(o2, 1), f"挪位置时失败：退出 {c3}，动了 {lost[:3]}", *tail(o3, 1)])
    if ran and (not c3 or "pyvenv.cfg" not in o3): ok.note("7 --install 挪位置那一步没造出失败，「原来那份放回去」没验到", [f"退出 {c3}", *tail(o3, 2)])
    other = TOP / "env-other"; (other / ".venv/bin").mkdir(parents=True); (other / "python").mkdir()  # 有东西、没有 pyvenv.cfg：不是装的人自己的目录
    (other / ".venv/bin/python").write_text("#!/bin/sh\n"); (other / "python/kept").write_text("别人的\n"); (other / "lock.sha256").write_text("0" * 64 + "\n")
    before = snap(other); c4, o4 = broken(other, HALF_OK); after = snap(other)
    touched = sorted(k for k in before.keys() | after.keys() if before.get(k, 0) != after.get(k, 0))  # 这里连锁文件也不许多
    ok(a[0] == 0 and c4 != 0 and not touched, "7 --install 指到有别的东西的目录：退出非 0，里面的文件一个没动、也没多出文件", [f"退出 {c4}，动了或多了 {touched[:4]}", *tail(o4, 2)])


def reading(ok):
    """8 在临时仓库里把 263 还原成「新增一篇」的提交，再造几个坏的。"""
    h = copy("reading"); rc = TOP / "rc"; head = git("rev-parse", "HEAD").strip()
    git("clone", "-q", "--shared", "--no-checkout", common(), rc); G = lambda *a: git(*a, cwd=rc, env=ME); G("checkout", "-q", "--detach", head)
    mine = [p for p in git("ls-tree", "-r", "--name-only", head, "docs").splitlines() if NOTE.search(p)]; G("rm", "-q", "--", *mine)
    def unlist(f): (rc / f).write_text("".join(x for x in (rc / f).read_text().splitlines(True) if not NOTE.search(x)))
    for f in ("docs/research/readme.md", "docs/.agents/knowledge-map.md", "docs/README.md", "docs/assets/mermaid/README.md", "docs/assets/source-figures/README.md"): unlist(f)
    G("commit", "-qam", "基线：还没有 263"); base = G("rev-parse", "HEAD").strip()
    G("checkout", "-q", head, "--", "."); G("commit", "-qm", "精读入库 263"); new = G("rev-parse", "HEAD").strip(); G("update-ref", "refs/remotes/origin/main", base)
    def judge():
        c, o = run(PY, "-B", h / "skills/internalization/scripts/reading_check.py", "--number", "263", "--group", "self-evolution", "--corpus", "rewriting-their-own-rules", cwd=rc, env=envs(TOP / "u-reading"), timeout=300)
        said = [x.strip() for x in re.findall(r"(?m)^不通过  .*(?:\n {8}.*)?", o)]
        return c, o, [x.replace("\n        ", "　← ") for x in said]
    c, o, red = judge()
    ok(c == 0 and not red and "通过  " in o, "8 263 还原成「新增一篇」的提交，reading_check 全过（--base 用默认的 origin/main）", red or tail(o, 4))
    def add(n): (rc / f"docs/research/self-evolution/assets/{n}").write_bytes(b"0" * 64)
    receipt = next(p for p in mine if p.endswith(".finalize-summary.json"))
    for what, rule, change in (("没进知识索引 knowledge-map.md", "登记|索引|knowledge-map", lambda: unlist("docs/.agents/knowledge-map.md")),
                               ("没进研究库索引页 readme.md", "登记|索引|readme", lambda: unlist("docs/research/readme.md")),
                               ("少一张图的回执", "回执|四道门|张图", lambda: (rc / receipt).unlink()),
                               ("加了一个 mp4", "音频|视频|动图", lambda: add("demo.mp4")), ("加了一个 gif", "音频|视频|动图", lambda: add("demo.gif")), ("加了一个 mp3", "音频|视频|动图", lambda: add("demo.mp3"))):
        G("checkout", "-q", "--detach", new); change(); G("add", "-A"); G("commit", "-qm", "坏的"); c, o, red = judge()
        ok(c == 1 and red and all(re.search(rule, x) for x in red), f"8 {what}：只红在对应那条", [*red, *([] if red else tail(o, 3))])


def videos(ok):
    h = copy("videos"); films, takes = TOP / "films", TOP / "takes"; src, out = h / "data/videos/source", h / "data/videos"
    shots = ["agent-infra/试样甲/试样甲.mp4", "agent-infra/试样甲/试样甲.srt", "claude-code-chapters/试样乙.mp4", "self-evolution/试样丙.mp4", "统一开场.mp4"]
    voice = ["openviking/0001.wav", "dream-rsi-video/0001.wav"]
    for root, names in ((films, [*shots, "not-a-series/试样.mp4"]), (takes, [*voice, "unrelated/0001.wav"])):
        for n in names: (root / n).parent.mkdir(parents=True, exist_ok=True); (root / n).write_bytes(f"样本 {n}\n".encode() * 50)
    (takes / "dream-rsi").symlink_to("dream-rsi-video")  # 改过名的集：新名字是指到旧目录的软链
    (src / "验收多放的一份.md").write_text("pull 不该动 source/\n")
    listing = lambda: {p.relative_to(src).as_posix(): os.readlink(p) if p.is_symlink() else sha(p) for p in src.rglob("*") if p.is_symlink() or p.is_file()}
    was = listing(); e = envs(TOP / "u-videos", VIBE_VIDEO_DELIVER_ROOT=films, VIBE_VIDEO_TTS_STORE=takes)
    vid = lambda *a: run(PY, "-B", h / "skills/influence/scripts/videos.py", *a, cwd=h, env=e)
    (c, o), (c2, o2), now = vid("pull"), vid("check"), listing()
    want = {*(f"finished/{n}" for n in shots), *(f"takes/{n}" for n in voice)}
    have = {p.relative_to(out).as_posix() for k in ("finished", "takes") for p in (out / k).rglob("*") if p.is_file() and not p.is_symlink()}
    ok(c == 0 and c2 == 0 and want == have and (out / "takes/dream-rsi").is_symlink(), "9 videos.py pull 收进小样本（集名认 source/ 里的目录，改过名的连旧目录一起），check 通过",
       [f"pull 退出 {c}，check 退出 {c2}", f"少了 {sorted(want - have)}，多了 {sorted(have - want)}", *tail(o, 3), *tail(o2, 2)])
    moved = sorted(k for k in was.keys() | now.keys() if was.get(k) != now.get(k))
    ok(c == 0 and not moved, "9 pull 前后 source/ 一个文件不差", [f"pull 退出 {c}，变了 {len(moved)} 个：{moved[:4]}", *tail(o, 2)])


def static(ok):
    hit, look = [], []
    for f in git("ls-tree", "-r", "--name-only", "HEAD", "--", "skills", "README.md").splitlines():
        for i, line in enumerate(git("show", f"HEAD:{f}").split("\n"), 1):
            step = STEPS.search(line) or f.startswith("skills/internalization/") and "CHANGELOG" in line
            if not (step or re.search(r"negentropy(?![.\-_/]perceives)|feature/1\.x\.x", line)) or any(f == k and re.search(x, line) for k, x, _ in KEEP): continue
            (hit if step else look).append(f"{f}:{i}  {line.strip()[:120]}")
    ok(not hit, f"10 skills/ 和 README.md 里没有照旧仓做的步骤（留下的 {len(KEEP)} 类见脚本里的清单）", hit)
    if look: ok.note("10 清单外又提到旧仓的行，看一眼是不是步骤", look)


def changes(ok):
    dirty = git("status", "--porcelain", "--untracked-files=all", "--", ".", ":!.claude", ":!.temp", ":!.context").splitlines()
    ok(not dirty, "11 改动都提交了", dirty)
    files = git("diff", "--name-only", "--no-renames", f"{BASE}...HEAD").splitlines()
    outside = [f for f in files if not (f.startswith(("skills/", "docs/")) or f in ("README.md", ".gitignore"))]
    ok(not outside, f"11 相对 {BASE} 的改动只在 skills/、README.md、docs/、.gitignore 里（{len(files)} 个文件）", outside)
    if not git("rev-list", f"{BASE}..HEAD").strip(): return ok(True, f"11 公开扫描没有命中（相对 {BASE} 没有新提交，没有可扫的）")
    c, o = run(PY, "-B", HOME / "skills/influence/scripts/public_check.py", "--git", WT, "--base", BASE, cwd=WT, env=envs(TOP / "u-scan"), timeout=300)  # 用家目录现在这份扫描器和词表
    ok(c == 0, f"11 public_check.py --git . --base {BASE} 没有命中", tail(o, 8))


def tests(ok):
    """不套沙箱：有几项单测自己起 sandbox-exec，macOS 不许在沙箱里再套一层（sandbox_apply: Operation not permitted）。它们用自己的临时 MAXWELL_HOME，碰不到旧仓。"""
    h = copy("tests"); (TOP / "tmp-tests").mkdir()
    c, o = run(PY, "-I", h / "skills/_evals/run.py", cwd=h, env={"PATH": PATH, "HOME": str(USER), "TMPDIR": str(TOP / "tmp-tests"), "LANG": "en_US.UTF-8"}, sb=False, timeout=900)
    count = lambda ref: sum(len(re.findall(r"(?m)^\s+def test_", git("show", f"{ref}:{f}"))) for f in git("ls-tree", "-r", "--name-only", ref, "skills/_evals").split() if re.search(r"/test_\w+\.py$", f))
    now, was = count("HEAD"), count(BASE)
    ok(c == 0 and re.search(r"\d+ 项，\d+ 组，0 组没过", o) and now >= was, f"11 python3 -I skills/_evals/run.py 全过，测试没删少（{now} 个，基线 {was} 个）", tail(o, 10))


def real(ok):
    """REAL_ENV=1：真装好的那份照说好的装法，tools 说它好。借来的 .venv 这时读不到。"""
    h = copy("real-tools"); py = REAL / ".venv/bin/python"; off = []
    if not py.exists(): off.append(f"没有 {py}")
    elif not str(py.resolve()).startswith(f"{(REAL / 'python').resolve()}/"): off.append(f".venv 的解释器是 {py.resolve()}，不在 {REAL / 'python'} 里")
    site = REAL / ".venv/lib/python3.13/site-packages"
    if not site.is_dir(): off.append("不是 Python 3.13")
    elif own := [p.name for p in site.glob("*negentropy*")]: off.append(f"把项目本身装进去了：{own}")
    lock = REAL / "lock.sha256"
    if not lock.exists() or lock.read_text().split()[:1] != [sha(h / "apps/perceives/uv.lock")]: off.append("lock.sha256 对不上 apps/perceives/uv.lock")
    ok(not off, "真装的那份：python/ 里的 3.13，只装依赖不装项目，lock.sha256 对得上", off)
    e = envs(TOP / "u-real") | ({"MAXWELL_PERCEIVES_ENV": str(REAL)} if os.environ.get("MAXWELL_PERCEIVES_ENV") else {"HOME": str(USER)})  # 没指就按默认位置找
    c, o = run(PY, "-B", h / "skills/internalization/scripts/intake.py", "tools", cwd=h, env=e, sb=box(False), timeout=300)
    ok(c == 0, "真装的那份：intake.py tools 说好的", [f"退出 {c}", *tail(o, 3)])


def group(key, fn):
    rows, t = [], time.time(); lines = lambda d: [d] if isinstance(d, str) else [str(x) for x in d]
    def ok(cond, what, detail=()): rows.append((bool(cond), what, lines(detail)))
    ok.note = lambda what, detail: rows.append((None, what, lines(detail)))
    try: fn(ok)
    except Exception as e: ok(False, f"{key} 这一组跑得完", f"{type(e).__name__}: {e}"[-600:])
    return key, rows, time.time() - t


def main():
    t = time.time()
    lack = [p for p in ("skills/perception/scripts/kb.py", "docs/research/readme.md", "docs/.agents/issue.md", "apps/perceives/uv.lock") if subprocess.run(["git", "cat-file", "-e", f"HEAD:{p}"], cwd=WT, capture_output=True).returncode]
    if lack or not VENV.exists():
        print(f"不通过  在 maxwell 的工作目录里跑，HEAD 要有 {lack}（基线换到 #7、#8 合了以后的 main）" if lack else f"不通过  借用的环境不在：{VENV}"); return 1
    build(); ready = good("env-borrow")
    todo = {"index": index, "fallback": fallback, "pdf": lambda ok: pdf(ok, ready), "web": lambda ok: web(ok, ready), "tools": tools, "reading": reading, "videos": videos, "static": static, "changes": changes, "tests": tests}
    if os.environ.get("REAL_ENV"): todo |= {"real": real, "real-pdf": lambda ok: pdf(ok, REAL, False, "真装的那份：5"), "real-web": lambda ok: web(ok, REAL, False, "真装的那份：6")}
    if only := os.environ.get("ONLY"): todo = {k: todo[k] for k in only.split(",")}
    took = {}
    with cf.ThreadPoolExecutor(len(todo)) as ex:
        for f in cf.as_completed([ex.submit(group, k, fn) for k, fn in todo.items()]):
            key, rows, took[key] = f.result()
            for cond, what, detail in rows:
                more = "" if cond else "".join(f"\n        {x[:260]}" for x in detail[:8]) + (f"\n        还有 {len(detail) - 8} 条" if len(detail) > 8 else "")
                print(("要看  " if cond is None else "通过  " if cond else "不通过  ") + what + more, flush=True)
                if cond is False: BAD.append(what)
    print(f"\n各组耗时（秒，并行）：" + "，".join(f"{k} {v:.0f}" for k, v in sorted(took.items(), key=lambda x: -x[1])))
    print(f"{'不通过（' + str(len(BAD)) + ' 条）：' + '；'.join(BAD) if BAD else '全部通过'}（{time.time() - t:.0f} 秒）")
    return 1 if BAD else 0


if __name__ == "__main__":
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(s, stop)
    try: code = main()
    finally: shutil.rmtree(TOP, ignore_errors=True)
    sys.exit(code)
