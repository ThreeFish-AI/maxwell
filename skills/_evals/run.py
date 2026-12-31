"""脚本测试全跑一遍：python3 -I skills/_evals/run.py。一个用例一个进程，本机有几个核就几个一起跑，CI 上开到核数的两倍，只打印没过的。"""
import ast, concurrent.futures, os, pathlib, re, subprocess, sys, time

# 跳过的项数；带 --max-skips N 时，多过 N 的算没过
skips, most = 0, int(sys.argv[sys.argv.index("--max-skips") + 1]) if "--max-skips" in sys.argv else float("inf")
HERE = pathlib.Path(__file__).resolve().parent


def cases(f):
    """f 里要跑的用例「类.方法」：继承 TestCase（直接的，或隔着同一个文件里别的类）的类，方法连父类的一起算。"""
    known, got = {"TestCase": set(), "unittest.TestCase": set()}, []
    for c in ast.parse(f.read_text()).body:
        if isinstance(c, ast.ClassDef) and (bases := [known[b] for b in map(ast.unparse, c.bases) if b in known]):
            known[c.name] = set().union(*bases, (n.name for n in c.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")))
            got += [f"{c.name}.{n}" for n in sorted(known[c.name])]
    return got


jobs = [(f, c) for f in sorted(HERE.glob("test_*.py")) for c in cases(f)]
run = lambda j: (j, subprocess.run([sys.executable, "-I", str(j[0]), j[1]], capture_output=True, text=True, timeout=600))
def missed(jobs):
    """源码里写了 test_、却没收进 jobs 的用例，和重名盖掉前一个的用例、顶层类。jobs 里的名字是类名或「类.方法」，同一个文件里的父类跟着算收到。
    只认本文件里写的 def 和本文件里的父类。"""
    import ast, collections  # 不改上面的 import 行，#12 也在改它
    def written(node, cls=""):  # 同步、异步都算；函数里面嵌的不算
        for n in ast.iter_child_nodes(node):
            if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)): yield from written(n, n.name if isinstance(n, ast.ClassDef) else cls)
            elif n.name.startswith("test_"): yield cls, n.name
    lost = []
    for f in sorted(HERE.glob("test_*.py")):
        tree = ast.parse(f.read_text())
        parents = {c.name: [ast.unparse(b) for b in c.bases] for c in ast.walk(tree) if isinstance(c, ast.ClassDef)}
        def family(c, seen=()): return [c, *(k for b in parents.get(c, []) if b not in seen for k in family(b, (*seen, c)))]
        got = {(k, m) for g, name in jobs if g == f for cls, _, m in [name.partition(".")] for k in family(cls)}
        tests = list(written(tree))
        lost += [f"{f.name}  {cls}.{m}".replace("  .", "  ") for cls, m in tests if (cls, m) not in got and (cls, "") not in got]
        for names in (map(".".join, tests), (c.name for c in tree.body if isinstance(c, ast.ClassDef))):
            lost += [f"{f.name}  {n.lstrip('.')} 重名" for n, k in collections.Counter(names).items() if k > 1]
    return lost
if "--max-skips" in sys.argv:
    lost = missed(jobs); print(f"对数：源码里没收进来的用例 {len(lost)} 个", flush=True)
    if lost: sys.exit("\n".join(["这些不会跑，算没过：", *lost]))
t, total, bad = time.time(), 0, 0
# 用例大半时间在等自己起的子进程，并发比核多才喂得饱：CI 的 macOS 机器 3 个核、上面给的是 cpu_count=6，6 个并发时「脚本测试」一步 485 秒，12 个 348 秒。再多不见效（四倍 359 秒），还会把量时间的几条用例挤红，别往上加
with concurrent.futures.ThreadPoolExecutor((os.cpu_count() or 4) * (2 if os.environ.get("GITHUB_ACTIONS") == "true" else 1)) as ex:
    for (f, c), r in ex.map(run, jobs):
        n = re.search(r"Ran (\d+) test", r.stderr); total += int(n[1]) if n else 0
        if k := re.search(r"(?m)^(?:OK|FAILED) \([^)]*skipped=(\d+)", r.stderr):  # 只有跳过了才重跑一遍带名字的
            skips += int(k[1]); v = subprocess.run([sys.executable, "-I", str(f), c, "-v"], capture_output=True, text=True, timeout=600).stderr
            print(f"跳过  {f.name} {c}\n" + "\n".join(re.findall(r"(?m)^(?:test\S* \(.*\)\n)?.*\.\.\. skipped .*$", v)))
            if skips > most: bad += 1; print(f"累计跳过 {skips} 项，多过允许的 {most} 项")
        print("".join(re.findall(r"(?m)^法器 .*\n", r.stderr)), end="")  # 哪个法器跑了整套、哪个没跑，test_arsenal.py 写在这里
        if r.returncode or not n: bad += 1; print(f"没过  {f.name} {c}\n{r.stderr[-1500:]}")
print(f"{total} 项，{bad} 项没过，{time.time() - t:.0f} 秒")
sys.exit(bool(bad))
