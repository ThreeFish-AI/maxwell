"""同一份家目录，两版各起一次，比 Dashboard 用到的只读接口。口令只在进程里用，不打印。"""
import json, os, pathlib, re, shutil, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import drive
tmp = sys.argv[1]; got = {}
for i, v in enumerate(("old", "clean")):
    home = f"{tmp}/h-cfgapi-{v}"; shutil.rmtree(home, ignore_errors=True); shutil.copytree(f"{tmp}/up-home", home); os.chmod(home, 0o700)
    drive.PORT = 18997 + i; drive.BASE = f"http://127.0.0.1:{drive.PORT}"
    px = drive.Proxy(tmp, f"{tmp}/venv-{v}", home, None, f"{home}/p.log"); c = drive.httpx.Client(timeout=20, trust_env=False)
    try:
        assert px.wait(c)
        tok = subprocess.run([f"{tmp}/venv-{v}/bin/coding-proxy", "config", "token"], env=drive.env_for(tmp, home), cwd=f"{tmp}/cwd", capture_output=True, text=True).stdout.strip().splitlines()[-1]
        h = {"x-coding-proxy-admin": tok}
        for p in sys.argv[2:]:
            r = c.get(drive.BASE + p, headers=h)
            try: b = r.json()
            except ValueError: b = r.text[:200]
            got.setdefault(p, {})[v] = (r.status_code, b)
    finally: px.stop()
for p, d in got.items():
    out = []; drive.walk(d["old"][1], d["clean"][1], "", out)
    out = [x.replace(str(18997), "PORT").replace(str(18998), "PORT") for x in out if not re.search(r"uptime|started|_at|time|18997|home|path", x.split(":")[0], re.I)]
    print(p, d["old"][0], d["clean"][0], f"差 {len(out)} 处"); [print("   ", x[:220]) for x in out[:8]]
