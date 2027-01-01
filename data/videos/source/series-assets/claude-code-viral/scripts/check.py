#!/usr/bin/env python3
"""「Claude Code 爆款科普」的文案，一条命令全查，只用标准库，几秒钟：

  python3 check.py [--material 材料目录] [s02 s03 …]

单集查：格式、字数、长短句、问题多早问出口、有没有点别的集、画面上的英文、分镜和出处对不对得上句子。
英文口播（narration.en.md）查：句号跟中文一对一、词数、长句、中文和破折号、套话、点别的集、片尾那句。还没有英文稿的集跳过，说一声。
全系列查：各集连着念，套话有没有超、有没有整串重复的话，英文有没有老用同一个开头。点了集号就只报那几集，这几条照样拿全部的稿子算。

稿子自己找：这个目录的 sNN-*/，加上搬走以后的 episodes/<系列>/sNN-*/script/，同一集两处都有就报。
旁边没有 directing.md 的（第一集）只算进全系列那几条。

材料是课程和官方文档的拷贝，不进仓库。给了 --material 才查出处里的原话搜不搜得到、course-words.txt 里的词是不是真有。
有一处要改就退出 1。
"""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
EPISODES = HERE.parents[2] / "episodes" / HERE.parent.name
WORDS = HERE / "course-words.txt"

CREDIT = "内容整理自开源课程 Learn Claude Code。"
#: 口播里随便念的英文。别的要在 directing.md 的「口播里多念的英文」登记，一集最多 3 个
SPOKEN_EN = {"AI", "Claude", "Code", "Harness", "Agent", "Python", "Hello", "World", "Esc", "Learn"}
LINE = re.compile(r"^- \[(p(\d+)-(\d{2}))\] (.+?)\s*$")
SPAN = r"(p\d+-\d{2})(?:\s*(?:\.\.|到|至|-|~)\s*(p\d+-\d{2}))?"
#: 观众自己会敲、会打开的：斜杠命令、快捷键、全大写的 .md
TYPED = re.compile(r"(?:/[a-z][a-z-]+|ctrl\+\S|[A-Z]+\.md)$", re.I)
BAD = [
    (r"上一?集|下一?集|上期|下期|前一集|第[一二三四五六七八九十\d]+[集讲章课]|本系列|这个系列|系列里|上一讲|下一讲|上回|下回(?!车)|前几集|前面几集|之前讲过|前面讲过|后面会讲", "提到了别的集或顺序"),
    (r"不是[^，。！？]{1,18}[，,]?\s*而是", "「不是…而是」"),
    (r"——|—|–", "破折号"),
    (r"想象一下|值得注意|众所周知|总而言之|综上|不仅[^，。]*[，,]?\s*(?:更|还|而且)|赋能|抓手|底层逻辑|痛点|闭环|打造|助力|颠覆|革命性|说白了|划重点|家人们|宝子", "套话"),
    (r"learn\.shareai|shareAI|课程|教程|(?<![A-Za-z0-9_])s(?:0[1-9]|1\d|20)(?![A-Za-z0-9_])", "口播点了来源（只许最后一句）"),
    (r"\d{4}\s+年|\d+\.\d+\.\d+|\d\s*[-–—]\s*\d|±|\d\s*[xX](?![A-Za-z])|≈|%", "配音会读错的写法"),
    (r"[（(].*?[)）]", "口播里有括号"),
    (r"在线", "「在线」会听成上网，写「那圈线上」「循环外面」"),
]

EN_CREDIT = "This episode draws on the open-source course Learn Claude Code."
EN_BAD = [
    (r"[一-鿿]", "里有中文"),
    (r"—|–|--", "里有破折号"),
    (r"\blet's dive\b|\bgame.?changer\b|\bseamless|\bin this video\b|\bbuckle up\b|\bunlock(?:s|ing)? (?:the|your|new|its|full)\b|\bdelve\b|\bleverag|\brobust\b|\bsupercharg|\bmagic\b", "有套话"),
    (r"\b(?:last|next|previous|first|second|third|fourth) episode\b|\bepisode \d|\blast time\b|\bnext time\b|\bin the next\b|\bstay tuned\b", "点了别的集"),
]


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    return re.sub(r"[\s`*_>#|“”\"'「」\\]|\[|\]\([^)]*\)", "", s).lower()


def spoken(t: str) -> str:
    """去掉读音标注 <行|HANG2>，留下字幕上的字。"""
    return re.sub(r"<([^|<>]+)\|[^|<>]+>", r"\1", t)


def size(t: str) -> int:
    return len(re.sub(r"\s", "", t))


def plain(t: str) -> int:
    """不算标点的字数，一句长不长看它。"""
    return len(re.sub(r"[\s，。、：；？！,.?!:;「」《》]", "", t))


def en_words(t: str) -> list[str]:
    return re.findall(r"[A-Za-z0-9][A-Za-z0-9'’./_-]*", t)


def cells(r: str) -> list[str]:
    return [x.strip() for x in re.split(r"(?<!\\)\|", r.strip().strip("|"))]


def find() -> tuple[dict[str, Path], list[str]]:
    """集号 → 放稿子的目录。没搬走的在这里，搬走的在那一集的 script/。"""
    got: dict[str, Path] = {}
    twice = []
    for d in [*sorted(HERE.glob("s[0-9][0-9]-*")), *sorted(EPISODES.glob("s[0-9][0-9]-*/script"))]:
        if not any((d / n).is_file() for n in ("narration.md", "directing.md")):
            continue
        ep = (d if d.parent == HERE else d.parent).name[:3]
        if ep in got:
            twice.append(f"{ep} 有两份稿子，早晚对不上，只留一份：{got[ep]} 和 {d}")
        else:
            got[ep] = d
    return dict(sorted(got.items())), twice  # 照集号排，挨没挨着才数得对


def sentences(txt: str) -> list[tuple[str, str]]:
    return [(m[1], spoken(m[4])) for m in map(LINE.match, txt.splitlines()) if m]


class Material:
    """课程和官方文档的拷贝：course/、docs/ 两个目录。"""

    def __init__(self, root: Path | None) -> None:
        self.root, self.kept = root and root.resolve(), {}

    def text(self, name: str) -> str | None:
        if name not in self.kept:
            p = (self.root / name).resolve()
            self.kept[name] = norm(p.read_text(encoding="utf-8")) if p.is_file() and self.root in p.parents else None
        return self.kept[name]


def read_words() -> dict[str, tuple[str, str]]:
    """course-words.txt：口播没念、可以上画面的英文，一行一个「词 制表符 在材料里的哪个文件」。"""
    rows = [x.split("\t") for x in WORDS.read_text(encoding="utf-8").splitlines() if x.strip() and not x.startswith("#")]
    return {norm(r[0]): (r[0], r[1].strip() if len(r) > 1 else "") for r in rows}


def check_words(words: dict[str, tuple[str, str]], mat: Material) -> list[str]:
    out = []
    for k, (w, name) in words.items():
        text = mat.text(name) if name else None
        if text is None:
            out.append(f"course-words.txt 的 {w} 没写出处，或者材料里没有这个文件：{name}")
        elif k not in text:
            out.append(f"course-words.txt 的 {w} 在 {name} 里搜不到")
        elif name.startswith("docs/") and not TYPED.match(w):
            out.append(f"course-words.txt 的 {w} 只在官方文档里有，能上画面的只有观众自己会敲的命令")
    return out


def check_episode(d: Path, words: dict[str, tuple[str, str]], mat: Material) -> tuple[list[str], list[str], dict]:
    F: list[str] = []
    W: list[str] = []
    lost = [n for n in ("narration.md", "directing.md") if not (d / n).is_file()]
    if lost:
        return [f"缺 {'、'.join(lost)}"], [], {}
    txt, drc = ((d / n).read_text(encoding="utf-8") for n in ("narration.md", "directing.md"))

    # 格式：一幕一幕、一句一句连着排
    act, beats, cur = None, [], []
    for raw in txt.splitlines():
        if h := re.match(r"^## P(\d+) (\S.*)$", raw):
            act, beats, cur = int(h[1]), beats + [cur] if cur else beats, []
        elif m := LINE.match(raw):
            if act is None or int(m[2]) != act:
                F.append(f"{m[1]} 不在自己那一幕里")
            cur.append(m[1])
        elif raw.startswith("- ["):
            F.append(f"格式不对：{raw[:40]}")
        elif not raw.strip() and cur:
            beats, cur = beats + [cur], []
    beats += [cur] if cur else []
    rows = sentences(txt)
    if not rows:
        return ["没有口播句"], [], {}
    acts = sorted({int(i[1:].split("-")[0]) for i, _ in rows})
    if acts != list(range(len(acts))) or not 4 <= len(acts) <= 6:
        F.append(f"幕号要从 P0 连着排，4 到 6 幕，现在是 {acts}")
    for a in acts:
        nums = [int(i.split("-")[1]) for i, _ in rows if i.startswith(f"p{a}-")]
        if nums != list(range(1, len(nums) + 1)):
            F.append(f"P{a} 的句号不连续：{nums}")
    F += [f"{b[0]} 起的一拍有 {len(b)} 句，最多 6 句" for b in beats if len(b) > 6]

    # 口播
    total = sum(size(t) for _, t in rows)
    if not 850 <= total <= 1250:
        F.append(f"口播 {total} 字，要 850 到 1250（第一集 1080 字是 4 分钟）")
    if not rows[0][1].startswith("这是"):
        F.append("第一句没有以「这是」开头")
    if rows[-1][1] != CREDIT:
        F.append("最后一句不是那句署源原话")
    m = re.search(r"^口播里多念的英文[:：]\s*(.*)$", drc, re.M)
    extra = set(re.findall(r"[A-Za-z]+", m[1])) if m and "无" not in m[1][:2] else set()
    if not m:
        F.append("directing.md 缺一行「口播里多念的英文：…」（没有就写「无」）")
    elif extra and len(re.findall(r"[、,，]", m[1])) > 2:
        F.append("多念的英文超过 3 个")
    for i, t in rows[:-1]:
        n = plain(t)
        if n > 40:
            F.append(f"{i} 太长（{n} 字，最多 40）：{t}")
        elif n > 35:
            W.append(f"{i} 偏长（{n} 字）：{t}")
        elif n < 5:
            W.append(f"{i} 很短（{n} 字）：{t}")
        F += [f"{i} {why}：{t}" for p, why in BAD if re.search(p, t)]
        F += [f"{i} 念了没登记的英文 {w}：{t}" for w in re.findall(r"[A-Za-z][A-Za-z.\-_/]*", t) if w.strip(".") not in SPOKEN_EN | extra]
    lens = [plain(t) for _, t in rows[:-1]] or [0]
    avg, long, short = sum(lens) / len(lens), sum(x > 30 for x in lens), sum(x <= 14 for x in lens)
    if avg > 24:
        F.append(f"平均一句 {avg:.1f} 字，最多 24（第一集 21）")
    if long > 6:
        F.append(f"超过 30 字的有 {long} 句，最多 6 句")
    if short < 6:
        F.append(f"14 字以内的只有 {short} 句，至少 6 句")
    run = 0
    for i, t in rows:
        run += size(t)
        if "？" in t:
            if run > 100:
                F.append(f"问题到第 {run} 个字才问完（{i}），第一集是 99 个字，别超过 100：把 P0 里重复的话删掉")
            break
    p0 = "".join(t for i, t in rows if i.startswith("p0-"))
    it, who = p0.find("它"), [p0.find(w) for w in ("AI", "Claude", "模型", "Agent") if w in p0]
    if it >= 0 and (not who or it < min(who)):
        W.append("开头的「它」前面没说是谁，第一次用「AI」")

    # 画面：narration.md 的画面备注，加 directing.md 的分镜表
    part, _, proof = drc.partition("## 出处")
    said = norm("".join(t for _, t in rows))
    shots = [("画面", r) for r in txt.splitlines() if r.startswith(">")] + [("分镜", r) for r in part.splitlines() if re.match(r"^\|\s*p\d", r)]
    for where, r in shots:
        at = f"{where}「{r.strip('> |')[:16]}」"
        for m in re.finditer(r"[红蓝]|黄灯|[亮闪变发标]黄|荧光|[亮闪变发泛打]绿|绿[光勾灯框条]", r):
            F.append(f"{at}用了 look.json 没有的颜色：…{r[max(0, m.start() - 6) : m.end() + 6]}…")
        if re.search(r"Claude[^，。；|]{0,12}(?:伸手|双手|皱眉|笑|眨眼|一只手)", r):
            F.append(f"{at}给 Claude 画了手或脸，牌子只会点头、往前探")
        if re.search(r"凭空|浮现|闪出|闪现", r) and "shareAI-lab" not in r:
            W.append(f"{at}有东西凭空冒出来，改成从画面外推进来")
        if re.search(r"分屏|左右(?:两边|分开|对比|两格|并排)|左(?:半|边)[^。；]{0,40}右(?:半|边)", r):
            F.append(f"{at}一屏两个主角，拆成两镜")
        for tok in re.findall(r"`([^`]+)`", r):
            for piece in [] if "shareAI-lab" in tok else re.split(r"\s*(?:\.\.\.|…+|\s/\s)\s*", tok):
                k = norm(piece)
                if re.search(r"[A-Za-z]{2}", k) and k not in said and k not in words:
                    F.append(f"{at}的字 {piece} 口播没说、course-words.txt 里也没有：课程里真有就登记进去，没有就改成中文或画色块")

    # 分镜：句区间盖住每一句，动作踩的词真在那几句里
    ids, seen = [i for i, _ in rows], set()

    def between(a: str, b: str) -> list[str]:
        return ids[ids.index(a) : ids.index(b) + 1]

    for r in re.finditer(rf"^\|\s*{SPAN}\s*\|.*$", part, re.M):
        a, b = r[1], r[2] or r[1]
        if a not in ids or b not in ids:
            F.append(f"分镜里的句号不存在：{a}..{b}")
            continue
        seen |= set(between(a, b))
        row, heard = cells(r[0]), norm("".join(t for i, t in rows if i in between(a, b)))
        for w in re.findall(r"「([^」]+)」", row[3] if len(row) > 3 else ""):
            if not all(norm(x) in heard for x in re.split(r"…+|\.\.\.|[/／]", w) if norm(x)):
                F.append(f"分镜 {a} 说动作踩在「{w}」，这几句口播里没有这个词")
    if miss := [i for i in ids if i not in seen]:
        F.append(f"分镜没盖到：{miss}")

    # 出处：| 句 | 说法 | 原话 | 文件 |
    if not proof:
        F.append("directing.md 缺「## 出处」一节")
        return F, W, {"rows": rows, "total": total, "beats": len(beats)}
    count, cited = 0, set()
    for r in proof.splitlines():
        c = cells(r) if r.startswith("|") else [""]
        got = re.findall(r"p\d+-\d{2}", c[0])
        if not got:
            continue
        if len(c) < 4:
            F.append(f"出处这行不够四格：{r[:60]}")
            continue
        count += 1
        if bad := [x for x in got if x not in ids]:
            F.append(f"出处里的句号不存在：{bad}")
            continue
        span = re.fullmatch(SPAN, c[0])
        cited |= set(between(span[1], span[2] or span[1])) if span else set(got)
        if not mat.root:
            continue
        name = re.sub(r"[`\s]", "", c[3])
        text = mat.text(name)
        if text is None:
            F.append(f"{c[0]} 的出处文件不存在：{name}")
            continue
        for piece in re.split(r"\s*(?:\.\.\.|…+)\s*", c[2]):
            if len(norm(piece)) >= 4 and norm(piece) not in text:
                F.append(f"{c[0]} 的原话在 {name} 里找不到：{piece[:60]}")
    if count < 8:
        F.append(f"出处只有 {count} 条，一集至少 8 条")
    m = re.search(r"^不用核的句子[:：]\s*(.*)$", drc, re.M)
    free = {i for a, b in re.findall(SPAN, m[1] if m else "") if a in ids and (b or a) in ids for i in between(a, b or a)}
    if left := [i for i in ids[:-1] if i not in cited | free]:
        F.append(f"这些句子既没写出处，也没列进「不用核的句子」：{left}")
    return F, W, {"rows": rows, "total": total, "beats": len(beats)}


def check_english(txt: str, zh: list[tuple[str, str]]) -> tuple[list[str], str]:
    """英文口播跟中文一句对一句。返回要改的和一行小结。"""
    F, en = [], sentences(txt)
    a, b = [i for i, _ in zh], [i for i, _ in en]
    if set(a) != set(b):
        F.append(f"句号跟中文对不上：少 {sorted(set(a) - set(b))}，多 {sorted(set(b) - set(a))}")
    elif a != b:
        F.append("句号的次序跟中文不一样，或者有重的")
    words, chars = sum(len(en_words(t)) for _, t in en), sum(size(t) for _, t in zh)
    ratio, avg = words / max(chars, 1), words / max(len(en), 1)
    if not 0.48 <= ratio <= 0.68:
        F.append(f"{words} 词配 {chars} 字，每字 {ratio:.2f} 词，该在 0.48 到 0.68（第一集 0.58）")
    if avg > 16:
        F.append(f"平均一句 {avg:.1f} 词，最多 16")
    for i, t in en:
        if len(en_words(t)) > 30:
            F.append(f"{i} 有 {len(en_words(t))} 个词，最多 30：{t}")
        F += [f"{i} {why}「{m[0]}」：{t}" for p, why in EN_BAD if (m := re.search(p, t, re.I))]
    if not en or en[-1][1] != EN_CREDIT:
        F.append("最后一句不是那句署源原话")
    if not re.search(r"^# English narration: \S", txt, re.M):
        F.append("第一行要写「# English narration: 标题」")
    return F, f"英文 {words} 词，每字 {ratio:.2f} 词"


def check_openings(text: dict[str, list[tuple[str, str]]]) -> int:
    """英文各集连着念：开头五个词一样的，最多 4 集。片尾那句不算。"""
    seen: dict[str, dict[str, str]] = {}
    for ep, rows in text.items():
        for i, t in rows[:-1]:
            if len(w := en_words(t)) >= 5:
                seen.setdefault(" ".join(w[:5]).lower(), {}).setdefault(ep, i)
    most = max((len(x) for x in seen.values()), default=0)
    over = {h: x for h, x in seen.items() if len(x) > 4}
    print(f"{'✗' if over else '✓'} 英文开头五个词一样的：最多 {most} 集，上限 4 集")
    for h, x in over.items():
        print(f"     「{h}」 {' '.join(f'{ep} {i}' for ep, i in x.items())}")
    return len(over)


def check_series(text: dict[str, list[tuple[str, str]]]) -> int:
    """各集连着念：一种说法用了几集、挨没挨着，有没有整串一样的话。返回超了几条。"""
    bad = 0
    body = {ep: [(i, t) for i, t in rows if "内容整理自" not in t] for ep, rows in text.items()}
    last = {ep: rows[-1:] for ep, rows in body.items()}

    def rule(name: str, most: int, pool: dict, pat: str, act: str = "", near: bool = False) -> None:
        nonlocal bad
        got = {ep: hit[0] for ep, rows in pool.items() if (hit := [x for x in rows if x[0].startswith(act) and re.search(pat, x[1])])}
        nums = [int(ep[1:]) for ep in got]
        close = [f"s{a:02d} 和 s{b:02d}" for a, b in zip(nums, nums[1:]) if near and b - a == 1]
        over = len(got) > most or bool(close)
        bad += over
        print(f"{'✗' if over else '✓'} {name}：{len(got)} 集，最多 {most} 集" + (f"；挨着的 {'、'.join(close)}" if close else ""))
        for ep, (i, t) in got.items() if over else ():
            print(f"     {ep} {i} {t[:44]}")

    rule("「……走一遍」开场的报幕句", 4, text, r"(最小的?一版|这一版)[^。]{0,8}(走一遍|走一趟|试一回)|拿[^。]{0,12}走一[遍趟]")
    rule("「你再也不用、你不用再」", 5, text, r"再也不用|不用再", "p4", near=True)
    rule("「不过有几件事、几个坑，得留心」", 3, text, r"有[一两几三]\s?[件个](事|坑)|得留心|得当心|必须留神|心里有数", "p3", near=True)
    rule("最后一句是「难道、不还得、是不是又得」式的反问", 4, last, r"(难道|还得|又得|不会.*吗|是不是).*？$", near=True)
    rule("最后一句是问句", 7, last, r"？$")
    rule("「模型外面的（那套）Harness」做主语开句", 6, text, r"^模型外面[^，。]{0,8}Harness")
    rule("「真实的 Claude Code 里」开句", 7, text, r"^在?真实的? ?Claude Code 里")

    # 同一串 8 个字出现在 3 集以上，名字和固定叫法不算
    seen: dict[str, dict[str, str]] = {}
    for ep, rows in body.items():
        for i, t in rows:
            c = re.sub(r"(真实的?\s*)?Claude Code( 里)?|模型外面(的|那套|这套)?|Harness|Python|Hello World|(教学用的)?最小的?一版(里)?", "|", t)
            c = re.sub(r"[，。：；、？！「」\s]", "", c)
            for a in range(len(c) - 7):
                if "|" not in (g := c[a : a + 8]):
                    seen.setdefault(g, {})[ep] = i
    told = set()
    for g, eps in sorted(seen.items(), key=lambda x: -len(x[1])):
        if len(eps) < 3 or tuple(eps) in told or "问模型跑工" in g or "跑工具送结果" in g:
            continue
        told.add(tuple(eps))
        bad += 1
        print(f"✗ 同一串字「{g}」出现在 {len(eps)} 集：{' '.join(eps)}")
    same: dict[str, list[str]] = {}
    for ep, rows in body.items():
        for i, t in rows:
            same.setdefault(norm(t), []).append(f"{ep} {i} {t}")
    for at in same.values():
        if len(at) > 1:
            print(f"  提醒 同一句话用了 {len(at)} 次：{'；'.join(at)}")
    return bad


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="「Claude Code 爆款科普」的文案检查")
    ap.add_argument("--material", type=Path, help="课程和官方文档的拷贝，下面有 course/ 和 docs/")
    ap.add_argument("episodes", nargs="*", help="只报这几集，写 s02、s03；不写就全报")
    args = ap.parse_args(argv)
    if args.material and not all((args.material / x).is_dir() for x in ("course", "docs")):
        ap.error(f"{args.material} 下面没有 course/ 和 docs/")
    eps, bad_lines = find()
    if gone := [e for e in args.episodes if e not in eps]:
        ap.error(f"没有这几集：{' '.join(gone)}，现有 {' '.join(eps) or '（一集也没有）'}")
    mat, words, text, english, first = Material(args.material), read_words(), {}, {}, []
    if args.material:
        bad_lines += check_words(words, mat)
    for x in bad_lines:
        print("FAIL", x)
    bad = len(bad_lines)
    for ep, d in eps.items():
        draft = (d / "directing.md").is_file() or d.parent == HERE
        if (d / "narration.md").is_file():
            text[ep] = sentences((d / "narration.md").read_text(encoding="utf-8"))
        en = (d / "narration.en.md").read_text(encoding="utf-8") if (d / "narration.en.md").is_file() else None
        if en is not None:
            english[ep] = sentences(en)
        if args.episodes and ep not in args.episodes:
            continue
        if not draft:
            print(f"· {ep} 没有 directing.md，只算进全系列那几条")
            continue
        F, W, got = check_episode(d, words, mat)
        rows, brief = got.get("rows", []), "英文稿还没有，跳过"
        if en is not None:
            more, brief = check_english(en, text.get(ep, []))
            F += [f"英文 {x}" for x in more]
        bad += len(F)
        print(f"{'✗' if F else '✓'} {(d if d.parent == HERE else d.parent).name} {got.get('total', '-')} 字 {len(rows) or '-'} 句 {got.get('beats', '-')} 拍｜{brief}")
        for x in F:
            print("   FAIL", x)
        for x in W:
            print("   提醒", x)
        if len(rows) > 1:
            first.append(f"  {ep} 首 {rows[0][1]}\n      尾 {rows[-2][1]}")
    print(f"\n== {len(text)} 集连着念")
    bad += check_series(text)
    bad += check_openings(english)
    print("\n== 开头和收尾放在一起看", *first, sep="\n")
    if not args.material:
        print("\n跳过了：没给 --material，出处里的原话搜不搜得到、course-words.txt 里的词是不是真有，这两样没查")
    print(f"\n{len(eps)} 集，{bad} 处要改" if eps else "\n一集稿子都没找到")
    return 1 if bad or not eps else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
