"""一个版本一套端口，四个能同时跑。用法：one.py <临时目录> <标签> <假上游端口> <代理端口>"""
import subprocess, sys, time, socket, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import drive
tmp, label, fake, port = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
drive.FAKE = f"http://127.0.0.1:{fake}"; drive.PORT = port; drive.BASE = f"http://127.0.0.1:{port}"
for p in (fake, port):
    with socket.socket() as s:
        assert s.connect_ex(("127.0.0.1", p)) != 0, f"{p} 有人用"
f = subprocess.Popen([sys.executable, str(pathlib.Path(__file__).parent / "fake_upstream.py"), str(fake)])
try:
    time.sleep(1); drive.run(tmp, label, f"{tmp}/venv-{label}")
finally:
    f.terminate()
