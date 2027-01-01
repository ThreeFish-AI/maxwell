"""pt.py <技能目录> <主目录> <结果文件> [--jobs N] [文件…]：vibe-video 的测试一份文件一个进程，慢的先跑，边跑边记。"""
import argparse, concurrent.futures as cf, json, os, pathlib, re, subprocess, sys, tempfile, time, xml.etree.ElementTree as ET
p = argparse.ArgumentParser(); p.add_argument("skill"); p.add_argument("home"); p.add_argument("out"); p.add_argument("--jobs", type=int, default=4); p.add_argument("--py", default=None); p.add_argument("files", nargs="*")
a = p.parse_args(); root = pathlib.Path(a.skill)
SLOW = ["test_approvals", "test_check_series", "test_check_script", "test_skeleton", "test_stages", "test_deliver", "test_init_workspace", "test_config"]
fs = [root / f for f in a.files] or sorted(root.glob("tests/**/test_*.py"), key=lambda f: (SLOW.index(f.stem) if f.stem in SLOW else 99, -f.stat().st_size))
env = {**os.environ, "HOME": a.home, "UV_CACHE_DIR": "/Users/cm.huang/.cache/uv", "PYTHONDONTWRITEBYTECODE": "1"}
def one(f):
    x = tempfile.mktemp(suffix=".xml"); t = time.time()
    r = subprocess.run([a.py or sys.executable, "-m", "pytest", str(f.relative_to(root)), "-q", "-p", "no:cacheprovider", f"--junitxml={x}", "-o", "junit_family=xunit2"], cwd=root, env=env, capture_output=True, text=True)
    cases = [(c.get("classname") + "::" + c.get("name"), float(c.get("time")), "没过" if c.find("failure") is not None or c.find("error") is not None else "跳过" if c.find("skipped") is not None else "过") for c in ET.parse(x).iter("testcase")] if os.path.exists(x) else []
    return f.relative_to(root).as_posix(), r.returncode, round(time.time() - t, 1), cases, (r.stdout + r.stderr)[-3000:] if r.returncode else (r.stdout.strip().splitlines() or [""])[-1]
t0, got = time.time(), []
with cf.ThreadPoolExecutor(a.jobs) as ex:
    for r in cf.as_completed([ex.submit(one, f) for f in fs]):
        r = r.result(); got.append(r); print(f"{'过  ' if r[1] in (0, 5) else '没过'} {r[2]:>6}s {len(r[3]):>4} 条  {r[0]}" + ("" if r[1] in (0, 5) else "\n" + r[4]), flush=True)
        pathlib.Path(a.out).write_text(json.dumps(got, ensure_ascii=False))
print(f"{len(got)} 份，{sum(r[1] not in (0, 5) for r in got)} 份没过，{sum(len(r[3]) for r in got)} 条，跳过 {sum(c[2] == '跳过' for r in got for c in r[3])} 条，各份加起来 {sum(r[2] for r in got):.0f} 秒，墙上时间 {time.time() - t0:.0f} 秒")
