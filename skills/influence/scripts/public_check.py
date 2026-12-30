"""公开之前扫一遍：密钥、不该公开的措辞、自己配的词和写法。没扫到的逐个点名。
命中只报位置、类型和字数：密钥、词表里的词、自己配的写法和项目名都不打原字，只有「不该公开的措辞」照打。

  public_check.py 文件或目录 ...                             内容和文件名都扫
  public_check.py --git 仓库 --base origin/main              只看这次要推送的：新增的行、文件名、提交说明、提交人。没有要推的提交或者有没提交的改动，退出码非 0
  public_check.py --published 仓库                          查已经公开的：本机上次 fetch 到的 origin 各分支现在的文件、文件名和分支名（不替你 fetch），不含历史提交；没有 origin 引用就扫本机分支，会说一声
  public_check.py --recent ThreeFish-AI                     每周巡查：名下公开仓库从上次看到的地方起新推送的内容，分支、tag 和 PR 都算；上次以后改过的 Issue、PR 和留言也看，第一次看近 8 天
                                                           第一次跑只记下分支的位置，以前的提交没看，退出码非 0
  public_check.py --history ThreeFish-AI[/仓库]              整段历史：每个分支、tag 和 PR 的全部提交，fork 只看比上游多出来的。慢，扫完一个仓库打一个，扫到哪记着，停了再跑接着来；--again 从头扫一次。只看得到公开的仓库
                                                           词表、自配写法、项目清单、放行名单或这份脚本变了，记过的作废，自动从头扫；以前扫出过命中的仓库，重跑照样点名、退出码非 0
                                                           被 force-push 掉、不在任何分支、tag 和 PR 上的提交看不到，GitHub 上按提交号可能仍打得开

--git、--recent 和 --history 一个提交一个提交地看，加了又删的也算。命中写成「文件@提交:行号」，后面跟 blob 号，用 git cat-file -p <blob 号> 看内容，不把别人起的文件名写进命令。Issue 和留言命中只给网址，内容不显示。
PDF 扫文字、属性和链接地址，里面的图不看，会点名；--recent 和 --history 里的 PDF 不打开，只点名。

自己配的放在 Bot 家目录，不进任何仓库：data/private-terms.txt 一行一个词，必须有；
data/private-patterns.txt 一行一条正则，可以没有，命中了不显示原文。
data/private-notes.md 里列的公司项目名同样拦，命中了不显示原文；有词表没有这份清单就停。
"""
import argparse, bisect, collections, concurrent.futures as cf, functools, hashlib, html, itertools, json, math, os, pathlib, random, re, signal, string, subprocess, sys, tempfile, threading, time, unicodedata, urllib.error, urllib.parse, urllib.request

HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or pathlib.Path(__file__).resolve().parents[3])
TERMS, SHAPES = HOME / "data/private-terms.txt", HOME / "data/private-patterns.txt"
NOTES = HOME / "data/private-notes.md"  # 只在本机；里面列的公司项目名也算自己配的写法
SEEN = HOME / "data/index/public-refs.json"  # 每个公开仓库的分支、tag 和 PR 上次看到哪个提交
TALK = HOME / "data/index/public-talk.json"  # 每个公开仓库的 Issue、PR 和留言看到什么时候
HISTORY = HOME / "data/index/public-history.json"  # --history 扫到哪了：账号/仓库 → 当时的分支和 tag、累计命中数、用的规则指纹
CLEARED = HOME / "data/private-cleared.json"  # 只在本机：协调者逐张看过的图片 {"blob 号": "是什么"}，只认内容哈希，音视频登记也不放行。只管本机推送（--git、直接给路径），--history 和 --recent 扫别人推的，登记过照样点名
NAMED = "名字像密钥的值"
SECRETS = {
    "Anthropic 或 OpenAI key": r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{20,}",
    "Google key": r"\b(?:AIza[0-9A-Za-z_-]{35}|GOCSPX-[A-Za-z0-9_-]{20,}|ya29\.[A-Za-z0-9_-]{30,})",
    "GitHub 或 GitLab token": r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,}|glpat-[A-Za-z0-9_-]{18,})",
    "Slack token": r"\b(?:xox[abeprs]-[A-Za-z0-9-]{10,}|xapp-[A-Za-z0-9-]{20,}|hooks\.slack\.com/services/[A-Za-z0-9/]{30,})",
    "AWS key": r"\b(?:AKIA|ASIA)[0-9A-Z]{16}(?![0-9A-Za-z])",
    "智谱 key": r"\b[0-9a-f]{32}\.[A-Za-z0-9]{16}(?![0-9A-Za-z])",
    "npm 或 PyPI token": r"\b(?:npm_[A-Za-z0-9]{34,}|pypi-[A-Za-z0-9_-]{40,})",
    "Stripe key": r"\b[srp]k_live_[A-Za-z0-9]{16,}",
    "别的模型和搜索服务的 key": r"\b(?:hf_[A-Za-z0-9]{30,}|tvly-[A-Za-z0-9-]{20,}|pplx-[A-Za-z0-9]{30,}|gsk_[A-Za-z0-9]{40,}|xai-[A-Za-z0-9]{40,}|r8_[A-Za-z0-9]{30,})",
    "私钥": r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----",
    "JWT": r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.",
    "带密码的连接串": r"\b[a-z][a-z0-9+]{2,20}://[^\s:@/]*:[^\s:@/$<{]{4,}@",
    "写死的密码或 token": r"(?i)\b(?:api[_-]?key|secret|token|passw(?:or)?d)(?![A-Za-z0-9_])[\"']?\s*[:=]\s*[\"'][A-Za-z0-9_\-/+=.]{16,}[\"']",
    # 名字前后带别的词、不加引号的也认：SERVICE_API_KEY、DB_PASSWORD、client_secret。值还要过 real() 那一关
    NAMED: r"(?i)(?:api[ _-]?key|secret|token|passw(?:or)?d|access[_-]?key|credential|authorization|auth[_-]?key|webhook|密码|密钥|口令|令牌)[a-z0-9_]{0,30}(?:\\?[\"'`])?(?:\s{0,4}(?::=|=>|[:=,(>：|])\s{0,4}|\s{1,4})(?:\\?[\"'`(]){0,2}(?:(?:bearer|basic)\s+)?(?:\\?[\"'`])?([a-z0-9_\-/+=.]{16,200})",
}
# 中英文混排，边界只认 ASCII；前面是下划线的也算开头
SECRETS = {k: v.replace(r"\b", r"(?<![A-Za-z0-9])") for k, v in SECRETS.items()}
# 名字像密钥的值分几条配，种类名一样。字典里那条认得最宽，值写在下一行的也认；可上一行末尾是名字、下一行整条是 NAME=值 时，
# 它会把后一个名字当成前一个的值吞掉。所以另配两条：OLDER 只认带分隔符号的写法；SPACED 跟字典里那条认一样的写法，空白只认空格和制表符
# 三条开头先看首字母，不用在每个位置把名字挨个试一遍；名字里添新的，首字母也要添
OLDER = r"(?i)(?=[astpcw密口令])(?:api[_-]?key|secret|token|passw(?:or)?d|access[_-]?key|credential|authorization|auth[_-]?key|webhook)[a-z0-9_]{0,30}[\"'`]?\s{0,4}(?::=|=>|[:=,(>])\s{0,4}[\"'`(]{0,2}(?:(?:bearer|basic)\s+)?[\"'`]?([a-z0-9_\-/+=.]{16,200})"
SPACED = r"(?i)(?=[astpcw密口令])(?:api[ _-]?key|secret|token|passw(?:or)?d|access[_-]?key|credential|authorization|auth[_-]?key|webhook|密码|密钥|口令|令牌)[a-z0-9_]{0,30}(?:\\?[\"'`])?(?:[ \t]{0,4}(?::=|=>|[:=,(>：|])[ \t]{0,4}|[ \t]{1,4})(?:\\?[\"'`(]){0,2}(?:(?:bearer|basic)[ \t]+)?(?:\\?[\"'`])?([a-z0-9_\-/+=.]{16,200})"
# 值隔得远的：名字后面接「是：」、用几个空格对齐、或者值写在下一行（YAML 的 | 和 > 也算）
APART = r"(?i)(?=[astpcw密口令])(?:api[ _-]?key|secret|token|passw(?:or)?d|access[_-]?key|credential|authorization|auth[_-]?key|webhook|密码|密钥|口令|令牌)[a-z0-9_]{0,30}(?:\\?[\"'`])?(?:[ \t]{0,2}[是为][ \t]{0,2}[：:][ \t]{0,4}|[ \t]{5,8}(?:(?::=|=>|[:=：|])[ \t]{0,8})?|[ \t]{0,4}(?::=|=>|[:=：|])[ \t]{5,8}|[ \t]{0,4}[:=：][ \t]{0,4}(?:[|>][0-9]?[+-]?[ \t]*)?\n[ \t]{1,8})(?:\\?[\"'`(]){0,2}(?:(?:bearer|basic)[ \t]+)?(?:\\?[\"'`])?([a-z0-9_\-/+=.]{16,200})"
# 嵌套深的 YAML：值在下一行、缩进超过 8 格。另配一条而不放宽 APART：放宽了，它会把下一行的长名字当值吞掉，那一行本来认得出的就丢了
DEEP = r"(?i)(?=[astpcw密口令])(?:api[ _-]?key|secret|token|passw(?:or)?d|access[_-]?key|credential|authorization|auth[_-]?key|webhook|密码|密钥|口令|令牌)[a-z0-9_]{0,30}(?:\\?[\"'`])?[ \t]{0,4}[:=：][ \t]{0,4}(?:[|>][0-9]?[+-]?[ \t]*)?\n[ \t]{9,40}(?:\\?[\"'`(]){0,2}(?:(?:bearer|basic)[ \t]+)?(?:\\?[\"'`])?([a-z0-9_\-/+=.]{16,200})"
FAKE = re.compile(r"(?i)example|fake|dummy|placeholder|your|xxx|test|sample|mock|redact|abcdef|123456|deadbeef|changeme|\.(?:py|md|tsx?|js|json|toml|ya?ml)\b")
# 有的字放进方括号，免得这份脚本自己被扫出来
INSIDE = r"(?i)仅限?内[部]|我[司]|(?a:\binternal[- ]onl[y]\b|\bconfidentia[l]\b)"
QUIET, WORDS = "自己配的写法", "词表里的词"
LONGEST = 1000  # 自己配的一处命中超过这么长（贪婪的写法套在长串上）就不能放行，只拦下
EMBED = re.compile(r'(?i)data:imag[e]/|"imag[e]/(?:png|jpe?g|gif|webp)"\s*:\s*\[?\s*"[a-z0-9+/]{64}')  # 嵌在字里的图，和笔记本的输出图。放进方括号，免得点到这份脚本自己
BIG = 5_000_000
SKIP = {".git", "node_modules", ".venv", "__pycache__", ".next"}  # 依赖、缓存和 git 自己的目录，不进去，只点名
AUDIO_VIDEO = re.compile(r"(?i)\.(?:mp[34]|m4[av]|wav|webm|mov|avi|mkv|flac|ogg|oga|opus|aac|wma|wmv|aiff?)$")
PICTURE = re.compile(r"(?i)\.(?:png|jpe?g|gif|webp|avif|heic|bmp|tiff?|ico|icns)$")
HEADS = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"GIF87a", b"GIF89a")  # PICTURE 里别的几种光看开头几个字节分不清，见 is_picture_bytes()
BINARY = re.compile(r"(?i)\.(?:png|jpe?g|gif|webp|avif|heic|bmp|tiff?|ico|icns|woff2?|ttf|otf|eot|mp[34]|m4[av]|wav|mov|webm|avi|mkv|flac|ogg|oga|opus|aac|wma|wmv|aiff?|zip|gz|tgz|bz2|xz|7z|rar|wasm)$")
UNREAD, MEDIA = "  没扫  ", "图片、音视频、字体或压缩包"
USUAL = re.compile(r"[\t\n\r -~\u2010-\u2027\u3000-\u303f\u4e00-\u9fff\uff00-\uffef\ufeff]")  # 中英文正文里常见的字


class Unread(str):
    """这份没扫，里面写为什么。"""


class At(str):
    """提交里的一份文件：打出来的位置，带着它的 blob 号。"""
    blob = ""


def safe(name):
    """位置里的文件名可能是别人起的：换行和看不见的控制字符转义，太长的截掉中间。"""
    name = re.sub(r"[\x00-\x1f\x7f-\x9f\u200b-\u200f\u2028-\u202e\u2066-\u2069\udc80-\udcff]", lambda m: f"\\u{ord(m[0]):04x}", name)
    return name if len(name) <= 200 else f"{name[:150]}…{name[-49:]}"


# 按约定这些文件不打开，只报名字
LOCKED = re.compile(r"(?i)(?:^|/)(?:\.env(?!\.(?:example|sample|template)$)(?:\.[^/]*)?|[^/]*\.(?:pem|key|p12|pfx)|id_(?:rsa|ed25519|ecdsa)|credentials[^/]*|secrets\.[^/]*)$")


def project_names(note):
    """private-notes.md 里「公开词：」后面那一串的项目名：去掉括号里的公开说法，按顿号或逗号分开，到句号为止。"""
    names = []
    for row in re.findall(r"公开词[：:](.+)", note):
        while (bare := re.sub(r"（[^（）]*）|\([^()]*\)", "", row)) != row: row = bare
        names += [n for x in re.split(r"[、，,；;]", row.split("。")[0]) if (n := x.strip(" `*"))]
    return names


def name_rx(name):
    """单独一个词的容易误伤：大小写一致、整词才算。几个词的不分大小写，连着写、用连字符（含各种长短横）或下划线也认。
    末尾多一个 s 照认；几个词的、末词本来带 s 的，不带也认（单个词去掉 s 常是另一个词，不认）。比洗过的那份正文时，名字也先过 plain()。"""
    words = name.split()
    if len(words) > 1: words[-1] = re.sub(r"(?<=..)[sS]$", "", words[-1])
    body = r"[\s_\-\u2010-\u2015]*".join(map(re.escape, words))
    return re.compile(f"(?<![A-Za-z0-9])(?:{body if len(words) == 1 else f'(?i:{body})'})(?i:s)?(?![A-Za-z0-9])")


LINK = re.compile(r"(\[)[^\[\]\n]*(\]\([^()\s]*\))")  # 去掉的是两头，留下链接文字
MARK = re.compile(r"([*`\u00ad\u200b-\u200f\u2060\ufeff]|(?<![A-Za-z0-9])_+|_+(?![A-Za-z0-9]))")  # 零宽字符和加粗、代码记号。下划线夹在词中间的留着


def level(text):
    """去掉行首引用记号，全角转半角。"""
    return re.sub(r"(?m)^[ \t]*(?:>[ \t]*)+", "", unicodedata.normalize("NFKC", text))


def drop(rx, text):
    """去掉 rx 各个组配到的。回 (剩下的字, 把剩下的字里的位置换回原来位置的函数)。"""
    left, end, at, gone = [], 0, [0], [0]
    for m in rx.finditer(text):
        for i in range(1, rx.groups + 1):
            a, b = m.span(i); left.append(text[end:a]); at.append(a - gone[-1]); gone.append(gone[-1] + b - a); end = b
    return "".join(left) + text[end:], lambda i: i + gone[bisect.bisect_right(at, i) - 1]


def unlink(text):
    """拆链接，留下链接文字。跟 drop(LINK, text)[0] 一样，不记位置，快。"""
    return LINK.sub(lambda m: m.string[m.end(1):m.start(2)], text)


def plain(text):
    """项目名的另一种读法：引用记号、链接、加粗和代码记号都去掉。行数不变。"""
    return MARK.sub("", unlink(level(text)))


def readings(name):
    """一个项目名两种比法：原名比原文，洗过的名字比洗过的正文。记号会把名字和旁边的字粘成一个词，所以原文这一遍不能省。"""
    return name_rx(name), name_rx(plain(name))


def starts(text):
    """每行从哪开始。"""
    return [0, *(i + 1 for i, c in enumerate(text) if c == "\n")]


def passes(text):
    """项目名要比的四份：原文、去记号、再拆链接，和先拆链接再去记号（下划线紧挨着链接时，两种次序读出来不一样；一样就空着）。"""
    flat = level(text); bare, other = MARK.sub("", flat), MARK.sub("", unlink(flat)); unlinked = unlink(bare)
    return text, bare, unlinked, other if other != unlinked else ""


def named(rx, views):
    """一个项目名在几份里的命中。比中的地方从原文起就挖掉（一个字换一个不算字母数字的占位符，换行照留，后面的列号不动），后面的读法比出来的就是别处：
    同一处只报一次，别处逐处报，放行一处带不过另一处。"""
    text, bare, unlinked, other = views
    blank = lambda m: re.sub(r"[^\n]", "\ufffc", m[0])
    if first := list(rx[0].finditer(text)): text, bare, unlinked, other = passes(rx[0].sub(blank, text))
    if second := list(rx[1].finditer(bare)): bare = rx[1].sub(blank, bare); unlinked = drop(LINK, bare)[0]
    third, fourth = list(rx[1].finditer(unlinked)), list(rx[1].finditer(other))
    if fourth and (second or third):  # 第四份跟前两份报过的有一个字重着，就是同一处。都换回 level(text) 里的位置来比
        flat = level(text); half, h = drop(LINK, flat); o, b, u = drop(MARK, half)[1], drop(MARK, flat)[1], drop(LINK, bare)[1]
        span = lambda m, back: {back(i) for i in range(m.start(), m.end())}
        had = {i for ms, back in ((second, b), (third, lambda i: b(u(i)))) for m in ms for i in span(m, back)}
        fourth = [m for m in fourth if had.isdisjoint(span(m, lambda i: h(o(i))))]
    return first + second + third + fourth


def noted_names():
    """本机笔记里的公司项目名。词表和笔记都没有（别人的克隆）回空的；有词表没笔记、有笔记认不出清单，都停，不能当成没有要拦的。"""
    if not NOTES.exists():
        if TERMS.exists(): sys.exit(f"有词表却没有 {NOTES}（公司项目名清单），没法查项目名，停")
        return []
    names = project_names(NOTES.read_text())
    if not names: sys.exit(f"{NOTES} 里没认出项目清单（要有「公开词：名字（公开说法）、…。」），没法查项目名，停")
    return names


def secrets(named_too=True):
    """像密钥的写法：上面那些，加自己配的和公司项目名（named_too 为假不带项目名，调用的人自己查）。单个词的误伤了逐行记进 public-ok.txt 放行。"""
    own = [x for x in SHAPES.read_text().splitlines() if x.strip() and not x.startswith("#")] if SHAPES.exists() else []
    return [(k, re.compile(v)) for k, v in [*SECRETS.items(), (NAMED, OLDER), (NAMED, SPACED), (NAMED, APART), (NAMED, DEEP)]] + [(QUIET, re.compile(x, re.I)) for x in own] + [(Name(), readings(n)) for n in (noted_names() if named_too else [])]  # 自己配的一条一个规则，叠在一起的两处都报得出


def rules(named_too=True):
    if not TERMS.exists():
        raise SystemExit(f"没有词表 {TERMS}，先建好再扫")
    words = [w.strip() for w in TERMS.read_text().splitlines() if w.strip() and not w.startswith("#")]
    if not words:
        raise SystemExit("词表是空的")
    return [*(secrets() if named_too else secrets(False)), ("不该公开的措辞", re.compile(INSIDE)), (WORDS, re.compile("|".join(map(re.escape, words)), re.I))]


def rulebook():
    """这份脚本、现在用的全部规则（词表、自配写法、项目名都在里面）和放行名单里的号合成一个指纹，不带原文。哪个变了，--history 记过的都不算数。"""
    used = [[kind, [x.pattern for x in rx] if isinstance(kind, Name) else rx.pattern] for kind, rx in rules()]
    return hashlib.sha256(pathlib.Path(__file__).read_bytes() + json.dumps([used, sorted(cleared_blobs())]).encode()).hexdigest()


def real(value):
    """像不像真的 key：字母和数字混着，够乱，又不带占位的词。整串换着来四回以上，或者有一截 12 个字以上是这样。"""
    mess = lambda c: -sum(n / len(c) * math.log2(n / len(c)) for n in collections.Counter(c).values())
    turns = lambda c: len(re.findall(r"(?i)(?<=[a-z])\d|(?<=\d)[a-z]", c)); parts = re.split(r"[-_/+=.]", value)
    return not FAKE.search(value) and any(turns(c) >= least and mess(c) >= 3 for c, least in [("".join(parts), 4), *((p, 1) for p in parts if len(p) >= 12)])


class Name(str):
    """项目名那几条规则的种类：打出来、放行都跟「自己配的写法」一样，只是原文和 plain() 过的两份都比。"""
    def __new__(cls): return super().__new__(cls, QUIET)


def hunt(rs, text):
    """(种类, 命中)，一条规则一条规则地找。自己配的写法能放行，少报一处就是放掉一处，叠着的也要找出来。"""
    views = None
    for kind, rx in rs:
        if isinstance(kind, Name):
            views = passes(text) if views is None else views
            yield from ((QUIET, m) for m in named(rx, views))  # 行号照原文，列号照命中所在的那份
            continue
        if kind != QUIET:
            yield from ((kind, m) for m in rx.finditer(text) if kind != NAMED or real(m[1]))
            continue
        at, end = 0, -1
        while at <= len(text) and (m := rx.search(text, at)):
            if m.end() > end: end = m.end(); yield kind, m  # 比报过的多出字来才另算一处
            # 超过 LONGEST 的不能放行，报出这一处就够挡住了；end - LONGEST 之前起头的要么多不出字，要么同样超长，整段跳过。长串上就不再一个字一个字地试
            at = max(m.start() + 1, end - LONGEST) if m.end() - m.start() > LONGEST else m.start() + 1


def cover(name, rs):
    """打出来的文件名。带着不该公开的字的那几段整段换成 ＊，后面跟整个名字的短指纹，认得出是哪一个又不带原来的字。末尾的 @提交号 照留。"""
    name, at = re.fullmatch(r"(.*?)(@[0-9a-f]{9})?", name, re.S).groups("")
    bad = lambda x: any(True for y in passes(x) for _ in hunt(rs, y))
    if not bad(name): return safe(name) + at
    got = "/".join("＊" if bad(x) else x for x in name.split("/"))
    return f"{'…' if bad(got) else safe(got)} #{hashlib.sha256(name.encode(errors='surrogateescape')).hexdigest()[:12]}{at}"


def scan(where, text, rs, known=None, reading=0):
    blob, where = getattr(where, "blob", ""), safe(where) if where.startswith("https://") else cover(where, rs)
    tail = f"  blob {blob}" if blob else ""
    if text is None:
        yield f"{where}  不能打开的文件  请主人自己看"
        return
    if isinstance(text, Unread):
        yield f"{where}{UNREAD}{text}，请主人看{tail}"
        return
    seen, nth, known = set(), collections.Counter(), set() if known is None else known
    lines, whole = functools.cache(starts), {}  # 每行从哪开始；每行的指纹（长行上几万处命中，只算一次）
    def place(m):  # 项目名可能是在洗过、挖过的那份上比中的，行和列照命中所在的那一份算
        at = lines(m.string); n = bisect.bisect_right(at, m.start())
        return n, m.start() - at[n - 1] + 1
    for kind, m in sorted(hunt(rs, text), key=lambda x: (x[1].string is not text, *place(x[1])) if x[0] == QUIET else (False, 0, 0)):  # 自己配的按出现先后编号，原文里就有的在前
        n, col = place(m)
        key, at, shown = (n, col, m[0], m.string) if kind == QUIET else (n, kind), "", kind  # 自己配的能放行，所以逐处报，认一处不带出另一处；不同读法的列号对不到一起，各算各的
        if key not in seen:
            seen.add(key)
            if kind == QUIET:  # 放行行里写明哪种读法、本行第几处、第几列
                if (m.string, n) not in whole: begin = lines(m.string); whole[m.string, n] = hashlib.sha256(m.string[begin[n - 1]:begin[n] - 1 if n < len(begin) else len(m.string)].encode(errors="surrogatepass")).digest()
                same = (n, col, hashlib.sha256(m[0].encode(errors="surrogatepass")).digest(), whole[m.string, n]); nth[n] += 1
                if same in known: continue  # 别的读法里同一列、同样的字、整行也一样：就是那一处
                known.add(same); at = f"，读法 {reading}" * bool(reading) + f"，本行第 {nth[n]} 处，{'' if m.string is text else '去掉记号后'}第 {col} 列"
                if len(m[0]) > LONGEST: shown, at = f"{QUIET}（太长，不能放行）", at
            elif kind == WORDS: at = f"，第 {col} 列"
            yield f"{where}  {shown}（内容不显示）" if where.startswith("https://") else f"{where}:{n}  {shown}  {f'（{len(m.group(0))} 个字符{at}，不显示）' if kind in SECRETS or kind in (QUIET, WORDS) else m.group(0)}{tail}"


def bare_env():
    """打开外来 PDF 的程序只带 PATH 和 LANG，别的环境变量都不带。"""
    return {k: os.environ[k] for k in ("PATH", "LANG") if k in os.environ}


def unescaped(line):
    """\\u、百分号和 HTML 转义还原成原来的字，还原出来的换行当空格，行号不变。"""
    line = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), line)
    return html.unescape(urllib.parse.unquote(line)).replace("\n", " ")


def again(text):
    """有转义的行还原出来再读一遍。只留这些行和前后十行（值写在别的行上也对得上），其余空着，行号不变；没有转义回空串。"""
    lines = text.split("\n"); done = [unescaped(x) for x in lines]
    keep = {j for i, (a, b) in enumerate(zip(lines, done)) if a != b for j in range(i - 10, i + 11)}
    return "\n".join(x if i in keep else "" for i, x in enumerate(done)) if keep else ""


def reads(raw):
    """(能读成的几种字, 为什么没读全)。UTF-8 读得通就一种；读不通的，UTF-16 和 GB18030 也各读一遍。PDF 抽属性、链接地址和字，里面的图看不了。
    空字节去掉：混进空字节的文章，里面的词也要认得出。"""
    clean = lambda x: x.replace("\0", "").replace("\r\n", "\n")
    if raw[:5] == b"%PDF-":
        run = lambda *c: subprocess.run(c, input=raw, capture_output=True, timeout=120, env=bare_env()).stdout
        try: about, body = b"".join(run("pdfinfo", "-enc", "UTF-8", x, "-") for x in ("-custom", "-meta", "-url")), run("pdftotext", "-enc", "UTF-8", "-", "-")
        except (OSError, subprocess.TimeoutExpired): about = body = b""
        got = [clean(x.decode(errors="replace")) for x in (about, body) if x.strip()]
        got += [y for x in got if (y := re.sub(r"(?<=[\u4e00-\u9fff])\s*\n\s*(?=[\u4e00-\u9fff])", "", x)) != x]  # 换行处断开的词接上再扫一遍
        return got, ("PDF 里面的图没看" if body.strip() else "PDF 里抽不出字，里面的图没看") + "，批注和附件也没看"
    why, got, part = "", [clean(raw.decode(errors="replace"))], ""
    if "\ufffd" in got[0] or b"\0" in raw:
        for name in ("utf-16-le", "utf-16-be"):
            try: got.append(clean(raw.decode(name)))
            except UnicodeDecodeError: pass
        try: got.append(clean(raw.decode("gb18030")))
        except UnicodeDecodeError: got.append(clean(raw.decode("gb18030", errors="replace")))  # 解得开的部分照扫
        def whole(name):
            try: return len(USUAL.sub("", clean(raw.decode(name)))) <= len(raw) / 20  # 整份读得通、读出来像中英文
            except UnicodeDecodeError: return False
        if not any(map(whole, ("utf-8", "gb18030", "utf-16-le", "utf-16-be"))): part = "有按 UTF-8、UTF-16、GB18030 哪种都整份读不通的字节，读出来的部分扫过了"
        if all(len(USUAL.sub("", x)) > len(x) / 10 for x in got): why = "不是中英文的文本，或者是 Office、压缩一类的文件"
    got += [y for x in got if (y := again(x))]
    return got, why or part or ("里面嵌了图，图没看" if any(map(EMBED.search, got)) else "")


def is_picture_bytes(raw):
    """按文件头认是不是图片，PICTURE 收的扩展名都认得；扩展名是图、内容不是图的不能放行，要当文字扫。
    BM、icns 开头的可能是一段字，heic、avif 跟视频一样是 ftyp 开头，所以文件头里写的长度、偏移和品牌也要对得上。"""
    n, head = len(raw), raw[:4]
    num = lambda at, size=4, order="little": int.from_bytes(raw[at:at + size], order)
    if raw.startswith(HEADS) or head == b"RIFF" and raw[8:12] == b"WEBP": return True
    if head[:2] == b"BM": return num(2) == n and num(14) in (12, 40, 52, 56, 64, 108, 124) and 14 + num(14) <= num(10) < n
    if head in (b"II*\0", b"MM\0*"):  # tif：第一张目录要整个落在文件里
        order = "little" if head[:1] == b"I" else "big"; at = num(4, 4, order); rows = num(at, 2, order); return at >= 8 and rows > 0 and at + 2 + 12 * rows <= n
    if head == b"\0\0\1\0":  # ico：每张图的大小和位置都要落在文件里
        end = 6 + 16 * num(4, 2); return end > 6 and all(num(i + 8) and end <= num(i + 12) <= n - num(i + 8) for i in range(6, end, 16))
    if head == b"icns": return num(4, 4, "big") == n and 8 <= num(12, 4, "big") <= n - 8
    if raw[4:8] == b"ftyp" and 16 <= (end := num(0, 4, "big")) <= n:  # heic、avif：只认静态图的品牌；动态照片里夹着的视频（moov、mpvd）登记的人看不见，不认
        return raw[8:12] in (b"heic", b"heix", b"avif", b"mif1") and not {b"heic", b"heix", b"avif"}.isdisjoint(raw[i:i + 4] for i in (8, *range(16, end, 4))) and not re.search(rb"moov|mpvd", raw)
    return False


def cleared_blobs():
    """读取本机看过的图片名单 data/private-cleared.json，只认 40 位 git blob 号，不认路径。"""
    try: data = json.loads(CLEARED.read_text())
    except FileNotFoundError: return set()
    except (OSError, ValueError): sys.exit(f"{CLEARED} 读不了（要写成 JSON 对象），停")
    if not isinstance(data, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in data.items()):
        sys.exit(f'{CLEARED} 要写成 {{"blob 号": "一句话"}}，停')
    return {k for k in data if re.fullmatch(r"[0-9a-f]{40}", k)}


def entry(name, size, get, check_cleared=False):
    """一份文件要扫的几段：(位置, 字)。不许打开的、太大的、读不了的都点名。get() 才去取内容。"""
    if LOCKED.search(name): yield name, None
    elif AUDIO_VIDEO.search(name): yield name, Unread(MEDIA)
    elif BINARY.search(name):
        if check_cleared and PICTURE.search(name) and size < BIG and (cleared := cleared_blobs()):
            raw = get(); sha = hashlib.sha1(b"blob %d\0" % len(raw) + raw).hexdigest()
            if sha in cleared:
                if is_picture_bytes(raw): return
                got, why = reads(raw); yield from ((name, x) for x in got)
                if why: yield name, Unread(why)
                return
        yield name, Unread(MEDIA)
    elif size >= BIG: yield name, Unread("太大")
    else:
        got, why = reads(get()); yield from ((name, x) for x in got)
        if why: yield name, Unread(why)


def job(item):
    return list(scan(*item, rules()))


def git(repo, *args, feed="", **env):
    r = subprocess.run(["git", "-C", str(repo), *args], input=feed.encode(), capture_output=True, env={**os.environ, "GIT_TERMINAL_PROMPT": "0", **env})
    if r.returncode: sys.exit(f"git {args[0]} 失败，没扫完：{r.stderr.decode(errors='replace').strip()[-300:]}")
    return r.stdout.decode(errors="replace")


def from_git(repo, base):
    start = git(repo, "rev-parse", "--verify", "--end-of-options", f"{base}^{{commit}}").strip()
    commits = git(repo, "rev-list", "--reverse", "HEAD", f"^{start}").split()
    own = tuple(f"?? {d}/" for d in (".claude", ".context", ".conductor", ".temp"))  # 工具自己放东西的地方和临时目录，里面没跟踪的不算
    status = git(repo, "--no-optional-locks", "-c", "core.fsmonitor=false", "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all")
    dirty = [x[3:] for x in status.split("\0") if x and not x.startswith(own)]
    if not commits: sys.exit("没有要推的提交，没扫" + (f"。还有没提交的改动：{'、'.join(dirty[:20])}" if dirty else ""))
    yield "分支名", git(repo, "branch", "--show-current")
    yield from ((n, Unread("改动还没提交")) for n in dirty)
    tree_out = git(repo, "ls-tree", "-r", "-z", start)
    known_blobs = frozenset(
        meta.split()[2]
        for row in tree_out.split("\0")
        if row and (meta := row.split("\t", 1)[0]).split()[1] == "blob"
    )
    yield from pushed(repo, commits, known_blobs=known_blobs)


def pushed(repo, commits, others=False, known_blobs=frozenset()):
    """这些提交各自新增的行、文件名、提交说明和提交人，先旧后新。同一个提交里只是挪了地方的行不算新增。
    others：里面有别人推进来的（查已经公开的仓库），PDF 不交给解析程序，图片在本机名单里也照样点名。
    音视频一律不放行；图片只按内容哈希认本机 private-cleared.json 或 known_blobs（远端基线已有），任一笔没看过都拦。"""
    pushed.remote = pushed.cleared = 0
    if not commits: return
    log = lambda *a: git(repo, "log", "--no-walk=unsorted", "--stdin", "--root", "--no-show-signature", *a, feed="\n".join(commits))
    yield "提交说明", log("--format=%B")
    yield "提交人", "\n".join(sorted(set(log("--format=%an %ae%n%cn %ce").split("\n")) - {""}))
    # -c：合并时手改出来的也列；只从一边带过来的不列，那一边自己会看到
    rows, cells = {}, iter(log("--raw", "-c", "-z", "--no-abbrev", "--no-renames", "--format=%x01%H").split("\0"))
    for cell in cells:
        cell = cell.lstrip("\n")
        if cell[:1] == "\x01": mine = rows.setdefault(cell[1:], [])
        elif cell[:1] == ":":  # 几个父提交就有几个冒号；没有这个文件的和子模块的，内容留空
            part = cell.lstrip(":").split(); k = (len(part) - 1) // 2
            ids = ["" if mode in ("000000", "160000") else i for mode, i in zip(part[:k], part[k:])]
            mine.append((next(cells), ids[:-1], ids[-1]))
    names = sorted({name for mine in rows.values() for name, _, new in mine if new})
    yield "文件名", "\n".join(names)
    cleared = cleared_blobs()
    want_check = {new for mine in rows.values() for name, _, new in mine if new and not LOCKED.search(name) and not AUDIO_VIDEO.search(name) and PICTURE.search(name) and (new in cleared or new in known_blobs)}
    text_rows = {c: [r for r in mine if not LOCKED.search(r[0]) and not BINARY.search(r[0])] for c, mine in rows.items()}
    want = {i for mine in text_rows.values() for _, old, new in mine for i in (*old, new)} | want_check
    want.discard("")
    if want and "promisor" in git(repo, "config", "--list", "--name-only"):
        # 克隆时没带文件内容，要用的一次取齐；不取的话 git 会一个一个地要，又慢又容易断
        git(repo, "-c", "fetch.negotiationAlgorithm=noop", "fetch", "-q", "origin", "--no-tags", "--no-write-fetch-head", "--filter=blob:none", "--stdin", feed="\n".join(want))
    with subprocess.Popen(["git", "-C", str(repo), "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE) as p:
        @functools.lru_cache(256)
        def raw_of(i):
            if not i: return b""
            p.stdin.write(f"{i}\n".encode()); p.stdin.flush(); head = p.stdout.readline().split()
            if len(head) != 3: sys.exit(f"取不到 {i}，没扫完")
            size = int(head[2])
            if size >= BIG:
                for left in range(size + 1, 0, -BIG): p.stdout.read(min(left, BIG))  # 读掉才轮得到下一个
                return None
            return p.stdout.read(size + 1)[:-1]

        @functools.lru_cache(256)
        def lines(i):
            """几种读法，每种一行一行的；没读全的再带上原因。"""
            if not i: return [], ""
            raw = raw_of(i)
            if raw is None: return [], "太大"
            if others and raw[:5] == b"%PDF-": return [], "PDF，这种查法不打开"
            got, why = reads(raw); return [x.split("\n") for x in got], why

        reported, remote_pics, cleared_pics, fake_pics = set(), set(), set(), {}
        for commit, mine in rows.items():
            for name, old, new in mine:
                if not new: continue
                if LOCKED.search(name):
                    if name not in reported: reported.add(name); yield name, None
                elif AUDIO_VIDEO.search(name):
                    if name not in reported: reported.add(name); yield name, Unread(MEDIA)
                elif PICTURE.search(name):
                    if new in cleared or new in known_blobs:
                        raw = raw_of(new)
                        if raw is not None and is_picture_bytes(raw):
                            if new in known_blobs: remote_pics.add((name, new))
                            elif not others: cleared_pics.add((name, new))
                            elif name not in reported: reported.add(name); yield name, Unread(MEDIA)
                        elif raw is None:
                            if (name, new) not in reported: reported.add((name, new)); yield name, Unread("太大")
                        else:
                            fake_pics.setdefault(commit, []).append((name, old, new))
                    else:
                        if name not in reported: reported.add(name); yield name, Unread(MEDIA)
                elif BINARY.search(name):
                    if name not in reported: reported.add(name); yield name, Unread(MEDIA)
        pushed.remote, pushed.cleared = len(remote_pics), len(cleared_pics)
        for commit, extra in fake_pics.items():
            text_rows.setdefault(commit, []).extend(extra)
        text_rows = {c: mine for c, mine in text_rows.items() if any(new for _, _, new in mine)}

        seen = {}
        for commit, mine in text_rows.items():
            was = {x for _, old, _ in mine for i in old for one in lines(i)[0] for x in one}
            for name, _, new in mine:
                had, where, (got, why) = seen.setdefault(name, set()), At(f"{name}@{commit[:9]}"), lines(new)
                where.blob = new
                left = [["" if x in was or x in had else x for x in one] for one in got]; had.update(*left)
                yield from ((where, "\n".join(one)) for one in left if any(one))
                if new and why: yield where, Unread(why)


pushed.remote = pushed.cleared = 0


def shut(url):
    """停用的仓库取不到内容，跳过。"""
    try: urllib.request.urlopen(f"{url}/info/refs?service=git-upload-pack", timeout=20).close()
    except urllib.error.HTTPError as e: return b" is disabled" in e.read(500)
    except OSError: pass
    return False


def tips(url):
    """外人拉得到的每个起点：分支、tag、每个 PR 的头。PR 关了、分支删了，在 GitHub 上照样拉得到。停用的仓库回 None。"""
    for wait in (2, 5, 0):  # GitHub 偶尔断一下；不重试的话，一个仓库读不到，整周就白查
        try: r = subprocess.run(["git", "-c", "credential.helper=", "ls-remote", "--refs", url, "refs/heads/*", "refs/tags/*", "refs/pull/*/head"], capture_output=True, text=True, timeout=20, env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
        except subprocess.TimeoutExpired: why = "20 秒没回话"
        else:
            if r.returncode == 0: return dict(reversed(x.split("\t")) for x in r.stdout.splitlines())
            why = r.stderr.strip()[-200:]
        if shut(url): return None
        time.sleep(wait)
    sys.exit(f"试了三次都读不到：{why}")


def public_repos(owner):
    """名字 →（地址，是不是 fork）。只列公开的；fork 也算，往里推过的东西一样公开。"""
    r = subprocess.run(["gh", "api", "--paginate", f"users/{owner}/repos?type=owner&sort=pushed&per_page=100", "--jq", ".[] | select(.private | not) | [.name, .clone_url, .fork] | tojson"], capture_output=True, text=True, timeout=60)
    got = {n: (url, fork) for n, url, fork in map(json.loads, r.stdout.splitlines())}
    if r.returncode or not got: sys.exit(f"{owner} 名下一个公开仓库都没列出来，没扫：{r.stderr.strip()[-200:]}")  # 空名单往下走，会报成「没有命中」
    return got


def ahead(owner, name, tip):
    """fork 的这个起点比上游主分支多出来的提交。比不出来（上游没了，或者没有共同的历史）回 None。"""
    gh = lambda *a: subprocess.run(["gh", "api", *a], capture_output=True, text=True, timeout=60)
    up = gh(f"repos/{owner}/{name}", "--jq", ".parent.owner.login").stdout.strip()
    r = gh("--paginate", f"repos/{owner}/{name}/compare/{up}:HEAD...{tip}?per_page=100", "--jq", '"n\\(.total_commits)", .commits[].sha')
    rows = r.stdout.split(); shas = [x for x in rows if x[0] != "n"]
    return shas if up and r.returncode == 0 and rows and rows[0] == f"n{len(shas)}" else None  # 没取全就当比不出来，从头看


def here(repo, ids):
    """这里有的那几个提交；tag 换成它指着的提交。"""
    got = git(repo, "cat-file", "--batch-check=%(objecttype) %(objectname)", feed="".join(f"{i}^{{commit}}\n" for i in ids), GIT_NO_LAZY_FETCH="1")
    return [x.split()[1] for x in got.splitlines() if x.startswith("commit ")]


def fresh(owner, name, url, fork, now, old):
    """一个仓库里没看过的：新的分支和 tag 名、tag 说明、新的提交。"""
    was = set(old.values()); new = {r: c for r, c in now.items() if c not in was}
    out, only = [("分支和 tag 的名字", "\n".join(r.split("/", 2)[2] for r in now if r not in old and not r.startswith("refs/pull/")))], None
    if not new: return out
    if fork and None not in (more := [ahead(owner, name, c) for c in new.values()]):  # 只看比上游多出来的
        only = {c for x in more for c in x}
        if not only: return out
    with tempfile.TemporaryDirectory(prefix="public-check-") as d:
        git(d, "init", "-q", "--bare"); git(d, "remote", "add", "origin", url)
        git(d, "fetch", "-q", "--no-tags", "--filter=blob:none", *([f"--depth={len(only) + 1}"] if only else []), "--stdin", "origin", feed="\n".join(f"+{r}:{r}" for r in now if r in new or not only and r.startswith("refs/heads/")))
        out.append(("tag 说明", git(d, "for-each-ref", "--format=%(if:equals=tag)%(objecttype)%(then)%(refname:short) %(taggername) %(taggeremail) %(contents)%(end)", "refs/tags")))
        commits = git(d, "rev-list", "--reverse", "--stdin", feed="\n".join([*here(d, new.values()), *(f"^{c}" for c in here(d, was))])).split()
        return out + list(pushed(d, [c for c in commits if only is None or c in only], others=True))


def control():
    """先造一个小仓库试一遍：两把现编的 key 藏在 PR 里，加了又删。认不出就停，免得把「看不见」说成「没有命中」。"""
    fake = lambda n: "".join(random.choices(string.ascii_letters, k=n // 2) + random.choices(string.digits, k=n - n // 2))
    with tempfile.TemporaryDirectory(prefix="public-check-") as d:
        g = lambda *a: git(d, "-c", "user.name=x", "-c", "user.email=x@example.com", *a); g("init", "-q", "-b", "main"); g("commit", "-q", "--allow-empty", "-m", "x"); g("checkout", "-q", "-b", "pr")
        for k in ("allowFilter", "allowAnySHA1InWant"): g("config", f"uploadpack.{k}", "true")
        for body in (f"ghp_{fake(36)}\nX_API_KEY={fake(32)}\n", "x\n"): (pathlib.Path(d) / "a.txt").write_text(body); g("add", "."); g("commit", "-q", "-m", "x")
        g("update-ref", "refs/pull/1/head", "HEAD"); g("checkout", "-q", "main"); g("branch", "-qD", "pr")
        if len([h for t in fresh("", "", f"file://{d}", False, tips(f"file://{d}"), {}) for h in scan(*t, secrets()) if h.startswith("a.txt@")]) != 2: sys.exit("拿来对照的 key 没认全，扫描不可信，没扫")


def keep(path, data):
    """整个换掉，中途停了不留半截。"""
    path.parent.mkdir(parents=True, exist_ok=True); tmp = path.with_suffix(".tmp"); tmp.write_text(json.dumps(data, indent=1)); os.replace(tmp, path)


def recent(owner, whole=False):
    """要扫的几段，不分仓库连着给。"""
    for _, rows, _ in by_repo(owner, whole): yield from rows


def by_repo(owner, whole=False, again=False):
    """一个仓库给一次：(仓库名, 要扫的几段, 现在的分支和 tag)，看到了什么记在 recent 的属性上。上次见过的只看新提交；没见过的仓库从头看，它对外人就是新的。第一次跑只记下现在的位置。
    whole 是整段历史，扫到哪另记一份（recent.done），again 不认记过的，规则换过（recent.rules）的记录也不认；owner 可以写成 账号/仓库。哪个仓库没看成就点名，它的位置不往前挪，下次接着看，不耽误别的。"""
    owner, _, only = owner.partition("/"); repos, bad = public_repos(owner), {}
    if only: repos = {n: r for n, r in repos.items() if n == only} or sys.exit(f"{owner} 名下没有公开的 {only}，没扫")
    if whole: control()
    old = {} if whole else json.loads(SEEN.read_text()) if SEEN.exists() else None
    if whole:
        done = json.loads(HISTORY.read_text()) if HISTORY.exists() else {}
        mine = lambda k: k == f"{owner}/{only}" if only else k.startswith(f"{owner}/")
        if again: done = {k: v for k, v in done.items() if not mine(k)}; keep(HISTORY, done)
        recent.rules = rulebook()  # 扫之前记下：中途改了规则，下次照样从头扫
        stale = {k for k, v in done.items() if v.get("rules") != recent.rules}
        if n := sum(map(mine, stale)): print(f"扫描规则换过了（词表、自配写法、项目清单、放行名单或这份脚本），扫过的 {n} 个仓库从头扫")
        done = {k: v for k, v in done.items() if k not in stale}
        old, recent.done = {k.split("/", 1)[1]: v["tips"] for k, v in done.items() if k.startswith(f"{owner}/")}, done
    was = old or {}
    recent.first = old is None
    def each(f, names, ahead=None):
        def one(n):
            try: return f(n)
            except (SystemExit, Exception) as e: bad[n] = str(e)
        return zip(names, ex.map(one, names, buffersize=ahead))
    with cf.ThreadPoolExecutor(8) as ex:
        now = dict(each(lambda n: tips(repos[n][0]), list(repos))); repos = {n: r for n, r in repos.items() if n in bad or now[n] is not None}  # 停用的跳过，不点名
        recent.repos, recent.bad = list(repos), bad
        todo = [] if old is None else [n for n in repos if n not in bad and now[n] != was.get(n)]
        recent.skipped = [n for n in repos if n not in bad and n not in todo]
        for n, got in each(lambda n: fresh(owner, n, *repos[n], now[n], was.get(n) or {}), todo, 2 if whole else None):  # 整段历史很占内存，一次只提前取两个
            yield n, [(f"{n}/{where}", text) for where, text in got or []], now[n]
    print(f"公开仓库 {len(repos)} 个，" + (f"第一次跑，只记下现在的位置。以前的提交没看，先跑一次 --history {owner}" if old is None else f"这次扫了 {len(todo)} 个" + (f"，{len(recent.skipped)} 个上次扫完后没有新推送" if recent.skipped else "") if whole else f"有新推送的 {len(todo)} 个：{'、'.join(todo) or '无'}") + "".join(f"\n没看成 {n}：{why}" for n, why in bad.items()))
    recent.now, recent.bad = {n: was.get(n) if n in bad else now[n] for n in repos if n not in bad or n in was}, bad


def talk(owner):
    """recent() 跑完接着看：上次以后改过的 Issue、PR 的标题和正文，还有两种留言。第一次看近 8 天。按仓库记看到什么时候，没看成的下次接着看。"""
    owner, old = owner.partition("/")[0], json.loads(TALK.read_text()) if TALK.exists() else {}
    stamp = lambda back: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - back))
    now, first, bad, n = stamp(600), stamp(8 * 86400), {}, 0
    def one(name):
        rows = []
        try:
            for path, fields in (("issues?state=all&", ".html_url, .title, .body"), ("issues/comments?", ".html_url, .body"), ("pulls/comments?", ".html_url, .body")):
                r = subprocess.run(["gh", "api", "--paginate", f"repos/{owner}/{name}/{path}since={old.get(name, first)}&per_page=100", "--jq", f".[] | [{fields}] | tojson"], capture_output=True, text=True, timeout=60)
                if r.returncode: raise OSError(r.stderr.strip()[-200:])
                rows += [json.loads(x) for x in r.stdout.split("\n") if x]
        except (OSError, ValueError, subprocess.TimeoutExpired) as e: bad[name] = str(e); return []
        return rows
    with cf.ThreadPoolExecutor(8) as ex:
        for rows in ex.map(one, recent.repos):
            for url, *text in rows:
                n += 1; yield url, "\n".join(filter(None, text)).replace("\r\n", "\n")  # 网页上写的多是 \r\n
    talk.now = old | {name: now for name in recent.repos if name not in bad}
    recent.bad.update({f"{name} 的 Issue 和留言": why for name, why in bad.items()})
    print(f"改过的 Issue、PR 和留言 {n} 条" + "".join(f"\n没看成 {name} 的 Issue 和留言：{why}" for name, why in bad.items()))


def published(repo):
    """同一份内容在几个分支上都有的，只扫一次。文件名和分支名也扫。"""
    blobs, names = {}, set()
    refs = git(repo, "for-each-ref", "--format=%(refname)", "refs/remotes/origin").split()
    if not refs:
        print("没有 origin 的引用，扫的是本机分支，不代表已经公开的内容"); refs = git(repo, "for-each-ref", "--format=%(refname)", "refs/heads").split()
    for ref in refs:
        for row in filter(None, git(repo, "ls-tree", "-r", "-z", "-l", ref).split("\0")):
            meta, name = row.split("\t", 1); _, kind, blob, size = meta.split(); names.add(name)
            if kind == "blob": blobs.setdefault(blob, (name, int(size)))
    if refs: yield "分支名", "\n".join(re.sub(r"^refs/(remotes/origin|heads)/", "", x) for x in refs)
    if names: yield "文件名", "\n".join(sorted(names))
    p = subprocess.Popen(["git", "-C", repo, "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    want = [b for b, (n, size) in blobs.items() if size < BIG and not LOCKED.search(n) and not BINARY.search(n)]
    threading.Thread(target=lambda: (p.stdin.write("\n".join(want + [""]).encode()), p.stdin.close()), daemon=True).start()
    def get(size): p.stdout.readline(); return p.stdout.read(size + 1)[:-1]
    for name, size in blobs.values(): yield from entry(name, size, lambda: get(size))


def files(paths):
    one = lambda f: entry(str(f), f.stat().st_size, f.read_bytes, check_cleared=True) if f.is_file() else [(str(f), Unread("链接指到的不是文件"))]
    seen = []  # 文件名也要扫，从给的那一层往下算，外面的路径不会跟着公开
    for p in map(pathlib.Path, paths):
        if not p.exists():
            raise SystemExit(f"没有这个路径：{p}")
        if not p.is_dir(): seen.append(p.name); yield from one(p); continue
        for d, subs, names in p.walk():
            yield from ((f"{d / x}/", Unread("依赖、缓存或 git 的目录")) for x in sorted(SKIP & set(subs)))
            subs[:] = sorted(set(subs) - SKIP)
            for n in sorted(names): seen.append((d / n).relative_to(p.parent).as_posix()); yield from one(d / n)
    if seen: yield "文件名", "\n".join(seen)


def sift(todo):
    """(几份, 命中)。一千份一批，整段历史也不用一次装进内存；一批多的分四份同时扫，整个仓库几亿个字，一分多钟变二十秒。"""
    n, hits = 0, {}
    with cf.ProcessPoolExecutor(4) as ex:
        for part in itertools.batched(todo, 1000):
            n += len(part); hits |= dict.fromkeys(h for got in (ex.map(job, part, chunksize=25) if len(part) > 300 else map(job, part)) for h in got)
    return n, [h for h in hits if UNREAD not in h], [h for h in hits if UNREAD in h]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("paths", nargs="*"); p.add_argument("--git", metavar="仓库"); p.add_argument("--base"); p.add_argument("--published", metavar="仓库"); p.add_argument("--recent", metavar="GitHub 账号"); p.add_argument("--history", metavar="账号[/仓库]"); p.add_argument("--all", action="store_true", help="全部列出，不只前 60 处"); p.add_argument("--again", action="store_true", help="--history 不接着上次，从头扫")
    a = p.parse_args(); out = a.published or a.recent or a.history  # 已经公开的
    if sum(map(bool, (a.git, a.paths, a.published, a.recent, a.history))) != 1 or bool(a.git) != bool(a.base):
        p.error("五选一：给路径；给 --git 和 --base；给 --published；给 --recent；给 --history")
    rules()
    def online():  # 名下公开仓库：提交，接着看 Issue 和留言
        return itertools.chain(recent(a.recent), talk(a.recent))
    def show(rows, top):
        if rows: print("\n".join(rows[:top]) + (f"\n……还有 {len(rows) - top} 处，加 --all 全部列出" if len(rows) > top else ""))
    def report(n, hits, left):
        every = a.all or a.recent or a.history  # 巡查和整段历史打印完就往前记，截断了后面的就永远看不到
        show(hits, len(hits) if every else 60)
        if not hits: print(f"扫了 {n - len(left)} 份，没有命中")
        if pushed.remote: print(f"远端已有的图片 {pushed.remote} 份，只报个数")
        if pushed.cleared: print(f"看过名单里的图片 {pushed.cleared} 份，放行")
        if left:
            pics = sum(MEDIA in h for h in left) if out and not a.all else 0  # 已经公开的仓库里图片成百上千，只报个数
            print(f"有 {len(left)} 份没扫" + (f"，其中{MEDIA} {pics} 份" if pics else "") + "：" * (len(left) > pics)); show([h for h in left if not pics or MEDIA not in h], len(left) if every else 60)
    if a.history:  # 一个仓库扫完就打、就记
        owner, found, earlier = a.history.partition("/")[0], 0, {}  # earlier：这次重扫的仓库以前记了几处命中
        for name, rows, tips_ in by_repo(a.history, True, a.again):
            if name in recent.bad: continue
            n, hits, left = sift(rows); found += len(hits)
            late, old = [], signal.signal(signal.SIGINT, lambda *_: late.append(1))  # 打到记完之间按 Ctrl-C，记完再停
            print(f"== {name}"); report(n, hits, left); sys.stdout.flush()
            earlier[name] = recent.done.get(f"{owner}/{name}", {}).get("hits", 0)
            recent.done[f"{owner}/{name}"] = {"tips": tips_, "hits": earlier[name] + len(hits), "rules": recent.rules}; keep(HISTORY, recent.done)
            signal.signal(signal.SIGINT, old)
            if late: raise KeyboardInterrupt
        if before := [f"{n}（{k} 处）" for n in recent.repos if (k := earlier.get(n, recent.done.get(f"{owner}/{n}", {}).get("hits", 0)))]:
            print(f"以前有命中的：{'、'.join(before)}，那些提交这次没有重看。要再看加 --again")
        sys.exit(1 if found or before or recent.bad else 0)
    pushed.remote = pushed.cleared = 0
    n, hits, left = sift(from_git(a.git, a.base) if a.git else published(a.published) if a.published else online() if a.recent else files(a.paths))
    if not n and not a.recent: sys.exit("一份能看的都没有，没扫")
    report(n, hits, left)
    if a.recent:  # 结果打出来了才往前挪，中途断了下次重看
        SEEN.parent.mkdir(parents=True, exist_ok=True); SEEN.write_text(json.dumps(recent.now, indent=1)); TALK.write_text(json.dumps(talk.now, indent=1))
    sys.exit(1 if hits or (left and not out) or a.recent and (recent.bad or recent.first) else 0)
