import json, os, pathlib, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import drive
tmp = sys.argv[1]
for i, v in enumerate(("old", "new")):
    drive.PORT = 19031 + i; drive.BASE = f"http://127.0.0.1:{drive.PORT}"; home = f"{tmp}/h-reset-{v}"; shutil.rmtree(home, ignore_errors=True); os.makedirs(home, mode=0o700)
    cfg = f"{home}/c.yaml"; json.dump(drive.config("two"), open(cfg, "w")); px = drive.Proxy(tmp, f"{tmp}/venv-{v}", home, cfg, f"{home}/p.log"); c = drive.httpx.Client(timeout=10, trust_env=False)
    try:
        assert px.wait(c)
        for b in ([1], {"vendors": "minimax"}, {"vendors": ["anthropic", "zhipu"]}):
            r = c.post(drive.BASE + "/api/reset", json=b); print(v, json.dumps(b), r.status_code, r.text[:140])
    finally: px.stop()
