"""验收：negentropy 的发布脚本能不能只靠文件把 Wiki 整站发出来，该停的时候停。在仓库的工作目录里跑，约一分半。

每一步都从当前提交克隆一份干净的，在系统沙箱里跑：HOME 是空的，数据库地址不通，只准写临时目录。
"""
import concurrent.futures as cf, json, os, pathlib, shutil, signal, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve().parent; sys.path.insert(0, str(HERE))
import site_diff, wiki_library
REAL = pathlib.Path.home(); WT = pathlib.Path.cwd(); LIVE = "e421c88"
CACHE = pathlib.Path("/private/tmp/wiki-check-cache")           # 线上站点的副本，只下载一次
ROOT = pathlib.Path(os.environ.get("WIKI_CHECK_ROOT") or tempfile.mkdtemp(prefix="wiki-check-", dir="/private/tmp")); os.environ["WIKI_CHECK_ROOT"] = str(ROOT)  # 比对用的子进程会重新导入本文件，不能再建一个
SB = '(version 1)(allow default)(deny file-write*)(allow file-write* (subpath (param "ROOT")) (subpath "/dev"))'
PATH = f"{REAL}/.nvm/versions/node/v24.22.1/bin:{REAL}/.local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
SKIP = json.dumps([".zh.md", *site_diff.words("wiki_check_skip_files")])
bad = []


def ok(cond, what, detail=""):
    print(("通过  " if cond else "不通过  ") + what + ("" if cond or not detail else f"\n        {detail}"), flush=True)
    if not cond: bad.append(what)
    return cond


def git(*a, cwd=None): return subprocess.run(["git", *map(str, a)], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def run(case, *cmd, timeout=150, **env):
    """沙箱里跑一条命令，返回 (退出码, 输出, 秒)。gh 遮住，免得把本机登录态带进来。"""
    home = ROOT / case / "home"; tmp = ROOT / case / "tmp"; fake = ROOT / case / "bin"
    for d in (home, tmp, fake): d.mkdir(parents=True, exist_ok=True)
    (fake / "gh").write_text("#!/bin/sh\nexit 1\n"); (fake / "gh").chmod(0o755)
    e = {"HOME": home, "TMPDIR": tmp, "PATH": f"{fake}:{PATH}", "LANG": "en_US.UTF-8", "CI": "1", "GIT_TERMINAL_PROMPT": "0", "NEXT_TELEMETRY_DISABLED": "1", "UV_CACHE_DIR": ROOT / "uv",
         "XDG_CACHE_HOME": REAL / "Library/Caches", "COREPACK_HOME": REAL / ".cache/node/corepack", "NE_DB_URL": "postgresql+asyncpg://nobody@127.0.0.1:1/none", "NE_KNOWLEDGE_WIKI_DOCS_SYNC__EXCLUDE_SUFFIXES": SKIP, **env}
    t = time.time()
    p = subprocess.Popen(["/usr/bin/sandbox-exec", "-D", f"ROOT={ROOT}", "-p", SB, "/usr/bin/env", "-i", *(f"{k}={v}" for k, v in e.items()), *map(str, cmd)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", stdin=subprocess.DEVNULL, start_new_session=True)
    try: out, code = p.communicate(timeout=timeout)[0], p.returncode
    except subprocess.TimeoutExpired:  # 连它带出来的子进程一起停，不然还在后台下载
        os.killpg(p.pid, signal.SIGKILL); out, code = p.communicate()[0] + f"\n超过 {timeout} 秒", 124
    (ROOT / case / f"{len(list((ROOT / case).glob('*.log')))}.log").write_text(out)
    return code, out, time.time() - t


def tail(out, n=4): return " / ".join(x.strip()[:200] for x in out.strip().splitlines()[-n:])


def publish(case, src=None, **env):
    e = {"WIKI_LIBRARY_DIR": ROOT / "library", "WIKI_PAGES_REPO": f"file://{ROOT}/pages.git", "WIKI_PAGES_DRY_RUN": "1", "WIKI_PAGES_REMOVED_OK": HERE / "removed-ok.txt"} | env
    return run(case, "bash", f"{src or ROOT / case / 'src'}/scripts/publish-wiki-pages.sh", **{k: v for k, v in e.items() if v is not None})


def deps(case):
    """借本机的 pnpm 缓存，只读。"""
    code, out, _ = run(case, "bash", "-c", f"cd '{ROOT / case / 'src'}' && pnpm install --offline --frozen-store --store-dir '{REAL}/Library/pnpm/store' --frozen-lockfile --ignore-scripts --filter 'negentropy-wiki...'")
    if code: raise SystemExit(f"环境问题：前端依赖装不上，不是代码的错：{tail(out)}")


def full():
    deps("full"); return publish("full")


def short():
    deps("short"); lib = ROOT / "short/library"; shutil.copytree(ROOT / "library", lib)
    next(lib.rglob("loop-engineering-ieee-pdf.md")).unlink(); return publish("short", WIKI_LIBRARY_DIR=lib)


def gates():
    """不用构建就该停的四种，共用一份克隆，一个接一个。"""
    src, got = ROOT / "gates/src", {}
    draft = src / "docs/research/zz-draft.md"; draft.write_text("# 草稿\n"); got["没提交的草稿"] = (*publish("gates"), ["zz-draft.md"]); draft.unlink()
    got["不给文章目录"] = (*publish("gates", WIKI_LIBRARY_DIR=None), ["WIKI_LIBRARY_DIR"])
    lib = ROOT / "gates/library"; shutil.copytree(ROOT / "library", lib); img = sorted((lib / "assets").rglob("*.png"))[0]; img.unlink()
    got["文章里的图缺一张"] = (*publish("gates", WIKI_LIBRARY_DIR=lib), [img.name])
    (src / "docs/README.md").open("a").write("\n还没推送的一行\n"); git("-c", "user.name=x", "-c", "user.email=x@example.com", "commit", "-qam", "没推送", cwd=src)
    got["没推送的提交"] = (*publish("gates"), ["docs"]); return got, (src / "apps/negentropy-wiki/out").exists()


def refs(p): return git("--git-dir", p, "for-each-ref", "--format=%(refname) %(objectname)")


def main():
    if not ok(not git("status", "--porcelain", cwd=WT), "工作目录没有没提交的改动"): return
    if not (CACHE / "pages.git").exists():
        CACHE.mkdir(exist_ok=True); git("clone", "-q", "--bare", "--branch", "master", "--single-branch", "--depth", "1", "https://github.com/ThreeFish-AI/threefish-ai.github.io.git", CACHE / "pages.git")
    if not git("--git-dir", CACHE / "pages.git", "rev-parse", "master").startswith(LIVE): raise SystemExit(f"线上站点变过了，不再是 {LIVE}，期望值要重新对")
    git("clone", "-q", "--bare", "--shared", CACHE / "pages.git", ROOT / "pages.git"); branch = git("branch", "--show-current", cwd=WT); (ROOT / "base").mkdir()

    def source():
        b = ROOT / "base/src"; git("clone", "-q", "--no-checkout", "--shared", "--single-branch", "--branch", branch, WT, b)
        git("sparse-checkout", "set", "--no-cone", "/*", "!/apps/*", "/apps/negentropy/", "/apps/negentropy-wiki/", cwd=b); git("checkout", "-q", branch, cwd=b)
        for c in ("full", "short", "gates"): (ROOT / c).mkdir(); subprocess.run(["cp", "-Rc", b, ROOT / c / "src"], check=True)
    with cf.ThreadPoolExecutor(3) as ex:
        jobs = [ex.submit(source), ex.submit(git, "clone", "-q", ROOT / "pages.git", ROOT / "live"), ex.submit(wiki_library.build, HERE, ROOT / "library")]; print([j.result() for j in jobs][2], "篇文章从语料库取出", flush=True)
    before = refs(ROOT / "pages.git")

    code, out, s = run("full", "bash", ROOT / "full/src/scripts/sync-wiki-content.sh", timeout=60, WIKI_LIBRARY_DIR=ROOT / "library")
    if not ok(code == 0 and (ROOT / "full/src/apps/negentropy-wiki/content/index.json").exists(), f"一分钟内只靠文件生成内容，不连数据库、不装后端（{s:.0f} 秒）", tail(out)): return
    heavy = {p.name for p in (ROOT / "uv").rglob("*") if p.name in ("sqlalchemy", "litellm", "asyncpg", "fastapi")}
    ok(not heavy, "没有把后端的依赖装进来", str(heavy))

    with cf.ThreadPoolExecutor(3) as ex: a, b, g = ex.submit(full), ex.submit(short), ex.submit(gates); (code, out, s), sh, (gs, built) = a.result(), b.result(), g.result()
    new = ROOT / "full/src/apps/negentropy-wiki/out"
    for name, (c, o, _, words) in gs.items(): ok(c not in (0, 124) and all(w in o for w in words), f"会停：{name}，并说出是哪个", f"退出码 {c}；{tail(o)}")
    ok(not built, "这四种都停在构建之前")
    ok(sh[0] not in (0, 124) and "wiki/harness-engineering/paper/loop-engineering-ieee-pdf" in sh[1], "会停：少一篇文章，并写出消失的网址", f"退出码 {sh[0]}；{tail(sh[1])}")
    if not ok(code == 0 and (new / "index.html").exists(), f"整站演练走到推送前（{s:.0f} 秒）", tail(out, 8)): return

    swap = ROOT / "swap.txt"; lines = (HERE / "removed-ok.txt").read_text().split(); swap.write_text("\n".join(sorted([*lines[1:], "negentropy/xx"])) + "\n")
    git("clone", "-q", "--bare", "--shared", CACHE / "pages.git", ROOT / "target.git"); old = git("--git-dir", ROOT / "target.git", "rev-parse", "master")
    for c in ("swap", "push"): (ROOT / c).mkdir()
    with cf.ThreadPoolExecutor(3) as ex:
        w = ex.submit(publish, "swap", ROOT / "short/src", WIKI_PAGES_OUT_DIR=new, WIKI_PAGES_REMOVED_OK=swap)
        p = ex.submit(publish, "push", ROOT / "gates/src", WIKI_PAGES_OUT_DIR=new, WIKI_PAGES_DRY_RUN="0", WIKI_PAGES_REPO=f"file://{ROOT}/target.git", WIKI_LIBRARY_DIR=None)
        with cf.ProcessPoolExecutor(4) as px: rows = list(px.map(site_diff.one_of, [(str(new), str(ROOT / "live"), x) for x in sorted(site_diff.pages(new))], chunksize=8))
        w, p = w.result(), p.result()
    ok(w[0] not in (0, 124) and "negentropy/xx" in w[1] and lines[0] in w[1], "会停：消失的页数对、但有一个网址跟确认过的不一样", f"退出码 {w[0]}；{tail(w[1])}")
    ok(refs(ROOT / "pages.git") == before, "上面这些一次都没推送")
    ok(p[0] == 0, "把演练过的那一份站点直接推出去，不重新构建", tail(p[1]))
    if p[0] == 0:
        t = ROOT / "target.git"; now = git("--git-dir", t, "rev-parse", "master"); files = set(git("--git-dir", t, "-c", "core.quotePath=false", "ls-tree", "-r", "--name-only", "master").splitlines())
        want = {str(f.relative_to(new)) for f in new.rglob("*") if f.is_file()} | {".nojekyll"}
        ok(now != old and files - {"CNAME"} == want, "推上去的跟演练的逐个文件一致", f"多 {sorted(files - want)[:3]} 少 {sorted(want - files)[:3]}")
        ok(any("-archive-" in r and r.endswith(old) for r in refs(t).splitlines()), "推送前把旧站存成了备份分支")

    n, l = site_diff.pages(new), site_diff.pages(ROOT / "live"); known = set((HERE / "added.txt").read_text().split())
    ok(l - n == set(lines), "消失的正好是确认过的 10 个网址", str((l - n) ^ set(lines))); ok(known <= n - l, "该新增的 39 页都在", str(known - n))
    ok(not (x := [(r[0], i) for r in rows for i in r[5]]), "没有找不到的图", str(x[:3])); ok(not (x := [(r[0], i) for r in rows for i in r[6]]), "没有图还从仓库取", str(x[:3]))
    ok((x := sum(len(r[2]) for r in rows)) >= 650, f"整站图片 {x} 张")
    wiki = {d["path"]: d["title"] for d in json.loads((HERE / "wiki.json").read_text())["docs"]}; diff = [r[0] for r in rows if r[0].startswith("wiki/") and r[3] is not None and r[1] != r[3]]
    newer = {"wiki/harness-engineering/blog/harness-design-long-running-apps-md",  # 语料库里是新版
             "wiki/harness-engineering/paper/llm-oriented-information-retrieval-a-denoising-first-perspective-pdf"}  # 12-26 17:28 换过坏页，接回 235 条参考文献
    ok(len(wiki) == 19 and set(diff) == newer, "19 篇里 17 篇跟线上一字不差，另两篇是换过的新版", str(set(diff) ^ newer))


if __name__ == "__main__":
    t = time.time()
    try: main()
    finally:
        if os.environ.get("KEEP"): print("现场留在", ROOT)
        else: subprocess.Popen(["rm", "-rf", ROOT], start_new_session=True)
    print(f"{'不通过：' + '；'.join(bad) if bad else '全部通过'}（{time.time() - t:.0f} 秒）"); sys.exit(bool(bad))
