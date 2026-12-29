"""只改文档的 PR 不排 macOS 的验收：工作流读得懂、场景演算、读 README 的用例还有人跑、公开扫描照跑、只动该动的。只看已提交的 HEAD，基线取 HEAD 跟 origin/main 的合并基点。

  python3 -B check.py [编号 …]      全过退出 0，有没过的退出 1，脚本自己出错退出 2
"""
import ast, json, os, pathlib, random, re, shutil, signal, subprocess, sys, tempfile

WF, TEST, KEYS = ".github/workflows/checks.yml", "skills/_evals/test_scripts.py", ("skills", "perceives", "wiki")
RUBY = ["ruby", "-ryaml", "-rjson", "-e", "puts JSON.generate(YAML.safe_load(File.read(ARGV[0]), aliases: true))"]
GITENV = {**{k: os.environ[k] for k in ("PATH", "HOME", "LANG", "TMPDIR") if k in os.environ}, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0"}
COMMIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false"]
# (事件, 改了哪些文件, 该是什么)：没写的输出跟基线一样
TABLE = [
    ("pull_request", ("README.md",), {"skills": "false"}),
    ("pull_request", ("README.md", "data/checks/readme/claims.json", "docs/.agents/issue.md"), {"skills": "false"}),
    ("pull_request", ("docs/concepts/readme.md", "MEMORY.md"), {}),
    ("pull_request", ("skills/action/SKILL.md",), {"skills": "true"}),
    ("pull_request", ("README.md", "skills/_evals/test_scripts.py"), {"skills": "true"}),
    ("pull_request", (".gitignore",), {"skills": "true"}),
    ("pull_request", (".github/workflows/checks.yml",), {}),
    ("pull_request", ("apps/perceives/src/x.py",), {"perceives": "true"}),
    ("pull_request", ("apps/wiki/src/x.ts",), {"wiki": "true"}),
    ("pull_request", ("corpus/x/doc.md",), {"skills": "false", "perceives": "false", "wiki": "false"}),
    ("push", ("README.md",), {"skills": "true", "perceives": "true", "wiki": "true"}),
]

def git(*a):
    return subprocess.run(["git", "-c", "core.quotepath=off", *a], capture_output=True, check=True).stdout

def sh(*a, cwd=None, env=None, check=True):
    r = subprocess.run([*map(str, a)], cwd=cwd, env=env or GITENV, capture_output=True, text=True, errors="replace")
    if check and r.returncode: raise RuntimeError(f"{' '.join(map(str, a[:3]))} 退出 {r.returncode}：{r.stderr.strip()[-200:]}")
    return r

def tree(rev):
    rows = (r.split("\t", 1) for r in git("ls-tree", "-r", "-z", "--full-tree", rev).decode().split("\0") if r)
    return {path: meta.split()[2] for meta, path in rows if meta.split()[1] == "blob"}

class Repo:
    def __init__(self):
        self.head = git("rev-parse", "HEAD").decode().strip()
        self.base = git("merge-base", "HEAD", "origin/main").decode().strip()
        self.now, self.was, self.cache = tree(self.head), tree(self.base), {}
        out = git("diff", "--name-status", "-z", "--no-renames", self.base, self.head).decode().split("\0")
        self.changed = {p: s for s, p in zip(out[::2], out[1::2])}
        self.cat = subprocess.Popen(["git", "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def raw(self, path, old=False):
        sha = (self.was if old else self.now).get(path)
        if sha is None: return None
        if sha not in self.cache:
            self.cat.stdin.write(sha.encode() + b"\n"); self.cat.stdin.flush()
            size = int(self.cat.stdout.readline().split()[2])
            self.cache[sha] = self.cat.stdout.read(size + 1)[:-1]
        return self.cache[sha]

    def text(self, path, old=False):
        b = self.raw(path, old)
        return None if b is None else b.decode("utf-8", "replace")

    def diffrows(self, path):  # 基线到 HEAD 这份文件改动的行，带 +/- 号
        out = git("diff", "-U0", "--no-renames", self.base, self.head, "--", f":(top){path}").decode("utf-8", "replace")
        return [x for x in out.split("\n") if x[:1] in ("+", "-") and not x.startswith(("+++", "---"))]

def mini_yaml(raw):
    """没有 ruby 时用：只认这个文件用到的写法，缩进的映射和列表、| 和 > 的块、行内 [ ]、单双引号、空行和 # 注释。"""
    L, i = raw.split("\n"), [0]
    def peek():
        while i[0] < len(L) and (not L[i[0]].strip() or L[i[0]].lstrip().startswith("#")): i[0] += 1
        return L[i[0]] if i[0] < len(L) else ""
    def ind(): return len(peek()) - len(peek().lstrip(" "))  # peek() 跳过空行和注释行，块里除外
    def scalar(s):
        s = s.strip()
        if s[:1] in "'\"":
            m = re.match(r"'(?:[^']|'')*'|\"(?:[^\"\\]|\\.)*\"", s)
            if not m or re.sub(r"\s+#.*", "", s[m.end():]).strip(): raise ValueError(f"引号没配好：{s[:40]}")
            return m[0][1:-1].replace("''", "'") if s[0] == "'" else json.loads(m[0])
        s = re.split(r"\s+#", s, maxsplit=1)[0].strip()
        if s.startswith("["):
            if not s.endswith("]"): raise ValueError(f"行内列表没配好：{s[:40]}")
            return [scalar(x) for x in s[1:-1].split(",") if x.strip()]
        return int(s) if re.fullmatch(r"[-+]?\d+", s) else {"true": True, "false": False, "null": None}.get(s, s)
    def block(indent):
        if peek().lstrip().startswith("- "):
            out = []
            while peek() and ind() == indent:
                rest = peek().lstrip()[1:].lstrip(" ")
                if not re.match(r"[\w.-]+:(\s|$)", rest): i[0] += 1; out.append(scalar(rest)); continue
                L[i[0]] = " " * (len(peek()) - len(rest)) + rest  # 列表项里的映射：「- 」换成空格，当映射读
                out.append(block(ind()))
            return out
        out = {}
        while peek() and ind() == indent:
            line = peek(); i[0] += 1
            m = re.fullmatch(r"([\w.-]+):(?:[ \t]+(.*))?", line.strip())
            if not m: raise ValueError(f"读不懂这一行：{line.strip()[:40]}")
            k, v = m[1], (m[2] or "").strip()
            if k in out: raise ValueError(f"键 {k} 重复")
            if not v: out[k] = block(ind()) if ind() > indent else None
            elif v[0] in "|>": out[k] = literal(indent, v)
            else: out[k] = scalar(v)
        return out
    def literal(indent, head):
        m = re.fullmatch(r"([|>])([-+])?(?:\s+#.*)?", head)
        if not m: raise ValueError(f"块的写法读不懂：{head[:30]}")
        while i[0] < len(L) and not L[i[0]].strip(): i[0] += 1
        pad = len(L[i[0]]) - len(L[i[0]].lstrip(" ")) if i[0] < len(L) else 0
        if pad <= indent: raise ValueError(f"「{head[:20]}」块里没有内容")
        rows = []
        while i[0] < len(L) and (not L[i[0]].strip() or len(L[i[0]]) - len(L[i[0]].lstrip(" ")) >= pad):
            rows.append(L[i[0]][pad:] if L[i[0]].strip() else ""); i[0] += 1
        while rows and not rows[-1]: rows.pop()
        return ("\n" if m[1] == "|" else " ").join(rows) + ("" if m[2] == "-" else "\n")
    got = block(ind())
    if peek(): raise ValueError(f"第 {i[0] + 1} 行缩进不对：{peek().strip()[:40]}")
    return got

def load_yaml(raw):
    """checks.yml 的内容转成 Python 对象。有 ruby 用 ruby（on 会被读成布尔，换回来），没有用上面的小解析器。不合法抛 ValueError。"""
    with tempfile.TemporaryDirectory(prefix="ci-docs-") as d:
        p = pathlib.Path(d) / "checks.yml"; p.write_bytes(raw)
        if shutil.which("ruby"):
            r = subprocess.run([*RUBY, str(p)], capture_output=True, text=True)
            if r.returncode == 0:
                def fix(o): return {("on" if k == "true" else k): fix(v) for k, v in o.items()} if isinstance(o, dict) else [fix(x) for x in o] if isinstance(o, list) else o
                return fix(json.loads(r.stdout))
            if "cannot load such file" not in r.stderr: raise ValueError(r.stderr.strip().splitlines()[0].split(": ", 1)[-1][:160])
    try: return mini_yaml(raw.decode("utf-8"))
    except ValueError as e: raise ValueError(f"不是合法 YAML：{e}")

def truthy(expr, event):
    """if 的写法在 event 下算出来是不是 true。只认 github.event_name、always()、比较和与或非；算不出返回 None。"""
    e = re.sub(r"\s+", "", str(expr)).removeprefix("${{").removesuffix("}}")
    e = re.sub(r"\|\||&&|!(?!=)|github\.event_name|always\(\)", lambda m: {"||": " or ", "&&": " and ", "!": " not ", "github.event_name": repr(event), "always()": "True"}[m[0]], e)
    if not e: return True
    if set(re.findall(r"[A-Za-z_]\w*", re.sub(r"'[^']*'|\"[^\"]*\"", "", e))) - {"and", "or", "not", "in", "is", "True"}: return None
    try: return eval(e, {"__builtins__": {}}, {}) is True
    except Exception: return None

def cond(job):  # 作业 if 的写法去掉 ${{ }} 和空白
    return re.sub(r"\s+", "", str(job.get("if") or "")).removeprefix("${{").removesuffix("}}")

def cases(src):
    """测试文件里要跑的用例「类.方法」，照 skills/_evals/run.py 的写法。"""
    known, got = {"TestCase": set(), "unittest.TestCase": set()}, []
    for c in ast.parse(src).body:
        if isinstance(c, ast.ClassDef) and (bases := [known[b] for b in map(ast.unparse, c.bases) if b in known]):
            known[c.name] = set().union(*bases, (n.name for n in c.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")))
            got += [f"{c.name}.{n}" for n in sorted(known[c.name])]
    return got

def job_of(wf, name):
    jobs = wf.get("jobs") if isinstance(wf, dict) else None
    return jobs.get(name) if isinstance(jobs, dict) else None

def pick(job):
    hit = [s for s in job.get("steps") or [] if isinstance(s, dict) and s.get("id") == "pick" and isinstance(s.get("run"), str)]
    if len(hit) != 1: raise RuntimeError(f"changes 作业里 id: pick、带 run 脚本的步骤要有一步，现在是 {len(hit)} 步")
    return hit[0]

class Stage:
    """场景演算的台子：一个把要改的文件都备好的底提交。每个场景把改的文件写进工作区，造出一个合并提交当 PR 的检出，HEAD 指过去。"""
    def __init__(self, root, paths):
        self.root, self.paths, self.work = root, sorted(set(paths)), root / "w"
        for p in self.paths: f = self.work / p; f.parent.mkdir(parents=True, exist_ok=True); f.write_text("旧\n")
        sh("git", "init", "-q", "-b", "main", self.work); sh("git", "add", "-A", cwd=self.work); sh(*COMMIT, "commit", "-q", "-m", "底", cwd=self.work)
        self.bottom = sh("git", "rev-parse", "HEAD", cwd=self.work).stdout.strip()
    def scene(self, event, files):
        """照 files 改出一次 PR：HEAD 是合并提交，第一父提交是底。push 时 HEAD 就是底。"""
        for p in self.paths: (self.work / p).write_text(f"{p} 改了\n" if p in files else "旧\n")
        if event == "pull_request":
            sh(*COMMIT, "commit", "-q", "--allow-empty", "-a", "-m", "改", cwd=self.work)  # 借它把工作区写成树
            c1 = sh(*COMMIT, "commit-tree", "HEAD^{tree}", "-p", self.bottom, "-m", "改", cwd=self.work).stdout.strip()
            top = sh(*COMMIT, "commit-tree", "HEAD^{tree}", "-p", self.bottom, "-p", c1, "-m", "合", cwd=self.work).stdout.strip()
        else: top = self.bottom
        sh("git", "update-ref", "--no-deref", "HEAD", top, cwd=self.work)
        return self.work

def run_pick(w, step, event, files):
    """照 checks.yml 给的环境跑 pick 脚本，返回 (读到的输出, 出错)。先往 $RUNNER_TEMP/changed 写场景的改动文件，一行一个；GitHub 上没有谁先写它，所以脚本得自己重写一遍。"""
    d = pathlib.Path(tempfile.mkdtemp(prefix="ci-docs-")); out = d / "out"; out.write_text("")
    if event == "pull_request": (d / "changed").write_text("".join(f"{p}\n" for p in files)); os.utime(d / "changed", (1, 1))
    try:
        env = {k: str(v).replace("${{ github.event_name }}", event) for k, v in (step.get("env") or {}).items()}
        if any("${{" in v for v in env.values()): return None, "pick 这一步的 env 里有不认得的表达式"
        shell = step.get("shell") or ""
        if shell not in ("", "bash", "sh"): return None, f"pick 这一步的 shell 是「{shell}」，不认得"
        script = d / "pick.sh"; script.write_text(step["run"])
        cmd = ["bash", "--noprofile", "--norc", "-eo", "pipefail", script] if shell == "bash" else [shell or "bash", "-e", script]
        env = {**GITENV, **env, "RUNNER_TEMP": str(d), "GITHUB_OUTPUT": str(out), "GITHUB_WORKSPACE": str(w), "GITHUB_ACTIONS": "true"}
        r = sh(*cmd, cwd=w, env=env, check=False)
        if r.returncode: return None, f"pick 脚本退出 {r.returncode}：{r.stderr.strip()[-160:]}"
        got = sorted(x for x in re.split(r"[\0\n]", (d / "changed").read_text() if (d / "changed").exists() else "") if x)
        if event == "pull_request" and (d / "changed").stat().st_mtime < 2: return None, "脚本没有自己写 changed，GitHub 上没有谁先写它"
        if event == "pull_request" and got != sorted(files): return None, f"脚本算出的改动是 {got}，跟场景 {sorted(files)} 不一样"
        return dict(reversed(re.findall(r"(?m)^(\w+)=(.*)$", out.read_text()))), None
    finally: shutil.rmtree(d, ignore_errors=True)

# ---- 五条。每条往 bad 里记「看到了什么，该是什么」，notes 只打印、不算没过

def c1(r, F, bad, notes):
    raw = r.raw(WF)
    if raw is None: bad.append(f"{WF} 不在 HEAD 里，该有"); return
    if F["wf"] is None: bad.append(f"{WF} 读不懂：{F['why']}"); return
    bad += [f"{WF} 的 jobs 里没有 {k} 作业，该有" for k in ("changes", "scan", "skills", "done") if not isinstance(job_of(F["wf"], k), dict)]
    if not shutil.which("actionlint"): notes.append("actionlint 没装，没查"); return
    with tempfile.TemporaryDirectory(prefix="ci-docs-") as d:
        p = pathlib.Path(d) / WF; p.parent.mkdir(parents=True); p.write_bytes(raw); run = sh("actionlint", "-no-color", WF, cwd=d, check=False)
    if run.returncode: bad.append(f"actionlint 退出 {run.returncode}：" + "；".join((run.stdout + run.stderr).strip().split("\n")[:3]))

def c2(r, F, bad, notes):
    now, was = job_of(F.get("wf", {}), "changes"), job_of(F.get("was", {}), "changes")
    if not isinstance(now, dict) or not isinstance(was, dict): bad.append("checks.yml 或它的 changes 作业读不懂，见第 1 条"); return
    try: new, old = pick(now), pick(was)
    except RuntimeError as e: bad.append(f"{WF}：{e}"); return
    if [re.sub(r"\s+", "", str((now.get("outputs") or {}).get(k))) for k in KEYS] != ["${{steps.pick.outputs." + k + "}}" for k in KEYS]:
        bad.append("changes 作业的 skills、perceives、wiki 输出不都取自 pick 这一步，场景演算对不上"); return
    pool = sorted({p for row in TABLE for p in row[1]}); mix = random.Random(20261230)
    doc = lambda files: all(p == "README.md" or p.startswith(("docs/", "data/")) for p in files)
    docs = [p for p in pool if doc([p])]
    mixrows = [sorted(mix.sample(pool, mix.randint(2, 5))) for _ in range(3)] + [sorted(mix.sample(docs, mix.randint(2, len(docs)))) for _ in range(3)]
    rows = [*TABLE, *(("pull_request", files, {"skills": "false"} if doc(files) else {}) for files in mixrows)]  # 全是文档时 HEAD 的 skills 该是 false，别的不许跟基线不一样
    stage, show = Stage(F["tmp"], pool), lambda o: "｜".join(f"{k}={v}" for k, v in o.items())
    for event, files, want in rows:
        label = "push" if event == "push" else f"PR 改 {'、'.join(files)}"
        try: w = stage.scene(event, files); base, err = run_pick(w, old, event, files); got, why = run_pick(w, new, event, files)
        except (RuntimeError, OSError) as e: bad.append(f"{label}：{e}"); continue
        if err or why: bad.append(f"{label}：{'基线的' if err else ''}{err or why}"); continue
        if event == "push": F["push"] = got
        if not want and got != base: bad.append(f"{label}：输出跟基线不逐字相等，HEAD「{show(got)}」，基线「{show(base)}」"); continue
        for k in KEYS:
            if k not in got or k not in base: bad.append(f"{label}：{'HEAD' if k not in got else '基线'} 没有 {k} 这个输出")
            elif got[k] != want.get(k, base[k]): bad.append(f"{label}：{k}={got[k]}，该是 {want[k]}" if k in want else f"{label}：{k} 跟基线不一样，HEAD {got[k]}，基线 {base[k]}")
    notes.append(f"场景 {len(rows)} 个，拼的 {len(rows) - len(TABLE)} 个")

def c3(r, F, bad, notes):
    job = job_of(F.get("wf", {}), "skills")
    if not isinstance(job, dict): bad.append("skills 作业读不到，见第 1 条"); return
    needs = job.get("needs"); needs = [needs] if isinstance(needs, str) else needs or []
    if "changes" not in needs: bad.append("skills 作业没有 needs changes，拿不到改了哪块")
    if not re.fullmatch(r"needs\.changes\.outputs\.skills==(['\"])true\1", cond(job)): bad.append(f"skills 作业的条件不是只看 needs.changes.outputs.skills == 'true'，现在是「{job.get('if')}」")
    if (F.get("push") or {}).get("skills") != "true": bad.append("push 时 skills 不是 true（见第 2 条），只在 PR 上跑的用例推进 main 时就没人跑了")
    was = [c for c in cases(r.text(TEST, True) or "") if "照README" in c]
    have = [c for c in cases(r.text(TEST) or "") if "照README" in c]
    if TEST not in r.now: bad.append(f"{TEST} 不在 HEAD 里，该有")
    elif not have: bad.append(f"{TEST} 里没有名字带「照README」的用例了，读 README 的那条要留着")
    bad += [f"用例 {c} 不在了，读 README 的那条要留着" for c in was if c not in have]

def c4(r, F, bad, notes):
    job = job_of(F.get("wf", {}), "scan")
    if not isinstance(job, dict): bad.append("scan 作业读不到，见第 1 条"); return
    needs = job.get("needs")
    if not needs and job.get("if") is None: return
    names = [needs] if isinstance(needs, str) else needs or []
    jobs, steady = F["wf"]["jobs"], lambda k: isinstance(jobs.get(k), dict) and not jobs[k].get("needs") and not jobs[k].get("if")
    forced = bool(re.search(r"always\(\)", cond(job)))
    yes = truthy(job["if"], "pull_request") is True if job.get("if") is not None else not needs  # 带 needs 时必须真有一个在 PR 下为 true 的 if
    if (forced or (not needs or all(steady(k) for k in names))) and yes: return
    bad.append(f"scan 作业的 if 在 pull_request 下不是 true：「{job.get('if')}」，只改文档的 PR 也要扫" if not needs else f"scan 作业 needs {names}：被依赖的作业在只改文档的 PR 上跳过时，scan 跟着不跑。去掉 needs，或者 if 里写 always()")

def c5(r, F, bad, notes):
    if not r.changed: bad.append("基线到 HEAD 没有改动，该改了 checks.yml 再验"); return
    bad += [f"改了 {p}，只许改 {WF} 和 docs/.agents/issue.md" for p in sorted(r.changed) if p not in (WF, "docs/.agents/issue.md")]
    if WF in r.changed: notes.append(f"checks.yml 改了 {len(r.diffrows(WF))} 行：" + "｜".join(x[:70] for x in r.diffrows(WF)))

CHECKS = [("工作流读得懂", c1), ("场景演算", c2), ("读 README 的用例还有人跑", c3), ("公开扫描照跑", c4), ("只动该动的", c5)]

def main():
    args = sys.argv[1:]
    if args and not all(a.isdigit() and 1 <= int(a) <= len(CHECKS) for a in args): print(__doc__, file=sys.stderr); return 2
    repo = Repo()
    with tempfile.TemporaryDirectory(prefix="ci-docs-") as tmp:
        F = {"tmp": pathlib.Path(tmp), "was": load_yaml(repo.raw(WF, True) or b"")}  # 新旧两份工作流都先读好，跑哪几条都读
        try: F["wf"] = load_yaml(repo.raw(WF) or b"")
        except ValueError as e: F["wf"], F["why"] = None, str(e)
        try:
            failed = False
            for i in [int(a) for a in args] or range(1, len(CHECKS) + 1):
                title, check, bad, notes = *CHECKS[i - 1], [], []
                check(repo, F, bad, notes)
                bad = list(dict.fromkeys(bad)); failed |= bool(bad)
                print(f"{i} {title}：" + (f"没过：{'；'.join(bad)}" if bad else "过") + ("；" + "；".join(notes) if notes else ""), flush=True)
            return 1 if failed else 0
        finally: repo.cat.stdin.close(); repo.cat.wait()

if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143)); signal.signal(signal.SIGHUP, lambda *_: sys.exit(129))
    try: sys.exit(main())
    except KeyboardInterrupt: sys.exit(130)
    except Exception as e:
        print(f"脚本出错：{type(e).__name__}: {str(e)[:300]}", file=sys.stderr); sys.exit(2)
