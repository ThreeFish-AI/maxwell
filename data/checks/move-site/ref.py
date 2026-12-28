"""建对照：旧的网站程序（negentropy 291b2f864）配上搬过来的文章，建一遍整站，每页正文和图记进 ref.json.gz。只写临时目录。
  python3 -B ref.py 文章基线的提交号"""
import gzip, json, os, pathlib, re, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; HOME = HERE.parents[2]; sys.path[:0] = [str(HOME / "skills/influence/scripts")]
import publish_wiki as P
REPO = "/Users/cm.huang/Documents/projects/aurelius/negentropy"; OLD = "291b2f864c44bf84f81cc6ef669e63597436ce90"; REF = "1" * 40


def put(commit, to, *paths):
    a = subprocess.Popen(["git", "-C", REPO, "archive", commit, *paths], stdout=subprocess.PIPE); subprocess.run(["tar", "-x", "-C", to], stdin=a.stdout, check=True); assert a.wait() == 0


def docs(to, commit, wiki=True):
    """要上站的 docs/：搬过来的文章，加转换程序和网站两份参考说明。"""
    put(commit, to, "docs"); fig = ["docs/reference/perceives", "docs/assets/architecture/perceives", "docs/assets/mermaid/perceives"]
    put(OLD, to, *fig, *(["docs/reference/wiki", "docs/reference/_category_.json", "docs/reference/readme.md", "docs/assets/architecture/wiki", "docs/assets/mermaid/wiki"] if wiki else []))


def main():
    top = pathlib.Path(tempfile.mkdtemp(prefix="move-ref-", dir="/private/tmp")); src = top / "src"; src.mkdir()
    try:
        old = pathlib.Path("/private/tmp/claude-501/move-proto/src"); listed = subprocess.run(["git", "-C", str(old), "ls-files", "-z", "apps/negentropy-wiki", "scripts", "package.json", "pnpm-lock.yaml", "pnpm-workspace.yaml"], capture_output=True, text=True, check=True).stdout.split("\0")
        for f in filter(None, listed): (src / f).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(old / f, src / f)
        docs(src, sys.argv[1]); shutil.copytree("/private/tmp/claude-501/move-proto/box/library", top / "library"); lock = pathlib.Path(f"/private/tmp/pnpm-store-operation-locks-{os.getuid()}")
        box = lambda *c, **k: P.boxed(top, *c, read=[lock], write=[lock], **k)
        P.must(box("bash", "-c", f"cd src && pnpm install --frozen-lockfile --ignore-scripts --filter 'negentropy-wiki...' --offline --frozen-store --store-dir '{P.USER}/Library/pnpm/store'"), "装前端依赖")
        P.must(box("bash", src / "scripts/sync-wiki-content.sh", WIKI_LIBRARY_DIR=top / "library", NE_KNOWLEDGE_WIKI_DOCS_SYNC__GITHUB_REPO="maxwell", NE_KNOWLEDGE_WIKI_DOCS_SYNC__GITHUB_REF=REF), "生成内容")
        P.must(box("bash", "-c", "cd src && pnpm --filter negentropy-wiki build", NODE_ENV="production", WIKI_CONTENT_DIR=src / "apps/negentropy-wiki/content"), "构建")
        out = src / "apps/negentropy-wiki/out"; got = {k: dict(zip(("text", "images"), P.page(f))) for k, f in P.pages(out).items()}
        (HERE / "ref.json.gz").write_bytes(gzip.compress(json.dumps(got, ensure_ascii=False, sort_keys=True).encode(), mtime=0)); print(len(got), "页，", sum(len(x["images"]) for x in got.values()), "张图")
    finally: shutil.rmtree(top, ignore_errors=True)


if __name__ == "__main__": main()
