"""验收：转换程序搬到 apps/perceives 以后自己站得住：没有旧仓的地址和路径，没有这台电脑的路径和用户名，链接打得开，单测照样全过，同一份 PDF 转出来跟搬之前一字不差。
在 maxwell 的工作目录里跑，约两分钟。程序跑的是提交里的那份，导到 /private/tmp 下的临时目录，做完删掉；用旧工作区装好的环境，只读。SLOW=1 多跑一遍默认引擎（再加三分钟）。"""
import concurrent.futures as cf, difflib, importlib.util, os, pathlib, re, shutil, subprocess, sys, tempfile, time
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; HOME = HERE.parents[2]; WT = pathlib.Path.cwd()
spec = importlib.util.spec_from_file_location("docs", HERE.parent / "move-docs/check.py"); D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)  # 查链接、锚点、公开扫描用文章那件的写法
START, SITE = "899ecd7", "origin/move-site"  # 原样摆到新位置的那个提交；网站那件，合起来看链接
BIN = pathlib.Path("/Users/cm.huang/orca/workspaces/negentropy/converter-mineru/apps/negentropy-perceives/.venv/bin"); PDF = HOME / "corpus/attention-is-all-you-need/source.pdf"
MINE = ("apps/perceives/", "docs/reference/perceives/", "docs/assets/architecture/perceives/", "docs/assets/mermaid/perceives/", "docs/assets/architecture/apps/", "docs/assets/mermaid/apps/", "docs/diagrams/")
ALSO = {"docs/assets/mermaid/README.md", "docs/README.md", "docs/.agents/knowledge-map.md"}
PIN = re.compile(r"ThreeFish-AI/negentropy/(?:blob|tree)/[0-9a-f]{7,40}")  # 钉在提交上的旧仓链接是证据，留着
OLD = re.compile(r"apps/negentropy|negentropy-(?:wiki|ui|backend|influence)|threefish-ai/(?:data-)?negentropy(?:-perceives|\.perceives)?\b|(?<![\w/])cli\.sh|docs/agents/", re.I)
CI = re.compile(r"\b(?:ci|release|dependencies|review)\.yml\b|TestPyPI|workflow_call|perceives-v\*|Codecov|Required Reviewers|OIDC", re.I)
SEEN = {("apps/perceives/src/negentropy/perceives/cli/commands/discover_links.py", "不该公开的措辞"), ("apps/perceives/tests/fixtures/webpage/anthropic_harness_design.html", "自己配的写法")}  # 逐条看过：一个是布尔参数的说明，一个是公开文章的副本
ok, bad, git = D.ok, D.bad, D.git
top = pathlib.Path(tempfile.mkdtemp(prefix="move-conv-", dir="/private/tmp"))
CLI = [BIN / "python", "-c", "from negentropy.perceives.cli.app import app; app()"]


def env(src, **more):
    home = top / "home"; home.mkdir(exist_ok=True)
    return {k: v for k, v in os.environ.items() if k in ("LANG", "LC_ALL", "TERM")} | {"HOME": str(home), "TMPDIR": str(top), "PYTHONPATH": str(src / "apps/perceives/src"), "PATH": f"{BIN}:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin", "PYTHONDONTWRITEBYTECODE": "1", "COLUMNS": "200", "HF_HOME": str(pathlib.Path.home() / ".cache/huggingface"), "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"} | more


def put(ref):
    to = top / "src"; to.mkdir(); a = subprocess.Popen(["git", "archive", ref, "apps/perceives", "docs/reference/perceives"], cwd=WT, stdout=subprocess.PIPE)
    subprocess.run(["tar", "-x", "-C", to], stdin=a.stdout, check=True); assert a.wait() == 0; return to


def static():
    ok(not git("status", "--porcelain", "--untracked-files=all", "--", ".", ":!.claude", ":!.temp", ":!.context").strip(), "都提交了", git("status", "--porcelain").splitlines())
    now, was = D.tree("HEAD"), D.tree(START); changed = {f for f in now.keys() | was.keys() if now.get(f) != was.get(f)}
    ok(not (x := sorted(f for f in changed if not f.startswith(MINE) and f not in ALSO)), "只动了转换程序和它的说明、图", x)
    kept = lambda f: re.sub(r"(-dark\.png|-light\.png|\.html|\.mmd)$", "", f.split("/")[-1]) in ("development--ci-flow",)
    ok(not (x := sorted(f for f in was.keys() - now.keys() if not kept(f) and not f.startswith("apps/perceives/tests/unit/test_github_workflows") and not f.startswith("apps/perceives/tests/unit/test_workflow_guard"))), "搬来的文件一个没少（讲旧自动检查的图和测试除外）", x)
    size = {n: int(m.split()[3]) for m, n in (r.split("\t", 1) for r in git("ls-tree", "-r", "-l", "-z", "HEAD").split("\0") if r)}; ok(not (x := [f"{f} {s >> 10} KiB" for f, s in size.items() if f.startswith(MINE) and f in changed and s > 1280 << 10]), "改过的单个文件不超过 1280 KiB", x)
    texts = {f: (WT / f).read_text(encoding="utf-8", errors="replace") for f in now if not D.public_check.BINARY.search(f) and (f.startswith(MINE) or f in ALSO)}
    where = lambda rx, fs: [f"{f}:{i}  …{l[max(0, m.start() - 40):m.end() + 40].strip()}…" for f, t in sorted(fs.items()) for i, l in enumerate(t.split("\n"), 1) if (m := rx.search(PIN.sub("", l) if ".html" not in f else l))]
    prog = {f: t for f, t in texts.items() if f.startswith(("apps/perceives/", "docs/reference/perceives/", "docs/assets/mermaid/perceives/", "docs/assets/mermaid/apps/")) and not f.endswith(("uv.lock", "CHANGELOG.md")) and "/fixtures/" not in f}
    ok(not (x := where(OLD, prog)), "程序、说明和图源里没有旧仓的路径和地址", x)
    ok(not (x := where(CI, {f: t for f, t in prog.items() if f.startswith("docs/") and f != "docs/reference/perceives/issue.md"})), "说明里不再讲旧仓那套自动检查和发版", x)  # issue.md 是历史记录，跟 CHANGELOG.md 一样照原样留着
    me = subprocess.run(["id", "-un"], capture_output=True, text=True, check=True).stdout.strip(); local = re.compile(rf"{re.escape(me)}|(?-i:/Users/)|(?<![\w.])(?-i:/home/[a-z])|/var/folders/|/private/tmp/".encode(), re.I)
    brought = git("diff", "--name-only", "-z", "--no-renames", "--diff-filter=d", f"{START}~1", "HEAD").split("\0")[:-1]  # 这次带来和改过的全部文件，测试样本、历史记录、图片都算
    x = [f"{f}:{i}" for f in brought for i, l in enumerate((WT / f).read_bytes().split(b"\n"), 1) if local.search(l)]; ok(brought and not x, "这次带来的文件里没有这台电脑的路径和用户名", x)  # 只报位置，命中的字不打出来
    blob = {f: re.sub(r'<script id="archify-source-evidence-data".*?</script>', "", t, flags=re.S) for f, t in texts.items() if f.endswith(".html") and "/architecture/" in f and ("/perceives/" in f or "/apps/" in f)}
    ok(blob and not (x := where(re.compile("apps/negentropy"), blob)), "图上写的字里没有旧路径（钉在旧提交上的证据链接不算）", x if blob else "图没了")
    md = {f: t for f, t in texts.items() if f.endswith(".md") and f not in ALSO}; there = now.keys() | {f for f in D.tree(SITE) if f.startswith(("apps/wiki/", "docs/"))} | {"LICENSE", "README.md"}
    sample = re.compile(r"(?:^|/)(?:src|url|\.?/?images/filename|\.\.\.)$")  # 说明 Markdown 语法时举的例子
    ok(not (x := [f"{f}:{n}  {t}" for f, n, t in D.broken(md, there) if not sample.search(t)]), "说明里的链接和锚点都打得开", x)
    index = texts.get("docs/assets/mermaid/README.md", ""); lost = [f for f in now if f.startswith(("docs/assets/mermaid/perceives/", "docs/assets/mermaid/apps/")) and f.endswith(".mmd") and f"({f.removeprefix('docs/assets/mermaid/')})" not in index.replace("(./", "(")]
    ghost = [m for m in re.findall(r"\]\((?:\./)?((?:perceives|apps)/[^)]+\.mmd)\)", index) if f"docs/assets/mermaid/{m}" not in now]; ok(not lost + ghost, "图源索引跟转换程序的图一一对应", lost + ghost)
    used = "\n".join(t for f, t in texts.items() if f.endswith(".md")); shots = [f for f in now if f.startswith(("docs/assets/architecture/perceives/", "docs/assets/architecture/apps/")) and f.endswith("-dark.png") and f.split("/")[-1] not in used]; ok(not shots, "没有没人用的图", shots)
    rs = D.public_check.rules(); hits = [h for f, t in texts.items() for h in D.public_check.scan(f, t, rs) if (f, h.split("  ")[1]) not in SEEN and f not in ALSO]; ok(not hits, "公开扫描没有新命中", hits)
    dep = re.compile(r'(?ms)^(?:dependencies|\[dependency-groups\]|\[project\.optional-dependencies\]).*?^\]'); old, new = git("show", f"{START}:apps/perceives/pyproject.toml"), texts["apps/perceives/pyproject.toml"]; pins = lambda t: sorted(re.findall(r'^\s*"([^"]+)"', "\n".join(dep.findall(t)), re.M))
    ok(pins(old) == pins(new) and now["apps/perceives/uv.lock"] == was["apps/perceives/uv.lock"], "依赖和版本一个没动", [x for x in difflib.unified_diff(pins(old), pins(new), lineterm="") if x[:1] in "+-" and x[:3] not in ("+++", "---")])
    src = {f for f in changed if f.startswith("apps/perceives/src/")}; code = lambda t: re.sub(r"(?m)^\s*#.*$|\s+#\s.*$", "", re.sub(r'(?s)""".*?"""', "", t)).split(); more = {"apps/perceives/src/negentropy/perceives/ops/pdf.py", "apps/perceives/src/negentropy/perceives/cli/commands/parse_pdf.py", "apps/perceives/src/negentropy/perceives/cli/commands/parse_pdfs.py", "apps/perceives/src/negentropy/perceives/pipeline/batch_merge.py"}
    ok(not (x := sorted(f for f in src - more if f not in was or f not in now or code(git("show", f"{START}:{f}")) != code(texts[f]))), "源码只在点名的四个文件里改了逻辑，别处只改注释", x)


def units(src):
    """全量单测分七份同时跑；不许现场装依赖。"""
    uv = top / "bin/uv"; uv.parent.mkdir(); uv.write_text(f'#!/bin/sh\necho "$@" >> "{top}/uv.log"\n'); uv.chmod(0o755); e = env(src); e["PATH"] = f"{uv.parent}:{e['PATH']}"; app = src / "apps/perceives"
    where = subprocess.run([BIN / "python", "-c", "import negentropy.perceives as m; print(m.__file__)"], cwd=app, env=e, capture_output=True, text=True).stdout.strip(); ok(where.startswith(str(app.resolve())), "加载的是 apps/perceives 里的源码", where)
    p = subprocess.run([BIN / "python", "-m", "pytest", "tests/unit", "-q", "-n", "7", "--tb=line", "-p", "no:cacheprovider", "-o", "addopts="], cwd=app, env=e, capture_output=True, text=True, timeout=900)
    last = next((x for x in reversed(p.stdout.splitlines()) if " passed" in x), p.stderr[-300:]); n = int((re.search(r"(\d+) passed", last) or [0, 0])[1])
    ok(p.returncode == 0 and n >= 2150, f"单测一条不红，{n} 条，不少于 2150 条", [last, *(x for x in p.stdout.splitlines() if x.startswith(("FAILED", "ERROR")))]); ok("sync" not in ((top / "uv.log").read_text() if (top / "uv.log").exists() else ""), "跑单测不会现场装依赖")


TWO = r'''
import asyncio, json, pathlib, sys, types
import negentropy.perceives.pipeline as pipe
from negentropy.perceives.ops import pdf as P
from negentropy.perceives.pipeline.models import PipelineResult
from negentropy.perceives.cli.commands import parse_pdf as one
out, top = {}, pathlib.Path(sys.argv[1])
# 一、第 2 份落图时写盘出错：它自己的正文留着、原因记在它头上，后面的照转
async def fake(source, **k): return P.PDFResponse(success=True, pdf_source=source, method="x", output_format="markdown", content="body of " + source, conversion_time=0.0)
real, P.parse_pdf_to_markdown = P.parse_pdf_to_markdown, fake
def boom(r):
    if r.pdf_source == "b": raise OSError(28, "no space left 7431")
    return r
got = asyncio.run(P.parse_pdfs_to_markdown(["a", "b", "c", "d"], on_result=boom)); P.parse_pdf_to_markdown = real
out["batch"] = [(r.pdf_source, r.success, r.content or "", r.error or "") for r in got.results]
# 二、三段里中间那段是空的；三、中间那段超时后只剩兜底的文字
def run(results, name):
    left = iter(results)
    async def stub(**k):
        r = next(left)
        if isinstance(r, Exception): raise r
        return r
    pipe.run_pdf_pipeline = stub
    try: import negentropy.perceives.pipeline.pdf_pipeline as q; q.run_pdf_pipeline = stub
    except ImportError: pass
    import inspect
    want = inspect.signature(P._run_batched_pipeline).parameters; base = dict(pdf_source=str(top / "six.pdf"), output_format="markdown", total_pages=6, batch_size=2, extract_images=True, extract_tables=True, extract_formulas=True, embed_images=False, output_dir=str(top / name), resume=False, start_time=0.0)
    if "run_pdf_pipeline" in want: base["run_pdf_pipeline"] = stub
    r = asyncio.run(P._run_batched_pipeline(**{k: v for k, v in base.items() if k in want}))
    return [r.success, r.error or "", (r.enhanced_assets or {}).get("partial_failures"), "TEXT-ONE" in (r.content or ""), "TEXT-THREE" in (r.content or ""), "MIDDLE" in (r.content or "")]
good = lambda t: PipelineResult(success=True, markdown=t, word_count=3)
out["blank"] = run([good("TEXT-ONE words"), good("<!-- page -->\n"), good("TEXT-THREE words")], "s1")
async def light(**k): return PipelineResult(success=True, markdown="MIDDLE words only", word_count=3, engines_used=["pymupdf-fallback"], metadata={"fallback_engine": "pymupdf"})
P._fallback_slice_lightweight = light
bad = PipelineResult(success=False, error="engine died")
out["fallback"] = run([good("TEXT-ONE words"), bad, bad, good("TEXT-THREE words")], "s2")
print("OUT" + json.dumps(out, ensure_ascii=False))
'''


def two(src):
    """评审留下的两处：一份落图出错不连累别的；长文档某一段是空的、只剩文字，要说得出是哪几页。"""
    import json
    t = top / "two"; t.mkdir(); subprocess.run([BIN / "python", "-I", "-c", "import fitz, sys; d = fitz.open(); [d.new_page() for _ in range(6)]; d.save(sys.argv[1])", t / "six.pdf"], check=True, env=env(src))
    p = subprocess.run([BIN / "python", "-c", TWO, t], cwd=t, env=env(src), capture_output=True, text=True, timeout=300); line = next((x for x in p.stdout.splitlines() if x.startswith("OUT")), "")
    if not line: return ok(False, "两处小事的探针跑得完", p.stderr[-900:])
    d = json.loads(line[3:]); b = {n: (s, c, e) for n, s, c, e in d["batch"]}
    ok(len(b) == 4 and all(b[k][0] and b[k][1] == f"body of {k}" and not b[k][2] for k in "acd"), "一份落图出错，别的几份照转", str(d["batch"])); ok(b.get("b", [0, "", ""])[1] == "body of b" and "7431" in b.get("b", ["", "", ""])[2], "出错的那份正文还在，原因写在它自己头上", str(b.get("b")))
    s, e, f, a, c, _ = d["blank"]; ok(s and e and a and c and [(x["start"], x["end"]) for x in f or []] == [(2, 4)], "长文档中间一段是空的：说得出缺第 3 到 4 页", str(d["blank"]))
    s, e, f, a, c, m = d["fallback"]; ok(s and a and c and m and e and re.search("图|image", e + str(f), re.I) and [(x["start"], x["end"]) for x in f or []] == [(2, 4)], "某一段只救回文字：说得出第 3 到 4 页没有图", str(d["fallback"]))


def same(src, name, *args):
    """真转一份，跟搬之前的一字不差。"""
    to = top / f"{name}.md"; p = subprocess.run([*map(str, CLI), "parse-pdf", str(PDF), *args, "-o", str(to)], cwd=top, env=env(src), capture_output=True, text=True, timeout=900); want = (HERE / f"ref-{name}.md").read_text(); got = to.read_text() if to.exists() else ""
    ok(p.returncode == 0 and got == want, f"真转一份 PDF（{name}），跟搬之前一字不差", [f"退出码 {p.returncode}，{len(got)} 字，原来 {len(want)} 字", *[x for x in difflib.unified_diff(want.splitlines(), got.splitlines(), lineterm="", n=0) if x[:1] in "+-"][:5], *(p.stderr.splitlines()[-3:] if p.returncode else [])])


if __name__ == "__main__":
    t = time.time()
    try:
        src = put("HEAD")
        with cf.ThreadPoolExecutor(4) as ex:
            for f in [ex.submit(static), ex.submit(units, src), ex.submit(two, src), ex.submit(same, src, "pymupdf", "-m", "pymupdf")]:
                try: f.result()
                except Exception as e: ok(False, "这一组跑得完", repr(e)[:400])
        if os.environ.get("SLOW"): same(src, "auto", "--page-start", "0", "--page-end", "2")
    finally: shutil.rmtree(top, ignore_errors=True)
    print(f"\n{'不通过：' + '；'.join(bad) if bad else '全部通过'}（{time.time() - t:.0f} 秒）"); sys.exit(bool(bad))
