"""脚本测试提速的验收：用例没少、没放宽、全过、真变快了、只动该动的。只看已提交的 HEAD，基线取 HEAD 跟 origin/main 的合并基点；基线是家目录 data/drafts/ci-slow/baseline.json。主判据是每个用例起了几个 git 进程，秒数只给人看。

  python3 -B check.py                  默认五条，在 HEAD 上跑一遍：全过退出 0，有没过的退出 1，脚本自己出错退出 2
  python3 -B check.py --time 输出.json      只跑一遍：一个用例一个进程，同时 4 个，数每个用例起了几个 git 进程，单个超过 600 秒算没过
  python3 -B check.py --reuse 某个.json      默认五条，但不在 HEAD 上重跑，用这个 HEAD 的一份 --time 结果
  python3 -B check.py --run <运行号>       只读那次 Actions 运行里「脚本测试」一步用了几秒，超过 300 秒退出 1
"""
import ast, concurrent.futures, datetime, json, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, time

HOME = pathlib.Path(__file__).resolve().parents[3]
BASELINE = HOME / "data/drafts/ci-slow/baseline.json"
JOBS, MAXSEC, GOAL, REPO = 4, 600, 300, "ThreeFish-AI/maxwell"

def git(*a):
    return subprocess.run(["git", "-c", "core.quotepath=off", *a], capture_output=True, check=True).stdout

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

def cases(f):
    """f 里要跑的用例「类.方法」，照 skills/_evals/run.py 的写法。"""
    known, got = {"TestCase": set(), "unittest.TestCase": set()}, []
    for c in ast.parse(f.read_text()).body:
        if isinstance(c, ast.ClassDef) and (bases := [known[b] for b in map(ast.unparse, c.bases) if b in known]):
            known[c.name] = set().union(*bases, (n.name for n in c.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")))
            got += [f"{c.name}.{n}" for n in sorted(known[c.name])]
    return got

SHIM = '#!/bin/sh\nprintf \'%s\\n\' "$1" >> "{d}/count"\nexec "{real}" "$@"\n'  # 放在 PATH 最前面的 git 垫片：记一行，再换成真的 git

def one(home, f, c, shim):
    """[墙钟秒数, 过没过, 起了几个 git 进程, 输出]。退 0、跑到了用例、没跳过才算过；超时连子进程一起杀。"""
    t, out, ok = time.monotonic(), "", False
    env = {**os.environ, "PATH": f"{shim}:{os.environ.get('PATH', '')}"}
    p = subprocess.Popen([sys.executable, "-I", str(f), c], cwd=home, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", start_new_session=True)
    try: out, _ = p.communicate(timeout=MAXSEC)
    except subprocess.TimeoutExpired:
        try: os.killpg(p.pid, signal.SIGKILL)
        except OSError: pass
        out, _ = p.communicate(); out += f"\n超过 {MAXSEC} 秒，杀了\n"
    else:
        ran, skip = re.search(r"Ran (\d+) test", out), re.search(r"(?m)^(?:OK|FAILED) \([^)]*skipped=(\d+)", out)
        ok = p.returncode == 0 and bool(ran) and not skip
    count = shim / "count"
    return [round(time.monotonic() - t, 1), ok, len(count.read_text().splitlines()) if count.exists() else 0, "" if ok else out]

def spawn_ms():
    """起一个 git 进程要几毫秒。测试的时间九成花在起 git 进程上，机器忙闲不一样时秒数不能直接比。"""
    t = time.monotonic()
    for _ in range(10): subprocess.run(["git", "--version"], capture_output=True)
    return round((time.monotonic() - t) * 100, 1)

def time_all(home, dest, outs):
    """HEAD 的每个用例跑一遍：一个用例一个进程，同时 4 个，数每个用例起了几个 git 进程。dest 给了就把结果写成 JSON。"""
    jobs = [(f, c) for f in sorted((home / "skills/_evals").glob("test_*.py")) for c in cases(f)]
    real, root, t = shutil.which("git"), pathlib.Path(tempfile.mkdtemp(prefix="ci-slow-shim-")), time.monotonic()
    if not real: raise RuntimeError("PATH 里找不到 git")
    def shim(n):
        d = root / str(n); d.mkdir(); (d / "git").write_text(SHIM.format(d=d, real=real)); (d / "git").chmod(0o755); return d
    load0, got = os.getloadavg()[0], {}
    try:
        with concurrent.futures.ThreadPoolExecutor(JOBS) as ex:
            for n, (key, r) in enumerate(zip(jobs, ex.map(lambda j: one(home, j[0], j[1], j[2]), [(f, c, shim(n)) for n, (f, c) in enumerate(jobs)])), 1):
                got[f"{key[0].name}::{key[1]}"] = r[:3]
                if not r[1]: outs[f"{key[0].name}::{key[1]}"] = r[3]
                if n % 50 == 0: print(f"  已跑 {n}/{len(jobs)}，{time.monotonic() - t:.0f} 秒", file=sys.stderr, flush=True)
    finally: shutil.rmtree(root, ignore_errors=True)
    if dest:
        def sysctl(k): return subprocess.run(["sysctl", "-n", k], capture_output=True, text=True).stdout.strip()
        body = {"date": datetime.date.today().isoformat(), "head": git("rev-parse", "HEAD").decode().strip(), "jobs": JOBS, "machine": [sysctl("machdep.cpu.brand_string"), sysctl("hw.ncpu")],
                "spawn": spawn_ms(), "load": [round(load0, 1), round(os.getloadavg()[0], 1)], "shim": "秒数带着 PATH 最前面的 git 垫片量；每个用例是 [秒, 过没过, 起了几个 git 进程]", "cases": got}
        pathlib.Path(dest).write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(got)} 个用例，合计 {round(sum(v[0] for v in got.values()), 1)} 秒，git 进程 {sum(v[2] for v in got.values())} 个，没过 {sum(not v[1] for v in got.values())} 个，墙钟 {time.monotonic() - t:.0f} 秒", file=sys.stderr, flush=True)
    return got


def export(repo):
    """HEAD 导出到临时目录，照 checks.yml 备好 data/repos/maxwell.git：拿现在的规则跟旧版比的测试从这里取旧版。"""
    home = pathlib.Path(tempfile.mkdtemp(prefix="ci-slow-"))
    tar = subprocess.Popen(["git", "archive", "--format=tar", repo.head], stdout=subprocess.PIPE)
    try: subprocess.run(["tar", "-x", "-C", str(home)], stdin=tar.stdout, check=True); tar.stdout.close(); tar.wait()
    except OSError as e: raise RuntimeError(f"HEAD 导不出来：{e}")
    bare = home / "data/repos/maxwell.git"; bare.mkdir(parents=True); subprocess.run(["git", "init", "-q", "--bare", str(bare)], check=True)
    got = subprocess.run(["git", "-C", str(bare), "fetch", "-q", os.getcwd(), "refs/remotes/origin/main:refs/remotes/origin/main"], capture_output=True, text=True)
    if got.returncode: raise RuntimeError(f"取不到 origin/main：{got.stderr.strip()[-200:]}")
    return home

def count(src):
    """一份测试文件里：(跳过的写法几处, 断言几处)。跳过认 skip、skipIf、skipUnless、expectedFailure、skipTest；断言认 assert 语句和 .assert…(…)、.fail(…) 的调用。"""
    walk = list(ast.walk(ast.parse(src)))
    name = lambda x: x.attr if isinstance(x, ast.Attribute) else x.id if isinstance(x, ast.Name) else ""
    skips = sum(name(x) in ("skip", "skipIf", "skipUnless", "expectedFailure", "skipTest") for x in walk)
    asserts = sum(isinstance(x, ast.Assert) or (isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and (x.func.attr.startswith("assert") or x.func.attr == "fail")) for x in walk)
    return skips, asserts

def load(path=BASELINE):
    if not path.exists(): raise RuntimeError(f"没有基线文件 {path}，先在 origin/main 的干净克隆上跑一遍 --time")
    body = json.loads(path.read_text())
    if not isinstance(body.get("cases"), dict) or not body["cases"]: raise RuntimeError(f"{path} 里没有 cases")
    if any(not isinstance(v, list) or len(v) < 3 for v in body["cases"].values()): raise RuntimeError(f"{path} 是旧格式，没有 git 进程数：用现在的脚本在 origin/main 的干净克隆上跑一遍 --time 重做基线")
    return body

# ---- 五条。每条往 bad 里记「看到了什么，该是什么」，notes 只打印、不算没过

def c1(r, F, bad, notes):
    old, new = set(F["base"]["cases"]), set(F["now"])
    bad += [f"少了用例 {k}，一条都不能少" for k in sorted(old - new)]
    notes.append(f"新加 {len(new - old)} 个")


def c2(r, F, bad, notes):
    files = lambda tree: sorted(p for p in tree if p.startswith("skills/_evals/test_") and p.endswith(".py"))
    old = {p: count(r.text(p, True)) for p in files(r.was)}; new = {p: count(r.text(p)) for p in files(r.now)}
    for p, (k, n) in old.items():
        k2, n2 = new.get(p, (0, 0))
        if k2 > k: bad.append(f"{p} 跳过的写法 {k} 处变 {k2} 处，该不多于基线")
        if n2 < n: bad.append(f"{p} 断言 {n} 处变 {n2} 处，该不少于基线")
    (ko, no), (kn, nn) = (sum(v[i] for v in old.values()) for i in (0, 1)), (sum(v[i] for v in new.values()) for i in (0, 1))
    if kn > ko: bad.append(f"全部测试文件跳过的写法 {ko} 处变 {kn} 处（新加的文件也算），该不多于基线")
    if nn < no: bad.append(f"全部测试文件断言 {no} 处变 {nn} 处，该不少于基线")
    notes.append(f"跳过的写法 {ko} 处，断言 {no} 处")


def c3(r, F, bad, notes):
    for k in sorted(F["now"]):
        if F["now"][k][1]: continue
        text = F["out"].get(k, "").strip()
        bad.append(f"用例 {k} 没过（{round(F['now'][k][0])} 秒），输出最后 20 行：\n" + ("\n".join(text.split("\n")[-20:]) if text else "没留输出，在 HEAD 上跑一遍 --time 看"))


def c4(r, F, bad, notes):
    base, now = F["base"]["cases"], F["now"]
    sb, gb = (sum(v[i] for v in base.values()) for i in (0, 2)); sn, gn = (sum(v[i] for v in now.values()) for i in (0, 2))  # 秒数、git 进程数
    live = lambda d: sum(1 for v in d.values() if v[2] > 0)
    if min(live(base), live(now)) * 10 < len(base): bad.append(f"垫片没生效：起过 git 进程的用例基线里 {live(base)} 个、HEAD 里 {live(now)} 个（一共 {len(base)} 个），不到一成，进程数不可信")
    if gn > gb / 2: bad.append(f"全部用例起的 git 进程加起来 {gn} 个，超过基线 {gb} 个的一半 {gb / 2:g} 个，没有变快")
    more = [(k, base[k][2], now[k][2]) for k in sorted(base) if base[k][2] >= 100 and k in now and now[k][2] > base[k][2] * 1.25]
    if more: bad.append("基线里起 100 个以上 git 进程的用例变多了（超过 1.25 倍）：" + "；".join(f"{k} 基线 {b} 个，现在 {n} 个" for k, b, n in more))
    if set(base) - set(now): bad.append(f"有 {len(set(base) - set(now))} 个基线用例没跑成，见第 1、3 条")
    notes.append("最慢的 20 个用例（基线秒数，现在秒数，基线起的 git 进程，现在起的）：\n" + "\n".join(f"  {k}  {base[k][0]}  {now[k][0] if k in now else '没跑'}  {base[k][2]}  {now[k][2] if k in now else '没跑'}" for k in sorted(base, key=lambda k: -base[k][0])[:20]))
    notes.append(f"全部秒数：基线 {round(sb, 1)}，现在 {round(sn, 1)}（带着垫片量的，只给人看，不参与判过没过）")
    notes.append(f"git 进程数：基线 {gb}，现在 {gn}")
    notes.append(f"用例数：基线 {len(base)}，现在 {len(now)}；起过 git 进程的：基线 {live(base)} 个，现在 {live(now)} 个")
    if F["base"].get("spawn") and F.get("spawn"): notes.append(f"起一个 git 进程：量基线时 {F['base']['spawn']} 毫秒，现在 {F['spawn']} 毫秒（只作提示）")
    notes.append(f"负载（1 分钟平均，开头和收尾各量一次）：量基线时 {F['base'].get('load')}，现在 {F.get('load')}")

def c5(r, F, bad, notes):
    if not r.changed: bad.append("基线到 HEAD 没有改动，该改了再验"); return
    for p in sorted(r.changed):
        if p.startswith("skills/_evals/") or p == "docs/.agents/issue.md": continue
        if p.startswith(".github/"): bad.append(f"改了 {p}，.github/ 下不许改")
        elif p.startswith("skills/"): notes.append(f"skills/ 别的子目录改了 {p}（能不改就不改）")
        else: bad.append(f"改了 {p}，只许 skills/_evals/ 下的和 docs/.agents/issue.md")
    if "skills/_evals/run.py" in r.changed: notes.append("run.py 也改了，核一下「没过」的判定和 --max-skips 没被放宽")
    notes.append("改了：" + "、".join(sorted(r.changed)))


CHECKS = [("用例没少", c1), ("没放宽", c2), ("全过", c3), ("真变快了", c4), ("只动该动的", c5)]

def run_ci(run_id):
    got = subprocess.run(["gh", "run", "view", run_id, "--repo", REPO, "--json", "jobs"], capture_output=True, text=True)
    if got.returncode: raise RuntimeError(f"gh run view 读不到：{got.stderr.strip()[-200:]}")
    try: jobs = json.loads(got.stdout)["jobs"]
    except (ValueError, KeyError): raise RuntimeError("gh 给的 jobs 读不出来")
    at = lambda s: datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))
    for job in jobs:
        if job["name"] != "脚本": continue
        for step in job.get("steps", []):
            if step["name"] != "脚本测试": continue
            if step.get("conclusion") != "success" or not step.get("startedAt") or not step.get("completedAt"):
                print(f"运行 {run_id}「脚本」作业的「脚本测试」一步没跑成：{step.get('conclusion') or step.get('status')}"); return 1
            sec = abs((at(step["completedAt"]) - at(step["startedAt"])).total_seconds())
            print(f"运行 {run_id}「脚本测试」一步用了 {sec:.0f} 秒，上限 {GOAL} 秒（{step['startedAt']} 到 {step['completedAt']}）")
            return 0 if sec <= GOAL else 1
        print(f"运行 {run_id}「脚本」作业里没有「脚本测试」这一步，作业是 {job.get('conclusion') or job.get('status')}"); return 1
    print(f"运行 {run_id} 里没有「脚本」作业，只改文档的 PR 会跳过它"); return 1

def main():
    a = sys.argv[1:]
    try:
        if "--run" in a:
            if len(a) != 2 or not a[1].isdigit(): raise ValueError("--run 后面跟一个运行号")
            return run_ci(a[1])
        repo = Repo()
        try:
            if "--time" in a:
                dest = a[a.index("--time") + 1] if len(a) > a.index("--time") + 1 else None
                home = export(repo)
                try: time_all(home, dest, {})
                finally: shutil.rmtree(home, ignore_errors=True)
                return 0
            F, home = {"base": load(), "out": {}}, None
            if "--reuse" in a:  # 不在 HEAD 上重跑，用这个 HEAD 的一份 --time 结果
                files = a[a.index("--reuse") + 1:]
                if len(files) != 1: raise ValueError("--reuse 后面跟一份 --time 的 JSON")
                F["run"] = load(pathlib.Path(files[0]))
                if F["run"].get("head") != repo.head: raise ValueError("--reuse 的 JSON 不是这个 HEAD 的")
                F["now"], F["spawn"], F["load"] = F["run"]["cases"], F["run"].get("spawn"), F["run"].get("load")
                notes = "计时和进程数复用 " + files[0]
            else:
                F["spawn"], F["load"] = spawn_ms(), [round(os.getloadavg()[0], 1), round(os.getloadavg()[0], 1)]; home = export(repo)
                try: F["now"] = time_all(home, None, F["out"])
                finally: shutil.rmtree(home, ignore_errors=True)
                notes = f"在 HEAD 上带着垫片跑了一遍，同时 {JOBS} 个"
            failed = False
            for i, (title, check) in enumerate(CHECKS, 1):
                bad, extra = [], []
                check(repo, F, bad, extra)
                if i == 4: extra.append(notes)
                bad = list(dict.fromkeys(bad)); failed |= bool(bad)
                print(f"{i} {title}：" + (f"没过：{'；'.join(bad)}" if bad else "过"), flush=True)
                for n in extra: print("  " + n)
            return 1 if failed else 0
        finally: repo.cat.stdin.close(); repo.cat.wait()
    except (ValueError, json.JSONDecodeError) as e:
        print(f"参数不对：{e}\n{__doc__}", file=sys.stderr); return 2

if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143)); signal.signal(signal.SIGHUP, lambda *_: sys.exit(129))
    try: sys.exit(main())
    except KeyboardInterrupt: sys.exit(130)
    except Exception as e:
        print(f"脚本出错：{type(e).__name__}: {str(e)[:300]}", file=sys.stderr); sys.exit(2)
