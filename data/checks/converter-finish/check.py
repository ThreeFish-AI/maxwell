"""验收：转换程序转不出来时说得出原因、不碰原来的文件；远程和批量拿到的跟本地一样全。在 negentropy 的 worktree 根目录跑，约两分钟。
用这个 worktree 自己的环境（apps/negentropy-perceives/.venv），HOME 换成临时的，读不到本机的转换器配置。
第 2 轮留下的七组照跑（data/checks/converter-mineru/check.py），这里再加十二组，后五组照第 1 轮评审补的。"""
import concurrent.futures, importlib.util, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve(); sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("before", HERE.parents[1] / "converter-mineru/check.py"); old = importlib.util.module_from_spec(spec); spec.loader.exec_module(old)
W, APP, PDF, ok, bad = old.W, old.APP, old.PDF, old.ok, old.bad
BIN = old.BIN = APP / ".venv/bin"
HOMES = tempfile.TemporaryDirectory(dir="/private/tmp"); H = pathlib.Path(HOMES.name)
KEEP = {k: v for k, v in os.environ.items() if k in ("LANG", "LC_ALL", "TERM")}
ENV = old.ENV = {**KEEP, "HOME": str(H), "TMPDIR": str(H), "PYTHONPATH": str(APP / "src"), "PATH": f"{BIN}:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin", "PYTHONDONTWRITEBYTECODE": "1", "COLUMNS": "200",
                 "HF_HOME": str(pathlib.Path.home() / ".cache/huggingface"), "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}
if (models := pathlib.Path.home() / "mineru.json").exists(): (H / "mineru.json").symlink_to(models)
CLI = [BIN / "python", "-c", "from negentropy.perceives.cli.app import app; app()"]
# 进程里的 MCP 服务顶替远程：只换传输这一层，SDK 自己的方法照真的走。回来的结果里，图的本机路径改成假的，另塞一个带诱饵图的目录
FAR = r'''
import os, pathlib
import fastmcp.client.transports as T
from negentropy.perceives.tools import pdf
from negentropy.perceives.tools._registry import app as server
T.StreamableHttpTransport = lambda *a, **k: server
from fastmcp import Client
real = Client.call_tool
async def call_tool(self, *a, **k):
    r = await real(self, *a, **k); s = r.structured_content
    for x in ([s] + list(s.get("results") or [])) if isinstance(s, dict) else []:
        for i in x.get("image_assets") or []:
            if i.get("image_path"): i["image_path"] = "/nonexistent/" + i["filename"]
        if os.environ.get("BLANK"): x.update(success=True, content="", error=None, image_assets=None)
        if os.environ.get("DECOY") and isinstance(x.get("enhanced_assets"), dict): x["enhanced_assets"]["output_directory"] = os.environ["DECOY"]
    if isinstance(s, dict) and os.environ.get("BLANK") and "results" in s: s.update(successful_count=len(s["results"]), failed_count=0)
    if isinstance(s, dict) and os.environ.get("GONE") and "results" in s: s.update(results=[], successful_count=0, failed_count=2)
    return r
Client.call_tool = call_tool
from negentropy.perceives.cli.app import app
app()
'''
FAR = [BIN / "python", "-c", FAR]; URL = ("--remote", "http://127.0.0.1:1/mcp")
BROKEN = '#!/bin/sh\necho "boom-7431: weights file is truncated" >&2\nexit 1\n'


def start(go, *args, cwd, **env):
    return subprocess.Popen([*map(str, go), *map(str, args)], cwd=cwd, env={**ENV, **env}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def told(p, f, was, want, what, not_want=(), logs=False):
    """退出码不为 0，原来的文件没动，最后几行里说得出原因。"""
    out = p.communicate(timeout=600)[0]; last = "\n".join(x for x in out.strip().splitlines()[-12:]); md = f.read_text()
    ok(p.returncode not in (0, 2) and md == was and re.search(want, last, re.I) and "Traceback" not in (out[out.rfind("转换失败"):] if logs else out) and "output saved" not in out.lower() and not any(re.search(n, out) for n in not_want), what, f"exit={p.returncode}，文件剩 {len(md)} 字：{last[-500:]}")


def fails():
    """点名的引擎真失败；页码整个超出页数；空白页。每样都要说得出原因、不碰原来的文件。"""
    with tempfile.TemporaryDirectory(dir=H) as t:
        t = pathlib.Path(t); exe = t / "bin/mineru"; exe.parent.mkdir(); exe.write_text(BROKEN); exe.chmod(0o755); path = f"{exe.parent}:{ENV['PATH']}"; blank = t / "blank.pdf"
        subprocess.run([BIN / "python", "-I", "-c", "import fitz, sys; d = fitz.open(); d.new_page(); d.save(sys.argv[1])", blank], check=True, env=ENV)
        past = ("--page-start", "15", "--page-end", "16")
        ask = {"点名 mineru，它自己失败": (CLI, (PDF, "-m", "mineru"), "boom-7431", {"PATH": path}), "点名 mineru，它自己失败，--remote": (FAR, (PDF, "-m", "mineru", *URL), "boom-7431", {"PATH": path}),
               **{f"15 页的 PDF 要第 16 页，{m}": (CLI, (PDF, "-m", m, *past), r"15|page|页", {}) for m in ("pymupdf", "pypdf", "auto")}, "15 页的 PDF 要第 16 页，--remote": (FAR, (PDF, "-m", "pymupdf", *past, *URL), r"15|page|页", {}),
               "空白页": (CLI, (blank, "-m", "pymupdf"), r"空|empty|no text|没有", {}), "空白页，--remote": (FAR, (blank, "-m", "pymupdf", *URL), r"空|empty|no text|没有", {}),
               "写错 -m，--remote": (FAR, (PDF, "-m", "nope", *URL), r"nope|method", {})}
        runs = {}
        for i, (n, (go, args, want, env)) in enumerate(ask.items()): f = t / f"{i}.md"; f.write_text("原来的内容"); runs[n] = start(go, "parse-pdf", *args, "-o", f, cwd=t, **env), f, want
        for n, (p, f, want) in runs.items(): told(p, f, "原来的内容", want, f"{n}：说得出原因，不碰原来的文件", ("Unknown extraction error",))


def remote_images():
    """--remote 连的是另一台机器：图要经 resource_uri 取回来，不读对方给的本机路径。"""
    with tempfile.TemporaryDirectory(dir=H) as t:
        t = pathlib.Path(t); exe = t / "bin/mineru"; exe.parent.mkdir(); exe.write_text(old.FAKE); exe.chmod(0o755); (t / "decoy").mkdir(); (t / "decoy/secret.png").write_bytes(b"not yours"); (t / "o").mkdir(); f = t / "o/doc.md"
        p = start(FAR, "parse-pdf", PDF, "-m", "mineru", "-o", f, *URL, cwd=t, PATH=f"{exe.parent}:{ENV['PATH']}", DECOY=str(t / "decoy")); said = p.communicate(timeout=300)[0]
        got = {x.name: x.read_bytes() for x in (t / "o/images").glob("*")} if (t / "o/images").is_dir() else {}; refs = re.findall(r'(?:\]\(|src=")(?:\./)?images/([^)"\s]+)', f.read_text() if f.exists() else "")
        ok(p.returncode == 0 and len(refs) == 4 and all(got.get(r, b"").endswith(r.encode()) for r in refs), "--remote：正文引用的四张图都取回来了，内容没串", f"exit={p.returncode} 引用 {refs} 落盘 {sorted(got)}\n{said[-400:]}")
        ok(got and "secret.png" not in got, "--remote：不照对方给的本机路径去读文件", str(sorted(got)))


def batch():
    """一次转多份：每份都有正文，跟单份转的一样；有一份失败就说出来。"""
    with tempfile.TemporaryDirectory(dir=H) as t:
        t = pathlib.Path(t); one = start(CLI, "parse-pdf", PDF, "-m", "pymupdf", "-o", t / "one.md", cwd=t)
        both = start(CLI, "parse-pdfs", PDF, PDF, "-m", "pymupdf", "-f", "json", "-o", t / "a", cwd=t); far = start(FAR, "parse-pdfs", PDF, PDF, "-m", "pymupdf", "-f", "json", "-o", t / "b", *URL, cwd=t); half = start(CLI, "parse-pdfs", PDF, t / "没有.pdf", "-m", "pymupdf", "-f", "json", "-o", t / "c", cwd=t)
        (t / "d").mkdir(); (t / "d/results.md").write_text("原来的"); (t / "d/results.json").write_text("原来的"); none = start(CLI, "parse-pdfs", t / "没有1.pdf", t / "没有2.pdf", "-m", "pymupdf", "-f", "json", "-o", t / "d", cwd=t); said = none.communicate(timeout=300)[0]
        ok(none.returncode == 1 and "saved" not in said.lower() and {f.read_text() if f.is_file() else f"多出目录 {f.name}" for f in (t / "d").iterdir()} == {"原来的"}, "批量，一份都没转出来：退出码 1，不碰原来的文件", f"exit={none.returncode} {said[-300:]}")
        one.communicate(timeout=300); want = (t / "one.md").read_text().strip() if (t / "one.md").exists() else "单份没转出来"
        for n, p, d in (("本地", both, "a"), ("--remote", far, "b"), ("有一份不存在", half, "c")):
            said = p.communicate(timeout=300)[0]; f = next((x for x in (t / d).glob("*") if x.is_file()), None) if (t / d).is_dir() else None
            try: rows = json.loads(f.read_text())["results"]
            except Exception as e: ok(False, f"批量，{n}：写下来的是能读的结果", f"{type(e).__name__}：{(f.read_text() if f else said)[:200]}"); continue
            good = [r for r in rows if r["success"]]; ok(good and all((r["content"] or "").strip() == want for r in good) and len(good) == (1 if d == "c" else 2), f"批量，{n}：每份的正文跟单份转的一样", str([(r["success"], len(r["content"] or "")) for r in rows]))
            ok(p.returncode == (1 if d == "c" else 0) and (d != "c" or any("没有.pdf" in r["pdf_source"] and r["error"] for r in rows)), f"批量，{n}：退出码对，失败的那份写着原因", f"exit={p.returncode} {said[-200:]}")


def pictures(md): return re.findall(r'(?:\]\(|src=")(?:\./)?images/([^)"\s]+)', md)


def rows(p, f):
    """批量写下来的每份结果；读不了就记一笔。"""
    said = p.communicate(timeout=300)[0]
    try: return json.loads(f.read_text())["results"], said
    except Exception as e: return [], f"exit={p.returncode} {type(e).__name__} {said[-400:]}"


def batch_images():
    """批量转带图的：两份 PDF 的图同名、内容不同，各归各的；远程也一样，不读对方给的路径。"""
    with tempfile.TemporaryDirectory(dir=H) as t:
        t = pathlib.Path(t); exe = t / "bin/mineru"; exe.parent.mkdir(); fake = old.FAKE.replace("png + n.encode()", "png + doc.encode() + n.encode()"); assert fake != old.FAKE; exe.write_text(fake); exe.chmod(0o755)
        (t / "decoy").mkdir(); (t / "decoy/secret.png").write_bytes(b"not yours"); two = [t / "甲.pdf", t / "乙.pdf"]; [shutil.copy(PDF, x) for x in two]; env = dict(PATH=f"{exe.parent}:{ENV['PATH']}", DECOY=str(t / "decoy"))
        for n, go, extra, d in (("本地", CLI, (), "a"), ("--remote", FAR, URL, "b")):
            got, said = rows(start(go, "parse-pdfs", *two, "-m", "mineru", "-f", "json", "-o", t / d, *extra, cwd=t, **env), t / d / "results.md"); lost = []
            for x, r in zip(two, got):
                refs = pictures(r["content"] or "")
                if len(refs) != 4: lost.append(f"{x.name} 引用了 {refs}")
                lost += [f"{x.name}：{i}" for i in refs if not (g := t / d / "images" / i).is_file() or not g.read_bytes().endswith(x.stem.encode() + re.sub(r"-\d+(?=\.)", "", i).encode())]
            ok(len(got) == 2 and not lost, f"批量，{n}：两份各引用各的四张图，同名也不串", "；".join(lost) or said); ok(not list((t / d).rglob("secret.png")), f"批量，{n}：没有不该有的图")


def remote_plain():
    """--remote 配 pymupdf、pypdf：图也取得回来，跟本地转的一模一样。"""
    make = """
import fitz, sys
d = fitz.open(); p = d.new_page(); p.insert_text((72, 72), "Words before the picture, long enough to count as a body of text.")
for k, box in ((40, (72, 100, 272, 260)), (200, (72, 300, 272, 460))):
    x = fitz.Pixmap(fitz.csRGB, fitz.IRect(0, 0, 200, 160)); x.clear_with(k); p.insert_image(fitz.Rect(*box), pixmap=x)
d.save(sys.argv[1])
"""
    with tempfile.TemporaryDirectory(dir=H) as t:
        t = pathlib.Path(t); doc = t / "pic.pdf"; subprocess.run([BIN / "python", "-I", "-c", make, doc], check=True, env=ENV); run = {}
        for m in ("pymupdf", "pypdf"):
            for n, go, extra in (("近", CLI, ()), ("远", FAR, URL)): (t / m / n).mkdir(parents=True); run[m, n] = start(go, "parse-pdf", doc, "-m", m, "-o", t / m / n / "x.md", *extra, cwd=t)
        said = {k: p.communicate(timeout=300)[0] for k, p in run.items()}
        for m in ("pymupdf", "pypdf"):
            near, far = ({f.name: f.read_bytes() for f in (t / m / n / "images").glob("*")} for n in ("近", "远")); refs = pictures((t / m / "远/x.md").read_text()) if (t / m / "远/x.md").exists() else []
            ok(near and near == far and set(refs) <= set(far), f"--remote -m {m}：图取回来了，跟本地的一样", f"本地 {sorted(near)} 远程 {sorted(far)} 引用 {refs}\n{said[m, '远'][-300:]}")


def old_server():
    """对方是旧版：空正文也说成功，或者整批超时只回一个空列表。都不能盖掉原来的文件，还要说得出原因。"""
    with tempfile.TemporaryDirectory(dir=H) as t:
        t = pathlib.Path(t); runs = {}
        for k, want in (("BLANK", r"空"), ("GONE", r"没给逐份原因|没有给|原因")): (t / k).mkdir(); (t / k / "results.md").write_text("原来的"); runs[k] = start(FAR, "parse-pdfs", PDF, PDF, "-m", "pymupdf", "-o", t / k, *URL, cwd=t, **{k: "1"}), want
        for k, (p, want) in runs.items():
            said = p.communicate(timeout=300)[0]; ok(p.returncode == 1 and (t / k / "results.md").read_text() == "原来的" and "output saved" not in said.lower() and re.search(want, said), {"BLANK": "旧服务回空正文：不盖原文件，说得出原因", "GONE": "旧服务只回空列表：不盖原文件，说得出原因"}[k], f"exit={p.returncode} {said[-400:]}")


def auto_fails():
    """默认的 auto：加密的、坏的说得出真原因；长文档切片后全是空的，算失败，不留下空的断点。"""
    make = """
import fitz, pathlib, sys
t = pathlib.Path(sys.argv[1]); d = fitz.open(); d.new_page().insert_text((72, 72), "locked words"); d.save(t / "locked.pdf", encryption=fitz.PDF_ENCRYPT_AES_256, user_pw="open-me", owner_pw="own-me")
(t / "broken.pdf").write_bytes(b"%PDF-1.7\\n" + b"\\0" * 400)
d = fitz.open()
for _ in range(3): d.new_page().draw_rect(fitz.Rect(50, 50, 300, 300))
d.save(t / "blank.pdf")
"""
    code = """
import asyncio, json, sys
from negentropy.perceives.ops.pdf import parse_pdf_to_markdown as go
r = asyncio.run(go(sys.argv[1], method="auto", batch_threshold_pages=1, batch_page_size=1, output_dir=sys.argv[2])) if "output_dir" in go.__code__.co_varnames[:go.__code__.co_argcount] else asyncio.run(go(sys.argv[1], method="auto", batch_threshold_pages=1, batch_page_size=1))
print("OUT" + json.dumps([r.success, r.error or "", (r.content or "")[:200]], ensure_ascii=False))
"""
    with tempfile.TemporaryDirectory(dir=H) as t:
        t = pathlib.Path(t); subprocess.run([BIN / "python", "-I", "-c", make, t], check=True, env=ENV); runs = {}
        for n, go, extra in (("本地", CLI, ()), ("--remote", FAR, URL)):
            for k, want in (("locked", r"encrypt|decrypt|加密|密码"), ("broken", r"open|EOF|stream|损坏|header")): f = t / f"{k}{len(extra)}.md"; f.write_text("原来的内容"); runs[f"{n}，{k}.pdf 走 auto"] = start(go, "parse-pdf", t / f"{k}.pdf", "-o", f, *extra, cwd=t), f, want
        p = subprocess.Popen([BIN / "python", "-c", code, t / "blank.pdf", t / "long"], cwd=t, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        for n, (q, f, want) in runs.items(): told(q, f, "原来的内容", want, f"{n}：说得出真原因，不碰原来的文件", logs=True)  # 各个引擎打不开它时会记日志，最后说得清就行
        out = p.communicate(timeout=600)[0]; line = next((x for x in out.splitlines() if x.startswith("OUT")), ""); got = json.loads(line[3:]) if line else [None, out[-400:], ""]
        ok(got[0] is False and re.search("空|empty", got[1]), "长文档切成几片、每片都是空的：算失败，写明是空的", str(got))


def printed():
    """-o 的目录不存在就建；不带 -o 打出来的 JSON 读得回来，正文里的方括号照原样。"""
    make = 'import fitz, sys; d = fitz.open(); p = d.new_page(); p.insert_text((40, 72), "Closing tag [/INST] stays as it is, " + "and this line keeps going " * 4); d.save(sys.argv[1])'
    with tempfile.TemporaryDirectory(dir=H) as t:
        t = pathlib.Path(t); doc = t / "tag.pdf"; subprocess.run([BIN / "python", "-I", "-c", make, doc], check=True, env=ENV); go = lambda *a: subprocess.Popen([*map(str, CLI), *map(str, a)], cwd=t, env={**ENV, "COLUMNS": "80"}, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        a, b, c = go("parse-pdf", doc, "-m", "pymupdf", "-o", t / "new/deep/x.md"), go("parse-pdf", doc, "-m", "pymupdf"), go("parse-pdfs", doc, PDF, "-m", "pymupdf"); said = [x.communicate(timeout=300) for x in (a, b, c)]
        ok(a.returncode == 0 and (t / "new/deep/x.md").is_file(), "-o 的目录不存在：建好再写", said[0][1][-300:]); ok(b.returncode == 0 and "[/INST]" in said[1][0], "打到屏幕上的正文，方括号照原样", (said[1][0] + said[1][1])[-300:])
        try: n = len(json.loads(said[2][0])["results"])
        except Exception as e: n = f"{type(e).__name__}：{e}"
        ok(n == 2, "parse-pdfs 不带 -o：打出来的 JSON 读得回来", str(n))


def words():
    h = subprocess.run([*map(str, CLI), "parse-pdf", "--help"], env=ENV, capture_output=True, text=True).stdout; line = re.sub(r"[│\s]+", " ", h)
    ok(all(re.search(rf"\b{m}\b", line.split("--output")[0]) for m in ("mineru", "marker", "smart")), "--help 里列全了能点名的引擎", line[:400])


def config():
    """单测不读本机真实的转换器配置，失败时也不会把里面的 key 打出来。"""
    with tempfile.TemporaryDirectory(dir=H) as t:
        d = pathlib.Path(t) / ".negentropy"; d.mkdir(); (d / "perceives.config.yaml").write_text("server_name: from-owner\nhttp_port: 4321\nlog_level: DEBUG\nllm_api_key: sentinel-not-a-key\n")
        p = subprocess.run([BIN / "python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", "tests/unit/test_config.py"], cwd=APP, env={**ENV, "HOME": t}, capture_output=True, text=True, timeout=300)
        ok(p.returncode == 0 and "sentinel-not-a-key" not in p.stdout + p.stderr, "本机有自己的配置时，test_config.py 照样全过，不打印它的内容", next((x for x in reversed(p.stdout.splitlines()) if "passed" in x or "failed" in x), "")[:200])


def smart():
    """smart 也照自家约定：页码从 0 起、结束页不算在内。1 到 2 就是第 2 页，别的页的字一个不带。"""
    code = r"""
import asyncio, pathlib, sys, fitz
from negentropy.perceives.pdf.llm.orchestrator import LLMOrchestrator as O
d = fitz.open()
for w in ("alphaone", "bravotwo", "charliethree"): d.new_page().insert_text((72, 72), w + " " * 3 + "filler words here")
f = pathlib.Path(sys.argv[1]); d.save(f)
o = O.__new__(O)
for n in ("_run_pymupdf", "_run_pypdf"): print(n, repr(getattr(asyncio.run(getattr(o, n)(f, (1, 2))), "content", "")))
print("_quick_scan", repr(o._quick_scan(f, (1, 2)).sample_text))
"""
    with tempfile.TemporaryDirectory(dir=H) as t:
        p = subprocess.run([BIN / "python", "-c", code, pathlib.Path(t) / "three.pdf"], env=ENV, capture_output=True, text=True, timeout=300); rows = [x for x in p.stdout.splitlines() if x.startswith("_")]
        ok(len(rows) == 3 and all("bravotwo" in r and "alphaone" not in r and "charliethree" not in r for r in rows), "smart：要第 2 页就只有第 2 页", "\n".join(rows) or p.stderr[-600:])


def alone():
    """搬出去以后照样跑得过：只带程序和它自己的文档，放成 apps/perceives 加 docs/reference/perceives，全量单测一条不红。"""
    with tempfile.TemporaryDirectory(dir=H) as t:
        t = pathlib.Path(t); names = subprocess.run(["git", "-C", W, "ls-files", "-z", "-co", "--exclude-standard", "--", "apps/negentropy-perceives", "docs/reference/perceives"], capture_output=True, check=True).stdout.decode().split("\0")
        for n in filter(None, names):
            if (W / n).is_file(): (f := t / n.replace("apps/negentropy-perceives", "apps/perceives", 1)).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(W / n, f); b = f.read_bytes(); b"apps/negentropy-perceives" in b and f.write_bytes(b.replace(b"apps/negentropy-perceives", b"apps/perceives"))
        app = t / "apps/perceives"; uv = t / "bin/uv"; uv.parent.mkdir(); uv.write_text(f'#!/bin/sh\necho "$@" >> "{t}/uv.log"\n'); uv.chmod(0o755); env = {**ENV, "PYTHONPATH": str(app / "src"), "PATH": f"{uv.parent}:{ENV['PATH']}"}
        ok(subprocess.run([BIN / "python", "-c", "import negentropy.perceives as m; print(m.__file__)"], cwd=app, env=env, capture_output=True, text=True).stdout.startswith(str(app.resolve())), "搬出去以后加载的是搬出去的那份源码")
        p = subprocess.run([BIN / "python", "-m", "pytest", "tests/unit", "-q", "-n", "4", "--tb=line", "-p", "no:cacheprovider", "-o", "addopts="], cwd=app, env=env, capture_output=True, text=True, timeout=900); last = next((x for x in reversed(p.stdout.splitlines()) if " passed" in x), ""); n = int((re.search(r"(\d+) passed", last) or [0, 0])[1])
        ok(p.returncode == 0 and n >= 2064, "搬出去以后，全量单测一条不红，不少于 2064 条", last + "\n" + "\n".join(x for x in p.stdout.splitlines() if x.startswith(("FAILED", "ERROR")))[:1500]); print("        " + last.strip("= ")); log = (t / "uv.log").read_text() if (t / "uv.log").exists() else ""
        ok("sync" not in log, "跑单测不会现场装依赖", log[:200])


if __name__ == "__main__":
    s = time.time(); pick = sys.argv[1:]
    groups = {f.__name__: f for f in (alone, fails, remote_images, batch, smart, words, config, batch_images, remote_plain, old_server, auto_fails, printed)} | {"旧_" + f.__name__: f for f in (old.units, old.mcp, old.cli, old.real, old.fails, old.named)}
    if pick and (no := set(pick) - set(groups)): sys.exit(f"没有这一组：{no}，有的是 {list(groups)}")
    todo = [f for n, f in groups.items() if not pick or n in pick]
    # 三个三个地跑：每组自己还会开几个进程，全放开内存吃不消
    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        for r in [pool.submit(f) for f in todo]:
            try: r.result()
            except Exception as e: ok(False, "这一组跑得完", repr(e)[:400])
    print(f"{'不通过：' + '；'.join(bad) if bad else '全部通过'}（{time.time() - s:.0f} 秒）"); sys.exit(bool(bad))
