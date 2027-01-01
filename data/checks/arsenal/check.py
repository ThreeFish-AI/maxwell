#!/usr/bin/env python3
"""验「四个技能搬进 maxwell」：清单 1 到 10 逐条跑，约定在 data/drafts/arsenal/design.md。只用标准库。

在被验工作区的根目录下：python3 -B /Users/cm.huang/.orca/bots/attention/data/checks/arsenal/check.py
  --full           连 vibe-video 整套（66 份、1,694 条，老仓库里 4 个进程要 8 分钟）一起跑；清单 8 里也是真的跑、真的弄坏
  --only 2,3       只跑这几条。没点到的不跑、不算过，末尾会写明
  --skills vibe-tts  只验这几个技能。给自测用：四个没验全，末尾会写明，退出码一律不是 0（除非再加 --partial-ok）
  --keep           临时目录留着不删，最后打出路径

每条一行「过 N …」或「没过 N …：差在哪、怎么复现」，下面缩进的是要人看的明细。有没过的退出码 1。
验的是提交了的内容（HEAD）。老仓库的本机克隆只读，家目录、~/.claude、~/.agents、~/.gemini 一个字都不写：要写的都在临时目录里。
同一时间最多 4 个进程，机器忙时可以用环境变量 ARSENAL_SLOTS 调小。老仓库里每份 vibe-video 测试有几条，记在旁边的 baseline.json（--baseline 重做）。
"""
import argparse, ast, collections, contextlib, difflib, functools, json, os, pathlib, re, shutil, subprocess, sys, tempfile, threading, time, traceback, unicodedata, urllib.parse
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve()
BASE = "8c304de4fa71784e76f992312ae61729126074b8"  # 分支从这里切出来：它有的提交都算 maxwell 自己的
OLD = pathlib.Path(os.environ.get("ARSENAL_OLD") or "/Users/cm.huang/Documents/projects/aurelius")
PINS = {"vibe-video": "527a931", "vibe-tts": "321d1e2", "guided-learn": "94f4c30", "vibe-stock": "8c68e33"}
SIX = {"action", "contemplation", "daily-brief", "influence", "internalization", "perception"}
FIVE = {"commit", "pr-feature", "preening-substrate", "review-once", "rsi"}
AT = "skills/arsenal"
D, G = "docs/diagrams", "assets/architecture"
both = lambda d, *names: [f"{d}/{n}-{x}.png" for n in names for x in ("dark", "light")]
nest = lambda names, *tones: [f"{D}/{n}/{n}-{x}.png" for n in names for x in tones]
KEEP = {  # 约定文末那 17 张图，加 10 份图页
    "vibe-video": ["assets/quickstart/hello-video.gif", *nest(["anatomy--workflow", "modeling-experience--loop", "pipeline-layers", "prose-refinement--passes"], "dark", "light"),
                   *nest(["indextts--reference-audio", "indextts--synthesis-flow", "voice-cloning--architecture"], "dark"),
                   *(f"{D}/{n}/{n}.html" for n in ("anatomy--workflow", "indextts--reference-audio", "indextts--synthesis-flow", "modeling-experience--loop", "pipeline-layers", "prose-refinement--passes", "voice-cloning--architecture"))],
    "guided-learn": [*both(G, "dual-agent-adversarial-protocol", "six-phase-autonomous-pipeline"), f"{G}/rsi-self-improvement-hook-dark.png",
                     *(f"{G}/{n}.html" for n in ("dual-agent-adversarial-protocol", "rsi-self-improvement-hook", "six-phase-autonomous-pipeline"))],
    "vibe-tts": [], "vibe-stock": []}
MEDIA = re.compile(r"(?i)\.(png|jpe?g|gif|webp|avif|heic|bmp|tiff?|ico|icns|mp[34]|m4[av]|wav|webm|mov|avi|mkv|flac|ogg|oga|opus|aac|wma|wmv|aiff?)$")
PAGE = re.compile(r"(?i)(^|/)(docs/diagrams|docs/assets|docs/prototypes|assets/architecture)/.*\.html?$")
HEADS = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"GIF87a", b"GIF89a", b"OggS", b"fLaC", b"ID3")
# 受搬家影响的几份：找仓库根目录、找 vibe-tts、站内链接、骨架。别的放 --full
MOVED = ["knowledge_map", "paths", "docs_paths", "skill_spec", "diagram_receipts", "changelog_order", "init_workspace", "wrapper_resolver", "vibe_tts_delegation", "engine_guard", "tts_resolve", "skeleton", "hf_skeleton", "subproject_hygiene"]
SLOW = {"tests/test_approvals.py", "tests/test_check_series.py", "tests/test_check_script.py"}  # 老仓库里一份就几分钟，拆到用例
WHOLE_SKIP = {"tests/test_record_archify_all.py", "tests/test_record_archify_session.py"}  # 没装 playwright 时整份跳过，老仓库也这样
STOCK = [f"scripts/{n}.py" for n in ("adjudicate", "diagnose", "postmortem", "lens", "addon", "outlook", "agent_postmortem")] + ["batch/monitor/rules.py", "batch/monitor/watch.py"]
VV_WITH, TTS_WITH = ("pytest", "numpy", "pillow", "mutagen", "soundfile"), ("pytest", "numpy", "mutagen", "soundfile", "fastapi", "httpx", "pydantic", "uvicorn")
LIMIT_SNAP, SMALLER = 3_500_000, 5  # 四个技能放进家里前后各留一份，多出来的不超过 3.5 MB；装一个技能取下来的要小于整个仓库的五分之一

ROOT = TMP = HEAD = None
OPT = argparse.Namespace(full=False)
SKILLS = list(PINS)


class No(Exception):
    """这一条没过，带着原因。"""


# ---------- 底下的工具 ----------

class Slots:
    """同一时间最多 4 个进程；一次要几个名额就一起拿，先来的先拿。"""
    def __init__(self, n): self.most = self.free = n; self.cv, self.line = threading.Condition(), collections.deque()
    @contextlib.contextmanager
    def take(self, n):
        me, n = object(), min(n, self.most)
        with self.cv:
            self.line.append(me)
            self.cv.wait_for(lambda: self.line[0] is me and self.free >= n); self.line.popleft(); self.free -= n; self.cv.notify_all()
        try: yield
        finally:
            with self.cv: self.free += n; self.cv.notify_all()


SLOTS = Slots(int(os.environ.get("ARSENAL_SLOTS") or 4))


def sh(*cmd, cwd=None, env=None, timeout=300, slots=1, feed=None):
    """跑一条命令，回 (退出码, 合在一起的输出, 用了几秒)。起不来、到点了也回，不抛。"""
    with SLOTS.take(slots):
        t = time.time()
        try: r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, capture_output=True, text=True, errors="replace", timeout=timeout, input=feed, **({} if feed is not None else {"stdin": subprocess.DEVNULL}))
        except subprocess.TimeoutExpired as e: return 124, f"{(e.stdout or b'').decode(errors='replace') if isinstance(e.stdout, bytes) else e.stdout or ''}\n跑了 {timeout} 秒还没完，掐了", timeout
        except OSError as e: return 127, str(e), 0
        return r.returncode, (r.stdout + ("\n" + r.stderr if r.stderr.strip() else "")).strip(), time.time() - t


def git(at, *args, raw=False, feed=None, ok=(0,), env=None):
    r = subprocess.run(["git", "-C", str(at), "-c", "core.quotePath=false", *args], capture_output=True, input=feed, env={**os.environ, "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_REPLACE_OBJECTS": "1", "GIT_TERMINAL_PROMPT": "0", **(env or {})})
    if r.returncode not in ok: raise No(f"git {' '.join(args[:3])} 没跑成（{at}）：{r.stderr.decode(errors='replace').strip()[-300:]}")
    return r.stdout if raw else r.stdout.decode(errors="replace")


@functools.lru_cache(None)
def tree(at, rev, under=""):
    """{路径: (模式, blob 号)}。under 是要去掉的前缀目录。"""
    rows = git(at, "ls-tree", "-r", "-z", "--full-tree", rev, *(["--", under + "/"] if under else [])).split("\0")
    return {n[len(under) + 1 if under else 0:]: (m.split()[0], m.split()[2]) for m, n in (r.split("\t", 1) for r in rows if r)}


HELD = {}  # blob 号 → 内容。一份份起进程取太慢，要看很多份的先用 fetch() 一次取齐


def fetch(at, ids):
    ids = [i for i in dict.fromkeys(ids) if i not in HELD]
    out, i = git(at, "cat-file", "--batch", raw=True, feed="".join(f"{x}\n" for x in ids).encode()) if ids else b"", 0
    while i < len(out): end = out.index(b"\n", i); sha, _, size = out[i:end].split(); HELD[sha.decode()] = out[end + 1:end + 1 + int(size)]; i = end + int(size) + 2


def body(at, sha):
    if sha not in HELD: fetch(at, [sha])
    return HELD[sha]


def new_tree(name): return tree(ROOT, HEAD, f"{AT}/{name}")


def moved():
    """还没搬的技能名。空的就是都在。"""
    return [n for n in SKILLS if "SKILL.md" not in new_tree(n)]


def need_all():
    if gone := moved(): raise No(f"还没搬：{AT}/ 下没有 {'、'.join(gone)}（的 SKILL.md）")


def few(xs, n=8): xs = list(xs); return "、".join(map(str, xs[:n])) + (f" 等 {len(xs)} 个" if len(xs) > n else "")


def left_out(name, path):
    """约定里写明不带的：没被正文引用的图和图页。"""
    return bool(MEDIA.search(path) or PAGE.search(path)) and path not in KEEP[name]


def export(dst, *paths):
    """把 HEAD 里的这些路径导出到 dst，没有 .git。"""
    dst.mkdir(parents=True, exist_ok=True)
    have = {n.split("/")[0] for n in tree(ROOT, HEAD)}
    want = [p for p in paths if p.split("/")[0].lstrip(":!") in have or p.startswith(":!")]
    a = subprocess.Popen(["git", "-C", str(ROOT), "archive", "--format=tar", HEAD, "--", *want], stdout=subprocess.PIPE)
    b = subprocess.run(["tar", "-x", "-C", str(dst)], stdin=a.stdout, capture_output=True); a.stdout.close()
    if a.wait() or b.returncode: raise No("git archive 导不出来")
    return dst


def bare_env(home, **more):
    """给被验的东西用的环境：主目录换成临时的，令牌一类的一个不带。uv 的缓存和 Python 用本机现成的，不然每次重下。"""
    keep = {k: os.environ[k] for k in ("PATH", "LANG", "LC_ALL", "USER", "LOGNAME", "SHELL", "TERM") if k in os.environ}
    tmp = TMP / "tmp"; tmp.mkdir(exist_ok=True)
    return {"LANG": "en_US.UTF-8", **keep, "HOME": str(home), "TMPDIR": str(tmp), "PYTHONDONTWRITEBYTECODE": "1", "UV_NO_PROGRESS": "1", **uv_dirs(), **{k: str(v) for k, v in more.items()}}


# 除了要让 uv 取依赖的，一律连不出去：地址没换成本机的，马上报错，不会悄悄去连真的 GitHub
OFFLINE = {k: "http://127.0.0.1:9" for k in ("http_proxy", "https_proxy", "HTTPS_PROXY", "ALL_PROXY")} | {"GIT_SSH_COMMAND": "false", "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_NOSYSTEM": "1"}


@functools.lru_cache(None)
def uv_dirs():
    said = lambda *a: subprocess.run(["uv", *a], capture_output=True, text=True).stdout.strip()
    return {k: v for k, v in (("UV_CACHE_DIR", said("cache", "dir")), ("UV_PYTHON_INSTALL_DIR", said("python", "dir"))) if v}


def uv(*cmd, deps=()): return ["uv", "run", "--no-project", *(x for d in deps for x in ("--with", d)), *cmd]


def household(at, names=None):
    """一个临时的真实主目录：~/.claude/skills/ 下四条链接指到 at 里的法器。"""
    user = at.parent / (at.name + "-user"); (user / ".claude/skills").mkdir(parents=True, exist_ok=True)
    for n in names or SKILLS: (user / ".claude/skills" / n).symlink_to(at / AT / n)
    return user


def inner(what, *args, timeout=300, env=None, slots=1):
    """被验的函数放到子进程里调：崩了、sys.exit 了都只算那一条没过。回它最后一行打出来的 JSON。"""
    code, out, took = sh(sys.executable, "-I", "-B", HERE, "--inner", what, *args, timeout=timeout, env=env, slots=slots)
    line = next((x for x in reversed(out.splitlines()) if x.startswith("RESULT ")), "")
    if not line: raise No(f"被验的程序中途停了（退出码 {code}）：{out.strip()[-500:]}")
    return json.loads(line[7:]), took


def front(text):
    """SKILL.md 开头的 name 和 description，连折行的一起，原样。"""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---": return {}
    got, key = {}, None
    for line in lines[1:]:
        if line.strip() == "---": break
        if m := re.match(r"([A-Za-z_-]+):", line): key = m[1]; got[key] = line
        elif key: got[key] += "\n" + line
    return got


# ---------- 清单 1：文件 ----------

def c1():
    need_all(); bad, note = [], []
    for name in SKILLS:
        old, new = tree(OLD / name, PINS[name]), new_tree(name)
        lost = [f for f in old if f not in new and not left_out(name, f) and not (name == "vibe-stock" and f == "AGENTS.md")]
        if lost: bad.append(f"{name} 少了 {few(lost)}")
        if name == "vibe-stock" and "AGENTS.md" in old and "AGENTS.md" not in new:  # 约定里要它挪进别的文件
            was = [x.strip() for x in body(OLD / name, old["AGENTS.md"][1]).decode().splitlines() if len(x.strip()) > 8]
            now = {x.strip() for f, (_, i) in new.items() if f.endswith(".md") and old.get(f, ("", ""))[1] != i for x in body(ROOT, i).decode(errors="replace").splitlines()}
            gone = [x for x in was if x not in now and not difflib.get_close_matches(x, now, 1, 0.6)]
            if len(gone) > len(was) * 0.3: bad.append(f"vibe-stock 的 AGENTS.md 没了，内容也没挪进别的文件：{len(was)} 行里 {len(gone)} 行哪儿都找不到")
            elif gone: note.append(f"vibe-stock 的 AGENTS.md 挪走了，这 {len(gone)} 行没找到：" + " / ".join(x[:40] for x in gone[:6]))
            else: note.append("vibe-stock 的 AGENTS.md 挪走了，内容逐行都找得到")
        extra = [f for f in new if f not in old]
        if pics := [f for f in new if left_out(name, f)]: bad.append(f"{name} 多带了约定里不带的 {few(pics)}")
        changed = [f + ("（只改了权限）" if old[f][1] == new[f][1] else "") for f in old if f in new and old[f] != new[f]]
        if changed: note.append(f"{name} 改过 {len(changed)} 份：{'、'.join(changed)}")
        if extra: note.append(f"{name} 新加 {len(extra)} 份：{'、'.join(extra)}")
        a, b = (front(body(at, t["SKILL.md"][1]).decode()) for at, t in ((OLD / name, old), (ROOT, new)))
        for k in ("name", "description"):
            if a.get(k) != b.get(k): bad.append(f"{name} 的 SKILL.md 里 {k} 改了，约定是一个字不改")
        note.append(f"{name}：老的 {len(old)} 份，{sum(old[f] == new.get(f) for f in old)} 份一个字节不差，不带的图和页 {sum(left_out(name, f) for f in old)} 份")
    if bad: raise No("；".join(bad) + "。复现：git ls-tree -r HEAD skills/arsenal/<名字>/ 跟老仓库那一版逐个比", note)
    return "四个技能的文件都在", note


# ---------- 清单 2、3：历史 ----------

SEP = "\x01"
def commits(at, *revs):
    """{提交号: 作者、日期、说明、碰过的文件}，从老到新。文件是 {路径: 新的 blob 号，删掉的是 0…}；合并提交只算跟每个父提交都不一样的。"""
    got = {}
    for rec in git(at, "log", "--topo-order", "--reverse", f"--format={SEP}%H%x00%P%x00%an%x00%ae%x00%aI%x00%cI%x00%B%x02", "--raw", "-c", "--root", "--no-renames", "--no-abbrev", *revs).split(SEP)[1:]:
        head, _, rest = rec.partition("\x02"); h, ps, an, ae, ad, cd, msg = head.split("\0")
        files = {}
        for line in rest.splitlines():
            if line.startswith(":"): meta, path = line.split("\t", 1); n = len(meta) - len(meta.lstrip(":")); files[path] = meta.lstrip(":").split()[2 * n + 1]
        got[h] = types(h=h, parents=ps.split(), who=f"{an} <{ae}>", date=ad, commit_date=cd, msg=msg.strip(), title=(msg.strip().splitlines() or [""])[0], files=files)
    return got


def types(**k): return argparse.Namespace(**k)


def plain(text):
    """比说明用：编号前面写成哪个仓库、写没写成 No.7，@ 去没去掉，提交号换没换成新的，都看成一样。"""
    text = re.sub(r"(?:\b[A-Za-z][\w./-]*\s+)*(?:\b[A-Za-z][\w./-]*)?#(\d+)", r"#\1", re.sub(r"\bNo\.\s?(\d+)", r"#\1", text))
    text = re.sub(r"(?<![A-Za-z0-9_])@(?=[A-Za-z])", "", text)
    return re.sub(r"\s+", "", re.sub(r"\b[0-9a-f]{7,40}\b", "<提交号>", text))


@functools.lru_cache(None)
def brought():
    """带进来的历史：{技能: (合并提交, 那一头的提交号, {提交号: 提交})}。跟 maxwell 没有共同祖先的那几支才算。"""
    rows = [r.split() for r in git(ROOT, "rev-list", "--topo-order", "--reverse", "--parents", HEAD, f"^{BASE}").splitlines()]
    mine = {}  # 提交号 → 是不是接在 maxwell 自己的历史上
    for h, *ps in rows: mine[h] = any(mine.get(p, True) for p in ps)
    got = {}
    for h, *ps in rows:
        for p in ps if mine[h] else []:
            if mine.get(p, True): continue
            tops = collections.Counter("/".join(n.split("/")[:3]) for n in tree(ROOT, p))
            name = next((n for n in PINS if tops.get(f"{AT}/{n}")), "")
            got.setdefault(name or f"认不出（{few(tops, 3)}）", []).append((h, p, {f"{x}" for x in tops if x != f"{AT}/{name}"}))
    return got


@functools.lru_cache(None)
def pair(name):
    """老仓库的提交和带过来的逐笔对上。回 (老的, 新的, {老: 新}, 少了的, 说明对不上的)。"""
    had = brought().get(name) or []
    if len(had) != 1: raise No(f"{name} 的历史{'没带进来：没有一笔合并提交接着它' if not had else f'分了 {len(had)} 笔合并进来，约定是一笔'}")
    old, new = commits(OLD / name, PINS[name]), commits(ROOT, had[0][1])
    pre = f"{AT}/{name}/"; keyed, by_date = collections.defaultdict(list), collections.defaultdict(list)
    for c in new.values(): c.files = {f[len(pre):] if f.startswith(pre) else "/" + f: i for f, i in c.files.items()}
    for c in new.values(): keyed[c.who, c.date, plain(c.title)].append(c); by_date[c.date].append(c)
    pairs, lost, used = {}, [], set()
    for c in old.values():
        c.kept = {f for f in c.files if not gone_by_rule(name, f)}
        same = [x for x in keyed[c.who, c.date, plain(c.title)] if x.h not in used]
        if same: best = max(same, key=lambda x: len(c.kept & x.files.keys()) - len(c.kept ^ x.files.keys())); pairs[c.h] = best.h; used.add(best.h)
        else: lost.append(c)
    odd = []  # 日期对得上、作者或标题对不上的，不算少了，算改坏了
    for c in list(lost):
        near = [x for x in by_date[c.date] if x.h not in used]
        if near: used.add(near[0].h); pairs[c.h] = near[0].h; lost.remove(c); odd.append((c, near[0]))
    return old, new, pairs, lost, odd


def gone_by_rule(name, path):
    """历史里约定不带的：图、音视频、图页，和 vibe-stock 嵌了图的那几张 svg。"""
    return bool(MEDIA.search(path) or PAGE.search(path) or name == "vibe-stock" and path.startswith("docs/diagrams/") and path.endswith(".svg"))


def short(c): return f"{c.h[:9]}「{c.title[:46]}」"


def c2():
    need_all(); bad, note = [], []
    if odd := [k for k in brought() if k not in PINS]: bad.append(f"多合了一支不认识的历史：{few(odd)}")
    for name in SKILLS:
        try: old, new, pairs, lost, odd = pair(name)
        except No as e: bad.append(str(e)); continue
        merge, tip, more = brought()[name][0]
        if more: bad.append(f"{name} 带进来的那一支里还有别处的文件：{few(sorted(more))}")
        must = [c for c in lost if c.kept]
        if must: bad.append(f"{name} 少了 {len(must)} 笔：{'、'.join(map(short, must[:4]))}（老仓库的提交号）")
        for c, x in odd[:3]: bad.append(f"{name} {c.h[:9]} 的{'作者' if c.who != x.who else '标题'}对不上：老的「{c.who if c.who != x.who else c.title[:60]}」，带过来的「{x.who if c.who != x.who else x.title[:60]}」")
        dates = [c for h, n in pairs.items() if (c := old[h]).commit_date != new[n].commit_date]
        if dates: bad.append(f"{name} 有 {len(dates)} 笔的提交日期变了：{few(map(short, dates), 2)}")
        text = [c for h, n in pairs.items() if (c := old[h]) and plain(c.msg) != plain(new[n].msg) and plain(c.title) == plain(new[n].title)]
        if text: bad.append(f"{name} 有 {len(text)} 笔的说明正文被改了（编号和 @ 之外）：{few(map(short, text), 2)}")
        short_ = [(c, f) for h, n in pairs.items() for c in [old[h]] for f in sorted(c.kept - new[n].files.keys())]
        if short_: bad.append(f"{name} 有 {len(short_)} 处老提交碰过的文件，带过来的那一笔里没有：{'、'.join(f'{f}@{c.h[:9]}' for c, f in short_[:3])}")
        other = [(c, f) for h, n in pairs.items() for c in [old[h]] for f in c.kept & new[n].files.keys() if c.files[f] != new[n].files[f]]
        if other: note.append(f"{name} 历史里有 {len(other)} 份内容跟老仓库不一样：{'、'.join(f'{f}@{c.h[:9]}' for c, f in other[:5])}")
        media = sorted({f for c in new.values() for f, i in c.files.items() if set(i) != {"0"} and (gone_by_rule(name, f) or MEDIA.search(f))})
        if media: bad.append(f"{name} 带进来的历史里有不该带的 {few(media, 4)}")
        if hidden := pictures(new): bad.append(f"{name} 带进来的历史里有扩展名不是图、内容是图的 {few(hidden, 4)}")
        blind = follow(name, old, new, pairs)
        if blind: bad.append(f"{name} 有 {len(blind)} 份文字文件，对它跑 git log 看不全老提交：{'、'.join(f'{f} 少 {n} 笔' for f, n in blind[:3])}")
        rest = [c for c in lost if not c.kept]
        note.append(f"{name}：老的 {len(old)} 笔，对上 {len(pairs)} 笔" + (f"，没带的 {len(rest)} 笔只碰过图或什么都没碰：{few((c.h[:9] for c in rest), 12)}" if rest else "") + f"，合并提交 {merge[:9]}")
        if spare := [c for c in new.values() if c.h not in pairs.values()]: note.append(f"{name} 那一支里有 {len(spare)} 笔老仓库没有的：{few(map(short, spare), 3)}")
    if bad: raise No("；".join(bad) + "。复现：git log --format='%h %an %aI %s' <合并提交>^2 跟老仓库那一版的 git log 比", note)
    return "四个技能的老提交逐笔对得上，带进来的历史里没有图、音视频和图页", note


def pictures(new):
    """扩展名看不出、内容是图或音视频的，和嵌了图的 svg。逐份读内容。"""
    want = {i: f for c in new.values() for f, i in c.files.items() if set(i) != {"0"} and not MEDIA.search(f)}
    out, at, got = git(ROOT, "cat-file", "--batch", raw=True, feed="".join(f"{i}\n" for i in want).encode()), 0, []
    while at < len(out):
        end = out.index(b"\n", at); head = out[at:end].split(); at = end + 1
        if len(head) != 3: continue
        raw = out[at:at + int(head[2])]; at += int(head[2]) + 1; f = want.get(head[0].decode(), "?")
        if raw.startswith(HEADS) or raw[4:8] == b"ftyp" or raw[:4] == b"RIFF" and raw[8:12] in (b"WEBP", b"WAVE", b"AVI ") or f.endswith(".svg") and b"data:" b"image/" in raw: got.append(f)
    return sorted(set(got))


def follow(name, old, new, pairs):
    """真的对新位置跑 git log：老仓库里碰过每份文字文件的每一笔，都要列得出。回 [(文件, 少几笔)]。
    整个目录跑一次、按文件拆开比，再看合并那一笔里文件都在：不在的话，单独对它跑 git log 走不进老历史。两边的提交图一样，单跑每份的结果就一样；
    不一样的（或者 --full）老老实实一份一份跑。"""
    now = new_tree(name); files = [f for f in tree(OLD / name, PINS[name]) if f in now and not MEDIA.search(f) and not PAGE.search(f)]
    merge, tip, _ = brought()[name][0]; there, was, lost = tree(ROOT, merge, f"{AT}/{name}"), tree(ROOT, tip, f"{AT}/{name}"), collections.Counter()
    def log(at, rev, pre):
        got = collections.defaultdict(set)
        for rec in git(at, "log", f"--format={SEP}%H", "--name-only", "--no-renames", rev, "--", *([pre] if pre else [])).split(SEP)[1:]:
            h, *names = rec.split("\n")
            for f in filter(None, names): got[f[len(pre):]].add(h)
        return got
    a, b = log(OLD / name, PINS[name], ""), log(ROOT, HEAD, f"{AT}/{name}/")
    for f in files:
        if n := len({pairs[h] for h in a[f] if h in pairs} - b[f]): lost[f] = n
        elif f in was and f not in there: lost[f] = len(a[f])
    same = all([pairs.get(p) for p in c.parents] == new[pairs[c.h]].parents for c in old.values() if c.h in pairs)
    if lost or same and not OPT.full: return sorted(lost.items())
    one_log = lambda at, rev, f: set(git(at, "log", "--format=%H", rev, "--", f).split())
    one = lambda f: (f, len({pairs[h] for h in one_log(OLD / name, PINS[name], f) if h in pairs} - one_log(ROOT, HEAD, f"{AT}/{name}/{f}")))
    with SLOTS.take(2), ThreadPoolExecutor(2) as ex: return [(f, n) for f, n in ex.map(one, files) if n]


BARE = re.compile(r"(?<![A-Za-z0-9_])(?:#\d+|GH-\d+)(?![A-Za-z0-9_])")  # 左边是汉字、括号、斜杠的，GitHub 照样连
NAMED = re.compile(r"(?<![A-Za-z0-9_])@[A-Za-z0-9][A-Za-z0-9-]*")
OWNED = re.compile(rf"(?<![#\w.-])[A-Za-z][\w-]*/(?:{'|'.join(PINS)}|maxwell)#\d+")  # 带账号名的会在老仓库的 PR 下面刷出引用
NUMBER = re.compile(r"(?:([A-Za-z][\w.-]*)#|(No\.\s?)|#)(\d+)(?![A-Za-z0-9_])")


def c3():
    need_all(); bad, note, n = [], [], 0
    for name in SKILLS:
        try: old, new, pairs, *_ = pair(name)
        except No as e: bad.append(str(e)); continue
        hits = [(c, m[0]) for c in new.values() for rx in (BARE, NAMED, OWNED) for m in rx.finditer(c.msg)]
        if hits: bad.append(f"{name} 还有 {len(hits)} 处：" + "、".join(f"{x}@{c.h[:9]}" for c, x in hits[:6]))
        wrong, other = [], []
        for h, k in pairs.items():
            was, now = ([(m[1] or "", m[3], m[0]) for m in NUMBER.finditer(c.msg)] for c in (old[h], new[k]))
            if [x[1] for x in was] != [x[1] for x in now]: wrong.append(f"{short(new[k])} 的编号个数或数字变了")
            for (p, _, a), (q, _, b) in zip(was, now):
                if p: continue
                n += 1
                if q in PINS and q != name: wrong.append(f"{a} 写成了 {b}@{k[:9]}")
                elif q != name and b != a: other.append(f"{a} → {b}@{k[:9]}")
            links = lambda c: re.findall(r"https://github\.com/[\w./-]+/(?:pull|issues)/\d+", c.msg)
            if links(old[h]) != links(new[k]): wrong.append(f"{k[:9]} 里完整的 PR 网址变了，约定是照留")
        if wrong: bad.append(f"{name} 有 {len(wrong)} 处编号写错了：{few(wrong, 4)}")
        if other: note.append(f"{name} 有 {len(other)} 处没写成 {name}#…，看一眼对不对：{'、'.join(other)}")
    side = [(h[:9], m[0]) for h in git(ROOT, "rev-list", HEAD, f"^{BASE}", *(f"^{v[0][1]}" for v in brought().values())).split() for m in re.finditer(r"(?i)\b(?:fix(?:es|ed)?|close[sd]?|resolve[sd]?)\b[:\s]+#\d+", git(ROOT, "log", "-1", "--format=%B", h))]
    if side: bad.append(f"这个分支自己的提交说明会关掉 maxwell 的 Issue：{few(f'{x}@{h}' for h, x in side)}")
    if bad: raise No("；".join(bad) + "。复现：git show -s --format=%B <提交号>", note)
    return f"带进来的提交说明里没有裸的 #数字 和 @名字，{n} 处编号都点明了是哪个仓库的", note


# ---------- 清单 4：自带的测试 ----------

def counts(out):
    """pytest 最后一行：(过, 跳, 坏)。认不得回 None。"""
    line = next((x for x in reversed(out.splitlines()) if re.search(r"\b\d+ (passed|failed|skipped|errors?)\b.* in [\d.]+s", x)), "")
    if not line: return None
    n = lambda w: int(m[1]) if (m := re.search(rf"(\d+) {w}", line)) else 0
    return n("passed"), n("skipped"), n("failed") + n("error")


def pytest(at, env, deps, *what, timeout=600):
    return sh(*uv("python", "-m", "pytest", *what, "-o", "addopts=", "-q", "-p", "no:cacheprovider", deps=deps), cwd=at, env=env, timeout=timeout)  # 它们的 pyproject 里已经有 -q，再叠一个就不打汇总了


def tail(out, n=260): return " / ".join(x.strip() for x in out.strip().splitlines() if x.strip())[-n:]


@functools.lru_cache(None)
def old_copy(name):
    """老仓库那一版的一份临时克隆：新位置没过的，拿它在同样的环境里再跑一遍，原来就不过的不算搬坏的。"""
    at = TMP / "old" / name; at.parent.mkdir(exist_ok=True)
    git(TMP, "clone", "-q", "--shared", "--no-checkout", str(OLD / name), str(at)); git(at, "checkout", "-q", "--detach", PINS[name])
    return at


def old_env():
    user = TMP / "old-user"; (user / ".claude/skills").mkdir(parents=True, exist_ok=True)
    for n in PINS:
        if not (link := user / ".claude/skills" / n).is_symlink(): link.symlink_to(old_copy(n))
    return bare_env(user)


OLD_LOCK = threading.Lock()


def c4():
    need_all(); home = export(TMP / "c4" / "home", "skills", ".gitignore", "README.md", "LICENSE", "SOUL.md", "docs"); user = household(home); env = bare_env(user, MAXWELL_HOME=home)
    if (home / ".git").exists(): raise No("导出来的家目录里有 .git")
    at = lambda n: user / ".claude/skills" / n
    baseline, bad, note, jobs = json.loads((HERE.parent / "baseline.json").read_text()), [], [], []

    def again(name, *what, deps):
        """老仓库里同一件事过不过。"""
        with OLD_LOCK: where, e = old_copy(name), old_env()
        return pytest(where, e, deps, *what)

    def suite(name, what, deps, want, label):
        code, out, took = pytest(at(name), env, deps, *what); got = counts(out)
        if code == 5 and all(w in WHOLE_SKIP for w in what) or code == 0 and got and got[0] >= want: return None
        why = f"过了 {got[0]} 条、跳过 {got[1]} 条、没过 {got[2]} 条，老仓库里过 {want} 条" if got else f"退出码 {code}，结果认不得：{tail(out)}"
        if code and got: why += "。" + "；".join(re.findall(r"(?m)^(?:FAILED|ERROR) .*", out))[:300]
        c, o, _ = again(name, *what, deps=deps); g = counts(o)
        if g and got and (c, g) == (code, got): return ("note", f"{label} 老仓库里也一样：{why}")
        return ("bad", f"{name} 的 {label}：{why}。复现：cd <导出的家>/{AT}/{name} && uv run --no-project {' '.join('--with ' + d for d in deps)} python -m pytest {' '.join(what[:2])}")

    def plainly(name, label, *cmd):
        code, out, _ = sh(*cmd, cwd=at(name), env=env)
        return ("bad", f"{name} 的 {label} 退出码 {code}：{tail(out)}") if code else None

    if "vibe-tts" in SKILLS: jobs.append(lambda: suite("vibe-tts", ["tests"], TTS_WITH, baseline["vibe-tts"], "整套测试"))
    if "guided-learn" in SKILLS: jobs.append(lambda: plainly("guided-learn", "lint_skill.py --repo .", sys.executable, "-I", "evals/scripts/lint_skill.py", "--repo", "."))
    if "vibe-stock" in SKILLS: jobs += [functools.partial(plainly, "vibe-stock", f"{s} --selftest", *uv(s, "--selftest")) for s in STOCK]
    if "vibe-video" in SKILLS:
        have, was = sorted(p.relative_to(at("vibe-video")).as_posix() for p in at("vibe-video").glob("tests/**/test_*.py")), baseline["vibe-video"]
        if lost := sorted(was.keys() - set(have)): bad.append(f"vibe-video 的测试少了 {few(lost)}")
        run_ = have if OPT.full else [f for f in have if f in {f"tests/test_{n}.py" for n in MOVED} or f not in was]
        for f in run_:
            if f in SLOW:  # 一份就几分钟的拆到用例，分 8 摞
                code, out, _ = pytest(at("vibe-video"), env, VV_WITH, f, "--collect-only"); ids = [x for x in out.splitlines() if x.startswith(f"{f}::")]
                if len(ids) < was.get(f, 1): bad.append(f"vibe-video 的 {f} 只收得到 {len(ids)} 条，老仓库 {was.get(f)} 条"); continue
                jobs += [functools.partial(suite, "vibe-video", ids[i::8], VV_WITH, len(ids[i::8]), f"{f} 第 {i + 1} 摞") for i in range(8)]
            else: jobs.append(functools.partial(suite, "vibe-video", [f], VV_WITH, 0 if f in WHOLE_SKIP else was.get(f, 1), f))
        if {"vibe-tts"} <= set(SKILLS): jobs.append(lambda: finds_tts(home, user, env))
        note.append(f"vibe-video 跑了 {len(run_)} 份测试、{sum(was.get(f, 0) for f in run_)} 条" + ("" if OPT.full else f"；没跑的 {len(have) - len(run_)} 份、{sum(was.get(f, 0) for f in have if f not in run_)} 条加 --full 才跑：{'、'.join(pathlib.PurePath(f).stem[5:] for f in have if f not in run_)}"))
    with ThreadPoolExecutor(4) as ex:
        for got in ex.map(lambda j: j(), jobs):
            if got: (bad if got[0] == "bad" else note).append(got[1])
    if bad: raise No("；".join(bad), note)
    return f"没有 .git 的家里，{'四个技能自带的' if set(SKILLS) == set(PINS) else ''}测试和自检都过" + ("，vibe-video 找得到 vibe-tts" if {"vibe-video", "vibe-tts"} <= set(SKILLS) else ""), note


def finds_tts(home, user, env):
    """vibe-video 的 tts.py 一 import 就要找到 vibe-tts：看它用的模块是不是家里那一份。链接拿掉以后要找不到，免得它其实找的是别处。"""
    said = "import sys; sys.path.insert(0, 'scripts'); import tts, vibe_tts_profiles as p, os; print('AT', os.path.realpath(p.__file__))"
    look = lambda: sh(*uv("python", "-c", said, deps=("mutagen", "numpy")), cwd=user / ".claude/skills/vibe-video", env=env)
    code, out, _ = look(); found = re.search(r"(?m)^AT (.+)$", out)
    if code or not found: return "bad", f"vibe-video 找不到 vibe-tts：{tail(out)}"
    if not pathlib.Path(found[1]).is_relative_to((home / AT / "vibe-tts").resolve()): return "bad", f"vibe-video 找到的 vibe-tts 是 {found[1]}，不是家里 {AT}/vibe-tts 那一份"


# ---------- 清单 5：home.arsenal() ----------

def c5():
    need_all(); at = TMP / "c5"; at.mkdir()
    for n in SKILLS: d = at / "home" / AT / n; d.mkdir(parents=True); (d / "SKILL.md").write_bytes(body(ROOT, new_tree(n)["SKILL.md"][1]))
    got, _ = inner("arsenal", ROOT, at, ",".join(SKILLS), env=bare_env(at, MAXWELL_HOME=at / "home", **OFFLINE))
    if got["bad"]: raise No("；".join(got["bad"][:8]) + (f" 等 {len(got['bad'])} 处" if len(got["bad"]) > 8 else ""), got["note"])
    return f"home.arsenal() {got['n']} 种摆法都判对了，坏的逐条点名，doctor 退出码跟着变", got["note"]


def load(root, *paths):
    """从被验的工作区按路径加载模块。"""
    import importlib.util
    sys.path[:0] = [str(root / "skills/influence/scripts"), str(root / "skills/internalization/scripts"), str(root / "skills/action/scripts")]
    out = []
    for p in paths:
        spec = importlib.util.spec_from_file_location(pathlib.Path(p).stem, root / "skills" / p); m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m; spec.loader.exec_module(m); out.append(m)
    return out


def in_arsenal(root, at, names):
    root, at, names = pathlib.Path(root), pathlib.Path(at), names.split(",")
    import io
    home, = load(root, "internalization/scripts/home.py")
    H, user, skills = at / "home", at / "user", at / "home" / AT
    home.HOME, home.real_home, bad, note, n = H, lambda: user, [], [], 0
    if not callable(getattr(home, "arsenal", None)): return {"bad": ["home.py 里没有 arsenal()"], "note": [], "n": 0}
    if home.arsenal not in home.CHECKS: bad.append("arsenal 没放进 home.CHECKS，doctor 不查它")
    CL, others = ".claude/skills", (".agents/skills", ".gemini/skills", ".gemini/config/skills")
    elsewhere = at / "clones"

    def fresh(*places):
        for p in (user, elsewhere): shutil.rmtree(p, ignore_errors=True)
        for d in (CL, *places):
            (user / d).mkdir(parents=True)
            for x in names: (user / d / x).symlink_to(skills / x)
        for x in names: (elsewhere / x).mkdir(parents=True); shutil.copy(skills / x / "SKILL.md", elsewhere / x)  # 老克隆：目录名和 SKILL.md 里的 name 都对，就是不在家里

    def ask():
        try: got = home.arsenal()
        except Exception as e: return None, f"抛了 {type(e).__name__}: {e}"
        return got if isinstance(got, tuple) and len(got) == 2 and isinstance(got[0], bool) and isinstance(got[1], str) else (None, f"回的不是 (好不好, 一句话)：{got!r}"[:200])

    def named(text):
        """话里点到的技能名：路径里带着的不算。"""
        text = re.sub(r"(?:/[^\s，。；：、（）()「」]+)+", " ", re.sub(r"(?:~/)?\.(?:claude|agents|gemini)(?:/config)?/skills/([\w-]+)", r" \1 ", text))
        return {x for x in all_names if re.search(rf"(?<![\w-]){re.escape(x)}(?![\w-])", text)}

    all_names = set(names)
    def case(label, want, *says, place="", also=()):
        """want 是该点名的技能，空的就是该报好。also 是话里带上也行的：链接现在指着的那个技能。"""
        nonlocal n; n += 1; ok, text = ask()
        if ok is None: bad.append(f"{label}：{text}"); return
        if ok != (not want): bad.append(f"{label}：该报{'要看' if want else '好'}，回的是 {ok}「{text[:160]}」"); return
        if want and (got := named(text) - (set(also) - set(want))) != set(want): bad.append(f"{label}：该点名 {'、'.join(sorted(want))}，点到的是 {'、'.join(sorted(got)) or '没有'}「{text[:200]}」"); return
        if want and place and place not in text: bad.append(f"{label}：没说在哪个位置（{place}）「{text[:200]}」")
        for s in says:
            if not any(str(x) in text for x in (s, os.path.realpath(s))): bad.append(f"{label}：没写{'现在指到哪' if str(s) == str(says[0]) else '该指到哪'}（{s}）「{text[:260]}」")
        with contextlib.redirect_stdout(io.StringIO()):
            keep, home.CHECKS = home.CHECKS, [home.arsenal]
            try: code = home.doctor()
            finally: home.CHECKS = keep
        if code != (1 if want else 0): bad.append(f"{label}：doctor 的退出码是 {code}，该是 {1 if want else 0}")

    fresh(); case("四条链接都对", [])
    fresh(*others); case("另外三处也都对", [])
    def wreck(place, x, how):
        link = user / place / x; link.unlink()
        if how == "断了": link.symlink_to(at / "没有这个目录" / x)
        if how == "指着老克隆": link.symlink_to(elsewhere / x)
        if how == "指到另一个技能": link.symlink_to(skills / next(y for y in names if y != x))
        if how == "换成了真目录": shutil.copytree(skills / x, link)
        return {"断了": (), "指着老克隆": (elsewhere / x, skills / x), "指到另一个技能": (skills / next((y for y in names if y != x), x), skills / x)}.get(how, ())
    hows = ["没了", "断了", "指着老克隆", "换成了真目录"] + ["指到另一个技能"] * (len(names) > 1)
    for x in names:
        for how in hows: fresh(); says = wreck(CL, x, how); case(f"~/{CL}/{x} {how}", [x], *says, place=CL, also={says[0].name} if says else ())
        fresh(); f = skills / x / "SKILL.md"; was = f.read_text(); f.write_text(re.sub(r"(?m)^name:.*$", "name: bie-de-ming-zi", was, count=1)); case(f"{x} 的 SKILL.md 里 name 改成 bie-de-ming-zi", [x]); f.write_text(was)
    for place in others:
        fresh(place); (user / place).rename(user / "x"); (user / "x").rename(user / place)
        for how in hows[:4]: x = names[others.index(place) % len(names)]; fresh(place); says = wreck(place, x, how); case(f"~/{place}/{x} {how}", [x], *says, place=place)
    fresh(); shutil.rmtree(user / CL); case(f"整个 ~/{CL} 都没有", names, place=CL)
    if len(names) > 1: fresh(); wreck(CL, names[0], "没了"); wreck(CL, names[-1], "指着老克隆"); case(f"{names[0]} 没了、{names[-1]} 指着老克隆，一次两处", [names[0], names[-1]])
    # 名单从目录里现数：多一个带 SKILL.md 的要查，没有 SKILL.md 的不查
    fresh(); (skills / "xin-lai-de").mkdir(); case("多一个没有 SKILL.md 的目录", [])
    (skills / "xin-lai-de/SKILL.md").write_text("---\nname: xin-lai-de\ndescription: x\n---\n"); all_names.add("xin-lai-de"); case("多一个带 SKILL.md、没链接的技能", ["xin-lai-de"], place=CL); shutil.rmtree(skills / "xin-lai-de")
    return {"bad": bad, "note": note, "n": n}


# ---------- 清单 6：留底和同步 ----------

JUNK = [".venv/lib/a.py", ".temp/notes.md", ".temp/frames/0001.png", "node_modules/p/index.js", "node_modules/p/README.md", "__pycache__/m.cpython-315.pyc", "scripts/__pycache__/n.cpython-315.pyc", ".pytest_cache/README.md", ".pytest_cache/v/cache/nodeids", ".ruff_cache/CACHEDIR.TAG", ".ruff_cache/0.14.5/1234", ".vs/opinions.json", ".vs-hk/bars.json", "out/draft.mp4", "audio/seg-001.wav", "out/voice.mp3"]
SNAP_JUNK = ["out/frame-001.png", "docs/diagrams/x/x-dark.png", "docs/diagrams/x/x.html"]  # 图和图页留底也不带


def c6():
    need_all(); at = TMP / "c6"; at.mkdir(); jobs = {"snap": (HEAD,), "pull": (HEAD, BASE, "full" if OPT.full else "quick")}
    with ThreadPoolExecutor(2) as ex: got = list(ex.map(lambda k: trial(k, at, *jobs[k]), jobs))
    bad, note = [x for b, _ in got for x in b], [x for _, n in got for x in n]
    if bad: raise No("；".join(bad), note)
    return "留底和同步都不带跑出来的东西，留底多出来不到 3.5 MB，四个技能的每份文件推得出、拉得回，拉完马上 look 要推 0 份", note


def trial(what, at, *args):
    d = at / what; d.mkdir()
    try: got, _ = inner(what, ROOT, d, ",".join(SKILLS), *args, env=bare_env(d, MAXWELL_HOME=d / "home", GIT_CONFIG_GLOBAL="/dev/null", **OFFLINE), timeout=400)
    except No as e: return [f"{'home.py snap' if what == 'snap' else 'repo.py'}：{e}"], []
    return got["bad"], got["note"]


def litter(home_dir, names, more=()):
    made = []
    for x in names:
        for j in [*JUNK, *more]: f = home_dir / AT / x / j; f.parent.mkdir(parents=True, exist_ok=True); f.write_bytes((b"\x89PNG\r\n\x1a\n" if j.endswith(".png") else b"") + b"junk " * 4000); made.append(f"{AT}/{x}/{j}")
    return made


def in_snap(root, d, names, head):
    """真的存两份留底：四个技能放进家里之前一份，放进去、再丢一堆跑出来的东西以后一份。打开看第二份里有什么，比两份差多大。"""
    global ROOT, HEAD
    import io, tarfile
    ROOT, HEAD, d, names = pathlib.Path(root), head, pathlib.Path(d), names.split(","); H = d / "home"
    export(H, "skills", "SOUL.md", "MEMORY.md", "memory", ".claude"); (H / AT).rename(d / "arsenal")
    home, = load(ROOT, "internalization/scripts/home.py"); home.HOME, home.SNAPS = H, H / "data/archive/snapshots"
    with contextlib.redirect_stdout(io.StringIO()): empty = home.snap("before").stat().st_size
    (d / "arsenal").rename(H / AT)
    bad, note = [], []; junk = litter(H, names, SNAP_JUNK)
    with contextlib.redirect_stdout(io.StringIO()): out = home.snap("after")
    with tarfile.open(out) as t: inside = {m.name for m in t}
    if caught := [j for j in junk if j in inside]: bad.append(f"home.py snap 带上了跑出来的东西：{few(sorted({'/'.join(c.split('/')[3:]) for c in caught}))}")
    for x in names:
        mine = [f"{AT}/{x}/{f}" for f in new_tree(x)]; pics = lambda f: bool(MEDIA.search(f) or PAGE.search(f))
        if lost := [f for f in mine if f not in inside and not pics(f)]: bad.append(f"home.py snap 漏了 {x} 的 {len(lost)} 份：{few((f[len(AT) + 1:] for f in lost), 5)}")
        if took := [f for f in mine if f in inside and pics(f)]: bad.append(f"home.py snap 带上了 {x} 的图或图页：{few((f[len(AT) + 1:] for f in took), 3)}")
    more = out.stat().st_size - empty; note.append(f"留底从 {empty / 1e6:.2f} MB 到 {(empty + more) / 1e6:.2f} MB，四个技能多出来 {more / 1e6:.2f} MB")
    if more > LIMIT_SNAP: bad.append(f"四个技能让一份留底多出来 {more / 1e6:.2f} MB，超过 3.5 MB")
    return {"bad": bad, "note": note}


def in_pull(root, d, names, head, base, full):
    """本机裸仓库当 GitHub、PR 是假的（做法照 skills/_evals/test_sync.py）。先从 main 拉回家马上 look，再丢一堆跑出来的东西 look，
    最后换一个 main 上还没有这四个技能的，家里有，看每份文件推不推得出。corpus、docs、apps 不进这个假 main，太大，也不归这次管。"""
    global ROOT, HEAD
    import hashlib, io
    ROOT, HEAD, d, names = pathlib.Path(root), head, pathlib.Path(d), names.split(","); H, up = d / "home", d / "up.git"
    bad, note = [], []; run = lambda *a, feed=None, env=None: subprocess.run(["git", "--git-dir", str(up), *a], check=True, capture_output=True, input=feed, env={**os.environ, **(env or {})}).stdout.decode().strip()
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(up)], check=True)
    objects = pathlib.Path(git(ROOT, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()) / "objects"; (up / "objects/info/alternates").write_text(f"{objects}\n")
    who = {f"GIT_{a}_{b}": v for a in ("AUTHOR", "COMMITTER") for b, v in (("NAME", "o"), ("EMAIL", "o@x.y"))}
    part = lambda rev: {n: v for n, v in tree(ROOT, rev).items() if n.startswith(("skills/", ".claude/agents/")) or n in (".gitignore", "LICENSE", "README.md", "SOUL.md", "MEMORY.md", "data/brand/icon-7c.svg")}
    def commit(files, *parents):
        one = run("hash-object", "-w", "--stdin", feed=b"x"); ix = {"GIT_INDEX_FILE": str(d / "index")}; (d / "index").unlink(missing_ok=True)
        run("update-index", "-z", "--index-info", feed="".join(f"{m} {i}\t{n}\0" for n, (m, i) in {**files, "corpus/x/doc.md": ("100644", one)}.items()).encode(), env=ix)
        return run("commit-tree", run("write-tree", env=ix), *(x for p in parents for x in ("-p", p)), "-m", "x", env=who)
    fetch(ROOT, [i for _, i in part(base).values()]); before = commit(part(base)); after = commit(part(head), before); run("update-ref", "refs/heads/main", after)
    for f, text in {"data/private-terms.txt": "某公司\n", "data/private-notes.md": "- 2026-01-01 现编的清单，公开词：Zorblat Tide Table（潮汐表）。\n", "data/private-hold.json": "{}"}.items(): (H / f).parent.mkdir(parents=True, exist_ok=True); (H / f).write_text(text)
    home, repo = load(ROOT, "internalization/scripts/home.py", "internalization/scripts/repo.py")
    # repo 里 import 的 home 要是同一个，拉之前会存留底，也写在临时的家里
    for m in {id(home): home, id(repo.home): repo.home}.values(): m.HOME, m.SNAPS = H, H / "data/archive/snapshots"
    repo.URL, repo.open_pr, repo.states = str(up), lambda: None, lambda branch: []
    if full != "full": repo.scan = lambda *a, **k: []  # 这里只看要推哪几份。扫一遍要半分钟，公开扫描另有一格查，--full 才照扫
    def quiet(fn, *a):
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): got = fn(*a)
        except SystemExit as e: return None, f"{out.getvalue()}\n{e.code}"
        return got, out.getvalue()
    mine = {n: v for n, v in part(head).items() if any(n.startswith(f"{AT}/{x}/") for x in names)}
    # 家里先跟搬之前的 main 一样，照平常拉过一次；main 合进四个技能以后再拉
    for n, (mode, i) in part(base).items(): (H / n).parent.mkdir(parents=True, exist_ok=True); (H / n).write_bytes(body(ROOT, i))
    (H / "corpus/x").mkdir(parents=True); (H / "corpus/x/doc.md").write_text("x"); run("update-ref", "refs/heads/main", before)
    # 拉用家里自己那份脚本的命令行，跟真的一样：头一遍跑的还是老的 repo.py 和老的 .gitignore，拉完才换成新的，所以再跑一遍
    conf = d / "gitconfig"; conf.write_text(f'[url "{up}"]\n\tinsteadOf = https://github.com/ThreeFish-AI/maxwell.git\n'); fake = d / "bin"; fake.mkdir(); (fake / "gh").write_text("#!/bin/sh\necho '[]'\n"); (fake / "gh").chmod(0o755)
    os.environ.update(GIT_CONFIG_GLOBAL=str(conf), PATH=f"{fake}:{os.environ['PATH']}")  # 同一个进程里后面的 look 也认它
    def pull():
        r = subprocess.run([sys.executable, "-B", str(H / "skills/internalization/scripts/repo.py"), "pull"], capture_output=True, text=True, env={**os.environ, "MAXWELL_HOME": str(H)})
        return r.returncode, r.stdout + r.stderr
    missing = lambda: [n for n in mine if not (H / n).is_file()]
    for step, tip in (("搬之前的 main", before), ("合进四个技能的 main", after)):
        run("update-ref", "refs/heads/main", tip); code, out = pull()
        if code: return {"bad": [f"从{step}拉回家没成：{tail(out, 400)}"], "note": note}
    if once := missing():
        code, out = pull(); again = missing()
        if len(again) < len(once): note.append(f"合并以后头一次拉要跑两遍 repo.py pull：第一遍用的是家里老的 repo.py 和 .gitignore，漏 {len(once)} 份（{few((n[len(AT) + 1:] for n in once), 3)}），第二遍{'拿全了' if not again else f'还差 {len(again)} 份'}")
    blob = lambda f: hashlib.sha1(b"blob %d\0" % len(b := f.read_bytes()) + b).hexdigest()
    lost = [n for n in mine if not (H / n).is_file()]; differ = [n for n in mine if n not in lost and blob(H / n) != mine[n][1]]
    if lost: bad.append(f"repo.py pull 跑两遍还拉不回 {len(lost)} 份：{few((n[len(AT) + 1:] for n in lost), 6)}")
    if differ: bad.append(f"repo.py pull 拉回来的内容不一样：{few(differ, 3)}")
    def pending():
        """现在 look 会推哪些：要推的树跟接上去的那个提交差在哪。"""
        got, out = quiet(repo.look)
        if got is None: return None, out
        main = repo.entries(got.onto) if got.onto else {}; new = repo.entries(got.new)
        return sorted(n for n in main.keys() | new.keys() if main.get(n) != new.get(n)), out
    first, out = pending()
    if first is None: bad.append(f"拉回家马上 look 停了：{tail(out, 300)}")
    elif first: bad.append(f"从 main 拉回家马上 look，要推 {len(first)} 份，该是 0 份：{few(first, 5)}")
    junk = litter(H, names); second, out = pending()
    if second is None: bad.append(f"家里多了跑出来的东西以后 look 停了：{tail(out, 300)}")
    elif more := [n for n in second if n not in (first or [])]: bad.append(f"repo.py look 带上了跑出来的东西：{few(sorted({'/'.join(n.split('/')[3:]) for n in more}))}")
    # 改一份、删一份认得出：上面的 0 份不是因为它压根不看这个目录
    seen = []
    for x in names: f = H / AT / x / "SKILL.md"; f.write_text(f.read_text() + "\n<!-- 家里改了一笔 -->\n") if f.is_file() else None; seen.append(f"{AT}/{x}/SKILL.md")
    third, out = pending()
    if third is not None and (blind := [n for n in seen if n not in third]): bad.append(f"家里改了 {few(blind)}，repo.py look 看不见")
    # 推得出：同步仓库从头来，main 上还没有这四个技能，家里有
    shutil.rmtree(H / "data/repos", ignore_errors=True); run("update-ref", "refs/heads/main", before)
    for x in names: (H / AT / x / "SKILL.md").write_bytes(body(ROOT, mine[f"{AT}/{x}/SKILL.md"][1]))
    fourth, out = pending_against(repo, quiet)
    if fourth is None: bad.append(f"main 上还没有这四个技能时 look 停了：{tail(out, 300)}")
    else:
        if stuck := [n for n in mine if n not in fourth]: bad.append(f"repo.py 推不出 {len(stuck)} 份：{few((n[len(AT) + 1:] for n in stuck), 6)}")
        if more := [n for n in fourth if n.startswith(f"{AT}/") and n not in mine]: bad.append(f"repo.py 会把跑出来的东西推上去：{few(sorted({'/'.join(n.split('/')[3:]) for n in more}))}")
    note.append(f"假 main 上四个技能共 {len(mine)} 份，拉回来 {len(mine) - len(lost) - len(differ)} 份一字不差")
    return {"bad": bad, "note": note}


def pending_against(repo, quiet):
    got, out = quiet(repo.look)
    return (None, out) if got is None else (sorted(repo.entries(got.new)), out)


def tree_files(d): return [f for f in d.rglob("*") if f.is_file() or f.is_symlink()]


# ---------- 清单 7：loop.py fence ----------

def c7():
    need_all(); at = TMP / "c7"; home = export(at / "home", "skills"); wt = at / "bie-de-cang-ku"; wt.mkdir()
    (home / ".claude").mkdir(); (home / ".claude/settings.json").write_text('{"permissions": {"deny": ["Read(./.env)"]}}'); (wt / "a.txt").write_text("x")
    who = ("-c", "user.name=a", "-c", "user.email=a@b.c")
    for a in (("init", "-q", "-b", "main"), ("add", "-A"), (*who, "commit", "-qm", "x")): git(wt, *a)
    env = bare_env(at, MAXWELL_HOME=home, GIT_CONFIG_GLOBAL="/dev/null", **OFFLINE)
    code, out, _ = sh(sys.executable, "-B", home / "skills/action/scripts/loop.py", "fence", "--worktree", wt, env=env)
    if code: raise No(f"loop.py fence 退出码 {code}：{tail(out)}")
    links = {p.name: p for p in (wt / ".claude/skills").iterdir()} if (wt / ".claude/skills").is_dir() else {}
    bad = []
    if extra := links.keys() - SIX: bad.append(f"多链了 {few(sorted(extra))}")
    if lost := SIX - links.keys(): bad.append(f"少链了 {few(sorted(lost))}")
    if wrong := [n for n in SIX & links.keys() if links[n].resolve() != (home / "skills" / n).resolve()]: bad.append(f"{few(wrong)} 没指到家里那一份")
    if bad: raise No(f"往别的仓库的工作区里放的不是那六个系部技能：{'；'.join(bad)}。复现：loop.py fence --worktree <别的仓库>，看它的 .claude/skills/")
    return "别的仓库的工作区里还是六个系部技能，没有 arsenal", []


# ---------- 清单 8：run.py 里接上四个技能 ----------

def stub(text):
    """一份测试换成同名的空壳：用例名一个不少，里面什么都不做。整套要跑 26 分钟，这里只验接线。"""
    out = ["import pytest"]
    for n in ast.parse(text).body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test_"): out.append(f"def {n.name}(): pass")
        if isinstance(n, ast.ClassDef) and (tests := [m.name for m in n.body if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and m.name.startswith("test_")]): out += [f"class {n.name}:", *(f"    def {t}(self): pass" for t in tests)]
    return "\n".join(out) + "\n"


def spoil(at, name):
    """弄坏这个技能自己的一条测试。"""
    d = at / AT / name
    if name in ("vibe-video", "vibe-tts"):
        f = d / "tests" / ("test_paths.py" if (d / "tests/test_paths.py").exists() else sorted(p.name for p in (d / "tests").glob("test_*.py"))[0])
        f.write_text(f.read_text() + "\n\ndef test_broken_on_purpose():\n    assert False, '故意弄坏的'\n")
    elif name == "guided-learn": f = d / "references/source-reading.md"; f.write_text(f.read_text() + "\n见[没有这一份](./no-such-file-on-purpose.md)。\n")
    else:
        f = d / "scripts/lens.py"; text = f.read_text(); lines = text.splitlines(keepends=True); top = [n for n in ast.parse(text).body if isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) or isinstance(n, ast.ImportFrom) and n.module == "__future__"]
        cut = max((n.end_lineno for n in top[:2]), default=0); f.write_text("".join(lines[:cut]) + "\nimport sys\nif '--selftest' in sys.argv: sys.exit('故意弄坏的')\n" + "".join(lines[cut:]))


def c8():
    need_all()
    if "skills/_evals/test_arsenal.py" not in tree(ROOT, HEAD): raise No("没有 skills/_evals/test_arsenal.py，run.py 跑不到这四个技能的测试")
    at = TMP / "c8"; at.mkdir(); user = at / "user"; user.mkdir(); wt = at / "repo"; who = {f"GIT_{a}_{b}": v for a in ("AUTHOR", "COMMITTER") for b, v in (("NAME", "o"), ("EMAIL", "o@x.y"))}
    git(TMP, "clone", "-q", "--shared", "--no-checkout", "--no-tags", str(ROOT), str(wt)); git(wt, "sparse-checkout", "set", "--no-cone", "/*", "!/corpus/", "!/apps/", "!/data/", "!/docs/research/"); git(wt, "config", "gc.auto", "0"); git(wt, "config", "maintenance.auto", "false"); git(wt, "checkout", "-q", "--detach", HEAD)  # 后台整理边打包边删，下一条 git 会读不到刚写的树
    evals = wt / "skills/_evals"
    for f in evals.glob("test_*.py"):  # 只留接这四个技能的那份。别的不归这次管，有几条还要读 data/ 和主目录里的真文件，这里都没有；PR 的「脚本」那格在同一笔提交上跑的是全部
        if f.name != "test_arsenal.py": f.unlink()
    if not OPT.full:
        for f in (wt / AT / "vibe-video/tests").rglob("test_*.py") if "vibe-video" in SKILLS else []: f.write_text(stub(f.read_text()))
    def save(msg): git(wt, "add", "-A"); git(wt, "commit", "-q", "--no-verify", "--allow-empty", "-m", msg, env=who); return git(wt, "rev-parse", "HEAD").strip()
    env = bare_env(user, MAXWELL_HOME=wt, GIT_CONFIG_GLOBAL="/dev/null")
    run = lambda: sh(sys.executable, "-I", "skills/_evals/run.py", "--max-skips", "0", cwd=wt, env=env, timeout=1800 if OPT.full else 400, slots=4)
    start = save("x"); git(wt, "update-ref", "refs/remotes/origin/main", start); bad, note = [], []
    # 一个都没改到
    git(wt, "commit", "-q", "--no-verify", "--allow-empty", "-m", "没碰法器", env=who); code, out, took = run()
    if code: bad.append(f"一个都没改到、也没弄坏，run.py 退出码 {code}：{tail(out, 400)}")
    if silent := [n for n in SKILLS if n not in out]: bad.append(f"一个都没改到时，没打出 {few(silent)} 没跑整套")
    if took > 60 and not OPT.full: bad.append(f"一个都没改到时多花了 {took:.0f} 秒，约定是不超过 60 秒")
    note.append(f"一个都没改到：{took:.0f} 秒")
    # 都改到、没弄坏
    for n in SKILLS: (wt / AT / n / "references/rsi-hook.md" if (wt / AT / n / "references/rsi-hook.md").exists() else wt / AT / n / "LICENSE").open("a").write("\n")
    touched = save("碰过、没弄坏"); code, out, took = run(); note.append(f"都改到、没弄坏：{took:.0f} 秒" + ("" if OPT.full else "（vibe-video 的测试换成了同名空壳，真的在 --full 里跑）"))
    if code: bad.append(f"都改到、没弄坏，run.py 退出码 {code}：{tail(out, 500)}")
    # 弄坏：一次坏一半，另一半不许被点名
    half = [SKILLS[::2], SKILLS[1::2]] if len(SKILLS) > 1 else [SKILLS]
    if not bad:
        for broken in half:
            git(wt, "checkout", "-q", "--detach", touched)
            for n in broken: spoil(wt, n)
            save("弄坏"); code, out, _ = run()
            blocks = re.split(r"(?m)^(?=没过  )", out)[1:]; said = "\n".join(blocks)
            if not code: bad.append(f"弄坏了 {few(broken)} 自己的一条测试，run.py 退出码还是 0"); continue
            if quiet := [n for n in broken if n not in said]: bad.append(f"弄坏了 {few(broken)}，run.py 没点名 {few(quiet)}：{tail(out, 300)}")
            blamed = {n for b in blocks for line in b.splitlines() if re.match(r"没过  |(?:FAIL|ERROR): |AssertionError", line) for n in SKILLS if n in line} - set(broken)
            if blamed: bad.append(f"弄坏的是 {few(broken)}，run.py 却点了 {few(sorted(blamed))}")
    else: note.append("没弄坏就不过，弄坏的那两遍没跑")
    if bad: raise No("；".join(bad) + "。复现：改一处技能里的文件、弄坏它一条测试，提交，再跑 python3 -I skills/_evals/run.py --max-skips 0", note)
    return "弄坏哪个技能的测试，run.py 就红、点的就是哪个；不弄坏全过；没改到的打出来没跑整套", note


# ---------- 清单 9：外部技能的说法和站内链接 ----------

CJK = {c: i for i, c in enumerate("零一二三四五六七八九十")} | {"两": 2}
ABOUT = re.compile(r"外部技能|external-skills|只链接|不拷贝|不拷进|各自的?仓库|它(?:自己)?的仓库|原仓库")
DENY = re.compile(r"(?:不(?:再)?(?:是|算|当|属于)|没有|不含|不包括)[^。；]{0,10}外部技能|外部技能[^。；]{0,12}(?:之外|以外)|不在[^。；]{0,30}(?:清单|external-skills)|(?:原来|以前|曾经)[^。；]{0,12}外部技能")


def c9():
    need_all(); files, bad, note = tree(ROOT, HEAD), [], []
    fetch(ROOT, [i for n, (_, i) in files.items() if re.search(r"\.(md|mdx|py|json|txt|toml|ya?ml|tmpl)$", n) and not n.startswith(("corpus/", "data/", "apps/", "docs/research/"))])
    text = lambda n: body(ROOT, files[n][1]).decode(errors="replace")
    try: listed = json.loads(text("skills/action/references/external-skills.json")); names = [x.get("name") for x in listed["skills"]]
    except (KeyError, ValueError, TypeError, AttributeError) as e: listed, names = {}, []; bad.append(f"external-skills.json 读不了：{type(e).__name__} {e}")
    if names and (sorted(names) != sorted(FIVE)): bad.append(f"external-skills.json 里是 {len(names)} 个：{few(names, 12)}，该是 {few(sorted(FIVE))}")
    if names and "agents.md" not in [x.get("name") for x in listed.get("rules") or []]: bad.append("external-skills.json 的 rules 里没有 agents.md")
    got, _ = inner("external", ROOT, TMP / "c9", env=bare_env(TMP, MAXWELL_HOME=TMP / "c9", **OFFLINE))
    if set(got["names"]) != FIVE: bad.append(f"home.external() 查的是 {few(got['names'], 12)}，该是那 5 个")
    scope = [n for n in files if (n == "README.md" or n.startswith("docs/") and not n.startswith(("docs/research/", "docs/.agents/issue.md")) or n.startswith("skills/") and not n.startswith((f"{AT}/", "skills/_evals/")) or n in ("SOUL.md", "MEMORY.md")) and re.search(r"\.(md|mdx|py|json|txt)$", n)]
    hits, later, own = [], [], [n for n in PINS if n in SKILLS]
    for n in scope:
        for i, line in enumerate(text(n).splitlines(), 1):
            why = [f"把 {x} 当外部技能" for x in own if re.search(rf"(?<![\w-]){x}(?![\w-])", line) and (ABOUT.search(line) or f"ThreeFish-AI/{x}" in line or f"aurelius/{x}" in line) and not DENY.search(line)]
            if re.search(r"外部技能|external-skills|`agents\.md`", line):
                why += [f"数的是 {m[1]} 个" for m in re.finditer(r"([0-9]+|[零一二三四五六七八九十两]+)\s*个(?:自己的)?(?:外部)?技能", line) if (int(m[1]) if m[1].isdigit() else CJK.get(m[1], -1)) not in (5, 6)]
            if why: (later if n in ("SOUL.md", "MEMORY.md") else hits).append(f"{n}:{i} {'、'.join(why)}「{snippet(line, why)}」")
    if hits: bad.append(f"还有 {len(hits)} 处把这四个当外部技能，或者数得不是 5 个"); note += hits
    if later: note.append(f"SOUL.md、MEMORY.md 归协调者改，不算没过，这 {len(later)} 处要跟着改："); note += later
    broke, was = dead_links(ROOT, files, ""), dead_links(ROOT, tree(ROOT, BASE), "")
    for x in SKILLS: was |= {(f"{AT}/{x}/{f}", to) for f, to in dead_links(OLD / x, tree(OLD / x, PINS[x]), "")}
    fresh = sorted(broke - was)
    if fresh: bad.append(f"站内链接断了 {len(fresh)} 处"); note += [f"断链 {f} → {to}" for f, to in fresh]
    if stale := sorted(broke & was): note.append(f"搬之前就断着的 {len(stale)} 处，不算没过：" + few((f"{f} → {to}" for f, to in stale), 6))
    left = [f"{AT}/{x}/{f}:{i}" for x in SKILLS for f in new_tree(x) if re.search(r"\.(md|py|toml|json|ya?ml|tmpl)$", f) and not re.search(r"(^|/)(CHANGELOG|issue)\.md$|^docs/research/|^tests/|^evals/", f) for i, line in enumerate(body(ROOT, new_tree(x)[f][1]).decode(errors="replace").splitlines(), 1) if re.search(rf"github\.com/ThreeFish-AI/(?:{'|'.join(PINS)})(?![\w-])(?!/(?:blob|tree|commit|raw)/[0-9a-f]{{7,40}})", line)]
    if left: note.append(f"四个技能里还有 {len(left)} 行指着老仓库（钉了提交号的、CHANGELOG、踩坑记录、调研和测试不算），看一眼该不该换：{few(left, 12)}")
    if bad: raise No("；".join(bad) + "。命中的逐条列在下面", note)
    return "数得出的外部技能都是 5 个，没有把这四个当外部技能的地方，站内链接没有新断的", note


def snippet(line, why):
    x = next((n for n in PINS if any(n in w for w in why) and n in line), "") or "技能"; at = max(line.find(x), 0)
    return line[max(0, at - 36):at + 54].strip()


FENCED, INLINE = re.compile(r"(?ms)^[ \t>]*(`{3,}|~{3,}).*?^[ \t>]*\1[ \t]*$"), re.compile(r"(`+)(?!`).*?(?<!`)\1(?!`)")
LINKS = re.compile(r"!?\[(?:[^\[\]]|\[[^\[\]]*\])*\]\(\s*<?([^()\s<>]+(?:\([^()\s]*\)[^()\s<>]*)?)>?(?:\s+[\"'(][^)]*)?\)|(?:src|href)=[\"']([^\"']+)[\"']|(?m:^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s|$))")


def slugs(text):
    seen, got = collections.Counter(), set(re.findall(r"(?:id|name)=[\"']([^\"']+)[\"']", text))
    for h in re.findall(r"(?m)^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", FENCED.sub("", text)):
        h = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", h); h = re.sub(r"<[^>]+>|[`*]", "", h).strip().lower()
        s = "".join(c for c in h if c in "-_ " or unicodedata.category(c)[0] in "LNM").replace(" ", "-"); got.add(s + (f"-{seen[s]}" if seen[s] else "")); seen[s] += 1
    return got


def dead_links(at, files, _):
    """站内断链：{(文件, 链接)}。相对路径、# 锚点，和写成 github.com/ThreeFish-AI/maxwell/blob/main/… 的。代码块里的不看。"""
    dirs = {"/".join(n.split("/")[:i]) for n in files for i in range(1, n.count("/") + 1)} | {""}; got, cache = set(), {}
    pages = [n for n in files if n.endswith((".md", ".mdx")) and not n.startswith(("corpus/", "data/", "apps/"))]
    fetch(at, [files[n][1] for n in pages]); texts = {n: body(at, files[n][1]).decode(errors="replace") for n in pages}
    for n in pages:
        for m in LINKS.finditer(INLINE.sub("", FENCED.sub("", texts[n]))):
            to = next(x for x in m.groups() if x)
            if u := re.match(r"https://(?:github\.com/ThreeFish-AI/maxwell/(?:blob|tree|raw)|raw\.githubusercontent\.com/ThreeFish-AI/maxwell)/(?:refs/heads/)?main/?([^?]*)", to): path, _, mark = u[1].partition("#"); path = urllib.parse.unquote(path).strip("/")
            elif re.match(r"[a-zA-Z][a-zA-Z0-9+.-]*:|//|/|\{|<|\$", to): continue
            else:
                raw, _, mark = to.partition("#"); path = os.path.normpath(os.path.join(os.path.dirname(n), urllib.parse.unquote(raw.split("?")[0]))) if raw else n
                path = "" if path == "." else path
            if path not in files and path not in dirs: got.add((n, to)); continue
            if mark and path.endswith(".md") and path in texts and not re.match(r"L\d+", mark):
                if path not in cache: cache[path] = slugs(texts[path])
                if urllib.parse.unquote(mark).lower() not in {s.lower() for s in cache[path]}: got.add((n, to))
    return got


def in_external(root, at):
    """拿一个空的主目录去问 home.external()：它抱怨缺链接的那几个，就是它认的外部技能。"""
    home, = load(pathlib.Path(root), "internalization/scripts/home.py"); home.real_home = lambda: pathlib.Path(at) / "nobody"
    ok, text = home.external()
    return {"names": sorted(set(re.findall(r"\.claude/skills/([\w-]+)", text)))}


# ---------- 清单 10：照 README 装 ----------

def recipes(text):
    """README 里装它的命令：围栏代码块里提到 maxwell、又要取代码的那几块。没有就找行内代码。"""
    blocks = [re.sub(r"(?m)^[ \t]*> ?", "", m[0]) if m[0].lstrip().startswith(">") else m[0] for m in FENCED.finditer(text)]
    code = ["\n".join(b.strip("\n").splitlines()[1:-1]) for b in blocks]
    code = [re.sub(r"(?m)^\s*\$ ", "", c) for c in code]
    fetches = lambda c: "ThreeFish-AI/maxwell" in c and re.search(r"\bgit\b.*\b(?:clone|fetch|pull|archive|sparse-checkout|remote)\b|\bcurl\b|\bnpx\b|\bdegit\b", c)
    return [c for c in code if fetches(c)] or [m[0].strip("`").strip() for m in INLINE.finditer(FENCED.sub("", text)) if fetches(m[0])]


def c10():
    need_all(); at = TMP / "c10"; at.mkdir(); up = at / "maxwell.git"
    git(TMP, "init", "-q", "--bare", "-b", "main", str(up)); objects = pathlib.Path(git(ROOT, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()) / "objects"
    (up / "objects/info/alternates").write_text(f"{objects}\n"); git(up, "update-ref", "refs/heads/main", HEAD)
    whole = sum(int(r.split()[3]) for r in git(ROOT, "ls-tree", "-r", "-l", HEAD).splitlines() if r.split()[3].isdigit())
    conf = at / "gitconfig"; conf.write_text(f'[url "file://{up}"]\n' + "".join(f"\tinsteadOf = {p}ThreeFish-AI/maxwell{s}\n" for p in ("https://github.com/", "git@github.com:", "ssh://git@github.com/") for s in (".git", "")) + "[uploadpack]\n\tallowFilter = true\n\tallowAnySHA1InWant = true\n[protocol \"file\"]\n\tallow = always\n[advice]\n\tdetachedHead = false\n")
    def one(name):
        cmds = recipes(body(ROOT, new_tree(name)["README.md"][1]).decode()) if "README.md" in new_tree(name) else []
        if not cmds: return f"{name} 的 README 里抠不出从 maxwell 装它的命令", ""
        said, tries = [], [c for c in cmds if not re.search(r"\bnpx\b", c)] or cmds
        if len(tries) > 1: tries.append("\n".join(tries))  # 分几段写的（比如两个技能各一段），挨个不行就连起来照抄
        for k, cmd in enumerate(tries):
            home, here = at / f"{name}-{k}-home", at / f"{name}-{k}-here"; (home / ".claude").mkdir(parents=True); here.mkdir()
            env = bare_env(home, GIT_CONFIG_GLOBAL=conf, **OFFLINE)
            code, out, took = sh("bash", "-e", "-o", "pipefail", "-c", cmd, cwd=here, env=env, timeout=240)
            want = [name] + ["vibe-tts"] * (name == "vibe-video"); lost = [n for n in want if not (home / ".claude/skills" / n / "SKILL.md").is_file()]
            if code: said.append(f"照抄第 {k + 1} 段退出码 {code}：{tail(out)}"); continue
            if lost: said.append(f"照抄第 {k + 1} 段跑完，~/.claude/skills/ 下没有 {'、'.join(lost)} 的 SKILL.md"); continue
            if wrong := [n for n in want if f"name: {n}" != front((home / ".claude/skills" / n / "SKILL.md").read_text()).get("name")]: said.append(f"装上的 {few(wrong)} 不是它自己的 SKILL.md"); continue
            short_ = [f for n in want for f in new_tree(n) if not (home / ".claude/skills" / n / f).is_file()]
            if short_: said.append(f"装上的少了 {len(short_)} 份：{few(short_, 3)}"); continue
            size = sum(f.lstat().st_size for r in (home, here) for f in tree_files(r))
            if size * SMALLER > whole: said.append(f"取下来 {size / 1e6:.0f} MB，整个仓库 {whole / 1e6:.0f} MB，没小到五分之一"); continue
            return "", f"{name} 第 {k + 1} 段装得上，取下来 {size / 1e6:.1f} MB（整个仓库 {whole / 1e6:.0f} MB），{took:.0f} 秒" + (f"；前面 {len(said)} 段没装上：{'；'.join(said)}" if said else "")
        return f"{name}：" + "；".join(said), ""
    with ThreadPoolExecutor(4) as ex: got = list(ex.map(one, SKILLS))
    bad, note = [b for b, _ in got if b], [n for _, n in got if n]
    if bad: raise No("；".join(bad) + "。复现：空的主目录里照抄那一段，GitHub 地址用 git config url.<本机仓库>.insteadOf 换掉", note)
    return "照抄每个 README 的命令都装得上，取下来的比整个仓库小得多", note


# ---------- 总的 ----------

CHECKS = {1: c1, 2: c2, 3: c3, 4: c4, 5: c5, 6: c6, 7: c7, 8: c8, 9: c9, 10: c10}


def one(n):
    t = time.time()
    try: said, note = CHECKS[n](); ok = True
    except No as e: ok, said, note = False, e.args[0], e.args[1] if len(e.args) > 1 else []
    except (Exception, SystemExit) as e: ok, said, note = False, f"验收脚本这一条自己没跑成，{type(e).__name__}: {e}。{traceback.format_exc().strip().splitlines()[-3].strip()}", []
    return n, ok, said, note, time.time() - t


def baseline():
    """老仓库那一版：vibe-video 每份测试收得到几条（默认就跑的那几份记真过了几条），vibe-tts 过几条。"""
    env = old_env(); code, out, _ = pytest(old_copy("vibe-video"), env, VV_WITH, "tests", "--collect-only")
    per = dict(collections.Counter(x.split("::")[0] for x in out.splitlines() if "::" in x)); per.update({f: 0 for f in WHOLE_SKIP})
    real = lambda f: (f, counts(pytest(old_copy("vibe-video"), env, VV_WITH, f)[1]))
    with ThreadPoolExecutor(4) as ex: per.update({f: got[0] for f, got in ex.map(real, [f"tests/test_{n}.py" for n in MOVED]) if got})
    code, out, _ = pytest(old_copy("vibe-tts"), env, TTS_WITH, "tests"); got = counts(out)
    if not got or not per: sys.exit(f"基线没跑出来：{tail(out)}")
    (HERE.parent / "baseline.json").write_text(json.dumps({"vibe-tts": got[0], "vibe-video": dict(sorted(per.items()))}, ensure_ascii=False, indent=1) + "\n")
    print(f"vibe-video {len(per)} 份 {sum(per.values())} 条，vibe-tts 过 {got[0]} 条，写进 baseline.json")


def main():
    global ROOT, HEAD, TMP, OPT, SKILLS
    if sys.argv[1:2] == ["--inner"]:
        got = {"arsenal": in_arsenal, "snap": in_snap, "pull": in_pull, "external": in_external}[sys.argv[2]](*sys.argv[3:])
        print("RESULT " + json.dumps(got, ensure_ascii=False)); return 0
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--full", action="store_true"); p.add_argument("--only", default=""); p.add_argument("--skills", default=""); p.add_argument("--partial-ok", action="store_true"); p.add_argument("--keep", action="store_true"); p.add_argument("--baseline", action="store_true")
    OPT = p.parse_args(); t = time.time()
    if OPT.skills: SKILLS = [n for n in PINS if n in OPT.skills.split(",")]
    only = [int(x) for x in OPT.only.split(",") if x] or list(CHECKS)
    TMP = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="arsenal-check-")))
    try:
        if OPT.baseline: baseline(); return 0
        ROOT = pathlib.Path(git(".", "rev-parse", "--show-toplevel").strip()); HEAD = git(ROOT, "rev-parse", "HEAD").strip()
        dirty = [x for x in git(ROOT, "status", "--porcelain", "--untracked-files=no").splitlines() if x]
        print(f"验的是 {ROOT} 的 {HEAD[:9]}" + (f"。有 {len(dirty)} 处没提交的改动，没验" if dirty else ""), flush=True)
        for n, pin in PINS.items():
            if n in SKILLS and not git(OLD / n, "rev-parse", "-q", "--verify", f"{pin}^{{commit}}", ok=(0, 1, 128)).strip(): print(f"本机克隆 {OLD / n} 里没有 {pin}，跟它比的几条会没过")
        with ThreadPoolExecutor(len(only)) as ex: got = sorted(ex.map(one, only))
        for n, ok, said, note, took in got:
            print(f"{'过' if ok else '没过'} {n} {said}（{took:.0f} 秒）"); [print(f"    {x}") for x in note]
        bad = [n for n, ok, *_ in got if not ok]
        print(f"{len(got)} 条，{len(bad)} 条没过" + (f"：{'、'.join(map(str, bad))}" if bad else "") + f"，{time.time() - t:.0f} 秒")
        part = [f"清单 {'、'.join(str(n) for n in CHECKS if n not in only)} 没跑"] * (len(only) < 10) + [f"只验了 {'、'.join(SKILLS)}"] * (len(SKILLS) < 4)
        if part: print("没验全，不能当验收过：" + "；".join(part))
        if not OPT.full: print("默认这遍没跑的（加 --full）：vibe-video 整套里不受搬家影响的那些；清单 8 里 vibe-video 的测试换成了同名空壳")
        return 1 if bad or part and not OPT.partial_ok else 0
    except No as e: print(f"没法验：{e}"); return 1
    finally:
        if OPT.keep: print(f"临时目录留着：{TMP}")
        sys.stdout.flush()  # 删临时目录也要一会儿，先让结果出来
        if not OPT.keep: shutil.rmtree(TMP, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
