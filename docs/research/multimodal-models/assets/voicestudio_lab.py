#!/usr/bin/env python3
"""VoiceStudio v0.6.3 六处规则的小型复刻：挑设备、估时长、切长文、调音量、对时间、按内容存。

只复刻规则，不含语音模型，也不发声：「录音」用一串数字代替。规则读自
https://github.com/debpalash/VoiceStudio 提交 ff6506738292e7e176636712f827606db72f66bd，
每个函数的说明里写着对应的源文件。纯标准库，两遍输出一样。

  python3 voicestudio_lab.py --selftest      逐条核对规则
  python3 voicestudio_lab.py --experiments   五个破坏性实验
"""
import argparse
import difflib
import hashlib
import json
import math
import re
import sys

# ── 1. 挑设备（backend/services/engine_routing.py 和各引擎自己的加载代码）────
ENGINES = {  # 名字：(登记的设备, 开跑前去问程序有哪些设备吗, 引擎自己挑设备的先后)
    "OmniVoice": (("cuda", "rocm", "xpu", "mps", "cpu"), False, ("cuda", "xpu", "mps", "cpu")),
    "VoxCPM2": (("cuda", "rocm", "mps", "cpu"), False, ("cuda", "mps", "cpu")),
    "IndexTTS 2.5": (("cuda", "rocm", "cpu"), False, ("cuda", "xpu", "mps", "cpu")),
    "dots.tts": (("cpu",), True, ("cuda", "rocm", "mps", "cpu")),
    "Confucius4": (("cuda", "rocm", "xpu", "npu", "cpu"), False, ("cuda", "xpu", "cpu")),  # 苹果显卡更慢，代码不让它用
    "Ming-TTS": (("cuda",), False, ("cuda",)),
}
HOSTS = {"英伟达显卡": "cuda", "苹果芯片": "mps", "没有显卡": "cpu"}


def route(devices, host):
    """拿登记的设备对这台电脑，从上往下逐条看，第一条对上的算数。返回 (在哪跑, 状态, 原因)。"""
    if host != "cpu" and host in devices:
        return host, "accelerated", None
    if host != "cpu" and devices == ("cpu",):
        return "cpu", "cpu_only", None
    if host != "cpu" and "cpu" in devices:
        return "cpu", "cpu_fallback", f"engine has no {host.upper()} path; running on CPU"
    if host == "cpu" and "cpu" in devices:
        return "cpu", "cpu_only", None
    return devices[0], "unavailable", f"requires {', '.join(devices)}; this host has {host}"


def real(name, host):
    """引擎加载时真正用的设备：照它自己的先后，挑这台电脑有的第一个。"""
    return next((d for d in ENGINES[name][2] if d in (host, "cpu")), None)


def report(name, host, ask=True):
    """软件报给用户的结果。会去问的引擎按问到的报，其余的只按登记表报。"""
    declared, asks, _ = ENGINES[name]
    if asks and ask:
        device = real(name, host)
        return device, "accelerated" if device != "cpu" else "cpu_only", None
    return route(declared, host)


# ── 2. 估时长（omnivoice/utils/duration.py，只留五档常见字符）─────────────────
def weight(text):
    """每个字符念起来要多久，以一个英文字母为 1：汉字 3，数字 3.5，标点 0.5，空格 0.2。"""
    return sum(3.0 if "\u4e00" <= c <= "\u9fff" else 3.5 if c.isdigit() else 0.2 if c.isspace()
               else 1.0 if c.isalpha() else 0.5 for c in text)


def room(text, ref_text, ref_seconds):
    """照录音里的语速，估新句子要留几秒的空；估出来不到 2 秒的放宽一点，太短容易念坏。"""
    seconds = weight(text) / weight(ref_text) * ref_seconds
    return seconds if seconds >= 2 else 2 * (seconds / 2) ** (1 / 3)


REF_FULL = "大锅里先倒半锅水开大火烧，水一开就把面条全部放进去。"  # 假设录音 6 秒，念的是这 24 个字
REF_HALF, NEW_LINE = "大锅里先倒半锅水开大火烧。", "煮三分钟以后放青菜和鸡蛋。"


# ── 3. 切长文（backend/services/chunked_tts.py）─────────────────────────────
MAX_CHARS, DENSE_SHARE, DENSE_FACTOR, FLOOR = 800, 0.3, 2.5, 120
ABBREVIATIONS = {"mr", "mrs", "ms", "dr", "prof", "st", "etc", "vs", "e.g", "i.e", "a.m", "p.m", "u.s"}
TAG = re.compile(r"\[[^\[\]]*\]")


def is_dense(ch):
    return any(a <= ord(ch) <= b for a, b in
               ((0x3040, 0x30FF), (0x3400, 0x4DBF), (0x4E00, 0x9FFF), (0xAC00, 0xD7AF), (0xF900, 0xFAFF)))


def chunk_limit(text, max_chars=MAX_CHARS, dense_rule=True):
    """中日韩文字占到三成，就把上限除以 2.5，最低 120。"""
    dense = sum(map(is_dense, text))
    if dense_rule and dense and dense / len(text) >= DENSE_SHARE:
        return max(FLOOR, min(max_chars, round(max_chars / DENSE_FACTOR)))
    return max_chars


def cut_point(text, limit):
    """句末优先，其次英文的逗号分号冒号，再次空格，都没有就硬切。方括号标记里面不切。"""
    spans = [m.span() for m in TAG.finditer(text)]
    free = lambda i: not any(a <= i < b - 1 for a, b in spans)
    ends = [m.start() for m in re.finditer(r"[。！？]", text)]
    for m in re.finditer(r"[.!?](?=\s|$)", text):
        word = re.search(r"[A-Za-z.]*$", text[:m.start()]).group().lower().lstrip(".")
        if text[m.start()] == "." and (word in ABBREVIATIONS or word.split(".")[-1] in ABBREVIATIONS):
            continue
        ends.append(m.start())
    for found, kind in ((ends, "句末"),
                        ([m.start() for m in re.finditer(r"[;:,](?=\s|$)", text)], "英文逗号"),
                        ([m.start() for m in re.finditer(r"\s", text)], "空格")):
        found = [i for i in found if i < limit and free(i)]
        if found:
            return max(found), kind
    cut = limit - 1
    for a, b in spans:
        if a <= cut < b - 1 and a > 0:
            cut = a - 1
    return cut, "硬切"


def split_text(text, max_chars=MAX_CHARS, dense_rule=True):
    limit, rest, out = chunk_limit(text, max_chars, dense_rule), text.strip(), []
    while len(rest) > limit:
        pos, kind = cut_point(rest, limit)
        out.append((rest[:pos + 1].strip(), kind))
        rest = rest[pos + 1:].lstrip()
    return out + ([(rest, "收尾")] if rest else [])


# ── 4. 调音量（backend/services/audio_dsp.py，单独生成一句时用，故事页和有声书页不走；没带上滤低音、均衡和限幅）───────
def db(x):
    return 20 * math.log10(x)


def peak(samples):
    return max(abs(x) for x in samples)


def average(samples):
    """平均音量：每个数平方，求平均，再开方。"""
    return math.sqrt(sum(x * x for x in samples) / len(samples))


def box_mean(values, width):
    """每一格取前后共 width 格的平均，到两头就少取几格。"""
    total = [0.0]
    for v in values:
        total.append(total[-1] + v)
    last = len(values)
    spans = [(max(0, i - width // 2), min(last, i + width - width // 2)) for i in range(last)]
    return [(total[b] - total[a]) / (b - a) for a, b in spans]


def compress(samples, threshold=-15.0, ratio=1.5, attack=2.0, release=100.0, rate=24000):
    """找平之前的轻压缩：跟着音量走的一条线超过 -15 分贝，多出来的压到三分之二。线升得快（2 毫秒）、降得慢（100 毫秒）。"""
    up, down = (math.exp(-2 * math.pi * 1000 / rate / ms) for ms in (attack, release))
    line, edge, out = 0.0, 10 ** (threshold / 20), []
    for x in samples:
        now = abs(x)
        line = now + (up if now > line else down) * (line - now)
        out.append(x * (line / edge) ** (1 / ratio - 1) if line >= edge else x)
    return out


def level(samples, target=-20.0, amount=0.7, max_gain=8.0, rate=24000):
    """找平：每 0.4 秒往整条的平均音量靠七成，最多动 8 分贝，再把整条的平均挪到 -20 分贝。停顿不放大。"""
    hop, power_db = rate // 100, lambda p: 10 * math.log10(p + 1e-20)
    power = [sum(x * x for x in samples[i:i + hop]) / hop for i in range(0, len(samples), hop)]
    short = box_mean(power, 5)
    top = max(map(power_db, short))
    if top <= -50:
        return samples
    floor = max(-70.0, top - 40)
    heard = [p for p in short if power_db(p) > floor]
    gate = max(floor, power_db(sum(heard) / len(heard)) - 25)
    speech = [power_db(p) > gate for p in short]
    whole = power_db(sum(p for p, s in zip(power, speech) if s) / sum(speech))
    near, share = box_mean([p if s else 0.0 for p, s in zip(power, speech)], 40), box_mean([float(s) for s in speech], 40)
    gains, held = [], None
    for p, part, talking in zip(near, share, speech):
        if talking:
            held = max(-max_gain, min(max_gain, amount * (whole - power_db(p / max(part, 1e-12))))) + target - whole
        gains.append(held)
    first = next(g for g in gains if g is not None)
    gains = [first if g is None else g for g in gains]
    keep = math.exp(-1 / 20)
    for _ in range(2):  # 正着、倒着各抹平一遍，音量才不会跟着单个字跳
        for i in range(1, len(gains)):
            gains[i] = keep * gains[i - 1] + (1 - keep) * gains[i]
        gains.reverse()
    out = []
    for i, x in enumerate(samples):
        at = max(0.0, min(len(gains) - 1.0, (i - hop / 2) / hop))
        k = min(int(at), max(len(gains) - 2, 0))
        after = gains[min(k + 1, len(gains) - 1)]
        out.append(x * 10 ** ((gains[k] + (after - gains[k]) * (at - k)) / 20))
    return out


def peak_normalize(samples, target=-2.0, floor=-50.0):
    """只看最响的那一下，把它拉到 -2 分贝；整段都低于 -50 分贝就不动，免得把底噪放大。"""
    top = peak(samples)
    if top <= 10 ** (floor / 20):
        return samples
    return [x * 10 ** (target / 20) / top for x in samples]


def tone(loudness, shout=None, seconds=2.0, rate=24000):
    """一段假录音：音量一直是 loudness；给了 shout，中间 0.2 秒改成 shout，像有一个字喊得特别响。"""
    n, mid = int(seconds * rate), seconds / 2
    return [(shout if shout and abs(i / rate - mid) < 0.1 else loudness) * math.sin(2 * math.pi * 200 * i / rate) for i in range(n)]


TAKES = {"平稳的一句": tone(0.3), "有一个字特别响的一句": tone(0.1, shout=0.5)}


# ── 5. 对时间（backend/services/speech_alignment.py）────────────────────────
def norm(token):
    return re.sub(r"[^\w]+", "", token).casefold()


def align(text, heard, speech, by_char=False):
    """heard 是识别出来的 (词, 起, 止)。返回每个字的 (字, 开口时刻)。by_char 是拿来对比的改法，原版没有。"""
    tokens = list(re.finditer(r"\w|[^\w\s]+" if by_char else r"\S+", text))
    spans = [None] * len(tokens)
    matcher = difflib.SequenceMatcher(a=[norm(t.group()) for t in tokens], b=[norm(w[0]) for w in heard], autojunk=False)
    for block in matcher.get_matching_blocks():
        for k in range(block.size):
            spans[block.a + k] = heard[block.b + k][1:]
    i = 0
    while i < len(tokens):  # 没对上的一段，夹在左右两个对上的词之间，按字数分时间
        if spans[i] is not None:
            i += 1
            continue
        j = i
        while j < len(tokens) and spans[j] is None:
            j += 1
        left = spans[i - 1][1] if i else speech[0]
        right = max(left, spans[j][0] if j < len(tokens) else speech[1])
        sizes = [len(tokens[k].group()) for k in range(i, j)]
        for k, size in zip(range(i, j), sizes):
            spans[k] = (left, left + (right - left) * size / sum(sizes))
            left, right, sizes = spans[k][1], right, sizes[1:]
        i = j
    out = []
    for token, (start, end) in zip(tokens, spans):
        step = (end - start) / len(token.group())
        out += [(ch, start + n * step) for n, ch in enumerate(token.group())]
    return out


NOODLES = "先把水烧开，再放面条。"


def spoken(first=5, syllable=0.2, pause=0.8):
    """一段假录音里每个字真正的开口时刻：每字 0.2 秒，逗号处停 0.8 秒。"""
    chars = [c for c in NOODLES if norm(c)]
    return [(c, round(i * syllable + (pause if i >= first else 0), 3)) for i, c in enumerate(chars)]


# ── 6. 按内容存（backend/services/longform_parser.py 分段，longform_render.py 认段）──
MARK = re.compile(r"\[(?:voice:[^\[\]]*|pause[^\[\]]*)\]")


def pieces(lines, page):
    """一段存一个文件。故事页一行一行送，一行至少一段；有声书页整份送，碰到换声音、停顿这类标记才断开。"""
    bodies = lines if page == "故事页" else ["\n".join(lines)]
    return [p.strip() for body in bodies for p in MARK.split(body) if p.strip()]


def segment_key(text, voice, engine="omnivoice", speed=None, skip=()):
    """会改变声音的每一项都进钥匙。voice 是这副声音的签名：录音|文字稿|说明|种子。"""
    fields = {"engine": engine, "text": text, "speed": speed, "voice_sig": voice, "sr": 24000}
    fields = {k: v for k, v in fields.items() if k not in skip}
    return hashlib.sha1(json.dumps(fields, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]


class Cache:
    def __init__(self, page="故事页", skip=()):
        self.store, self.page, self.skip, self.made = {}, page, skip, 0

    def render(self, lines, voice):
        """一段配一次。返回这一遍里还在用旧声音的有几行，顺便数重做了几行。"""
        self.made = stale = 0
        for piece in pieces(lines, self.page):
            size, key = piece.count("\n") + 1, segment_key(piece, voice, skip=self.skip)
            if key not in self.store:
                self.store[key] = voice
                self.made += size
            stale += size * (self.store[key] != voice)
        return stale


LINES = ["水先烧开。", "面条下锅。", "煮三分钟。", "放一把青菜。", "关火出锅。"]
EDITED = LINES[:2] + ["煮四分钟。"] + LINES[3:]
OLD_VOICE, NEW_VOICE = "旧录音.wav|文字稿甲||7", "新录音.wav|文字稿乙||7"


# ── 自检 ────────────────────────────────────────────────────────────────────
def selftest():
    sentence = "水烧开以后先放面条，再等三分钟，最后把青菜和鸡蛋一起放进去。"
    article = sentence * 24
    checks = [
        ("苹果芯片跑 OmniVoice：显卡加速", report("OmniVoice", "mps")[1] == "accelerated"),
        ("苹果芯片跑 IndexTTS 2.5：报的是退回 CPU，并带一句原因",
         report("IndexTTS 2.5", "mps") == ("cpu", "cpu_fallback", "engine has no MPS path; running on CPU")),
        ("IndexTTS 2.5 自己挑的却是苹果显卡", real("IndexTTS 2.5", "mps") == "mps"),
        ("dots.tts 只登记了 CPU，问过以后报苹果显卡", (ENGINES["dots.tts"][0], report("dots.tts", "mps")[0]) == (("cpu",), "mps")),
        ("只登记 CPU 的引擎，不去问就报「只用 CPU」，不算退回", report("dots.tts", "cuda", ask=False)[1] == "cpu_only"),
        ("Confucius4 在苹果芯片上，报的和用的都是 CPU", (report("Confucius4", "mps")[0], real("Confucius4", "mps")) == ("cpu", "cpu")),
        ("只认英伟达的引擎到了苹果芯片上：用不了", report("Ming-TTS", "mps")[1] == "unavailable"),
        ("文字稿抄全：新句子的字数是录音的一半，留的时间也是一半", abs(room(NEW_LINE, REF_FULL, 6) - 3) < 1e-9),
        ("文字稿只抄前半句：留的时间长了一倍", abs(room(NEW_LINE, REF_HALF, 6) - 6) < 1e-9),
        ("英文上限 800，中文上限 320", (chunk_limit("word " * 300), chunk_limit(article)) == (800, 320)),
        ("切开再拼回去，一个字不丢", "".join(p for p, _ in split_text(article)) == article),
        ("Dr. 后面的点不当句末", cut_point("Ask Dr. Smith about it. Then go", 31)[0] == 22),
        ("方括号标记不被切断", all(p.count("[") == p.count("]") for p, _ in split_text("好" * 318 + "[pause 2s]" + "好" * 9))),
        ("最响处拉到 -2 分贝", abs(db(peak(peak_normalize(tone(0.3)))) + 2) < 1e-9),
        ("轻压缩：-10.5 分贝的长音压到 -12 分贝，-20 分贝的不动",
         abs(db(peak(compress([10 ** (-10.5 / 20)] * 24000)[-9:])) + 12) < 1e-3 and compress([0.1] * 99) == [0.1] * 99),
        ("近乎无声的不放大", peak_normalize(tone(0.001)) == level(tone(0.001)) == tone(0.001)),
        ("找平以后，两句的平均音量都落在 -20 分贝上下 1 分贝", all(abs(db(average(level(t))) + 20) < 1 for t in TAKES.values())),
        ("英文按词对上", align("Add eggs now.", [("add", 0.1, 0.4), ("eggs", 0.9, 1.2), ("now", 1.3, 1.6)], (0.1, 1.6))[3] == ("e", 0.9)),
        ("同样内容同样的钥匙", segment_key("好", OLD_VOICE) == segment_key("好", OLD_VOICE)),
        ("换了录音，钥匙就变", segment_key("好", OLD_VOICE) != segment_key("好", NEW_VOICE)),
        ("故事页五行是五段；有声书页不加标记，五行合成一段", (len(pieces(LINES, "故事页")), len(pieces(LINES, "有声书页"))) == (5, 1)),
        ("有声书页在行与行之间加停顿标记，又是五段", pieces(["[pause 0.2s]".join(LINES)], "有声书页") == LINES),
    ]
    for name, ok in checks:
        print(("通过  " if ok else "不通过  ") + name)
    if not all(ok for _, ok in checks):
        sys.exit(1)
    print(f"{len(checks)} 条都过")

    print("\n走查用的几组数")
    for host, family in HOSTS.items():
        print(f"  {host}，软件报的：" + "；".join(f"{name} {report(name, family)[1]}" for name in ENGINES))
    print(f"  录音 6 秒、新句子 12 个字：文字稿 24 个字抄全，留 {room(NEW_LINE, REF_FULL, 6):.1f} 秒；只抄前 12 个字，留 {room(NEW_LINE, REF_HALF, 6):.1f} 秒")
    print(f"  {len(article)} 字的中文，每句 {len(sentence)} 字：切成 {[len(p) for p, _ in split_text(article)]}，切点都在{split_text(article)[0][1]}")
    long_line = ("面条、青菜、鸡蛋，" * 50)[:400]
    print(f"  {len(long_line)} 字、只有中文逗号、没有句号：切成 {[len(p) for p, _ in split_text(long_line)]}，第一刀是{split_text(long_line)[0][1]}")
    eggs = align("Add 3 eggs now.", [("Add", 0.1, 0.4), ("three", 0.45, 0.8), ("eggs", 0.85, 1.2), ("now", 1.25, 1.6)], (0.1, 1.6))
    print(f"  Add 3 eggs now. 里的 3：识别成 three，没对上，排在 {eggs[3][1]:.2f} 秒；eggs 对上了，排在 {eggs[4][1]:.2f} 秒")
    print("SELFTEST PASSED ✔")


# ── 破坏性实验 ──────────────────────────────────────────────────────────────
def experiments():
    print("E1 只信登记表，不去问引擎有哪些设备")
    for label, ask in (("原版", True), ("改后", False)):
        wrong = [(host, name, report(name, family, ask)[0], real(name, family))
                 for host, family in HOSTS.items() for name in ENGINES
                 if real(name, family) and report(name, family, ask)[0] != real(name, family)]
        detail = "；".join(f"{host} + {name}，报 {said}，实际 {used}" for host, name, said, used in wrong)
        print(f"  {label}：{len(HOSTS) * len(ENGINES)} 种组合里，报的和实际用的对不上的有 {len(wrong)} 种（{detail}）")

    print("\nE2 中文也按 800 字一块")
    text = "水烧开以后先放面条，再等三分钟，最后把青菜和鸡蛋一起放进去。" * 24
    for label, rule in (("原版", True), ("改后", False)):
        sizes = [len(p) for p, _ in split_text(text, dense_rule=rule)]
        print(f"  {label}：{len(sizes)} 块 {sizes}，最长一块约 {max(sizes) / 800 * 4.5:.1f} 分钟的声音")
    print("  分钟数照源码注释折算：800 个汉字约 4 到 5 分钟，取中间 4.5")
    print(f"  换成 6 秒念 24 个字、2 个标点的那段录音来估，{len(text)} 字（里面 {len(re.findall('[，。]', text))} 个是标点，一个标点只算六分之一个汉字）是 {room(text, REF_FULL, 6) / 60:.1f} 分钟")

    print("\nE3 找平以后，再按最响的一下拉一遍（单独生成一句时的做法）")
    for label, squeeze, last_step in (("原版，轻压缩、找平、把最响处拉到 -2 分贝", True, True), ("改后，到找平为止", True, False),
                                      ("不算轻压缩，找平、把最响处拉到 -2 分贝", False, True)):
        levels = []
        for name, take in TAKES.items():
            done = level(compress(take) if squeeze else take)
            done = peak_normalize(done) if last_step else done
            levels.append(db(average(done)))
            print(f"  {label}：{name}，最响处 {db(peak(done)):.1f} 分贝，平均 {levels[-1]:.1f} 分贝")
        print(f"    两句的平均音量差 {abs(levels[0] - levels[1]):.1f} 分贝")

    print("\nE4 中文整行当一个词（假设每个字念 0.2 秒，逗号处停 0.8 秒）")
    truth = spoken()
    heard = [(c, t, t + 0.2) for c, t in truth]
    speech = (0.0, heard[-1][2])
    for label, by_char in (("原版，按空格分词", False), ("改后，一个字一个词", True)):
        got = [(c, t) for c, t in align(NOODLES, heard, speech, by_char) if norm(c)]
        errors = [(abs(t - u), c, t, u) for (c, t), (_, u) in zip(got, truth)]
        worst = max(errors)
        print(f"  {label}：差得最多的是「{worst[1]}」，排在 {worst[2]:.2f} 秒，其实 {worst[3]:.2f} 秒开口，差 {worst[0]:.2f} 秒"
              if worst[0] > 1e-9 else f"  {label}：{len(errors)} 个字全对，差 0.00 秒")

    print("\nE5 存录音的钥匙漏了声音这一项；同样五行，放在有声书页")
    for label, page, skip in (("故事页，原版", "故事页", ()), ("故事页，漏了声音", "故事页", ("voice_sig",)), ("有声书页，不加标记", "有声书页", ())):
        cache, counts = Cache(page, skip), []
        for lines, voice in ((LINES, OLD_VOICE), (EDITED, OLD_VOICE), (EDITED, NEW_VOICE)):
            stale = cache.render(lines, voice)
            counts.append(cache.made)
        print(f"  {label}：{len(pieces(LINES, page))} 段，头一遍做 {counts[0]} 行，改一行重做 {counts[1]} 行，换录音重做 {counts[2]} 行，还在用旧声音的有 {stale} 行")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--selftest", action="store_true")
    parser.add_argument("--experiments", action="store_true")
    args = parser.parse_args()
    if not (args.selftest or args.experiments):
        parser.error("要 --selftest 或 --experiments")
    if args.selftest:
        selftest()
    if args.experiments:
        experiments()
