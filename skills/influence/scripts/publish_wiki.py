"""发布 Wiki：语料库的文章只从家目录的 corpus/ 按白名单取，推到 negentropy 发布脚本指向的站点仓库。
negentropy 仓库 docs/ 里的文章由它的导出脚本一起带上，不过白名单。

  publish_wiki.py rehearse              演练：构建整站、跟线上对数、扫一遍，放进 data/wiki/pending/，不推送
  publish_wiki.py push --digest 指纹    主人点头后，把 pending 里那一份原样推上去

每条命令都关在系统沙箱里：只准写一个临时目录（做完删掉）和 pnpm 的锁目录；/Users、外接磁盘、临时目录和 Homebrew 的数据目录里，只看得到列出来的几处。
"""
import argparse, hashlib, html.parser, json, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, urllib.parse

import public_check, wiki_library

HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or pathlib.Path(__file__).resolve().parents[3])
DATA, PENDING, USER = HOME / "data/wiki", HOME / "data/wiki/pending", pathlib.Path.home()
SOURCE, BRANCH = "https://github.com/ThreeFish-AI/negentropy.git", "feature/1.x.x"
LOCAL = (HOME / "data/repos/negentropy").resolve()  # 只读：借它已有的 git 对象，少下 700 MB
READ = [USER / p for p in (".nvm", ".local/bin", ".local/share/uv", "Library/pnpm", "Library/Caches/pnpm", ".cache/node/corepack")]
NODE = max((USER / ".nvm/versions/node").glob("v24.*/bin"), key=lambda p: [int(x) for x in re.findall(r"\d+", p.parent.name)], default=USER / ".local/bin")  # nvm 里最新的 24
LOCKS = pathlib.Path(f"/private/tmp/pnpm-store-operation-locks-{os.getuid()}")  # pnpm 装依赖前在这里拿锁，读和写缺一样都装不了
PATH = f"{NODE}:{USER}/.local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"


SHUT = """(deny lsopen)(deny appleevent-send)(deny job-creation)(deny user-preference-read)(deny user-preference-write)
(deny mach-lookup (global-name-prefix "com.apple.pasteboard") (global-name-prefix "com.apple.windowserver"))
(deny network-outbound (remote unix-socket) (remote ip "localhost:*"))(allow network-outbound (literal "/private/var/run/mDNSResponder"))
(deny file-read-data (subpath "/Users") (subpath "/Volumes") (subpath "/private/tmp") (subpath "/private/var/tmp") (subpath "/private/var/folders") (subpath "/opt/homebrew/var") (subpath "/usr/local/var"))"""  # 不许叫系统在沙箱外面另开程序；剪贴板、屏幕、本机的端口、别的程序的 socket 和临时文件都碰不到，只留查域名的。sandbox.py 里也有一份


def boxed(root, *cmd, read=(), write=(), **env):
    """在沙箱里跑：只准写 root 和 pnpm 的锁目录，家目录里只看得到列出来的几处。失败就停，把最后几行带出来。"""
    q = lambda ps: " ".join(f'(subpath {json.dumps(str(p))})' for p in ps)
    profile = f'(version 1)(allow default){SHUT}(allow network-outbound {q([root.resolve()])})(deny file-write*)(allow file-write* {q([root.resolve(), "/dev/null", "/dev/fd", LOCKS, *write])})(deny file-read-data {q([USER])})(allow file-read-data {q([root.resolve(), LOCKS, *READ, *read])})'
    e = {"HOME": root / "home", "TMPDIR": root / "tmp", "PATH": PATH, "LANG": "en_US.UTF-8", "CI": "1", "GIT_TERMINAL_PROMPT": "0", "NEXT_TELEMETRY_DISABLED": "1", "XDG_CACHE_HOME": USER / "Library/Caches", "UV_CACHE_DIR": root / "uv", "COREPACK_HOME": USER / ".cache/node/corepack", **env}
    for d in ("home", "tmp"): (root / d).mkdir(exist_ok=True)
    cmd = ["/usr/bin/sandbox-exec", "-p", profile, *map(str, cmd)]
    p = subprocess.Popen(cmd, env={k: str(v) for k, v in e.items()}, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", stdin=subprocess.DEVNULL, start_new_session=True)
    try:
        out = p.communicate()[0]; return subprocess.CompletedProcess(cmd, p.returncode, out)
    except BaseException:  # 中途被停，连它带出来的子进程一起停
        os.killpg(p.pid, signal.SIGKILL); raise


def must(r, what, token=""):
    out = r.stdout.replace(token, "（令牌）") if token else r.stdout
    if r.returncode: raise SystemExit(f"{what}失败（退出码 {r.returncode}），没有推送：\n" + "\n".join(out.strip().splitlines()[-12:]))
    return out


def fetch(root, source, branch, *dirs, at=None):
    # 只有这一条读得到本机克隆的 .git；--dissociate 把借来的对象抄过来，之后装依赖和构建都不用再读它
    must(boxed(root, "git", "clone", "-q", "--no-checkout", "--single-branch", "--branch", branch, "--reference-if-able", LOCAL, "--dissociate", source, root / "src", read=[LOCAL / ".git"]), "克隆 negentropy ")
    must(boxed(root, "git", "-C", root / "src", "sparse-checkout", "set", "--no-cone", *dirs), "挑目录"); must(boxed(root, "git", "-C", root / "src", "checkout", "-q", at or branch), "检出")
    return must(boxed(root, "git", "-C", root / "src", "rev-parse", "HEAD"), "读提交号").strip()


def target(script):
    """站点仓库和分支以发布脚本里写的为准，这里不另记一份。"""
    got = dict(re.findall(r'^(WIKI_PAGES_(?:REPO|BRANCH))="\$\{\1:-([^}]+)\}"', script.read_text(), re.M)); return got["WIKI_PAGES_REPO"], got["WIKI_PAGES_BRANCH"]


class Main(html.parser.HTMLParser):
    """页面 <main> 里的字和图。"""
    def __init__(self): super().__init__(convert_charrefs=True); self.deep = self.skip = 0; self.text, self.img = [], []
    def handle_starttag(self, tag, attrs):
        self.skip += tag in ("script", "style"); self.deep += tag == "main"
        if tag == "img" and self.deep: self.img.append(dict(attrs).get("src") or "")
    def handle_endtag(self, tag): self.skip -= tag in ("script", "style"); self.deep -= tag == "main"
    def handle_data(self, data):
        if self.deep and not self.skip: self.text.append(data)


def page(f):
    p = Main(); p.feed(f.read_text(encoding="utf-8")); return re.sub(r"\s+", " ", "".join(p.text)).strip(), p.img


def pages(site): return {f.parent.relative_to(site).as_posix(): f for f in site.rglob("index.html") if ".git" not in f.parts}


def compare(new, live, banned):
    """整站跟线上比：新增、消失、正文变了的页面；坏图、还从仓库取的图；stop 列的字（见 stop_words）有没有出现。"""
    a, b = pages(new), pages(live); got = {"new": sorted(a.keys() - b.keys()), "gone": sorted(b.keys() - a.keys()), "changed": [], "lost": [], "remote": [], "traces": [], "images": 0}
    for name, f in sorted(a.items()):
        text, img = page(f); got["images"] += len(img); raw = f.read_text(encoding="utf-8")
        if name in b and page(b[name])[0] != text: got["changed"].append(name)
        got["lost"] += [f"{name}  {i}" for i in img if i.startswith("/") and not (new / urllib.parse.unquote(i.lstrip("/").split("?")[0])).is_file()]
        got["remote"] += [f"{name}  {i}" for i in img if re.search(r"github(?:usercontent)?\.com/ThreeFish-AI/negentropy", i)]
        got["traces"] += [f"{name}  {h}" for h in banned if h in raw]
    return got


def sweep(content, new, rs):
    """要上站的内容整个扫一遍：回 (扫到的 [(在哪类, 一条)], 没扫的)。在哪类：新上线或改过的页面、线上本来就有的页面、页面以外。"""
    hits, left = [], []
    def add(kind, where, text):
        for h in public_check.scan(where, text, rs): left.append(h) if public_check.UNREAD in h else hits.append((kind, h))
    for f in sorted((content / "entries").glob("*.json")):
        e = json.loads(f.read_text()); where = any(p.endswith("/" + e["entry_slug"]) or p == e["entry_slug"] for p in new)  # 作者、网址、摘要这些字段也会上站
        add("新" if where else "旧", e["entry_slug"], "\n".join(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for v in e.values()))
    for where, text in public_check.files([content]):
        if pathlib.Path(where).parent != content / "entries": add("外", where.removeprefix(f"{content.parent}/"), text)
    return hits, left


def digest(site, *source):
    """主人点头认的是这一份站点，连同它从哪个仓库、哪个分支、哪个提交来：push 要照着那个提交里的脚本推。"""
    h = hashlib.sha256(json.dumps(source).encode())
    for f in sorted(p for p in site.rglob("*") if p.is_file()): h.update(f"{f.relative_to(site).as_posix()}\0".encode() + hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()[:12]


def stop_words():
    """wiki.json 的 stop 列能公开写的字；stop_local 为真时还要读本机的 data/private-terms-move.json，读不到就停，不能当成没有要查的词。"""
    site = json.loads((DATA / "wiki.json").read_text()); words = list(site.get("stop", []))
    if site.get("stop_local"):
        f = HOME / "data/private-terms-move.json"
        try: local = json.loads(f.read_text(encoding="utf-8"))["wiki_stop"]
        except (OSError, ValueError, KeyError, TypeError) as e: raise SystemExit(f"读不到本机的停发词：{f} 的 wiki_stop（{type(e).__name__}），补上再演练")
        if not isinstance(local, list) or not local or not all(isinstance(w, str) and w.strip() for w in local): raise SystemExit(f"{f} 的 wiki_stop 要是一组非空的词")
        words += local
    return words


def rehearse(a):
    banned = stop_words(); root = pathlib.Path(tempfile.mkdtemp(prefix="wiki-publish-", dir="/private/tmp"))
    try:
        commit = fetch(root, a.source, a.branch, "/*", "!/apps/*", "/apps/negentropy/", "/apps/negentropy-wiki/"); src = root / "src"
        n = wiki_library.build(DATA, HOME / "corpus", root / "library"); shutil.copy(DATA / "removed-ok.txt", root)
        install = f"cd src && pnpm install --frozen-lockfile --ignore-scripts --filter 'negentropy-wiki...'"
        if boxed(root, "bash", "-c", f"{install} --offline --frozen-store --store-dir '{USER}/Library/pnpm/store'").returncode:  # 本机缓存不全，就下载到临时目录
            must(boxed(root, "bash", "-c", install, XDG_CACHE_HOME=root / "cache"), "装前端依赖")
        repo, line = target(src / "scripts/publish-wiki-pages.sh"); pages_git = root / "pages.git"  # 线上版本只下一次，演练和比对都用它
        must(boxed(root, "git", "clone", "-q", "--bare", "--depth", "1", "--branch", line, repo, pages_git), "取线上版本")
        out = must(boxed(root, "bash", src / "scripts/publish-wiki-pages.sh", WIKI_PAGES_REPO=f"file://{pages_git}", WIKI_LIBRARY_DIR=root / "library", WIKI_PAGES_DRY_RUN=1, WIKI_PAGES_REMOVED_OK=root / "removed-ok.txt"), "演练")
        site, live = src / ".temp/wiki-pages-rehearsed", root / "live"
        must(boxed(root, "git", "--git-dir", pages_git, "worktree", "add", "-q", "--detach", live, line), "检出线上版本")
        got = compare(site, live, banned); hits, unread = sweep(src / "apps/negentropy-wiki/content", {*got["new"], *got["changed"]}, public_check.rules())
        shutil.rmtree(PENDING, ignore_errors=True); PENDING.mkdir(parents=True); shutil.move(site, PENDING / "site")
    finally:
        shutil.rmtree(root, ignore_errors=True)
    mark, size = digest(PENDING / "site", a.source, a.branch, commit), sum(f.stat().st_size for f in (PENDING / "site").rglob("*") if f.is_file()) / 1e6
    stop = {"找不到的图": got["lost"], "还从仓库取的图": got["remote"], "stop 列的字": got["traces"]}; blocked = [k for k, v in stop.items() if v]
    (PENDING / "state.json").write_text(json.dumps({"digest": mark, "commit": commit, "source": a.source, "branch": a.branch, "blocked": blocked, "new": got["new"]}, ensure_ascii=False, indent=1))
    came = f"来源 {a.source} 的 {a.branch}，提交 {commit[:9]}" + ("" if (a.source, a.branch) == (SOURCE, BRANCH) else "。不是默认来源，只能看，推不上去")
    lines = [f"# Wiki 演练 {mark}，{came}", "", f"语料库 {n} 篇。整站 {len(pages(PENDING / 'site'))} 页、{got['images']} 张图、{size:.0f} MB。", ""]
    for k, v in ({"新增的页面": got["new"], "消失的页面": got["gone"], "正文变了的页面": got["changed"]} | stop | {"扫到的词，在这次新上线或改过的页面里": [h for x, h in hits if x == "新"], "扫到的词，线上本来就有的页面里": [h for x, h in hits if x == "旧"], "扫到的词，在页面以外的内容里": [h for x, h in hits if x == "外"], "没扫的": unread}).items():
        lines += [f"## {k} {len(v)}", "", *(f"- {x}" for x in v), ""]
    (PENDING / "report.md").write_text("\n".join(lines))
    print(f"演练好了，没有推送。指纹 {mark}\n{came}\n新增 {len(got['new'])}、消失 {len(got['gone'])}、正文变了 {len(got['changed'])}；扫到 {len(hits)} 处要逐条看\n" + (f"不能上线：{'、'.join(blocked)}\n" if blocked else "") + f"报告：{PENDING}/report.md")
    return bool(blocked)


def push(a):
    s = json.loads((PENDING / "state.json").read_text())
    if s["blocked"]: raise SystemExit(f"这一份不能上线：{'、'.join(s['blocked'])}")
    if not a.digest == s["digest"] == digest(PENDING / "site", s["source"], s["branch"], s["commit"]): raise SystemExit("指纹对不上：主人点头的不是现在这一份，重新演练")
    if not a.target and (s["source"], s["branch"]) != (SOURCE, BRANCH): raise SystemExit(f"这一份来自 {s['source']} 的 {s['branch']}，不是默认来源，不给令牌，没有推送")
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip() if not a.target else ""
    root = pathlib.Path(tempfile.mkdtemp(prefix="wiki-publish-", dir="/private/tmp"))
    try:
        fetch(root, s["source"], s["branch"], "/scripts/", at=s["commit"]); shutil.copy(DATA / "removed-ok.txt", root)
        env = {"WIKI_PAGES_REPO": a.target} if a.target else {"WIKI_PAGES_TOKEN": token}
        print(must(boxed(root, "bash", root / "src/scripts/publish-wiki-pages.sh", read=[PENDING], write=[a.target.removeprefix("file://")] if a.target else [], WIKI_PAGES_OUT_DIR=PENDING / "site", WIKI_PAGES_REMOVED_OK=root / "removed-ok.txt", **env), "推送", token).strip().splitlines()[-1])
    finally:
        shutil.rmtree(root, ignore_errors=True)
    (DATA / "removed-ok.txt").write_text(""); shutil.rmtree(PENDING)  # 点过头的清单只管这一次


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("rehearse"); q.add_argument("--source", default=SOURCE); q.add_argument("--branch", default=BRANCH)
    q = s.add_parser("push"); q.add_argument("--digest", required=True); q.add_argument("--target", help="只给测试用：推到本地裸仓库，写 file:///路径")
    a = p.parse_args(); signal.signal(signal.SIGTERM, lambda *_: sys.exit("被停掉了，没有推送"))  # 走到 finally，把临时目录删掉
    sys.exit({"rehearse": rehearse, "push": push}[a.cmd](a) or 0)
