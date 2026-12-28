"""逐条拆掉关键的一句，对应的测试应该变红。跑完原样放回。"""
import pathlib, subprocess, sys

I, K, V = "skills/internalization/scripts/intake.py", "skills/perception/scripts/kb.py", "skills/influence/scripts/videos.py"
T, O = "skills/_evals/test_scripts.py", "skills/_evals/test_off_old_repo.py"
LOCK_TEST = "Convert.test_两个一起装_后来的退出说有人在装_不碰先装的"
MINE = "Convert.test_不是自己装过的目录_点名停下_一个文件都不动"
SWAP = "Convert.test_换目录那几秒断了_下次先放回原来那份_装失败也还在"
STAMP = "Convert.test_记号写到一半失败_新建的删掉_原来那份连记号放回去"
STOP = "Convert.test_装的当中被停_子进程一起停_半成品删掉_原来那份在_装完信号处理还回去"
LINK = "Convert.test_记号被软链接占着或环境目录是软链接就停_不顺着写出去"
PUSH = "Kb.test_链接钉的版本里没有或不一样的_成稿不给链接_检索和原文带标记"
CASES = [
    ("1 不加锁", I, "        try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)\n        except BlockingIOError: sys.exit(f\"另一个进程正在往 {root} 装，等它装完再试\")\n", "", T, LOCK_TEST),
    ("1 不查锁文件软链接", I, "    plain(\".lock\"); plain(\"lock.sha256\"); mine()", "    plain(\"lock.sha256\"); mine()", T, LINK),
    ("2 不认目录", I, "if not ours(root): sys.exit(", "if False: sys.exit(", T, MINE),
    ("3 不先放回", I, "        recover(root)\n", "", T, SWAP),
    ("4 不删半个记号", I, "            if stamped: (root / \"lock.sha256\").unlink(missing_ok=True)", "            pass", T, STAMP),
    ("4 半套也放记号", I, "            if os.path.lexists(root / name): return\n            (old / name).rename(root / name)", "            if not os.path.lexists(root / name): (old / name).rename(root / name)", T, STAMP),
    ("5 不接信号", I, "    with stoppable(signal.SIGTERM, signal.SIGHUP), alone(root) as held:", "    with alone(root) as held:", T, STOP),
    ("5 不还原处理", I, "        for s, handler in before.items(): signal.signal(s, handler)", "        pass", T, STOP),
    ("6 不比对", K, "    gone = unpushed(head)\n", "    gone = []\n", T, PUSH),
    ("6 整条原样比", K, "    lines = block.split(\"\\n\")\n    while lines and re.fullmatch(r\"\\s*(?:-{3,}|<a\\s[^>]*></a>)?\\s*\", lines[-1]): lines.pop()\n    return \"\\n\".join(lines)", "    return block", T, PUSH),
    ("7 不并素材库名字", V, "    return named | {p.name for p in (OUT / \"takes\").glob(\"*\")}", "    return named", O, "Videos"),
    ("8 收尾不忽略信号", I, "            for s in (signal.SIGTERM, signal.SIGHUP): signal.signal(s, signal.SIG_IGN)  # 装好了，只剩清理：别再打断\n", "", T, "Convert.test_装完了在收尾时被停_清理照样跑完_不报停下了"),
    ("9 没法比还给链接", K, "            if gone is None and r[\"src\"] != \"corpus\": return f\"（《{r['title'][:60]}》）\"  # 没法比就当打不开\n", "", T, "Kb.test_没有同步仓库_精读和踩坑记录成稿只写标题_索引里的链接不动"),
]
for name, path, old, new, test, what in CASES:
    f = pathlib.Path(path); s = f.read_text()
    assert s.count(old) == 1, (name, old)
    f.write_text(s.replace(old, new))
    try:
        r = subprocess.run([sys.executable, "-I", test, what], capture_output=True, text=True, timeout=600)
        print(f"{name:12} {'红' if r.returncode else '还是绿！'}  {r.stderr.strip().splitlines()[-1]}", flush=True)
    finally:
        f.write_text(s)
