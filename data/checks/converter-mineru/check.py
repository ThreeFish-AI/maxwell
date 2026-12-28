"""验收：点名用 mineru 转 PDF，只转要的那几页，图真的交出来（命令行和 MCP 都算）。在 negentropy 的 worktree 根目录跑，约两分钟。
借主人克隆里装好的环境（只读），跑这个 worktree 里的代码。"""
import concurrent.futures, json, os, pathlib, re, subprocess, sys, tempfile, time, pwd

W = pathlib.Path.cwd(); APP = W / "apps/negentropy-perceives"; BIN = pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir) / "Documents/projects/aurelius/negentropy/apps/negentropy-perceives/.venv/bin"
PDF = pathlib.Path(__file__).resolve().parents[3] / "corpus/attention-is-all-you-need/source.pdf"; bad = []
ENV = {**os.environ, "PYTHONPATH": str(APP / "src"), "PATH": f"{BIN}:{os.environ['PATH']}", "PYTHONDONTWRITEBYTECODE": "1"}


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


FAKE = r'''#!/usr/bin/env python3
"""假的 mineru 命令：照 3.x 的目录布局写一份小结果，图各不相同。"""
import base64, json, pathlib, sys
a = sys.argv; out = pathlib.Path(a[a.index("-o") + 1]); doc = pathlib.Path(a[a.index("-p") + 1]).stem
d = out / doc / "auto"; (d / "images").mkdir(parents=True)
png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
for n in ("logo.png", "chart.jpg", "one.png", "cell.jpg", "two.jpg"): (d / "images" / n).write_bytes(png + n.encode())
(d / f"{doc}.md").write_text("""# T

Alpha paragraph before the chart.

![](images/chart.jpg)

Beta paragraph.

![](images/one.png)

<table><tr><td>cell</td><td><img src="images/cell.jpg"/></td></tr></table>

Gamma paragraph.

![](images/two.jpg)
""")
img = lambda t, n: {"type": t, "img_path": f"images/{n}", "page_idx": 0}
(d / f"{doc}_content_list.json").write_text(json.dumps([{"type": "text", "text": "T", "text_level": 1, "page_idx": 0}, img("image", "logo.png"), img("chart", "chart.jpg"), img("image", "one.png"), {"type": "table", "table_body": "<table></table>", "page_idx": 0}, img("image", "two.jpg")]))
'''

CLIENT = r'''
import asyncio, base64, json, re, sys
from fastmcp import Client
from negentropy.perceives.tools import pdf as tool
from negentropy.perceives.tools._registry import app

async def main():
    out = {"file": tool.__file__}
    async with Client(app) as c:
        for t in await c.list_tools():
            if t.name in ("parse_pdf_to_markdown", "parse_pdfs_to_markdown"): out[t.name] = t.inputSchema["properties"]["page_range"].get("description", "")
        r = (await c.call_tool("parse_pdf_to_markdown", {"pdf_source": sys.argv[1], "method": "mineru", "page_range": [3, 4]})).structured_content
        out["success"], out["error"], out["content"] = r["success"], r.get("error"), r.get("content") or ""
        out["assets"] = [{k: a.get(k) for k in ("filename", "mime_type", "resource_uri")} for a in r.get("image_assets") or []]
        for a in out["assets"]:
            try: b = (await c.read_resource(a["resource_uri"]))[0]; a["tail"] = base64.b64decode(b.blob)[-12:].decode("latin1"); a["served"] = b.mimeType
            except Exception as e: a["tail"] = f"读不到：{e}"[:120]
    print("OUT" + json.dumps(out))
asyncio.run(main())
'''


def mcp():
    """经 MCP 点名 mineru：图要能从客户端那头取到。用假的 mineru 命令，只验出口，不用显卡。"""
    with tempfile.TemporaryDirectory(dir="/private/tmp") as t:
        exe = pathlib.Path(t) / "bin/mineru"; exe.parent.mkdir(); exe.write_text(FAKE); exe.chmod(0o755)
        p = subprocess.run([BIN / "python", "-c", CLIENT, PDF], cwd=t, env={**ENV, "PATH": f"{exe.parent}:{ENV['PATH']}"}, capture_output=True, text=True, timeout=300); line = next((x for x in p.stdout.splitlines() if x.startswith("OUT")), "")
    if not line: return ok(False, "经 MCP 点名 mineru 调得通", (p.stdout + p.stderr)[-700:])
    d = json.loads(line[3:]); ok(d["success"] and str(APP) in d["file"], "经 MCP 点名 mineru 调得通，跑的是这个 worktree", str(d)[:500])
    refs = [pathlib.Path(a or b).name for a, b in re.findall(r'!\[[^\]\n]*\]\(([^)\s]+)\)|<img[^>\n]*src="([^"]+)"', d["content"])]; got = d["assets"]
    ok(refs == ["chart.jpg", "one.png", "cell.jpg", "two.jpg"], "正文里四处引用都还在", str(refs))
    ok([a["filename"] for a in got[:len(refs)]] == refs and len(refs) > 0, "图按正文引用的先后交回来，正文没引用的不许插在前面", str([a["filename"] for a in got]))
    ok(got and all(a["tail"].endswith(a["filename"]) for a in got), "每张图都能照 resource_uri 取到，内容没串", str(got)[:600])
    ok(got and all(a["mime_type"] == a.get("served") == ("image/png" if a["filename"].endswith("png") else "image/jpeg") for a in got), "图的类型按扩展名来", str([(a["filename"], a["mime_type"]) for a in got]))
    for n in ("parse_pdf_to_markdown", "parse_pdfs_to_markdown"): ok(re.search(r"不(包)?含|不算在内|不包括", d.get(n, "")) and not re.search(r"\[1, ?10\]\s*提取第 ?1", d.get(n, "")), f"{n} 的说明写清楚了结束页不算在内", d.get(n, "")[:200])


def cli():
    """只给一头页码：报错，或者只转那几页；不许不声不响转全本。用 pymupdf。第 1 页有作者名，第 15 页是注意力可视化的图注。"""
    go = [BIN / "python", "-c", "from negentropy.perceives.cli.app import app; app()", "parse-pdf"]
    with tempfile.TemporaryDirectory(dir="/private/tmp") as t:
        ask = {"只给起始页": ("--page-start", "14"), "只给结束页": ("--page-end", "1")}
        runs = {n: subprocess.Popen([*go, PDF, "-m", "pymupdf", "-o", f"{t}/{v[0]}.md", *v], cwd=t, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for n, v in ask.items()}
        h = subprocess.run([*go, "--help"], env={**ENV, "COLUMNS": "200"}, capture_output=True, text=True).stdout
        for n, r in runs.items():
            said = r.communicate(timeout=300)[0]; o = pathlib.Path(t) / f"{ask[n][0]}.md"; md = o.read_text() if o.exists() else ""; head, tail = "Ashish Vaswani" in md, "Attention Visualizations" in md or "making...more difficult" in md
            part = r.returncode == 0 and (tail and not head if n == "只给起始页" else head and not tail)
            ok(part or (r.returncode != 0 and not md and "page" in said.lower()), f"{n}：报错，或者只转那几页", f"exit={r.returncode} 转出 {len(md)} 字，有第 1 页 {head}，有末尾几页 {tail}")
    ok(re.search(r"exclusive|not includ|excluded|不含|不包", h, re.I), "--page-end 的帮助写清楚了不算在内", next((x for x in h.splitlines() if "--page-end" in x), ""))


REMOTE = r'''
from fastmcp import Client
from negentropy.perceives import sdk
from negentropy.perceives.tools import pdf
from negentropy.perceives.tools._registry import app as server

async def call(self, name, arguments=None, **_):
    async with Client(server) as c: return await c.call_tool(name, arguments or {})
async def nothing(self): pass
C = sdk.NegentropyPerceivesClient; C.connect, C.close, C.call_tool = nothing, nothing, call
from negentropy.perceives.cli.app import app
app()
'''

NAMED = r'''
import asyncio, json, pathlib, tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock
from fastmcp import Client
import negentropy.perceives.ops.pdf as ops
from negentropy.perceives.tools import pdf as tool
from negentropy.perceives.tools._registry import app

async def ask(engine, d):
    f = pathlib.Path(d) / "img_p0_0.png"; f.write_bytes(b"\x89PNG\r\n\x1a\n" + engine.encode())
    r = {"success": True, "markdown": "![](./images/img_p0_0.png)", "method_used": engine, "enhanced_assets": {"images": {"items": [{"filename": f.name, "local_path": str(f)}]}}}
    ops.create_pdf_processor = lambda **_: SimpleNamespace(process_pdf=AsyncMock(return_value=r))
    async with Client(app) as c: return (await c.call_tool("parse_pdf_to_markdown", {"pdf_source": "paper.pdf", "method": engine})).structured_content["image_assets"]

async def main():
    with tempfile.TemporaryDirectory() as d: print("OUT" + json.dumps({e: len(await ask(e, d) or []) for e in ("mineru", "docling", "marker")}))
asyncio.run(main())
'''


def fails():
    """转不出来要说出来：退出码不为 0，讲清原因，不碰原来的文件。--remote 也算，用进程里的 MCP 服务顶替，不开端口。"""
    here = [BIN / "python", "-c", "from negentropy.perceives.cli.app import app; app()", "parse-pdf"]; far = [BIN / "python", "-c", REMOTE, "parse-pdf"]; none, one = ("--page-start", "3", "--page-end", "3"), ("--page-start", "3", "--page-end", "4")
    with tempfile.TemporaryDirectory(dir="/private/tmp") as t:
        ask = {"空的页码范围": (here, PDF, none, True), "文件不存在": (here, f"{t}/none.pdf", (), True), "空的页码范围，不给 -o": (here, PDF, none, False),
               "空的页码范围，--remote": (far, PDF, (*none, "--remote", "http://127.0.0.1:1"), True), "转得出来，--remote": (far, PDF, (*one, "--remote", "http://127.0.0.1:1"), True)}
        for i in range(len(ask)): (pathlib.Path(t) / f"{i}.md").write_text("原来的内容")
        runs = {n: subprocess.Popen([*go, src, "-m", "pymupdf", *more, *(("-o", f"{t}/{i}.md") if out else ())], cwd=t, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for i, (n, (go, src, more, out)) in enumerate(ask.items())}
        for i, (n, r) in enumerate(runs.items()):
            said = r.communicate(timeout=300)[0]; md = (pathlib.Path(t) / f"{i}.md").read_text(); low = said.lower(); seen = f"exit={r.returncode}，文件剩 {len(md)} 字：{said[-300:]}"
            if n.startswith("转得出来"): ok(r.returncode == 0 and "Scaled Dot-Product Attention" in md and "TextContent" not in md, f"{n}：存下来的是正文", seen)
            else: ok(r.returncode != 0 and md == "原来的内容" and "saved" not in low and "traceback" not in low and re.search(r"page|页|exist|no such|not found|不存在|找不到", low), f"{n}：报错，不碰原来的文件", seen)


def named():
    """docling、marker 连着转几份时图都存进同一个目录，后一份会盖掉前一份：在它们改好以前，不能把图的地址交出去。"""
    p = subprocess.run([BIN / "python", "-c", NAMED], cwd=tempfile.gettempdir(), env=ENV, capture_output=True, text=True); line = next((x for x in p.stdout.splitlines() if x.startswith("OUT")), "")
    if not line: return ok(False, "点名引擎的图，从工具出口验得到", p.stderr[-600:])
    ok(json.loads(line[3:]) == {"mineru": 1, "docling": 0, "marker": 0}, "点名 mineru 才交出图的地址，docling、marker 照旧为空", line[3:])


if __name__ == "__main__":
    t = time.time()
    with concurrent.futures.ThreadPoolExecutor() as pool: list(pool.map(lambda f: f(), (units, suite, mcp, cli, real, fails, named)))
    print(f"{'不通过：' + '；'.join(bad) if bad else '全部通过'}（{time.time() - t:.0f} 秒）"); sys.exit(bool(bad))
