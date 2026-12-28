import os, shutil, sqlite3, subprocess, sys
import drive
drive.PORT, drive.BASE, drive.FAKE = 18903, "http://127.0.0.1:18903", "http://127.0.0.1:18904"
T = sys.argv[1]
home = f"{T}/h-secretflow"
shutil.rmtree(home, ignore_errors=True); os.makedirs(home, mode=0o700)
def run(v, *a, stdin=None):
    return subprocess.run([f"{T}/venv-{v}/bin/coding-proxy", *a], env=drive.env_for(T, home), cwd=f"{T}/cwd",
                          capture_output=True, text=True, input=stdin, timeout=60).returncode
for a in (("config", "set", "vendors.zhipu.base_url", f"{drive.FAKE}/p2"), ("config", "set", "tiers", '["zhipu"]')):
    assert run("old", *a) == 0, a
assert run("old", "config", "set-secret", "vendors.zhipu.api_key", "--stdin", stdin="test-not-a-real-key\n") == 0
client = drive.httpx.Client(timeout=10, trust_env=False)
for v in ("old", "new", "old"):
    assert drive.socket_free()
    px = drive.Proxy(T, f"{T}/venv-{v}", home, None, f"{home}/proxy.log")
    try:
        assert px.wait(client)
        r = drive.send(client, "POST", "/v1/messages", drive.cc(stream=False))
        print(f"  {v}: stored key from 0.6.28 -> {r['status']} {r['body'].get('id')}")
    finally:
        px.stop()
