"""v2 关键帧抽取与拼图脚本（输出到 .temp/v2-verify/）。"""
import concurrent.futures as cf
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, "/Users/cm.huang/.claude/skills/vibe-video/scripts")
import engines  # noqa: E402

WS = Path("/Users/cm.huang/orca/workspaces/maxwell/s01-viral")
ROOT = WS / "data/videos/source/episodes/claude-code-viral/s01-agent-loop"
OUT_DIR = WS / ".temp/v2-verify"
FRAMES_DIR = OUT_DIR / "frames"
FRAMES_DIR.mkdir(parents=True, exist_ok=True)
V1_FRAMES = WS / ".temp/r5-final-frames"

tool = engines.tool(ROOT, "ffmpeg")

ZH_FRAMES = sorted({
    # fix 1: terminal text (including opening 6-10s)
    180, 210, 240, 246, 270, 300, 1320,
    # fix 2: P1 "只是文字"
    990,
    # fix 3: topbar end ghosting
    592, 594, 596, 598,
    # fix 4 sanity (zh)
    3036, 3039, 3042, 3045,
    # seams
    0, 18, 602, 603, 1974, 1975, 4870, 4871, 7083, 7084, 8003, 8063,
})

EN_FRAMES = sorted({
    # fix 1: terminal text
    190, 220, 258, 290, 1250,
    # fix 2: P1 "only text"
    987,
    # fix 3: topbar end ghosting
    592, 594, 596, 598,
    # fix 4: en p2-09 data dot jump
    2829, 2835, 2838, 2841, 2844,
    # seams
    0, 18, 602, 603, 1837, 1838, 4596, 4597, 6751, 6752, 7563, 7623,
})


def extract_one(job: tuple[str, Path, int]) -> tuple[str, int, bool, str]:
    lang, video, frame = job
    dst = FRAMES_DIR / f"{lang}-{frame:05d}.png"
    for ts in (int(frame / 30 * 1_000_000) / 1_000_000, (frame + 0.5) / 30):
        r = subprocess.run(
            [*tool.argv, "-hide_banner", "-loglevel", "error", "-y",
             "-ss", f"{ts:.6f}", "-i", str(video), "-frames:v", "1", "-update", "1", str(dst)],
            cwd=tool.cwd, capture_output=True, text=True,
        )
        if r.returncode == 0 and dst.is_file():
            return lang, frame, True, ""
    return lang, frame, False, r.stderr[-300:]


def get_font(size: int = 24):
    for fp in (
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    ):
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


FONT = get_font(22)
FONT_SM = get_font(18)


def make_grid(tiles: list[tuple[str, Path, tuple[int, int, int, int] | None]], cols: int, tile_w: int, out_path: Path, title: str):
    if not tiles:
        return
    # Compute tile height from first image aspect
    sample_label, sample_path, sample_crop = tiles[0]
    im0 = Image.open(sample_path).convert("RGB")
    if sample_crop:
        im0 = im0.crop(sample_crop)
    tile_h = max(1, int(round(im0.height * (tile_w / im0.width))))
    label_h = 30
    pad = 12
    title_h = 40
    rows = (len(tiles) + cols - 1) // cols
    canvas = Image.new("RGB", (pad + cols * (tile_w + pad), title_h + pad + rows * (tile_h + label_h + pad)), (14, 17, 23))
    draw = ImageDraw.Draw(canvas)
    draw.text((pad, 8), title, fill=(230, 237, 243), font=FONT)
    for idx, (label, path, crop) in enumerate(tiles):
        r, c = divmod(idx, cols)
        x = pad + c * (tile_w + pad)
        y = title_h + pad + r * (tile_h + label_h + pad)
        if path.is_file():
            im = Image.open(path).convert("RGB")
            if crop:
                im = im.crop(crop)
            im = im.resize((tile_w, tile_h), Image.Resampling.LANCZOS)
            canvas.paste(im, (x, y))
        else:
            draw.rectangle([x, y, x + tile_w, y + tile_h], outline=(248, 81, 73), width=2)
        draw.text((x + 4, y + tile_h + 5), label, fill=(201, 209, 217), font=FONT_SM)
    canvas.save(out_path)
    print(f"saved {out_path} ({canvas.width}x{canvas.height})")


def main():
    zh_vid = ROOT / "out/final.mp4"
    en_vid = ROOT / "out/final.en.mp4"
    jobs = [("zh", zh_vid, f) for f in ZH_FRAMES] + [("en", en_vid, f) for f in EN_FRAMES]
    with cf.ThreadPoolExecutor(4) as ex:
        res = list(ex.map(extract_one, jobs))
    ok_cnt = sum(1 for _, _, ok, _ in res if ok)
    print(f"extracted {ok_cnt}/{len(jobs)} frames")
    for lang, f, ok, err in res:
        if not ok:
            print(f"FAIL {lang}-{f}: {err}")

    fp = lambda lang, f: FRAMES_DIR / f"{lang}-{f:05d}.png"

    # Fix 1: terminal text (full frames + opening 6-10s)
    make_grid([
        ("v2 zh 246 (8.2s)", fp("zh", 246), None),
        ("v2 zh 1320 (44.0s)", fp("zh", 1320), None),
        ("v2 en 258 (8.6s)", fp("en", 258), None),
        ("v2 en 1250 (41.7s)", fp("en", 1250), None),
        ("v2 zh 180 (6.0s)", fp("zh", 180), None),
        ("v2 zh 210 (7.0s)", fp("zh", 210), None),
        ("v2 zh 270 (9.0s)", fp("zh", 270), None),
        ("v2 zh 300 (10.0s)", fp("zh", 300), None),
    ], cols=2, tile_w=860, out_path=OUT_DIR / "verify-fix1-term.png", title="Fix 1: Terminal text (v2)")

    # Fix 2: P1 "只是文字" / "only text"
    make_grid([
        ("v2 zh 990 (full)", fp("zh", 990), None),
        ("v2 en 987 (full)", fp("en", 987), None),
    ], cols=2, tile_w=900, out_path=OUT_DIR / "verify-fix2-label.png", title="Fix 2: P1 '只是文字' / 'only text' (v2)")

    # Fix 3: Topbar end ghosting (crop top 0..90px, left 0..400px where P0 segment lives)
    topbar_crop = (0, 0, 560, 88)
    make_grid([
        ("v2 zh 592", fp("zh", 592), topbar_crop),
        ("v2 zh 594", fp("zh", 594), topbar_crop),
        ("v2 zh 596", fp("zh", 596), topbar_crop),
        ("v2 zh 598", fp("zh", 598), topbar_crop),
        ("v2 en 592", fp("en", 592), topbar_crop),
        ("v2 en 594", fp("en", 594), topbar_crop),
        ("v2 en 596", fp("en", 596), topbar_crop),
        ("v2 en 598", fp("en", 598), topbar_crop),
    ], cols=2, tile_w=560, out_path=OUT_DIR / "verify-fix3-topbar.png", title="Fix 3: Topbar P0 end frames (v2, cropped 560x88)")

    # Fix 4: en p2-09 data dot jump (full frame grid)
    make_grid([
        ("v2 en 2829", fp("en", 2829), None),
        ("v2 en 2835", fp("en", 2835), None),
        ("v2 en 2838", fp("en", 2838), None),
        ("v2 en 2841", fp("en", 2841), None),
        ("v2 en 2844", fp("en", 2844), None),
        ("v2 zh 3042", fp("zh", 3042), None),
    ], cols=2, tile_w=860, out_path=OUT_DIR / "verify-fix4-p209-dot.png", title="Fix 4: p2-09 data dot timing (v2)")

    # Fix 4 zoomed crop (diamond + Return result area, full middle)
    dot_crop = (200, 120, 1720, 920)
    make_grid([
        ("en 2829 (zoom)", fp("en", 2829), dot_crop),
        ("en 2835 (zoom)", fp("en", 2835), dot_crop),
        ("en 2838 (zoom)", fp("en", 2838), dot_crop),
        ("en 2841 (zoom)", fp("en", 2841), dot_crop),
        ("en 2844 (zoom)", fp("en", 2844), dot_crop),
        ("zh 3039 (zoom)", fp("zh", 3039), dot_crop),
    ], cols=2, tile_w=860, out_path=OUT_DIR / "verify-fix4-p209-zoom.png", title="Fix 4: p2-09 zoomed sequence (v2)")

    # Seams zh & en
    make_grid([(f"zh {f}", fp("zh", f), None) for f in [0, 18, 602, 603, 1974, 1975, 4870, 4871, 7083, 7084, 8003, 8063]],
              cols=3, tile_w=600, out_path=OUT_DIR / "verify-seams-zh.png", title="v2 zh seams (0, 18, P0-P4 start/end, final)")
    make_grid([(f"en {f}", fp("en", f), None) for f in [0, 18, 602, 603, 1837, 1838, 4596, 4597, 6751, 6752, 7563, 7623]],
              cols=3, tile_w=600, out_path=OUT_DIR / "verify-seams-en.png", title="v2 en seams (0, 18, P0-P4 start/end, final)")


if __name__ == "__main__":
    main()
