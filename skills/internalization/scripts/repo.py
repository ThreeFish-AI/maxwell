"""把家目录同步到 GitHub 上的 ThreeFish-AI/maxwell。家目录是准的，仓库存历史和备份，本机没有第二份工作目录。

  repo.py look                这次会推哪些改动，新文件单独列出，扫一遍，不推
  repo.py push --why '一句话' [--new 文件或目录 …]
                              扫过没有命中才推：平时推到工作分支，仓库还空着才直接进 main；有新文件要用 --new 点到名，目录管它里面的全部
  repo.py pull [--look] [--mine 文件 …]
                              把合进 main 的改动写回家目录：只有远端改过的写回，只有家里改过的不动；两边都改过、改得不一样的，点到名的留家里的，没点全就一个都不写。
                              位置被别的东西占着的先挪开，点名跳不过。--look 只列会写什么、删什么
  repo.py saw 提交号 [--mine 文件 …]
                              没有要认的状态就什么都不记。认下 GitHub 现在的状态：PR 关了、分支没了、main 被倒回、别人往分支上推过；提交号用停下时打出来的那个。
                              分支上别人改过、家里又不一样的文件要逐个点名。main 上的改动它不收，只有 pull 收

推哪些：PUBLIC 里的除了排除的都推。三层有一层挡住就不推：
  1. 写死的目录和文件名（NEVER，外加 home.SKIP 的密钥类文件名和技能跑过留下的），软链；在售的书只带 ONLY 里那两样。
     data/brief/sandbox/（采集工具的原始数据）不推。.jsonl 是会话记录，不推；评测题（TESTSETS）和自己的账本（LEDGERS）除外。音视频一律不推，pull 也不删家里已有的。
  2. data/private-hold.json（只在本机）：{"路径": "为什么扣下"}，目录管它里面的全部。理由从不打印。文件不在就停，一个都不扣也要写 {}；名单里有家里找不到的路径也停。
     扣下过的内容记在 data/private-held.json：改名或复制出来、一字不差、main 上又没公开着的照样停。要放行：名单里拿掉，原文件留在原处
  3. .gitignore 忽略、又没推过没拿过的
data/、memory/、MEMORY.md 另过一道清点名单 LIST（每行「blob 号<Tab>路径」，清点的人做、主人认过）：要接上去的那个提交里还没有 MEMORY.md 就是第一次推，这三处只认名单里列的、blob 号对得上的；
名单外的、清点以后改过的，一律停下点名。第一次以后，这三处新增和改过的文件都要用 --new 点名，别处只有新文件要点名。
仓库里有、本机从没拿过的文件原样带着，不当成删了。推过、拿过的，本机删了或扣下了，下次推就从仓库最新版里去掉（历史提交里还在）。
语料库（corpus/）只带 APPROVED 里列的目录：收录完先问主人能不能公开，点头了才写进去。没列的不推、不挡别的文件，look 和 push 点名；仓库里已有的原样留着。
列了的里面，超过 LONG 页或 WORDY 字的还要在 ONLY（出版社在卖的书）或 WHOLE（主人点头放全文）里，两边都没有就停。

扫描：上次推上去的提交里原样的文件不再扫；扫描规则、词表、在售书的原文、放行名单或这份脚本一变就全部重扫。命中的照旧拦下。跟 main 上公开着的一字不差的文件里的命中收不回，只逐行打出来，不挡推送。
看不了的（图、PDF 里的图、5 MB 以上等）点名拦下，只有三种放行：语料库里按文件头认得出的图片，和抽出了字、没有附件、链接以外的批注、表单和追加保存旧版本的 PDF
（用 PDFKit 和 poppler 查，查不成算没过；书签和链接批注里的字照扫）；main 上已经公开着的原样文件；data/private-cleared.json 里记了的（{"blob 号": "是什么"}，内容一变 blob 号就变，得重看；音视频登记也不放行）。
这份放行名单只有主人看过、点过头才能往里加。放行的只是看不了的部分，抽得出字的照扫；扩展名是图、内容不是图的当文字扫。
在售的书另加一道：本机有它们的 source.txt、doc.md 时，要推的文本跟书里连着 WINDOW 个字（只数字母、数字和汉字）以上一样的有 TIMES 处就停，一段抄得越长算的处数越多。两份 summary.md 除外。
看过没问题的命中记在 data/public-ok.txt：只有主人看过、点过头的行才能记进去。照抄打出来的整行，只认「自己配的写法」，文件一变就对不上了，放行时一行一行打出来。
自己配的写法逐处报，一行一处：放行行里写明哪种读法、本行第几处、第几列。
推之前把要推的树导出到空目录、HOME 换成临时的，照 README「收录的原文」一节的命令跑一遍，跑不通不推。

接在哪：上次推的分支还没合就接着它（它得还指着上次推的提交或在它后面，没有已关已合的 PR），不然接开着的同步 PR 或 main。
push 之前 main 必须就是拿回家过的那个，不是就停下让先 pull。拿回家过的 main 只有 pull 能往前挪，而且只挪到逐个文件核对过的提交（main 被倒回时 saw 让它退到分叉点）。
分支上别人改没改，从我们最后看过的提交（上次推的、saw 认过的、push 时跟家里一样没有要推的）比到分支现在的头：改过、删掉、撤回的都算，家里不一样就停。
“看过”只认记下它的那条分支。没看过的分支：接着看过的提交开的从那个提交比起，不然从它跟 main 分叉的地方比；它自己的提交碰过的文件，改回原样也算。
pull 跟 git 找合并基一样定基线：家里最后认过的提交里进了 main 的那一截（见 baseline()）。扣下、没点头期间别人改过的文件记成这一版没拿过，家里不一样就先 pull。
远端被倒回、分支没了、PR 关掉没合，停下来让主人看，看过用 saw 认。push、pull、saw 同一时间只跑一个。
"""
import argparse, atexit, collections, contextlib, datetime as dt, fcntl, functools, hashlib, json, os, pathlib, re, subprocess, sys, tempfile, types, unicodedata

HERE = pathlib.Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2] / "influence/scripts")]
sys.dont_write_bytecode = True
import home, public_check
from stat import S_ISREG  # stat 这个名字让下面按改动数报数的那一个函数占了

NAME = "ThreeFish-AI/maxwell"
URL = f"https://github.com/{NAME}.git"
PUBLIC = [".gitignore", "LICENSE", "README.md", "SOUL.md", "MEMORY.md", "skills", ".claude/agents", "corpus", "data", "memory", "docs", "apps", "tests"]
NEEDED = [".gitignore", "LICENSE", "README.md", "SOUL.md", "MEMORY.md", "skills", ".claude/agents", "corpus", "data/brand/icon-7c.svg"]  # 少一样就停
NEVER = re.compile(r"""(?ix)
      ^data/ (private- | public-ok\.txt$ | settings-must\.json$)
    | ^data/ (evals/cases | index | repos | tooling | videos/(finished|takes) | brief/sandbox | archive/(plan|snapshots)) (/|$)
    | ^memory/journal (/|$)                                                                 # Orca 自动写的
    | ^data/ledger/patrol[^/]*\.json$                                                       # 运行状态，经常改
    | ^data/drafts/maxwell/data-releasable\.tsv$                                             # 清点名单自己
    | ^data/archive/backup-
    | \. (zip|tar|tgz|gz|bz2|tbz2?|xz|txz|zst|lz4|lzma|7z|rar|jar|whl|dmg|iso|jsonl) (/|$)    # 压缩包和会话原始记录（jsonl）
    | \. (mp[34]|m4[av]|wav|webm|mov|avi|mkv|flac|ogg|oga|opus|aac|wma|wmv|aiff?) $            # 音视频不进仓库
    | ^ (?! docs/ | skills/arsenal/[^/]+/docs/) (.*/)? \.agents (/|$)                     # docs/ 下的 .agents/ 是仓库自己的文档目录，放行；法器各有一份，也放行
    | (^|/) (\.claude/settings[^/]*\.json | \.git | AGENTS\.md | CLAUDE\.md | bot\.json | __pycache__ | \.DS_Store | node_modules | \.next | \.venv) (/|$)
""")
TESTSETS = {"skills/_evals/queries.jsonl", "skills/_evals/questions.jsonl", "skills/_evals/triggers.jsonl"}  # 手写的评测题，不是会话记录
LEDGERS = re.compile(r"data/(ledger/parts/[^/]+|loops/fences|loops/[^/]+/ledger)\.jsonl")  # 自己记的账本，也不是会话记录；别的 jsonl 照旧挡
ONLY = {"corpus/langchao-zhidian-4e": ("meta.json", "summary.md"), "corpus/agentic-design-patterns": ("meta.json", "summary.md")}  # 出版社在卖的书：目录里只许出现这几样
SOURCES, SUMMARIES = ("source.txt", "doc.md"), {f"{d}/summary.md" for d in ONLY}  # 书的原文（只在本机）和我们自己写的摘要
APPROVED = "skills/internalization/public-corpus.txt"  # 主人点过头能公开的语料目录，跟着脚本进仓库
WINDOW, TIMES = 40, 3
HOLD, CLEARED = "data/private-hold.json", "data/private-cleared.json"  # 都只在本机
PICTURE = re.compile(r"(?i)\.(?:png|jpe?g|gif|webp)$")
HEADS = (b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff", b"GIF87a", b"GIF89a")  # 图的文件头；WEBP 另认
LONG, WORDY, WHOLE = 200, 400_000, {"corpus/understanding-ai-agent-li-bojie"}  # 页数线、字数线；超过了、看过可以放全文的
PDFKIT = "ObjC.import('Quartz'); function run() { var d = $.PDFDocument.alloc.initWithData($.NSFileHandle.fileHandleWithStandardInput.readDataToEndOfFile); if (d.isNil() || d.isEncrypted) return ''; var kinds = {}, words = []; function walk(o) { for (var i = 0; i < o.numberOfChildren; i++) { var c = o.childAtIndex(i); words.push(ObjC.unwrap(c.label)); walk(c); } } if (!d.outlineRoot.isNil()) walk(d.outlineRoot); for (var i = 0; i < d.pageCount; i++) { var a = d.pageAtIndex(i).annotations; for (var j = 0; j < a.count; j++) { var x = a.objectAtIndex(j), t = ObjC.unwrap(x.type); if (t == 'Link') words.push(ObjC.unwrap(x.contents)); else kinds[t] = 1; } } return JSON.stringify([Object.keys(kinds).sort(), words.filter(Boolean)]); }"  # 回 [链接以外的批注种类, 书签标题和链接批注里的字]
OK, SCANNED = "data/public-ok.txt", "data/repos/maxwell.git/scanned"  # 看过没问题的命中；上次推上去的提交和扫它用的规则。都不进仓库
LIST = "data/drafts/maxwell/data-releasable.tsv"  # 清点名单，只在本机
NOTE = "data/repos/maxwell.git/sync.json"  # 推到哪个分支，上面关过的 PR 看过几个，哪些文件本机推过或拿过，拿到一半时正在写什么
HELD = "data/private-held.json"  # 扣下过的文件 [路径, blob 号]，改名、复制出去认得出。跟别的本机名单放一起，重建同步仓库丢不了
OLD_HELD = "data/repos/maxwell.git/held.json"  # 以前记在这里
REFS = ("last", "base", "head", "main", "seen")  # refs/sync/ 下：上次推或拿过的、拿回家过的 main、上次推的、见过的 main、主人认过的分支
ME = {f"GIT_{who}_{k}": v for who in ("AUTHOR", "COMMITTER") for k, v in (("NAME", "ThreeFish-AI"), ("EMAIL", "24806149+ThreeFish-AI@users.noreply.github.com"))}
OKABLE = re.compile(rf":\d+  {public_check.QUIET}  （[^（）]*）  blob [0-9a-f]+$")  # 能放行的行从行尾认：文件名里写什么都冒充不了；没带 blob 号的认不出是哪一版
STEADY = ("merge-base", "rev-list", "diff-tree")  # 只认仓库里对象号的命令：参数一样，问几回都是同一个答案
FULL = re.compile(r"[0-9a-f]{40}")  # 40 位的对象号
asked, cat, refs, SIZED = {}, None, None, {}  # 这次跑里问过 git 的（对象号 → 答案）、那一个 cat-file 进程、refs/sync/ 和 refs/remotes/ 现在指着哪、写进仓库的 blob 各有多大（blob 号 → 字节数）


def git(*args, ok=(0,), feed=None, raw=False, literal=True, **env):
    """工作目录就是家目录，但从不 checkout：这里只读家里的文件，写家里只有 pull 一处。只认对象号的那几样（STEADY）问过一回就记着：对象不会变，答案就不会变。"""
    key = (args, feed, raw, literal, tuple(sorted(env.items()))) if args[0] in STEADY and all(x.startswith("-") or FULL.fullmatch(x.lstrip("^")) for x in args[1:]) else None
    if key in asked: return asked[key]
    r = subprocess.run(["git", "--git-dir", str(home.HOME / "data/repos/maxwell.git"), "--work-tree", str(home.HOME), *(["--literal-pathspecs"] if literal else []), *args], input=feed, capture_output=True, env={**os.environ, "GIT_TERMINAL_PROMPT": "0", **ME, **env})
    if r.returncode not in ok: sys.exit(f"git {args[0]} 失败，停：" + "\n".join(shown(r.stderr.decode(errors="replace").strip().splitlines()))[-400:])  # 报错里会带文件名
    got = r.stdout if raw else r.stdout.decode(errors="replace").strip()
    if key is not None: asked[key] = got
    return got


def ask(*names):
    """问这次跑里那一个 git cat-file --batch 要几份对象，一回问完：回 [(种类, 内容, 对象号)]，没有的那份是 None。进程没了，或者它说没有（仓库重新打过包，它就认不出挪了地方的对象），都重起一个再问一回。一回至多问 100 份：写进去的一下子装不进管子的话，两头都等着对方，就卡死了。"""
    global cat
    if not names: return []
    if len(names) > 100: return [g for at in range(0, len(names), 100) for g in ask(*names[at:at + 100])]
    for _ in (0, 1):
        try:
            if cat is not None and cat.home != home.HOME: shut_cat()  # 换了家目录：那一个问的是别人家的仓库
            if cat is None: cat = subprocess.Popen(["git", "--git-dir", str(home.HOME / "data/repos/maxwell.git"), "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE); cat.home = home.HOME
            cat.stdin.write("".join(f"{n}\n" for n in names).encode(errors="surrogateescape")); cat.stdin.flush()
            got = [take(cat.stdout) for n in names]
            if None not in got: return got
        except (OSError, ValueError, IndexError): pass
        shut_cat()
    return [None] * len(names)


def take(out):
    """从 cat-file --batch 的输出里取一份：头一行「对象号 种类 大小」，跟着内容和一个换行。没有的那份回 None。"""
    head = out.readline().split()
    return None if len(head) != 3 else (head[1].decode(), out.read(int(head[2]) + 1)[:-1], head[0].decode())


def shut_cat():
    """关掉这次跑的 cat-file。"""
    global cat
    if cat is None: return
    for pipe in (cat.stdin, cat.stdout):
        with contextlib.suppress(OSError): pipe.close()  # 先关两头的管子再等它退，它要写也没人收，不会卡着
    cat.wait(); cat = None


atexit.register(shut_cat)  # 怎么退都不留一个 cat-file 在后头


def blob(sha):
    """按 blob 号（或「树:路径」）取内容，取不到就停。"""
    got = ask(sha)[0]
    if got is None: sys.exit(f"取不到 {sha}，停")
    return got[1]


def ref(name):
    """一个 ref 现在指着哪个对象，没有回空串。refs/sync/ 和 refs/remotes/ 下的一次读全（fetch()、save() 动过会跟着改），别的名字照样问 git。"""
    if not name.startswith(("refs/sync/", "refs/remotes/")): return git("rev-parse", "-q", "--verify", name, ok=(0, 1))
    if refs is None or not INSIDE: read_refs()  # 一条命令里 refs 不会自己变（fetch()、save() 动过会跟着改）；命令之外中间动没动过不知道，现读
    return refs.get(name, "")


def read_refs():
    """refs/sync/ 和 refs/remotes/ 下现在各指着哪：名字 → 对象号。"""
    global refs
    refs = dict(row.split() for row in git("for-each-ref", "--format=%(refname) %(objectname)", "refs/sync/", "refs/remotes/").splitlines())


def as_commit(sha):
    """sha 认得出是提交就回它的提交号（指着提交的 tag 回它指的那个），认不出回空串。"""
    if not sha: return ""
    if FULL.fullmatch(sha) and f"^{sha}" in asked: return asked[f"^{sha}"]
    got = ask(sha)[0]
    out = got[2] if got and got[0] == "commit" else "" if got and got[0] != "tag" else git("rev-parse", "-q", "--verify", f"{sha}^{{commit}}", ok=(0, 1))  # 问回来的是全号：给的是短号、分支名，也换成全号，跟 rev-parse 一样
    if FULL.fullmatch(sha): asked[f"^{sha}"] = out
    return out


def tree_of(rev):
    """rev 是提交就回它那棵树的树号，自己是树就回自己，跟 git rev-parse rev^{tree} 一样。"""
    got = ask(rev)[0]
    return got[1].split(b"\0", 1)[0].split()[1].decode() if got and got[0] == "commit" else got[2] if got and got[0] == "tree" else git("rev-parse", f"{rev}^{{tree}}")


def common(a, b):
    """a 和 b 的合并基，各不相干回空串。两边是同一个提交，合并基就是它自己，不用问。"""
    if a != b: return git("merge-base", a, b, ok=(0, 1))
    return as_commit(a) or git("merge-base", a, a, ok=(0, 1))  # 不是提交、认不出：照旧问 git，报错的话也照旧


def ancestor(a, b):
    """a 是不是 b 或 b 的祖先。认不出的提交算不是。"""
    a, b = as_commit(a), as_commit(b)
    return bool(a and b) and common(a, b) == a


@contextlib.contextmanager
def locked():
    """同步仓库和家目录同一时间只让一个进程动。锁放在仓库外面：第一次跑时仓库还没建。"""
    where_ = home.HOME / "data/repos"
    where_.mkdir(parents=True, exist_ok=True)
    with open(where_ / "maxwell.lock", "w") as f:
        try: fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError: sys.exit("另一个 look、push、pull 或 saw 正在跑，等它跑完再来")
        yield


INSIDE = 0  # 正在 alone 里跑 look、push、pull、saw：这期间家目录不会变，tree() 做过的树可以再用

def alone(fn):
    @functools.wraps(fn)
    def run(*a, **k):
        global INSIDE, refs
        asked.clear()  # 同一个进程里跑过别的 look、push、pull、saw（测试就这样），那次记下的不带到这一次
        refs = None  # 上一个命令读的那份 refs 也一样：命令之间动没动过不知道，用到就现读
        INSIDE += 1
        with locked():
            try: return fn(*a, **k)
            finally: INSIDE -= 1; shut_cat()
    return run


def open_pr():
    """还开着的同步 PR 在哪个分支上，没有回 None。"""
    r = subprocess.run(["gh", "pr", "list", "--repo", NAME, "--state", "open", "--json", "headRefName,isCrossRepository", "--limit", "100"], capture_output=True, text=True)
    if r.returncode: sys.exit(f"读不到 {NAME} 的 PR，停：{r.stderr.strip()[-200:]}")
    return next((x["headRefName"] for x in json.loads(r.stdout) if x["headRefName"].startswith("rules/") and not x["isCrossRepository"]), None)  # 别人从 fork 开来的不算


def states(branch):
    """这个分支上开过的 PR：[(状态, 合出来的提交, 分支头, PR 号)]。别人从 fork 开来的不算。"""
    r = subprocess.run(["gh", "pr", "list", "--repo", NAME, "--head", branch, "--state", "all", "--json", "state,mergeCommit,headRefOid,number,isCrossRepository", "--limit", "100"], capture_output=True, text=True)
    if r.returncode: sys.exit(f"读不到 {NAME} 的 PR，停：{r.stderr.strip()[-200:]}")
    return [(x["state"], (x.get("mergeCommit") or {}).get("oid", ""), x.get("headRefOid", ""), x.get("number", 0)) for x in json.loads(r.stdout) if not x["isCrossRepository"]]


def merged_in(prs, main):
    """这个分支的 PR 是合过了（没有还开着的），而且合出来的提交都在 main 上。"""
    got = [p[1] for p in prs if p[0] == "MERGED"]
    return bool(got) and not any(s == "OPEN" for s, *_ in prs) and all(ancestor(m, main) for m in got)


def fold(name):
    """比路径用：macOS 上大小写和 Unicode 写法不同的名字是同一个文件。"""
    return unicodedata.normalize("NFC", name).casefold()


def named_(name, given):
    """name 被 --new 点到没有：点目录管它里面的全部。"""
    return any(name == x or name.startswith(x.rstrip("/") + "/") for x in given)


def curated(name):
    """要过清点名单、改过也要点名的三处。"""
    return name == "MEMORY.md" or name.startswith(("data/", "memory/"))


def releasable():
    """清点名单里的 (blob 号, 路径)。没有回 None；写法不对就停。"""
    try: text = (home.HOME / LIST).read_text()
    except FileNotFoundError: return None
    except (OSError, ValueError): sys.exit(f"{LIST} 读不了，停")
    rows = [line.split("\t", 1) for line in text.splitlines() if line]
    if not all(len(r) == 2 and re.fullmatch(r"[0-9a-f]{40}", r[0]) and not any(p in ("", ".", "..") for p in r[1].split("/")) for r in rows): sys.exit(f"{LIST} 要一行一条「40 位 blob 号<Tab>家目录里的相对路径」，停")
    return {(i, n) for i, n in rows}


def never(name):
    """固定规则里不进仓库的。"""
    return name not in TESTSETS and not LEDGERS.fullmatch(name) and bool(NEVER.search(fold(name)) or home.SKIP.search(fold(name)))


def under(name, tops):
    """name 自己或它的某一级上层在 tops 里。"""
    parts = fold(name).split("/")
    return any("/".join(parts[:i]) in tops for i in range(1, len(parts) + 1))


def barred(name):
    """在只许放几样的目录里，又不是那几样。"""
    low = fold(name)
    return any(low.startswith(f"{d}/") and low[len(d) + 1:] not in keep for d, keep in ONLY.items())


def approved():
    """点过头的语料目录名，比路径用的写法。名单没有就停，不能当成一个都没点。"""
    try: text = (home.HOME / APPROVED).read_text()
    except (OSError, ValueError): sys.exit(f"没有 {APPROVED}，不知道哪些语料能公开，停")
    return {fold(line.strip()) for line in text.splitlines() if line.strip() and not line.startswith("#")}


def unapproved(name, ok):
    """语料库里没点过头的目录（和直接放在 corpus/ 下的文件）。"""
    parts = fold(name).split("/")
    return parts[0] == "corpus" and len(parts) > 1 and (len(parts) == 2 or parts[1] not in ok)


def passive(name, ok):
    """不归同步管、但不是要从仓库里去掉的：没点过头的语料。推的时候原样带着，别人改了不挡。"""
    return unapproved(name, ok)


def linked(name):
    """这条路径上有没有软链。"""
    parts = name.split("/")
    return any(os.path.islink(home.HOME.joinpath(*parts[:i])) for i in range(1, len(parts) + 1))


def noted(name, must=False):
    """只在本机的名单：一个 JSON 对象。读不了就停，里面的话不打印。"""
    try: got = json.loads((home.HOME / name).read_text())
    except FileNotFoundError:
        if must: sys.exit(f"没有 {name}，不知道哪些要扣下，停。要扣的写进去；一个都不扣也要主人确认过，写 {{}}")
        return {}
    except (OSError, ValueError): sys.exit(f"{name} 读不了（要写成 JSON 对象），停")
    if not isinstance(got, dict) or not all(isinstance(v, str) for v in got.values()): sys.exit(f'{name} 要写成 {{"路径或 blob 号": "一句话"}}，停')
    return got


def held():
    """扣下名单里的路径，比路径用的写法。"""
    got = noted(HOLD, must=True)
    if bad := sum("\\" in k or any(p in ("", ".", "..") for p in k.rstrip("/").split("/")) for k in got): sys.exit(f"{HOLD} 里有 {bad} 条路径写法不对（要写家目录里的相对路径），停")
    return {fold(k).rstrip("/") for k in got}


def beyond(name):
    """上层目录里有没有软链：这种路径 git check-ignore 直接报错，要先挑出去。"""
    return "/" in name and linked(name.rsplit("/", 1)[0])


def ignored(names):
    names = [n for n in names if not beyond(n)]
    got = git("-c", "core.excludesFile=/dev/null", "check-ignore", "--no-index", "-z", "--stdin", ok=(0, 1), literal=False, raw=True, feed="".join(f"{n}\0" for n in names).encode(errors="surrogateescape")) if names else b""
    return set(got.decode(errors="surrogateescape").split("\0")) - {""}


def outside(names, tracked, hold, ok):
    """这些名字里不归同步管的：固定规则、扣下名单、在售的书、没点头的语料，和 .gitignore 忽略又不在 tracked（已经推过或拿过）里的。"""
    out = {n for n in names if never(n) or under(n, hold) or barred(n) or unapproved(n, ok)}
    return out | ignored([n for n in names if n not in out and n not in tracked])


def walk(hold):
    """家目录里过得了固定规则和扣下名单的文件，只列名字不读内容；软链和扣下的目录不进去。"""
    skip = lambda n: never(n) or under(n, hold)
    for top in PUBLIC:
        if linked(top): continue
        p = home.HOME / top
        if p.is_file(): yield top
        for root, dirs, files in os.walk(p):
            at = pathlib.Path(root).relative_to(home.HOME).as_posix()
            dirs[:] = sorted(d for d in dirs if not skip(f"{at}/{d}") and not os.path.islink(os.path.join(root, d)))
            yield from (f"{at}/{f}" for f in sorted(files) if os.path.isfile(os.path.join(root, f)) and not os.path.islink(os.path.join(root, f)))


def wanted(tracked=()):
    """家里要推的文件名。"""
    hold = held(); names = list(walk(hold)); out = outside(names, set(tracked), hold, approved())
    return [n for n in names if n not in out]


def unasked(hold):
    """语料库里还没问过主人、这次没带的目录和文件。"""
    ok = approved()
    return sorted({"/".join(n.split("/")[:2]) for n in walk(hold) if unapproved(n, ok)})


def hashed(names, keep=True):
    """家里这些文件现在的样子：名字 → (模式, blob 号)。keep 时原样的字节记进同步仓库，不过任何过滤。"""
    if bad := [n for n in names if "\n" in n]: sys.exit(f"文件名里有换行，停：{show(bad[0])}")
    if bad := [n for n in names if not os.access(home.HOME / n, os.R_OK)]: sys.exit(f"读不了，停：{'、'.join(shown(bad[:10]))}（{len(bad)} 个）")  # 等 git 报错的话，原路径会带出来
    ids = git("hash-object", *["-w"] * keep, "--no-filters", "--stdin-paths", feed="".join(f"{home.HOME / n}\n" for n in names).encode(errors="surrogateescape")).split() if names else []
    if keep:
        for n, i in zip(names, ids):
            if S_ISREG((at := os.lstat(home.HOME / n)).st_mode): SIZED[i] = at.st_size  # 普通文件没过过滤器，blob 多大文件就多大；软链这些量不出来，用到时现读
    return {n: ("100755" if os.stat(home.HOME / n).st_mode & 0o100 else "100644", i) for n, i in zip(names, ids)}


def remembered():
    """扣下过的内容记录。老位置有的并过来，一条不丢。"""
    got = set()
    for name in (HELD, OLD_HELD):
        try: got |= {(n, i) for n, i in json.loads((home.HOME / name).read_text())}
        except FileNotFoundError: pass
        except (OSError, ValueError): sys.exit(f"{name} 读不了，停")
    if (home.HOME / OLD_HELD).exists(): remember(got); (home.HOME / OLD_HELD).unlink()
    return got


def remember(rows):
    part = home.HOME / f"{HELD}.part"
    part.write_text(json.dumps(sorted(rows))); part.replace(home.HOME / HELD)


def heldback():
    """扣下过的内容：blob 号 → 当时的路径。名单里现在扣着的记下来；以前扣过、现在原路径没改又不在名单里的，算放行，忘掉。空文件不记。"""
    old = remembered()
    hold, got = held(), []
    for key in (k.rstrip("/") for k in noted(HOLD, must=True)):
        if linked(key): continue
        top = home.HOME / key
        if top.is_file(): got.append(key)
        for root, _, files in os.walk(top): got += [os.path.relpath(os.path.join(root, f), home.HOME) for f in files]
    there = lambda n: (home.HOME / n).is_file() and not linked(n)
    now = {(n, v[1]) for n, v in hashed([n for n in got if there(n) and (home.HOME / n).stat().st_size], keep=False).items()}
    freed = hashed([n for n, _ in old if there(n) and not under(n, hold)], keep=False)
    all_ = now | {(n, i) for n, i in old if freed.get(n, ("", ""))[1] != i}
    remember(all_)
    return {i: n for n, i in sorted(all_)}


def shown(names, public=()):
    """家里的、要推的文件名打出来以前过这里，带着不该公开的字的打码。public 是 GitHub 上已经有的名字，照打：收不回，--new、--mine 也要照着点名。"""
    rs = public_check.rules() if public_check.TERMS.exists() else None
    return [public_check.cover(n, rs) if rs and n not in public else public_check.safe(n) for n in names]


def show(name):
    return shown([name])[0]


def ls(rev):
    """git ls-tree -r --full-tree 的结果：[(模式, blob 号, 名字)]。"""
    rows = git("ls-tree", "-r", "-z", "--full-tree", rev, raw=True).split(b"\0")
    return [(m.split()[0], bytes.fromhex(m.split()[2].decode()), n) for m, n in (r.split(b"\t", 1) for r in rows if r)]


def leaves(raw, wide):
    """一棵树的原始内容拆开：一条条 (模式, 名字, 对象号)，照树里的次序。对象号 wide 字节。"""
    i = 0
    while i < len(raw):
        sp, end = raw.index(b" ", i), raw.index(b"\0", i)
        yield raw[i:sp], raw[sp + 1:end], raw[end + 1:end + 1 + wide]; i = end + 1 + wide


def flat(at):
    """排好的树再铺平，目录里的紧跟在目录后面，跟 ls-tree 一样。"""
    for one in at:
        if isinstance(one, tuple): yield one
        else: yield from flat(one)


def listing(rev):
    """rev 里的文件：[(模式, blob 号, 名字)]，跟 git ls-tree -r --full-tree 同一个次序。树是问 cat-file 要的，一层一层问，不用一棵树起一个进程。"""
    got, wide, top = ask(f"{rev}^{{tree}}")[0], len(rev) // 2 if len(rev) in (40, 64) else 20, []
    if got is None: return ls(rev)  # 没有这个提交，或者 cat-file 起不来：照旧问 ls-tree，报错的话也照旧
    level = [(got[1], b"", top)]
    while level:
        below = []
        for raw, pre, at in level:
            for mode, name, kid in leaves(raw, wide):
                if mode == b"40000": at.append(node := []); below.append((kid, pre + name + b"/", node))
                else: at.append((mode.decode(), kid.hex(), (pre + name).decode(errors="surrogateescape")))
        got = ask(*(k.hex() for k, _, _ in below))
        if None in got: return ls(rev)
        level = [(g[1], pre, node) for (_, pre, node), g in zip(below, got)]
    return flat(top)


def entries(rev):
    """一个提交或树里的文件：名字 → (模式, blob 号)。rev 空着回空。一条命令里读过的树不再读。"""
    if not rev: return {}
    if INSIDE and f"={rev}" in asked: return asked[f"={rev}"]
    got = {n: (m, i) for m, i, n in listing(rev)}
    if INSIDE: asked[f"={rev}"] = got  # 不经 alone 直接调时给的可能是个会变的名字（短号、分支名），不记
    return got


def changed(a, b):
    """a 到 b 改了哪些：名字 → b 里的 (模式, blob 号)，删掉的是 None。a 空着算全是新的。"""
    old, new = entries(a), entries(b)
    return {n: new.get(n) for n in old.keys() | new.keys() if old.get(n) != new.get(n)}


def build(got):
    """名字 → (模式, blob 号) 做成一棵树。"""
    with tempfile.TemporaryDirectory() as d:
        git("update-index", "-z", "--index-info", feed="".join(f"{mode} {i}\t{n}\0" for n, (mode, i) in got.items()).encode(errors="surrogateescape"), GIT_INDEX_FILE=f"{d}/index")
        return git("write-tree", GIT_INDEX_FILE=f"{d}/index")


def statuses(a, b):
    """a 到 b 改了哪些文件，按状态分（A 新加、D 去掉、M 改过；类型变了的 T 不在这三样里），各照 diff 的次序。a 空着回空的。"""
    got = git("diff", "--name-status", "-z", "--no-renames", a, b, raw=True).decode(errors="surrogateescape").split("\0") if a else []
    out = {"A": [], "D": [], "M": []}
    for kind, name in zip(got[::2], got[1::2]):
        if kind in out: out[kind].append(name)
    return out


def collide(names):
    """大小写或 Unicode 写法撞名的路径，目录也算。回撞上的第一对。"""
    seen = {}
    for n in names:
        parts = n.split("/")
        for i in range(1, len(parts) + 1):
            pre = "/".join(parts[:i])
            if seen.setdefault(fold(pre), pre) != pre: return seen[fold(pre)], pre


def tree(onto="", have=frozenset()):
    """要推的树：家里要公开的那些，加上仓库里有、本机从没拿过的（原样带着）。做好再查一遍。回 (树, 原样带着的名字)。一次 look、push、pull、saw 里家目录不会变，接法也一样时做一回就够。"""
    key = f"&{onto} {' '.join(sorted(have))}"
    if INSIDE and key in asked: return asked[key][0], set(asked[key][1])  # 不经 alone 直接调 look（测试就这样）时家目录可能变过，不记
    must = NEEDED + [p for p in PUBLIC if p not in NEEDED and any(n.startswith(f"{p}/") for n in have)]  # 推过或拿过的整个没了也停
    if gone := [n for n in must if not (home.HOME / n).exists()]: sys.exit(f"少了 {'、'.join(gone)}，先查清楚再推")
    old, ok, hold = entries(onto), approved(), held()
    mine = hashed(wanted(have & old.keys()))
    kept = {n: v for n, v in old.items() if n not in mine and (n not in have or passive(n, ok) and not under(n, hold))}  # 扣下的照样从仓库去掉
    if pair := collide([*mine, *kept]): sys.exit(f"大小写撞名，没有推送：{'、'.join(shown(pair, old))}")
    new = build(kept | mine)
    if extra := [n for n in entries(new) if barred(n) or n not in kept and (never(n) or under(n, hold) or unapproved(n, ok))]: sys.exit(f"做好的树里有不该进的文件，没有推送：{'、'.join(shown(extra[:10], old))}")
    if INSIDE: asked[key] = new, set(kept)
    return new, set(kept)


def tool(raw, *cmd):
    """把 raw 存成文件交给 cmd，回它打印的字；没跑成回空串。命令里的 {} 换成文件路径。"""
    with tempfile.NamedTemporaryFile(suffix=".pdf") as f:
        f.write(raw); f.flush()
        try: r = subprocess.run([f.name if a == "{}" else a for a in cmd], input=raw, capture_output=True, timeout=300, env=public_check.bare_env())
        except (OSError, subprocess.TimeoutExpired): return ""
    return r.stdout.decode(errors="replace").strip() if not r.returncode else ""


def extras(raw):
    """PDF 里除了正文和图还带什么。回 (不能放行的原因, 书签和链接批注里的字)：链接以外的批注、附件、表单、追加保存留下的旧版本，或者哪样没查成，原因就不为空。"""
    try: kinds, words = json.loads(tool(raw, "osascript", "-l", "JavaScript", "-e", PDFKIT))
    except (ValueError, TypeError): kinds = words = None
    files = tool(raw, "pdfdetach", "-list", "{}").split("\n")[0]
    form = re.search(r"(?m)^Form:\s+(\S+)", tool(raw, "pdfinfo", "{}"))
    if kinds is None or not files or not form: return "批注、附件、表单查不成", ""
    old = raw.count(b"startxref") > (2 if b"/Linearized" in raw[:2048] else 1)  # 删掉的批注在追加保存的旧版本里还看得到
    return "；".join([f"有批注（{'、'.join(kinds)}）"] * bool(kinds) + ["有附件"] * (files != "0 embedded files") + ["有表单"] * (form[1] != "none") + ["有追加保存的旧版本"] * old), "\n".join(words)


def unlisted(new):
    """语料库里超过 LONG 页或 WORDY 字、ONLY 和 WHOLE 都没写的目录。页数看 PDF 本身和 meta.json 记的，字数看 meta.json 的 chars 和树里 doc.md 实际的字数，取大的；PDF 数不出页数的也算。"""
    found = set()
    for name, (_, i) in entries(new).items():
        if not (name == "corpus" or name.startswith("corpus/")): continue
        folder, leaf = "/".join(name.split("/")[:2]), name.rsplit("/", 1)[-1]
        if folder in ONLY or folder in WHOLE or not (leaf in ("meta.json", "doc.md") or leaf.lower().endswith(".pdf")): continue
        raw = blob(i)
        if leaf == "meta.json":
            try: said = dict(json.loads(raw))
            except (ValueError, TypeError): said = {}  # 整个读不出的 meta.json 由导出试跑拦
            sizes = []
            for key, line in (("pages", LONG), ("chars", WORDY)):
                try: sizes.append(int(said.get(key) or 0) > line)
                except (ValueError, TypeError): sizes.append(True)  # 记了但认不出的当超长
            big = any(sizes)
        elif leaf == "doc.md": big = len(raw.decode(errors="replace")) > WORDY  # chars 没记、记小了也拦
        else:
            n = re.search(r"(?m)^Pages:\s+(\d+)", tool(raw, "pdfinfo", "{}")); big = not n or int(n[1]) > LONG
        if big: found.add(folder)
    return sorted(found)


def clone(new):
    """把要推的树导出到空目录，当成别人刚克隆的：HOME 是临时的，照 README「收录的原文」的命令跑。跑通回空串，不通回哪一步、什么错。"""
    got = ask(f"{new}:README.md")[0]
    if not got or got[0] != "blob": got = "blob", git("cat-file", "blob", f"{new}:README.md", raw=True)  # 没有这一份：照旧问 git，报错的话也照旧
    if "## 收录的原文" not in got[1].decode(errors="replace").strip(): print("README 里没有「收录的原文」一节，没做导出试跑"); return ""
    with tempfile.TemporaryDirectory() as d:
        git("read-tree", new, GIT_INDEX_FILE=f"{d}/index"); git("checkout-index", "-a", "-f", f"--prefix={d}/clone/", GIT_INDEX_FILE=f"{d}/index")
        os.mkdir(f"{d}/home")
        def run(*cmd, ok=(0,)):
            r = subprocess.run(cmd, cwd=f"{d}/clone", env={"HOME": f"{d}/home", "PATH": os.environ["PATH"], "LANG": "en_US.UTF-8"}, capture_output=True, text=True, errors="replace", timeout=900)
            if r.returncode not in ok: raise RuntimeError(f"{' '.join(cmd[1:] if cmd[0] == sys.executable else cmd)}：{(r.stderr.strip() or r.stdout.strip())[-300:]}")
            return r.stdout
        kb = (sys.executable, "skills/perception/scripts/kb.py")
        try:
            run(*kb, "index")
            found = re.search(r"(?m)^\s+(k\d+)", run(*kb, "search", "上下文 压缩", "context compaction"))
            if not found: return "kb.py search 没打出段落编号"
            run(*kb, "show", found[1])
            run("grep", "-rn", "上下文", "corpus", "--include=doc.md", ok=(0, 1))
        except (RuntimeError, subprocess.TimeoutExpired) as e: return str(e)
    print("导出要推的树，照 README 跑通了（建索引、检索、看原段、grep）")
    return ""


def rulebook():
    """扫描规则、词表、在售书的原文、放行名单和这份脚本的指纹。哪个变了，以前扫过的都不算数。"""
    used = [pathlib.Path(public_check.__file__), HERE, public_check.TERMS, public_check.SHAPES, public_check.NOTES, home.HOME / CLEARED, home.HOME / APPROVED, *(home.HOME / d / leaf for d in ONLY for leaf in SOURCES)]
    return hashlib.sha256(b"".join(hashlib.sha256(f.read_bytes() if f.exists() else b"").digest() for f in used)).hexdigest()


def passed():
    """上次推上去的提交里、用现在这套规则扫过的 (文件名, blob 号)。没有记录或者规则变了回空的。"""
    try: commit, how = (home.HOME / SCANNED).read_text().split()
    except (OSError, ValueError): return set()
    if how != rulebook() or not as_commit(commit): return set()
    return {(name, meta[1]) for name, meta in entries(commit).items()}


def letters(text):
    """只留字母、数字和汉字：折行、空格、标点和排版记号不算。"""
    return re.sub(r"[\W_]+", "", unicodedata.normalize("NFKC", text).casefold())


def shingles():
    """本机有的在售书原文里，每个 WINDOW 字的窗口。"""
    got = set()
    for f in (home.HOME / d / leaf for d in ONLY for leaf in SOURCES):
        if f.is_file(): t = letters(f.read_text(errors="replace")); got.update(hash(t[i:i + WINDOW]) for i in range(len(t) - WINDOW + 1))
    return got


def copied(text, books):
    """text 里跟书一样的有几处：一处是连着 WINDOW 个字，不重叠地数。"""
    t, n, i = letters(text), 0, 0
    while i <= len(t) - WINDOW:
        if hash(t[i:i + WINDOW]) in books: n, i = n + 1, i + WINDOW
        else: i += 1
    return n


def scan(new, why, kept=frozenset(), public={}):
    """扫的是要推的那棵树本身，不是磁盘上的文件。上次推过的原样文件、main 上原样公开着的和原样带着的不再扫；别的一份都不漏，扫不了的也算拦下来。
    语料库是整份公开的原文：超过上限的也读进来扫字，里面看不了的图放行。图按文件头认，PDF 另查批注、附件和表单。
    public 是 main 上现在公开着的（名字 → (模式, blob 号)）：原样的文件看不了的部分放行，能抽出字的照扫。"""
    rules, done, cleared, books, stuck = public_check.rules(), passed(), set(noted(CLEARED)), shingles(), set()
    rows = [(i, SIZED.get(i), n) for n, (_, i) in entries(new).items()]  # 大小是 tree() 哈希家里文件时记下的；记不到的现读一份量
    todo, quoted, skipped, pictures, waved = [("提交说明", why)], [], 0, 0, 0
    for i, size, name in rows:
        if name in kept: continue
        label = public_check.At(f"文件名 {public_check.cover(name, rules)}"); label.blob = i; todo.append((label, name))  # 文件名逐个扫，带着指纹和 blob 号，能按整行放行
        if name in public: stuck.add((str(label), i))  # main 上同路径已经有了，名字收不回
        if (name, i) in done: skipped += 1; continue
        where, corpus, start = public_check.At(name), name.startswith("corpus/"), len(todo); where.blob = i
        published = public.get(name, ("", ""))[1] == i  # main 上本来就公开着的原样文件
        if published: stuck.add((name, i))
        seen_ok = (i in cleared or published) and not public_check.AUDIO_VIDEO.search(name)
        for at, text in public_check.entry(where, 0 if corpus or seen_ok else size if size is not None else len(blob(i)), lambda: blob(i)):
            unread = isinstance(text, public_check.Unread)
            if (corpus or seen_ok) and unread and text == public_check.MEDIA and PICTURE.search(at):
                raw = blob(i)
                if raw.startswith(HEADS) or raw[:4] == b"RIFF" and raw[8:12] == b"WEBP": pictures += 1
                else:  # 扩展名是图，内容不是
                    got, odd = public_check.reads(raw); todo += [(at, x) for x in got] + [(at, public_check.Unread(odd))] * bool(odd)
            elif seen_ok and unread: waved += 1
            elif corpus and unread and text.startswith("PDF 里面的图没看"):
                more, words = extras(blob(i)); todo.append((at, words))
                if more: todo.append((at, public_check.Unread(f"{text}；{more}")))
                else: pictures += 1
            else: todo.append((at, text))
        if books and name not in SUMMARIES:
            most = max((copied(t, books) for _, t in todo[start:] if t is not None and not isinstance(t, public_check.Unread)), default=0)
            if most >= TIMES: quoted.append((f"{show(name)}  跟在售的书连着 {WINDOW} 字以上一样的有 {most} 处", (name, i)))
    found, count, known = [], collections.Counter(), collections.defaultdict(set)
    for where, text in todo:  # 一份文件读得出几种字，就按顺序编读法号
        which = (str(where), getattr(where, "blob", "")); count[which] += 1
        found += [(h, which) for h in public_check.scan(where, text, rules, known[which], count[which])]  # 每条命中带着它来自哪份文件
    found = list(dict.fromkeys(found))  # 别的种类几种读法撞上同一行的照旧只列一次
    seen = set((home.HOME / OK).read_text().splitlines()) if (home.HOME / OK).exists() else set()
    released = lambda h: h in seen and OKABLE.search(h)
    hits = [x for x in found if not released(x[0])] + quoted
    passed_hits = [h for h, _ in found if released(h)]
    stale = [h for h, which in hits if which in stuck]; old_hits = len(stale)  # 按命中的来源认，不比打出来的字
    for n, text in ((skipped, "个文件上次扫过推上去了，原样没动，不再扫"), (pictures, "处图脚本看不了（语料库里的图片和 PDF 里的图），放行"), (waved, f"处看不了的是 {CLEARED} 里记过的，放行"), (old_hits, "处命中在 main 上已经公开的原样文件或文件名里，收不回，不挡推送，看一眼"), (len(passed_hits), f"处命中在 {OK} 里，放行：")):
        if n: print(f"{n} {text}")
    for h in stale: print(f"  公开着的 {h}")
    for h in passed_hits: print(f"  {h}")
    return [h for h, which in hits if which not in stuck]


def fetch():
    """取 GitHub 上现在的样子。回 main 的提交号，仓库还空着回空串。"""
    global refs
    if not (home.HOME / "data/repos/maxwell.git").exists():
        shut_cat()  # 仓库是刚建的：上一个 cat-file 看的不是这一份
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(home.HOME / "data/repos/maxwell.git")], check=True); git("remote", "add", "origin", URL)
    git("fetch", "-q", "--prune", "origin", "+refs/heads/*:refs/remotes/origin/*")
    refs = None
    return ref("refs/remotes/origin/main")


def remotes(prefix=""):
    """GitHub 上 origin 的分支 (名字, 提交号)：refs/remotes/origin/<prefix> 自己和它下面的，照 ref 名的次序。"""
    ref("refs/remotes/")
    at = f"refs/remotes/origin/{prefix}"
    return [(n[len("refs/remotes/origin/"):], s) for n, s in refs.items() if n.startswith(at) and (len(n) == len(at) or n[len(at)] == "/" or at.endswith("/"))]


def remote(branch):
    return ref(f"refs/remotes/origin/{branch}") if branch else ""


def first(got, main):
    """老版本的同步仓库没记这些：从上次推的记录推出来。"""
    try: scanned = ref(f"{(home.HOME / SCANNED).read_text().split()[0]}^{{commit}}")
    except (OSError, IndexError): scanned = ""
    last, note = got["last"], {}
    if last and main and not got["base"]: got["base"] = common(last, main)
    if scanned and main and not ancestor(scanned, main):
        got["head"] = scanned
        if at := git("for-each-ref", "--format=%(refname:lstrip=3)", "--points-at", scanned, "refs/remotes/origin/rules").split(): note["to"] = at[0]
    note["have"] = sorted(set(entries(scanned)) | {n for n in entries(last) if os.path.lexists(home.HOME / n)})
    got["main"] = got["main"] or main
    return note


def state(main):
    """上次同步到哪：refs/sync/ 记提交。NOTE 记推到哪个分支、哪些文件本机推过或拿过、哪些在跳过期间被改过。"""
    got = {k: ref(f"refs/sync/{k}") for k in REFS}
    try: note = json.loads((home.HOME / NOTE).read_text())
    except FileNotFoundError: note = first(got, main)
    except (OSError, ValueError): sys.exit(f"{NOTE} 读不了，停。删掉它会按上次推的记录重新推出来")
    pending = {n: [tuple(v) if v else None for v in vs] for n, vs in note.get("pending", {}).items()}
    return types.SimpleNamespace(**got, to=note.get("to", ""), seen_on=note.get("seen_on", note.get("to", "")), acked=note.get("acked", 0), have=set(note.get("have", [])), pending=pending, behind=set(note.get("behind", [])))


def save(st):
    lines = []
    for k in REFS:
        v = getattr(st, k)
        lines.append(f"update refs/sync/{k} {v}\n" if v else f"delete refs/sync/{k}\n")
        if refs is not None: refs[f"refs/sync/{k}"] = v
    git("update-ref", "--stdin", feed="".join(lines).encode())
    part = home.HOME / f"{NOTE}.part"
    part.write_text(json.dumps({"to": st.to, "seen_on": st.seen_on, "acked": st.acked, "have": sorted(st.have), "pending": st.pending, "behind": sorted(st.behind)})); part.replace(home.HOME / NOTE)


def met(st, branch, at):
    """branch 上到 at 为止都看过了，别人又改没改从 at 比起（别的分支认不认见 since()）。推过的还没拿回家时分支名不换，pull 定基线要用。"""
    if not st.head and st.to != branch: st.to, st.acked = branch, 0
    st.seen, st.seen_on = at, branch


def head_of(pr, branch):
    """合掉或关掉的 PR 当时的分支头。本机没有就按 PR 号取，取不到就停，不猜。"""
    head, number = pr[2], pr[3]
    if head and not ref(f"{head}^{{commit}}"): git("fetch", "-q", "origin", f"refs/pull/{number}/head", ok=(0, 1, 128))
    if not head or not ref(f"{head}^{{commit}}"): sys.exit(f"取不到 {branch} 的 PR #{number} 合并时的头（关掉的是关掉时的头），不知道上面是哪几版，停。过会儿重跑")
    return head


def baseline(st, main):
    """pull 三方比用的基线，跟 git 找合并基一个道理。回 (名字 → (模式, blob 号), 拿不准的名字)。

    顶：家里最后看过的提交（见 met()，没有就是上次推的）里已经进了 main 的那一截，合并提交和压成一个提交合的都算。
    顶和上次拿回家的 main 分叉以后：main 没动过的文件用顶那一版，动过的用拿回家过的那一版（两边都动过的，那时家里对过一次）。
    拿不准的两种：我们在分支上改过、分支合掉以后 main 上又不是那一版的（倒回以后才合、解冲突时去掉了、正好在我们推上去之前合掉，分不出是哪种）；
    合掉的 PR 在认过的提交后面又动过它、main 上现在又是认过的那一版的。拿不准又跟基线不一样（家里动过）的，只要跟 main 不一样就要主人定。"""
    old, tip = entries(st.base), st.seen or st.head
    if not (tip and st.base): return old, set()
    top, after, cut = common(tip, main) or st.base, [], []
    for pr in states(st.to) if st.to else []:
        if pr[0] != "MERGED" or not ancestor(pr[1], main): continue
        head = head_of(pr, st.to)
        if ancestor(tip, head): top = tip; after.append(head)
        else:
            cut.append(head)  # 分支倒回过、改写过，或者正好在我们推上去之前合掉
            if (both := common(head, tip)) and not ancestor(both, top): top = both
    fork, new = entries(common(top, st.base)), entries(top)
    names = old.keys() | new.keys()
    base = {n: v for n in names if (v := new.get(n) if old.get(n) == fork.get(n) else old.get(n))}
    now, mine = entries(main), entries(tip)
    gone = lambda a, b: {n for n in a.keys() | b.keys() if a.get(n) != b.get(n) != now.get(n)}  # a 到 b 是我们改的，main 上现在又不是 b
    unsure = {n for head in after for n in changed(tip, head) if now.get(n) == mine.get(n)} | gone(fork, new)
    if cut: unsure |= gone(entries(common(tip, st.base)), mine) | {n for h in cut for n in changed(h, tip) if now.get(n) != mine.get(n)}  # 后半：我们改了又撤回的，净差是零
    return base, unsure


def since(st, branch, at):
    """theirs_on() 从哪个提交比起：回 (提交, 是不是这条分支自己看过的)。认过的、推过的只对那条分支算数；
    没看过的分支接着看过的提交开的（带着那边还没进 main 的提交）从看过的提交比，不然从拿回家的 main 跟它分叉的地方比。"""
    if own := (st.seen_on == branch and st.seen) or (st.to == branch and st.head): return own, True
    base = [f"^{st.base}"] if st.base else []
    for last in filter(None, (st.seen, st.head)):
        if git("rev-list", "--count", last, *base) != git("rev-list", "--count", last, f"^{at}", *base): return last, False
    return st.base and common(st.base, at), False


def touched(at, *seen):
    """at 上的提交（seen 里那些提交带着的不算）碰过哪些文件，改回原样、净差看不出的也在内。合并提交只算跟两边都不一样的。"""
    commits = git("rev-list", at, *(f"^{x}" for x in seen if x), raw=True)
    out = git("diff-tree", "--stdin", "-r", "-c", "--root", "--no-commit-id", "--name-only", "--no-renames", "-z", feed=commits, raw=True)
    return {n.decode(errors="surrogateescape") for n in out.split(b"\0") if n}


def theirs_on(st, branch, at, every=False):
    """分支上别人改过的（every 连没点头的语料一起）：名字 → (模式, blob 号)，删掉的是 None。从 since() 给的提交比到分支现在的头，删掉、撤回的都算；
    跟着拿回家的 main 合进去的不算；我们在分支上改过、合的时候换成 main 那一版的，是把我们的去掉了，算。没看过的分支，它自己的提交碰过的也算（没点头的语料只看净差）。"""
    last, own = since(st, branch, at); fork = st.base and last and common(st.base, last)
    old, mine, now, ok = entries(fork), entries(last), entries(st.base), approved()
    got = {n: v for n, v in changed(last, at).items() if not (v == now.get(n) and mine.get(n) == old.get(n))}
    if not own:
        new = entries(at); got |= {n: new.get(n) for n in touched(at, st.base, last) if not passive(n, ok)}
    return {n: v for n, v in got.items() if every or not passive(n, ok)}


def lost_on(st, branch, at):
    """分支 at 上别人改过、接着用家里的会盖掉、删掉或加回去的。"""
    theirs = theirs_on(st, branch, at)
    if not theirs: return []
    new = entries(tree(at, st.have)[0])
    again = {fold(n) for n in new} - {fold(n) for n in entries(at)}  # 分支上整个没了、家里换了大小写还在的
    return sorted(n for n, v in theirs.items() if new.get(n) != v or fold(n) in again)


def doomed(st, main):
    """saw 认了就会忘掉的分支（PR 关了没合、合了又不在 main 上、分支没了）：回 (它的头, 上面别人改过、家里又不一样的)。
    不用忘或没东西可比的回 ("", [])。跟着还没拿回家的 main 合进去的不算，pull 会拿。"""
    if not st.head: return "", []
    prs, there = (states(st.to), remote(st.to)) if st.to else ([], "")
    if merged_in(prs, main) or there and (any(s == "OPEN" for s, *_ in prs) or not any(s in ("CLOSED", "MERGED") for s, *_ in prs)): return "", []
    end = there or (head_of(max(prs, key=lambda p: p[3]), st.to) if prs else "")
    if not end or ancestor(end, main) and ancestor(st.head, end): return "", []  # 倒回到起点的，头在 main 上，可我们推的没进去
    got, now, was = entries(end), entries(main), entries(st.base and common(st.base, main))  # was 是 saw 之后 pull 拿来比的那一版
    return end, [n for n in lost_on(st, st.to, end) if not (got.get(n) == now.get(n) != was.get(n))]


def unseen(st, main):
    """仓库里有、本机没拿过这一版、家里又不一样的：扣下、没点头期间别人改过的，和从没拿过、家里另有一份的。推上去会盖掉。"""
    now, hold, ok = entries(main), held(), approved()
    names = sorted(st.behind | (now.keys() - st.have))
    out = outside(names, st.have, hold, ok)
    here = hashed([n for n in names if n not in out and (home.HOME / n).is_file() and not linked(n)], keep=False)
    return [n for n in names if n not in out and here.get(n) != now.get(n) and (n in st.behind or n in here)]


def few(names):
    return f"{'、'.join(map(public_check.safe, names[:10]))}{' 等' if len(names) > 10 else ''}（{len(names)} 个）"


def where():
    """GitHub 现在什么样、下一次接在哪。stop 里是要停下来的原因。"""
    main = fetch(); st = state(main); stop = []
    if st.pending: stop.append("上次 pull 断在一半，先重跑 repo.py pull 拿完")
    if st.main and not ancestor(st.main, main): stop.append(f"main 被倒回或改写过（上次见过的 {st.main[:9]} 不在上面了）。看清楚、处理好了跑 repo.py saw {main[:9]}")
    mine = st.head if st.head and not ancestor(st.head, main) else ""  # 推了还没按提交合进 main 的
    prs = states(st.to) if mine and st.to else []
    opened = any(s == "OPEN" for s, *_ in prs)
    if mine and not opened and merged_in(prs, main): mine = ""  # 压成一个提交合进去的
    elif mine and not opened and any(s == "MERGED" for s, *_ in prs): stop.append(f"{st.to} 合过的内容不在 main 上了，main 多半被倒回过。看清楚、处理好了跑 repo.py saw {main[:9]}")
    elif mine and sum(s == "CLOSED" for s, *_ in prs) > st.acked:
        stop.append(f"{st.to} 关过 PR（没合），现在又开着一个。看过、确认接着推，跑 repo.py saw {remote(st.to)[:9]}" if opened else f"{st.to} 的 PR 关了没合。看过、处理好了（不想公开的从家里拿走或写进扣下名单）跑 repo.py saw {main[:9]}")
    there = remote(st.to) if mine else ""
    if mine and not stop:
        if not there: stop.append(f"上次推的分支 {st.to or '（没记下名字）'} 不在了，也没合进 main。看过、处理好了跑 repo.py saw {main[:9]}")
        elif not ancestor(mine, there): stop.append(f"{st.to} 被倒回或改写过。看过、处理好了跑 repo.py saw {there[:9]}")
    if mine and stop:
        end, lost = doomed(st, main)
        if lost: stop[-1] += f"\n  {st.to} 上别人改过这些，认之前先看（git --git-dir data/repos/maxwell.git show {end[:9]}:路径）。要的存进家里；就用家里的，saw 时加 --mine 逐个点名：{few(lost)}"
    branch = st.to if there else (open_pr() or "") if main else ""
    at = remote(branch) if branch else main
    pr, ever = (opened, bool(prs)) if there else (bool(branch), bool(branch))  # pr：现在开着；ever：开过
    if not stop and st.base != main: stop.append("main 往前走了，先跑 repo.py pull")  # main 上的改动、分支里合进的 main 都归 pull
    if branch and not stop:
        hold, odd = held(), theirs_on(st, branch, at)
        here = hashed([n for n in odd if (home.HOME / n).is_file() and not linked(n) and not (never(n) or under(n, hold) or barred(n))])
        if theirs := sorted(n for n, v in odd.items() if v != here.get(n)):
            stop.append(f"GitHub 上有别人的改动：{few(theirs)}。在没合的分支 {branch} 上：合进 main 以后跑 repo.py pull；或者看过、要的存进家里，跑 repo.py saw {at[:9]}（家里还不一样的用 --mine 逐个点名）")
    if main and not stop and (old := unseen(st, main)): stop.append(f"仓库里这些的这一版本机没拿过，家里又不一样，推上去会盖掉：{few(old)}。先跑 repo.py pull")
    onto, parents, clash = at, [at] if at else [], []
    if branch and main and not ancestor(main, at) and not stop:  # main 拿回家了：合进分支，PR 里就只剩这次自己的改动
        onto, clash = merge(at, main, st.have)
        parents = [at, main]
    return types.SimpleNamespace(st=st, main=main, branch=branch, at=at, onto=onto, parents=parents, pr=pr, ever=ever, stop=stop, clash=clash)


def unmerged(main):
    """GitHub 上还没合进 main 的 rules/ 分支。PR 全是关了没合的不算。"""
    got = []
    for name, tip in remotes("rules"):
        if ancestor(tip, main): continue
        prs = states(name)
        if not (merged_in(prs, main) or prs and all(s == "CLOSED" for s, *_ in prs)): got.append(name)
    return got


def merge(at, main, have):
    """main 合进分支：回 (树, 冲突的文件)。走到这里说明 main 已经拿回家了，冲突的照家里的现版本合，家里没有的一起删；不归同步管的留分支上原来的。"""
    got = git("merge-tree", "--write-tree", "--no-messages", "--name-only", "-z", at, main, ok=(0, 1), raw=True).split(b"\0")
    clash = [n.decode(errors="surrogateescape") for n in got[1:] if n]
    if not clash: return got[0].decode(), []
    files, out = dict(entries(got[0].decode())), outside(clash, have, held(), approved())  # alone 里 entries() 回的是记下的那一本，要改先拷一份
    here = hashed([n for n in clash if n not in out and (home.HOME / n).is_file() and not linked(n)])
    for n in clash:
        if n in here: files[n] = here[n]
        elif n not in out and not os.path.lexists(home.HOME / n): files.pop(n, None)
        elif v := entries(at).get(n) or entries(main).get(n): files[n] = v
    return build(files), clash


def stat(a, b):
    """a 到 b 改了、去掉了哪些文件，各加减几行。新文件另外列。"""
    rows = [r.decode(errors="surrogateescape").split("\t", 2) for r in git("diff", "--numstat", "-z", "--no-renames", "--diff-filter=a", a, b, raw=True).split(b"\0") if r]
    return "\n".join([*(f"  {n}  {'不是文本' if add == '-' else f'+{add} -{cut}'}" for (add, cut, _), n in zip(rows, map(public_check.safe, (r[2] for r in rows)))), f"改了、去掉了 {len(rows)} 个文件"])


def look(why="", names=(), pushing=False):
    """打印这次的改动和拦下来的原因。回的东西里：go 能不能推，bad 有没有拦下来，new 要推的树。"""
    got = where(); new, kept = tree(got.onto, got.st.have)
    copies, there = heldback(), entries(got.main).keys() | entries(got.onto).keys()  # there：GitHub 上已经有的名字
    same = bool(got.onto) and not got.clash and tree_of(got.onto) == new  # 有冲突的合并提交得推上去，PR 才合得了
    if not same: print(stat(got.onto, new) if got.onto else f"仓库还空着，第一次推 {len(entries(new))} 个文件")
    elif got.branch: print(f"跟仓库里的一样，没有要推的。分支 {got.branch} 还没合进 main" + ("" if got.ever else "，还没开 PR"))
    else: print("跟 main 一样，没有要推的" if got.st.base == got.main else "家里没有要推的改动")
    if got.clash: print(f"分支跟 main 冲突 {len(got.clash)} 个，照家里的版本合：{'、'.join(map(public_check.safe, got.clash[:10]))}{' 等' if len(got.clash) > 10 else ''}")
    if got.branch and not got.pr and not got.stop and not same: print(f"{got.branch} 推过了还没有 PR，接着它推，别忘了开 PR")
    listed = {"A": [], "D": [], "M": []} if same else statuses(got.onto, new)  # 原样的文件名，不要加引号转义的
    if added := listed["A"]: print(f"新文件 {len(added)} 个（push 时用 --new 点名）：\n" + "\n".join(f"  {n}" for n in shown(added)))
    if gone := [n for n in listed["D"] if os.path.lexists(home.HOME / n)]: print(f"本机还在、这次会从仓库里去掉 {len(gone)} 个（扣下名单、忽略规则或固定规则里的），历史提交里仍然看得到：\n" + "\n".join(f"  {public_check.safe(n)}" for n in gone))
    if kept: print(f"仓库里有 {len(kept)} 个文件本机没拿过，原样带着（repo.py pull 能拿回家）")
    if skipped := unasked(held()): print(f"语料库里这些没有主人点头，没带：{'、'.join(shown(skipped))}。问过能公开就写进 {APPROVED}")
    stop = list(got.stop)
    if unmatched := [k for k in noted(HOLD, must=True) if not os.path.lexists(home.HOME / k)]:
        stop.append(f"扣下名单里有 {len(unmatched)} 条在家里找不到（改名、挪走的写上新路径，确实删了的从名单拿掉）：{'、'.join(shown(unmatched, there))}")
    public, made = {i for _, i in entries(got.main).values()}, entries(new)
    if bad := sorted(n for n in made if n not in kept and odd_path(n)): stop.append(f"这些文件名带反斜杠或控制字符，推上去拿不回来，先改名：{'、'.join(shown(bad[:10], there))}（{len(bad)} 个）")
    if same_ := sorted(n for n, (_, i) in made.items() if n not in kept and i in copies and i not in public):
        stop.append("要推的这些跟扣下过的文件一字不差（改名或复制出来的？能公开就从名单拿掉原路径、原文件留在原处；不能公开就把这份删掉、改掉，或者也写进扣下名单）：\n" + "\n".join(f"  {a}  同 {b}" for a, b in zip(shown(same_[:40], there), shown([copies[made[n][1]] for n in same_[:40]], there))))
    if hits := scan(new, why, kept, entries(got.main)): stop.append("扫到不该公开的：\n" + "\n".join(hits[:40]))
    if books := unlisted(new): stop.append(f"超过 {LONG} 页或 {WORDY // 10000} 万字：{'、'.join(shown(books))}。先认是不是出版社在卖的书：是就写进 repo.py 的 ONLY 和 .gitignore，看过可以放全文的写进 WHOLE")
    for s in stop: print("先别推：" + s)
    changed_ = [n for n in listed["M"] if curated(n)]
    if got.clash:  # 冲突里合进去的新内容（跟分支、main 都不一样）照样要点名
        now, was, theirs = entries(new), entries(got.at), entries(got.main)
        changed_ += [n for n in got.clash if curated(n) and n in now and now[n] not in (was.get(n), theirs.get(n)) and n not in changed_ and n not in added]
    if changed_: print(f"data、memory、MEMORY.md 里改过 {len(changed_)} 个（push 时也要用 --new 点名）：\n" + "\n".join(f"  {public_check.safe(n)}" for n in changed_[:40]))
    fresh = [n for n in (added + changed_ if got.onto else entries(new)) if curated(n)]
    if fresh and "MEMORY.md" not in entries(got.onto):  # 第一次推这三处：只认清点名单
        ok, mine_ = releasable(), entries(new)
        if ok is None: stop.append(f"data、memory、MEMORY.md 第一次推要清点名单，没有 {LIST}"); print(f"先别推：{stop[-1]}")
        elif odd := sorted(n for n in fresh if (mine_[n][1], n) not in ok):
            stop.append(f"清点名单里没有，或清点以后改过，{len(odd)} 个"); print(f"先别推：{LIST} 里没有，或清点以后改过（看过再进名单）：\n" + "\n".join(f"  {n}" for n in shown(odd[:40], there)))
    missing = sorted(n for n in added + changed_ if not named_(n, names))
    if not stop and pushing and missing: stop.append("新文件没点名"); print(f"先别推：新增的和 data、memory、MEMORY.md 里改过的要用 --new 点到名：{'、'.join(shown(missing, there))}")
    got.go, got.bad, got.new, got.kept = not stop and not same, bool(stop), new, kept
    return got


@alone
def push(why, names=()):
    if not why.strip(): sys.exit("--why 是空的，停")
    how = rulebook()  # 扫之前记下，中途改了规则下次就全部重扫
    got = look(why, names, pushing=True)
    if not got.go:
        if got.branch and not got.bad:
            ok = approved()  # 家里跟分支一样就算看过，分支以后被倒回去才认得出；没点头的语料不比，别人改过就先不记（跟着 main 合进来的不算别人改）
            if not any(passive(n, ok) for n in theirs_on(got.st, got.branch, got.at, every=True)): met(got.st, got.branch, got.at); save(got.st)
        return got.bad
    if broke := clone(got.new): print(f"先别推：导出的树照 README 跑不通：{broke}"); return 1
    day = f"rules/{dt.date.today()}"; taken = {n for n, _ in remotes()}
    to = "main" if not got.at else got.branch or next(n for n in [day, *(f"{day}-{i}" for i in range(2, 99))] if n not in taken and not states(n))  # 开过 PR 的名字不再用
    by = os.environ.get("MAXWELL_BY") or "Claude Sonnet 5.6"  # 别的模型推的时候自己报名字
    done = git("commit-tree", got.new, *(x for p in got.parents for x in ("-p", p)), feed=f"{why}\n\nCo-Authored-By: {by} <noreply@anthropic.com>\n".encode())
    git("push", "-q", "origin", f"{done}:refs/heads/{to}")
    st = got.st
    if to != st.to: st.acked = 0
    st.last, st.head, st.to, st.seen, st.main = done, done, to, "", done if to == "main" else got.main
    st.have |= set(entries(got.new)) - got.kept
    st.behind &= outside(st.behind, st.have, held(), approved())  # 归同步管的到这一步家里都跟 main 一样了
    if to == "main": st.base = done
    save(st)
    (home.HOME / SCANNED).write_text(f"{done} {how}\n")
    print(f"推到了 {NAME} 的 {to}，提交 {done[:9]}" + ("" if to == "main" or got.pr else f"\n还没有 PR。标题和正文先存成文件过一遍 public_check.py，再开：gh pr create --repo {NAME} --base main --head {to} --title '…' --body-file <文件>"))


@alone
def saw(commit, mine=()):
    """认下 GitHub 现在的状态。main 上的改动它不收（那是 pull 的事），拿回家过的 main 只退不进。mine 是分支上别人改过、点名用家里的。没有要认的就什么都不记。"""
    got = where(); st, main = got.st, got.main
    heads = {h for h in (main, got.at, remote(st.to)) if h}
    hit = [h for h in heads if len(commit) >= 7 and h.startswith(commit)]
    if not hit: sys.exit(f"对不上，没有记：GitHub 上现在是 {'、'.join(sorted(h[:9] for h in heads)) or '空的'}，你给的是 {commit}。中间又有人改过的话，先把新的改动也看一遍")
    c, tip = hit[0], got.at if got.branch else ""
    theirs = theirs_on(st, got.branch, tip) if tip else {}
    back = st.main and not ancestor(st.main, main) or st.base and not ancestor(st.base, main)  # main 倒回或改写过
    head = st.head if st.head and not ancestor(st.head, main) else ""
    prs = states(st.to) if head and st.to else []
    if head and not any(s == "OPEN" for s, *_ in prs) and merged_in(prs, main): head = ""  # 压成一个提交合掉的，pull 拿就是
    there = remote(st.to) if head else ""
    shut = sum(s == "CLOSED" for s, *_ in prs) > st.acked or bool(head) and any(s == "MERGED" for s, *_ in prs) and not any(s == "OPEN" for s, *_ in prs)
    if not (back or theirs or shut or head and (not there or not ancestor(head, there))):
        print("没有要认的状态，main 上的改动跑 repo.py pull 拿"); return 1
    name, (end, lost) = st.to, doomed(st, main)  # 认了就忘掉的分支，忘之前先看过
    if not end and c == tip and theirs:
        if not ancestor(common(main, tip), st.base):  # 认了的话，pull 会当家里见过 main 那些改动
            print(f"先别记：{got.branch} 上合进了还没拿回家的 main。先跑 repo.py pull，拿完再来认分支上的改动"); return 1
        name, end, lost = got.branch, tip, lost_on(st, got.branch, tip)
    if missing := [n for n in lost if n not in mine]:
        print(f"先别记：分支 {name} 上别人改过这些，跟家里的不一样，接着推会用家里的盖掉：\n" + "\n".join(f"  {public_check.safe(n)}" for n in missing))
        print(f"他们那一版这样看：git --git-dir data/repos/maxwell.git show {end[:9]}:路径。要的存进家里；就用家里的，点名重跑：repo.py saw {c[:9]} --mine 路径 …"); return 1
    if extra := sorted(set(mine) - set(lost)):
        print("没有记。--mine 里这些不用点名（家里跟分支上一样，或者不是别人在分支上改的）：\n" + "\n".join(f"  {public_check.safe(n)}" for n in extra)); return 1
    if st.main and not ancestor(st.main, main) and got.branch and (both := common(st.main, got.at)) and not ancestor(both, main):
        prs = states(got.branch)
        if not prs or any(s == "OPEN" for s, *_ in prs): print(f"先别记：{got.branch} 上还带着 main 撤掉的提交，接着推、合进去会把撤掉的带回 main 的历史。关掉这个 PR（还没开 PR 的删掉这个分支）再跑"); return 1
    if st.base and not ancestor(st.base, main):  # main 倒回过：退到分叉点，撤掉又加上的那些下次 pull 重新比
        old, st.base = st.base, common(st.base, main)
        kept_ = entries(st.base); gone = {n: v for n, v in entries(old).items() if kept_.get(n) != v}
        here = hashed([n for n in gone if (home.HOME / n).is_file() and not linked(n)])
        if still := sorted(n for n, v in here.items() if v == gone[n]): print("main 撤掉的这些版本家里还留着，下次 push 会再带上去，不想公开的先改掉：\n" + "\n".join(f"  {public_check.safe(n)}" for n in still[:40]))
    st.main = main
    if c == tip: met(st, got.branch, c)
    if st.head:
        there, prs = remote(st.to), states(st.to) if st.to else []
        if merged_in(prs, main): pass  # 合掉了的留着，pull 定基线要用
        elif not there or not any(s == "OPEN" for s, *_ in prs) and any(s in ("CLOSED", "MERGED") for s, *_ in prs): st.head = st.to = st.seen = ""  # 关了或合了的分支不再接
        elif c == there and not ancestor(st.head, c): st.head = c  # 分支被倒回或改写过：认下现在的样子
        st.acked = sum(s == "CLOSED" for s, *_ in prs) if st.to else 0
    save(st)
    print(f"记下了：GitHub 上到 {c[:9]} 为止的状态看过。main 上别人的改动照旧要 repo.py pull 拿")
    return 0


def odd_path(name):
    """不敢往家里写的名字：往外跳的、.git、带反斜杠和控制字符的。push 不带上去，pull 不往家里写。"""
    return any(p in ("", ".", "..") or p.casefold() == ".git" or "\\" in p or any(ord(c) < 32 for c in p) for p in name.split("/"))


def unsafe(files):
    """main 上有没有不敢往家里写的：软链、子模块、往外跳的路径、大小写撞名。有就回一句说明。"""
    for n, (mode, _) in files.items():
        if mode not in ("100644", "100755"): return f"main 上有软链或子模块：{public_check.safe(n)}"
        if odd_path(n): return f"main 上有不该有的路径：{public_check.safe(n)}"
    if pair := collide(files): return f"main 上有大小写撞名的：{'、'.join(map(public_check.safe, pair))}"


def stays(d, gone):
    """删掉 gone 里的文件以后这个目录还在不在：空目录、里面有别的东西的，都还在。"""
    kids = list(d.iterdir())
    return not kids or any(stays(k, gone) if k.is_dir() and not k.is_symlink() else k.relative_to(home.HOME).as_posix() not in gone for k in kids)


def exact(name):
    """家里有没有这个名字，大小写和写法一字不差。"""
    d = home.HOME
    for part in name.split("/"):
        if not d.is_dir() or part not in os.listdir(d): return False
        d = d / part
    return True


def blocked(writes, deletes, moves=()):
    """要写的位置在家里被别的东西占着的：软链、大小写只差一点的文件、该是目录的地方是个文件、该是文件的地方是个删完还在的目录。
    大小写只差一点、这次正要删掉的不算；moves 是只改大小写的改名，那几层原地改，也不算。"""
    bad, gone = [], set(deletes)
    recased = {"/".join(n.split("/")[:i]) for o, n in moves for i, (a, b) in enumerate(zip(o.split("/"), n.split("/")), 1) if a != b}
    for n in writes:
        parts, d = n.split("/"), home.HOME
        for i, part in enumerate(parts, 1):
            here = d / part
            if not os.path.lexists(here): break
            real = part if part in os.listdir(d) else next((e for e in os.listdir(d) if fold(e) == fold(part)), part)
            here = d / real
            going = lambda: not stays(here, gone) if here.is_dir() and not here.is_symlink() else here.relative_to(home.HOME).as_posix() in gone  # 这次删掉以后就没了
            if real != part and "/".join(parts[:i]) not in recased:
                if not going(): bad.append(n)
                break
            if here.is_symlink() or i < len(parts) and not here.is_dir() and not going() or i == len(parts) and here.is_dir() and not going():
                bad.append(n); break
            d = here
    return bad


def recase(old, new):
    """只改大小写或写法的改名：从上到下逐层改名，内容原地不动，断在哪一层重跑都认得。"""
    d = home.HOME
    for a, b in zip(old.split("/"), new.split("/")):
        if a != b and a in (there := os.listdir(d)) and b not in there: os.rename(d / a, d / b)
        d = d / b


def prune(name):
    """删掉文件以后空了的目录一起收掉，到 PUBLIC 那一层为止。"""
    d = (home.HOME / name).parent
    while d != home.HOME and d.relative_to(home.HOME).as_posix() not in PUBLIC and d.is_dir() and not any(d.iterdir()): d.rmdir(); d = d.parent


def write(files):
    """名字 → (模式, blob 号) 逐个写进家目录：先写到同步仓库里的临时文件再挪过去，断在哪个文件上都不会留下半个。"""
    part = home.HOME / "data/repos/maxwell.git/pull.part"
    for name, (mode, sha) in files.items():
        data, target = blob(sha), home.HOME / name
        bits = target.stat().st_mode & 0o777 if target.is_file() else 0o644
        part.write_bytes(data); part.chmod(bits | 0o111 if mode == "100755" else bits & ~0o111)
        target.parent.mkdir(parents=True, exist_ok=True); os.replace(part, target)


@alone
def pull(look=False, mine=()):
    """把合进 main 的改动写回家目录。三方比：上次同步的、main 上的、家里的。mine 是两边都改过、点名留家里的。look 只列，什么都不动。"""
    hold, ok, main = held(), approved(), fetch()
    if not main: print("仓库还空着，没有要拿回家的"); return 0
    st = state(main)
    if st.main and not ancestor(st.main, main): print(f"先别拿：main 被倒回或改写过（上次见过的 {st.main[:9]} 不在上面了）。看清楚、处理好了跑 repo.py saw {main[:9]}"); return 1
    now = entries(main)
    if why := unsafe(now): print(f"先别拿，一个都没写：{why}"); return 1
    base, unsure = baseline(st, main)
    had = set(st.have) | {n for n in st.pending if os.path.lexists(home.HOME / n)}  # pending 是上次断在一半时正在写的
    lower = {fold(n): n for n in now}
    moved = {lower[fold(n)]: n for n in base if n not in now and n in had and fold(n) in lower}  # main 上只改了大小写或写法：新名字 → 旧名字
    names = sorted(now.keys() | base.keys() | st.pending.keys() | st.behind | unsure)
    out = outside(names, had, hold, ok)
    at_home = hashed([n for n in names if n not in out and (home.HOME / n).is_file() and not linked(n)])
    skipped = {n for n in out if n in had and base.get(n) != now.get(n)}  # 跳过、main 上又改过的：记成这一版没拿过
    writes, deletes, renames, clash, picked = {}, [], [], [], []
    for n in names:
        if n in out or n in moved.values(): continue
        was = moved.get(n, n)
        theirs, old, here = now.get(n), base.get(was) if was in had else None, at_home.get(was) or at_home.get(n)
        if {n, was} & st.behind or {n, was} & unsure and here != old: old = "没拿过"  # 跳过期间被改过的；基线拿不准、家里又动过的：跟 main 不一样就按两边都改过
        if here in [*st.pending.get(n, ()), *st.pending.get(was, ())]: old = here  # 断在一半时写下去或删掉的，不算家里改的
        if here != old and theirs not in (here, old):  # 两边都改过、改得不一样
            if n not in mine: clash.append(n); continue
            picked.append(n)
        if was != n:  # 名字跟 main：原地改名，内容不动；家里没改过的再写成 main 的
            if here is None: had.add(n); continue  # 旧名字是家里自己删的，新名字也算删了
            renames.append((was, n))
            if here == old and theirs != here: writes[n] = theirs
        elif here != old or theirs == here: continue  # 两边一样，或者只有家里改过、点名留家里的
        elif theirs: writes[n] = theirs
        else: deletes.append(n)
    olds, news = [o for o, _ in renames], [n for _, n in renames]
    busy, extra = blocked([*writes, *news, *picked], [*deletes, *olds], renames), sorted(set(mine) - set(picked))  # 点了名的位置被占着也不能跳过
    listed = lambda got: "\n".join(f"  {public_check.safe(n)}" for n in got)
    if clash or busy or extra:
        print("先别拿，一个都没写。")
        if clash:
            print("这些两边都改过、改得不一样：\n" + "\n".join(f"  {public_check.safe(n)}" + ("" if n in now else "  （main 上删掉了）") for n in clash))
            print(f"main 上那一版这样看：git --git-dir data/repos/maxwell.git show {main[:9]}:路径")
            print("合好了点名重跑：repo.py pull --mine 路径 …，点到名的留家里的，别的照写。整份要 main 那版的，存进家里那个文件就不用点名")
        if busy: print("家里这些位置被别的东西占着，挪开再跑（--mine 跳不过）：\n" + listed(busy))
        if extra: print("--mine 里这些不是两边都改过的，拿掉再跑：\n" + listed(extra))
        return 1
    written = sorted({*writes, *news})
    if look:
        for label, got_ in (("会写", written), ("会删", deletes)):
            tops = collections.Counter(n.split("/")[0] for n in got_)
            print(f"{label} {len(got_)} 个" + (f"（{'、'.join(f'{k} {v}' for k, v in sorted(tops.items()))}）：\n" + listed(got_) if got_ else ""))
        skip_note(out, now)
        print("只看，没写；真拿回家去掉 --look"); return 0
    if writes or deletes or renames:
        home.snap("repo.py pull 之前", [n for n in [*writes, *deletes, *olds] if (home.HOME / n).is_file() and not n.startswith(("docs/", "apps/"))])  # docs 和 apps 太大，历史在仓库里
        for n, v in [*writes.items(), *((n, None) for n in deletes)]: st.pending.setdefault(n, []).append(v)
        save(st)  # 先记下要写什么，断了重跑认得出哪些是写过的
        for o, n in renames: recase(o, n)
        for n in deletes: (home.HOME / n).unlink(); prune(n)
        write(writes)
        done = hashed([n for n in writes if (home.HOME / n).is_file()])
        if wrong := [n for n, v in writes.items() if done.get(n) != v or not exact(n)] + [n for n in deletes if exact(n)] + [n for o, n in renames if exact(o) or not exact(n)]:
            print(f"写完比对有 {len(wrong)} 处对不上，没有记成拿过了，查清楚再重跑：\n" + listed(wrong[:20])); return 1
    present = {n for n in now if n not in out and (home.HOME / n).is_file()}
    waiting = entries(st.head).keys() | entries(st.seen).keys()  # 推了还没合的：家里这时删掉、改名的，合进去以后照样认得是家里动过
    st.have = (had | present) - {n for n in had | set(deletes) if n not in now and not exact(n) and (n in deletes or n not in waiting)}
    st.behind = {n for n in st.behind | skipped if n in out}  # 归同步管的这次都对过了
    st.base = st.last = st.main = main; st.pending = {}
    if (st.head or st.seen) and (st.head and ancestor(st.head, main) or merged_in(states(st.to) if st.to else [], main)): st.head = st.to = st.seen = ""
    save(st)
    print(f"写了 {len(written)} 个、删了 {len(deletes)} 个，逐个比过，跟 main 一致" + (f"（点名留家里的 {len(picked)} 个除外）" if picked else "") if written or deletes or picked else "main 上没有要拿回家的改动")
    if waiting := unmerged(main): print(f"GitHub 上还有没合进 main 的分支：{'、'.join(map(public_check.safe, waiting))}")
    for label, got in (("写了", written), ("删了", deletes), ("留了家里的", picked)):
        if got: print(f"{label}：{'、'.join(map(public_check.safe, got[:10]))}{f' 等 {len(got)} 个' if len(got) > 10 else ''}")
    skip_note(out, now)
    return 0


def skip_note(out, now):
    if skipped := sorted(n for n in out if n in now): print(f"main 上有 {len(skipped)} 个不归同步管（固定规则、扣下名单或忽略规则里的），没碰：{'、'.join(map(public_check.safe, skipped[:10]))}{' 等' if len(skipped) > 10 else ''}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("look"); g = s.add_parser("pull"); g.add_argument("--look", action="store_true", help="只列会写什么、删什么，一个都不动"); c = s.add_parser("saw"); c.add_argument("commit"); q = s.add_parser("push"); q.add_argument("--why", required=True, help="提交说明，写成 type(Topic): 中文摘要;"); q.add_argument("--new", nargs="+", default=[], metavar="文件或目录")
    for x in (g, c): x.add_argument("--mine", nargs="+", default=[], metavar="文件", help="逐个点名：这些用家里的")
    a = p.parse_args()
    sys.exit({"look": lambda: alone(look)().bad, "push": lambda: push(a.why, a.new), "pull": lambda: pull(a.look, a.mine), "saw": lambda: saw(a.commit, a.mine)}[a.cmd]() or 0)
