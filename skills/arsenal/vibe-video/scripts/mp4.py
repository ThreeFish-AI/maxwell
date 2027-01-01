"""读 mp4 的样本表：有几帧、每帧在文件哪里、几时放。只用标准库，不解码。

render_reuse.py 靠它认坏段（截断、空的、帧数不对），也靠它核拼好的整片：总帧数、每帧的时刻、每帧的字节跟段里的一样。
"""

from __future__ import annotations

import hashlib
import struct
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

#: 里面还装着别的盒子的盒子
_NESTED = {b"moov", b"trak", b"mdia", b"minf", b"stbl", b"edts"}


class Broken(ValueError):
    """读不出来：不是 mp4、被截断、表对不上。"""


class Sample(NamedTuple):
    at: int  # 在文件里从第几个字节起
    size: int
    when: int  # 几时放，单位是这条轨道的 timescale，已经扣掉编辑表


class Track(NamedTuple):
    kind: str  # vide / soun
    scale: int  # 一秒分成几格
    samples: list[Sample]  # 按解码先后
    length: int  # 整条多长，单位同上
    setup: bytes  # h264 的解码参数（avcC），几段要接在一起，这个得一样

    def seconds(self) -> float:
        return self.length / self.scale


def _boxes(
    data: bytes, start: int = 0, end: int | None = None
) -> Iterator[tuple[bytes, int, int]]:
    at, end = start, len(data) if end is None else end
    while at + 8 <= end:
        size, kind = struct.unpack_from(">I4s", data, at)
        head = 8
        if size == 1 and at + 16 <= end:
            size, head = struct.unpack_from(">Q", data, at + 8)[0], 16
        elif size == 0:
            size = end - at
        if size < head or at + size > end:
            raise Broken(f"{kind!r} 这一块写着 {size} 字节，文件里没有这么多")
        yield kind, at + head, at + size
        at += size


def _flat(data: bytes, start: int, end: int) -> dict[bytes, tuple[int, int]]:
    out: dict[bytes, tuple[int, int]] = {}
    for kind, a, b in _boxes(data, start, end):
        out[kind] = (a, b)
        if kind in _NESTED:
            out |= _flat(data, a, b)
    return out


def _table(data: bytes, box: tuple[int, int], form: str, head: int = 4) -> list[tuple]:
    """→ 一张表的每一行。head 是条数前面有几个字节（版本和标志）。"""
    at = box[0] + head
    (n,) = struct.unpack_from(">I", data, at)
    if at + 4 + n * struct.calcsize(form) > box[1]:
        raise Broken("表比盒子还长")
    return list(
        struct.iter_unpack(form, data[at + 4 : at + 4 + n * struct.calcsize(form)])
    )


def _track(data: bytes, start: int, end: int, whole: int) -> Track:
    b = _flat(data, start, end)
    kind = data[b[b"hdlr"][0] + 8 : b[b"hdlr"][0] + 12].decode("latin-1")
    md = b[b"mdhd"][0]
    scale = struct.unpack_from(">I", data, md + (20 if data[md] == 1 else 12))[0]
    size, n = struct.unpack_from(">II", data, b[b"stsz"][0] + 4)
    sizes = [size] * n if size else [s for (s,) in _table(data, b[b"stsz"], ">I", 8)]
    gaps = [d for count, d in _table(data, b[b"stts"], ">II") for _ in range(count)]
    lag = [0] * n
    if b"ctts" in b:
        lag = [o for count, o in _table(data, b[b"ctts"], ">Ii") for _ in range(count)]
    wide = b"co64" in b
    chunks = [
        c
        for (c,) in _table(
            data, b[b"co64" if wide else b"stco"], ">Q" if wide else ">I"
        )
    ]
    per = _table(data, b[b"stsc"], ">III")
    if not len(sizes) == len(gaps) == len(lag):
        raise Broken(f"帧数对不上：{len(sizes)}、{len(gaps)}、{len(lag)}")
    skip = 0  # 编辑表写着从第几格开始放；空的那一段是往后推
    if b"elst" in b:
        v1 = data[b[b"elst"][0]] == 1
        movie = struct.unpack_from(">I", data, whole)[0]
        for long, media, *_ in _table(data, b[b"elst"], ">QqHH" if v1 else ">IiHH"):
            skip += -round(long * scale / movie) if media < 0 else media
    samples: list[Sample] = []
    i, clock = 0, 0
    for c, at in enumerate(chunks, 1):
        row = next((r for r in reversed(per) if r[0] <= c), None)
        for _ in range(row[1] if row else 0):
            if i >= n:
                break
            if at + sizes[i] > len(data):
                raise Broken(f"第 {i} 帧的内容在文件外面，文件被截断了")
            samples.append(Sample(at, sizes[i], clock + lag[i] - skip))
            at, clock, i = at + sizes[i], clock + gaps[i], i + 1
    if i != n:
        raise Broken(f"表里写着 {n} 帧，只找得到 {i} 帧")
    a, z = b[b"stsd"]
    at = data.find(b"avcC", a, z)
    size = struct.unpack_from(">I", data, at - 4)[0] if at > 0 else 0
    return Track(kind, scale, samples, sum(gaps), data[at + 4 : at - 4 + size])


def tracks(path: Path) -> list[Track]:
    """→ 每条轨道。打不开、读不通都抛 Broken。"""
    try:
        data = path.read_bytes()
        top = {kind: (a, b) for kind, a, b in _boxes(data)}
        if b"moov" not in top or b"mdat" not in top:
            raise Broken("空的" if not data else "没有目录或者没有画面，没写完")
        mv = next(a for kind, a, _ in _boxes(data, *top[b"moov"]) if kind == b"mvhd")
        whole = mv + (20 if data[mv] == 1 else 12)
        return [
            _track(data, a, b, whole)
            for kind, a, b in _boxes(data, *top[b"moov"])
            if kind == b"trak"
        ]
    except (
        OSError,
        struct.error,
        KeyError,
        IndexError,
        StopIteration,
        ZeroDivisionError,
    ) as e:
        raise Broken(f"读不通（{type(e).__name__}: {e}）") from e


def picture(path: Path) -> Track:
    """→ 画面那条轨道。"""
    got = [t for t in tracks(path) if t.kind == "vide"]
    if len(got) != 1:
        raise Broken(f"画面轨道有 {len(got)} 条")
    return got[0]


def frames(path: Path) -> list[bytes]:
    """→ 每一帧画面数据的指纹，按解码先后。两个文件的这一串一样，解出来的画面就逐帧一样。

    只算画面本身：拼接时 ffmpeg 会在每段开头补一份解码参数，那几个单元不算。"""
    data, out = path.read_bytes(), []
    for i, s in enumerate(picture(path).samples):
        at, end, h = s.at, s.at + s.size, hashlib.blake2b(digest_size=12)
        while at + 4 <= end:
            (n,) = struct.unpack_from(">I", data, at)
            at += 4 + n
            if not n or at > end:
                raise Broken(f"第 {i} 帧里的数据是坏的")
            if data[at - n] & 31 not in (6, 7, 8, 9):
                h.update(data[at - n : at])
        out.append(h.digest())
    return out
