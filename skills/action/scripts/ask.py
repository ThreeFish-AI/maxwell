"""请主人拍板：替代直接敲 orca bot item set <n> --status needs-you。参数跟原命令一样写，多一个可重复的 --basis。

  ask.py 94 --comment '…' --ask '…？' --option '…' --basis '<话里的一段> | <命令、文件加行号，或链接>' [--basis …]
  ask.py 94 --pr 57 --head <判过的提交> --comment '…' --ask 'PR #57 合吗？' …     问合不合的加这两个，放后台跑
  ask.py --green --pr 57 --head <判过的提交>     主人说合以后、合之前跑，放后台：等检查全绿，什么都不发

评论、问题、选项里带数字的、说死的（全部、没漏、清零）、替主人判断的（先合、不影响、会失败），每句都要有依据，缺的列出来，不发。
日期、时间、版本号和 #42 这类编号不算数字。第一个参数是事项号。发出去的连依据记进 data/loops/asks.jsonl。
带 --pr 的发之前看一眼：有红的、有冲突、头提交不是 --head 那个、合了关了的不发，为什么打在标准输出里，退出 1。检查还在跑的照发，不等。
连不上 GitHub、它还没算出来有没有冲突，都隔 20 秒再问，最多 2 分钟：还连不上的不发，还没算出来的照发，合之前 --green 会再拦。
--green 20 秒问一次，最多 30 分钟。全绿、没有冲突、头提交没变，退出 0；不然退出 1，说清为什么。
问题里写着 PR 号又问合不合的，没给 --pr 不发。--pr 只写号的算 maxwell 的，别的仓库写网址。
"""
import datetime as dt, os, pathlib, re, subprocess, sys, time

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

GATE = ("--pr", "--head")  # 自己留着用，不转给 orca
PR = re.compile(r"#?([0-9]+)|(https://github\.com/[\w.-]+/[\w.-]+/pull/([0-9]+))(?:[/?#]\S*)?")
NUMBER = re.compile(r"(?i)(?:(?<![a-z])PR\s*(?=\d++(?!\s*[个条件轮次天]))|(?<![&/])#|/pull/)(\d++)")  # 话里的 PR 号，「PR 3 个」不是
# 在问合不合。合适、结合这类词不是；「先不合」「合完」「合了以后」「合之前」问的是别的事，也不是
MERGE = re.compile(r"(?i)(?<![结符配综混融组联场适整契吻集聚复重巧贴凑别])(?<![先暂]不)合(?![适理计集作规格完]|同(?!时)|法(?!器)|并?成|(?:并|进去|进 ?\w{1,8}?)?了?\s*[以之]?[后前])|(?<![a-z])merge(?!d)")
GREEN, RUNNING = ("SUCCESS", "NEUTRAL", "SKIPPED"), ("PENDING", "EXPECTED")
HOPELESS = re.compile(r"Could not resolve to a|gh auth login|No such file or directory")  # 没这个 PR、没登录、没装 gh，再等也没用


def apart(args, fed=None):
    """参数分开：(照转的, 主人看得到的每段话, 依据, 从标准输入读来的, {--pr、--head 各写了什么})。"""
    passed, said, basis, gate, rest, status = [], [], [], {x: [] for x in GATE}, iter(args), None
    for x in rest:
        name, eq, value = x.partition("="); kind = name.removesuffix("-file")
        if name not in ("--basis", *GATE): passed.append(x)
        if kind not in (*SAID, "--basis", "--status") and name not in GATE: continue
        if not eq:
            if (value := next(rest, None)) is None: raise SystemExit(f"{name} 后面没写内容。没有发。")
            if name not in ("--basis", *GATE): passed.append(value)
        if name in GATE: gate[name].append(value)
        elif name == "--basis": basis.append(value)
        elif name == "--status": status = value
        else:
            try:
                if name != kind and value == "-": fed = fed or sys.stdin.buffer.read(); value = fed.decode()
                elif name != kind: value = pathlib.Path(value).read_text()
            except (OSError, ValueError) as e: raise SystemExit(f"{name} 读不出来：{e}。没有发。")
            said.append((kind, value))
    if status not in (None, "needs-you"): raise SystemExit(f"这里只发请主人拍板的，--status {status} 直接用 orca。没有发。")
    return passed + ["--status", "needs-you"] * (status is None), said, basis, fed, gate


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


def merging(said):
    """问合不合的那几个问题里写着的 PR 号。"""
    return [n for kind, text in said if kind == "--ask" and MERGE.search(text) for n in NUMBER.findall(text)]


def miswritten(pr, head, asked):
    """--pr、--head 哪里写得不对，没毛病回空的。"""
    if not pr and not head: return asked and f"问合不合要先看检查：加上 --pr {asked[0]} --head <判过的提交>，放后台跑，有红的、有冲突就不发。别的仓库的 --pr 写网址。"
    if len(pr) != 1 or len(head) != 1: return "--pr 和 --head 要一起写，各写一个，一次只问一个 PR。"
    if not (m := PR.fullmatch(pr[0])): return f"--pr 写 PR 的号或网址，给的是「{pr[0]}」。"
    if not re.fullmatch(r"(?i)[0-9a-f]{7,40}", head[0]): return f"--head 写判过的提交号，至少 7 位，给的是「{head[0]}」。"
    return asked and (m[1] or m[3]) not in asked and f"问的是 #{'、#'.join(asked)}，--pr 给的是 {pr[0]}，对不上。"


def span(s):
    m, s = divmod(int(s), 60); return f"{m} 分 {s} 秒" if m and s else f"{m} 分钟" if m else f"{s} 秒"


def look(p, head):
    """看一眼 PR 现在的样子：(不能发的原因, 还在等什么, 全绿的那几项)，只有一样有东西。"""
    word = lambda c: c.get("state") or c.get("status", "COMPLETED") == "COMPLETED" and c.get("conclusion") or "PENDING"  # 前一个是老式的状态；跑完了没写结论的当没完
    name = lambda c: c.get("name") or c.get("context") or "没写名字的那项"
    now, got = p["headRefOid"], p.get("statusCheckRollup") or []; left = [name(c) for c in got if word(c) in RUNNING]; running = "还在跑：" + "、".join(left)
    if p.get("state") in ("MERGED", "CLOSED"): return {"MERGED": "这个 PR 已经合了。", "CLOSED": "这个 PR 关了，没合。"}[p["state"]], "", ()
    if not now.startswith(head.lower()): return f"头提交变了，判过的是 {head}，现在是 {now}。", "", ()
    no = [f"「{name(c)}」没过（{word(c)}）：{c.get('detailsUrl') or c.get('targetUrl') or p.get('url', '') + '/checks'}" for c in got if word(c) not in GREEN + RUNNING] + ["跟基线有冲突。"] * (p.get("mergeable") == "CONFLICTING")
    if no: return "\n- ".join(["", *no, *[running] * bool(left)]), "", ()
    if left or not got: return "", running if left else "一项检查都还没有", ()
    return ("", "", sorted(map(name, got))) if p.get("mergeable") == "MERGEABLE" else ("", "检查全绿，GitHub 还没算出来有没有冲突", ())


def pace(limit):
    """(隔几秒问一次, 最多等几秒)，测试里用环境变量调短。"""
    return tuple(float(os.environ.get(k) or d) for k, d in (("ASK_EVERY", 20), ("ASK_LIMIT", limit)))


def address(pr):
    import patrol
    m = PR.fullmatch(pr); return m[2] or f"https://github.com/{patrol.SELF}/pull/{m[1]}"


def fetch(url):
    """PR 现在的样子。没连上的抛 patrol.Blind 或 ValueError。"""
    import patrol
    p = patrol.gh("pr", "view", url, "--json", "url,state,headRefOid,mergeable,statusCheckRollup")
    if not isinstance(p, dict) or not p.get("headRefOid"): raise ValueError("回来的不是一个 PR")
    return p


def glance(pr, head):
    """提问之前看一眼，不等检查跑完。能发回空的，不然回不能发的原因。没连上、没算出来有没有冲突的才再问。"""
    import patrol
    every, limit = pace(2 * 60); url = address(pr); began = time.monotonic(); told = ""; seen = False
    while True:
        left = limit - (time.monotonic() - began)
        try:
            p = fetch(url); seen = True; no, state, _ = look(p, head)
            if no: return no
            if (known := p.get("mergeable") == "MERGEABLE") or left <= 0:
                print(f"{url} 没有红的，{'没有冲突' if known else 'GitHub 还没算出来有没有冲突'}。{state or '检查全绿'}。主人说合以后，先跑 ask.py --green --pr {pr} --head {head}，退出 0 再合。"); return ""
            now = "GitHub 还没算出来有没有冲突"
        except (patrol.Blind, ValueError) as e:
            if not seen and HOPELESS.search(str(e)): return str(e)
            now = f"没连上 GitHub：{e}"
            if left <= 0: return f"等满 {span(limit)}了。{now}"
        if now != told: print(f"{now}。{span(every)}后再问，最多 {span(limit)}"); told = now
        time.sleep(min(every, left))


def wait(pr, head):
    """--green：等 PR 的检查跑完。能合回空的，不然回不能合的原因。
    连着两次看到同一批全绿才算：靠 needs 排在后面的检查，前面的跑完才建，那一下看着也是全绿（量过 33 次运行，31 次有）。"""
    import patrol
    every, limit = pace(30 * 60); url = address(pr); began = time.monotonic(); state = told = ""; before = ()
    print(f"等 {url} 的检查，{span(every)}问一次，最多 {span(limit)}。")
    while True:
        lost = ""
        try:
            no, state, green = look(fetch(url), head)
            if no: return no
            if green and green == before: print(f"{len(green)} 项检查全绿，没有冲突，等了 {span(time.monotonic() - began)}。"); return ""
            before = green; state = state or "检查全绿，再看一眼有没有刚冒出来的"
        except (patrol.Blind, ValueError) as e:
            if not state and HOPELESS.search(str(e)): return str(e)
            lost = f"没连上 GitHub：{e}"
        if (left := limit - (time.monotonic() - began)) <= 0: return f"等满 {span(limit)}了。" + "。".join(filter(None, (state, lost)))
        if (now := lost and lost + "。接着等" or state) != told: print(now); told = now
        time.sleep(min(every, left))


def settled(args):
    """--green 那条：全绿退出 0，什么都不发。"""
    args = [x for x in args if x != "--green"]; rest = [x for i, x in enumerate(args) if x.partition("=")[0] not in GATE and (not i or args[i - 1] not in GATE)]
    if rest: no = f"--green 只看检查，不带事项号和要发的话，多写了「{' '.join(rest)}」。"
    else:
        pr, head = apart(args)[4].values()
        no = miswritten(pr, head, []) if pr or head else "--green 要写上 --pr <号> --head <判过的提交>。"
        no = no or wait(pr[0], head[0])
    if no: print(f"先别合。{no}")
    return 1 if no else 0


def main(args):
    if not args or args[0] in ("-h", "--help"): print(__doc__); return 0
    if any(x.partition("=")[0] in (*GATE, "--green") for x in args): sys.stderr = sys.stdout; sys.stdout.reconfigure(line_buffering=True)  # 放后台跑的：话都进标准输出，来一句写一句
    if "--green" in args: return settled(args)
    if not re.fullmatch(r"[1-9][0-9]*", args[0]): raise SystemExit(f"第一个参数写事项号，像 ask.py 94 --comment …，给的是「{args[0]}」。没有发。")
    passed, texts, basis, fed, gate = apart(args); pr, head = gate.values()
    said = [s for kind, text in texts for s in sentences(kind, text)]; proof, wrong = [], []
    for x in basis:
        quote, where = (" ".join(s.split()) for s in x.partition("|")[::2])
        if not quote or not re.search(r"[A-Za-z]{2}|/", where): wrong.append(f"写得不对：--basis '{x}'")
        elif not any(quoted(quote, s) for s in said): wrong.append(f"话里没有「{quote}」这一段，或者引得太短，依据对不上")
        else: proof.append((quote, where))
    if wrong := wrong + ["没依据：" + s for s in said if claims(s) and not any(quoted(q, s) for q, _ in proof)]:
        print("没有发。每句补一条 --basis '<这句里的一段> | <命令、文件加行号，或链接>'，拿不出依据的改掉那句：\n" + "\n".join("- " + x for x in wrong))
    if no := miswritten(pr, head, merging(texts)): print("没有发。" + no)
    if wrong or no: return 1
    if pr:
        if no := glance(pr[0], head[0]): print(f"没有发。{no}"); return 1
        if apart(args, fed)[1] != texts: print("没有发。等的时候，要发的那几个文件改过了，重新跑一遍。"); return 1
    try: code = subprocess.run([ORCA, "bot", "item", "set", *passed], input=fed, stderr=subprocess.STDOUT if pr else None).returncode
    except OSError as e: raise SystemExit(f"orca 没跑起来，没有发：{e}")
    if pr: print(f"orca 没收，退出码 {code}，没有发。" if code else "发出去了。")
    if code: return code
    try:
        loop.ROOT.mkdir(parents=True, exist_ok=True)
        loop.append(loop.ROOT / "asks.jsonl", {"at": dt.datetime.now().isoformat(timespec="seconds"), "item": passed[0], "said": said, "basis": proof})
    except (SystemExit, OSError) as e: print(f"已经发出去了，别再发一遍。只是依据没记上账：{e}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
