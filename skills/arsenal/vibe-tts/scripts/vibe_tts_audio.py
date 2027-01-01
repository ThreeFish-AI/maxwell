"""音频原语：MP3 时长、分块拼接、原子写。

时长一律用 mutagen（与 vibe-video 同码，manifest 行为逐字节一致）；soundfile 仅用于
拼接时的解码/重编码——本机无系统 ffmpeg，libsndfile ≥1.1 可直接读写 MP3。
第三方库全部惰性 import：只做 edge 单请求时零重依赖。
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path


def mp3_duration(path: Path) -> float:
    """mutagen 实测 MP3 时长（两引擎共用）。"""
    from mutagen.mp3 import MP3

    return MP3(str(path)).info.length


def mp3_info(path: Path) -> tuple[float, int]:
    """(时长秒, 采样率 Hz)——say 的 stdout JSON 与实机核验用。"""
    from mutagen.mp3 import MP3

    info = MP3(str(path)).info
    return info.length, info.sample_rate


def write_atomic(data: bytes, dst: Path) -> None:
    """临时文件 + os.replace：读者永远看不到半截文件。"""
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=dst.parent, prefix=f".{dst.name}.", suffix=".tmp", delete=False
        ) as f:
            tmp = Path(f.name)
            f.write(data)
        os.chmod(tmp, 0o644)  # NamedTemporaryFile 缺省 0600，成品须与 edge 产物同权限
        os.replace(tmp, dst)
        tmp = None
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def concat_mp3(chunks: list[bytes], gap_sec: float, dst: Path) -> None:
    """把多段 MP3 字节按序解码 → 段间插 gap_sec 静音 → 重编码成单个 MP3 原子落盘。

    - 全部段须同采样率（同一服务同一次运行恒成立），否则 ValueError 而非静默重采样；
    - 单段直通（零重编码损耗）；
    - gap_sec=0 即无缝拼接。
    """
    if not chunks:
        raise ValueError("concat_mp3: 没有可拼接的音频段")
    if len(chunks) == 1:
        write_atomic(chunks[0], dst)
        return
    import io

    import numpy as np
    import soundfile as sf

    decoded: list = []
    sr: int | None = None
    for i, raw in enumerate(chunks):
        data, rate = sf.read(io.BytesIO(raw), dtype="float32", always_2d=False)
        if data.ndim > 1:  # 保险：折成单声道
            data = data.mean(axis=1)
        if sr is None:
            sr = rate
        elif rate != sr:
            raise ValueError(f"第 {i} 段采样率 {rate} ≠ 首段 {sr}，拒绝静默重采样")
        decoded.append(data)
    assert sr is not None
    gap = np.zeros(int(round(gap_sec * sr)), dtype=np.float32)
    parts: list = []
    for i, d in enumerate(decoded):
        if i:
            parts.append(gap)
        parts.append(d)
    merged = np.concatenate(parts)
    buf = io.BytesIO()
    sf.write(buf, merged, sr, format="MP3")
    write_atomic(buf.getvalue(), dst)


def spoken_span(pcm, sr: int) -> tuple[int, int]:
    """→ 有人说话的那一段（从第几个采样到第几个）：开口前留 30 ms，收声后留 60 ms。"""
    from vibe_tts_blocks import frame_db, silence_runs

    _, on, off = silence_runs(frame_db(pcm, sr), sr)
    return max(0, int((on - 0.03) * sr)), int((off + 0.06) * sr)


def join_spoken(clips: list[bytes], pauses: list[float]) -> bytes:
    """一句一条的录音 → 拼成一行的 MP3。每条先修掉首尾空白，念完再接上自己那段停顿（秒）。

    修到开口前 30 ms、收声后 60 ms，声母和尾音不会被切掉；两头各 5 ms 淡入淡出，接缝没有咔哒声。
    送来的已经是 MP3，这里用最高一档再编一次，听不出第二遍的损失。同样的输入，出来的字节也一样。
    """
    import io

    import numpy as np
    import soundfile as sf

    if not clips or len(clips) != len(pauses):
        raise ValueError(f"join_spoken：{len(clips)} 条录音，{len(pauses)} 段停顿")
    parts: list = []
    rate = 0
    for k, (raw, pause) in enumerate(zip(clips, pauses)):
        pcm, sr = sf.read(io.BytesIO(raw), dtype="float32", always_2d=True)
        if k and sr != rate:
            raise ValueError(f"第 {k + 1} 句采样率 {sr}，前面是 {rate}，不重采样硬拼")
        rate, pcm = sr, pcm.mean(axis=1)
        a, b = spoken_span(pcm, sr)
        pcm = pcm[a:b].copy()
        fade = min(int(sr * 0.005), len(pcm) // 2)
        ramp = np.linspace(0, 1, fade, dtype=np.float32)
        pcm[:fade] *= ramp
        pcm[len(pcm) - fade :] *= ramp[::-1]
        parts += [pcm, np.zeros(round(pause * sr), np.float32)]
    buf = io.BytesIO()
    sf.write(
        buf,
        np.concatenate(parts),
        rate,
        format="MP3",
        bitrate_mode="VARIABLE",
        compression_level=0.0,
    )
    return buf.getvalue()
