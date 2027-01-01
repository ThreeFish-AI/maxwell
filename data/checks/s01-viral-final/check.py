"""验收：claude-code-viral 第一集 s01-agent-loop 的终渲和交付。

用法：在哪个目录跑都行，`python3 -B check.py`，不带参数。被验的路径全写死在下面（家目录、工作区、
vibe-video 技能、交付根），不收参数，也不认环境变量里改路径的那几个，免得被指到别处。
全过退出 0，有一项不过退出 1。跑完要几分钟，时间都花在 ② 的六组抽帧体检上。
十项：① 终渲成片 ② 成片 qa --check ③ 字幕 ④ 交付 ⑤ 家目录收一份 ⑥ 文档状态 ⑦ 过关线
⑧ 内容没动 ⑨ 只动该动的 ⑩ 能公开。
脚本不往被验的地方写：② 在集目录的临时复制品里抽帧，③ 的复算字幕也落临时目录，跑完即删。
"""
import concurrent.futures as cf
import datetime, hashlib, importlib.util, json, os, pathlib, re, shutil, struct, subprocess, sys, tempfile, time

sys.dont_write_bytecode = True

HOME = pathlib.Path("/Users/cm.huang/.orca/bots/attention")
REPO = pathlib.Path("/Users/cm.huang/orca/workspaces/maxwell/s01-viral")
WS = REPO / "data/videos/source"
P = WS / "episodes/claude-code-viral/s01-agent-loop"
T = pathlib.Path("/Users/cm.huang/.claude/skills/vibe-video")
FILMS = pathlib.Path("/Users/cm.huang/Documents/video")
DRAFTS = HOME / "data/videos/drafts/claude-code-viral/s01-agent-loop"
SLUG, SERIES = "s01-agent-loop", "claude-code-viral"
BASE = "mx-final-base"  # ⑧ 的基准：协调者在修完瑕疵、开始终渲之前打的本机标签
WINDOW = (180.0, 300.0)
LANGS = (("zh", ""), ("en", ".en"))
AUDIO = "video/public/audio"
FROZEN = ("script/narration.json", "script/narration.en.json", "script/storyboard.md", "video/src/scenes", "video/src/chapters.json", AUDIO)
#: 配音不入库，git diff 管不到，钉的是写这份脚本时配音目录的现状：2026-12-30 05:38 配的音，主人看过的草渲用的就是它。
#: 三个数是 (整体摘要, 文件数, 最晚的修改时间)，换配音以后用 audio_state() 重算这三个数。
AUDIO_SHA, AUDIO_N, AUDIO_NEWEST = "09df256cf0db4df261c034e15454b3604711a2ccd30960249b5a3ad404225c77", 232, 1798580331.731
DRAFT_MD5 = {"zh": "c4676ccf102645c714cd36bcbd021f31", "en": "e3017b4efe94e6b1087ae5cfa1fdae55"}  # 制作层报告里主人看过的那两份草渲
ALLOWED = ("data/videos/source/episodes/claude-code-viral/s01-agent-loop/", "data/videos/source/series.md", "data/videos/source/vibe-video.toml", "skills/influence/scripts/videos.py", "docs/.agents/issue.md")
AV_EXT = frozenset("mp3 mp4 wav m4a m4v mov avi mkv webm flac ogg oga ogv opus aac ac3 amr aif aiff au ra rm rmvb mid midi mxf m2ts mts 3gp 3g2 vob wma wmv mpg mpeg flv".split())
#: (组名, 参数, 至少抽到几帧, 过关时总结句的原样)。qa --check 一帧没抽也打「FAIL 0 · WARN 0」、退出 0，所以帧数和总结句都要认。
QA_GROUPS = (
    ("全幕", ("--scene", "P0", "--scene", "P1", "--scene", "P2", "--scene", "P3", "--scene", "P4"), 30, ">> 自动体检 · FAIL 0 · WARN 0"),
    ("末 6 句", ("--last-n", "6"), 6, ">> 自动体检 · FAIL 0 · WARN 0"),
    ("beat 头部", ("--beat-heads", "4"), 40, ">> beat 头部体检 · FAIL 0 · WARN 0"),
)
BOUNDS = "。；;！？"
STALE = ("草渲待审", "未终渲", "未交付")
DELIVER = re.compile(r"交付|归档|deliver", re.I)
APPROVED = datetime.date(2026, 12, 30)  # 主人看过草渲、说可以的那天
OKDRAFT = re.compile(r"看过|看了|点头|说可以|说行|认可|同意|通过|说没问题|审过", re.I)
PENDING = re.compile(r"待(?:人工)?(?:复核|看|审|确认)|(?:还没|没|未|尚未)[^，。；;、]{0,12}?(?:看|审|复核|过目|确认|点头)")
DATE = re.compile(r"(?<![A-Za-z\d.])(?:(20\d{2})[-./年])?(\d{1,2})[-./月](\d{1,2})日?(?!\d)")
DUR = re.compile(r"(\d{1,2})\s*分\s*(\d{1,2}(?:\.\d+)?)\s*秒|(\d{1,2}(?:\.\d+)?)\s*分(?!钟)|(\d{2,3}(?:\.\d+)?)\s*秒|(?<![\d:.])(\d{1,2}):(\d{2})(?![\d:])")
bad: list[int] = []


# ── 小工具 ───────────────────────────────────────────────────────────────────
def run(cmd, cwd):
    """(退出码, 输出)。目录或程序不在也算不通过（127），不抛异常：东西还没做出来的时候每一项都要报出来。"""
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="replace", timeout=900)
    except OSError as e:
        return 127, f"{e}"
    except subprocess.TimeoutExpired:
        return 124, "跑了 15 分钟没结束，停了"
    return r.returncode, r.stdout + r.stderr


def pipeline(project: pathlib.Path, *args):
    return ["uv", "run", "--no-project", str(T / "scripts" / "pipeline.py"), "--project", str(project), *args]


def pipe(*args):
    return pipeline(P, *args)


def git(*args, cwd=REPO):
    """(退出码, 输出)，输出原样不 strip（porcelain 的行以空格开头）。--no-optional-locks：status 不顺手改写 index。"""
    return run(["git", "--no-optional-locks", *args], cwd)


def clip(text: str, n: int = 120) -> str:
    """压成一行，长了截断。"""
    text = " ".join(text.split())
    return text if len(text) <= n else text[:n - 1] + "…"


def tail(text: str, n: int = 120) -> str:
    """压成一行，长了从前面截（报错的话重点在后面）。"""
    text = " ".join(text.split())
    return text if len(text) <= n else "…" + text[-n:]


def info(text: str) -> None:
    print("   " + text)


def judge(n: int, label: str, ok: bool, detail: str) -> None:
    print(f"{'✅' if ok else '❌'} {n} {label}：{detail}")
    if not ok:
        bad.append(n)


def digest(path: pathlib.Path, algo: str) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, algo).hexdigest()


def same_bytes(a: pathlib.Path, b: pathlib.Path) -> bool:
    return a.is_file() and b.is_file() and a.stat().st_size == b.stat().st_size and digest(a, "sha256") == digest(b, "sha256")


def stamp(epoch: float) -> str:
    return time.strftime("%m-%d %H:%M", time.localtime(epoch))


def probe(path: pathlib.Path):
    """(宽, 高, 帧数, 秒, 视频编码, 音频编码)。只认 moov 里的 mvhd / tkhd / stts / hdlr / stsd。"""
    def boxes(f, start, end):
        pos = start
        while pos + 8 <= end:
            f.seek(pos)
            head = f.read(16)
            size, kind = struct.unpack(">I4s", head[:8])
            skip = 8
            if size == 1:
                size, skip = struct.unpack(">Q", head[8:16])[0], 16
            elif size == 0:
                size = end - pos
            yield kind, pos + skip, pos + size
            pos += size
    with path.open("rb") as f:
        end = f.seek(0, 2)
        moov = next((box for box in boxes(f, 0, end) if box[0] == b"moov"), None)
        if moov is None:
            return None
        f.seek(moov[1])
        data = f.read(moov[2] - moov[1])
    got = {"frames": 0}

    def walk(start, end):
        pos = start
        while pos + 8 <= end:
            size, k = struct.unpack(">I4s", data[pos:pos + 8])
            body, stop = pos + 8, pos + size
            if size == 1:
                size = struct.unpack(">Q", data[pos + 8:pos + 16])[0]
                body, stop = pos + 16, pos + size
            elif size == 0:
                stop = end
            yield k, body, stop
            pos = stop
    for k, s, e in walk(0, len(data)):
        if k == b"mvhd":
            v = data[s]
            scale, dur = struct.unpack(">II", data[s + 12:s + 20]) if v == 0 else struct.unpack(">IQ", data[s + 20:s + 32])
            got["sec"] = dur / scale
        if k == b"trak":
            trak = {"video": False}
            for k2, s2, e2 in walk(s, e):
                if k2 == b"tkhd":
                    v = data[s2]
                    at = s2 + (4 + 8 + 8 + 4 + 4 + 8 if v == 1 else 4 + 4 + 4 + 4 + 4 + 4) + 8 + 2 + 2 + 2 + 2 + 36
                    w, h = struct.unpack(">II", data[at:at + 8])
                    trak.update(w=w / 65536, h=h / 65536)
                if k2 == b"mdia":
                    for k3, s3, e3 in walk(s2, e2):
                        if k3 == b"hdlr":
                            trak["video"] = data[s3 + 8:s3 + 12] == b"vide"
                            trak["kind"] = data[s3 + 8:s3 + 12]
                        if k3 == b"minf":
                            for k4, s4, e4 in walk(s3, e3):
                                if k4 == b"stbl":
                                    for k5, s5, e5 in walk(s4, e4):
                                        if k5 == b"stts":
                                            n = struct.unpack(">I", data[s5 + 4:s5 + 8])[0]
                                            trak["frames"] = sum(struct.unpack(">I", data[s5 + 8 + i * 8:s5 + 12 + i * 8])[0] for i in range(n))
                                        if k5 == b"stsd":
                                            trak["codec"] = data[s5 + 12:s5 + 16].decode("latin-1")
            if trak["video"]:
                got.update(trak)
            elif trak.get("kind") == b"soun":
                got["acodec"] = trak.get("codec", "")
    return int(round(got.get("w", 0))), int(round(got.get("h", 0))), got.get("frames", 0), round(got.get("sec", 0.0), 2), got.get("codec", ""), got.get("acodec", "")


def deliver_mod():
    """vibe-video 的 deliver.py：起名、扫版本号都用它的，不另写一套。"""
    if str(T / "scripts") not in sys.path:
        sys.path.insert(0, str(T / "scripts"))
    import deliver
    return deliver


def audio_state(root: pathlib.Path):
    """配音目录的现状：(整体摘要, 文件数, 最晚的修改时间)。摘要是逐个文件「相对路径 + sha256」排好序再 sha256，.DS_Store 不算。"""
    rows, newest = [], 0.0
    for f in sorted(root.rglob("*")):
        if f.is_file() and not f.is_symlink() and f.name != ".DS_Store":
            rows.append(f"{f.relative_to(root).as_posix()}\0{digest(f, 'sha256')}\n")
            newest = max(newest, f.stat().st_mtime)
    return hashlib.sha256("".join(rows).encode()).hexdigest(), len(rows), newest


# ── ① 终渲成片 ───────────────────────────────────────────────────────────────
def film_check(out: pathlib.Path, drafts: pathlib.Path):
    """① 的文件部分 → (没过的原因, {语言: 实测})。只看 out/final[.en].mp4 和草渲。"""
    why, rows = [], {}
    for lang, sfx in LANGS:
        final, draft = out / f"final{sfx}.mp4", drafts / f"draft{sfx}.mp4"
        if not final.is_file():
            why.append(f"没有 out/final{sfx}.mp4")
            continue
        got = probe(final)
        if got is None:
            why.append(f"out/final{sfx}.mp4 里找不到 moov，不是能读的 mp4")
            continue
        w, h, frames, sec, vcodec, acodec = got
        fps = frames / sec if sec else 0.0
        if (w, h) != (1920, 1080):
            why.append(f"{lang} 是 {w}×{h}，不是 1920×1080")
        if abs(fps - 30) >= 0.1:
            why.append(f"{lang} 是 {fps:.2f} fps，不是 30")
        if not WINDOW[0] <= sec <= WINDOW[1]:
            why.append(f"{lang} {sec:.2f} 秒，不在 3 到 5 分钟里")
        if vcodec not in ("avc1", "avc3"):
            why.append(f"{lang} 的视频轨是 {vcodec or '没有'}，终渲该是 h264")
        if acodec != "mp4a":
            why.append(f"{lang} 的音频轨是 {acodec or '没有'}")
        d = probe(draft) if draft.is_file() else None
        if d is None:
            why.append(f"草渲 {draft.name} 不在或是坏的，时长没得比")
            dsec = 0.0
        else:
            dsec = d[3]
            if abs(sec - dsec) > 1.0:
                why.append(f"{lang} 成片 {sec:.2f} 秒、草渲 {dsec:.2f} 秒，差 {abs(sec - dsec):.2f} 秒，超过 1 秒")
            if same_bytes(final, draft):
                why.append(f"out/final{sfx}.mp4 跟草渲一个字节不差，是草渲改名")
        rows[lang] = {"w": w, "h": h, "fps": fps, "sec": sec, "draft": dsec, "mb": final.stat().st_size / 1048576, "vcodec": vcodec, "acodec": acodec}
    return why, rows


def pipeline_status(facts: dict) -> dict:
    """`pipeline.py status` 逐语言的几行：草渲点头（nod）、out/final 新不新鲜（final）、归档现状（archive）。"""
    if "status" not in facts:
        code, text = run(pipe("status"), WS)
        got, lang = {}, None
        for line in text.splitlines():
            if m := re.search(r"阶段新鲜度（(\w+)", line):
                lang = m.group(1)
                got[lang] = {}
            elif lang and (m := re.match(r"\s*⑨ 草渲点头\s+(.*)", line)):
                got[lang]["nod"] = m.group(1).strip()
            elif lang and (m := re.match(r"\s*⑩ \S+\s+(.*)", line)):
                got[lang]["final"] = m.group(1).strip()
            elif lang and (m := re.match(r"\s*归档\s+(.*)", line)):
                got[lang]["archive"] = m.group(1).strip()
        facts["status"] = got if code == 0 else {}
    return facts["status"]


def item1(facts: dict):
    why, rows = film_check(P / "out", DRAFTS)
    st = pipeline_status(facts)
    for lang, sfx in LANGS:
        nod = st.get(lang, {}).get("nod", "")
        if not nod.startswith("✅"):
            why.append(f"{lang} 的草渲点头记录不是 ✅（{clip(nod, 60) or 'pipeline.py status 没打出这一行'}）")
        fresh = st.get(lang, {}).get("final", "")
        if fresh != "✅ 新鲜":
            why.append(f"{lang} 的 out/final{sfx}.mp4 不是「✅ 新鲜」（{clip(fresh, 60) or 'pipeline.py status 没打出这一行'}）")
    base, secs = [], {}
    for lang, sfx in LANGS:
        d = DRAFTS / f"draft{sfx}.mp4"
        got = probe(d) if d.is_file() else None
        secs[lang] = rows.get(lang, {}).get("sec") or (got[3] if got else 0.0)
        if got is None:
            base.append(f"{lang} 草渲 {d} 不在")
        else:
            note = f"{lang} 草渲 {got[3]:.2f} 秒（md5 {digest(d, 'md5')[:8]}，{stamp(d.stat().st_mtime)}）"
            base.append(note + ("" if digest(d, "md5") == DRAFT_MD5[lang] else "，跟制作层报告里的不是同一份"))
    facts["secs"] = secs
    info("草渲基线：" + "；".join(base))
    if why:
        return False, "；".join(clip(w, 170) for w in why[:6]) + (f" 等 {len(why)} 处" if len(why) > 6 else "")
    return True, "；".join(f"{lang} {r['w']}×{r['h']}，{r['fps']:.2f} fps，{r['sec']:.2f} 秒（草渲 {r['draft']:.2f} 秒，差 {abs(r['sec'] - r['draft']):.2f} 秒），{r['mb']:.0f} MB，{r['vcodec']}/{r['acodec']}" for lang, r in rows.items()) + "；草渲点头 zh、en 都是 ✅，out/final 新鲜"


# ── ② 成片 qa --check ────────────────────────────────────────────────────────
def qa_check(project: pathlib.Path, out: pathlib.Path):
    """② → [(组名, 过没过, 证据)]。六组各在一个集目录的临时复制品里跑：互不抢 out/frames*，也不动工作区。"""
    have = [(lang, sfx) for lang, sfx in LANGS if (out / f"final{sfx}.mp4").is_file()]
    rows = [(f"{lang} 全部", False, f"没有 out/final{sfx}.mp4，没体检") for lang, sfx in LANGS if (lang, sfx) not in have]
    if not have:
        return rows
    ignore = shutil.ignore_patterns("node_modules", "out", ".temp", "__pycache__")
    with tempfile.TemporaryDirectory(prefix="s01-viral-final-qa-") as tmp:

        def one(job):
            i, (lang, sfx, (label, extra, floor, want)) = job
            copy = pathlib.Path(tmp) / str(i) / project.name
            shutil.copytree(project, copy, ignore=ignore)
            (copy / "out").mkdir()
            shutil.copy2(out / f"final{sfx}.mp4", copy / "out" / f"final{sfx}.mp4")
            flag = ["--lang", lang] if lang != "zh" else []
            code, text = run(pipeline(copy, "qa", "--video", f"out/final{sfx}.mp4", *extra, *flag, "--check"), WS)
            frames = len(re.findall(r"^\S+ @ [\d.]+s -> ", text, re.M))
            skipped = [line.strip() for line in text.splitlines() if "跳过未知句 id" in line]
            sumline = next((line.strip() for line in reversed(text.splitlines()) if "FAIL" in line and "WARN" in line), "")
            ok = code == 0 and frames >= floor and sumline.startswith(want) and not skipped
            return (f"{lang} {label}", ok, f"抽 {frames} 帧" + (f"「{sumline}」" if sumline else "") + ("" if ok else f"，退出码 {code}" + (f"，{clip(skipped[0], 80)}" if skipped else "")))

        with cf.ThreadPoolExecutor(6) as ex:
            rows += list(ex.map(one, enumerate((lang, sfx, group) for lang, sfx in have for group in QA_GROUPS)))
    return rows


def item2(facts: dict):
    rows = qa_check(P, P / "out")
    lost = [row for row in rows if not row[1]]
    if lost:
        return False, "；".join(f"{name}：{why}" for name, _, why in lost)
    return True, "六组都抽了帧、总结句原样：" + "｜".join(f"{name} {why}" for name, _, why in rows)


# ── ③ 字幕 ───────────────────────────────────────────────────────────────────
def caption_check(project: pathlib.Path, out: pathlib.Path):
    """③ → (没过的原因, 证据)。拿 captions.py 现算一份到临时目录，跟 out/ 里的逐字节比；条数跟逐字稿的句数比。"""
    why, ev = [], []
    with tempfile.TemporaryDirectory(prefix="s01-viral-final-caps-") as tmp:
        for lang, sfx in LANGS:
            narr = project / f"script/narration{sfx}.json"
            try:
                n = len(json.loads(narr.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                n = None
            code, text = run(["uv", "run", "--no-project", str(T / "scripts" / "captions.py"), "--project", str(project), "--lang", lang, "--out", tmp], WS)
            for fmt in ("srt", "vtt"):
                have, want, name = out / f"captions{sfx}.{fmt}", pathlib.Path(tmp) / f"captions{sfx}.{fmt}", f"out/captions{sfx}.{fmt}"
                if not have.is_file():
                    why.append(f"没有 {name}")
                    continue
                cues = have.read_text(encoding="utf-8").count(" --> ")
                if n is None:
                    why.append(f"{name}：读不出 {narr.name}，句数没得比")
                elif cues != n:
                    why.append(f"{name} 是 {cues} 条，逐字稿 {n} 句")
                if code != 0 or not want.is_file():
                    why.append(f"{name}：captions.py 现算不出来（{clip(text.strip()[-120:], 120)}）")
                elif not same_bytes(have, want):
                    why.append(f"{name} 跟 captions.py 按现在的配音和时序现算的不一样")
                ev.append(f"{lang} {fmt} {cues} 条")
    return why, ev


def item3(facts: dict):
    why, ev = caption_check(P, P / "out")
    if why:
        return False, "；".join(clip(w, 160) for w in why)
    return True, f"out/ 里 srt、vtt 中英各一份，{'、'.join(ev)}，条数等于逐字稿的句数，四份都跟 captions.py 现算的逐字节一致"


# ── ④ 交付 ───────────────────────────────────────────────────────────────────
def episode_title() -> str | None:
    """集标题，事实源是工作区的 series.json（本机文件，不入库），deliver 就是拿它起名的。"""
    try:
        data = json.loads((WS / "series.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return next((e.get("title") for s in data.get("seriesList", []) if s.get("id") == SERIES for e in s.get("episodes", []) if e.get("path") == f"episodes/{SERIES}/{SLUG}"), None)


def delivery_files(out: pathlib.Path, dest: pathlib.Path, title: str):
    """④ 的文件部分 → (没过的原因, 证据)。名字跟 deliver 同一个判法：<标题> vN[.en].mp4，字幕同名换扩展名。"""
    scan = deliver_mod().scan_versions
    if not dest.is_dir():
        return [f"没有交付目录 {dest}"], []
    why, ev = [], []
    names = sorted(p.name for p in dest.iterdir() if p.is_file())
    why += [f"交付目录里留着没写完的 {n}" for n in names if n.endswith(".part")]
    for lang, sfx in LANGS:
        vers = scan(names, title, sfx)
        if not vers:
            why.append(f"没有「{title} vN{sfx}.mp4」")
            continue
        name, film = vers[-1][1], dest / vers[-1][1]
        ev.append(f"{lang}「{name}」")
        if not same_bytes(film, out / f"final{sfx}.mp4"):
            why.append(f"交付目录里的 {name} 跟 out/final{sfx}.mp4 不是逐字节一致")
        for fmt in ("srt", "vtt"):
            cap, src = film.with_name(film.stem + f".{fmt}"), out / f"captions{sfx}.{fmt}"
            if not cap.is_file():
                why.append(f"交付目录里没有 {cap.name}")
            elif not same_bytes(cap, src):
                why.append(f"交付目录里的 {cap.name} 跟 out/ 里的不是逐字节一致")
    return why, ev


def item4(facts: dict):
    title = episode_title()
    if not title:
        return False, f"工作区的 series.json 里没有 {SERIES}/{SLUG} 这一条，deliver 不知道成片叫什么、放哪"
    dest = FILMS / SERIES
    why, ev = delivery_files(P / "out", dest, deliver_mod().sanitize(title))
    st = pipeline_status(facts)
    for lang, sfx in LANGS:
        code, text = run(pipe("deliver", "--dry-run", "--lang", lang), WS)
        if "与最新版本字节一致，跳过" in text:
            ev.append(f"{lang} deliver --dry-run「与最新版本字节一致，跳过」")
        else:
            why.append(f"{lang} 的 deliver --dry-run 没说「与最新版本字节一致，跳过」（{tail((text.strip().splitlines() or ['没输出'])[-1], 110)}）")
        arc = st.get(lang, {}).get("archive", "")
        if re.fullmatch(r"v\d+（\d{4}-\d{2}-\d{2}），之后旁白没改", arc):
            ev.append(f"{lang} 归档「{arc}」")
        else:
            why.append(f"{lang} 的归档现状是「{clip(arc, 90) or 'pipeline.py status 没打出这一行'}」，该是「vN（日期），之后旁白没改」")
    facts["title"] = title
    if why:
        return False, "；".join(clip(w, 170) for w in why)
    return True, f"~/Documents/video/{SERIES}/ 里 " + "、".join(ev[:2]) + " 跟 out/final*.mp4 逐字节一致，4 份字幕同名带出、同字节；" + "；".join(ev[2:])


# ── ⑤ 家目录收一份 ───────────────────────────────────────────────────────────
def home_check():
    """⑤ → (没过的原因, 证据)。脚本不自己跑 pull（它会重写 data/videos/README.md 和 SHA256SUMS、重克隆 finished/ 和 takes/），
    查的是 pull 退出码 0 对应的现状：finished/claude-code-viral/ 跟交付目录逐个文件同哈希、check 过、README 的成片数跟目录对得上。"""
    why, ev = [], []
    try:
        spec = importlib.util.spec_from_file_location("videos", HOME / "skills/influence/scripts/videos.py")
        videos = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(videos)
    except Exception as e:  # noqa: BLE001  加载不了就是没过，原因照实写
        return [f"videos.py 加载不了：{type(e).__name__}: {e}"], ev
    if SERIES not in videos.SERIES:
        why.append(f"videos.py 的 SERIES 里没有 {SERIES}")
    if videos.OUT.resolve() != (HOME / "data/videos").resolve() or videos.FILMS.resolve() != FILMS.resolve():
        why.append("videos.py 认的家目录或交付根，不是这里验的那两个")
    fin = videos.OUT / "finished" / SERIES
    if not fin.is_dir():
        why.append(f"没有 data/videos/finished/{SERIES}/")
    else:
        films = sorted(p.name for p in fin.rglob("*.mp4") if p.is_file() and not p.is_symlink())
        for word, tail in (("中文", r".+ v\d+\.mp4"), ("英文", r".+ v\d+\.en\.mp4")):
            if not [n for n in films if re.fullmatch(tail, n)]:
                why.append(f"data/videos/finished/{SERIES}/ 里没有{word}成片")
        want, have = (videos.digests(FILMS / SERIES) if (FILMS / SERIES).is_dir() else {}), videos.digests(fin)
        diff = sorted(k for k in want.keys() | have.keys() if want.get(k) != have.get(k))
        if diff:
            why.append(f"data/videos/finished/{SERIES}/ 跟 ~/Documents/video/{SERIES}/ 有 {len(diff)} 个文件对不上：" + "、".join(clip(x, 80) for x in diff[:4]))
        else:
            ev.append(f"finished/{SERIES}/ 的 {len(have)} 个文件跟交付目录逐个同哈希")
    code, text = run([sys.executable, "-B", str(HOME / "skills/influence/scripts/videos.py"), "check"], HOME)
    last = clip((text.strip().splitlines() or ["没输出"])[-1], 90)
    (ev if code == 0 else why).append(f"check「{last}」" + ("" if code == 0 else f"，退出码 {code}"))
    readme = videos.OUT / "README.md"
    m = re.search(r"\| `finished/` \| (\d+) 个视频", readme.read_text(encoding="utf-8")) if readme.is_file() else None
    total = sum(1 for p in (videos.OUT / "finished").rglob("*.mp4") if p.is_file() and not p.is_symlink())
    if not m:
        why.append("data/videos/README.md 里找不到 finished 那一行的成片数")
    elif int(m.group(1)) != total:
        why.append(f"data/videos/README.md 写 {m.group(1)} 个视频，目录里实际 {total} 个，pull 没在收完成片之后跑")
    else:
        ev.append(f"README 写 {total} 个视频，跟目录里的一样")
    return why, ev


def item5(facts: dict):
    why, ev = home_check()
    if why:
        return False, "；".join(clip(w, 170) for w in why)
    return True, f"videos.py 的 SERIES 里有 {SERIES}；" + "；".join(ev)


# ── ⑥ 文档状态 ───────────────────────────────────────────────────────────────
def dates_in(text: str, today: datetime.date):
    """文里写着的日期 → [(日期, 原样写法)]。只写月日的，年份取离今天最近的那个；不是日子的数字对不上。"""
    out = []
    for m in DATE.finditer(text):
        try:
            if m.group(1):
                day = datetime.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            else:
                day = min((datetime.date(y, int(m.group(2)), int(m.group(3))) for y in (today.year - 1, today.year, today.year + 1)), key=lambda d: abs((d - today).days))
        except ValueError:
            continue
        out.append((day, m.group(0)))
    return out


def sec_of(m) -> float:
    """DUR 的一处匹配 → 秒。四种写法：「4 分 29 秒」「4.5 分」「268.84 秒」「4:29」。"""
    if m.group(1):
        return int(m.group(1)) * 60 + float(m.group(2))
    if m.group(3):
        return float(m.group(3)) * 60
    if m.group(4):
        return float(m.group(4))
    return int(m.group(5)) * 60 + int(m.group(6))


def sentence(line: str, m) -> tuple[str, int]:
    """m 所在的那一句 → (这一句, m 在句里的位置)。句界是 。；！？。"""
    start = max(line.rfind(c, 0, m.start()) for c in BOUNDS) + 1
    ends = [i for i in (line.find(c, m.end()) for c in BOUNDS) if i >= 0]
    return line[start:min(ends) if ends else len(line)], m.start() - start


def lumped(line: str, m) -> bool:
    """这句「没看／待复核」是不是把标题也算了进去：句里有「标题」，而这话落的不只是封面。"""
    seg, rel = sentence(line, m)
    if "标题" not in seg:
        return False
    i = seg.rfind("封面", 0, rel)
    if i < 0:
        return True
    j = seg.rfind("标题", 0, i)
    if j >= 0 and not re.search(r"[，。；;！？：]", seg[j + 2:i]):
        return True  # 「标题与封面」连着写，后面跟着没看／待复核
    return "封面" not in seg[:rel].rsplit("，", 1)[-1]  # 话前面那个分句里没再点出「封面」，主语就还是标题和封面


def docs_check(docs: dict[str, str], secs: dict[str, float], anchors: set, today: datetime.date):
    """⑥ → (没过的原因, 证据)。docs 是 {文件名: 全文}，secs 是两版实测秒数，anchors 是成片落盘那几天的日期（没交付就是空集）。"""
    why, ev = [], []
    for name, text in docs.items():
        if not text.strip():
            why.append(f"{name} 读不到")
            continue
        lines = text.splitlines()
        if stale := [w for w in STALE if w in text]:
            why.append(f"{name} 还有「{'」「'.join(stale)}」")
        dated = [(d, raw) for sent in re.split(f"[{re.escape(BOUNDS)}\n]", text) if DELIVER.search(sent) for d, raw in dates_in(sent, today)]
        if anchors:
            if not [raw for d, raw in dated if d in anchors]:
                why.append(f"{name} 没写对交付日期（成片是 {'、'.join(sorted(d.isoformat() for d in anchors))} 落盘的，文中" + (f"写的是 {'、'.join(dict.fromkeys(raw for _, raw in dated))}" if dated else "没带日期的交付句") + "）")
        elif not [1 for d, _ in dated if APPROVED <= d <= today]:
            why.append(f"{name} 没写交付日期")
        toks = [(m.start(), sec_of(m), m.group(0)) for m in DUR.finditer(text)]
        used, got = set(), []
        for lang, sec in secs.items():
            hit = next((t for t in toks if t[0] not in used and abs(t[1] - sec) <= 1.0), None)
            if hit:
                used.add(hit[0])
                got.append(f"{lang}「{hit[2]}」")
            else:
                why.append(f"{name} 没写 {lang} 版的时长（实测 {sec:.2f} 秒，要差 1 秒以内）")
        if got:
            ev.append(f"{name} 时长 {'、'.join(got)}")
        if not [line for line in lines if "Documents/video" in line and SERIES in line]:
            why.append(f"{name} 没写交付位置（要写到 ~/Documents/video/{SERIES}/）")
        if "标题与封面待人工复核" in text:
            why.append(f"{name} 那句「标题与封面待人工复核」还在")
        for line in lines:
            hit = next((m for m in PENDING.finditer(line) if lumped(line, m)), None)
            if hit:
                why.append(f"{name} 还把标题跟封面绑在一起写着没看／待复核：「{clip(line[max(0, line.rfind('标题', 0, hit.start())):hit.end()], 60)}」")
        if not [line for line in lines if "草渲" in line and OKDRAFT.search(line) and any(d == APPROVED for d, _ in dates_in(line, today))]:
            why.append(f"{name} 没写主人 12-30 看过草渲、说可以")
        cover = next(((line, m) for line in lines for m in PENDING.finditer(line) if "封面" in sentence(line, m)[0] and not lumped(line, m)), None)
        if cover:
            ev.append(f"{name}「{clip(cover[0][max(0, cover[1].start() - 8):cover[1].end() + 2], 40)}」")
        else:
            why.append(f"{name} 没写封面没单独看过")
    return why, ev


def item6(facts: dict):
    docs = {name: path.read_text(encoding="utf-8") if path.is_file() else "" for name, path in (("README.md", P / "README.md"), ("series.md", WS / "series.md"))}
    anchors: set = set()
    for f in (FILMS / SERIES).glob("*.mp4") if (FILMS / SERIES).is_dir() else []:
        s = f.stat()
        anchors |= {datetime.date.fromtimestamp(s.st_mtime), datetime.date.fromtimestamp(s.st_ctime)}
    why, ev = docs_check(docs, facts.get("secs") or {}, anchors, datetime.date.today())
    if why:
        return False, "；".join(clip(w, 170) for w in why)
    return True, "README.md 和 series.md 都没有「草渲待审」「未终渲」「未交付」；" + "；".join(ev) + f"；两份都写了交付日期和 ~/Documents/video/{SERIES}/"


# ── ⑦ 过关线 ─────────────────────────────────────────────────────────────────
def gates():
    """⑦ → [(名, 过没过, 证据)]。系列级的两个脚本只认提到这一集的行，旧集的账不在这件里。"""
    rows = []
    code, text = run(["uv", "run", "--no-project", str(T / "scripts" / "check_series.py")], WS)
    mine = [line.strip() for line in text.splitlines() if (SLUG in line or SERIES in line) and re.match(r"\s*(FAIL|WARN)\b", line)]
    total = next((line.strip() for line in text.splitlines() if line.startswith(">> 系列一致性")), "")
    fails, warns = [x for x in mine if x.startswith("FAIL")], [x for x in mine if x.startswith("WARN")]
    rows.append(("check_series.py", bool(total) and not mine, f"提到这一集 FAIL {len(fails)} · WARN {len(warns)}" + (f"，全工作区「{clip(total, 90)}」" if total else "，没打出总结行") + (f"；{clip(mine[0], 130)}" if mine else "")))
    code, text = run(["uv", "run", "--no-project", str(T / "scripts" / "verify_skeleton.py"), "--strict"], WS)
    mine = [line.strip() for line in text.splitlines() if SLUG in line]
    rows.append(("verify_skeleton.py --strict", (code == 0 or ">> 未登记漂移" in text) and not mine, f"提到这一集 {len(mine)} 行" + (f"；{clip(mine[0], 130)}" if mine else "")))
    code, text = run(["./node_modules/.bin/tsc", "--noEmit"], P / "video")
    rows.append(("tsc --noEmit", code == 0, f"退出码 {code}" + ("" if code == 0 else f"；{clip(text.strip()[-200:], 200)}")))
    for label, cmd in (("视觉层测试", ["pnpm", "test:visual"]), ("运动层测试", ["node", "--test", "scripts/motion.test.ts"])):
        code, text = run(cmd, P / "video")
        got = {k: int(v) for k, v in re.findall(r"^[ℹ#]\s*(tests|pass|fail)\s+(\d+)", text, re.M)}
        ok = code == 0 and got.get("tests", 0) > 0 and got.get("fail") == 0 and got.get("pass") == got.get("tests")
        rows.append((label, ok, f"{got.get('pass', '?')} 过 {got.get('fail', '?')} 败" + ("" if ok else f"，退出码 {code}；{clip(text.strip()[-200:], 200)}")))
    return rows


def item7(facts: dict):
    rows = gates()
    lost = [row for row in rows if not row[1]]
    if lost:
        return False, "；".join(f"{name}：{why}" for name, _, why in lost)
    return True, "｜".join(f"{name} {why}" for name, _, why in rows)


# ── ⑧ 内容没动 ───────────────────────────────────────────────────────────────
def content_check(episode: pathlib.Path, tag: str, frozen: tuple, audio: str, pins: tuple):
    """⑧ → (没过的原因, 证据)。git diff 拿标签当基准；配音不入库，另拿整体摘要跟钉住的比。
    episode 是集目录：frozen 和 audio 都是相对集目录的路径，git 的 pathspec 也相对它认，传工作区根会一个都查不到（12-30 协调者在真实工作区里撞到）。"""
    code, text = git("rev-parse", "--verify", "--quiet", tag + "^{commit}", cwd=episode)
    if code != 0:
        return [f"基准标签 {tag} 不存在"], []
    why, ev = [], [f"基准 {tag} = {text.strip()[:7]}"]
    if git("merge-base", "--is-ancestor", tag, "HEAD", cwd=episode)[0] != 0:
        why.append(f"标签 {tag} 不在 HEAD 的历史上")
    moved = [x.strip() for x in git("-c", "core.quotePath=false", "diff", "--name-only", tag, "--", *frozen, cwd=episode)[1].splitlines()]
    new = [line[3:].strip() for line in git("-c", "core.quotePath=false", "status", "--porcelain", "--untracked-files=all", "--", *frozen, cwd=episode)[1].splitlines() if line.startswith("??")]
    if moved:
        why.append(f"相对 {tag} 变了 {len(moved)} 个：" + "、".join(clip(x, 90) for x in moved[:5]))
    if new:
        why.append(f"{tag} 里没有的新文件 {len(new)} 个：" + "、".join(clip(x, 90) for x in new[:5]))
    sha, n, _ = audio_state(episode / audio)
    if (sha, n) == pins[:2]:
        ev.append(f"配音 {n} 个文件跟钉住的摘要一致")
    else:
        root = episode / audio
        late = [f.relative_to(root).as_posix() for f in sorted(root.rglob("*")) if f.is_file() and f.name != ".DS_Store" and f.stat().st_mtime > pins[2] + 0.001]
        why.append(f"配音目录跟写脚本时不一样了（现在 {n} 个文件，原来 {pins[1]} 个；修改时间晚于基线的：{'、'.join(clip(x, 60) for x in late[:6]) or '说不出是哪几个'}）")
    return why, ev


def item8(facts: dict):
    why, ev = content_check(P, BASE, FROZEN, AUDIO, (AUDIO_SHA, AUDIO_N, AUDIO_NEWEST))
    if ev:
        info("；".join(ev))
    return (not why), ("；".join(clip(w, 170) for w in why) if why else f"逐字稿、分镜、场景、章节标题、配音都跟标签 {BASE} 一样")


# ── ⑨ 只动该动的 ─────────────────────────────────────────────────────────────
def item9(facts: dict):
    code, base = git("merge-base", "origin/main", "HEAD")
    base = base.strip()
    if code != 0:
        return False, f"找不到 origin/main 跟 HEAD 的共同祖先（{clip(base, 120)}）"
    committed = [x.strip() for x in git("-c", "core.quotePath=false", "diff", "--name-only", base, "HEAD")[1].splitlines()]  # quotePath=false：中文名不转义
    pending = [line[3:].strip() for line in git("-c", "core.quotePath=false", "status", "--porcelain", "--untracked-files=all")[1].splitlines()]
    changed = sorted(set(committed) | set(pending))
    outside = [x for x in changed if not x.startswith(ALLOWED)]
    if outside:
        return False, f"相对 origin/main 改了 {len(changed)} 个文件，有 {len(outside)} 个不在该动的地方：" + "、".join(clip(x, 110) for x in outside[:6])
    return True, f"相对 origin/main（{base[:7]}）改了 {len(committed)} 个文件、未提交 {len(pending)} 处，都在本集目录、series.md、vibe-video.toml、videos.py、issue.md 里"


# ── ⑩ 能公开 ─────────────────────────────────────────────────────────────────
AV_KINDS = (
    (lambda h: h[4:8] == b"ftyp" and h[8:12].strip() not in (b"heic", b"heix", b"mif1", b"avif", b"msf1"), "mp4、m4a、mov 一类的容器"),
    (lambda h: h[:4] in (b"RIFF", b"RIFX") and h[8:12] in (b"WAVE", b"AVI "), "WAV 或 AVI"),
    (lambda h: h[:3] == b"ID3" or h[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2", b"\xff\xf1", b"\xff\xf9"), "MP3 或 AAC 裸流"),
    (lambda h: h[:4] == b"OggS", "Ogg"),
    (lambda h: h[:4] == b"\x1aE\xdf\xa3", "Matroska 或 WebM"),
    (lambda h: h[:4] in (b"fLaC", b"MAC ", b"MThd"), "FLAC、APE 或 MIDI"),
    (lambda h: h[:5] == b"#!AMR", "AMR"),
    (lambda h: h[:4] in (b"\x00\x00\x01\xba", b"\x00\x00\x01\xb3"), "MPEG"),
    (lambda h: h[4:8] == b"\x06\x0e\x2b\x34", "MXF"),
    (lambda h: h[:4] == b".RMF", "RealMedia"),
    (lambda h: h[:8] == b"\x30\x26\xb2\x75\x8e\x66\xcf\x11", "ASF（wma、wmv）"),
    (lambda h: h[:3] == b"FLV", "FLV"),
)


def sniff(head: bytes, path: str) -> str:
    """像音视频就说是哪种，不像返回空串。先认扩展名，再认文件头。"""
    ext = path.rsplit(".", 1)[-1].lower() if "." in path.rsplit("/", 1)[-1] else ""
    if ext in AV_EXT:
        return f"扩展名 {ext}"
    return next((name for hit, name in AV_KINDS if hit(head)), "")


def media_free(repo: pathlib.Path):
    """⑩ → (命中的清单或 None, 说明)。分支独有、origin/main 没有的每个 blob 都读文件头，中间版本也算。"""
    code, text = git("rev-list", "--objects", "origin/main..HEAD", cwd=repo)
    if code != 0:
        return None, f"git rev-list 跑不了：{clip(text, 120)}"
    hits, n = [], 0
    try:
        p = subprocess.Popen(["git", "cat-file", "--batch"], cwd=repo, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        for line in text.splitlines():
            sha, _, path = line.partition(" ")
            p.stdin.write((sha + "\n").encode())
            p.stdin.flush()
            head = p.stdout.readline().split()
            if len(head) < 3 or not head[2].isdigit():
                return None, "git cat-file 读不出来"
            size = int(head[2])
            body = p.stdout.read(size)
            p.stdout.read(size - len(body) + 1)
            if head[1] == b"blob":
                n += 1
                if kind := sniff(body[:16], path):
                    hits.append(f"{path or sha[:7]}（{kind}）")
        p.stdin.close()
        p.wait()
    except OSError as e:
        return None, f"git cat-file 读不了：{e}"
    return hits, n


def item10(facts: dict):
    hits, note = media_free(REPO)
    if hits is None:
        return False, note
    if hits:
        return False, f"分支独有的 {note} 个 blob 里有音视频：" + "、".join(clip(x, 110) for x in hits[:6])
    return True, f"分支独有的 {note} 个 blob，按扩展名和文件头两头查，没有音视频"


ITEMS = ((1, "终渲成片", item1), (2, "成片 qa --check", item2), (3, "字幕", item3), (4, "交付", item4), (5, "家目录收一份", item5), (6, "文档状态", item6), (7, "过关线", item7), (8, "内容没动", item8), (9, "只动该动的", item9), (10, "能公开", item10))


def main() -> int:
    for k in ("VIBE_VIDEO_HOME", "VIBE_VIDEO_WORKSPACE", "MAXWELL_HOME", "VIBE_VIDEO_TTS_STORE"):  # 这几个能把工具指到别处，一律不认
        os.environ.pop(k, None)
    os.environ["VIBE_VIDEO_DELIVER_ROOT"] = str(FILMS)
    try:
        os.chdir(WS)
    except OSError as e:
        sys.exit(f"工作区不在：{WS}（{e}）")
    t0 = time.time()
    facts = {}
    head, sha = git("rev-parse", "--abbrev-ref", "HEAD")[1].strip(), git("rev-parse", "--short", "HEAD")[1].strip()
    dirty = len(git("status", "--porcelain", "--untracked-files=all")[1].splitlines())
    skill = run(["git", "--no-optional-locks", "-C", str(T), "rev-parse", "--short", "HEAD"], "/")[1].strip()
    info(f"被验的是 {head}@{sha}（未提交 {dirty} 处）· vibe-video@{skill} · {time.strftime('%Y-%m-%d %H:%M')}")
    for n, label, fn in ITEMS:
        try:
            ok, detail = fn(facts)
        except Exception as e:  # noqa: BLE001  检查自己出错了也算没过，写明是脚本的错
            ok, detail = False, f"检查自己出错了：{type(e).__name__}: {e}"
        judge(n, label, ok, detail)
    print(f"   用时 {time.time() - t0:.0f} 秒")
    print("全部通过" if not bad else f"{len(bad)} 项没过：第 {'、'.join(map(str, bad))} 条")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
