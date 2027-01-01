"""ut.py <测试文件> <并行数> <用例…>：一个用例一个进程，跟 run.py 一样；过了的一行，没过的打末尾。"""
import subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
f, n, cases = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
def one(c):
    t = time.time(); r = subprocess.run([sys.executable, "-I", f, c], capture_output=True, text=True); return c, r, time.time() - t
bad = 0
with ThreadPoolExecutor(n) as ex:
    for c, r, s in ex.map(one, cases):
        bad += bool(r.returncode); print(f"{'过' if not r.returncode else '没过'} {s:5.1f} 秒 {c}"); print("".join(x + "\n" for x in r.stderr.splitlines() if x.startswith("法器")) if not r.returncode else r.stderr[-2600:], end="")
print(f"{len(cases)} 条，{bad} 条没过")
