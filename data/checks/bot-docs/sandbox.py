"""在沙箱里建站、把建好的页面读成文字和图。从发布脚本抄来一份定住：活在跑的时候，那边改了也不影响这里的判定。"""
import html.parser, json, os, pathlib, re, signal, subprocess
USER = pathlib.Path.home()
READ = [USER / p for p in (".nvm", ".local/bin", ".local/share/uv", "Library/pnpm", "Library/Caches/pnpm", ".cache/node/corepack")]
NODE = max((USER / ".nvm/versions/node").glob("v24.*/bin"), key=lambda p: [int(x) for x in re.findall(r"\d+", p.parent.name)], default=USER / ".local/bin")
LOCKS = pathlib.Path(f"/private/tmp/pnpm-store-operation-locks-{os.getuid()}")
PATH = f"{NODE}:{USER}/.local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
LOCAL = ' (remote ip "localhost:*")'  # 导出器的测试要连自己在本机起的服务，只给它放开
SHUT = f"""(deny lsopen)(deny appleevent-send)(deny job-creation)(deny user-preference-read)(deny user-preference-write)
(deny mach-lookup (global-name-prefix "com.apple.pasteboard") (global-name-prefix "com.apple.windowserver"))
(deny network-outbound (remote unix-socket){LOCAL})(allow network-outbound (literal "/private/var/run/mDNSResponder"))
(deny file-read-data (subpath "/Users") (subpath "/Volumes") (subpath "/private/tmp") (subpath "/private/var/tmp") (subpath "/private/var/folders") (subpath "/opt/homebrew/var") (subpath "/usr/local/var"))"""


def boxed(root, *cmd, read=(), write=(), loose=False, **env):
    q = lambda ps: " ".join(f'(subpath {json.dumps(str(p))})' for p in ps); root = root.resolve(); shut = SHUT.replace(LOCAL, "") if loose else SHUT
    if loose: tmp = pathlib.Path(subprocess.run(["getconf", "DARWIN_USER_TEMP_DIR"], capture_output=True, text=True, check=True).stdout.strip()).resolve(); read, write = [*read, tmp], [*write, tmp]
    profile = f'(version 1)(allow default){shut}(allow network-outbound {q([root])})(deny file-write*)(allow file-write* {q([root, "/dev/null", "/dev/fd", LOCKS, *write])})(deny file-read-data {q([USER])})(allow file-read-data {q([root, LOCKS, *READ, *read])})'
    e = {"HOME": root / "home", "TMPDIR": root / "tmp", "PATH": PATH, "LANG": "en_US.UTF-8", "CI": "1", "GIT_TERMINAL_PROMPT": "0", "NEXT_TELEMETRY_DISABLED": "1", "XDG_CACHE_HOME": USER / "Library/Caches", "UV_CACHE_DIR": root / "uv", "COREPACK_HOME": USER / ".cache/node/corepack", **env}
    for d in ("home", "tmp"): (root / d).mkdir(exist_ok=True)
    cmd = ["/usr/bin/sandbox-exec", "-p", profile, *map(str, cmd)]
    p = subprocess.Popen(cmd, env={k: str(v) for k, v in e.items()}, cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", stdin=subprocess.DEVNULL, start_new_session=True)
    try: out = p.communicate()[0]
    except BaseException: os.killpg(p.pid, signal.SIGKILL); raise  # 中途被停，连它带出来的子进程一起停
    return subprocess.CompletedProcess(cmd, p.returncode, out)


class Main(html.parser.HTMLParser):
    """页面 <main> 里的字、图和链接，整页的 id，还有跳转。"""
    def __init__(self): super().__init__(convert_charrefs=True); self.deep = self.skip = 0; self.text, self.img, self.a, self.ids, self.to, self.canon, self.all_a = [], [], [], set(), None, None, []
    def handle_starttag(self, tag, attrs):
        d = dict(attrs); self.skip += tag in ("script", "style"); self.deep += tag == "main"
        if d.get("id"): self.ids.add(d["id"])
        if tag == "img" and self.deep: self.img.append(d.get("src") or "")
        if tag == "a": self.all_a.append(d.get("href") or ""); self.deep and self.a.append(d.get("href") or "")
        if tag == "meta" and (d.get("http-equiv") or "").lower() == "refresh": m = re.search(r"(?i)url\s*=\s*['\"]?([^'\"]+)", d.get("content") or ""); self.to = m and m[1].strip()
        if tag == "link" and d.get("rel") == "canonical": self.canon = d.get("href")
    def handle_endtag(self, tag): self.skip -= tag in ("script", "style"); self.deep -= tag == "main"
    def handle_data(self, data):
        if self.deep and not self.skip: self.text.append(data)


def page(f): p = Main(); p.feed(f.read_text(encoding="utf-8")); p.words = re.sub(r"\s+", " ", "".join(p.text)).strip(); return p
def pages(site): return {f.parent.relative_to(site).as_posix(): f for f in site.rglob("index.html") if ".git" not in f.parts}
