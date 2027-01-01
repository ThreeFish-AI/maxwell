"""角色图标换代（方案 A）的验收，约定在 data/drafts/faculty-icons/design.md。在 maxwell 的 worktree 根目录跑，只验已提交的 HEAD，基线是 HEAD 跟 origin/main 的合并基点。

  python3 -B check.py [编号 …]     不带编号六项全跑，每项一行。全过退出 0，有没过的退出 1，脚本或环境出错、有哪项没验成退出 2

  1 八个图标        2 五篇文档换图标        3 网站行内小图、单测和导出
  4 两张架构图      5 只动该动的            6 公开扫描

HEAD 导出到系统临时目录里跑，跑完就删，不往 worktree 里写东西。依赖从本机 pnpm、uv 的缓存装，缺了才联网。
运行时还读四处：上面那份 design.md（第 1 节的 SVG 原文）、data/checks/readme/check.py、skills/influence/scripts/public_check.py、~/.agents/skills/archify。
"""
import atexit, collections, concurrent.futures as cf, hashlib, html, itertools, json, os, pathlib, posixpath, re, shutil, signal, struct, subprocess, sys, tempfile, threading, time, traceback, urllib.parse, zlib
import xml.etree.ElementTree as ET

HOME, START = pathlib.Path(__file__).resolve().parents[3], time.time()
DESIGN, README_CHECK, SCANNER = HOME / "data/drafts/faculty-icons/design.md", HOME / "data/checks/readme/check.py", HOME / "skills/influence/scripts/public_check.py"
ARCHIFY = pathlib.Path.home() / ".agents/skills/archify"
CHROME = pathlib.Path(os.environ.get("ARCHIFY_CHROME") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")

SVG, WIKI = "data/brand/faculties/", "apps/wiki/"
ROLES = {  # 图标文件名：(换掉的 Emoji, 名字, 架构图里的 icon, 架构图里的节点)
    "core": ("🔮", "本我", "ai", ("core", "main")), "perception": ("👁", "慧眼", "eye", ("perception", "r_perception")),
    "internalization": ("💎", "本心", "bookmark", ("internalization", "r_internalization")), "contemplation": ("🧠", "元神", "star", ("contemplation", "r_contemplation")),
    "action": ("✋", "妙手", "tool", ("action", "r_action")), "influence": ("🗣", "喉舌", "globe", ("influence", "r_influence")),
    "daily-brief": ("🌊", "听潮亭", "bell", ("timed",)), "reviewer": ("🛡", "护道人", "security", ("reviewer",))}
EMOJI = "".join(v[0] for v in ROLES.values())
SIX = [n for n in ROLES if n not in ("core", "reviewer")]
SKILLS = "docs/concepts/user-guide/skills-basics.md"
DOCS = {"README.md": [*ROLES], "docs/concepts/framework.md": [*ROLES], "docs/concepts/user-guide/overview.md": SIX, SKILLS: SIX, "docs/concepts/subsystems/040-routine-multi-agent-faculty.md": ["core", "reviewer", "perception"]}
FIGURES = {f"maxwell--{n}": {"mmd": f"docs/assets/mermaid/maxwell/maxwell--{n}.mmd", "json": f"docs/diagrams/maxwell--{n}/maxwell--{n}.json",
                             **{k: f"docs/assets/architecture/maxwell/maxwell--{n}{x}" for k, x in (("html", ".html"), ("receipt", ".finalize-summary.json"), ("dark", "-dark.png"), ("light", "-light.png"))}} for n in ("faculties", "framework")}
COMPONENT, CSS, TEST = WIKI + "src/components/markdown/ZoomableImage.tsx", WIKI + "src/styles/components/markdown.css", WIKI + "tests/components/MarkdownRenderer.test.tsx"
ALLOWED = {*(f"{SVG}{n}.svg" for n in ROLES), *DOCS, COMPONENT, CSS, TEST, *(p for f in FIGURES.values() for p in f.values()), "docs/.agents/issue.md"}  # 设计第 5 节的白名单
BANNED = ("SOUL.md", "MEMORY.md", "skills/", ".claude/", ".github/", "docs/research/", "corpus/")
STYLE = {"display": "inline-block", "vertical-align": "-0.2em", "margin-top": "0", "margin-right": "0.35em", "margin-bottom": "0", "margin-left": "0", "border-radius": "0", "cursor": "default"}  # 设计第 3 节

TMP = pathlib.Path(tempfile.mkdtemp(prefix="faculty-icons-")).resolve()
SLOTS, LIVE, GATE, OVER = threading.BoundedSemaphore(6), set(), threading.Lock(), threading.Event()  # OVER：在收尾了，不再起新进程
ENV = {k: os.environ[k] for k in ("PATH", "HOME", "LANG", "USER", "LOGNAME") if k in os.environ} | {"TMPDIR": f"{TMP}/tmp", "CI": "1", "PYTHONDONTWRITEBYTECODE": "1", "GIT_TERMINAL_PROMPT": "0"}  # 别的环境变量不带给子进程


class Broken(Exception): """脚本或这台机器的毛病：缺工具、装不上依赖、没跑完。这一项算没验成。"""


# ---------- 跑命令、读 git ----------

def kill(p, sig=signal.SIGKILL):
    try: os.killpg(p.pid, sig)
    except OSError: pass


def run(*cmd, cwd=None, timeout=240, until=None, **env):
    """跑一条命令，回 (退出码, stdout 和 stderr 合起来的字)。到点整组杀掉，算没验成。until：输出里见到它就算跑完，不等进程自己退。"""
    with SLOTS:
        with GATE:
            if OVER.is_set(): raise Broken("被打断了")
            try: p = subprocess.Popen([*map(str, cmd)], cwd=cwd, env=ENV | env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
            except OSError as e: raise Broken(f"跑不起来 {pathlib.Path(str(cmd[0])).name}：{e.strerror}")
            LIVE.add(p)
        late = threading.Event(); timer = threading.Timer(timeout, lambda: (late.set(), kill(p))); timer.start(); out, seen = [], False
        try:
            for line in p.stdout:
                out.append(line.decode(errors="replace"))
                if until and re.search(until, out[-1]): seen = True; kill(p); break
            rc = p.wait()
        finally: timer.cancel(); kill(p); LIVE.discard(p); p.stdout.close()
    if late.is_set(): raise Broken(f"{timeout} 秒没跑完：{' '.join(pathlib.Path(str(c)).name for c in cmd[:5])[:120]}")
    return 0 if seen else rc, "".join(out)


def tail(text, n=3): return " / ".join(x.strip() for x in re.sub(r"\x1b\[[0-9;]*m", "", text).strip().splitlines()[-n:])[-400:]
def cut(text, n=120): text = " ".join(str(text).split()); return text if len(text) <= n else text[:n] + "…"
def sha(b): return hashlib.sha256(b).hexdigest()
def base(path): return posixpath.basename(path)


def git(*a):
    r = subprocess.run(["git", "-c", "core.quotepath=off", "--no-optional-locks", *map(str, a)], capture_output=True)
    if r.returncode: raise Broken(f"git {a[0]} 没走通（要在 maxwell 的 worktree 里跑，还得有 origin/main）：{r.stderr.decode(errors='replace').strip()[-200:]}")
    return r.stdout


class Repo:
    """被验的那一版和基线，只读 git 里的对象，不看工作区。"""
    def __init__(self):
        self.top, self.head, self.base = (git(*a).decode().strip() for a in (("rev-parse", "--show-toplevel"), ("rev-parse", "HEAD"), ("merge-base", "HEAD", "origin/main")))
        def tree(rev):
            rows = (x.split("\t", 1) for x in git("ls-tree", "-r", "-z", "--full-tree", rev).decode().split("\0") if x)
            return {path: tuple(meta.split()[::2]) for meta, path in rows}
        now, was = tree(self.head), tree(self.base)
        self.now, self.was, self.mode = {p: v[1] for p, v in now.items()}, {p: v[1] for p, v in was.items()}, {p: v[0] for p, v in now.items()}
        if not {COMPONENT, "docs/concepts/framework.md"} <= self.was.keys(): raise Broken("这里不是 maxwell 的 worktree，基线里没有 Wiki 网站和说明页")
        self.changed = {p: "D" if p not in now else "A" if p not in was else "M" for p in now.keys() | was.keys() if now.get(p) != was.get(p)}
        self.dirty = len(git("status", "--porcelain").splitlines()); self.cache, self.lock = {}, threading.Lock()

    def raw(self, path, old=False):
        blob = (self.was if old else self.now).get(path)
        if blob is None: return None
        with self.lock:
            if blob not in self.cache: self.cache[blob] = git("cat-file", "blob", blob)
            return self.cache[blob]

    def text(self, path, old=False):
        b = self.raw(path, old); return None if b is None else b.decode("utf-8", "replace")

    def export(self, to):
        """HEAD 里跑网站测试、导出和重出图要用的那几块。"""
        to.mkdir(); names = [n for n in ("apps/wiki", "docs", "data/brand") if any(p.startswith(n + "/") for p in self.now)]
        a = subprocess.Popen(["git", "-C", self.top, "archive", self.head, *names], stdout=subprocess.PIPE); t = subprocess.run(["tar", "-x", "-C", to], stdin=a.stdout, capture_output=True); a.stdout.close()
        if a.wait() or t.returncode: raise Broken(f"导出 HEAD 没走通：{t.stderr.decode(errors='replace')[-200:]}")
        return to


def left(text):
    """还剩哪些角色 Emoji：{Emoji: [行号]}。\\u 转义和 HTML 实体写的也认。"""
    text = re.sub(r"\\u\{([0-9a-fA-F]{1,6})\}", lambda m: chr(min(int(m[1], 16), 0x10FFFF)), re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), text))
    got = collections.defaultdict(list)
    for n, line in enumerate(html.unescape(text).encode("utf-16", "surrogatepass").decode("utf-16", "replace").split("\n"), 1):
        for e in EMOJI:
            if e in line: got[e].append(n)
    return got


def bare(text): return " ".join(re.sub(f"[{EMOJI}\ufe0f]", "", text).split())  # 去掉角色 Emoji 剩下的字


# ---------- 1 八个图标 ----------

TOKEN = re.compile(r"#[0-9A-Fa-f]+|[A-Za-z]+(?:-[A-Za-z]+)*|[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")


def value(v):
    """属性值归一：0.20 和 0.2、大小写不同的颜色、路径里多少空格都算一样。"""
    return [float(t) if t[0] in "+-.0123456789" else t.upper() if t[0] == "#" else t for t in TOKEN.findall(v)], re.sub(r"[\s,()]", "", TOKEN.sub("", v))


def elements(el, depth=0):
    """[(第几层, 元素名, 属性, 夹带的字)]，照文档顺序铺平。"""
    yield depth, el.tag.replace("{http://www.w3.org/2000/svg}", ""), el.attrib, ((el.text or "") + "".join(c.tail or "" for c in el)).strip()
    for c in el: yield from elements(c, depth + 1)


def c1(r, bad, notes):
    try: want = dict(re.findall(r"`data/brand/faculties/([\w-]+)\.svg`[^\n]*\n```xml\n(.*?)\n```", DESIGN.read_text(encoding="utf-8"), re.S))
    except OSError as e: raise Broken(f"读不到设计稿 {DESIGN}：{e.strerror}")
    if want.keys() != ROLES.keys(): raise Broken(f"design.md 第 1 节该有八份 SVG 原文，认出来 {len(want)} 份")
    if none := [n for n in ROLES if f"{SVG}{n}.svg" not in r.now]: bad.append(f"{SVG} 下缺 {'、'.join(none)}，该有 8 份，现在 {8 - len(none)} 份")
    for n in [n for n in ROLES if n not in none]:
        b, f = r.raw(f"{SVG}{n}.svg"), f"{n}.svg"
        try: text = b.decode("utf-8")
        except UnicodeDecodeError: bad.append(f"{f} 不是 UTF-8 文本"); continue
        if len(b) > 2048: bad.append(f"{f} 有 {len(b)} 字节，该不超过 2048")
        for rx, what in ((r"data:imag[e]/", "内嵌图"), (r"<script\b", "<script>"), (r"\son\w+\s*=", "on… 事件属性"), (r"<rect\b", "<rect> 底色"), (r"<!(?:DOCTYPE|ENTITY)", "DOCTYPE 或 ENTITY 声明")):
            if re.search(rx, text, re.I): bad.append(f"{f} 里有 {what}，该没有")
        if re.search(r"<!(?:DOCTYPE|ENTITY)", text, re.I): continue  # 带实体声明的不交给解析器
        try: root = ET.fromstring(text)
        except ET.ParseError as e: bad.append(f"{f} 不是合法 XML（{e}）"); continue
        if root.tag != "{http://www.w3.org/2000/svg}svg": bad.append(f"{f} 根节点是 {root.tag}，该是带 SVG 命名空间的 <svg>"); continue
        for i, (g, w) in enumerate(itertools.zip_longest(elements(root), elements(ET.fromstring(want[n])))):
            if g is None or w is None or g[:2] != w[:2]:
                bad.append(f"{f} 第 {i} 个元素{'没有' if g is None else f'是 <{g[1]}>'}，该{'没有了' if w is None else f'是 <{w[1]}>'}（对照设计第 1 节）"); break
            if g[3]: bad.append(f"{f} 的 <{g[1]}> 里夹着字「{cut(g[3], 20)}」，该没有")
            bad += [f"{f} 第 {i} 个元素 <{g[1]}> 的 {k} 是 {g[2].get(k, '（没写）')}，该是 {w[2].get(k, '（不写）')}" for k in sorted(g[2].keys() | w[2].keys()) if k not in g[2] or k not in w[2] or value(g[2][k]) != value(w[2][k])]
    if not bad: notes.append(f"8 份的元素、坐标和颜色都跟设计第 1 节一致，最大 {max(len(r.raw(f'{SVG}{n}.svg')) for n in ROLES)} 字节")


# ---------- 2 五篇文档换图标 ----------

ICON = re.compile(r"!\[(?P<alt>[^\]\n]*)\]\(\s*(?P<url><[^>\n]+>|[^)\s]+)(?P<title>\s+(?:\"[^\"\n]*\"|'[^'\n]*'))?\s*\)|(?P<tag><(?:img|source)\b[^>]*>)", re.I)
GAP = re.compile(r"(?:[ \t\u00a0\u2002-\u200a\ufe0f]|&(?:nbsp|ensp|emsp|thinsp|#160|#xa0);|[*_\[])*", re.I)  # 图标和名字之间许有的


def prose(text):
    """去掉代码块和行内代码，行数不变。"""
    text = re.sub(r"(?ms)^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$", lambda m: "\n" * m[0].count("\n"), text)
    return re.sub(r"`[^`\n]*`", "", text)


def icons(path, text):
    """文档里指到 faculties/ 的图，一处一个字典：行号、那一行、写法、地址、alt、标签属性、指到哪个角色、后面的字。"""
    text = prose(text or ""); out = []
    for m in ICON.finditer(text):
        attr = {k.lower(): a or b for k, a, b in re.findall(r"([\w-]+)\s*=\s*(?:\"([^\"]*)\"|'([^']*)')", m["tag"] or "")}
        url = (m["url"] or attr.get("src") or attr.get("srcset") or "").strip("<>")
        if "faculties/" not in url: continue
        to = None if re.match(r"[a-zA-Z][\w+.-]*:|/", url) else posixpath.normpath(posixpath.join(posixpath.dirname(path), urllib.parse.unquote(re.split(r"[?#]", url)[0])))
        role = next((n for n in ROLES if to == f"{SVG}{n}.svg"), None); start = text.rfind("\n", 0, m.start()) + 1
        rest = text[m.end():].split("\n", 1)[0]
        out.append({"n": text.count("\n", 0, m.start()) + 1, "line": text[start:m.end()], "tag": m["tag"], "url": url, "alt": attr.get("alt") if m["tag"] else m["alt"], "attr": attr, "title": m["title"], "role": role, "next": rest[GAP.match(rest).end():]})
    return out


def c2(r, bad, notes):
    for p, roles in DOCS.items():
        text, was = r.text(p), r.text(p, True) or ""
        if text is None: bad.append(f"{p} 不在 HEAD 里，该还在"); continue
        got, old, rest = icons(p, text), collections.Counter(i["role"] for i in icons(p, was)), left(text)
        if rest: bad.append(f"{p} 还有角色 Emoji：{'、'.join(f'{e} 第 {'、'.join(map(str, ns))} 行' for e, ns in rest.items())}，该都换成图标" + ("，现在一个图标都没有" if not got else ""))
        if stray := [n for n, line in enumerate(text.split("\n"), 1) if re.search(r"(?:^|[\s\w)>（|*])\ufe0f", line)]: bad.append(f"{p} 第 {'、'.join(map(str, stray))} 行留着看不见的 U+FE0F，该跟 Emoji 一起删掉")
        have = collections.Counter()
        for i in got:
            at = f"{p}:{i['n']}"
            if i["role"] is None: bad.append(f"{at} 图标地址 {cut(i['url'], 80)} 对不上，该是指到 {SVG} 下八份之一的相对路径"); continue
            if f"{SVG}{i['role']}.svg" not in r.now: bad.append(f"{at} 指到 {SVG}{i['role']}.svg，这份不在 HEAD 里")
            if p != "README.md" and i["tag"]: bad.append(f"{at} 用了 {i['tag'].split()[0]}> 标签，进 Wiki 的页面该写成 ![](相对路径)"); continue
            if i["alt"] != "" or i["title"]: bad.append(f"{at} 的 {i['role']} 图标{'没写 alt' if i['alt'] is None else f'带着说明「{i['alt'] or i['title'].strip()}」'}，该是空 alt、不带标题")
            if i["tag"] and (i["attr"].get("width"), i["attr"].get("height")) != ("18", "18"): bad.append(f"{at} 的 <img> 宽高是 {i['attr'].get('width')}×{i['attr'].get('height')}，该写 width=\"18\" height=\"18\"")
            if not i["next"].startswith(ROLES[i["role"]][1]): bad.append(f"{at} 的 {i['role']} 图标后面是「{cut(i['next'], 10)}」，该紧挨着「{ROLES[i['role']][1]}」"); continue
            if p == SKILLS and not i["line"].startswith("## "): notes.append(f"{at} 的图标不在二级标题里，没算数"); continue
            have[i["role"]] += 1
        want = {n: max(int(n in roles), was.count(ROLES[n][0]) + old[n]) for n in ROLES}  # 一处 Emoji 换一个图标
        if got and (few := [f"{ROLES[n][1]} {have[n]} 处（该有 {want[n]} 处）" for n in ROLES if have[n] < want[n]]): bad.append(f"{p}{' 的二级标题里' if p == SKILLS else ' 里'}图标没换全：{'、'.join(few)}")
        if p != "README.md" and re.search(r"(?m)^\s*\[[^\]\n]+\]:\s*\S*faculties/", prose(text)): bad.append(f"{p} 用了引用式写法的图标地址，该写成行内的 ![](相对路径)")
        plain = lambda t: collections.Counter(re.sub(r"\s", "", bare(html.unescape(ICON.sub(lambda m: "" if "faculties/" in m[0] else m[0], x)))) for x in t.split("\n"))
        if other := sum((plain(text) - plain(was)).values()): notes.append(f"{p} 除了换图标还有 {other} 行改了别的字，请看一眼")
    rc, out = run(sys.executable, "-B", README_CHECK, *"123456", cwd=r.top)
    lost = re.findall(r"(?m)^(\d) (.+?)：没过：(.+)$", out)
    if rc not in (0, 1) or rc == 1 and not lost: raise Broken(f"data/checks/readme/check.py 没跑成（退出 {rc}）：{tail(out)}")
    bad += [f"README 验收第 {i} 项（{what}）没过：{cut(why, 200)}" for i, what, why in lost]
    if not lost: notes.append("README 验收 1 到 6 项全过")


# ---------- 3 网站行内小图、单测和导出 ----------

PROBE = r"""
import fs from "node:fs";
import path from "node:path";
import { it } from "vitest";
import { cleanup, fireEvent, render } from "@testing-library/react";
import { renderToStaticMarkup } from "react-dom/server";
import { MarkdownRenderer } from "@/components/markdown/MarkdownRenderer";
import { extractHeadings } from "@/lib/markdown-headings";
import { stripLeadingTitleHeading } from "@/lib/strip-leading-title";

const dir = path.resolve("src/styles");
const css = [...fs.readFileSync(path.join(dir, "index.css"), "utf8").matchAll(/@import\s+"([^"]+)"/g)]
  .map((m) => path.join(dir, m[1])).filter((f) => fs.existsSync(f)).map((f) => fs.readFileSync(f, "utf8")).join("\n");
const PROPS = JSON.parse(process.env.PROBE_PROPS!) as string[];
const layers = () => document.querySelectorAll('[role="dialog"], .wiki-lightbox-root').length;

function look(img: Element) {
  const style = getComputedStyle(img);
  const got = { src: img.getAttribute("src"), tab: img.getAttribute("tabindex"), css: Object.fromEntries(PROPS.map((p) => [p, style.getPropertyValue(p)])) };
  const acts: [string, () => unknown][] = [["点一下", () => fireEvent.click(img)], ["按回车", () => fireEvent.keyDown(img, { key: "Enter" })], ["按空格", () => fireEvent.keyDown(img, { key: " " })]];
  const held: string[] = [];  // fireEvent 回 false 就是被 preventDefault 了，外面包着链接也点不动
  const opens = acts.filter(([name, act]) => { if (act() === false) held.push(name); const n = layers(); if (n) fireEvent.keyDown(document, { key: "Escape" }); return n > 0; }).map(([name]) => name);
  return { ...got, opens, held };
}

it("probe", () => {
  const sheet = document.createElement("style"); sheet.textContent = css; document.head.append(sheet);
  const one = (md: string) => { const { container } = render(<MarkdownRenderer content={md} />); const img = container.querySelector("img"); const got = img && look(img); cleanup(); return got; };
  const icon = "![](/assets/repo/data/brand/faculties/core.svg) 本我";
  const pages = JSON.parse(fs.readFileSync(process.env.PROBE_PAGES!, "utf8")) as Record<string, { title: string; text: string }>;
  fs.writeFileSync(process.env.PROBE_OUT!, JSON.stringify({
    icon: one(icon),
    w32: one('<img src="./images/dot.png" width="32" height="32">'),
    w33: one('<img src="./images/dot.png" width="33" height="33">'),
    photo: one("![图](./images/photo.png)"),
    ssr: renderToStaticMarkup(<MarkdownRenderer content={icon} />).match(/<img[^>]*>/)?.[0] ?? "",
    pages: Object.fromEntries(Object.entries(pages).map(([name, { title, text }]) => {
      const md = stripLeadingTitleHeading(text, title);
      const { container } = render(<MarkdownRenderer content={md} />);
      const got = {
        icons: [...container.querySelectorAll("img")].filter((i) => (i.getAttribute("src") ?? "").includes("faculties/")).map(look),
        toc: extractHeadings(md),
        ids: [...container.querySelectorAll("h1,h2,h3,h4,h5,h6")].map((h) => h.id),
      };
      cleanup();
      return [name, got];
    })),
  }));
}, 120000);
"""
SHELL = r"""
"use client";
import { cloneElement, useEffect, useState } from "react";
import { flushSync } from "react-dom";
import { ImageLightbox } from "./ImageLightbox";
import { ZoomableImage as Real } from "./ZoomableImage.real";
export * from "./ZoomableImage.real";
export function ZoomableImage(props: any) {
  const [open, setOpen] = useState(false);
  const src: string = props.src ?? "", hit = src.includes("/data/brand/faculties/");
  const real: any = typeof Real === "function" ? (Real as any)(props) : <Real {...props} />;
  const zoom = %s && hit && real?.type === "img" ? cloneElement(real, { style: { ...real.props.style, cursor: "zoom-in" } }) : real;
  useEffect(() => {
    if (!hit) return;
    const mine = [...document.querySelectorAll("img")].filter((i) => i.getAttribute("src") === src);
    const show = () => flushSync(() => setOpen(true));
    for (const i of mine) { %s }
    return () => mine.forEach((i) => i.removeEventListener("click", show));
  }, [src]);
  return <>{zoom}{open && <ImageLightbox src={src} alt={props.alt} onClose={() => setOpen(false)} />}</>;
}
"""
FAULTS = {"基线": ("把组件换回基线那份", None), "点击": ("让图标点了照样弹放大层", 'i.addEventListener("click", show);'), "光标": ("让图标照样是 zoom-in 光标", 'i.style.cursor = "zoom-in";')}  # 放进去的毛病，单测该看得出来


def vitest(at, *files, **env):
    """真跑一次 vitest，回 {文件: (整份有没有过, {用例: (状态, 报错第一行)})}。"""
    out = at / "vitest.json"; rc, text = run("node_modules/.bin/vitest", "run", *files, "--reporter=json", f"--outputFile={out}", "--maxWorkers=4", "--testTimeout=60000", "--hookTimeout=60000", cwd=at, **env)
    try: rows = json.loads(out.read_text())["testResults"]
    except (OSError, ValueError, KeyError): raise Broken(f"vitest 没跑成（退出 {rc}）：{tail(text)}")
    first = lambda x: cut((x or [""])[0].split("\n")[0].replace(f"{TMP}/", ""), 160)
    return {posixpath.relpath(f["name"], at): (f["status"] == "passed", {t["fullName"]: (t["status"], first(t["failureMessages"])) for t in f["assertionResults"]}, cut((f.get("message") or "").replace(f"{TMP}/", ""), 160)) for f in rows}


def site(repo):
    """在导出的那份里装好网站的依赖。先离线，本机缺包才联网。"""
    at = repo / WIKI; args = ("pnpm", "install", "--frozen-lockfile", "--ignore-scripts", "--reporter=append-only")
    rc, out = run(*args, "--offline", "--frozen-store", cwd=at)
    if rc: rc, out = run(*args, "--prefer-offline", cwd=at)
    if rc: raise Broken(f"网站的依赖装不上：{tail(out)}")
    return at


def clone(at, name):
    """网站源码另拷一份，依赖共用。"""
    to = TMP / name; shutil.copytree(at, to, ignore=shutil.ignore_patterns("node_modules", "content", "vitest.json", "exporter")); (to / "node_modules").symlink_to(at / "node_modules"); return to


def uv(repo, done, *cmd, **env):
    """照导出器自己锁的依赖跑一条 Python 命令，回 (退出码, 输出)。先离线，本机缺包才联网。done：输出里有它就算跑起来了，不管退出码。"""
    need = pathlib.Path(tempfile.mkdtemp(prefix="uv-", dir=TMP)) / "requirements.txt"; rc, said = run("uv", "export", "--offline", "--quiet", "--frozen", "--no-hashes", "--script", repo / WIKI / "exporter/export_wiki_files.py", "-o", need)
    for net in [["--offline"], []] if not rc else []:
        rc, said = run("uv", "run", *net, "--no-project", "--python", "3.13", "--with-requirements", need, *cmd, cwd=repo, **env)
        if not rc or re.search(done, said): return rc, said
    raise Broken(f"导出器的 Python 环境没跑起来：{tail(said)}")


def pytest(repo, bad):
    """导出器自己的测试，回跑了几条。发布脚本那份不跑：跟这次改动无关，一条就要等 45 秒以上，留给 CI。"""
    rc, said = uv(repo, r"\d+ (?:passed|failed|errors?)\b.* in [\d.]+s", "--with", "pytest==9.0.3", "python", "-B", "-m", "pytest", "-q", "-ra", "-p", "no:cacheprovider", WIKI + "tests/exporter", f"--ignore={WIKI}tests/exporter/test_publish_wiki_pages.py")
    if rc or " skipped" in said: bad.append(f"导出器的测试没全过：{cut('；'.join(re.findall(r'(?m)^(?:FAILED|ERROR|SKIPPED) .+$', said)[:3]) or tail(said), 300)}")
    return sum(map(int, re.findall(r"(\d+) passed", said)))


def exported(r, repo, bad):
    """用真的导出器把 docs/ 导成内容包，回四篇说明页 {文档: {标题, 正文}}。文章目录现编一篇，够它跑就行。"""
    lib, out = TMP / "library", TMP / "content"; (lib / "paper").mkdir(parents=True)
    (lib / "_publication_.json").write_text('{"id": "00000000-0000-4000-8000-000000000001", "name": "x", "slug": "x", "version": 1}'); (lib / "graph.json").write_text('{"status": "no_kg"}'); (lib / "paper/x.md").write_text("---\ntitle: x\n---\nx\n")
    rc, said = uv(repo, r"\[export_wiki_files\] ERROR:", "python", "-B", WIKI + "exporter/export_wiki_files.py", "--library", lib, "--out", out, NE_KNOWLEDGE_WIKI_DOCS_SYNC__DOCS_ROOT=f"{repo}/docs", NE_KNOWLEDGE_WIKI_DOCS_SYNC__GITHUB_REF=r.head)
    if rc: bad.append(f"导出器停了：{cut(said.split('[export_wiki_files] ERROR:', 1)[1], 300)}"); return {}
    ids, pages = json.loads((out / "index.json").read_text())["pubs"]["maxwell"]["entry_slug_to_id"], {}
    for p in [p for p in DOCS if p != "README.md"]:
        slug = p.removeprefix("docs/").removesuffix(".md")
        if slug not in ids: bad.append(f"导出的内容包里没有 {slug} 这一页"); continue
        entry = json.loads((out / f"entries/{ids[slug]}.json").read_text()); pages[p] = {"title": entry["entry_title"], "text": entry["markdown_content"]}
        urls = [i["url"] for i in icons("x/x.md", entry["markdown_content"])]; want = {f"/assets/repo/{SVG}{n}.svg": n for n in DOCS[p]}
        if odd := sorted({u for u in urls if u not in {f"/assets/repo/{SVG}{n}.svg" for n in ROLES}}): bad.append(f"导出后 {slug} 里的图标地址是 {'、'.join(map(cut, odd[:3]))}，该在 /assets/repo/{SVG} 下")
        if none := [n for u, n in want.items() if u not in urls]: bad.append(f"导出后 {slug} 页里{'一个图标都没有' if len(none) == len(want) else '没有 ' + '、'.join(none) + ' 的图标'}，该有 {len(want)} 个角色的")
        for u in {u for u in urls if u in want}:
            f = out / u.lstrip("/")
            if not f.is_file() or f.read_bytes() != r.raw(u.removeprefix("/assets/repo/")): bad.append(f"内容包里的 {u} {'跟 HEAD 里那份不一样' if f.is_file() else '没打进去'}，上线会断图")
    return pages


def size(v):
    """0、0px、.35em、0.35em 这类写法归一。"""
    m = re.fullmatch(r"(-?\d*\.?\d+)([a-z%]*)", v.strip()); return (float(m[1]), m[2] if float(m[1]) else "") if m else v.strip()


def inline(name, got):
    """一张图是不是当行内小图渲染的，回不对的地方。"""
    if not got: return [f"{name}没渲染出来"]
    why = [f"{'、'.join(got['opens'])}会弹放大层"] * bool(got["opens"]) + [f"{'、'.join(got['held'])}被拦下了（preventDefault）"] * (bool(got["held"]) and not got["opens"]) + ["还能用键盘聚焦（tabindex）"] * (got["tab"] is not None)
    if css := [f"{k}: {got['css'][k] or '（没设）'}" for k, v in STYLE.items() if size(got["css"][k]) != size(v)]: why.append("算出来的样式是 " + "、".join(css))
    return [f"{name}还没当行内小图：{'；'.join(why)}"] if why else []


def c3(r, bad, notes, tree):
    repo = tree()
    with cf.ThreadPoolExecutor(8) as ex:
        ready = ex.submit(site, repo); lost = []; pages, tested = ex.submit(exported, r, repo, lost), ex.submit(pytest, repo, lost)
        def probe():
            at, found = clone(ready.result(), "probe"), pages.result(); shutil.rmtree(at / "tests"); f = at / "tests/probe.test.tsx"; f.parent.mkdir(); f.write_text(PROBE); (TMP / "pages.json").write_text(json.dumps(found))
            got = vitest(at, PROBE_OUT=f"{TMP}/facts.json", PROBE_PAGES=f"{TMP}/pages.json", PROBE_PROPS=json.dumps([*STYLE]))
            if not (TMP / "facts.json").exists(): return None, next(iter(next(iter(got.values()))[1].values()), ("", ""))[1] or next(iter(got.values()))[2]
            return json.loads((TMP / "facts.json").read_text()), ""
        def fault(name):
            at = clone(ready.result(), f"fault-{[*FAULTS].index(name)}"); f = at / COMPONENT.removeprefix(WIKI); code = FAULTS[name][1]
            if code: f.rename(f.with_name("ZoomableImage.real.tsx")); f.write_text(SHELL.strip() % (str(name == "光标").lower(), code))
            else: f.write_bytes(r.raw(COMPONENT, True))
            return next(iter(vitest(at, TEST.removeprefix(WIKI)).values()))
        look, faults = ex.submit(probe), {n: ex.submit(fault, n) for n in FAULTS}; suite = ex.submit(lambda: vitest(ready.result())).result()
        facts, why = look.result(); faults = {n: f.result() for n, f in faults.items()}; tested = tested.result()

    # 渲染出来是不是行内小图；普通图照旧能放大
    if facts is None: bad.append(f"网站渲染 Markdown 出错：{why}")
    else:
        both = [inline("", facts[k]) for k in ("icon", "w32")]; same = both[0] == both[1]
        bad += [n + x for n, xs in zip((f"图标（{SVG}core.svg）{'和宽 32 的小图' if same else ''}", "宽 32 的小图"), both[:1] if same else both) for x in xs]
        if facts["icon"] and not facts["icon"]["opens"] and size(facts["icon"]["css"]["margin-top"]) == size("0.75rem") and "inline-block" in r.text(CSS): bad.append("markdown.css 里那条图标样式没生效，多半是优先级低过 .wiki-markdown-body img")
        if re.search(r"zoom-in|tabindex", facts["ssr"], re.I): bad.append(f"静态页里图标的标签还带着放大用的属性：{cut(facts['ssr'], 160)}")
        bad += [f"{n}点了不弹放大层了，该照旧能放大" for n, k in (("普通图", "photo"), ("宽 33 的图", "w33")) if not facts[k] or "点一下" not in facts[k]["opens"] or facts[k]["css"]["cursor"] != "zoom-in"]
        for p, got in facts["pages"].items():
            if (odd := [base(i["src"]) for i in got["icons"] if inline("", i)]) and not inline("", facts["icon"]): bad.append(f"{base(p)} 页上 {len(odd)} 个图标没当行内小图：{'、'.join(sorted(set(odd))[:3])}")
            if dead := [h for h in got["toc"] if h["slug"] not in got["ids"]]: bad.append(f"{base(p)} 右侧目录有 {len(dead)} 条点了跳不过去：目录里是 #{cut(dead[0]['slug'], 24)}，标题的 id 是 #{cut(next((i for i in got['ids'] if i.strip('-') == dead[0]['slug'].strip('-')), '（没有）'), 24)}。多半是标题里图标和名字之间隔了空格")
            if mark := [h["text"] for h in got["toc"] if re.search(r"!\[|\]\(|\.svg|<img", h["text"])]: bad.append(f"{base(p)} 右侧目录里带着图片标记：{cut(mark[0], 60)}")

    # 前端测试全过，行内图标有单测盯着
    head = suite.get(TEST.removeprefix(WIKI), (False, {}, "")); total = sum(len(t) for _, t, _ in suite.values())
    if red := [f"{base(f)}：{t}（{m}）" for f, (_, ts, _) in suite.items() for t, (s, m) in ts.items() if s == "failed"] + [f"{base(f)} 整份没跑起来（{m}）" for f, (ok, ts, m) in suite.items() if not ok and not any(s == "failed" for s, _ in ts.values())]: bad.append(f"前端测试 {total} 条里 {len(red)} 处没过：{'；'.join(red[:4])}")
    if idle := [t for _, ts, _ in suite.values() for t, (s, _) in ts.items() if s not in ("passed", "failed")]: bad.append(f"有 {len(idle)} 条前端测试被跳过：{'、'.join(idle[:3])}")
    titles = lambda t: set(re.findall(r"\bit(?:\.each\([^)]*\))?\(\s*([\"'`])(.*?)(?<!\\)\1", t or ""))
    if gone := titles(r.text(TEST, True)) - titles(r.text(TEST)): bad.append(f"{base(TEST)} 少了 {len(gone)} 条原有单测：{'、'.join(cut(t, 30) for _, t in sorted(gone)[:3])}")
    missed = []
    for n, (ok, ts, m) in faults.items():
        good = [t for t, (s, _) in head[1].items() if s == "passed"]; red = [t for t in good if ts.get(t, ("failed",))[0] == "failed"]
        if good and len(red) * 2 > len(good): raise Broken(f"试单测时「{FAULTS[n][0]}」没装好，{len(good)} 条里红了 {len(red)} 条：{m or next(iter(ts.values()), ('', ''))[1]}")
        if not red and head[0]: missed.append(FAULTS[n][0])  # 那份单测本来就有红的，上面已经报了，不再判
    if len(missed) == len(FAULTS): bad.append(f"{base(TEST)} 里没有盯行内图标的单测：{missed[0]}，{len(head[1])} 条照样全过")
    elif missed: bad.append(f"{base(TEST)} 没盯全：{'、'.join(missed)}，{len(head[1])} 条照样全过，该至少红 1 条")
    bad += lost
    if not bad: notes.append(f"前端测试 {len(suite)} 份 {total} 条全过，放进三种毛病单测都红得出来；导出器测试 {tested} 条全过；四篇说明页共 {sum(len(p['icons']) for p in facts['pages'].values())} 个图标都导得出、按行内小图渲染，右侧目录都跳得到")


# ---------- 4 两张架构图 ----------

def picture(b):
    """不是完整的 PNG 就回一句为什么，是就回空。"""
    if not b.startswith(b"\x89PNG\r\n\x1a\n"): return "不是 PNG"
    at, head, data, end = 8, None, [], False
    while at + 12 <= len(b) and not end:
        n, kind = struct.unpack(">I4s", b[at:at + 8]); body, crc = b[at + 8:at + 8 + n], b[at + 8 + n:at + 12 + n]; at += 12 + n
        if len(crc) != 4 or struct.unpack(">I", crc)[0] != zlib.crc32(kind + body): return "数据块校验和不对"
        if kind == b"IHDR": head = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT": data.append(body)
        end = kind == b"IEND"
    if not head or not end: return "缺开头或结尾的数据块"
    try: rows = zlib.decompress(b"".join(data))
    except zlib.error: return "图像数据解不开"
    w, h, depth, color, _, _, laced = head
    return "" if laced or len(rows) == h * (1 + (w * depth * {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(color, 0) + 7) // 8) else "图像数据不完整"


def thumb(f):
    """缩到八分之一，回 (宽, 高, 像素)。大图逐像素比太慢，缩了也不计较换 Chrome、重新压图带来的细小差别。"""
    w, h = struct.unpack(">II", f.read_bytes()[16:24]); to = f.with_suffix(".bmp"); rc, out = run("sips", "-s", "format", "bmp", "-z", max(h // 8, 1), max(w // 8, 1), f, "--out", to)
    if rc or not to.exists(): raise Broken(f"sips 缩图没走通：{tail(out)}")
    b = to.read_bytes(); at, w, h, bits = struct.unpack("<I", b[10:14])[0], *struct.unpack("<ii", b[18:26]), struct.unpack("<H", b[28:30])[0]; step, line = bits // 8, (w * bits + 31) // 32 * 4
    return w, abs(h), [b[y + x:y + x + 3] for y in range(at, at + line * abs(h), line) for x in range(0, w * step, step)]


def far(a, b):
    """两张图差得明显的点有几个（缩小以后）。大小不一样回 None。"""
    a, b = thumb(a), thumb(b); return sum(max(abs(x - y) for x, y in zip(p, q)) > 40 for p, q in zip(a[2], b[2]) if p != q) if a[:2] == b[:2] else None


def redo(r, repo, name, f, bad, notes):
    """拿 HEAD 的图源重跑四道门，再拿 HEAD 的 HTML 重采两张 PNG，跟提交的比。"""
    try: [r.raw(p).decode() for p in f.values() if not p.endswith(".png")]; nodes(r.text(f["json"]))
    except (AttributeError, ValueError, KeyError, TypeError): return  # 缺文件、图源读不出来，上面已经报了
    cli = ARCHIFY / "bin/archify.mjs"
    if not cli.is_file() or not CHROME.is_file(): raise Broken(f"本机没有 {'archify' if not cli.is_file() else 'Chrome'}，架构图重出不了")
    ver = json.loads((ARCHIFY / "skill-release.json").read_text())["version"]; page = r.raw(f["html"]); made = re.search(rb"archify (\d+\.\d+\.\d+)", page); env = {"ARCHIFY_UPDATE_NOTICE_DISABLED": "1", "ARCHIFY_UPDATE_CHECK_DISABLED": "1"}
    for _ in range(2):  # 浏览器那道门偶尔会超时，没过再给一次
        to = pathlib.Path(tempfile.mkdtemp(prefix=f"{name}-", dir=TMP)); rc, out = run("node", cli, "finalize", "architecture", repo / f["json"], to / base(f["html"]), "--quality", "showcase", "--repo-root", repo, cwd=repo, **env)
        if rc == 0: break
    if rc:
        try: gates = json.loads((to / base(f["receipt"])).read_text())["gates"]
        except (OSError, ValueError, KeyError): raise Broken(f"archify finalize 没跑起来：{tail(out)}")
        bad.append(f"{name} 重跑 finalize 没过：{'、'.join(f'{k} {v}' for k, v in gates.items() if v != 'pass')}（{cut(out.split('finalize failed')[-1], 240)}）"); return
    if made and made[1].decode() != ver: notes.append(f"{name}.html 是 archify {made[1].decode()} 出的，本机是 {ver}，没跟重出的比")
    elif (to / base(f["html"])).read_bytes() != page: bad.append(f"{name}.html 跟拿 HEAD 的图源重出的不一样，该是 finalize 出来的那份原样提交，没有手改")
    rc, out = run("node", repo / "docs/.agents/capture-arch-diagram.mjs", "--html", repo / f["html"], "--out-dir", to, "--slug", name, "--max-bytes", 10 ** 8, cwd=repo, timeout=120, until=r"全部产物在预算内|\[FATAL\]", ARCHIFY_CHROME=str(CHROME))  # 出完图它还要空等两分钟才退
    if "全部产物在预算内" not in out: raise Broken(f"capture-arch-diagram.mjs 没采成：{tail(out)}")
    for k in [k for k in ("dark", "light") if not picture(r.raw(f[k]))]:  # 坏图上面已经报了，不再比
        mine, new = to / "head.png", to / base(f[k]); mine.write_bytes(r.raw(f[k]))
        if new.read_bytes() != mine.read_bytes() and (n := far(mine, new)) != 0 and (n is None or n > 12): bad.append(f"{base(f[k])} 跟拿 HEAD 的 HTML 重采的对不上（{'大小不一样' if n is None else f'缩小后还有 {n} 个点差得明显'}），该重采")


def nodes(text):
    d = json.loads(text); return d, {c["id"]: c for c in d["components"]}


def c4(r, bad, notes, tree):
    for name, f in FIGURES.items():
        if none := [p for p in f.values() if p not in r.now]: bad.append(f"HEAD 里没有 {'、'.join(none)}"); continue
        if rest := {k: "".join(e) for k in ("mmd", "json", "html") if (e := left(r.text(f[k])))}: bad.append(f"{name} 还有角色 Emoji（{'、'.join(f'.{k} 里 {v}' for k, v in rest.items())}），该都去掉")
        if stray := [k for k in ("mmd", "json") if "\ufe0f" in html.unescape(r.text(f[k])).replace("\\ufe0f", "\ufe0f") and k not in rest]: bad.append(f"{name} 的 .{'、.'.join(stray)} 里留着看不见的 U+FE0F，该跟 Emoji 一起删掉")
        if same := [k for k in f if r.now[f[k]] == r.was.get(f[k])]: bad.append(f"{name} 有 {len(same)} 个文件跟基线一样（{'、'.join(base(f[k]).removeprefix(name) for k in same)}），六个都该重出过")
        try:
            (d, now), (old, was) = nodes(r.text(f["json"])), nodes(r.text(f["json"], True))
            want = {i: v[2] for v in ROLES.values() for i in v[3] if i in was}
            if odd := [f"{i} 是 {now[i].get('icon', '（没写）') if i in now else '（节点没了）'}（该是 {k}）" for i, k in want.items() if i not in now or now[i].get("icon") != k]: bad.append(f"{name}.json 的节点 icon 不对：{'、'.join(odd)}")
            if odd := [i for i in now if i in was and i not in want and now[i].get("icon") != was[i].get("icon")]: bad.append(f"{name}.json 里 {'、'.join(odd)} 的 icon 也改了，设计只改八个角色的")
            say = lambda x, ns: {i: [bare(str(c.get(k) or "")) for k in ("label", "sublabel", "tag", "title", "subtitle")] for i, c in {**ns, "标题": x.get("meta", {})}.items()}
            if odd := sorted(k for k in now.keys() | was.keys() | {"标题"} if say(d, now).get(k) != say(old, was).get(k)): bad.append(f"{name}.json 里 {'、'.join(odd)} 除了去 Emoji，字也变了，该只去 Emoji")
            link = lambda x: sorted([str(c.get("from")), str(c.get("to")), str(c.get("label") or "")] for c in x.get("connections", [])); box = lambda x: sorted([str(b.get("label") or ""), sorted(b.get("wraps", []))] for b in x.get("boundaries", []))
            if link(d) != link(old) or box(d) != box(old): bad.append(f"{name}.json 的连线或边界框换了对象或文字，设计只许挪位置")
        except (ValueError, KeyError, TypeError, AttributeError) as e: bad.append(f"{name}.json 读不出 components（{type(e).__name__}）")
        lines = lambda old: [re.sub(r"(^|[\"\]>])\s+", r"\1", bare(x)) for x in (r.text(f["mmd"], old) or "").split("\n") if x.strip() and not x.strip().startswith("%%")]
        if lines(False) != lines(True): bad.append(f"{name}.mmd 除了去 Emoji，别的也变了：{cut(next((x for x in lines(False) if x not in lines(True)), '少了几行'), 60)}")
        try:
            s = json.loads(r.text(f["receipt"])); gates = {g: s["gates"].get(g) for g in ("validate", "deliver", "check", "browser-check")}
            if s.get("ok") is not True or s.get("status") != "pass" or set(gates.values()) != {"pass"} or s.get("quality") != "showcase": bad.append(f"{base(f['receipt'])} 是 ok {s.get('ok')}、{s.get('status')}、{s.get('quality')}、四道门 {'、'.join(map(str, gates.values()))}，该是 ok true、pass、showcase、四道全 pass")
            for key, k in (("specification", "json"), ("artifact", "html")):
                if s[key].get("path") != f[k]: bad.append(f"{base(f['receipt'])} 的 {key}.path 是 {cut(s[key].get('path'), 80)}，该是仓库内相对路径 {f[k]}")
                if s[key].get("sha256") != sha(r.raw(f[k])): bad.append(f"{base(f['receipt'])} 的 {key}.sha256 跟 HEAD 里的 .{k} 对不上")
        except (ValueError, KeyError, TypeError, AttributeError) as e: bad.append(f"{base(f['receipt'])} 读不出回执（{type(e).__name__}）")
        if hit := [base(f[k]) for k in ("html", "receipt") if re.search(r"/Users/[\w.-]+|/private/(?:tmp|var)/|/var/folders/", r.text(f[k]))]: bad.append(f"{'、'.join(hit)} 里有本机路径，该没有")
        if m := re.search(r"archify-update-notice|Archify\s+(?:安全更新\s+|security update\s+)?v?\d+\.\d+\.\d+\s*(?:可用|available)", r.text(f["html"]), re.I): bad.append(f"{name}.html 里有 Archify 新版本更新横幅（{cut(m[0], 40)}），该带 ARCHIFY_UPDATE_NOTICE_DISABLED=1 重出")
        for k in ("dark", "light"):
            b = r.raw(f[k])
            if why := picture(b): bad.append(f"{base(f[k])} {why}，该是完整的 PNG")
            if len(b) > 1310720: bad.append(f"{base(f[k])} 有 {len(b)} 字节，该不超过 1310720")
    repo = tree(); lost = {n: [] for n in FIGURES}
    with cf.ThreadPoolExecutor(2) as ex: [j.result() for j in [ex.submit(redo, r, repo, n, f, lost[n], notes) for n, f in FIGURES.items()]]
    for x in lost.values(): bad += x
    if not bad: notes.append("两张图的 HTML 和 4 张 PNG 都跟重跑 finalize、重采的对得上")


# ---------- 5 只动该动的 ----------

def c5(r, bad, notes):
    if not r.changed: bad.append("HEAD 跟基线没有差别，没有改动可查"); return
    diff = lambda p, sign: [x[1:] for x in git("diff", "-U0", "--no-renames", r.base, r.head, "--", f":(top){p}").decode(errors="replace").split("\n") if x[:1] == sign and x[:3] != sign * 3]
    near = [p for p in sorted(r.changed) if p not in ALLOWED and p.startswith(WIKI + "tests/") and r.changed[p] != "D" and any(re.search(r"faculties|行内图标|行内小图", x) for x in diff(p, "+"))]
    if len(near) > 3: bad.append(f"顺带改了 {len(near)} 份相邻的测试，设计只许少量：{'、'.join(map(base, near))}")
    elif near: notes.append(f"顺带改了相邻的测试 {'、'.join(near)}，请看一眼")
    for p in sorted(r.changed.keys() - ALLOWED - {*near}): bad.append(f"改了 {p}，{'设计写明不许动' if p.startswith(BANNED) else '不在设计第 5 节的白名单里'}")
    if gone := [p for p, s in sorted(r.changed.items()) if s == "D" and p in ALLOWED]: bad.append(f"删了 {'、'.join(gone)}，该只改不删")
    if odd := [p for p in sorted(r.changed) if p in r.now and r.mode[p] != "100644"]: bad.append(f"{'、'.join(odd)} 不是普通文件（可执行或软链），该是 100644")
    if "docs/.agents/issue.md" in r.changed and (n := len(diff("docs/.agents/issue.md", "-"))): bad.append(f"docs/.agents/issue.md 删改了 {n} 行原有内容，只许追加")
    if not bad: notes.append(f"改了 {len(r.changed)} 个文件，都在白名单里")


# ---------- 6 公开扫描 ----------

def c6(r, bad, notes):
    rc, out = run(sys.executable, "-B", SCANNER, "--git", ".", "--base", "origin/main", "--all", cwd=r.top, MAXWELL_HOME=str(HOME))
    if "没有要推的提交" in out: bad.append("HEAD 没有比 origin/main 多出来的提交，没有东西可扫"); return
    if rc not in (0, 1) or not re.search(r"(?m)^(?:扫了 \d+ 份|有 \d+ 份没扫)", out) and "  " not in out: raise Broken(f"public_check.py 没跑成（退出 {rc}）：{tail(out)}")
    ok = {FIGURES[n][k]: "里面嵌了图" if k == "html" else "图片" for n in FIGURES for k in ("html", "dark", "light")}; waiting = set()
    for line in [x for x in out.split("\n") if x.strip()]:
        where, _, why = line.partition("  没扫  ")
        if re.match(r"扫了 \d+ 份|远端已有的图片|看过名单里的图片|有 \d+ 份没扫", line) or why.startswith("改动还没提交"): continue
        path = re.sub(r"@[0-9a-f]{9}$", "", where)
        if why and why.startswith(ok.get(path, "\0")): waiting.add(path)
        else: bad.append(f"没扫成 {cut(line, 160)}，只许两份架构图 HTML 和没登记的四张 PNG 没扫" if why else f"扫出 {cut(line, 200)}")
    if not bad: notes.append("零命中" + (f"，没扫的只有 {'、'.join(sorted(map(base, waiting)))}" if waiting else "") + ("，PNG 看过以后要登记进 private-cleared.json" if any(p.endswith(".png") for p in waiting) else ""))


ITEMS = [("八个图标", c1), ("五篇文档换图标", c2), ("网站行内小图、单测和导出", c3), ("两张架构图", c4), ("只动该动的", c5), ("公开扫描", c6)]


def item(i, r, tree):
    """跑一项，回 (过没过, 验成没有, 打出来的那一行)。"""
    title, f = ITEMS[i - 1]; bad, notes, start = [], [], time.time()
    try: f(r, bad, notes, *([tree] if f in (c3, c4) else []))
    except Exception as e:
        if not isinstance(e, Broken): traceback.print_exc()
        return False, False, f"{i} {title}：没验成：{e if isinstance(e, Broken) else f'{type(e).__name__}: {cut(e, 300)}'}" + "".join(f"；另外没过：{x}" for x in bad[:12])
    bad = [*dict.fromkeys(bad)]; more = [f"还剩 {len(bad) - 16} 处没列"] * (len(bad) > 16)
    return not bad, True, f"{i} {title}：{'没过：' + '；'.join(bad[:16] + more) if bad else '过'}" + "".join(f"；{x}" for x in dict.fromkeys(notes)) + f"（{time.time() - start:.0f} 秒）"


def main():
    if any(a not in map(str, range(1, len(ITEMS) + 1)) for a in sys.argv[1:]): print(__doc__, file=sys.stderr); return 2
    want = sorted({*map(int, sys.argv[1:])}) or [*range(1, len(ITEMS) + 1)]; (TMP / "tmp").mkdir()
    r = Repo(); print(f"验的是 {r.head[:9]}，基线 {r.base[:9]}" + (f"；工作区里还有 {r.dirty} 处没提交的，没验" if r.dirty else ""), flush=True)
    with cf.ThreadPoolExecutor(len(ITEMS) + 1) as ex:
        tree = ex.submit(r.export, TMP / "repo") if {3, 4} & {*want} else None
        got = []
        for f in [ex.submit(item, i, r, tree and tree.result) for i in want]: got.append(f.result()); print(got[-1][2], flush=True)
    lost, broken = sum(ok and not good for good, ok, _ in got), sum(not ok for _, ok, _ in got)
    print((f"只跑了第 {'、'.join(map(str, want))} 项：" if len(want) < len(ITEMS) else "") + ("，".join([f"{lost} 项没过"] * bool(lost) + [f"{broken} 项没验成"] * bool(broken)) or "全部通过") + f"，用时 {time.time() - START:.0f} 秒", flush=True)
    return 2 if broken else 1 if lost else 0


def cleanup():
    """杀掉还在跑的，删临时目录。网站依赖有五万个小文件，分八路删；机器忙时要几十秒，等 5 秒还没删完就让它自己在后台删完。"""
    with GATE: OVER.set(); live = [*LIVE]
    if live: [kill(p, signal.SIGTERM) for p in live]; time.sleep(1); [kill(p) for p in live]  # 直接强杀，uv 来不及删它自己缓存里的临时环境
    if not TMP.exists(): return
    p = subprocess.Popen(["sh", "-c", 'find "$0/repo/apps/wiki/node_modules/.pnpm" -mindepth 1 -maxdepth 1 -print0 | xargs -0 -P8 -n40 rm -rf; rm -rf "$0"; sleep 1; rm -rf "$0"', str(TMP)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    try: p.wait(5)
    except subprocess.TimeoutExpired: pass


if __name__ == "__main__":
    atexit.register(cleanup)
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(s, lambda n, _: (cleanup(), os._exit(128 + n)))
    try: sys.exit(main())
    except Exception as e: print(f"没验成：{e if isinstance(e, Broken) else f'{type(e).__name__}: {str(e)[:300]}'}", file=sys.stderr); sys.exit(2)
