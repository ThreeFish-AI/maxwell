"""口播文本预处理：标点映射 + 句子分块器。"""

from __future__ import annotations

import re


def tts_text(text: str, lang: str = "ZH", perform: bool = False) -> str:
    """口播文本微调：破折号换为逗号停顿，避免 TTS 念成怪音。

    全角映射仅对主语言（ZH）生效：en 稿经 check_script 禁全角标点门，此处原样
    透传是纵深防御——`——` 会被换成全角逗号混进英文文本。

    perform=True（段落演绎档）：`……` 保留为单个 `…` 而非压成 `。`——上游把 `…`
    当独立 token 并给拖长停顿（front.py 标点表），是「表演标点」的一部分；默认
    映射不动（存量 2 集含 `……`，改全局会令其重合成出不同音频而摘要不变）。

    注意这是**唯一**的程序化文本预处理：数字/百分号/量词的读法由上游中文归一化
    （wetext）承担，多音字与英文专名读音由逐字稿里的发音标注 `<字|读音>` 承担。
    归一化的已知陷阱（4 位年份与「年」之间不能有空格）由 check_script.py 的写稿 lint 拦。
    """
    if lang != "ZH":
        return text
    text = text.replace("——", "，")
    return text.replace("……", "…") if perform else text.replace("……", "。")


# ---------------- 句子分块器（index-tts 长文本用） ----------------
#
# 为什么要分块：上游单请求 mel token 上限 1815（≈36 s），超出的尾部文本**静默不读**；
# 且 >118 token 会被上游按标点二次切段并插 200 ms 硬静音。分块让每次请求落在
# 「单段连续生成」的舒适区（story 档：≤3 句 / ≤90 字），再由 vibe_tts_audio.concat_mp3 拼回。
# 与 vibe-video 的 plan_blocks 刻意分叉：后者靠台本的 blockStart/scene 硬边界与
# DP 窗口控制改稿爆炸半径（视频特定）；这里只有一段纯文本，只需按句界贪心装箱。

#: 句末停顿标点（含 ASCII .!? 仅在后随空白/结尾时才算句界，避免切碎 2.5.1 / e.g. 这类）。
_SENT_END = "。！？…；"
_PAUSE = "。！？…；，：、—"
_CLOSERS = "”’」』）)》】\"'"
_SOFT = "，：、"  # 超长单句的次级切点


def split_sentences(text: str) -> list[str]:
    """按句界切句，句末标点与其后的收引号/括号留在本句内；空白折叠，空句丢弃。"""
    text = text.replace("\r\n", "\n")
    out: list[str] = []
    buf: list[str] = []
    n = len(text)
    i = 0
    while i < n:
        ch = text[i]
        buf.append(ch)
        is_end = ch in _SENT_END or ch == "\n"
        if not is_end and ch in ".!?":
            nxt = text[i + 1] if i + 1 < n else " "
            is_end = nxt.isspace() or nxt in _CLOSERS
        if is_end:
            while i + 1 < n and (text[i + 1] in _CLOSERS or text[i + 1] in _SENT_END):
                i += 1
                buf.append(text[i])
            s = "".join(buf).strip()
            if s:
                out.append(s)
            buf = []
        i += 1
    tail = "".join(buf).strip()
    if tail:
        out.append(tail)
    return out


#: 成对的引号、括号、书名号和读音标注 <字|读音>：里面的句号不算一句话完了。
_PAIRS = dict(zip("“‘「『（(【《<", "”’」』）)】》>"))
#: 后面一定还有话的，跟着什么都不切：Dr. Who、e.g. The Terminal。
_NEVER = set("mr mrs ms dr prof st e.g i.e vs cf viz approx".split())
#: 句点后面空一格也不算完的英文缩写。带点的（U.S.、a.m.）和单个字母不用列，跟它们一样办。
_ABBR = set(
    "jan feb mar apr jun jul aug sep sept oct nov dec mon tue tues wed thu thur thurs fri"
    " etc al esp fig figs eq vol vols ch sec pp ed eds ref resp ver rev ext tel misc temp min max"
    " avg incl excl est corp inc ltd co dept univ gov jr sr ph.d ca hr hrs mins secs yr yrs lb lbs"
    " oz ft".split()
)
#: 缩写和单个字母后面跟着这些词（首字母大写），就是另起了一句。人名里的字母后面是姓，常见的姓不列：
#: He、Will、May、Close、Read、Mark、Page。
_OPENERS = set(
    "a an the this that these those it its i you your we our they their she her my"
    " it's that's there's here's what's let's you're you'll you've we're we'll we've they're i'm i'll"
    " don't doesn't didn't can't won't isn't aren't wasn't"
    " and but or so yet because since if unless until once when whenever while before after then"
    " now next first second third fourth last finally instead otherwise meanwhile however besides"
    " what why how where who which whoever whatever whether"
    " in on at to for from with without by as up down inside outside beyond beside"
    " not no nothing nobody none never neither everything anything something everyone anyone someone"
    " all any both each every some many most more less few only just even still also again already"
    " normally usually sometimes maybe perhaps actually right same another"
    " one two three four five six seven eight nine ten"
    " do does did is are was were can could would should must have has had"
    " run open type use try take make give get go see look watch write save send ask tell say put set"
    " add keep stop start wait check find pick choose copy paste click press hit tap drop plug pull"
    " leave turn call move change switch swap show follow build fix install think remember imagine"
    " notice want need claude".split()
)
#: 小写开头也能另起一句的命令名。文件名（hello.py）和带下划线的名字（read_file）看样子就认得，不用列。
_COMMANDS = set(
    "ls cd cat rm cp mv pwd echo grep git npm npx pnpm yarn uv uvx pip python python3 node bash zsh"
    " curl ssh docker claude".split()
)


def _ends_sentence(text: str, i: int) -> bool:
    """text[i] 是 `.!?` 里的一个，问它是不是一句话的末尾。小数、省略号、缩写都不是，文件名收尾的是。"""
    rest = text[i + 1 :]
    if rest and not rest[0].isspace():
        return False
    if text[i] != ".":
        return True
    if text[:i].endswith("."):
        return False
    word = re.search(r"[A-Za-z0-9_.'’-]*$", text[:i])[0].lower()
    after = re.match(r"\s*([\w.'’-]*)", rest)[1].replace("’", "'").rstrip(".")
    if word in _NEVER:
        return False
    if word == "no":  # No. 5 是编号，别的都是「不」
        return not after[:1].isdigit()
    if word in _ABBR or all(len(x) == 1 and x.isalpha() for x in word.split(".")):
        return after[:1].isupper() and after.lower() in _OPENERS
    if after[:1].islower():  # 多半是没列进来的缩写
        return after in _COMMANDS or bool(re.search(r"\w\w\.\w|[a-z]_[a-z]", after))
    return True


def split_spoken(text: str) -> list[str]:
    """一行口播 → 一句一句，按句配音用：一句话一次请求。接起来就是原文，只少句间空格。

    只在一句话真说完的地方切（`。！？`，英文的 `.!?`）；分号、省略号不切，引号括号里的不切。
    拿不准就不切：多念一句无妨，把小数、文件名从中间切开，两截都念错。
    """
    out: list[str] = []
    wait: list[str] = []  # 还没等到的右引号、右括号
    start = i = 0
    while i < len(text):
        ch = text[i]
        if wait and ch == wait[-1]:
            wait.pop()
        elif ch == '"':
            wait.append(ch)
        elif ch in _PAIRS:
            wait.append(_PAIRS[ch])
        elif not wait and (ch in "。！？" or ch in ".!?" and _ends_sentence(text, i)):
            while i + 1 < len(text) and text[i + 1] in "。！？.!?":
                i += 1
            out.append(text[start : i + 1].strip())
            start = i + 1
        i += 1
    out.append(text[start:].strip())
    return [s for s in out if s]


def _split_long(sentence: str, max_chars: int) -> list[str]:
    """单句超长时按软停顿（，：、）切成 ≤max_chars 的片段；无软停顿则原样保留（宁长勿断词）。"""
    if len(sentence) <= max_chars:
        return [sentence]
    parts: list[str] = []
    cur = ""
    for piece in _iter_soft(sentence):
        if cur and len(cur) + len(piece) > max_chars:
            parts.append(cur)
            cur = piece
        else:
            cur += piece
    if cur:
        parts.append(cur)
    return parts


def _iter_soft(sentence: str):
    start = 0
    for i, ch in enumerate(sentence):
        if ch in _SOFT:
            yield sentence[start : i + 1]
            start = i + 1
    if start < len(sentence):
        yield sentence[start:]


def close_chunk(text: str) -> str:
    """块文本末尾无停顿标点者补 `。`（上游按标点断句合并段）。

    `，：、—` 结尾视为有意续接，原样保留（补 `。` 会拼出 `，。` 双标点）；收引号/括号不算末字。
    """
    body = text.rstrip(_CLOSERS)
    if body and body[-1] not in _PAUSE:
        return text + "。"
    return text


def split_chunks(text: str, max_sentences: int = 3, max_chars: int = 90) -> list[str]:
    """把任意长文本贪心装箱成合成块：每块 ≤max_sentences 句且 ≤max_chars 字。

    - 单句本身超 max_chars：先按软停顿切开，切不开则独占一块（不截断内容）；
    - 返回的块已 close_chunk；空文本返回 []；块拼接即原文（仅可能补句末 `。`）。
    """
    if max_sentences < 1 or max_chars < 1:
        raise ValueError("max_sentences / max_chars 必须 ≥ 1")
    units: list[str] = []
    for s in split_sentences(text):
        units.extend(_split_long(s, max_chars))
    chunks: list[str] = []
    cur: list[str] = []
    cur_len = 0
    for u in units:
        if cur and (len(cur) >= max_sentences or cur_len + len(u) > max_chars):
            chunks.append(close_chunk("".join(cur)))
            cur, cur_len = [], 0
        cur.append(u)
        cur_len += len(u)
    if cur:
        chunks.append(close_chunk("".join(cur)))
    return chunks
