"""照第 1 轮评审的做法，在系统临时目录的克隆里弄坏真的法器，看打什么。
用法：scenes.py old|new <场景…>。old 是 fbcb5faf 原样；new 是把工作区里改过的文件盖上去、先提交成 main 那一笔。一个场景一个克隆，用完删掉。"""
import os, pathlib, re, shutil, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path(__file__).resolve().parents[3]; BASE = "fbcb5faf"; WHO = {f"GIT_{a}_{b}": v for a in ("AUTHOR", "COMMITTER") for b, v in (("NAME", "o"), ("EMAIL", "o@x.y"))}
AT = "skills/arsenal"
def sh(*a, cwd=None, env=None): return subprocess.run(list(map(str, a)), cwd=cwd, env={**os.environ, **WHO, **(env or {})}, capture_output=True, text=True)
def git(d, *a):
    r = sh("git", "-C", d, *a)
    if r.returncode: raise SystemExit(f"git {a}：{r.stderr}")
    return r.stdout.strip()
def save(d, msg): git(d, "add", "-A"); git(d, "commit", "-q", "--no-verify", "--allow-empty", "-m", msg); return git(d, "rev-parse", "HEAD")
def clone(which):
    d = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="arsenal-r1-"))) / "home"
    sh("git", "clone", "-q", "--shared", "--no-checkout", "--no-tags", ROOT, d); git(d, "config", "gc.auto", "0"); git(d, "config", "maintenance.auto", "false"); git(d, "sparse-checkout", "set", "--no-cone", "/*", "!/corpus/", "!/apps/", "!/data/", "!/docs/research/"); git(d, "checkout", "-q", "--detach", BASE)
    if which == "new":
        for f in sh("git", "-C", ROOT, "diff", "--name-only", "-z", BASE).stdout.split("\0"):
            if f: (d / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy(ROOT / f, d / f)
    main(d, save(d, "main 上的样子")); return d
def main(d, at): git(d, "update-ref", "refs/remotes/origin/main", at)
def edit(d, f, fn): p = d / AT / f; p.write_text(fn(p.read_text()))
def run(d, *cases, env=None):
    """一条用例一个进程；回（用例, 退出码, 法器开头的和报错的几行）。"""
    def one_(c): t = time.time(); return c, sh(sys.executable, "-I", "-B", "skills/_evals/test_arsenal.py", c, cwd=d, env=env), time.time() - t
    with ThreadPoolExecutor(2) as ex:
        for c, r, s in ex.map(one_, cases):
            said = [x[:420] for x in r.stderr.splitlines() if re.match(r"法器 |AssertionError|FAILED|OK$|ERROR|E  |.*(断了|语法错|跟目录名不一样|退出码|漂移)", x)]
            if said == ["OK"]: continue  # 没轮到它跑的摞
            print(f"  [{'绿' if not r.returncode else '红'}] {c} {s:.0f} 秒"); print("".join(f"      {x}\n" for x in said[:9]), end="", flush=True)
def tidy(d): shutil.rmtree(d.parent, ignore_errors=True)
SCRIPT = {"vibe-stock": "batch/digest.py", "vibe-tts": "scripts/vibe_tts_server.py", "vibe-video": "scripts/landing_anchor_check.py", "guided-learn": "evals/scripts/measure_tokens.py"}
def bad3(d, n, which):
    if "断链" in which: edit(d, f"{n}/README.md", lambda t: t + "\n见[没有这一份](references/没有这一份.md)。\n")
    if "name" in which: edit(d, f"{n}/SKILL.md", lambda t: re.sub(r"(?m)^name: .*$", "name: " + n.replace("-", ""), t, count=1))
    if "语法错" in which:
        edit(d, f"{n}/{SCRIPT[n]}", lambda t: t + "\nx = (\n")
def one(which, n, *kinds):
    """弄坏它的那个 PR，和合进去以后下一个没碰它的 PR，各跑一遍。"""
    case = "Arsenal.test_清单4_" + n.replace("-", "_"); d = clone(which)
    try:
        for kind in kinds:
            start = git(d, "rev-parse", "origin/main"); git(d, "checkout", "-q", "--detach", start); bad3(d, n, kind); tip = save(d, f"弄坏 {n}")
            print(f" {n}，{kind}：弄坏它的那个 PR"); run(d, case)
            if which == "old": main(d, tip); edit_root(d); save(d, "没碰法器"); print(f" {n}，{kind}：合进去以后，下一个只改根目录 README 的 PR"); run(d, case); main(d, start)
    finally: tidy(d)
def edit_root(d): p = d / "README.md"; p.write_text(p.read_text() + "\n")
def voice(which):
    d = clone(which)
    try:
        hit = [f for f in git(d, "ls-files", f"{AT}/vibe-tts").splitlines() if "zh-CN-YunxiNeural" in (d / f).read_text(errors="ignore")]
        for f in hit: (d / f).write_text((d / f).read_text().replace("zh-CN-YunxiNeural", "zh-CN-XiaoxiaoNeural"))
        save(d, "换默认音色"); print(f" vibe-tts 换默认音色（{len(hit)} 份），别的没动"); run(d, "Arsenal.test_清单4_vibe_tts", "Arsenal.test_清单4_vibe_video", *(f"VibeVideo.test_清单4_第{k:02}摞" for k in range(1, 25)))
    finally: tidy(d)
def lean(which):
    d = clone(which)
    try: edit(d, "vibe-tts/README.md", lambda t: t + "\n"); save(d, "碰过、没弄坏"); print(" 只碰了 vibe-tts、没弄坏"); run(d, "Arsenal.test_清单4_vibe_video", *(f"VibeVideo.test_清单4_第{k:02}摞" for k in range(1, 25)))
    finally: tidy(d)
def noimport(which):
    """vibe-tts 整个 import 不进来：补跑名单外的那 5 份（engine_dispatch 等）会红的那种坏法，快检抓不抓得到。"""
    d = clone(which)
    try: edit(d, "vibe-tts/scripts/vibe_tts_audio.py", lambda t: "raise SystemExit('故意弄坏的 vibe-tts')\n" + t); save(d, "弄坏 vibe-tts"); print(" vibe-tts 的 vibe_tts_audio.py 一 import 就退出"); run(d, "Arsenal.test_清单4_vibe_tts", "Arsenal.test_清单4_vibe_video")
    finally: tidy(d)
def green(which):
    """没弄坏的时候打什么：手动触发；只碰了 vibe-stock 的 PR。"""
    d = clone(which)
    try:
        edit_root(d); save(d, "没碰法器"); print(" 没弄坏，GITHUB_EVENT_NAME=workflow_dispatch"); run(d, "Arsenal.test_清单4_vibe_stock", env={"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "workflow_dispatch"})
        edit(d, "vibe-stock/README.md", lambda t: t + "\n"); save(d, "碰过、没弄坏"); print(" 只碰了 vibe-stock、没弄坏，pull_request"); run(d, "Arsenal.test_清单4_vibe_stock", "Arsenal.test_清单4_guided_learn", env={"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": "pull_request"})
    finally: tidy(d)
def manual(which):
    d = clone(which)
    try:
        edit(d, "vibe-stock/scripts/lens.py", lambda t: t.replace('if __name__ == "__main__":', "if __name__ == \"__main__\":\n    if '--selftest' in __import__('sys').argv: raise SystemExit('故意弄坏的')", 1)); save(d, "第一笔弄坏自检"); edit_root(d); save(d, "第二笔没碰法器")
        for by in ("workflow_dispatch", "pull_request"): print(f" 第一笔弄坏 lens.py 的自检，第二笔只改根目录 README，GITHUB_EVENT_NAME={by}"); run(d, "Arsenal.test_清单4_vibe_stock", env={"GITHUB_ACTIONS": "true", "GITHUB_EVENT_NAME": by})
    finally: tidy(d)
def gone(which):
    d = clone(which); user = d.parent / "user"
    try:
        for p in (".claude/skills", ".agents/skills"):
            (user / p).mkdir(parents=True)
            for n in ("guided-learn", "vibe-stock", "vibe-tts", "vibe-video"): (user / p / n).symlink_to(d / AT / n)
        code = "import sys; sys.path[:0] = ['skills/internalization/scripts', 'skills/influence/scripts']; import home, pathlib; home.real_home = lambda: pathlib.Path(sys.argv[1]); print(home.arsenal())"
        ask = lambda: sh(sys.executable, "-B", "-c", code, user, cwd=d, env={"MAXWELL_HOME": str(d)}); show = lambda what: print(f" {what}：{(r := ask()).stdout.strip().replace(str(d.parent), '…')}{r.stderr[-300:]}")
        show("四个都在"); (d / AT / "vibe-tts/SKILL.md").unlink(); show("只删 vibe-tts 的 SKILL.md"); shutil.rmtree(d / AT / "vibe-tts"); show("整个 vibe-tts 目录没了")
    finally: tidy(d)
if __name__ == "__main__":
    which = sys.argv[1]
    for s in sys.argv[2:]:
        t = time.time(); print(f"【{'改之前' if which == 'old' else '改之后'}】{s}", flush=True); f, *a = s.split(":"); {"one": one, "voice": voice, "lean": lean, "manual": manual, "green": green, "noimport": noimport, "gone": gone}[f](which, *a); print(f"  （{time.time() - t:.0f} 秒）", flush=True)
