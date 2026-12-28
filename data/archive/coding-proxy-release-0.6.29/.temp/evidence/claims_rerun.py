"""Targeted old-vs-new checks for individual changelog claims.  usage: claims.py <tmp>"""

import atexit
import json
import os
import shutil
import subprocess
import sys

import drive

drive.PORT, drive.BASE = 18903, "http://127.0.0.1:18903"
drive.FAKE = "http://127.0.0.1:18904"
TMP = sys.argv[1]
client = drive.httpx.Client(timeout=8, trust_env=False)
RUNNING = []
atexit.register(lambda: [x.p.kill() for x in RUNNING if x.p.poll() is None])


def run(venv, home, *args, stdin=None):
    r = subprocess.run([f"{TMP}/venv-{venv}/bin/{args[0]}", *args[1:]], env=drive.env_for(TMP, home),
                       cwd=f"{TMP}/cwd", capture_output=True, text=True, input=stdin, timeout=60)
    return r.returncode, r.stdout + r.stderr


def fresh(name):
    home = f"{TMP}/h-claim-{name}"
    shutil.rmtree(home, ignore_errors=True)
    os.makedirs(home, mode=0o700)
    return home


def start(venv, home, cfg=None):
    assert drive.socket_free(), "port in use"
    px = drive.Proxy(TMP, f"{TMP}/venv-{venv}", home, cfg, f"{home}/proxy-{venv}.log")
    RUNNING.append(px)
    ok = px.wait(client)
    if not ok:
        px.stop()
    return px if ok else None


def yaml_file(name, data):
    path = f"{TMP}/cfg-claim-{name}.yaml"
    with open(path, "w") as fh:
        json.dump(data, fh)
    return path


def req(method, path, **kw):
    try:
        r = drive.httpx.request(method, drive.BASE + path, timeout=8, trust_env=False, **kw)
        return r.status_code
    except drive.httpx.HTTPError as exc:
        return type(exc).__name__


print("[admin api] bad bodies")
for venv in ("old", "new"):
    home = fresh(f"admin-{venv}")
    px = start(venv, home, yaml_file(f"admin-{venv}", drive.config("two")))
    token = run(venv, home, "coding-proxy", "config", "token")[1].strip().splitlines()[-1]
    h = {"x-coding-proxy-admin": token}
    out = []
    for label, path, body in (
        ("concurrency []", "/api/concurrency", []),
        ("concurrency limit=true", "/api/concurrency", {"tier": "zhipu", "model": "glm-5.1", "limit": True}),
        ("concurrency model=5", "/api/concurrency", {"tier": "zhipu", "model": 5, "limit": 2}),
        ("concurrency limit=21", "/api/concurrency", {"tier": "zhipu", "model": "glm-5.1", "limit": 21}),
        ("concurrency ok", "/api/concurrency", {"tier": "zhipu", "model": "glm-5.1", "limit": 2}),
        ("session-vendor key=null", "/api/session-vendor", {"session_key": None, "vendors": ["zhipu"]}),
        ("session-vendor []", "/api/session-vendor", []),
    ):
        out.append(f"{label}={req('PUT', path, json=body, headers=h)}")
    print(f"  {venv}:", "; ".join(out))
    px.stop()

print("[stored secret] the upgrade-test home: enable zhipu with the key saved by 0.6.28")
home = f"{TMP}/up-home"
for args in (("vendors.zhipu.enabled", "true"), ("vendors.zhipu.base_url", f"{drive.FAKE}/p2"),
             ("tiers", '["zhipu"]')):
    assert run("new", home, "coding-proxy", "config", "set", *args)[0] == 0, args
for venv in ("new", "old"):
    px = start(venv, home)
    r = drive.send(client, "POST", "/v1/messages", drive.cc(stream=False))
    code, text = run(venv, home, "coding-proxy", "usage")
    print(f"  {venv}: request -> {r['status']} {r['body'].get('id') or r['body']} | `usage` exit={code}, lines={len(text.splitlines())}")
    px.stop()
print("[version]", " ".join(run("clean", fresh("ver"), "python", "-I", "-c",
      "import coding.proxy, importlib.metadata as m; print(coding.proxy.__version__, m.version('coding-proxy'))")[1].split()))
