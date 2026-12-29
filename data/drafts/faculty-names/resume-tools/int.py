import glob, os, signal, subprocess, sys, time
for sig in (signal.SIGINT, signal.SIGTERM):
    p = subprocess.Popen([sys.executable, "-B", sys.argv[1], sys.argv[2], "13"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    seen = False
    while p.poll() is None and not seen: seen = bool(glob.glob("/private/tmp/faculty-names-*")); time.sleep(0.01)
    time.sleep(0.3)
    if p.poll() is None: os.killpg(p.pid, sig) if sig == signal.SIGINT else p.send_signal(sig)
    p.wait(20); time.sleep(0.5)
    print(sig.name, "见到临时目录", seen, "退出", p.returncode, "残留", glob.glob("/private/tmp/faculty-names-*"))
