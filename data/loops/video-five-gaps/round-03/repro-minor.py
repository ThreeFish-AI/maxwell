"""复现评审说的：升版那一支会带错字幕；--minor 收不收整稿重写。真建集、真跑仓库脚本，只有 uv、remotion、edge-tts、pnpm 是假的。"""
import os, pathlib, sys, tempfile, time
R = pathlib.Path("/Users/cm.huang/orca/workspaces/vibe-video/video-five-gaps"); sys.dont_write_bytecode = True
sys.path[:0] = [str(R / "tests"), str(R / "scripts")]
import gates
root = pathlib.Path(tempfile.mkdtemp()); seed = gates.make_seed(root / "seed_root") if False else gates.make_seed(root)
def ep(n): h = root / n; h.mkdir(); return gates.Episode(seed, h)
def go(e, *cmd):
    r = e.pl(*cmd); time.sleep(0.05); return r
def must(e, *cmd):
    r = go(e, *cmd); assert r.ok, (cmd, r.out[-900:]); return r
def row(e): return next((l.strip() for l in go(e, "status").out.splitlines() if l.strip().startswith("归档")), "没有归档行")
def shown(e):
    for f in sorted(e.archive.rglob("*.srt")): print("     ", f.name, "→", [l for l in f.read_text().splitlines() if l and "-->" not in l and not l.isdigit()])
A = gates.ZH; B = [A[0], "第二句整个换了说法，举三样东西。", A[2]]; C = ["开头改成了另外的话题。", "这里换掉整段内容。", "末尾也全都不同了。"]
print("三、--minor 收不收整稿重写")
e = ep("three"); e.say(["先说今天讲什么。", "再举个例子。", "最后收尾。"]); must(e, "build"); must(e, "approve", "script", "--said", "可以"); e.edit(C); r = go(e, "approve", "script", "--minor", "润色"); print("   三句全换：退出码", r.code, "|", r.out.strip()[-160:]); print("   接着 tts：退出码", go(e, "tts").code)

print("   送去配音的：", e.dubbed)
