"""验收：点名用 mineru 转 PDF 的两处毛病。在 negentropy 的 worktree 根目录跑，约两分钟。
借主人克隆里装好的环境（只读），跑这个 worktree 里的代码。"""
import json, os, pathlib, re, subprocess, sys, tempfile, time

W = pathlib.Path.cwd(); APP = W / "apps/negentropy-perceives"; BIN = pathlib.Path("/Users/cm.huang/Documents/projects/aurelius/negentropy/apps/negentropy-perceives/.venv/bin")
PDF = pathlib.Path(__file__).resolve().parents[3] / "corpus/attention-is-all-you-need/source.pdf"; bad = []
ENV = {**os.environ, "PYTHONPATH": str(APP / "src"), "PATH": f"{BIN}:{os.environ['PATH']}"}


def ok(cond, what, detail=""):
    print(("通过  " if cond else "不通过  ") + what + ("" if cond or not detail else "\n        " + detail.replace("\n", "\n        ")), flush=True)
    if not cond: bad.append(what)


UNIT = r'''
import json, pathlib, sys, tempfile, types
import negentropy.perceives.pdf.engines.mineru as m
out = {"file": m.__file__}
e = m.MinerUEngine()
cmd = lambda r: e._build_cli_cmd("a.pdf", pathlib.Path("/tmp/x"), "pipeline", r)
one, two, none = cmd((3, 4)), cmd((0, 3)), cmd(None)
out["one"] = one[one.index("--start") + 1], one[one.index("--end") + 1]; out["two"] = two[two.index("--start") + 1], two[two.index("--end") + 1]; out["none"] = "--start" in none or "--end" in none
got = {}
cli = types.ModuleType("mineru.cli"); cli.pdf_parse = lambda **k: got.update(k)
sys.modules["mineru.cli"] = cli
with tempfile.TemporaryDirectory() as d: e._convert_via_python_api("a.pdf", pathlib.Path(d), (3, 4))
out["api"] = got.get("start_page_id"), got.get("end_page_id")
print("OUT" + json.dumps(out))
'''


def units():
    p = subprocess.run([BIN / "python", "-c", UNIT], cwd=tempfile.gettempdir(), env=ENV, capture_output=True, text=True); line = next((x for x in p.stdout.splitlines() if x.startswith("OUT")), "")
    if not line: return ok(False, "引擎的代码导得进来", p.stderr[-600:])
    d = json.loads(line[3:]); ok(str(APP) in d["file"], "跑的是这个 worktree 的代码", d["file"])
    ok(d["one"] == ["3", "3"] and d["two"] == ["0", "2"] and not d["none"], "命令行：结束页不算在内，传给 MinerU 前减一；不给范围就不传", str(d)); ok(d["api"] == [3, 3], "Python 接口：同样减一", str(d["api"]))


def real():
    """真转《Attention Is All You Need》第 4 页：有图 2，不该带出第 5 页。"""
    with tempfile.TemporaryDirectory(dir="/private/tmp") as t:
        out = pathlib.Path(t) / "doc.md"; s = time.time()
        p = subprocess.run([BIN / "python", "-c", "from negentropy.perceives.cli.app import app; app()", "parse-pdf", PDF, "--page-start", "3", "--page-end", "4", "-m", "mineru", "-o", out], cwd=t, env=ENV, capture_output=True, text=True, timeout=1200)
        if not out.exists(): return ok(False, "真转一页转得出来", (p.stdout + p.stderr)[-700:])
        md = out.read_text(); print(f"        真转第 4 页用了 {time.time() - s:.0f} 秒，{len(md)} 字")
        ok("Scaled Dot-Product Attention" in md, "第 4 页的字在"); ok("jointly attend" not in md and "encoder-decoder attention" not in md, "没带出第 5 页的字", md[-300:])
        refs = [a or b for a, b in re.findall(r'!\[[^\]\n]*\]\(([^)\s]+)\)|<img[^>\n]*src="([^"]+)"', md)]; lost = [r for r in refs if not r.startswith("data:") and not (out.parent / r).exists()]
        ok(refs and not lost, "正文里引用的图都在", f"引用 {len(refs)} 张，缺 {lost}")


def suite():
    p = subprocess.run([BIN / "python", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "-o", "addopts=", "tests/unit/test_mineru_engine.py"], cwd=APP, env=ENV, capture_output=True, text=True)
    ok(p.returncode == 0, "MinerU 原有测试和新加的都过", (p.stdout + p.stderr)[-700:]); print("        " + next((x for x in reversed(p.stdout.splitlines()) if "passed" in x or "failed" in x), ""))


if __name__ == "__main__":
    t = time.time(); units(); suite(); real(); print(f"{'不通过：' + '；'.join(bad) if bad else '全部通过'}（{time.time() - t:.0f} 秒）"); sys.exit(bool(bad))
