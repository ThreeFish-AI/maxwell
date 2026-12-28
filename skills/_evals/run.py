"""脚本测试全跑一遍：python3 -I skills/_evals/run.py。一个用例一个进程，有几个核就几个一起跑，只打印没过的。"""
import ast, concurrent.futures, os, pathlib, re, subprocess, sys, time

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
t, total, bad = time.time(), 0, 0
with concurrent.futures.ThreadPoolExecutor(os.cpu_count() or 4) as ex:
    for (f, c), r in ex.map(run, jobs):
        n = re.search(r"Ran (\d+) test", r.stderr); total += int(n[1]) if n else 0
        if r.returncode or not n: bad += 1; print(f"没过  {f.name} {c}\n{r.stderr[-1500:]}")
print(f"{total} 项，{bad} 项没过，{time.time() - t:.0f} 秒")
sys.exit(bool(bad))
