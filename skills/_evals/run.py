"""脚本测试全跑一遍：python3 -I skills/_evals/run.py。按测试类拆开，四个一起跑，只打印没过的。"""
import concurrent.futures, pathlib, re, subprocess, sys, time

# 跳过的项数；带 --max-skips N 时，多过 N 的算没过
skips, most = 0, int(sys.argv[sys.argv.index("--max-skips") + 1]) if "--max-skips" in sys.argv else float("inf")
HERE = pathlib.Path(__file__).resolve().parent
jobs = [(f, c) for f in sorted(HERE.glob("test_*.py")) for c in re.findall(r"(?m)^class (\w+)\((?:unittest\.)?TestCase\)", f.read_text())]
run = lambda j: (j, subprocess.run([sys.executable, "-I", str(j[0]), j[1]], capture_output=True, text=True, timeout=600))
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
