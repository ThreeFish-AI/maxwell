"""整集找不到的边角：没有 .sha 可查、库根进不去、只剩一句认得出。用法：lost.py <仓库>"""
import contextlib, io, os, pathlib, sys, tempfile, traceback
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from lab import Ep, JUNK, ta, tts
def sha(e, *ids, how=None):
    for sid in ids or ("p4-01", "p4-02", "p5-01", "p5-02"):
        p = e.audio / f"{sid}.sha"; p.unlink() if how is None else p.write_bytes(how)
def fresh(e): [p.unlink() for p in e.audio.glob("p*")]
away = lambda e: (e.store / "ep").rename(e.store / "old-name")
CASES = {
    "库根进不去，一句没 .sha": lambda e: (sha(e, "p4-02"), e.store.chmod(0)),
    "库根进不去，整集没 .sha": lambda e: (sha(e), e.store.chmod(0)),
    "这一集的目录读不了，整集没 .sha": lambda e: (sha(e), (e.store / "ep").chmod(0)),
    "目录不存在，新 worktree 什么都没有": lambda e: (fresh(e), away(e)),
    "目录不存在，整集没 .sha（.tempo 还在）": lambda e: (sha(e), away(e)),
    "目录不存在，整集 .sha 是乱码": lambda e: (sha(e, how=b"\xff" * 9), away(e)),
    "目录在但是空的，新 worktree": lambda e: (fresh(e), away(e), (e.store / "ep").mkdir()),
    "三句没 .sha，剩一句缺 raw": lambda e: (e.raw("p5-02").unlink(), sha(e, "p4-01", "p4-02", "p5-01")),
    "新 worktree，库是好的": fresh,
}
for name, harm in CASES.items():
    with tempfile.TemporaryDirectory(dir="/private/tmp", prefix="vvl-") as d:
        e = Ep("neutral", d); e.dub(); assert e.tempo() == "" and e.check() == []
        harm(e)
        try:
            with contextlib.redirect_stderr(io.StringIO()): m, c = e.tempo(), e.check()
        except Exception as x: m = c = f"崩了 {type(x).__name__}: {x}"
        for q in (e.store, e.store / "ep"):
            if q.exists() or q.is_symlink(): q.chmod(0o755)
        print(f"== {name}{'' if m == c else '（--check 说的不一样）'}\n   " + m.replace(str(pathlib.Path(d)), "…").replace("\n", "\n   "))
