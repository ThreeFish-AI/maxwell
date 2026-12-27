"""发布 Wiki：语料库的文章只从家目录的 corpus/ 按白名单取；docs/ 和网站程序 apps/wiki/ 用 maxwell 仓库里的，
默认来源时要跟家目录的一个文件不差。推到发布脚本指向的站点仓库。docs/ 里的文章由导出脚本一起带上，不过白名单。

  publish_wiki.py rehearse              演练：构建整站、跟线上对数、扫一遍，放进 data/wiki/pending/，不推送
  publish_wiki.py push --digest 指纹    主人点头后，把 pending 里那一份原样推上去
  publish_wiki.py live                  推完以后查线上，只读公开网页，不登录

rehearse 和 push 跑的每条命令都关在系统沙箱里：只准写一个临时目录（做完删掉）和 pnpm 的锁目录；沙箱外的代码不往这个临时目录里写；/Users、外接磁盘、临时目录和 Homebrew 的数据目录里，只看得到列出来的几处。
"""
import argparse, concurrent.futures, datetime as dt, hashlib, html, html.parser, json, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, urllib.parse

import public_check, wiki_library, web
from intake import picture

HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or pathlib.Path(__file__).resolve().parents[3])
DATA, PENDING, USER = HOME / "data/wiki", HOME / "data/wiki/pending", pathlib.Path.home()
SOURCE, BRANCH = "https://github.com/ThreeFish-AI/maxwell.git", "main"
LOCAL = (HOME / "data/repos/maxwell.git").resolve()  # 只读：裸仓库，借它已有的 git 对象
SAME = ("docs", "apps/wiki")  # 整站里从仓库来的两处，默认来源时要跟家目录的一样
MADE = re.compile(r"(^|/)(__pycache__|node_modules|\.DS_Store|\.env[^/]*)(/|$)|^apps/wiki/(\.next/|\.temp/|out/|content/|public/assets/|next-env\.d\.ts$)")  # 家里装过依赖、跑过预览才有的，仓库本来就不收
TITLE = "Maxwell Wiki"  # 首页标题的开头
STAMP = "publish-stamp.txt"  # 站点里的标记文件，内容由整站算出来；live 靠它认线上换成了没有。点开头的名字别用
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
    if root.is_symlink(): raise SystemExit(f"停下：临时目录 {root} 成了软链接")  # 上一条命令能把它换掉
    real = root.parent.resolve() / root.name  # 只解析上级：root 被换成软链接，可写范围也不跟到链接指的地方
    q = lambda ps: " ".join(f'(subpath {json.dumps(str(p))})' for p in ps)
    profile = f'(version 1)(allow default){SHUT}(allow network-outbound {q([real])})(deny file-write*)(allow file-write* {q([real, "/dev/null", "/dev/fd", LOCKS, *write])})(deny file-read-data {q([USER])})(allow file-read-data {q([real, LOCKS, *READ, *read])})'
    e = {"HOME": root / "home", "TMPDIR": root / "tmp", "PATH": PATH, "LANG": "en_US.UTF-8", "CI": "1", "GIT_TERMINAL_PROMPT": "0", "NEXT_TELEMETRY_DISABLED": "1", "XDG_CACHE_HOME": USER / "Library/Caches", "UV_CACHE_DIR": root / "uv", "COREPACK_HOME": USER / ".cache/node/corepack", **env}
    cmd = ["/usr/bin/sandbox-exec", "-p", profile, "/bin/sh", "-c", 'mkdir -p "$HOME" "$TMPDIR" && exec "$@"', "sh", *map(str, cmd)]  # 这两个目录也在沙箱里建
    p = subprocess.Popen(cmd, env={k: str(v) for k, v in e.items()}, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", stdin=subprocess.DEVNULL, start_new_session=True)
    try:
        out = p.communicate()[0]; return subprocess.CompletedProcess(cmd, p.returncode, out)
    except BaseException:  # 中途被停，连它带出来的子进程一起停
        os.killpg(p.pid, signal.SIGKILL); raise


def move_out(root, rel, dest):
    """把 root/rel 挪到沙箱够不着的 dest。一级一级打开着走，哪一级是软链接就停；打开了的目录，后台进程换名字也换不走。"""
    flags, fds, (*up, name) = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, [], rel.split("/")
    try:
        fds.append(os.open(root, flags))
        for part in up: fds.append(os.open(part, flags, dir_fd=fds[-1]))
        os.rename(name, dest, src_dir_fd=fds[-1])  # 最后这一级是软链接就挪链接本身，不跟
    except OSError as e: raise SystemExit(f"停下：{root / rel} 挪不出来，路上有一级成了软链接或不见了（{e.strerror}）")
    finally:
        for fd in fds: os.close(fd)


def no_links(folder, what="站点"):
    """构建出来、沙箱外要读的目录，本身和里面都不许有软链接：本来就不该有，沙箱外的代码顺着它会读到、写到别处。"""
    if bad := [folder] if folder.is_symlink() else sorted(f for f in folder.rglob("*") if f.is_symlink()): raise SystemExit(f"{what}里有软链接，停下：" + "、".join(f"{what}目录本身" if f == folder else f.relative_to(folder).as_posix() for f in bad[:10]))


def scratch():
    """两个临时目录：第一个沙箱里可写；第二个沙箱里只读，要递进去的东西放这里。"""
    return (pathlib.Path(tempfile.mkdtemp(prefix=x, dir="/private/tmp")) for x in ("wiki-publish-", "wiki-publish-in-"))


def drop(d):
    """删临时目录；它要是被换成了软链接，只删链接。"""
    if d.is_symlink(): d.unlink()
    else: shutil.rmtree(d, ignore_errors=True)


def must(r, what, token=""):
    out = r.stdout.replace(token, "（令牌）") if token else r.stdout
    if r.returncode: raise SystemExit(f"{what}失败（退出码 {r.returncode}），没有推送：\n" + "\n".join(out.strip().splitlines()[-12:]))
    return out


def fetch(root, source, branch, *dirs, at=None):
    # 只有这一条读得到本机的裸仓库；--dissociate 把借来的对象抄过来，之后装依赖和构建都不用再读它
    must(boxed(root, "git", "clone", "-q", "--no-checkout", "--single-branch", "--branch", branch, "--reference-if-able", LOCAL, "--dissociate", source, root / "src", read=[LOCAL]), "克隆 maxwell ")
    must(boxed(root, "git", "-C", root / "src", "sparse-checkout", "set", "--no-cone", *dirs), "挑目录"); must(boxed(root, "git", "-C", root / "src", "checkout", "-q", at or branch), "检出")
    return must(boxed(root, "git", "-C", root / "src", "rev-parse", "HEAD"), "读提交号").strip()


def same_as_home(root):
    """提交里的 docs/、apps/wiki/ 要跟家目录的一个文件不差，多一个、少一个、内容不同都停：不然发出去的就不是家里那份。"""
    out = must(boxed(root, "git", "-C", root / "src", "ls-tree", "-r", "-z", "HEAD", "--", *SAME), "列提交里的文件")
    there = {name: meta.split()[2] for meta, name in (r.split("\t", 1) for r in out.split("\0") if r)}
    here = {f.relative_to(HOME).as_posix() for d in SAME for f in (HOME / d).rglob("*") if f.is_symlink() or f.is_file()}
    def blob(f): data = os.readlink(f).encode() if f.is_symlink() else f.read_bytes(); return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
    bad = [f"家里多出来：{n}" for n in sorted(here - there.keys()) if not MADE.search(n)] + [f"家里少了：{n}" for n in sorted(there.keys() - here)] + [f"内容不一样：{n}" for n in sorted(there.keys() & here) if blob(HOME / n) != there[n]]
    if bad: raise SystemExit(f"家目录跟要发的提交对不上 {len(bad)} 处，停下：\n" + "\n".join(bad[:40]) + (f"\n还有 {len(bad) - 40} 处" if len(bad) > 40 else "") + "\n家里改过的先推上仓库合进 main，仓库里新的先 repo.py pull")


def images_as_home(site):
    """导出器会把文章引用的仓库里任何位置的图打进 assets/repo/；docs/、apps/wiki/ 以外的那些 same_as_home 看不到，这里比。"""
    root = site / "assets/repo"; names = sorted((f.relative_to(root).as_posix(), f) for f in root.rglob("*") if f.is_file())
    bad = [f"{'内容不一样' if (HOME / n).is_file() else '家里少了'}：{n}" for n, f in names if not n.startswith(tuple(f"{d}/" for d in SAME)) and not ((HOME / n).is_file() and (HOME / n).read_bytes() == f.read_bytes())]
    if bad: raise SystemExit(f"站点里有 {len(bad)} 张仓库图跟家目录对不上，停下：\n" + "\n".join(bad[:40]) + "\n家里改过的先推上仓库合进 main，仓库里新的先 repo.py pull")


def target(script):
    """站点仓库和分支以发布脚本里写的为准，这里不另记一份。"""
    got = dict(re.findall(r'^(WIKI_PAGES_(?:REPO|BRANCH))="\$\{\1:-([^}]+)\}"', script.read_text(), re.M)); return got["WIKI_PAGES_REPO"], got["WIKI_PAGES_BRANCH"]


class Main(html.parser.HTMLParser):
    """页面 <main> 里的字和图；跳转页要去的地址。"""
    def __init__(self): super().__init__(convert_charrefs=True); self.deep = self.skip = 0; self.text, self.img, self.jump = [], [], ""
    def handle_starttag(self, tag, attrs):
        if tag == "meta" and (dict(attrs).get("http-equiv") or "").lower() == "refresh": self.jump = (dict(attrs).get("content") or "").partition("url=")[2]
        self.skip += tag in ("script", "style"); self.deep += tag == "main"
        if tag == "img" and self.deep: self.img.append(dict(attrs).get("src") or "")
    def handle_endtag(self, tag): self.skip -= tag in ("script", "style"); self.deep -= tag == "main"
    def handle_data(self, data):
        if self.deep and not self.skip: self.text.append(data)


def parsed(text):
    p = Main(); p.feed(text); return p


def page(f):
    p = parsed(f.read_text(encoding="utf-8")); return re.sub(r"\s+", " ", "".join(p.text)).strip(), p.img, p.jump


def bare(markdown):
    """摘要是 Markdown，网页上的字没有记号。两边过同一遍：链接只留文字，强调、代码、标题、列表、引用的记号和空白都去掉。"""
    t = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", markdown); t = re.sub(r"(?m)^\s*(?:#{1,6}|>|[-*+]|\d+\.)\s+", "", t)
    return re.sub(r"[*_`~\s]+", "", t)


def overfull(body, summary):
    """只放摘要的那页（整页 HTML）带了别的就回原因：没有摘要、长出一截、带图。摘要是空的回空串。"""
    p = parsed(body); text, want = bare("".join(p.text)), bare(summary)
    if want[:40] not in text or len(text) > len(want) + 600 or p.img: return f"页面 {len(text)} 字，摘要 {len(want)} 字{'，带图' if p.img else ''}"
    return ""


def pages(site): return {f.parent.relative_to(site).as_posix(): f for f in site.rglob("index.html") if ".git" not in f.parts}


def compare(new, live, banned):
    """整站跟线上比：新增、消失、自动跳转、正文变了的页面；坏图、还从仓库取的图；stop 列的字（见 stop_words）有没有出现。"""
    a, b = pages(new), pages(live); got = {"new": [], "gone": sorted(b.keys() - a.keys()), "jumps": [], "changed": [], "lost": [], "remote": [], "traces": [], "images": 0}
    for name, f in sorted(a.items()):
        text, img, jump = page(f); got["images"] += len(img); raw = f.read_text(encoding="utf-8")
        if jump: got["jumps"].append(f"{name} → {jump}")
        elif name not in b: got["new"].append(name)
        elif page(b[name])[0] != text: got["changed"].append(name)
        got["lost"] += [f"{name}  {i}" for i in img if i.startswith("/") and not (new / urllib.parse.unquote(i.lstrip("/").split("?")[0])).is_file()]
        got["remote"] += [f"{name}  {i}" for i in img if re.search(r"github(?:usercontent)?\.com/ThreeFish-AI/(?:negentropy|maxwell)", i, re.I)]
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


def summaries():
    """只放摘要的几篇：网址 → 摘要。推完查线上时看它们有没有带上全文。"""
    site = json.loads((DATA / "wiki.json").read_text()); return {f"{site['pub']['slug']}/{d['path']}": d["summary"] for d in site.get("docs", []) if d.get("summary")}


def rehearse(a):
    mine = (a.source, a.branch) == (SOURCE, BRANCH)
    if mine and (gone := [f"{d}/" for d in SAME if not (HOME / d).is_dir()]): raise SystemExit(f"家目录里没有 {'、'.join(gone)}，先跑 python3 skills/internalization/scripts/repo.py pull 拿回来再演练")
    banned = stop_words(); root, feed = scratch()
    try:
        commit = fetch(root, a.source, a.branch, "/*", "!/apps/*", "/apps/wiki/", "!/corpus/"); src = root / "src"  # 语料库用家目录的，不检出
        if mine: same_as_home(root)
        n = wiki_library.build(DATA, HOME / "corpus", feed / "library"); shutil.copy(DATA / "removed-ok.txt", feed)
        install = "cd src/apps/wiki && pnpm install --frozen-lockfile --ignore-scripts"
        if boxed(root, "bash", "-c", f"{install} --offline --frozen-store --store-dir '{USER}/Library/pnpm/store'").returncode:  # 本机缓存不全，就下载到临时目录
            must(boxed(root, "bash", "-c", install, XDG_CACHE_HOME=root / "cache"), "装前端依赖")
        script = src / "apps/wiki/scripts/publish-wiki-pages.sh"; repo, line = target(script); pages_git = root / "pages.git"  # 线上版本只下一次，演练和比对都用它
        must(boxed(root, "git", "clone", "-q", "--bare", "--depth", "1", "--branch", line, repo, pages_git), "取线上版本")
        out = must(boxed(root, "bash", script, read=[feed], WIKI_PAGES_REPO=f"file://{pages_git}", WIKI_LIBRARY_DIR=feed / "library", WIKI_PAGES_DRY_RUN=1, WIKI_PAGES_REMOVED_OK=feed / "removed-ok.txt"), "演练")
        live = root / "live"
        must(boxed(root, "git", "--git-dir", pages_git, "worktree", "add", "-q", "--detach", live, line), "检出线上版本")
        # 站点先挪进 pending/：沙箱里的进程在那里建不了链接、增删不了文件。查过链接再抄一份，读和写都只对抄出来的
        shutil.rmtree(PENDING, ignore_errors=True); PENDING.mkdir(parents=True); site, content, moved = (PENDING / x for x in ("site", "content", "moved"))
        try:
            move_out(root, "src/.temp/wiki-pages-rehearsed", moved); no_links(moved)
            shutil.copytree(moved, site); shutil.rmtree(moved)  # 后台进程手里还开着的文件句柄改得到原件，改不到抄件
            if mine: images_as_home(site)
            got = compare(site, live, banned); move_out(root, "src/apps/wiki/content", content); no_links(content, "生成的内容")
            hits, unread = sweep(content, {*got["new"], *got["changed"]}, public_check.rules()); shutil.rmtree(content)
            only, built = summaries(), pages(site)  # 只放摘要的，推上去就公开了，推之前查
            over = [f"{n}  {why}" for n, s in only.items() if (why := overfull(built[n].read_text(encoding="utf-8"), s) if n in built else "站点里没有这一页")]
            stamp = digest(site)  # 放在算指纹之前，跟着一起推；同样的内容标记一样，换一张图就变
            try:
                with open(site / STAMP, "x") as f: f.write(stamp)
            except FileExistsError: raise SystemExit(f"站点里已经有 {STAMP}，停下：这个名字只给标记文件用")
        except BaseException:  # 别留一份没有 state.json 的半成品
            shutil.rmtree(PENDING, ignore_errors=True); raise
    finally:
        for d in (root, feed): drop(d)
    mark, size = digest(PENDING / "site", a.source, a.branch, commit), sum(f.stat().st_size for f in (PENDING / "site").rglob("*") if f.is_file()) / 1e6
    stop = {"找不到的图": got["lost"], "还从仓库取的图": got["remote"], "stop 列的字": got["traces"], "只放摘要的页不对": over}; blocked = [k for k, v in stop.items() if v]
    (PENDING / "state.json").write_text(json.dumps({"digest": mark, "commit": commit, "source": a.source, "branch": a.branch, "blocked": blocked, "new": got["new"], "summaries": only}, ensure_ascii=False, indent=1))
    came = f"来源 {a.source} 的 {a.branch}，提交 {commit[:9]}" + ("" if mine else "。不是默认来源，只能看，推不上去")
    lines = [f"# Wiki 演练 {mark}，{came}", "", f"语料库 {n} 篇。整站 {len(pages(PENDING / 'site'))} 页、{got['images']} 张图、{size:.0f} MB。", ""]
    for k, v in ({"新增的页面": got["new"], "消失的页面": got["gone"], "自动跳转的旧网址": got["jumps"], "正文变了的页面": got["changed"]} | stop | {"扫到的词，在这次新上线或改过的页面里": [h for x, h in hits if x == "新"], "扫到的词，线上本来就有的页面里": [h for x, h in hits if x == "旧"], "扫到的词，在页面以外的内容里": [h for x, h in hits if x == "外"], "没扫的": unread}).items():
        lines += [f"## {k} {len(v)}", "", *(f"- {x}" for x in v), ""]
    (PENDING / "report.md").write_text("\n".join(lines))
    print(f"演练好了，没有推送。指纹 {mark}\n{came}\n新增 {len(got['new'])}、消失 {len(got['gone'])}、自动跳转 {len(got['jumps'])}、正文变了 {len(got['changed'])}；扫到 {len(hits)} 处要逐条看\n" + (f"不能上线：{'、'.join(blocked)}\n" if blocked else "") + f"报告：{PENDING}/report.md")
    return bool(blocked)


def push(a):
    s = json.loads((PENDING / "state.json").read_text())
    if s["blocked"]: raise SystemExit(f"这一份不能上线：{'、'.join(s['blocked'])}")
    no_links(PENDING / "site")
    if not a.digest == s["digest"] == digest(PENDING / "site", s["source"], s["branch"], s["commit"]): raise SystemExit("指纹对不上：主人点头的不是现在这一份，重新演练")
    if not a.target and (s["source"], s["branch"]) != (SOURCE, BRANCH): raise SystemExit(f"这一份来自 {s['source']} 的 {s['branch']}，不是默认来源，不给令牌，没有推送")
    token = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip() if not a.target else ""
    root, feed = scratch()
    try:
        fetch(root, s["source"], s["branch"], "/apps/wiki/scripts/", at=s["commit"]); shutil.copy(DATA / "removed-ok.txt", feed)
        script = root / "src/apps/wiki/scripts/publish-wiki-pages.sh"; repo = target(script)[0]  # 脚本一跑就能改自己，仓库地址先读出来
        env = {"WIKI_PAGES_REPO": a.target} if a.target else {"WIKI_PAGES_TOKEN": token}
        print(must(boxed(root, "bash", script, read=[PENDING, feed], write=[a.target.removeprefix("file://")] if a.target else [], WIKI_PAGES_OUT_DIR=PENDING / "site", WIKI_PAGES_REMOVED_OK=feed / "removed-ok.txt", **env), "推送", token).strip().splitlines()[-1])
    finally:
        for d in (root, feed): drop(d)
    if a.target: return  # 只给测试用：什么都没上线，演练的那一份和点过头的清单留着
    record(s, repo)
    (DATA / "removed-ok.txt").write_text(""); shutil.rmtree(PENDING)  # 点过头的清单只管这一次
    print("过几分钟跑 publish_wiki.py live 查线上")


def record(s, repo):
    """推上去的这一份记进 data/wiki/last-push.json，live 照着查。站点仓库叫 <名字>.github.io，线上网址就是它。"""
    found = pages(PENDING / "site"); image = next((i for f in sorted(found.values()) for i in page(f)[1] if i.startswith("/")), "")
    got = {"digest": s["digest"], "commit": s["commit"], "stamp": (PENDING / "site" / STAMP).read_text(), "at": dt.datetime.now().astimezone().isoformat(timespec="seconds"), "site": f"https://{repo.removesuffix('.git').rsplit('/', 1)[-1]}/", "repo": repo,
           "image": image.lstrip("/"), "summaries": s.get("summaries", {}), "pages": {n: hashlib.sha256(f.read_bytes()).hexdigest() for n, f in sorted(found.items())}}
    (DATA / "last-push.json").write_text(json.dumps(got, ensure_ascii=False, indent=1))


def live(a):
    """先认标记文件：线上换成了推的这一份，才逐个网址查内容、首页标题、一张图和只放摘要的页。回 0 都对，1 有不对的、没连上或服务端出错，3 线上还没换成。"""
    try: s = json.loads((DATA / "last-push.json").read_text())
    except (OSError, ValueError): raise SystemExit("还没有推过：data/wiki/last-push.json 读不到")
    def get(path, again=True):
        """回 (内容, 状态码, 连不上的原因)，只有一样有。没拿到状态码的是连接问题，429 和 5xx 是服务端暂时出错，都重试一次。"""
        try: return web.get(s["site"] + path, timeout=20), "", ""
        except OSError as e:
            code = getattr(e, "code", None)
            if again and (not code or busy(code)): return get(path, False)
            return (b"", str(code), "") if code else (b"", "", str(e))
    busy = lambda code: int(code) == 429 or int(code) >= 500
    at = lambda n: "" if n == "." else urllib.parse.quote(f"{n}/")
    mark, code, lost = get(STAMP)
    if lost: print(f"没连上 {s['site']}（{lost}）。这不说明发坏了，多半是本机网络，过一会儿再跑"); return 1
    if code and code != "404": print(f"取不到标记文件（{code}）：{s['site']}{STAMP}\n{'服务端暂时出错，过一会儿再跑' if busy(code) else '看站点仓库的 Pages 设置'}。进度看 {s['repo'].removesuffix('.git')}/actions"); return 1
    # 标记对不上或没有，就是 GitHub 还没换上；这时的 404 和旧内容都不算坏
    if code or mark.decode("utf-8", "replace") != s["stamp"]:
        print(f"线上还没换成推的这一份（{f'标记文件 {code}' if code else '标记还是别的'}）：{s['site']}\nGitHub 推完要过几分钟才换上，这不算坏了，过一会儿再跑。进度看 {s['repo'].removesuffix('.git')}/actions；一直这样就查之后是不是又推过别的"); return 3
    with concurrent.futures.ThreadPoolExecutor(16) as ex: got = dict(zip(s["pages"], ex.map(lambda n: get(at(n)), s["pages"])))
    bad = [f"打不开（{code}）：{s['site']}{at(n)}" for n, (_, code, _) in got.items() if code and not busy(code)]
    down = [f"{s['site']}{at(n)}（{why}）" for n, (_, _, why) in got.items() if why]
    sick = [f"{s['site']}{at(n)}（{code}）" for n, (_, code, _) in got.items() if code and busy(code)]
    stale = any(code == "404" for _, code, _ in got.values())  # 缓存里的旧页或 404
    differ = [f"内容跟推的不一样：{s['site']}{at(n)}" for n, (body, code, why) in got.items() if not code and not why and hashlib.sha256(body).hexdigest() != s["pages"][n]]
    bad += differ; stale = stale or bool(differ)
    title = ""
    if "." in got and not any(got["."][1:]):
        title = html.unescape(m[1]).strip() if (m := re.search(r"<title[^>]*>([^<]*)</title>", got["."][0].decode("utf-8", "replace"))) else ""
        if not title.startswith(TITLE): bad.append(f"首页标题是「{title}」，应该是「{TITLE}」")
    if s["image"]:
        body, code, why = get(s["image"])
        if why: down.append(f"{s['site']}{s['image']}（{why}）")
        elif code and busy(code): sick.append(f"{s['site']}{s['image']}（{code}）")
        elif code or not picture(body): bad.append(f"图打不开（{code or '不是图片'}）：{s['site']}{s['image']}")
    for name, summary in s["summaries"].items():
        if name not in got: bad.append(f"只放摘要的那页推的时候就没有：{s['site']}{at(name)}"); continue
        body, code, why = got[name]
        if not code and not why and (over := overfull(body.decode("utf-8", "replace"), summary)): bad.append(f"不是只有摘要（{over}）：{s['site']}{at(name)}")
    said = [f"线上有 {len(bad)} 处不对（指纹 {s['digest']}）：", *(f"- {x}" for x in bad)] if bad else []
    if down: said += [f"没连上 {len(down)} 个（重试过一次还不行，多半是网络，过一会儿再跑，不算发坏了）：", *(f"- {x}" for x in down)]
    if sick: said += [f"服务端暂时出错 {len(sick)} 个（重试过一次还不行，过一会儿再跑，不算发坏了）：", *(f"- {x}" for x in sick)]
    if stale and dt.datetime.now().astimezone() - dt.datetime.fromisoformat(s["at"]) < dt.timedelta(minutes=15): said.append("刚推完不到 15 分钟，个别页面旧的或 404 可能是缓存还没过期，过 10 分钟再跑")
    if said: print("\n".join(said)); return 1
    print(f"线上查好了，是指纹 {s['digest']}（提交 {s['commit'][:9]}）那一份：{len(got)} 页都打得开、内容一致，首页标题是「{title}」，抽查的图打得开，只放摘要的 {len(s['summaries'])} 页没带全文\n{s['site']}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest="cmd", required=True)
    q = s.add_parser("rehearse"); q.add_argument("--source", default=SOURCE); q.add_argument("--branch", default=BRANCH)
    q = s.add_parser("push"); q.add_argument("--digest", required=True); q.add_argument("--target", help="只给测试用：推到本地裸仓库，写 file:///路径")
    s.add_parser("live")
    a = p.parse_args(); signal.signal(signal.SIGTERM, lambda *_: sys.exit("被停掉了，没有推送"))  # 走到 finally，把临时目录删掉
    sys.exit({"rehearse": rehearse, "push": push, "live": live}[a.cmd](a) or 0)
