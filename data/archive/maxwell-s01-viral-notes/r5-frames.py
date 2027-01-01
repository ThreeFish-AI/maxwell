"""从成片按全局帧号抽静帧（直调内置 ffmpeg，逐帧 seek，4 路并行）：r5-frames.py <集目录> <视频> <输出目录> <lang-帧>[...]（30 fps）。"""
import concurrent.futures as cf, subprocess, sys
from pathlib import Path

sys.path.insert(0, "/Users/cm.huang/.claude/skills/vibe-video/scripts")
import engines  # noqa: E402

root, video, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve()
want = sorted({(lang, int(f)) for arg in sys.argv[4:] for lang, f in [arg.split("-")]})
out.mkdir(parents=True, exist_ok=True)
tool = engines.tool(root, "ffmpeg")


def one(frame: int) -> tuple[int, bool, str]:
    dst = out / f"_f{frame:05d}.png"
    if dst.is_file():
        return frame, True, ""
    # 落在这一帧自己的时间戳上（向下取整到微秒）：-ss 放在 -i 前面时，时间戳早于目标的帧都会被丢掉，取帧正中间会抽到下一帧
    for ts in (int(frame / 30 * 1_000_000) / 1_000_000, (frame + 0.5) / 30):
        r = subprocess.run([*tool.argv, "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{ts:.6f}", "-i", str(video), "-frames:v", "1", "-update", "1", str(dst)], cwd=tool.cwd, capture_output=True, text=True)
        if r.returncode == 0 and dst.is_file():
            return frame, True, ""
    dst.unlink(missing_ok=True)
    return frame, False, r.stderr[-300:]


frames = sorted({f for _, f in want})
with cf.ThreadPoolExecutor(4) as ex:
    res = dict((f, (ok, err)) for f, ok, err in ex.map(one, frames))
for lang, f in want:
    ok, err = res[f]
    if ok:
        (out / f"_f{f:05d}.png").replace(out / f"{lang}-{f:05d}.png")
    else:
        print(f"没抽到 {lang}-{f}：{err}")
print(f"{sum(ok for ok, _ in res.values())}/{len(frames)} 帧抽到了")
