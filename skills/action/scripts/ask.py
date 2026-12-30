"""请主人拍板：替代直接敲 orca bot item set <n> --status needs-you。参数跟原命令一样写，多一个可重复的 --basis。

  ask.py 94 --comment '…' --ask '…？' --option '…' --basis '<话里的一段> | <命令、文件加行号，或链接>' [--basis …]

评论、问题、选项里带数字的、说死的（全部、没漏、清零）、替主人判断的（先合、不影响、会失败），每句都要有依据，缺的列出来，不发。
日期、时间、版本号和 #42 这类编号不算数字。第一个参数是事项号。发出去的连依据记进 data/loops/asks.jsonl。
"""
import datetime as dt, os, pathlib, re, subprocess, sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import loop

ORCA = os.environ.get("ORCA_CLI_COMMAND") or "orca"
SAID = ("--comment", "--ask", "--option")  # 主人看得到的字。各有一个 -file 写法，读文件或标准输入（-）
UNIT = r"(?!\s*(?:[条个次处份件轮天分秒倍篇页人行题组项种步%％]|小时|美元|元|[KMG]?B\b|万|千|百))"
EDGE = r"(?<![A-Za-z0-9_.~@/-])"  # 从词头认起
# 这些里面的数字不是在报数。抹掉的只能是名字本身：中文前后常常不空格，所以都写成 A-Za-z0-9 这样的，\w 连中文也算
NAMES = re.compile(rf"""(?x)
    https?://[A-Za-z0-9._~:/?\#\[\]@!$&*+=%-]+ | @"/[^"\n]*" | "(?:~|\.{{1,2}})?/[\ !\#-~]*"  # 网址；引号里的路径，附件的名字可以是中文
    | {EDGE}[A-Za-z0-9_.~@/-]*\.[A-Za-z][A-Za-z0-9]*:\d++(?:-\d++)?+{UNIT}  # 文件:行号
    | {EDGE}(?!\d[\d.]*[A-Za-z]{{0,4}}/[A-Za-z]{{0,6}}(?![A-Za-z0-9._/-])|\d++/\d++(?!/))(?=[A-Za-z0-9_.~@-]*/)(?=[A-Za-z0-9_./~@-]*[A-Za-z])[A-Za-z0-9_.~@/-]+  # 路径，5/min、3/3 不是
    | `(?!\d)[\ -_a-~]*[A-Za-z][\ -_a-~]*` | (?<![A-Za-z0-9])\d[A-Za-z0-9_-]*\.[a-z][a-z0-9]{{1,4}}(?![A-Za-z0-9])  # 代码；数字开头的文件名
    | (?<!\d)(?:19|20)\d\d(?:([-/.])\d{{1,2}}\1\d{{1,2}}(?!\d)|[-/](?:0[1-9]|1[0-2])(?!\d){UNIT}|\s*年) | (?<![\d.,])20[23]\d(?![\d.,]){UNIT}  # 年
    | (?<![\d.])(?:0[1-9]|1[0-2])-(?:0[1-9]|[12]\d|3[01])(?![\d-]){UNIT} | \d{{1,2}}\s*月(?:\s*\d{{1,2}}\s*[日号])? | \d{{1,2}}\s*[日号]  # 月日
    | (?<!\d)(?:[01]?\d|2[0-3])[:：][0-5]\d(?::[0-5]\d)?(?!\d) | \d{{1,2}}\s*点(?=\s*(?:\d|半|钟|前|后|整|到|左右|[，。、；）)]|$))  # 几点
    | \#\d+ | (?:(?<![A-Za-z])(?i:PR|Item|Issue)|事项)\s*\d++{UNIT} | 第\s*\d+(?:\s*[到、-]\s*\d+)*  # 编号
    | \d+(?:\.\d+){{2,}} | \d+\.x | (?<![A-Za-z])(?=[A-Za-z0-9_.-]*\d)(?![A-Za-z]{{2,}}0\.\d)[A-Za-z][A-Za-z0-9_.-]*+{UNIT} | (?<![A-Za-z])(?i:Opus|Sonnet|Haiku|Fable|Claude|GPT|GLM|Gemini|Ubuntu|macOS|Python|Node)\ \d++(?:\.\d++)*+{UNIT}  # 版本号，两段的只认这些名字
    | (?<![0-9A-Za-z])(?=[0-9a-f]*[a-f])(?=[0-9a-f]*\d)[0-9a-f]{{7,40}}(?![0-9A-Za-z]) | (?<![\d.,])\d{{10,}}+(?![.,]\d){UNIT}  # 提交号，CI 的运行号
    | ^[\s*\#>-]*\d+[.、)）](?!\d) | (?:^[\s*\#>-]*|(?<=[，,：:]))[（(]\d+[)）](?=\s*\w)  # 列表的序号""")
SURE = re.compile(r"\d|全部(?!通过」)|所有|没丢|没漏|一个不|从没|唯一|(?<!会)不会|(?<!额度)(?<!几点)(?<!不)清零|不剩|(?<!不)会失败|先合|不影响|没风险")


def apart(args):
    """参数分开：(照转的, 主人看得到的每段话, 依据, 从标准输入读来的)。"""
    passed, said, basis, fed, rest, status = [], [], [], None, iter(args), None
    for x in rest:
        name, eq, value = x.partition("="); kind = name.removesuffix("-file")
        if name != "--basis": passed.append(x)
        if kind not in (*SAID, "--basis", "--status"): continue
        if not eq:
            if (value := next(rest, None)) is None: raise SystemExit(f"{name} 后面没写内容。没有发。")
            if name != "--basis": passed.append(value)
        if name == "--basis": basis.append(value)
        elif name == "--status": status = value
        else:
            try:
                if name != kind and value == "-": fed = fed or sys.stdin.buffer.read(); value = fed.decode()
                elif name != kind: value = pathlib.Path(value).read_text()
            except (OSError, ValueError) as e: raise SystemExit(f"{name} 读不出来：{e}。没有发。")
            said.append((kind, value))
    if status not in (None, "needs-you"): raise SystemExit(f"这里只发请主人拍板的，--status {status} 直接用 orca。没有发。")
    return passed + ["--status", "needs-you"] * (status is None), said, basis, fed


def sentences(kind, text):
    """一段话切成句。选项的名字和说明各算一句。"""
    return [s for part in (text.split(" | ") if kind == "--option" else [text]) for x in re.split(r"(?<=[。！？!?；;])|\n", part) if (s := " ".join(x.split()))]


def claims(text):
    """这句里要有依据的那些字，没有就回空的。"""
    return SURE.findall(NAMES.sub(" ", text))


def quoted(quote, text):
    """text 里有没有这一段。「65 条」不算在「165 条」里；光引一两个字的不算，看不出说的是哪件事。"""
    edge = r"(?<![\d.,])" * quote[0].isdigit() + re.escape(quote) + r"(?!\d)" * quote[-1].isdigit()
    return bool(re.search(edge, text)) and (len(quote) > 3 or bool(claims(quote)))


def main(args):
    if not args or args[0] in ("-h", "--help"): print(__doc__); return 0
    if not re.fullmatch(r"[1-9][0-9]*", args[0]): raise SystemExit(f"第一个参数写事项号，像 ask.py 94 --comment …，给的是「{args[0]}」。没有发。")
    passed, said, basis, fed = apart(args)
    said = [s for kind, text in said for s in sentences(kind, text)]; proof, wrong = [], []
    for x in basis:
        quote, where = (" ".join(s.split()) for s in x.partition("|")[::2])
        if not quote or not re.search(r"[A-Za-z]{2}|/", where): wrong.append(f"写得不对：--basis '{x}'")
        elif not any(quoted(quote, s) for s in said): wrong.append(f"话里没有「{quote}」这一段，或者引得太短，依据对不上")
        else: proof.append((quote, where))
    if wrong := wrong + ["没依据：" + s for s in said if claims(s) and not any(quoted(q, s) for q, _ in proof)]:
        print("没有发。每句补一条 --basis '<这句里的一段> | <命令、文件加行号，或链接>'，拿不出依据的改掉那句：\n" + "\n".join("- " + x for x in wrong)); return 1
    try: code = subprocess.run([ORCA, "bot", "item", "set", *passed], input=fed).returncode
    except OSError as e: raise SystemExit(f"orca 没跑起来，没有发：{e}")
    if code: return code
    try:
        loop.ROOT.mkdir(parents=True, exist_ok=True)
        loop.append(loop.ROOT / "asks.jsonl", {"at": dt.datetime.now().isoformat(timespec="seconds"), "item": passed[0], "said": said, "basis": proof})
    except (SystemExit, OSError) as e: print(f"已经发出去了，别再发一遍。只是依据没记上账：{e}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
