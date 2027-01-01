"""验收：claude-code-viral 第一集 s01-agent-loop 的制作层，停在给主人看草渲。

用法：在 maxwell 仓库的工作目录里跑 `python3 -B check.py`。全过退出 0，有一处不过退出 1。
过关线：pipeline.py check 零 FAIL（改动句复核 RISKY=0、REWRITE=0）、check_series.py 这一集零 FAIL、
verify_skeleton.py 没有这一集的漂移、两版草渲 1920×1080 30fps 且实测 3 到 5 分钟、
pipeline.py qa --check 零 FAIL、tsc 零错误；开头是主人定的 H2，片尾有署源句。
"""
import json, os, pathlib, re, struct, subprocess, sys, tomllib

HOME = pathlib.Path(__file__).resolve().parents[3]
T = pathlib.Path(os.environ.get("VIBE_VIDEO_HOME") or "~/.claude/skills/vibe-video").expanduser()
WS = pathlib.Path("data/videos/source").resolve()
P = WS / "episodes/claude-code-viral/s01-agent-loop"
SLUG, SERIES = "s01-agent-loop", "claude-code-viral"
HOOK_ZH = "这是你用 AI 写代码时最烦的一步：它给命令，你复制、粘贴、回车，再把结果贴回去。"
HOOK_EN = "This is the most tedious step of coding with AI: it hands you a command, and you copy, paste, press Enter, then paste the output back."
CREDIT_ZH = "内容整理自开源课程 Learn Claude Code。"
CREDIT_EN = "This episode draws on the open-source course Learn Claude Code."
WINDOW = (180.0, 300.0)
bad: list[str] = []


def run(cmd, cwd):
    """(退出码, 输出)。目录或程序不在也算不通过（127），不抛异常：集还没建的时候每一项都要报出来。"""
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="replace")
    except OSError as e:
        return 127, f"{e}"
    return r.returncode, r.stdout + r.stderr


def pipe(*args):
    return ["uv", "run", "--no-project", str(T / "scripts" / "pipeline.py"), "--project", str(P), *args]


def judge(ok: bool, label: str, detail: str) -> None:
    print(f"{'✅' if ok else '❌'} {label}：{detail}")
    if not ok:
        bad.append(label)


def rows(path: pathlib.Path):
    if not path.is_file():
        return []
    return [[c.strip() for c in line.strip().strip("|").split("|")] for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("|")]


# ── 1 内容门：build + check（中英），分镜↔场景互比、动效互比一并带上 ──────────────
code, out = run(pipe("check", "--check-scenes", "--check-motion"), WS)
gate = [line.strip() for line in out.splitlines() if line.lstrip().startswith(("FAIL", "❌", ">>")) or "内容门" in line]
judge(code == 0 and not any(line.lstrip().startswith("FAIL") for line in out.splitlines()), "pipeline.py check", f"退出码 {code}；" + "；".join(gate[-8:]))
words = [line.strip() for line in out.splitlines() if line.startswith("句数") or line.startswith("估算时长")]
print("   " + " | ".join(words))

try:
    zh = json.loads((P / "script/narration.json").read_text(encoding="utf-8"))
    en = json.loads((P / "script/narration.en.json").read_text(encoding="utf-8"))
except (OSError, ValueError) as e:
    zh = en = []
    judge(False, "逐字稿派生物", f"{e}")
if zh and en:
    judge([s["id"] for s in zh] == [s["id"] for s in en], "中英句 id 对齐", f"中文 {len(zh)} 句、英文 {len(en)} 句")
    judge(zh[0]["id"] == "p0-01" and zh[0]["text"] == HOOK_ZH, "开头是 H2（中文）", zh[0]["text"])
    judge(en[0]["id"] == "p0-01" and en[0]["text"] == HOOK_EN, "开头是 H2（英文）", en[0]["text"])
    judge(zh[-1]["id"] == "p4-06" and zh[-1]["text"] == CREDIT_ZH, "片尾署源句（中文）", zh[-1]["id"] + " " + zh[-1]["text"])
    judge(en[-1]["id"] == "p4-06" and en[-1]["text"] == CREDIT_EN, "片尾署源句（英文）", en[-1]["id"] + " " + en[-1]["text"])

# ── 2 ④⑤ 的核验表：结论行都是 0，逐句表里没有判 RISKY / REWRITE 的行 ───────────────
review = P / "script/review"
names = ("4A-veracity.md", "4B-accessibility.md", "4C-translation.md", "5-prose-review.md")
text = {n: (review / n).read_text(encoding="utf-8") if (review / n).is_file() else "" for n in names}
judge(all(text.values()), "④⑤ 核验表在位", f"{sum(bool(v) for v in text.values())}/{len(names)} 份")
pair = lambda s: [tuple(map(int, m)) for m in re.findall(r"❌ RISKY (\d+) 句 · ✏️ REWRITE (\d+) 句", s)]
judge(pair(text["4A-veracity.md"])[:1] == [(0, 0)], "④A 真实性", f"RISKY/REWRITE {pair(text['4A-veracity.md'])[:1]}")
judge(pair(text["4C-translation.md"])[:1] == [(0, 0)], "④C 译文保真", f"RISKY/REWRITE {pair(text['4C-translation.md'])[:1]}")
judge((m := re.search(r"REWRITE (\d+) 句", text["4B-accessibility.md"])) is not None and m.group(1) == "0", "④B 易懂性", f"REWRITE {m.group(1) if m else '找不到'} 句")
judge(bool(text["5-prose-review.md"].rstrip().endswith("REWRITE 0 处")) or "REWRITE 0 处" in text["5-prose-review.md"], "⑤ 成文评审", "文中有 REWRITE 0 处" if "REWRITE 0 处" in text["5-prose-review.md"] else "没找到 REWRITE 0 处")
left = [f"{n}:{c[0]}" for n, s in text.items() for c in rows(review / n) if c and re.fullmatch(r"p\d-\d\d", c[0]) and any(x.startswith(("❌", "✏️")) for x in c[1:])]
judge(not left, "核验表逐句行", "没有判 RISKY / REWRITE 的行" if not left else "、".join(left))

# ── 3 系列一致性：只看这一集的 FAIL（旧集的死链不在这件里）──────────────────────────
code, out = run(["uv", "run", "--no-project", str(T / "scripts/check_series.py")], WS)
mine = [line.strip() for line in out.splitlines() if line.lstrip().startswith("FAIL") and (SLUG in line or SERIES in line)]
judge(not mine, "check_series.py", f"这一集 FAIL {len(mine)} 条（全工作区 FAIL {sum(l.lstrip().startswith('FAIL') for l in out.splitlines())} 条，退出码 {code}）" + ("" if not mine else "：" + mine[0][:200]))

code, out = run(["uv", "run", "--no-project", str(T / "scripts/verify_skeleton.py")], WS)
mine = [line for line in out.splitlines() if SLUG in line]
judge(not mine, "verify_skeleton.py", f"提到这一集 {len(mine)} 行" + ("" if not mine else "：" + mine[0][:200]))

credit = tomllib.loads((WS / "vibe-video.toml").read_text(encoding="utf-8")).get("check_series", {}).get("source_credit", {}).get(SLUG, {})
judge(credit.get("narration_ids") == ["p4-06"] and bool(credit.get("scene_stems")), "署源位登记", f"narration_ids={credit.get('narration_ids')} scene_stems={credit.get('scene_stems')}")


# ── 4 草渲：自己读 mp4 的壳，量分辨率、帧数和时长 ─────────────────────────────────
def probe(path: pathlib.Path):
    """(宽, 高, 帧数, 秒)。只认 moov 里的 mvhd / tkhd / stts。"""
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
        nonlocal got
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
                        if k3 == b"hdlr" and data[s3 + 8:s3 + 12] == b"vide":
                            trak["video"] = True
                        if k3 == b"minf":
                            for k4, s4, e4 in walk(s3, e3):
                                if k4 == b"stbl":
                                    for k5, s5, e5 in walk(s4, e4):
                                        if k5 == b"stts":
                                            n = struct.unpack(">I", data[s5 + 4:s5 + 8])[0]
                                            trak["frames"] = sum(struct.unpack(">I", data[s5 + 8 + i * 8:s5 + 12 + i * 8])[0] for i in range(n))
            if trak["video"]:
                got.update(trak)
    return int(round(got.get("w", 0))), int(round(got.get("h", 0))), got.get("frames", 0), round(got.get("sec", 0.0), 2)


for lang, name, flag in (("zh", "draft.mp4", []), ("en", "draft.en.mp4", ["--lang", "en"])):
    video = P / "out" / name
    if not video.is_file():
        judge(False, f"草渲 {lang}", f"没有 {video.relative_to(pathlib.Path.cwd())}")
        continue
    w, h, frames, sec = probe(video)
    fps = round(frames / sec, 2) if sec else 0
    judge((w, h) == (1920, 1080) and abs(fps - 30) < 0.1 and WINDOW[0] <= sec <= WINDOW[1], f"草渲 {lang}", f"{w}×{h}，{fps} fps，{sec:.2f} 秒（{int(sec // 60)} 分 {sec % 60:05.2f} 秒），{video.stat().st_size // 1048576} MB")
    for label, extra in (("全幕", ["--scene", "P0", "--scene", "P1", "--scene", "P2", "--scene", "P3", "--scene", "P4"]), ("末 6 句", ["--last-n", "6"]), ("beat 头部", ["--beat-heads", "4"])):
        code, out = run(pipe("qa", "--video", f"out/{name}", *extra, *flag, "--check"), WS)
        tail = [line.strip() for line in out.splitlines() if "体检" in line or line.startswith("FAIL")]
        judge(code == 0 and not any(line.lstrip().startswith("FAIL") for line in out.splitlines()), f"qa --check {lang} · {label}", f"退出码 {code}；" + "；".join(tail[-4:]))

# ── 5 场景代码类型零错误 ─────────────────────────────────────────────────────────
code, out = run(["./node_modules/.bin/tsc", "--noEmit"], P / "video")
judge(code == 0, "tsc --noEmit", f"退出码 {code}" + ("" if code == 0 else "：" + out.strip()[-300:]))

print("\n" + ("全部通过" if not bad else f"没过 {len(bad)} 项：{'、'.join(bad)}"))
sys.exit(0 if not bad else 1)
