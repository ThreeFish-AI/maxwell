"""Copilot 设了配额守卫：发几次流式请求以后开始换下一家。每次 prompt 100（缓存 40）、输出 7。用法：copq.py <临时目录> <标签> <假上游端口> <代理端口>"""
import json, os, pathlib, shutil, socket, subprocess, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import drive
tmp, label, fake, port = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
drive.FAKE = f"http://127.0.0.1:{fake}"; drive.PORT = port; drive.BASE = f"http://127.0.0.1:{port}"
for p in (fake, port):
    with socket.socket() as s: assert s.connect_ex(("127.0.0.1", p)) != 0
f = subprocess.Popen([sys.executable, str(pathlib.Path(__file__).parent / "fake_upstream.py"), str(fake)]); time.sleep(1)
home = f"{tmp}/h-copq-{label}"; shutil.rmtree(home, ignore_errors=True); os.makedirs(home, mode=0o700)
c = drive.config("copilot"); z = drive.config("two")["vendors"][0]; z["base_url"] = f"{drive.FAKE}/p2"
c["tiers"] = ["copilot", "zhipu"]; c["vendors"].append(z)
c["vendors"][0]["quota_guard"] = {"enabled": True, "token_budget": 1000, "window_hours": 24.0, "threshold_percent": 95.0, "probe_interval_seconds": 3600}
cfg = f"{home}/c.yaml"; json.dump(c, open(cfg, "w")); px = drive.Proxy(tmp, f"{tmp}/venv-{label}", home, cfg, f"{home}/p.log")
try:
    cl = drive.httpx.Client(timeout=20, trust_env=False); assert px.wait(cl); who = []
    for i in range(14):
        cl.post(f"{drive.FAKE}/_reset"); r = drive.send(cl, "POST", "/v1/messages", drive.cc("[[copilot:clean]]")); time.sleep(.05)
        who.append(",".join(u["tier"] for u in cl.get(f"{drive.FAKE}/_log").json()))
    n = next((i for i, w in enumerate(who) if w != "copilot"), len(who))
    st = cl.get(drive.BASE + "/api/status").json(); q = [t.get("quota_guard") for t in st.get("tiers", []) if t.get("name") == "copilot"]
    print(label, f"前 {n} 次走 copilot，之后换家；", who, json.dumps(q, ensure_ascii=False)[:300])
finally: px.stop(); f.terminate()
