"""验收：文案和草渲没点头，脚本就拦住配音和终渲。check.py 调它。
渲染器换成假的；配音断网跑，过了门才会去连服务，连不上就停，不会真的合成。"""
import concurrent.futures as cf, hashlib, json, os, pathlib, re, shutil, subprocess, time

UV = ["uv", "run", "--no-project"]; DEAD = "http://127.0.0.1:9"
OFF = {"UV_OFFLINE": "1", "INDEXTTS_SERVER": DEAD, **{k: DEAD for k in ("HTTPS_PROXY", "HTTP_PROXY", "WSS_PROXY", "WS_PROXY", "ALL_PROXY")}}
SAID = ["这是第一句，讲清楚今天要说什么。", "这是第二句，举 3 个例子。", "这是第三句，收个尾。"]
EN = ["This is the first line.", "This is the second line, with 3 examples.", "This is the third line."]


class Ep:
    """一集最小的片子：三句旁白、假的渲染器。每个用例各用一份，互不影响。"""

    def __init__(self, T, root, name, tier="正集", toml="", en=False):
        self.T, self.ws = T, root / name; self.P = self.ws / "episodes/demo/ep1"; self.name = name
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("VIBE_VIDEO_")} | OFF | {"PYTHONPATH": str(root / "_quick"), "VIBE_VIDEO_HOME": str(T), "VIBE_VIDEO_DELIVER_ROOT": str(root / f"{name}-归档"), "VIBE_VIDEO_TTS_STORE": str(root / f"{name}-store")}
        shutil.copytree(root / "_seed", self.ws, symlinks=True)
        t = self.P / "pipeline.toml"; s = re.sub(r"(?m)^target_minutes = .*", "target_minutes = [0.0, 2.0]" + ('\nlangs = ["zh", "en"]' if en else ""), t.read_text())
        t.write_text(re.sub(r'(?m)^engine = "edge"', toml, re.sub(r"(?m)^style = .*\n", "", s)) if toml else s)
        self.say(SAID)
        if en: self.say(EN, "en")
        if tier is not None: (self.P / "script/planning.md").write_text((f"成本档位: {tier}\n\n" if tier else "") + "## 定位表\n\n测试集。\n")
        b = self.P / "video/node_modules/.bin"; b.mkdir(parents=True); (b / "remotion").write_text('#!/bin/sh\nmkdir -p ../out; echo "$$ $(date)" > "$3"\n'); (b / "remotion").chmod(0o755)
        self.dub(); self.build()
        self.git("init", "-q"); self.git("add", "-A"); self.git("commit", "-qm", "一稿")

    def md(self, lang="zh"): return self.P / f"script/narration{'' if lang == 'zh' else '.' + lang}.md"

    def say(self, lines, lang="zh"):
        self.md(lang).write_text("# 旁白\n\n## P0 开场\n\n" + "".join(f"- [p0-{i:02d}] {x}\n" for i, x in enumerate(lines, 1)))

    def dub(self, sec=2.0):
        """装作配过音：只有时长清单，没有声音。"""
        d = self.P / "video/public/audio"; d.mkdir(parents=True, exist_ok=True)
        (d / "manifest.json").write_text(json.dumps([{"id": f"p0-{i:02d}", "scene": "P0", "text": x, "durationSec": sec} for i, x in enumerate(SAID, 1)], ensure_ascii=False))

    def git(self, *a): return subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@example.com", *a], cwd=self.ws, capture_output=True, text=True)

    def sh(self, *cmd, cwd=None):
        p = subprocess.run([str(c) for c in cmd], cwd=cwd or self.ws, env=self.env, capture_output=True, text=True, timeout=120); return p.returncode, p.stdout + p.stderr

    def pl(self, *a): return self.sh(*UV, self.T / "scripts/pipeline.py", "--project", self.P, *a)
    def build(self):
        code, out = self.pl("build")
        if code: raise SystemExit(f"环境问题，{self.name} 的 build 没过：" + out[-600:])
    def later(self): time.sleep(1.1)  # 新旧按修改时间比，隔开一秒


def blocked(code, out, what): return code != 0 and f"approve {what}" in out


def script_gate(T, root, ok):
    e = Ep(T, root, "文案"); audio = e.P / "video/public/audio"; (audio / "manifest.json").unlink()
    code, out = e.pl("tts"); ok(blocked(code, out, "script") and not list(audio.glob("*")), "正集文案没点头：配音被拦，什么都没合成，报错里给出点头的命令", out[-500:])
    ok("narration.md" in out and str(e.P) in out, "报错里有要给用户看的稿子的完整路径", out[-500:])
    code, _ = e.pl("approve", "script"); c2, _ = e.pl("approve", "script", "--said", "  "); c3, out = e.pl("tts"); ok(code and c2 and blocked(c3, out, "script"), "不写用户原话的点头不算数")
    code, out = e.pl("approve", "script", "--said", "可以，就这版"); ok(code == 0, "记得下用户原话", out[-400:])
    ok(bool(e.git("status", "--porcelain").stdout.strip()), "记录进得了 git，不在被忽略的目录里")
    code, out = e.pl("tts"); ok("approve script" not in out, "点过头就放行", out[-400:])
    _, out = e.pl("status"); ok("可以，就这版" in out, "status 说得出文案点过头，带用户原话", out[-600:])
    e.later(); e.say([SAID[0], "第二句换了说法，举 3 个例子。", SAID[2]]); e.build(); code, out = e.pl("tts")
    ok(blocked(code, out, "script") and "p0-02" in out and "p0-01" not in out and "p0-03" not in out, "点头之后改了一句：又拦住，只点名那一句", out[-600:])
    _, out = e.pl("status"); ok("p0-02" in out, "status 也说得出改了哪句", out[-600:])
    code, out = e.pl("approve", "script", "--minor", "超时减字"); c2, o2 = e.pl("tts"); ok(code == 0 and "approve script" not in o2, "只换说法的小改，写明原因就能往下走", (out + o2)[-500:])
    e.later(); e.say([SAID[0], "第二句换了说法，举 5 个例子。", SAID[2]]); e.build(); code, out = e.pl("approve", "script", "--minor", "顺一下"); c2, o2 = e.pl("tts"); ok(code != 0 and blocked(c2, o2, "script"), "改了数字不算小改", out[-400:])
    e.later(); e.say([SAID[0], "第二句换了说法，举 3 个例子。"]); e.build(); code, out = e.pl("approve", "script", "--minor", "超时减字"); ok(code != 0, "删掉整句不算小改", out[-400:])
    e.later(); e.say([*SAID, "新加的第四句。"]); e.build(); code, out = e.pl("tts"); ok(blocked(code, out, "script") and "p0-04" in out, "加了一句：拦住并点名", out[-500:])


def marks_only(T, root, ok):
    e = Ep(T, root, "读音"); e.pl("approve", "script", "--said", "行"); e.later(); e.say([SAID[0], "这是第二<句|JV4>，举 3 个例子。", SAID[2]]); e.build(); _, out = e.pl("tts")
    ok("approve script" not in out and "narration.json 比输入旧" not in out, "只标读音不用再问", out[-500:])
    e.later(); e.say(SAID); e.git("add", "-A"); e.git("commit", "-qm", "点过头"); far = root / "读音-换机器"; subprocess.run(["git", "clone", "-q", str(e.ws), str(far)], check=True, capture_output=True)
    e.P = far / "episodes/demo/ep1"; e.ws = far; e.build(); _, out = e.pl("tts"); ok("approve script" not in out, "换一份 clone 接着做，点过的头还在", out[-500:])


def doors(T, root, ok):
    e = Ep(T, root, "旁门"); audio = e.P / "video/public/audio"
    code, out = e.sh(*UV, "--with", "edge-tts", "--with", "mutagen", e.P / "scripts/tts.py", "--engine", "edge", "--narration-lang", "zh", cwd=e.P); ok(blocked(code, out, "script") and not list(audio.glob("*.mp3")), "直接跑工程里的 scripts/tts.py 也拦", out[-400:])
    code, out = e.sh(*UV, "--with", "mutagen", T / "scripts/tts_resume.py", "--server", DEAD, "--server-cmd", "/usr/bin/false", "--max-restarts", "1", "--startup-timeout", "2", "--", "--project", e.P, "--engine", "indextts", "--final-voice", "--ref", root / "x.wav", "--style", "sunny")
    ok(blocked(code, out, "script") and "冷重启" not in out, "长跑脚本 tts_resume.py 也拦，而且拦在起服务之前", out[-400:])
    code, out = e.pl("tts", "--plan"); ok("approve script" not in out, "只看排期不拦", out[-300:])
    code, out = e.pl("tts", "--skip-pre-tts"); ok(blocked(code, out, "script"), "--skip-pre-tts 跳不过点头这一关", out[-300:])


def tiers(T, root, ok):
    e = Ep(T, root, "草集", tier="草集"); _, a = e.pl("tts"); e.pl("render"); code, b = e.pl("render", "--final"); ok("approve" not in a and code == 0 and "approve" not in b, "草集不拦：配音、终渲都照旧", (a + b)[-400:])
    for name, tier in (("没写档位", ""), ("没有策划案", None), ("草集后来升了正集", "草集（已升正集）"), ("草集后来升了大集", "草集，后来升大集")):
        code, out = Ep(T, root, name, tier=tier).pl("tts"); ok(blocked(code, out, "script"), f"{name}的，按正集拦", out[-400:])
    e = Ep(T, root, "草集加英文", tier="草集", en=True); code, out = e.pl("tts", "--lang", "en"); ok(blocked(code, out, "script") and "narration.en.md" in out, "头部写着草集，追配英文照样拦，给出英文稿的路径", out[-500:])
    code, out = e.pl("approve", "script", "--said", "中文可以"); c2, o2 = e.pl("tts", "--lang", "en"); ok(code == 0 and blocked(c2, o2, "script"), "中文点了头不算英文也点了", o2[-400:])
    code, out = e.pl("approve", "script", "--said", "英文也行", "--lang", "en"); _, o2 = e.pl("tts", "--lang", "en"); ok(code == 0 and "approve script" not in o2, "英文单独点头后放行", (out + o2)[-500:])
    e.pl("render"); e.pl("render", "--lang", "en"); e.pl("approve", "draft", "--said", "中文出终版"); code, out = e.pl("render", "--final", "--lang", "en"); ok(blocked(code, out, "draft") and "draft.en.mp4" in out, "英文草渲没点头，英文终渲照样拦", out[-500:])


def cloned(T, root, ok):
    wav = root / "_seed/voices/x.wav"; sha = hashlib.sha1(wav.read_bytes()).hexdigest()[:12]
    e = Ep(T, root, "草集换本人声", tier="草集", toml=f'engine = "indextts"\nref = "voices/x.wav"\nref_sha1 = "{sha}"\nstyle = "sunny"'); code, out = e.pl("tts", "--final-voice", "--allow-voice-switch"); ok(blocked(code, out, "script"), "头部写着草集，换成本人声音照样拦", out[-600:])


def draft_gate(T, root, ok):
    e = Ep(T, root, "草渲"); final = e.P / "out/final.mp4"; src = next(p for p in sorted((e.P / "video/src").rglob("*.tsx")))
    code, out = e.pl("approve", "draft", "--said", "出终版"); ok(code != 0, "还没有草渲，不能记草渲点头", out[-300:])
    e.pl("render"); code, out = e.pl("render", "--final"); ok(blocked(code, out, "draft") and not final.exists() and "draft.mp4" in out, "正集草渲没点头：终渲被拦，报错里有草渲路径和点头的命令", out[-500:])
    code, out = e.pl("approve", "draft", "--said", "出终版"); c2, o2 = e.pl("render", "--final"); ok(code == 0 and c2 == 0 and final.exists(), "点过头就能终渲", (out + o2)[-500:])
    _, out = e.pl("status"); ok("出终版" in out, "status 说得出草渲点过头，带用户原话", out[-600:])
    e.later(); e.pl("render"); code, out = e.pl("render", "--final"); ok(code == 0, "画面和声音都没动、只是草渲重渲一遍，不用再问", out[-500:])
    e.later(); src.write_text(src.read_text() + "\n// 改了画面\n"); code, out = e.pl("render", "--final"); ok(blocked(code, out, "draft") and src.name in out, "点头之后改了场景代码：拦住，说得出改了哪个文件", out[-500:])
    code, out = e.pl("approve", "draft", "--said", "改完就出终版"); ok(code != 0, "草渲比场景代码旧，不能拿它记点头", out[-400:])
    e.later(); e.pl("render"); code, out = e.pl("approve", "draft", "--said", "改完就出终版"); c2, o2 = e.pl("render", "--final"); ok(code == 0 and c2 == 0, "重出草渲再点头，就能终渲", (out + o2)[-500:])
    e.later(); e.dub(3.0); code, out = e.pl("render", "--final"); ok(blocked(code, out, "draft"), "点头之后重配过音：拦住", out[-500:])
    e.later(); e.dub(2.0); e.later(); e.pl("render"); e.pl("approve", "draft", "--said", "行"); e.P.joinpath("script/storyboard.md").write_text("# 分镜\n\n补一句说明。\n"); code, out = e.pl("render", "--final"); ok(code == 0, "只改分镜文档，画面声音没动，不拦", out[-500:])


def late_captions(T, root, ok):
    """归档时没带字幕，之后改稿、重配音、导出新字幕，成片还是旧的：补字幕会张冠李戴。"""
    e = Ep(T, root, "补字幕"); arc = root / "补字幕-归档/demo"; arc.mkdir(parents=True); out_dir = e.P / "out"; out_dir.mkdir(exist_ok=True)
    (out_dir / "final.mp4").write_bytes(b"old film"); shutil.copy2(out_dir / "final.mp4", arc / "测试集 v1.mp4"); e.later()
    e.say([SAID[0], "改过的第二句。", SAID[2]]); e.build(); e.dub(2.5); (out_dir / "captions.srt").write_text("".join(f"{i}\n00:00:0{i},000 --> 00:00:0{i},900\n{t}\n\n" for i, t in enumerate(("这是第一句，讲清楚今天要说什么", "改过的第二句", "这是第三句，收个尾"), 1)))
    code, out = e.pl("deliver"); _, st = e.pl("status"); line = next((x for x in st.splitlines() if "归档" in x), "")
    ok(not (arc / "测试集 v1.srt").exists() and "没改" not in line, "新稿的字幕不会补到旧成片名下，status 也不误报没改", (out[-300:] + "\n" + line))
    e = Ep(T, root, "后导字幕"); arc = root / "后导字幕-归档/demo"; arc.mkdir(parents=True); e.later(); out_dir = e.P / "out"; out_dir.mkdir(exist_ok=True); (out_dir / "final.mp4").write_bytes(b"film"); shutil.copy2(out_dir / "final.mp4", arc / "测试集 v1.mp4"); e.later()
    (out_dir / "captions.srt").write_text("1\n00:00:01,000 --> 00:00:01,900\n这是第一句，讲清楚今天要说什么\n\n"); _, out = e.pl("deliver"); ok((arc / "测试集 v1.srt").exists(), "成片之后才导出字幕、稿子和配音都没动的，照样补得进去", out[-400:])


def swapped_captions(T, root, ok):
    """升版那一支也要认字幕新旧：字幕不是这一版成片念的，就不带，写明原因，status 不许给错数。"""
    srt = lambda *said: "".join(f"{i}\n00:00:0{i},000 --> 00:00:0{i},900\n{t.rstrip('。')}\n\n" for i, t in enumerate(said, 1)); new = [SAID[0], "改过的第二句。", SAID[2]]
    def line(e): _, st = e.pl("status"); return next((x for x in st.splitlines() if "归档" in x), "")
    def begin(name):
        e = Ep(T, root, name); arc = root / f"{name}-归档/demo"; arc.mkdir(parents=True); (arc / "测试集 v1.mp4").write_bytes(b"first film"); out = e.P / "out"; out.mkdir(exist_ok=True); return e, arc, out
    e, arc, out = begin("旧字幕"); (out / "captions.srt").write_text(srt(*SAID)); e.later(); e.say(new); e.build(); e.dub(2.5); e.later(); (out / "final.mp4").write_bytes(b"new film")
    code, said = e.pl("deliver"); got = line(e); ok(code == 0 and (arc / "测试集 v2.mp4").exists() and not (arc / "测试集 v2.srt").exists() and "字幕" in said, "升版：字幕还是上一稿的，不带出去，说明原因", said[-400:]); ok(not re.search(r"\d+\s*句", got) and "没改" not in got, "升版没带字幕：status 照实说比不出", got)
    e, arc, out = begin("新字幕"); (out / "final.mp4").write_bytes(b"old film"); e.later(); e.say(new); e.build(); e.dub(2.5); e.later(); (out / "captions.srt").write_text(srt(*new))
    code, said = e.pl("deliver"); got = line(e); ok(code == 0 and not (arc / "测试集 v2.srt").exists() and "字幕" in said, "升版：成片是上一稿的、字幕是新稿的，不带出去，说明原因", said[-400:]); ok("没改" not in got, "升版之后改过稿子：status 不误报没改", got)
    e, arc, out = begin("正常升版"); (out / "final.mp4").write_bytes(b"new film"); e.later(); (out / "captions.srt").write_text(srt(*SAID)); code, said = e.pl("deliver"); ok(code == 0 and (arc / "测试集 v2.srt").exists() and "没改" in line(e), "升版：成片、字幕、稿子对得上的，照旧带出去", said[-400:])


def small_or_not(T, root, ok):
    """--minor 只收小改；点头时说清这次一并同意了哪几句；报错截断的，status 要列全。"""
    e = Ep(T, root, "整稿重写"); e.say(["先说今天讲什么。", "再举个例子。", "最后收尾。"]); e.build(); e.pl("approve", "script", "--said", "可以"); e.later(); e.say(["开头改成了另外的话题。", "这里换掉整段内容。", "末尾也全都不同了。"]); e.build()
    code, out = e.pl("approve", "script", "--minor", "润色"); c2, o2 = e.pl("tts"); ok(code != 0 and blocked(c2, o2, "script"), "整稿重写不算小改", out[-400:])
    e = Ep(T, root, "换个说法"); e.say(["Git 把文件内容算成一串指纹，拿指纹当名字存起来。", *SAID[1:]]); e.build(); e.pl("approve", "script", "--said", "可以"); e.later(); e.say(["存东西的时候它不管文件叫什么，先算出内容的指纹，再照着指纹去放。", *SAID[1:]]); e.build()
    code, out = e.pl("approve", "script", "--minor", "顺一下"); ok(code != 0, "一句话换了大半说法，不算小改", out[-400:])
    many = [f"这是第{chr(0x4e00 + i)}条，讲清楚今天要说什么，再收个尾。" for i in range(20)]; e = Ep(T, root, "改得多"); e.say(many); e.build(); e.pl("approve", "script", "--said", "可以"); e.later(); e.say([x.replace("今天", "这次") for x in many]); e.build(); _, out = e.pl("status")
    ok(all(f"p0-{i:02d}" in out for i in range(1, 21)), "改了二十句，status 二十句都列得出来", out[-900:]); code, out = e.pl("approve", "script", "--said", "这二十句都行"); ok(code == 0 and all(f"p0-{i:02d}" in out for i in range(1, 21)), "记点头时列出这次一并同意了哪几句", out[-900:])


def english_titles(T, root, ok):
    """给系列补英文标题，中文画面没变，中文草渲点的头还算数。"""
    e = Ep(T, root, "补英文标题"); layers = e.P / "video/src/series-layers.json"; e.pl("render"); e.pl("approve", "draft", "--said", "出终版"); f = e.ws / "series.json"; d = json.loads(f.read_text())
    if not layers.exists(): return ok(False, "环境问题：build 没写出 series-layers.json")
    e.later(); d["seriesList"][0]["episodes"][0]["i18n"] = {"en": "Demo episode"}; f.write_text(json.dumps(d, ensure_ascii=False)); e.build(); code, out = e.pl("render", "--final"); ok("Demo episode" in layers.read_text() and code == 0, "只补系列的英文标题，中文终渲不用再问", out[-500:])


BYPASS = re.compile(r"remotion render\b[^\n`]*final|pnpm (?:run )?render(?![:\w-])|npm run render(?![:\w-])|hyperframes render\b[^\n`]*final")


def docs(T, ok, base):
    files = [T / "SKILL.md", T / "README.md", *sorted((T / "references").rglob("*.md")), *sorted((T / "assets").rglob("*.tmpl"))]
    hit = [f"{f.relative_to(T)}:{n}" for f in files if f.name != "package.json.tmpl" for n, x in enumerate(f.read_text().splitlines(), 1) if BYPASS.search(x)]; ok(not hit, "文档里没有绕开 pipeline.py 的终渲命令", "、".join(hit))
    pkg = json.loads(re.sub(r"\{\{.*?\}\}", "x", (T / "assets/video-skeleton/video/package.json.tmpl").read_text())); ok(not any("final.mp4" in v for v in pkg["scripts"].values()), "新建的集里没有直接出终版的 pnpm 脚本", str(pkg["scripts"]))
    size = lambda read: sum(len(read(str(f.relative_to(T)))) for f in files if f.suffix == ".md" and f.name != "README.md")
    old = size(lambda p: subprocess.run(["git", "show", f"{base}:{p}"], cwd=T, capture_output=True, text=True).stdout); now = size(lambda p: (T / p).read_text()); more = 383 + 6  # 并进来的 #130 自带 383 字说明；评审要求改准的那句多 6 字
    ok(now <= old + more, "SKILL.md 和 references 加起来不比上一轮长，#130 带来的不算", f"上一轮 {old} 字，现在 {now} 字")


def seed(T, root):
    (root / "_quick").mkdir(); (root / "_quick/sitecustomize.py").write_text("import asyncio\n_s = asyncio.sleep\nasync def quick(d, *a, **k): return await _s(0, *a, **k)\nasyncio.sleep = quick\n")  # 断网时配音要重试四次，中间不用真等
    env = {k: v for k, v in os.environ.items() if not k.startswith("VIBE_VIDEO_")}; ws = root / "_seed"
    for cmd, cwd in (([*UV, T / "scripts/scaffold.py", "--init-workspace", ws], root), ([*UV, T / "scripts/scaffold.py", "ep1", "--title", "测试集"], ws)):
        p = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env, capture_output=True, text=True)
        if p.returncode: raise SystemExit("环境问题，脚手架没跑通：" + (p.stdout + p.stderr)[-400:])
    (ws / "episodes/demo").mkdir(); shutil.move(ws / "episodes/ep1", ws / "episodes/demo/ep1"); (ws / "voices").mkdir(exist_ok=True); (ws / "voices/x.wav").write_bytes(b"RIFF0000WAVE"); (ws / "episodes/demo/ep1/script").mkdir(exist_ok=True)
    (ws / "series.json").write_text(json.dumps({"seriesList": [{"id": "demo", "title": "示例", "episodes": [{"order": 1, "slug": "ep1", "path": "episodes/demo/ep1", "title": "测试集", "cardSub": "示例 · 测试", "status": "delivered"}]}]}, ensure_ascii=False))


def main(T, root, ok, base):
    seed(T, root)
    with cf.ThreadPoolExecutor(6) as ex:
        for j in cf.as_completed([ex.submit(f, T, root, ok) for f in (script_gate, marks_only, doors, tiers, cloned, draft_gate, late_captions, swapped_captions, small_or_not, english_titles)]): j.result()
    docs(T, ok, base)


if __name__ == "__main__":
    import sys, tempfile
    bad = []; root = pathlib.Path(tempfile.mkdtemp(prefix="vv-gates-", dir="/private/tmp")); t = time.time()
    def say(cond, what, detail=""):
        print(("通过  " if cond else "不通过  ") + what + ("" if cond or not detail else "\n        " + detail.replace("\n", "\n        ")), flush=True)
        if not cond: bad.append(what)
    try: main(pathlib.Path.cwd(), root, say, "82bfe177")
    finally: shutil.rmtree(root, ignore_errors=True)
    print(f"{len(bad)} 条不通过（{time.time() - t:.0f} 秒）"); sys.exit(bool(bad))
