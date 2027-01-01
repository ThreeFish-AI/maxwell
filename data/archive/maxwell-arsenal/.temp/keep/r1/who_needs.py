"""vibe-video 的测试里谁真的靠 vibe-tts：把临时家里 vibe-tts 的脚本全换成一起来就退出的，逐份跑，看哪几份红。用法：who_needs.py <第几份/共几份>"""
import importlib.util, pathlib, re, sys, time
from concurrent.futures import ThreadPoolExecutor
R = pathlib.Path(__file__).resolve().parents[3]; spec = importlib.util.spec_from_file_location("test_arsenal", R / "skills/_evals/test_arsenal.py"); T = importlib.util.module_from_spec(spec); sys.modules[spec.name] = T; spec.loader.exec_module(T)
T.UNTIL = time.time() + 560
with T.lived("vibe-video", "vibe-tts") as (links, env, tmp):
    for f in (links / "vibe-tts/scripts").glob("*.py"): f.write_text("raise SystemExit('故意弄坏的 vibe-tts')\n")
    at = links / "vibe-video"; every = sorted(f.relative_to(at).as_posix() for f in at.glob("tests/**/test_*.py")); skip = {"tests/test_approvals.py"}
    def go(f): t = time.time(); ok, sk, why = T.pytest("vibe-video", [f], links, env); return f, ok, sk, why, time.time() - t
    with ThreadPoolExecutor(2) as ex:
        for f, ok, sk, why, s in ex.map(go, [f for f in every if f not in skip]):
            lean = bool(re.fullmatch(T.LEAN, f)); print(f"{'红' if why else '绿'} {'补跑的' if lean else '不补跑'} {f} 过 {ok} 跳 {sk} {s:.0f} 秒" + (("\n    " + why.replace("\n", "\n    ")[:500]) if why else ""), flush=True)
print("没跑：", skip)
