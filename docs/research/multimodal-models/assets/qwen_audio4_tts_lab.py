#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Qwen-Audio-4-TTS 接口机制原型：复刻的是「发出去之前和收回来之后」的规矩，不是模型。

不联网、不出声，只用标准库；同一条命令的输出永远一样。
    python3 -I qwen_audio4_tts_lab.py --selftest      逐条核对官方示例和公开实测
    python3 -I qwen_audio4_tts_lab.py --experiments   走查一句话，再逐个拆掉机制看坏在哪

五个机制：A 计费  B 切句与标签  C 注音与停顿  D 时间戳对回原文  E 限流
官方没写明的规则由本脚本自定，都标了「自定」。
"""
import argparse
import difflib
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape

PRICE = 1.4  # 元 / 万字符，北京地域
RPM = 180  # 每分钟次数
FPS = 30


def parse(ssml):
    """只解析本脚本自己拼的短文本；带声明或实体定义的一律不收。"""
    if "<!" in ssml:
        raise ET.ParseError("不收带声明的文本")
    return ET.fromstring(ssml)


# ---------- A. 计费 ----------
def is_han(c):
    name = unicodedata.name(c, "")
    return name.startswith(("CJK UNIFIED", "CJK COMPATIBILITY IDEOGRAPH"))


def billed(text, ssml=False, han=2):
    """一个汉字算 2 个字符，其余每个算 1 个；SSML 标签不算。"""
    if ssml:
        text = "".join(parse(text).itertext())
    return sum(han if is_han(c) else 1 for c in text)


def yuan(chars):
    return chars / 10000 * PRICE


def total_usage(events, add_up=False):
    """每个事件带的是累计值，取最后一个；add_up 是错误做法。"""
    return sum(events) if add_up else events[-1]


# ---------- B. 切句与标签 ----------
CONTROL = set("sad,amazed,deep and loud shouting,trembling,angry,excited,sarcastic,curious,like dracula,bored,"
              "tired,scornful,shouting,asmr,panicked,mischievously,empathetic,whispers,reluctantly,crying,"
              "serious,very slowly,very fast".split(","))
EVENT = set("gasp,sighing,clears throat,giggles,laughing,cough,snorts".split(","))
END = "。！？!?；;\n"  # 自定：遇到这些算一句说完
LIMIT = 30  # 自定：一句超过这么多字就在逗号处切开，官方没有公布这个数


class Splitter:
    """分段送来的文本：说完的句子马上念，没说完的先存着，finish 时把剩下的也念掉。"""

    def __init__(self, hold=True):
        self.hold, self.buf = hold, ""

    def feed(self, piece):
        if not self.hold:
            return [piece]
        self.buf += piece
        out = []
        while True:
            at = next((i for i, c in enumerate(self.buf) if c in END), None)
            if at is None:
                return out
            out.append(self.buf[:at + 1])
            self.buf = self.buf[at + 1:]

    def finish(self):
        rest, self.buf = self.buf, ""
        return [rest] if rest else []


def cut_long(sentence, limit=LIMIT):
    """长句在逗号处切开，每段不超过 limit 个字。"""
    out, cur = [], ""
    for part in re.findall(r"[^，,]*[，,]?", sentence):
        if cur and len(cur) + len(part) > limit:
            out.append(cur)
            cur = ""
        cur += part
    return out + [cur] if cur else out


def moods(pieces, repeat=False):
    """每段各带什么情绪。标签只管自己那一段；repeat 是补救：把上一段的标签重写一遍。"""
    out, last = [], None
    for p in pieces:
        m = re.match(r"\[([a-z ]+)\]", p)
        mood = m.group(1) if m and m.group(1) in CONTROL else None
        if repeat and mood is None:
            mood = last
        last = mood or last
        out.append((mood, re.sub(r"\[[a-z ]+\]", "", p)))
    return out


def covered(pairs):
    """带着情绪念出来的字占多少。"""
    return sum(len(t) for m, t in pairs if m) / sum(len(t) for _, t in pairs)


# ---------- C. 注音与停顿 ----------
# 自定写法：{典当行|dian3 dang4 hang2} 标读音，{停 1500ms} 标停顿
MARK = re.compile(r"\{(?:停 (\S+?)|([^|{}]+)\|([^{}]+))\}")


def phoneme(word, ph, check=True):
    """拼音每个带 1 到 5 的声调，个数跟汉字一样多；英文用 CMU 音标。"""
    if any(map(is_han, word)):
        kind, items = "py", ph.split()
        if check and not all(re.fullmatch(r"[a-zü]+[1-5]", x) for x in items):
            raise ValueError(f"{word}：拼音要带 1 到 5 的声调")
        if check and len(items) != len(word):
            raise ValueError(f"{word}：{len(word)} 个字，{len(items)} 个拼音")
    else:
        kind = "cmu"
    return f'<phoneme alphabet="{kind}" ph="{ph}">{escape(word)}</phoneme>'


def to_ssml(line, check=True, esc=True):
    out, at = [], 0
    for m in MARK.finditer(line):
        out.append(escape(line[at:m.start()]) if esc else line[at:m.start()])
        if m.group(1):
            pause_ms(m.group(1))  # 写错就在这里拦下
            out.append(f'<break time="{m.group(1)}"/>')
        else:
            out.append(phoneme(m.group(2), m.group(3), check))
        at = m.end()
    out.append(escape(line[at:]) if esc else line[at:])
    return "<speak>" + "".join(out) + "</speak>"


def parses(ssml):
    try:
        parse(ssml)
        return True
    except ET.ParseError:
        return False


def pause_ms(*times):
    """连着写的停顿加起来算，超过 10 秒只留 10 秒。"""
    total = 0
    for t in times:
        got = re.fullmatch(r"(\d+)(ms|s)", t)
        if not got:
            raise ValueError(f"停顿 {t} 要写成整数，单位用 s 或 ms")
        n, unit = got.groups()
        lo, hi = (1, 10) if unit == "s" else (50, 10000)
        if not lo <= int(n) <= hi:
            raise ValueError(f"停顿 {t} 超出范围")
        total += int(n) * (1000 if unit == "s" else 1)
    return min(total, 10000)


def final_length(duration, rate=1.0):
    """先按目标时长合成，再调语速。"""
    return duration / rate


# ---------- D. 时间戳对回原文 ----------
DOC_TEXT = "你好，欢迎使用语音合成。"
DOC_WORDS = [("你", 160, 240), ("好", 240, 560), ("，欢", 800, 960), ("迎", 960, 1120), ("使", 1120, 1280),
             ("用", 1280, 1440), ("语", 1440, 1600), ("音", 1600, 1760), ("合", 1760, 1920), ("成", 1920, 2400)]


def align(original, words):
    """原文每个字的开口时刻。逐字比对；原文写数字、念出来是汉字的，整段对整段。"""
    spoken = [(c, b, e) for text, b, e in words for c in text if c not in "，。！？、,.!? "]
    heard = "".join(c for c, _, _ in spoken)
    keep = [i for i, c in enumerate(original) if c not in "，。！？、,.!? "]
    wrote = "".join(original[i] for i in keep)
    start = [None] * len(original)
    for op, a1, a2, b1, b2 in difflib.SequenceMatcher(None, wrote, heard, autojunk=False).get_opcodes():
        for k in range(a1, a2):
            j = b1 + (k - a1) if op == "equal" else b1
            if b2 > b1:
                start[keep[k]] = spoken[j][1]
    return start


def by_index(original, words, i):
    """错误做法：把返回的序号当成原文里的第几个字。"""
    return words[min(i, len(words) - 1)][1]


# ---------- E. 限流 ----------
def run_batch(lines, workers, paced, call_ms=1000, fail_ms=100):
    """workers 路同时发。paced 按每分钟 180 次匀着发；不 paced 就是念完立刻发、被拒立刻重发。
    自定：任意 60 秒内最多接 180 次，被拒的不占次数。"""
    accepted, sent, refused, left = [], 0, 0, lines
    free = [0] * workers
    gap = -(-60000 // RPM) if paced else 0
    next_slot = 0
    while left:
        w = min(range(workers), key=lambda k: free[k])
        now = max(free[w], next_slot) if paced else free[w]
        next_slot = now + gap
        sent += 1
        if sum(1 for t in accepted[-RPM:] if now - t < 60000) < RPM:
            accepted.append(now)
            free[w] = now + call_ms
            left -= 1
        else:
            refused += 1
            free[w] = now + fail_ms
    return {"发出": sent, "被拒": refused, "用时": round(max(free) / 1000, 1)}


# ---------- 自检 ----------
JA = {  # 公开实测里的六段文字与它们的真实账单（zenn.dev/mei999/articles/qwen-audio-4）
    "朝の図書館は、まだ静かにしています。棚のあいだを歩くと、古い紙と木の匂いがしました。司書の人が、窓のカーテンを開けると、"
    "まっ白な光が長い机に落ちてきます。今日は一日、ここで調べものをしようと思います。": 127,
    "The morning train arrives at platform four, right on schedule. Please mind the gap between the train and the "
    "platform edge, and stand behind the yellow line until it stops.": 172,
    "新しい季節が始まります。今日はどんな一日になるのでしょうか。少しだけ、空を見上げてみましょう。": 59,
    "読み上げの速さは、秒数で指定できます。長めに指定すればゆったりと、短めに指定すれば、少し急ぎ足で話す声になります。": 75,
    "声のクローンを作ると、好きな文章をその声で読み上げてもらえます。ここでは、元の録音と同じくらい自然に聞こえるかを確かめています。": 80,
    "クウェンオーディオフォーは、阿里雲のモデルスタジオで使える音声モデルです。今回の記事では、音声合成と音声認識を試しました。": 80,
}
SHORT = "朝の図書館は、まだ静かにしています。棚のあいだを歩くと、古い紙と木の匂いがしました。"
ROOM = "请把 305 份资料送到 305 号会议室。"
ROOM_SAID = "请把三百零五份资料送到三零五号会议室"


def refuses(line):
    try:
        to_ssml(line)
    except ValueError:
        return True
    return False


def checks():
    yield "计费：官方五个例子", [billed(t) for t in ("你好", "中A文123", "中文。", "中 文。", DOC_TEXT)] == [4, 8, 5, 6, 22]
    yield "计费：官方调用示例 21 个字符", billed("欢迎使用百炼语音合成。") == 21
    yield "计费：公开实测六段文字全对上", all(billed(t) == n for t, n in JA.items())
    yield "计费：SSML 标签不算，53 还是 53", billed(f'<speak>{SHORT}<break time="2s"/></speak>', ssml=True) == 53
    yield "计费：没开 SSML，<strong> 当普通字收钱，53 变 70", \
        billed(SHORT.replace("まだ静かに", "<strong>まだ静かに</strong>")) == 70
    yield "计费：累计用量取最后一个", total_usage([22, 44, 66]) == 66
    s = Splitter()
    yield "切句：没说完先存着", s.feed("床前明月光，") == [] and s.feed("疑是地上霜。举头") == ["床前明月光，疑是地上霜。"]
    yield "切句：结束时把剩下的念掉", s.finish() == ["举头"]
    yield "标签：23 个管语气，7 个是声响", (len(CONTROL), len(EVENT)) == (23, 7)
    yield "标签：官方示例第二句换语气", [m for m, _ in moods(["[serious]请注意安全事项。", "[excited]好了，现在让我们开始吧！"])] \
        == ["serious", "excited"]
    doc = '<speak>去<phoneme alphabet="py" ph="dian3 dang4 hang2">典当行</phoneme>把这个玩意' \
          '<phoneme alphabet="py" ph="dang4 diao4">当掉</phoneme></speak>'
    yield "注音：跟官方示例逐字相同", to_ssml("去{典当行|dian3 dang4 hang2}把这个玩意{当掉|dang4 diao4}") == doc
    yield "注音：英文走 CMU", 'alphabet="cmu" ph="S AY N"' in to_ssml("How to spell {sin|S AY N}?")
    yield "停顿：5 秒连写三次只留 10 秒", pause_ms("5s", "5s", "5s") == 10000
    yield "停顿：1.5 秒要写成 1500 毫秒", refuses("{停 1.5s}") and to_ssml("{停 1500ms}") == '<speak><break time="1500ms"/></speak>'
    yield "时长：先 5 秒再 1.25 倍速，得 4 秒", final_length(5, 1.25) == 4.0
    got = align(DOC_TEXT, DOC_WORDS)
    yield "时间戳：「语」在 1440 毫秒开口", got[DOC_TEXT.index("语")] == 1440
    yield "时间戳：标点没有开口时刻", got[2] is None and got[-1] is None
    yield "时间戳：全落在 80 毫秒的格子上", all(t % 80 == 0 for _, b, e in DOC_WORDS for t in (b, e))
    said = [(c, 160 * (i + 1), 160 * (i + 2)) for i, c in enumerate(ROOM_SAID)]
    got = align(ROOM, said)
    first, second = ROOM.index("305"), ROOM.rindex("305")
    yield "时间戳：写 305、念三百零五，也找得到", (got[first], got[second]) == \
        (said[ROOM_SAID.index("三百")][1], said[ROOM_SAID.index("三零")][1])
    yield "限流：匀着发没有被拒", run_batch(400, 10, True)["被拒"] == 0


def selftest():
    bad = 0
    for name, ok in checks():
        print(("通过  " if ok else "不通过  ") + name)
        bad += not ok
    print(f"自检 {sum(1 for _ in checks()) - bad} 条通过，{bad} 条不通过")
    return 1 if bad else 0


# ---------- 走查与破坏性实验 ----------
def experiments():
    n = billed(ROOM)
    print(f"走查  「{ROOM}」计 {n} 个字符，{yuan(n):.5f} 元；念出来是「{ROOM_SAID}」")
    print(f"走查  1000 个汉字计 {2 * 1000} 个字符，{yuan(2 * 1000):.2f} 元；1.4 元能念 {10000 // 2} 个汉字")

    wrong, right = billed(DOC_TEXT, han=1), billed(DOC_TEXT)
    print(f"\nE1 计费  把汉字也当 1 个数：示例句算成 {wrong}，实收 {right}，少算 {100 * (right - wrong) / right:.1f}%")
    ev = [right, 2 * right, 3 * right]
    print(f"E1 计费  三句话的用量依次报 {ev}：取最后一个是 {total_usage(ev)}，加起来是 {total_usage(ev, True)}，"
          f"多算成 {total_usage(ev, True) / total_usage(ev):.1f} 倍")
    ok = sum(billed(t) == n for t, n in JA.items())
    kana = sum(any("\u3040" <= c <= "\u30ff" for c in t) for t in JA)
    print(f"E1 对账  别人公开的 {len(JA)} 段字（{kana} 段日文、{len(JA) - kana} 段英文，没有中文），算出来跟服务报回的一样：{ok} 段")

    poem = ["床前明", "月光，疑是", "地上霜。举头望", "明月，低头思故", "乡。"]
    for hold in (True, False):
        s = Splitter(hold)
        got = [x for p in poem for x in s.feed(p)] + s.finish()
        print(f"E2 切句  {'等一句说完再念' if hold else '来多少念多少'}：{len(got)} 段 {got}")
    long = "[sad]照片里的小狗看起来很像我们丢的那只，可它脖子上的花纹不一样，叫它的名字也没有反应，原来我又认错了，只好把寻狗的告示再贴一遍。"
    pieces = cut_long(long)
    lost, kept = moods(pieces), moods(pieces, repeat=True)
    print(f"E2 标签  {len(long) - 5} 个字的长句切成 {len(pieces)} 段（每段不超过 {LIMIT} 字，自定），头一段 {len(pieces[0]) - 5} 个字，"
          f"带着 [sad] 念的占 {100 * covered(lost):.1f}%；每段都补一遍标签占 {100 * covered(kept):.1f}%")

    shop = "他走进{典当行|dian3 dang4 hang2}，{停 1500ms}停了一下。"
    print("\n走查  " + to_ssml(shop))
    print(f"走查  上面这句计 {billed(to_ssml(shop), ssml=True)} 个字符")
    print("\nE3 注音  " + to_ssml("去{典当行|dian3 dang4 hang2}"))
    for why, line in (("少写一个拼音", "去{典当行|dian3 dang4}"), ("没标声调", "{行|hang}不行")):
        try:
            said = to_ssml(line)
        except ValueError as e:
            said = f"发出前拦下：{e}"
        loose = to_ssml(line, check=False)
        print(f"E3 注音  {why}：{said}；不检查的话，格式{'照样合法，本地看不出错' if parses(loose) else '不合法'}")
    line = "Q&A 里说 3<5"
    print(f"E3 转义  「{line}」转义后{'能' if parses(to_ssml(line)) else '不能'}解析，不转义{'能' if parses(to_ssml(line, esc=False)) else '不能'}解析")

    i = DOC_TEXT.index("语")
    true, wrong = align(DOC_TEXT, DOC_WORDS)[i], by_index(DOC_TEXT, DOC_WORDS, i)
    print(f"\nE4 时间戳  「语」是原文第 {i + 1} 个字，真正开口在 {true} 毫秒；照序号去取得到 {wrong} 毫秒，"
          f"晚 {wrong - true} 毫秒，{FPS} 帧的视频里差 {(wrong - true) * FPS / 1000:.1f} 帧")
    print(f"E4 时间戳  一格 80 毫秒，合 {80 * FPS / 1000:.1f} 帧；示例音频 30 个输出记号、{DOC_WORDS[-1][2]} 毫秒，"
          f"每秒 {30 / (DOC_WORDS[-1][2] / 1000):.1f} 个")

    for paced in (False, True):
        r = run_batch(400, 10, paced)
        print(f"{chr(10) if not paced else ''}E5 限流  400 行、10 路同时发，{'按每分钟 180 次匀着发' if paced else '被拒就立刻重发'}："
              f"发出 {r['发出']} 次，被拒 {r['被拒']} 次，{r['用时']} 秒发完")
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--experiments", action="store_true")
    a = ap.parse_args()
    if not (a.selftest or a.experiments):
        ap.print_help()
        sys.exit(2)
    sys.exit((selftest() if a.selftest else 0) or (experiments() if a.experiments else 0))
