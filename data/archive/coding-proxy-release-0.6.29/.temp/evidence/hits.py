"""Count upstream hits for the zhipu 429 scenarios, several rounds, fresh proxy per version."""
import json, os, shutil, sys
import drive
T = sys.argv[1]
client = drive.httpx.Client(timeout=40, trust_env=False)
for v in ("old", "new"):
    home = f"{T}/h-hits-{v}"
    shutil.rmtree(home, ignore_errors=True); os.makedirs(home, mode=0o700)
    cfg = f"{T}/cfg-hits.yaml"
    json.dump(drive.config("two"), open(cfg, "w"))
    px = drive.Proxy(T, f"{T}/venv-{v}", home, cfg, f"{T}/hits-{v}.log")
    try:
        assert px.wait(client)
        for scn in ("429", "429empty"):
            for stream in (False, True):
                seen = []
                for i in range(4):
                    client.post(f"{drive.BASE}/api/reset"); client.post(f"{drive.FAKE}/_reset")
                    r = drive.send(client, "POST", "/v1/messages", drive.cc(f"[[p1:{scn}]]", stream=stream))
                    up = [u["tier"] for u in client.get(f"{drive.FAKE}/_log").json()]
                    seen.append(f"{up.count('p1')}+{up.count('p2')}({r.get('status')})")
                print(v, scn, "stream" if stream else "nonstream", " ".join(seen))
    finally:
        px.stop()
