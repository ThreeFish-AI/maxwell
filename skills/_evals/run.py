"""脚本测试全跑一遍：python3 -I skills/_evals/run.py。按测试类拆开，四个一起跑，只打印没过的。"""
import concurrent.futures, pathlib, re, subprocess, sys, time

HERE = pathlib.Path(__file__).resolve().parent
jobs = [(f, c) for f in sorted(HERE.glob("test_*.py")) for c in re.findall(r"(?m)^class (\w+)\((?:unittest\.)?TestCase\)", f.read_text())]
run = lambda j: (j, subprocess.run([sys.executable, "-I", str(j[0]), j[1]], capture_output=True, text=True, timeout=600))
t, total, bad = time.time(), 0, 0
with concurrent.futures.ThreadPoolExecutor(4) as ex:
    for (f, c), r in ex.map(run, jobs):
        n = re.search(r"Ran (\d+) test", r.stderr); total += int(n[1]) if n else 0
        if r.returncode or not n: bad += 1; print(f"没过  {f.name} {c}\n{r.stderr[-1500:]}")
print(f"{total} 项，{len(jobs)} 组，{bad} 组没过，{time.time() - t:.0f} 秒")
sys.exit(bool(bad))
