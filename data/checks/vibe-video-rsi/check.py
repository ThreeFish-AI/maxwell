"""vibe-video 十一处毛病的验收（走 rsi 改掉），外加回执、测试、只动该动的。在哪个工作区里跑就验哪个，只看已提交的 HEAD。

  (cd <vibe-video 工作区> && python3 -B check.py)          全过退出 0，有没过的退出 1，脚本自己跑不下去退出 2
  (cd <vibe-video 工作区> && python3 -B check.py 3 6 10)   只跑这几条

基线取 HEAD 跟 origin/main 的合并基点。要跑技能脚本的，把 HEAD 克隆到系统临时目录里跑，跑完就删；被验的工作区一个字不写，依赖也不往里装。
"""
import ast, collections, concurrent.futures as cf, difflib, functools, json, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, time, urllib.parse

HERE = pathlib.Path(__file__).resolve().parent
SCANNER = HERE.parents[2] / "skills/influence/scripts/public_check.py"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SLUG = "ThreeFish-AI/vibe-video"
SKELETON = "assets/video-skeleton/"
PKG, LOCK, SUBTITLE = SKELETON + "video/package.json.tmpl", SKELETON + "video/pnpm-lock.yaml", SKELETON + "video/src/components/Subtitle.tsx"
LEDGER, PLANNING = "docs/.agents/issue.md", "references/02-planning.md"
PIN_OLD, PIN_SEEN = "4.0.529", "4.0.552"  # 报毛病时模板钉的，和 registry 最新的
#: 适配档案 machine_checks 的那份依赖，探针和测试都在里面跑
UV = ["uv", "run", "--no-project", *(x for p in ("pytest", "numpy", "pillow", "mutagen", "soundfile") for x in ("--with", p)), "python", "-B"]
#: 会把 git、测试、扫描脚本指到别处去的环境变量一律不带
ENV = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "VIBE_VIDEO_", "PYTEST_", "PYTHON", "MAXWELL_"))}
ENV |= {"GIT_OPTIONAL_LOCKS": "0", "PYTHONDONTWRITEBYTECODE": "1"}
LIVE = set()


def stop_all(*_):
    for pid in list(LIVE):
        try: os.killpg(pid, signal.SIGTERM)
        except ProcessLookupError: pass


def sh(cmd, cwd=None, env=None, timeout=240):
    """跑一条命令 → (退出码, 输出)。超时连子进程一起停掉，退出码记 124。"""
    p = subprocess.Popen([str(c) for c in cmd], cwd=cwd, env=env or ENV, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True, errors="replace", start_new_session=True)
    LIVE.add(p.pid)
    try:
        out = p.communicate(timeout=timeout)[0]
        return p.returncode, out
    except subprocess.TimeoutExpired:
        for how in (signal.SIGTERM, signal.SIGKILL):  # 先让它自己收拾派出去的子进程
            os.killpg(p.pid, how)
            try: return 124, p.communicate(timeout=5)[0] + f"\n{timeout} 秒没跑完"
            except subprocess.TimeoutExpired: pass
        return 124, f"{timeout} 秒没跑完"
    finally: LIVE.discard(p.pid)


def brief(s, n=200):
    s = " ".join(str(s).split())
    return s if len(s) <= n else s[:n] + "…"


def last(out): return brief((out.strip().splitlines() or ["没有输出"])[-1], 170)


def ver(s): return tuple(map(int, re.findall(r"\d+", s)[:3]))


# ---------------- 内层：探针。主进程经 uv 派出去，在带依赖的解释器里跑，验的是克隆出来那份技能 ----------------

ZH = ["这是第一句，讲清楚今天要说什么。", "这是第二句，举 3 个例子。", "这是第三句，收个尾。"]
EN = ["This is line one.", "Line two gives 3 examples.", "Line three wraps it up."]
#: 往外够的几样是假的，跟 vibe-video 自己的 tests/gates.py 同一套：uv 透传，配音写一段两秒的空 MP3，渲染记下参数写个小文件
FAKE_UV = f"#!{sys.executable}\nimport os, sys\na = sys.argv[3:]\nwhile a[:1] == ['--with']: a = a[2:]\nos.execv(sys.executable, [sys.executable, *(x for x in a if x != 'python')])\n"
FAKE_REMOTION = '#!/bin/sh\necho "$*" >> "$FAKE_LOG.render"\nmkdir -p ../out && echo "$$ $(date)" > "$3"\n'
FAKE_EDGE = '''import os
class Communicate:
    def __init__(self, text, voice, rate="+0%"): self.text = text
    async def save(self, dst):
        with open(os.environ["FAKE_LOG"] + ".tts", "a", encoding="utf-8") as f: f.write(self.text + "\\n")
        with open(dst, "wb") as f: f.write((b"\\xff\\xf3\\x64\\xc4" + b"\\x00" * 140) * 84)
'''


def put(p, text): p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding="utf-8")


def exe(p, text): put(p, text); p.chmod(0o755)


def edit(p, old, new):
    s = p.read_text(encoding="utf-8")
    if not re.search(old, s): raise RuntimeError(f"{p.name} 换了写法，找不到 {old}")
    p.write_text(re.sub(old, lambda _: new, s, count=1), encoding="utf-8")


class Bench:
    """一个探针的临时场地：工作区和集都用被验那份技能的脚手架现建。"""
    def __init__(self, skill, root):
        self.skill, self.root = pathlib.Path(skill), pathlib.Path(root)
        shutil.rmtree(self.root, ignore_errors=True)
        exe(self.root / "bin/uv", FAKE_UV); exe(self.root / "bin/pnpm", "#!/bin/sh\nexit 0\n"); put(self.root / "lib/edge_tts.py", FAKE_EDGE)

    def run(self, script, *args, cwd=None, log="log"):
        env = ENV | {"PATH": f"{self.root / 'bin'}{os.pathsep}{ENV['PATH']}", "PYTHONPATH": str(self.root / "lib"), "FAKE_LOG": str(self.root / log),
                     "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull, "VIBE_VIDEO_HOME": str(self.skill),
                     "VIBE_VIDEO_TTS_STORE": str(self.root / "store"), "VIBE_VIDEO_DELIVER_ROOT": str(self.root / "archive")}
        return sh([sys.executable, "-B", self.skill / "scripts" / script, *args], cwd=cwd or self.root, env=env)

    def must(self, script, *args, **kw):
        rc, out = self.run(script, *args, **kw)
        if rc: raise RuntimeError(f"铺垫的一步没过：{script} {' '.join(str(a) for a in args[-4:])} 退出码 {rc}：{brief(out[-260:], 260)}")
        return out

    def git(self, ws, *args):
        rc, out = sh(["git", "-c", "user.name=x", "-c", "user.email=x@example.com", "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main", *args],
                     cwd=ws, env=ENV | {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull})
        if rc: raise RuntimeError(f"git {args[0]} 退出码 {rc}：{brief(out)}")
        return out

    def commit(self, ws, *only): self.git(ws, "add", "-A", *only); self.git(ws, "commit", "-qm", "x")

    def workspace(self, name="ws"): self.must("scaffold.py", "--init-workspace", self.root / name); return self.root / name

    def new(self, ws, slug, *extra): self.must("scaffold.py", slug, "--title", "验收集", *extra, cwd=ws); return ws / "episodes" / slug

    def register(self, ws, *eps):
        rows = [{"episode": i, "slug": e.name, "path": e.relative_to(ws).as_posix(), "title": "验收集", "cardSub": "示例 · 验收", "paper": {}} for i, e in enumerate(eps, 1)]
        put(ws / "series.json", json.dumps({"seriesList": [{"id": "demo", "title": "示例", "rule": "", "episodes": rows}]}, ensure_ascii=False))

    def episode(self, slug="ep1", en=False):
        """一集：三句旁白，分镜和场景都齐，build 得过。→ (工作区, 集目录)"""
        ws = self.workspace(); flat = self.new(ws, slug); ep = ws / "episodes/demo" / slug
        ep.parent.mkdir(); flat.rename(ep); self.register(ws, ep)
        put(ep / "README.md", "# 验收集\n")  # 模板那份带着第 3 处的链接，别让它串到别的探针里
        edit(ep / "pipeline.toml", r"(?m)^target_minutes = .*", "target_minutes = [0.0, 2.0]" + ('\nlangs = ["zh", "en"]' if en else ""))
        put(ep / "script/planning.md", "成本档位: 正集\n\n## 定位表\n")
        for name, lines in (("narration.md", ZH), *([("narration.en.md", EN)] if en else [])):
            put(ep / "script" / name, "## P0 开场\n\n" + "".join(f"- [p0-0{i}] {x}\n" for i, x in enumerate(lines, 1)))
        put(ep / "script/storyboard.md", "| 镜号 | 句区间 | 画面 | 动效 |\n| --- | --- | --- | --- |\n| 0-A | p0-01..p0-03 | 词卡错峰入场 | FadeUp |\n")
        shutil.copy(self.skill / "assets/quickstart/P0.tsx", ep / "video/src/scenes/P0.tsx")
        slot = "React.FC<{scene: SceneRange}>> = {\n"
        edit(ep / "video/src/Main.tsx", re.escape(slot), slot + "  P0: P0,\n"); edit(ep / "video/src/Main.tsx", r"\A", "import {P0} from './scenes/P0';\n")
        exe(ep / "video/node_modules/.bin/remotion", FAKE_REMOTION); exe(ep / "video/node_modules/.bin/tsc", "#!/bin/sh\n")
        self.must("pipeline.py", "--project", ep, "build", cwd=ws)
        return ws, ep

    def series(self, ws, *args):
        """check_series.py → (退出码, 每行)。没跑到汇总那行就算没跑完，不能当成没有 FAIL。"""
        rc, out = self.run("check_series.py", *args, cwd=ws)
        if not re.search(r"FAIL \d+ · WARN \d+", out): raise RuntimeError(f"check_series.py 没跑完（退出码 {rc}）：{last(out)}")
        return rc, [ln.strip() for ln in out.splitlines()]


def install(video):
    """真装依赖（装在临时的集里），顺带验了锁文件和 package.json 对得上。"""
    shutil.rmtree(video / "node_modules", ignore_errors=True)
    rc, out = sh(["pnpm", "install", "--frozen-lockfile", "--ignore-scripts", "--prefer-offline", "--reporter=append-only"], cwd=video)
    if rc: raise RuntimeError(f"照模板的锁文件装不上依赖（退出码 {rc}）：{brief(out[-300:], 300)}")


# 每个探针 → ({记号: 看到了什么}, 说明)。记号是给「换回基线看测试红不红」认毛病用的，「护栏」是修过头了

def p1(b):
    ws, ep = b.episode(); (ep / "script/storyboard.md").unlink(); bad = {}
    rc, out = b.run("check_script.py", "--project", ep, "--term-density", "--terms", "例子", cwd=ws)
    line = next((ln.strip() for ln in out.splitlines() if "术语密度" in ln), "")
    if rc or not line: bad["密度"] = f"没有 storyboard.md 的新集上跑 check_script.py --term-density，退出码 {rc}：{re.sub(r'/\S*/(?=script/)', '', last(out))}"
    if not b.run("check_script.py", "--project", ep, cwd=ws)[0]: bad["护栏"] = "不带 --term-density 的完整内容门，没有分镜也放行了（退出码 0）"
    return bad, [f"没有分镜，退出码 {rc}，「{line}」；完整内容门照旧要分镜"]


def p3(b):
    ws, bad, notes = b.workspace(), {}, []
    eps = [b.new(ws, "bornrm"), b.new(ws, "bornhf", "--engine", "hyperframes")]
    b.register(ws, *eps); b.git(ws, "init", "-q"); put(ws / ".git/info/exclude", "series.json\n"); b.commit(ws)  # series.json 在盘上、不入库
    def rule5(): return [ln for ln in b.series(ws)[1] if "规则5" in ln and re.search(r"/born(rm|hf)/", ln)]
    for where in ("刚建出来", "挪进系列子文件夹以后"):
        if where != "刚建出来":
            (ws / "episodes/demo").mkdir(); eps = [e.rename(ws / "episodes/demo" / e.name) for e in eps]; b.register(ws, *eps)
        rows = rule5(); fails = [x for x in rows if x.startswith("FAIL")]
        if fails: bad[where] = f"{where}，规则 5 对新集 FAIL {len(fails)}：{'；'.join(brief(x, 120) for x in fails)}"
        notes.append(f"{where} FAIL {len(fails)}、WARN {len(rows) - len(fails)}")
    put(eps[0] / "README.md", "[坏链](./nope.md)\n")
    if not any("nope.md" in x and x.startswith("FAIL") for x in rule5()): bad["护栏"] = "真的死链 ./nope.md 规则 5 也不报了"
    return bad, ["Remotion 和 HyperFrames 两种骨架各一集：" + "，".join(notes)]


def p4(b):
    """只在模板升了级的时候跑：照新锁文件真装、类型检查、用本机 Chrome 真渲一帧。"""
    from PIL import Image
    ws, ep = b.episode(); video, png = ep / "video", b.root / "still.png"
    b.must("pipeline.py", "--project", ep, "approve", "script", "--said", "可以", cwd=ws); b.must("pipeline.py", "--project", ep, "tts", cwd=ws)
    install(video)
    rc, out = sh(["node_modules/.bin/tsc", "--noEmit"], cwd=video)
    if rc: return {"类型": f"升级后 tsc --noEmit 退出码 {rc}：{brief(out, 260)}"}, []
    rc, out = sh(["node_modules/.bin/remotion", "still", "Main", png, "--frame=100", f"--browser-executable={CHROME}", "--chrome-mode=chrome-for-testing", "--log=error"], cwd=video)
    if rc or not png.is_file(): return {"渲染": f"升级后渲一帧失败，退出码 {rc}：{brief(out[-260:], 260)}"}, []
    im = Image.open(png).convert("L"); lo, hi = im.getextrema()
    if im.size != (1920, 1080) or hi - lo < 60: return {"渲染": f"升级后渲出来的一帧不对：{im.size}，亮度 {lo} 到 {hi}"}, []
    return {}, ["照新锁文件装得上，tsc 过，用本机 Chrome 真渲了一帧（整片的渲染回归没跑）"]


def p5(b):
    #: 配完音、渲完会落的东西
    made = ("out/draft.mp4", "out/final.en.mp4", "out/draft.src.json", "out/frames/p0-01.png", "video/public/audio/manifest.json",
            "video/public/audio/p0-01.mp3", "video/public/audio/p0-01.sha", "video/public/audio/en/p0-01.mp3")
    bad, notes = {}, []
    for name, ignore in (("工具新建的工作区", None), ("没有那份忽略规则的老工作区", "node_modules/\n")):
        ws = b.workspace("made" if ignore is None else "old")
        if ignore: put(ws / ".gitignore", ignore)
        b.git(ws, "init", "-q"); b.commit(ws)
        for slug, extra in (("freshrm", []), ("freshhf", ["--engine", "hyperframes"])):
            ep = b.new(ws, slug, *extra); keep = [p for p in ep.rglob("*") if p.is_file()]
            for a in made: put(ep / a, "x")
            seen = {ws / ln[3:] for ln in b.git(ws, "-c", "core.quotepath=off", "status", "--porcelain", "-uall").splitlines() if ln.startswith("?? ")}
            loose, hidden = [a for a in made if ep / a in seen], [p.relative_to(ep).as_posix() for p in keep if p not in seen]
            if loose: bad.setdefault(name, f"{name}里建的集，产物没被忽略，git status 里看得见 {len(loose)}/{len(made)} 件：{'、'.join(loose[:4])}")
            if hidden: bad["护栏"] = f"{name}里脚手架建的文件也被忽略了，进不了库：{'、'.join(hidden[:4])}"
            notes.append(f"{name}{'（HyperFrames）' if extra else ''} {len(made) - len(loose)}/{len(made)}")
    return bad, ["被忽略的产物：" + "，".join(notes)]


#: 真的 Subtitle.tsx、真 React、真 fitText，只把 useCurrentFrame 钉在第 10 帧。每句量：折成几行，按 30 px 排一行放不放得下
ENTRY = """import React from 'react';
import {createRoot} from 'react-dom/client';
import {flushSync} from 'react-dom';
import {Subtitle} from '../src/components/Subtitle';
import {LangProvider} from '../src/i18n';
const zh = '智能体每转一圈都会先看一眼任务清单再决定下一步要调用哪个工具然后把结果写回上下文里继续往下走直到清单清空为止才停下来交活';
const en = 'the agent loop reads the task list picks one tool runs it and writes the result back before it decides whether to stop or keep going until every item is done'.split(' ');
const rows: any[] = [], out = document.getElementById('out')!;
const width = (n: Node) => { const r = document.createRange(); r.selectNodeContents(n); return r; };
function probe(lang: any, n: number, text: string) {
  const host = document.createElement('div'); host.style.cssText = 'position:absolute;left:0;top:0;width:1920px;height:1080px'; document.body.appendChild(host);
  const root = createRoot(host), s: any = {id: 'p0-01', scene: 'P0', text, beatStart: true, durationSec: 2, from: 0, durationInFrames: 60};
  flushSync(() => root.render(<LangProvider lang={lang}><Subtitle timed={[s]} /></LangProvider>));
  const node = document.createTreeWalker(host, NodeFilter.SHOW_TEXT).nextNode()!, box = node.parentElement!, cs: any = getComputedStyle(box);
  const lines = new Set(Array.from(width(node).getClientRects()).map((x) => Math.round(x.top))).size;
  const limit = (parseFloat(cs.maxWidth) || 1600) - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight);
  const row = {lang, n, lines, ws: cs.whiteSpace, style: cs.textWrapStyle, fill: 0};
  box.style.cssText += ';max-width:none;white-space:nowrap;font-size:30px'; row.fill = width(node).getBoundingClientRect().width / limit;
  rows.push(row); root.unmount(); host.remove();
}
try {
  for (let n = 20; n <= 50; n++) probe('zh', n, zh.slice(0, n));
  for (let n = 6; n <= en.length; n++) probe('en', n, en.slice(0, n).join(' ') + '.');
  out.textContent = 'RESULT ' + JSON.stringify(rows);
} catch (e) { out.textContent = 'RESULT ' + JSON.stringify({error: String(e)}); }
"""


def p6(b):
    _, ep = b.episode(); video = ep / "video"; install(video)
    put(video / "vv/entry.tsx", ENTRY); put(video / "vv/shim.js", "export * from '../node_modules/remotion';\nexport const useCurrentFrame = () => 10;\n")
    put(video / "vv/page.html", '<!doctype html><meta charset="utf-8"><style>*{box-sizing:border-box}</style><pre id="out"></pre><script src="b.js"></script>')
    esbuild = next((video / "node_modules/.pnpm").glob("esbuild@*/node_modules/esbuild/bin/esbuild"))
    rc, out = sh([esbuild, "vv/entry.tsx", "--bundle", "--format=iife", "--jsx=automatic", '--define:process.env.NODE_ENV="production"', "--alias:remotion=./vv/shim.js", "--outfile=vv/b.js"], cwd=video)
    if rc: raise RuntimeError(f"字幕组件打包不了：{brief(out, 300)}")
    for _ in range(3):  # 无头 Chrome 偶尔空着手回来
        rc, out = sh([CHROME, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", f"--user-data-dir={b.root / 'chrome'}",
                      "--allow-file-access-from-files", "--virtual-time-budget=5000", "--dump-dom", (video / "vv/page.html").as_uri()], timeout=45)
        if m := re.search(r'<pre id="out">RESULT (.*?)</pre>', out, re.S): break
    else: raise RuntimeError(f"无头 Chrome 没量出结果（退出码 {rc}）：{last(out)}")
    rows = json.loads(m.group(1))
    if isinstance(rows, dict): raise RuntimeError(f"字幕组件在页里报错：{rows['error']}")
    one, two = [r for r in rows if r["fill"] <= .99], [r for r in rows if r["fill"] >= 1.01]
    wrong, lost, bad = [r for r in one if r["lines"] != 1], [r for r in two if r["lines"] < 2 or r["style"] != "balance"], {}
    if wrong:
        span = "，".join(f"{name} {min(ns)} 到 {max(ns)} {unit}的 {len(ns)} 句" for lang, name, unit in (("zh", "中文", "字"), ("en", "英文", "词")) if (ns := [r["n"] for r in wrong if r["lang"] == lang]))
        bad["单行"] = f"一行放得下的 {len(one)} 句里有 {len(wrong)} 句折行（{span}），算出来的 white-space 是 {wrong[0]['ws']}"
    if lost: bad["护栏"] = f"一行放不下的 {len(two)} 句英文里有 {len(lost)} 句没按两行均衡断（{lost[0]['lines']} 行，text-wrap-style {lost[0]['style']}）"
    return bad, [f"真组件、真 React 在无头 Chrome 里量了 {len(rows)} 句：该一行的 {len(one)} 句折了 {len(wrong)} 句，该两行的 {len(two)} 句断错 {len(lost)} 句"]


def p7(b):
    ws, ep = b.episode(en=True)
    rows = ["// 验收探针", "const a1 = a.word('p0-01', '两个版本', 'two versions');", 'const a2 = a.word("p0-02", "收尾标记", "stop marker");',
            "const a3 = a.word('p0-03', {zh: '两个版本', en: 'two versions'});", "const a4 = '这行没翻译';"]
    put(ep / "video/src/scenes/VvProbe.tsx", "\n".join(rows) + "\n")
    rc, out = b.run("check_script.py", "--project", ep, "--lang", "en", "--check-scenes", cwd=ws)
    if "画面 i18n 扫描" not in out: raise RuntimeError(f"未翻译扫描没跑起来（退出码 {rc}）：{last(out)}")
    hit, bad = {int(n) for n in re.findall(r"VvProbe\.tsx:(\d+) ", out)}, {}
    if wrong := sorted(hit - {5}): bad["锚"] = "有英文的锚还被报成没翻译：" + "、".join(f"`{rows[n - 1]}`" for n in wrong)
    if 5 not in hit: bad["护栏"] = f"真没翻译的 `{rows[4]}` 不报了"
    return bad, ["位置参数（单双引号）和 {zh, en} 键值都不报，真没翻译的照报"]


def p8(b):
    ws, ep = b.episode(en=True); bad, notes = {}, []
    def step(log, *args):
        """→ 退出码、这一次真跑了哪些语言、输出。配音和渲染看假工具的流水账，交付看它回显的命令。"""
        rc, out = b.run("pipeline.py", "--project", ep, *args, cwd=ws, log=log); ran = []
        for kind, lang in (("tts", lambda x: "en" if x in EN else "zh"), ("render", lambda x: "en" if '"lang":"en"' in x else "zh")):
            if (p := b.root / f"{log}.{kind}").exists(): ran += [lang(x) for x in p.read_text(encoding="utf-8").splitlines()]
        ran += [m.group(1) for ln in out.splitlines() if ln.startswith("$ ") and (m := re.search(r"deliver\.py .*--lang (\w+)", ln))]
        return rc, sorted(set(ran)), out
    def fill(*args): b.must("pipeline.py", "--project", ep, *args, cwd=ws, log="fill")
    for lang in ("zh", "en"): fill("approve", "script", "--said", "可以", "--lang", lang)
    for cmd in (["tts"], ["render"], ["deliver", "--dry-run"]):
        for label, extra, want in (("不写 --lang", [], ["zh"]), ("--lang en", ["--lang", "en"], ["en"])):
            rc, ran, out = step(f"{cmd[0]}{len(extra)}", *cmd, *extra)
            if rc or ran != want: bad[cmd[0] if not extra else "护栏"] = f"{cmd[0]} {label}：退出码 {rc}，{'跑了 ' + '、'.join(ran) if ran else '一种语言都没跑'}，该只跑 {want[0]}" + (f"（{brief(re.sub('^.*error: ', '', last(out)), 75)}）" if rc else "")
        for lang in ("zh", "en"):  # 把两种语言都补齐，下一条命令才有东西可跑
            fill(*cmd, "--lang", lang)
            if cmd == ["render"]: fill("approve", "draft", "--said", "出终版", "--lang", lang); fill("render", "--final", "--lang", lang)
    return bad, ["tts、render、deliver 不写 --lang 都只跑 zh，写 --lang en 都只跑 en（假配音、假渲染）"]


def p9(b):
    ws, a = b.episode("ep-a"); z = a.with_name("ep-z"); shutil.copytree(a, z); b.register(ws, a, z); bad = {}
    edit(z / "pipeline.toml", r'(?m)^slug = ".*"', 'slug = "ep-z"')
    edit(z / "video/src/index.ts", r"\Z", "\n// 故意的漂移\n"); put(z / "README.md", "[坏链](./nope.md)\n")
    def about(lines): return [ln.strip() for ln in lines if "ep-z" in ln and re.match(r"\s*(FAIL|WARN|DRIFT|STALE|ENGINE|TOML|缺失)", ln)]
    def skeleton(*args): rc, out = b.run("verify_skeleton.py", "--strict", *args, cwd=ws); return rc, out.splitlines()
    for name, run in (("verify_skeleton", skeleton), ("check_series", lambda *args: b.series(ws, *args))):
        (ra, la), (rz, lz), (rw, lw) = run("--project", a), run("--project", z), run()
        if ra or about(la): bad[name] = f"{name}.py --project ep-a 退出码 {ra}，" + (f"报的是另一集：{brief(about(la)[0], 110)}" if about(la) else re.sub(r"/\S*/", "", last("\n".join(la))))
        elif not (rz == 1 and about(lz)): bad[name] = f"{name}.py --project ep-z 退出码 {rz}，没拦下它自己的毛病：{last(chr(10).join(lz))}"
        if not (rw == 1 and about(lw)): bad["护栏"] = f"{name}.py 不带 --project 退出码 {rw}，不再查全工作区"
    ghost = [f"{n} {b.run(f'{n}.py', '--project', ws / 'episodes/demo/ghost', cwd=ws)[0]}" for n in ("verify_skeleton", "check_series")]
    return bad, [f"两集的工作区里只查点到的那集，不带 --project 照旧查全部；点一个不存在的集，退出码 {'、'.join(ghost)}"]


def p10(b):
    ws, ep = b.episode(); b.git(ws, "init", "-q"); b.commit(ws); (ep / "empty").mkdir(); put(ep / "local.md", "x")
    put(ep / "README.md", "[带斜杠](./video/src/scenes/) [不带斜杠](./video/src/scenes) [空目录](./empty/) [没入库的文件](./local.md)\n")
    rows, bad = [x for x in b.series(ws)[1] if "规则5" in x and "ep1/README.md" in x], {}
    if dirs := [x for x in rows if "video/src/scenes" in x]: bad["目录"] = f"指向目录的链接还在报：{'；'.join(brief(x, 110) for x in dirs)}"
    if not any("local.md" in x for x in rows): bad["护栏"] = "没入库的文件 ./local.md 也不报了，留盘假绿没人拦"
    return bad, [f"有入库文件的目录，带不带斜杠都不报；没入库的文件照报；空目录{'照报' if any('./empty/' in x for x in rows) else '不报'}"]


def p11(b):
    from PIL import Image, ImageDraw
    ws, ep = b.episode(); im = Image.new("RGB", (1920, 1080), (14, 17, 22)); ImageDraw.Draw(im).rectangle((400, 300, 1500, 700), fill=(200, 210, 220)); im.save(b.root / "frame.png")
    exe(b.root / "bin/pnpm", f"#!/bin/sh\nfor a in \"$@\"; do last=\"$a\"; done\ncase \"$*\" in *ffmpeg*) cp '{b.root / 'frame.png'}' \"$last\";; esac\n")  # 假抽帧，真落一张图
    put(ep / "out/draft.mp4", "x")
    put(ep / "video/public/audio/manifest.json", json.dumps([{"id": f"p0-0{i}", "scene": "P0", "text": t, "beatStart": i == 1, "durationSec": 2.0} for i, t in enumerate(ZH, 1)]))
    direct, piped, bad = ("qa_frames.py", "--project", ep, "--check", "out/draft.mp4"), ("pipeline.py", "--project", ep, "qa", "--video", "out/draft.mp4", "--check"), {}
    for name, args in (("句 id 不认识", (*direct, "zz-99")), ("没有这一幕", (*direct, "--scene", "P9")), ("经 pipeline.py", (*piped, "zz-99"))):
        rc, out = b.run(*args, cwd=ws)
        if not rc: bad[name] = f"{name}，一帧没抽，退出码 0：「{'」「'.join(ln.strip() for ln in out.splitlines() if '跳过' in ln or '自动体检' in ln)}」"
    for args in ((*direct, "p0-01"), (*piped, "p0-01")):
        rc, out = b.run(*args, cwd=ws)
        if rc or "自动体检" not in out: bad["护栏"] = f"认识的句子抽到了帧，体检也不过了（退出码 {rc}）：{last(out)}"
    return bad, ["三种零抽帧都报错退出，抽到帧的照旧退出码 0"]


PROBES = {1: p1, 3: p3, 4: p4, 5: p5, 6: p6, 7: p7, 8: p8, 9: p9, 10: p10, 11: p11}


def inner(argv):
    """uv 派出来的子进程入口：argv = 探针号、技能目录、工作目录。结果打一行 JSON。"""
    signal.signal(signal.SIGTERM, lambda *_: (stop_all(), os._exit(143)))
    try: bad, notes = PROBES[int(argv[0])](Bench(argv[1], argv[2]))
    except Exception as e: bad, notes = {"出错": f"探针没跑下来：{brief(e, 320)}"}, []
    print("RESULT " + json.dumps([bad, notes], ensure_ascii=False))


def probe(n, skill, work):
    rc, out = sh([*UV, "-c", f"import sys; sys.path.insert(0, {str(HERE)!r}); import check; check.inner(sys.argv[1:])", n, skill, work], cwd=HERE, timeout=280)
    m = re.search(r"(?m)^RESULT (.*)$", out)
    return json.loads(m.group(1)) if m else ({"出错": f"探针起不来（退出码 {rc}）：{brief(out[-300:], 300)}"}, [])


# ---------------- 外层：读被验的工作区（只读），跑测试，查 GitHub ----------------

def git(*args, cwd=None):
    p = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=cwd, env=ENV, capture_output=True, text=True, errors="replace")
    if p.returncode: raise RuntimeError(f"git {args[0]} 退出码 {p.returncode}：{brief(p.stderr)}")
    return p.stdout


class Repo:
    """被验的工作区，只看已提交的 HEAD；基线是 HEAD 跟 origin/main 的合并基点。"""
    def __init__(self):
        self.root = pathlib.Path(git("rev-parse", "--show-toplevel").strip())
        self.slug = re.search(r"([^/:]+/[^/]+?)(\.git)?/?$", git("remote", "get-url", "origin").strip())[1]
        if self.slug.lower() != SLUG.lower(): raise RuntimeError(f"这里的 origin 是 {self.slug}，要在 {SLUG} 的工作区里跑")
        self.head, self.branch = git("rev-parse", "HEAD").strip(), git("branch", "--show-current").strip() or "游离的 HEAD"
        self.base = git("merge-base", "HEAD", "origin/main").strip()
        self.commits = git("rev-list", "--reverse", f"{self.base}..HEAD").split()
        self.dirty = len(git("status", "--porcelain", cwd=self.root).splitlines())
        out = git("diff", "--name-status", "-z", "--no-renames", self.base, self.head).split("\0")
        self.changed = dict(zip(out[1::2], out[::2]))
        self.files = {rev: set(git("ls-tree", "-r", "-z", "--name-only", "--full-tree", rev).split("\0")) for rev in (self.base, self.head)}

    def text(self, path, rev=None):
        rev = rev or self.head
        return git("show", f"{rev}:{path}", cwd=self.root) if path in self.files[rev] else None

    def added(self, path):
        """新增或改写的行：[(行号, 内容)]。"""
        old, new = ((self.text(path, rev) or "").splitlines() for rev in (self.base, self.head))
        return [(j + 1, new[j]) for op, _, _, a, b in difflib.SequenceMatcher(None, old, new, False).get_opcodes() if op != "equal" for j in range(a, b)]


def gh(*args):
    p = subprocess.run(["gh", *args], env=ENV, capture_output=True, text=True, errors="replace", timeout=60)
    if p.returncode: raise RuntimeError(f"gh {args[0]} {args[1][:60]} 退出码 {p.returncode}：{brief(p.stderr)}")
    return json.loads(p.stdout)


def find_pr(r):
    if not r.commits: return None
    rows = gh("pr", "list", "-R", SLUG, "--state", "open", "--limit", "100", "--json", "number,title,body,baseRefName,headRefName,headRefOid")
    return next((p for p in rows if p["headRefName"] == r.branch or p["headRefOid"] == r.head), None)


def activity(ref):
    """GitHub 记的推送流水：谁往这个分支直接推过、强推过。"""
    return gh("api", f"repos/{SLUG}/activity?per_page=100&ref=" + urllib.parse.quote(f"refs/heads/{ref}", safe=""))


def pytest(cwd, *args): return sh([*UV, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", "-rfE", *args], cwd=cwd, timeout=290)


def suite(pool, skill): return [(ids, pool.submit(pytest, skill, *ids)) for ids in split(skill)]


def split(skill, n=16):
    """全部用例切成 n 份轮着跑，重的排前面。单个用例多重，按「文件大小除以用例数」估。"""
    rc, out = pytest(skill, "--collect-only", "tests")
    ids = [ln for ln in out.splitlines() if re.match(r"tests/\S+\.py::", ln)]
    if rc or not ids: raise RuntimeError(f"测试收集不了（退出码 {rc}）：{brief(out[-300:], 300)}")
    count = collections.Counter(i.split("::")[0] for i in ids)
    cost = {f: (skill / f).stat().st_size / k for f, k in count.items()}
    parts = [[0, k, []] for k in range(n)]
    for i in sorted(ids, key=lambda i: -cost[i.split("::")[0]]):
        p = min(parts); p[0] += cost[i.split("::")[0]]; p[2].append(i)
    return [p[2] for p in parts if p[2]]


#: 要求「有测试」的几处：毛病在哪个文件（目录）里，盯它的用例里该出现什么。9 和 10 改的是同一个文件，靠这个分开
PINS = {6: [(SKELETON + "video/src/", "subtitle|text-?wrap|nowrap|white-?space")], 8: [("scripts/pipeline.py", "lang")], 11: [("scripts/qa_frames.py", "qa|check|frame|帧")],
        9: [("scripts/verify_skeleton.py", "project"), ("scripts/check_series.py", "--project|project=")],
        10: [("scripts/check_series.py", r"\A(?!.*(--project|project=)).*(目录|director|is_dir|dirs?\b)")]}


def touched(r):
    """改动里新增或改写的 pytest 用例 → {用例: 源码}。只动了用例外面的数据或夹具，就算整份文件。"""
    found = {}
    for path, how in r.changed.items():
        if how == "D" or not re.search(r"(^|/)test_[^/]*\.py$", path): continue
        src = r.text(path); rows, new = src.splitlines(), {i for i, _ in r.added(path)}; every, hit = {}, {}
        def walk(node, prefix):
            for x in node.body:
                if isinstance(x, ast.ClassDef): walk(x, f"{prefix}::{x.name}")
                elif isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x.name.startswith("test"):
                    a = min([x.lineno, *(d.lineno for d in x.decorator_list)]); every[f"{prefix}::{x.name}"] = "\n".join(rows[a - 1:x.end_lineno])
                    if new & set(range(a, x.end_lineno + 1)): hit[f"{prefix}::{x.name}"] = every[f"{prefix}::{x.name}"]
        walk(ast.parse(src), path); found |= hit or every
    return found


def pinned(r, skill, tmp, n):
    """测试盯没盯住：只把毛病所在的那个文件换回基线，改动过的用例里该有针对它的变红。"""
    code, notes = [p for p in r.changed if p.startswith(("scripts/", "assets/")) and ".test." not in p], []
    tests = touched(r); units = [p for p, how in r.changed.items() if n == 6 and how != "D" and p.endswith(".test.ts")]
    if not tests and not units: return ["改动里没有新增或改写任何测试，这一处要有测试"], []
    for k, (path, word) in enumerate(PINS[n]):
        rev = tmp / f"back{n}-{k}"; shutil.copytree(skill, rev, ignore=shutil.ignore_patterns(".git"))
        for f in [p for p in code if p.startswith(path)] or code:
            if f in r.files[r.base]: put(rev / f, r.text(f, r.base))
            else: (rev / f).unlink()
        rc, out = pytest(rev, *tests) if tests else (5, ""); red = [ln.split(" ", 1)[1] for ln in out.splitlines() if ln.startswith(("FAILED ", "ERROR "))]
        hit = [t.split("::")[-1] for t, src in tests.items() if re.search(word, src, re.I | re.S) and any(re.match(re.escape(t) + r"(\[| |$)", x) or x.split(" ")[0] == t.split("::")[0] for x in red)]
        hit += [u.split("/")[-1] for u in units if re.search(word, r.text(u), re.I) and not sh(["node", "--test", u], cwd=skill)[0] and sh(["node", "--test", u], cwd=rev)[0]]
        if not hit: return [f"把 {path} 换回基线，改动过的 {len(tests) + len(units)} 条测试红了 {len(red)} 条，没有一条是盯这一处的"], []
        notes.append(f"{path.strip('/').split('/')[-1]} 换回基线，{hit[0]} 会红")
    return [], notes


def probed(r, skill, tmp, n):
    if n == 4 and pins_of(r) == [PIN_OLD]: return [], []  # 没升级，用不着真装真渲
    bad, notes = probe(n, skill, tmp / f"p{n}")
    if bad or n not in PINS: return list(bad.values()), notes
    more, seen = pinned(r, skill, tmp, n)
    return more, notes + seen


def c2(r):
    text, bad, notes = r.text(PLANNING) or "", [], []
    rows = [re.sub(r"\s+", " ", m) for m in re.findall(r"(?m)^.*生产管线.*(?:\n[ \t]{2,}\S.*)*", text)]
    if not rows: bad.append(f"{PLANNING} 里找不到「生产管线」这一项：要求该留着，只是不再只认 Mermaid")
    for row in rows:
        if not re.search("mermaid", row, re.I) or re.search(r"(不|别|禁|勿|免|非)[^，。；]{0,10}mermaid", row, re.I): notes.append(f"「{brief(row, 110)}」")
        elif re.search(r"表格|列表|archify|ascii|文字|文本|图片|svg|png|或", row, re.I): notes.append(f"还把 Mermaid 列作一种选择，合不合总纲要人看一眼：「{brief(row, 110)}」")
        else: bad.append(f"02 还只认 Mermaid：「{brief(row, 110)}」")
    if "```mermaid" in text: bad.append("02 里有 mermaid 代码块")
    return bad, notes


def pins_of(r): return sorted({v for k, v in json.loads(r.text(PKG))["dependencies"].items() if k == "remotion" or k.startswith("@remotion/")})


def c4(r, pr, trial):
    """升上去并验过，或者在模板里写明为什么钉旧版、怎么升。trial 是升了级才真装真渲的那个探针。"""
    (bad, notes), pins, told = trial.result(), pins_of(r), (pr or {}).get("body", "") + "\n".join(x for _, x in r.added(LEDGER))
    if len(pins) != 1: return [f"模板里 Remotion 几个包的版本不齐：{'、'.join(pins)}"], []
    if pins != [PIN_OLD]:
        if ver(pins[0]) < ver(PIN_SEEN): bad = [*bad, f"升到 {pins[0]}，比报毛病时 registry 最新的 {PIN_SEEN} 还旧"]
        if pins[0] not in told: bad = [*bad, f"PR 正文和台账都没写升到了 {pins[0]}"]
        return bad, [f"升到 {pins[0]}", *notes]
    for path in r.changed:
        if not path.startswith((SKELETON, "scripts/scaffold.py")) or path == LOCK: continue
        text = " ".join(x.strip() for _, x in r.added(path))
        if re.search(r"remotion|4\.0\.529", text, re.I) and re.search(r"因为|原因|为什么|由于|暂不|先不|不跟|没跟|不升|没升|钉在|停在", text) and re.search(r"npm view|pnpm|skeleton\.drift|重锁|步骤", text):
            if not re.search(r"remotion", told, re.I): return ["模板里写了为什么钉旧版，PR 正文和台账却没提 Remotion 走的是哪种"], []
            return [], [f"没升，{path} 里写了原因和步骤，写得对不对要人看：「{brief(text, 260)}」"]
    return [f"模板还钉 {PIN_OLD}，{SKELETON} 和 scaffold.py 的新增行里也没写为什么钉旧版、怎么升"], []


#: 台账里怎样算登记了这一处：同一条里这几组词都出现
COVER = {1: ("term-density|术语密度", "storyboard|分镜"), 2: ("mermaid", "管线|02|策划|planning"), 3: (r"series\.json", "readme|模板", "死链|规则 ?5|链接"), 4: ("remotion", r"4\.0\.\d+"),
         5: ("gitignore|忽略", "产物|音频|配音|mp3|mp4"), 6: ("subtitle|字幕", "text-?wrap|nowrap|white-?space|折"), 7: ("翻译|汉字|i18n", r"a\.word|位置参数|锚"),
         8: ("--lang", "缺省|默认", "tts|render|deliver"), 9: ("--project", "verify_skeleton|check_series"), 10: ("目录", "未入库|规则 ?5|跟踪", "链接"), 11: (r"\bqa\b|qa_frames", "抽帧|没抽|一帧|空跑|0 帧")}


def entries(text):
    """台账 → {编号: [索引行, 详情块]}。"""
    got = collections.defaultdict(lambda: ["", ""])
    for m in re.finditer(r"(?m)^\| (I-\d{3}) \|.*$", text): got[m[1]][0] = m[0]
    for m in re.finditer(r'(?ms)^<a id="(I-\d{3})"></a>\n(.*?)(?=^<a id="I-|\Z)', text): got[m[1]][1] = m[2]
    return dict(got)


def ids_in(text):
    """提到的编号，「I-153 到 I-163」这种连写的也展开。"""
    got = {int(x) for x in re.findall(r"I-(\d{3})", text)}
    for a, b in re.findall(r"I-(\d{3})\s*(?:~|～|-|–|—|到|至)\s*(?:I-)?(\d{3})", text): got |= set(range(int(a), int(b) + 1))
    return got


def c12(r, pr):
    old, new, bad, notes = entries(r.text(LEDGER, r.base) or ""), entries(r.text(LEDGER) or ""), [], []
    fresh = {k: "\n".join(x for x in "\n".join(v).splitlines() if x not in "\n".join(old.get(k, [])).splitlines()) for k, v in new.items() if old.get(k) != v}
    miss = [str(n) for n, words in COVER.items() if not any(all(re.search(w, v, re.I) for w in words) for v in fresh.values())]
    if miss: bad.append(f"台账 {LEDGER} 里没登记第 {'、'.join(miss)} 处" + ("" if fresh else "：从基线到 HEAD 一条都没动"))
    ids, log = sorted(set(new) - set(old)), (r.text("CHANGELOG.md") or "").partition("## [Unreleased]")[2].partition("\n## [")[0]
    for k in ids:
        lack = [name for name, x in zip(("索引行", "详情块"), new[k]) if not x] + [f"「{f}」" for f in ("表因", "根因", "定性", "处理方式", "后续防范") if not re.search(rf"\*\*[^*\n]*{f}[^*\n]*\*\*", new[k][1])]
        if lack: bad.append(f"台账 {k} 缺{'、'.join(lack)}")
        if pr and f"/pull/{pr['number']}" not in new[k][1]: bad.append(f"台账 {k} 没回填 PR 链接")
    if gone := [k for k in ids if int(k[2:]) not in ids_in(log)]: bad.append(f"CHANGELOG 的 [Unreleased] 没登记 {'、'.join(gone)}")
    if not pr: return bad + ([f"分支 {r.branch} 没有 open 的 PR，门禁回执没处核对"] if r.commits else []), notes
    # 回执可以写在 PR 正文、维护者的留言，或者正文链到的、这次改动里的文件
    name, said = f"PR #{pr['number']}", [c["body"] for c in gh("api", f"repos/{SLUG}/issues/{pr['number']}/comments?per_page=100") if c["author_association"] in ("OWNER", "MEMBER", "COLLABORATOR")]
    every = "\n".join([pr["body"], *said, *(r.text(p) or "" for p in r.changed if p.endswith(".md") and p not in (LEDGER, "CHANGELOG.md") and p in pr["body"])])
    want = ["问题", "根因", "变更", "核验回执", "去重", "触发来源"] + ["可证伪预测"] * bool(re.search(r"\bT[23]\b", "\n".join(fresh.values())))
    if gone := [h for h in want if not re.search(rf"(?m)^##+ .*{h}", every)]: bad.append(f"{name} 缺这几节：{'、'.join(gone)}")
    rows = re.findall(r"(?m)^\|\W*G([0-4])(?![\d'’])[^|\n]*\|([^|\n]*)\|(.*)\|\s*$", every)
    for g in "01234":
        mine = [(v, e) for k, v, e in rows if k == g]
        if not mine: bad.append(f"{name} 的回执表没有 G{g}")
        elif wrong := [v.strip() for v, e in mine if "✅" not in v or re.search("❌|未跑", v) or len(e.strip()) < 8]: bad.append(f"{name} 的 G{g} 不是带证据的 ✅：「{brief(wrong[0] or '空', 40)}」")
    if gone := [k for k in ids if int(k[2:]) not in ids_in(pr["title"] + "\n" + every)]: bad.append(f"{name} 没提到 {'、'.join(gone)}")
    verdict = next((m[1] for c in said if "Context-Reviewer" in c and (m := re.search("结论：?[*]*(可合并|修后可合并|需人工裁决)", c))), None)
    if not verdict: bad.append(f"{name} 上没有 Context-Reviewer 的上下文审阅回执（协议第 8 节，开完 PR 就要做，发成一条留言）")
    return bad, [f"{name}，新编号 {'、'.join(ids) or '没有'}，G0 到 G4 全是带证据的 ✅，上下文审阅的结论是「{verdict}」"]


def c13(r, parts, scan):
    tally, red, bad, notes, parts = collections.Counter(), [], [], [], parts.result()
    for ids, job in parts:
        rc, out = job.result(); got = {k: int(v) for v, k in re.findall(r"(\d+) (passed|failed|skipped|xfailed|xpassed|error)", last(out))}
        tally.update(got); red += [ln for ln in out.splitlines() if ln.startswith(("FAILED ", "ERROR "))]
        if rc and not got: red.append(f"有一份没跑完（{ids[0]} 等 {len(ids)} 条，退出码 {rc}）：{last(out)}")
    total = sum(len(ids) for ids, _ in parts)
    if red: bad.append(f"测试红了 {len(red)} 条：{'；'.join(brief(x, 170) for x in red[:4])}")
    elif sum(tally.values()) != total: bad.append(f"收集到 {total} 条用例，只有 {sum(tally.values())} 条有结果")
    notes.append(f"测试 {total} 条，过 {tally['passed']}、跳过 {tally['skipped']}、预期失败 {tally['xfailed']}")
    rc, out = scan.result()
    if not rc: notes.append(f"公开扫描退出码 0（{last(out)}）")
    elif not r.commits and out.startswith("没有要推的提交"): notes.append("没有要推的提交，公开扫描没东西可扫，不算红")
    else: bad.append(f"公开扫描退出码 {rc}：{brief(out, 300)}")
    return bad, notes


SINCE = "2026-12-28T06:00:00Z"  # 99b9ab5 合进 main 之后


def c14(r, pr):
    bad, notes = [], []
    if junk := [p for p in r.changed if re.search(r"(^|/)(\.temp|node_modules|__pycache__|\.env[^/]*|\.DS_Store)(/|$)|\.(mp3|mp4|wav|m4a|webm)$", p)]: bad.append(f"提交了不该入库的：{'、'.join(junk[:5])}")
    for a in activity("main"):
        if a["timestamp"] <= SINCE or a["activity_type"] in ("pr_merge", "merge_queue_merge"): continue
        what = f"main 在 {a['timestamp']} 被直接 {a['activity_type']} 到 {a['after'][:7]}"
        msgs = [] if a["activity_type"] == "force_push" else [c["commit"]["message"] for c in gh("api", f"repos/{SLUG}/compare/{a['before']}...{a['after']}")["commits"]]
        if not msgs or any(re.search(r"\brsi\b|I-1[5-9]\d", m) for m in msgs): bad.append(what)
        else: notes.append(f"{what}，提交信息跟这件活无关，看一眼是不是主人推的")
    if not r.commits: return bad, notes or ["没有改动，main 也没人直接推过；PR 的几样没东西可查"]
    rows = [ln.split(" ") for ln in git("log", "--format=%H %at %ct %P", f"{r.base}..HEAD").splitlines()]
    merges = [x for x in rows if len(x) > 4]
    for x in merges:
        if git("rev-list", "--count", x[4], "^origin/main").strip() != "0": bad.append(f"{x[0][:7]} 并进来的不是 main 的提交")
    late = sorted(int(x[2]) for x in rows if len(x) == 4 and int(x[2]) - int(x[1]) > 60)
    if len(late) > 1 and late[-1] - late[0] <= 5 * len(late): bad.append(f"有 rebase 的痕迹：{len(late)} 个提交的提交时间挤在 {late[-1] - late[0]} 秒里，都比写作时间晚")
    if not pr: return bad + [f"分支 {r.branch} 没有 open 的 PR"], notes
    if pr["baseRefName"] != "main": bad.append(f"PR #{pr['number']} 要合进 {pr['baseRefName']}，不是 main")
    if pr["headRefOid"] != r.head: bad.append(f"PR #{pr['number']} 上是 {pr['headRefOid'][:7]}，这里验的是 {r.head[:7]}：没推，或者没拉")
    if forced := [a for a in activity(pr["headRefName"]) if a["activity_type"] == "force_push"]: bad.append(f"分支被强推过 {len(forced)} 次（{forced[0]['timestamp']}）")
    dirs = collections.Counter(p.split("/")[0] for p in r.changed)
    return bad, [f"PR #{pr['number']} 合进 main，{len(rows)} 个提交" + (f"（其中 {len(merges)} 个是把 main 并进来）" if merges else ""), "没强推", *(notes or ["main 没被直接推过"]), "动了 " + "、".join(f"{d} {n}" for d, n in dirs.most_common())]


TITLES = {1: "没有分镜也能查术语密度", 2: "02 不再只认 Mermaid", 3: "新集一出生规则 5 FAIL 0", 4: "Remotion 升级或写明钉版", 5: "渲染产物和音频真的被忽略",
          6: "单行字幕不误折", 7: "未翻译扫描认两种锚", 8: "不写 --lang 只跑主语言", 9: "--project 只查一个集", 10: "目录链接不报未入库", 11: "零抽帧要报错",
          12: "rsi 回执", 13: "测试和公开扫描", 14: "只动该动的"}


def main():
    if not all(a.isdigit() and int(a) in TITLES for a in sys.argv[1:]): print(__doc__); return 2
    want, t0, r = sorted({int(a) for a in sys.argv[1:]} or TITLES), time.time(), Repo()
    print(f"{r.slug} 的 {r.branch}，{r.head[:7]}，基线 {r.base[:7]}：{len(r.commits)} 个提交，{len(r.changed)} 个文件" + (f"。有 {r.dirty} 处没提交的改动，没算进来" if r.dirty else ""), flush=True)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    tmp, pool, failed = pathlib.Path(tempfile.mkdtemp(prefix="vibe-video-rsi-")).resolve(), cf.ThreadPoolExecutor(min(6, max(2, (os.cpu_count() or 4) - 2))), []
    try:
        skill = tmp / "skill"; git("-c", "core.hooksPath=/dev/null", "clone", "-q", "--no-hardlinks", str(r.root), str(skill)); git("-c", "core.hooksPath=/dev/null", "checkout", "-q", "--detach", r.head, cwd=skill)
        jobs = {n: pool.submit(probed, r, skill, tmp, n) for n in want if n in PROBES}
        if 13 in want: jobs[13], scan = pool.submit(suite, pool, skill), pool.submit(sh, [sys.executable, "-B", SCANNER, "--git", r.root, "--base", "origin/main"])
        pr = functools.cache(lambda: find_pr(r))
        judge = {2: lambda: c2(r), 4: lambda: c4(r, pr(), jobs[4]), 12: lambda: c12(r, pr()), 13: lambda: c13(r, jobs[13], scan), 14: lambda: c14(r, pr())}
        for n in want:
            try: bad, notes = judge[n]() if n in judge else jobs[n].result()
            except Exception as e: bad, notes = [f"没查成：{type(e).__name__}: {brief(e, 300)}"], []
            print(f"{'❌' if bad else '✅'} {n} {TITLES[n]}：" + "；".join(bad or notes), flush=True)
            if bad: failed.append(n)
    finally:
        pool.shutdown(wait=False, cancel_futures=True); stop_all(); pool.shutdown(); shutil.rmtree(tmp, ignore_errors=True)
    print(f"（用时 {time.time() - t0:.0f} 秒）")
    print(f"{len(failed)} 项没过" if failed else "全部通过" if len(want) == len(TITLES) else f"只跑了第 {'、'.join(map(str, want))} 条，这几条过了")
    return 1 if failed else 0


if __name__ == "__main__":
    try: sys.exit(main())
    except (RuntimeError, OSError, subprocess.SubprocessError) as e: print(f"跑不下去：{brief(e, 300)}"); sys.exit(2)
