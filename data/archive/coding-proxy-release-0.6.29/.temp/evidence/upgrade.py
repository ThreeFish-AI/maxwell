"""0.6.28 creates config/db -> 0.6.29 opens them -> 0.6.28 opens them again.  usage: upgrade.py <tmp>"""

import atexit
import json
import os
import shutil
import socket
import sqlite3
import subprocess
import sys

import drive

drive.PORT, drive.BASE = 18903, "http://127.0.0.1:18903"
drive.FAKE = "http://127.0.0.1:18904"
TMP = sys.argv[1]
HOME = f"{TMP}/up-home"
OLD, NEW = f"{TMP}/venv-old", f"{TMP}/venv-new"
client = drive.httpx.Client(timeout=30, trust_env=False)


def cli(venv, *args, stdin=None):
    r = subprocess.run([f"{venv}/bin/coding-proxy", *args], env=drive.env_for(TMP, HOME), cwd=f"{TMP}/cwd",
                       capture_output=True, text=True, input=stdin, timeout=60)
    return r.returncode, (r.stdout + r.stderr).strip()


RUNNING = []
atexit.register(lambda: [x.p.kill() for x in RUNNING if x.p.poll() is None])


def start(venv, tag):
    assert socket.socket().connect_ex(("127.0.0.1", drive.PORT)) != 0, "port in use"
    px = drive.Proxy(TMP, venv, HOME, None, f"{TMP}/up-{tag}.log")
    RUNNING.append(px)
    if not px.wait(client):
        px.stop()
        print(tag, "START FAILED", open(f"{TMP}/up-{tag}.log").read()[-1500:])
        raise SystemExit(1)
    return px


def query(db, sql):
    with sqlite3.connect(f"{HOME}/{db}", timeout=10) as c:
        return c.execute(sql).fetchall()


def usage_rows():
    return query("usage.db", "select id, vendor, model_requested, input_tokens, output_tokens, cache_read_tokens, "
                             "success from usage_log order by id")


def snapshot(venv):
    code, text = cli(venv, "config", "export")
    assert code == 0, text
    return {"export": text.splitlines(), "sections": query("config.db", "select section, revision, data from config_section order by section"),
            "history": query("config.db", "select id, actor, sections from config_history order by id"),
            "secrets": query("config.db", "select path, kind from secret order by path"), "usage_rows": usage_rows()}


def change(venv, path, value):
    code, text = cli(venv, "config", "set", path, value)
    print(f"  config set {path} {value[:40]} -> exit {code}", "" if code == 0 else text[-300:])


def traffic(n):
    for i in range(n):
        for stream in (True, False):
            r = drive.send(client, "POST", "/v1/messages", drive.cc(stream=stream, sid=f"up{i}"))
            assert r["status"] == 200, r
    r = drive.send(client, "POST", "/api/openai/v1/chat/completions",
                   {"model": "gpt-x", "messages": [{"role": "user", "content": "hi"}]})
    assert r["status"] == 200, r


def delta(a, b, title):
    out = []
    drive.walk(a, b, "", out)
    print(f"--- {title}: {len(out)} differences")
    for line in out[:12]:
        print("   ", line)


shutil.rmtree(HOME, ignore_errors=True)
os.makedirs(HOME, mode=0o700)

print("[1] 0.6.28 first boot (no -c), edit settings, send traffic")
px = start(OLD, "old1")
px.stop()
print("  generated:", sorted(f for f in os.listdir(HOME) if not f.endswith(("-shm", "-wal"))))
change(OLD, "tiers", '["anthropic"]')
change(OLD, "vendors.anthropic.base_url", f"{drive.FAKE}/p1")
change(OLD, "native_api.openai.base_url", f"{drive.FAKE}/openai")
change(OLD, "vendors.zhipu.concurrency.models", '{"glm-zero": 0, "glm-thirty": 30}')
change(OLD, "logging.level", "DEBUG")
code, text = cli(OLD, "config", "set-secret", "vendors.zhipu.api_key", "--stdin", stdin="test-not-a-real-key\n")
print("  config set-secret -> exit", code)
px = start(OLD, "old2")
traffic(3)
s1 = snapshot(OLD)
print("  usage rows:", len(s1["usage_rows"]), "| history:", len(s1["history"]), "| secrets:", s1["secrets"],
      "| `usage` cmd exit:", cli(OLD, "usage", "-p", str(drive.PORT))[0])
px.stop()

print("[2] same home, 0.6.29")
px = start(NEW, "new1")
s2 = snapshot(NEW)
delta(s1, s2, "0.6.28 -> 0.6.29 first open")
change(NEW, "vendors.anthropic.timeout_ms", "200000")
change(NEW, "logging.level", "warning")
change(NEW, "logging.level", "verbose")
traffic(1)
s3 = snapshot(NEW)
print("  usage rows:", len(s3["usage_rows"]), "| old rows unchanged:", s3["usage_rows"][: len(s1["usage_rows"])] == s1["usage_rows"],
      "| history:", len(s3["history"]))
px.stop()

print("[3] same home, back to 0.6.28")
px = start(OLD, "old3")
s4 = snapshot(OLD)
delta(s3, s4, "0.6.29 -> 0.6.28 reopen")
change(OLD, "logging.level", "INFO")
traffic(1)
print("  usage rows:", len(usage_rows()), "| earlier rows unchanged:", usage_rows()[: len(s3["usage_rows"])] == s3["usage_rows"],
      "| history:", len(query("config.db", "select id from config_history")))
px.stop()
