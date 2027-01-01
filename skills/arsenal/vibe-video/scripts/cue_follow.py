"""台本跟着句子走：稿子中间插一句、删一句、两句对调，编号全变了，每句还拿回自己的情绪和 take。

台本（narration[.en].cues.toml）按行号写，行号是会变的。按句配的集，build 在每条 [block.<行号>]
里记一行 said：这条说的是哪句话。稿子改了，先拿 said 去新稿子里找人，再把行号和 said 写成现在的。

  字没变      直接认，不看行号。
  字变了      看它夹在哪两句认出来的中间，跟那里新冒出来的句子比：一样多就按顺序认，不然挑像的。
  那里没新句  别处有一句像它的，就是挪走又改了字；没有，就是删了，它的台本也去掉。
  分不清      不猜，把这一条和候选的句子都报出来，台本和 narration.json 都不动。

一行里有几句的，[take] 的几个数也跟着自己那句走：对调、添一句、删一句，换过的那条录音还是它的。
人自己把 take 改过了的（跟上次 build 记的不一样），照人写的来。

没有 said 的（刚手写的）按行号认。只改 said、行号、take 和删掉的条目，注释和别的键一个字不碰。
"""

from __future__ import annotations

import json
import os
import re
import tomllib
from difflib import SequenceMatcher
from pathlib import Path

#: 有多像算同一句改了几个字：按字（英文按词）比，标点不算。
LIKE = 0.6

_BLOCK = re.compile(r'^(\s*\[\s*block\s*\.\s*)("?)([\w-]+)\2(\s*\]\s*(?:#.*)?)$')
_TABLE = re.compile(r"^\s*\[\s*(take|say)\s*\]\s*(?:#.*)?$")
_KEY = re.compile(r'^(\s*)("?)([\w-]+)\2(\s*=.*)$')
_TAKE = re.compile(r"(?<==)(\s*)(?:\[[^\]]*\]|\d+)")
_SAID = re.compile(r"^\s*said\s*=")


def _natural(sid: str) -> list[tuple]:
    parts = re.findall(r"\d+|\D+", sid)
    return [(0, int(x), "") if x.isdigit() else (1, 0, x) for x in parts]


def alike(a: str, b: str) -> bool:
    return _ratio(a, b) >= LIKE


def _ratio(a: str, b: str) -> float:
    x, y = (re.findall(r"[A-Za-z0-9']+|[^\W_]", t) for t in (a, b))
    return SequenceMatcher(None, x, y, autojunk=False).ratio()


def _pair(olds: list[str], news: list[str]) -> list[int | None] | None:
    """夹在同两句中间的旧句和新句 → 每条旧句是第几条新句（没有的 None）；分不清 → None。"""
    near = [[_ratio(a, b) for b in news] for a in olds]
    likes = [[m for m, x in enumerate(row) if x >= LIKE] for row in near]
    if len(olds) == len(news) and all(
        not like or near[n][n] == max(near[n]) for n, like in enumerate(likes)
    ):
        return list(range(len(news)))
    picked = [like[0] for like in likes if like]
    if any(len(like) > 1 for like in likes) or len(set(picked)) < len(picked):
        return None
    if len(picked) < min(len(olds), len(news)):
        return None
    return [like[0] if like else None for like in likes]


def follow(
    olds: dict[str, str],
    lines: list[tuple[str, str]],
    last: list[tuple[str, str]],
    taken: set[int],
) -> tuple[dict[str, int], list[str], dict[str, list[int]]]:
    """→ ({旧行号: 在新稿子里排第几}, 删掉的旧行号, {认不准的旧行号: 候选})。

    olds 是 {旧行号: 它说的那句}，lines 是现在的稿子，last 是上一次 build 的稿子（没有就空着），
    taken 是已经有主的句子（刚手写了台本的）。
    """
    order = sorted(olds, key=_natural)
    at = {sid: n for n, (sid, _) in enumerate(lines)}
    found: dict[str, int] = {}
    for sid in order:
        now = [n for n, (_, t) in enumerate(lines) if t == olds[sid]]
        was = [i for i, t in last if t == olds[sid]]
        was = was or [i for i in order if olds[i] == olds[sid]]
        if sid in was and len(was) == len(now):
            found[sid] = now[was.index(sid)]
        elif sid not in was and at.get(sid) in now:  # 有人自己把行号顺延好了
            found[sid] = at[sid]

    quiet = {t for i, t in last if i not in olds}  # 上次就没写台本的，不算新冒出来的
    told = set(olds.values())
    fresh = [n for n, (_, t) in enumerate(lines) if t not in quiet or t in told]
    sure = dict(found)
    unsure: dict[str, list[int]] = {}
    rest: dict[str, bool] = {}  # 夹着的地方没找到的 → 前后两句是不是也换了先后
    for n, sid in enumerate(order):
        if sid in sure or n and order[n - 1] not in sure:
            continue
        end = next((m for m in range(n, len(order)) if order[m] in sure), len(order))
        run = order[n:end]
        lo = sure[order[n - 1]] if n else -1
        hi = sure[order[end]] if end < len(order) else len(lines)
        here = [
            m for m in fresh if lo < m < hi and m not in taken | set(found.values())
        ]
        pick = _pair([olds[x] for x in run], [lines[m][1] for m in here])
        if pick is None:
            unsure |= dict.fromkeys(run, here)
            continue
        for x, m in zip(run, pick):
            if m is None:
                rest[x] = lo > hi
            else:
                found[x] = here[m]
    left = [m for m in fresh if m not in taken | set(found.values())]
    likes = {x: [m for m in left if alike(olds[x], lines[m][1])] for x in rest}
    gone: list[str] = []
    for x, like in likes.items():
        if len(like) == 1 and sum(like[0] in y for y in likes.values()) == 1:
            found[x] = like[0]
        elif like or rest[x] and left:
            unsure[x] = like or left
        else:
            gone.append(x)
    return found, gone, unsure


def retake(old: str, new: str, take: int | list[int]) -> int | list[int] | None:
    """一行里的句子变了 → 这一行的 take 现在该怎么写；都是头一条录音就 None。"""
    import tts  # noqa: F401 - 切句归 vibe-tts，借它找到那个目录

    from vibe_tts_textprep import split_spoken

    was, now = split_spoken(old), split_spoken(new)
    each = take if isinstance(take, list) else [take] * len(was)
    if len(each) != len(was):
        return take  # 本来就写错了，tts.py 会报
    left, mine = list(range(len(was))), []
    for part in now:
        n = next((n for n in left if was[n] == part), None)
        mine.append(n)
        if n is not None:
            left.remove(n)
    # 剩下的是改了字的：一样多就按先后认，不然当新句子
    rest = left if len(left) == mine.count(None) else []
    got = []
    for n in mine:
        if n is None and rest:
            n = rest.pop(0)
        got.append(0 if n is None else each[n])
    if not any(got):
        return None
    return got[0] if len(got) == 1 or got == [take] * len(got) else got


def rewrite(
    text: str,
    ids: dict[str, str | None],
    said: dict[str, str],
    takes: dict[str, int | list[int] | None],
) -> str:
    """改台本：行号换成 ids 里的新行号（None＝去掉这条），每条 [block] 的头一行写 said。

    said 的键是新行号；takes 是要改的 take，键是旧行号，None＝去掉。只写了 take、say
    没写 [block] 的句子，在最后补一条只有 said 的。
    """
    words = {k: f"said = {json.dumps(v, ensure_ascii=False)}" for k, v in said.items()}
    out, have = "", set()
    for part in re.split(r"(?m)^(?=[ \t]*\[)", text):
        head, _, body = part.partition("\n")
        rows = body.split("\n")
        if m := _BLOCK.match(head):
            new = ids.get(m[3], m[3])
            rows = [x for x in rows if not _SAID.match(x)]
            if new is None:
                keys = [
                    n for n, x in enumerate(rows) if x.strip() and "#" != x.strip()[0]
                ]
                rows = rows[max(keys, default=-1) + 1 :]
                if out.endswith("\n\n") and rows and not rows[0].strip():
                    del rows[0]
                out += "\n".join(rows)
                continue
            have.add(new)
            head = f"{m[1]}{m[2]}{new}{m[2]}{m[4]}"
            rows = [words[new], *rows] if new in words else rows
        elif table := _TABLE.match(head):
            for n, row in enumerate(rows):
                if m := _KEY.match(row):
                    new, value = ids.get(m[3], m[3]), m[4]
                    if table[1] == "take" and m[3] in takes:
                        new = new if takes[m[3]] is not None else None
                        value = _TAKE.sub(rf"\g<1>{json.dumps(takes[m[3]])}", value, 1)
                    rows[n] = new and f"{m[1]}{m[2]}{new}{m[2]}{value}"
            rows = [x for x in rows if x is not None]
        else:
            out += part
            continue
        out += "\n".join([head, *rows])
    for new in [x for x in words if x not in have]:
        out = f"{out.rstrip()}\n\n[block.{new}]\n{words[new]}\n"
    return out


def _last_build(path: Path) -> list[dict]:
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
        return [
            r for r in rows if isinstance(r["id"], str) and isinstance(r["text"], str)
        ]
    except (OSError, ValueError, TypeError, KeyError):
        return []


def sync(
    cues: Path, items: list[dict], built: Path, on: bool
) -> tuple[list[str], list[str]]:
    """把台本对到现在的稿子上，写回文件 → (说一声的, 报错)。有报错就一个字都没写。

    on 是这一集开没开按句配。没开的老集不碰，除非台本里已经有 said。
    """
    try:
        text = cues.read_text(encoding="utf-8")
        data = tomllib.loads(text)
    except (OSError, ValueError):
        return [], []  # 没有台本，或者写坏了；写坏的由 apply_cues 报
    tables = {x: data.get(x, {}) for x in ("block", "take", "say")}
    if not all(isinstance(t, dict) for t in tables.values()):
        return [], []
    blocks = {k: v for k, v in tables["block"].items() if isinstance(v, dict)}
    told = {k: v["said"] for k, v in blocks.items() if isinstance(v.get("said"), str)}
    if not (on or told):
        return [], []

    last = _last_build(built)
    lines = [(i["id"], i["text"]) for i in items]
    at = {sid: n for n, (sid, _) in enumerate(lines)}
    every = {*blocks, *tables["take"], *tables["say"]}
    for row in last:  # 上次 build 就在、一直没改过的条目，那时候说的是哪句查得到
        sid, tts = row["id"], row.get("ttsText")
        cue = {k: v for k, v in blocks.get(sid, {}).items() if k != "said"} or None
        mine = cue, tables["take"].get(sid), tables["say"].get(sid, tts)
        if sid in every and mine == (row.get("cue"), row.get("take"), tts):
            told.setdefault(sid, row["text"])
    by_hand = {x: at[x] for x in every - told.keys() if x in at}
    found, gone, unsure = follow(
        told, lines, [(r["id"], r["text"]) for r in last], set(by_hand.values())
    )

    def quote(n: int) -> str:
        return f"{lines[n][0]}「{lines[n][1]}」"

    errors = [
        f"{cues.name}: 认不出 [block.{x}] 现在是哪句。它原来配的是「{told[x]}」，"
        f"新冒出来的有 {'、'.join(map(quote, maybe))}。是哪句，就把这一条的 said"
        " 写成那句现在的字；这句删了，就把这一条去掉"
        for x, maybe in unsure.items()
    ]
    owner = {n: x for x, n in found.items()}
    errors += [
        f"{cues.name}: {quote(n)} 有两条台本：刚写的 {x}，和跟着句子挪过来的 {owner[n]}。留一条"
        for x, n in by_hand.items()
        if n in owner
    ]
    if errors:
        return [], errors

    found |= by_hand
    ids: dict[str, str | None] = {x: lines[n][0] for x, n in found.items()}
    ids |= dict.fromkeys(gone)
    said = {lines[n][0]: lines[n][1] for n in sorted(found.values())}
    had = {(r["id"], r["text"]): r.get("take") for r in last}
    takes = {
        x: now
        for x, n in found.items()
        if isinstance(t := tables["take"].get(x), int | list)
        and told.get(x, lines[n][1]) != lines[n][1]
        and had.get((x, told[x]), t) == t  # 跟上次 build 不一样，就是人改好了，不再动
        and (now := retake(told[x], lines[n][1], t)) != t
    }
    tables["take"] = {
        k: v for k, v in (tables["take"] | takes).items() if v is not None
    }
    want = {
        name: {ids.get(k, k): v for k, v in t.items() if ids.get(k, k)}
        for name, t in tables.items()
    }
    for x, words in said.items():
        want["block"][x] = {**want["block"].get(x, {}), "said": words}
    new = rewrite(text, ids, said, takes)
    try:
        now = tomllib.loads(new)
    except ValueError:
        now = {}
    if {x: now.get(x, {}) for x in want} != want:
        return [], [
            f"{cues.name}: 编号要跟着稿子改，这份的写法 build 改不动：情绪写成一段一段的"
            " [block.<行号>]，[take]、[say] 里一行一个 <行号> = …"
        ]
    if new != text:
        tmp = cues.with_name(f".{cues.name}.part")
        tmp.write_text(new, encoding="utf-8")
        os.replace(tmp, cues)

    notes = []
    if moved := [f"{a}→{b}" for a, b in ids.items() if b and a != b]:
        notes.append(f"台本跟着句子走：{len(moved)} 条换了编号（{' '.join(moved)}）")
    notes += [
        f"改了字，情绪沿用原来那条：{quote(n)}"
        for x, n in found.items()
        if told.get(x, lines[n][1]) != lines[n][1]
    ]
    notes += [
        f"take 跟着自己那句走：{ids[x]} 现在是 {'头一条' if t is None else t}"
        for x, t in takes.items()
    ]
    notes += [f"稿子里删了，台本也去掉：{x}「{told[x]}」" for x in gone]
    before = {r["text"] for r in last}
    notes += [
        f"新句没写情绪，先用预设的：{quote(n)}"
        for n, (_, t) in enumerate(lines)
        if before and n not in found.values() and t not in before
    ]
    return notes, []
