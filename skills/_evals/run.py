"""脚本测试全跑一遍：python3 -I skills/_evals/run.py。按测试类拆开，四个一起跑，只打印没过的。"""
import concurrent.futures, pathlib, re, subprocess, sys, time

# 跳过的项数；带 --max-skips N 时，多过 N 的算没过
skips, most = 0, int(sys.argv[sys.argv.index("--max-skips") + 1]) if "--max-skips" in sys.argv else float("inf")
HERE = pathlib.Path(__file__).resolve().parent
jobs = [(f, c) for f in sorted(HERE.glob("test_*.py")) for c in re.findall(r"(?m)^class (\w+)\((?:unittest\.)?TestCase\)", f.read_text())]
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
with concurrent.futures.ThreadPoolExecutor(4) as ex:
    for (f, c), r in ex.map(run, jobs):
        n = re.search(r"Ran (\d+) test", r.stderr); total += int(n[1]) if n else 0
        if k := re.search(r"(?m)^(?:OK|FAILED) \([^)]*skipped=(\d+)", r.stderr):  # 只有跳过了才重跑一遍带名字的
            skips += int(k[1]); v = subprocess.run([sys.executable, "-I", str(f), c, "-v"], capture_output=True, text=True, timeout=600).stderr
            print(f"跳过  {f.name} {c}\n" + "\n".join(re.findall(r"(?m)^(?:test\S* \(.*\)\n)?.*\.\.\. skipped .*$", v)))
            if skips > most: bad += 1; print(f"累计跳过 {skips} 项，多过允许的 {most} 项")
        if r.returncode or not n: bad += 1; print(f"没过  {f.name} {c}\n{r.stderr[-1500:]}")
print(f"{total} 项，{len(jobs)} 组，{bad} 组没过，{time.time() - t:.0f} 秒")
sys.exit(bool(bad))
