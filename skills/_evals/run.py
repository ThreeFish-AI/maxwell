"""脚本测试全跑一遍：python3 -I skills/_evals/run.py。一个用例一个进程，本机有几个核就几个一起跑，CI 上开到核数的两倍，只打印没过的。带 --shard k/n 只跑分出来的第 k 份（共 n 份），CI 把三份分给三台机器同时跑。"""
import ast, concurrent.futures, os, pathlib, re, subprocess, sys, time

# 跳过的项数；带 --max-skips N 时，多过 N 的算没过
skips, most = 0, int(sys.argv[sys.argv.index("--max-skips") + 1]) if "--max-skips" in sys.argv else float("inf")
HERE = pathlib.Path(__file__).resolve().parent


def cases(f):
    """f 里要跑的用例「类.方法」：继承 TestCase（直接的，或隔着同一个文件里别的类）的类，方法连父类的一起算。"""
    known, got = {"TestCase": set(), "unittest.TestCase": set()}, []
    for c in ast.parse(f.read_text()).body:
        if isinstance(c, ast.ClassDef) and (bases := [known[b] for b in map(ast.unparse, c.bases) if b in known]):
            known[c.name] = set().union(*bases, (n.name for n in c.body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")))
            got += [f"{c.name}.{n}" for n in sorted(known[c.name])]
    return got


jobs = [(f, c) for f in sorted(HERE.glob("test_*.py")) for c in cases(f)]
# --shard k/n 只跑第 k 份（共 n 份）；份号写错了就退，不悄悄全跑
part = None
if "--shard" in sys.argv:
    try: k, n = map(int, sys.argv[sys.argv.index("--shard") + 1].split("/")); part = (k - 1, n) if 1 <= k <= n else None
    except (IndexError, ValueError): pass
    if part is None: print("用法：--shard k/n，k 从 1 数到 n，比如 --shard 2/3", file=sys.stderr); sys.exit(2)
run = lambda j: (j, time.time(), subprocess.run([sys.executable, "-I", str(j[0]), j[1]], capture_output=True, text=True, timeout=600))
def missed(jobs):
    """源码里写了 test_、却没收进 jobs 的用例，和重名盖掉前一个的用例、顶层类。jobs 里的名字是类名或「类.方法」，同一个文件里的父类跟着算收到。
    只认本文件里写的 def 和本文件里的父类。"""
    import ast, collections  # 不改上面的 import 行，#12 也在改它
    def written(node, cls=""):  # 同步、异步都算；函数里面嵌的不算
        for n in ast.iter_child_nodes(node):
            if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)): yield from written(n, n.name if isinstance(n, ast.ClassDef) else cls)
            elif n.name.startswith("test_"): yield cls, n.name
    lost = []
    for f in sorted(HERE.glob("test_*.py")):
        tree = ast.parse(f.read_text())
        parents = {c.name: [ast.unparse(b) for b in c.bases] for c in ast.walk(tree) if isinstance(c, ast.ClassDef)}
        def family(c, seen=()): return [c, *(k for b in parents.get(c, []) if b not in seen for k in family(b, (*seen, c)))]
        got = {(k, m) for g, name in jobs if g == f for cls, _, m in [name.partition(".")] for k in family(cls)}
        tests = list(written(tree))
        lost += [f"{f.name}  {cls}.{m}".replace("  .", "  ") for cls, m in tests if (cls, m) not in got and (cls, "") not in got]
        for names in (map(".".join, tests), (c.name for c in tree.body if isinstance(c, ast.ClassDef))):
            lost += [f"{f.name}  {n.lstrip('.')} 重名" for n, k in collections.Counter(names).items() if k > 1]
    return lost
if "--max-skips" in sys.argv:
    lost = missed(jobs); print(f"对数：源码里没收进来的用例 {len(lost)} 个", flush=True)
    if lost: sys.exit("\n".join(["这些不会跑，算没过：", *lost]))
# 分份照秒数配：重的先挑眼下最空的一份，份里也重的排前面，尾巴短。表里是 2027-01-01 在 12 个并发的本机上量的，表里没有的按 USUAL 算，一样重的照顺序轮着分。
# 加了慢的用例，照日志里「这份最慢的 15 条」补表；改名了的按没量过的算，分不匀也只是一份多跑十几秒
USUAL, HEAVY = 3.1, {
    "test_arsenal.py": {"Wiring.test_清单8_弄坏一条就红_点的是那一个_跑不完掐得掉": 17,
        "Wiring.test_清单8_谁弄坏的谁那个PR就红_断链_name改错_自检碰不到的脚本语法错": 24},
    "test_flow.py": {"Tests.test_清单2_旧代码上到点被掐_不算红过": 11, "Tests.test_清单2_旧代码上命令找不到_不算红过": 11,
        "Tests.test_清单5_干净目录缺依赖_说的是环境": 10, "Tests.test_清单6_怎么结束都收拾干净": 10, "Walls.test_护标准答案_别的归worker": 13,
        "Rounds.test_清单21_同一份评过几次认最后一次": 11},
    "test_report.py": {"Checks.test_清单3_草稿写坏了说清是哪里": 11, "Windows.test_清单4_周报填到一半_另要一份_两份都存得下_立的计划下一份都问": 13,
        "Blind.test_清单6_GitHub读不到_说清报错_隔天补回来": 11, "Blind.test_清单6_名单读不到_不当成没有PR": 10,
        "Local.test_清单9_不进公开仓库_留底里有": 12},
    "test_scripts.py": {"Loop.test_新加的配置和藏起来的改动_都算动了受保护文件": 14, "Loop.test_有依赖目录时说一声没查": 13,
        "Loop.test_隔离设置被动过就作废_没有记录的只提醒": 11, "Repo.test_PDF两种读法里行号列号长度都一样的两处_各认各的": 15,
        "Repo.test_上次推过的原样不再扫_规则或词表一变就全部重扫": 17, "Repo.test_别人在GitHub上改过就停_看过才往下走": 13,
        "Repo.test_新文件单独列出_点到名才推": 12, "Repo.test_有命中就不推_扫描器自己也不例外": 11,
        "Repo.test_看过的命中按整行登记才放行_文件一变又拦_别的种类登记了也不放": 13, "Repo.test_语料库的PDF链接放行_批注附件表单和查不成的拦下": 38,
        "Repo.test_语料库里的图和PDF里的图放行_别处和读不出字的照旧拦": 19, "Repo.test_超过200页的新目录_两份名单都没写就停": 23, "Scan.test_中英文混排也扫得到": 12,
        "Scan.test_推送前一个提交一个提交地看_藏不住": 14, "Scan.test_整段历史_换了词表规则或脚本_记过的作废": 57,
        "Scan.test_整段历史_有过命中的仓库又有新提交_重跑照样点名": 21, "Scan.test_整段历史从头看_先认对照的key_名单空了要停": 19,
        "Scan.test_整段历史扫完一个记一个_停了接着来": 26, "Scan.test_每周只报新推送的_分支tag和PR都看_新仓库从头看_fork只看多出来的_断了下次重看": 17},
    "test_small_fixes.py": {"Marks.test_写中的_只提交_只并基线_改了又改回来_都不算修了": 23, "Marks.test_写高的_同一份评两次_后一次干净_没改也不算修了": 11,
        "Marks.test_同一轮评两次序号接着编_标了修了的内容要改过再评": 16, "Marks.test_哪一轮的必改没标都一直挡着_后一轮评审干净也一样": 12,
        "Verdict.test_since_patch只有评审以后的改动": 12, "Verdict.test_写中的评一轮_改完不用再评": 13, "Base.test_从更早的提交切的分支要先并基线": 13,
        "Mentions.test_仓库外像是自己写出去的要人定_别的记内容_没记的打出来": 13, "Mentions.test_清单是现算的要停_开口说别的不护才立": 24,
        "Mentions.test_软链_指到的文件和中间经过的都护上": 24, "Stale.test_动一个字就要重判": 16, "Stale.test_并进基线后自己的改动变了要重评": 41,
        "Stale.test_并进基线要重判_自己的改动没变就沿用评审": 15, "Stale.test_缓存和临时目录里的不算": 10, "Unsaved.test_以前几轮验收生成的没人动过就不算": 18,
        "Unsaved.test_子模块里没提交的也算": 34, "Unsaved.test_忽略目录里夹着受管文件_剩下的按目录折": 13,
        "Unsaved.test_新文件_暂存的_删掉的_改权限的_嵌套仓库都算": 65, "Unsaved.test_每次验收都改同一个受管文件_提示像是验收生成的": 13,
        "Unsaved.test_没提交的修复不算达标": 12, "Unsaved.test_点名那一行没忽略的在前_忽略目录折成一项": 11, "Unsaved.test_稀疏检出里没放出来的文件不算没提交": 12,
        "Unsaved.test_验收自己生成的新文件不算": 11, "Unsaved.test_验收跑着的时候多了提交或改了文件要重判": 38,
        "Unsaved.test_验收途中冒出来的没跟踪和忽略的单列一行": 25, "Unsaved.test_验收途中只_git_add_的要重判": 11, "Recheck.test_只放宽的不用重判": 11,
        "Recheck.test_换过验收文件要重新判红": 23, "Extra.test_假的缓存不影响结果": 11, "Extra.test_新加的配置作废_原有的改了不算": 21,
        "Signing.test_开着坏掉的提交签名_巡检自测照样过": 43},
    "test_sync.py": {"Push.test_固定规则和gitignore对得上": 11, "Push.test_图和PDF和大文件照旧拦_放行名单按blob记_内容一变重看": 29,
        "Gate.test_第一次以后_新增和改过的都要点名_别处照旧": 19, "Home.test_分支上别人加的本机没有_认过以后原样带着": 14, "Home.test_断在一半_不让推_重跑接得上": 13,
        "Home.test_没拿回家之前_推送不把它们从仓库里删掉": 11, "Home.test_清单6_法器从main拉回家_马上看要推0份_跑过以后还是0份": 19,
        "Home.test_第一次拿docs和apps_拿回来以后改了能推": 19, "Home.test_软链和撞名和往外跳的_停": 17,
        "Home.test_远端删掉的_家里没改过就删_改过就停_删之前留底": 11, "Kept.test_PR关了没合_saw只认状态_main上的还得pull": 20,
        "Kept.test_main上撤掉过合过的改动以后才合PR_拿回家要主人定": 17, "Kept.test_main上有别人的改动_只让跑pull": 14,
        "Kept.test_main倒回又关了PR_别人改回的跟倒回后的main一样_saw照样点名": 19, "Kept.test_main合进了PR分支_没拿回家不许接着推": 16,
        "Kept.test_main撤掉过提交_开着的分支还带着_先关PR才认": 19, "Kept.test_main被倒回又往前走_saw退到分叉点": 13,
        "Kept.test_pull冲突_合好点名_别的照写": 15, "Kept.test_倒回以后别人又加了一笔再合掉_撤回过的照样要问": 17,
        "Kept.test_关过PR又开着一个_saw认过接着推": 11, "Kept.test_关过几次跟着分支走_换了分支重新数": 11,
        "Kept.test_分支倒回不加东西就合掉_推过的拿不准_不推回去": 22, "Kept.test_分支倒回到起点又关了PR_main往前走过_saw照样点名": 24,
        "Kept.test_分支合掉以后家里改我们没碰过的文件_不算两边都改过": 15, "Kept.test_分支没了_saw以后main上的还得pull": 11,
        "Kept.test_分支被倒回_saw认过接着推_别人那一版还要点名": 16, "Kept.test_分支里合进过main_先pull才认得分支上的改动": 11,
        "Kept.test_别人只把main合进分支_不算别人的改动": 13, "Kept.test_别人在我们分支上改的_saw要逐个点名才算用家里的": 19,
        "Kept.test_别人把main合进分支时去掉了我们的_push停": 16, "Kept.test_只在旧分支上的文件_新分支从没碰过_不算别人改的": 17,
        "Kept.test_合过的内容不在main上了_saw认过另开分支": 14, "Kept.test_家里跟着main改过了_基线拿不准也直接拿": 10,
        "Kept.test_换了分支_新分支上撤回删掉的要问": 39, "Kept.test_换了分支_新分支没碰过认下的文件_照推": 17,
        "Kept.test_推过的在合掉时没进main_main也改过同一个文件_pull要问": 43, "Kept.test_没点头的语料被别人在分支上改过_没有要推的不算看过_点了头要问": 11,
        "Kept.test_第二笔把第一笔撤回_倒回到第一笔再合掉_pull要问": 34, "Kept.test_网页上解冲突选了main那版_拿回家按两边都改过": 12,
        "Kept.test_网页上解过冲突_没拿回家不许接着推": 12, "Kept.test_认过的分支关了_又认另一条_合掉又被撤销就要问": 16,
        "Kept.test_认过的分支关了_同样的改动又在另一条分支上_要问": 14, "KeptSquashed.test_PR关了没合_saw只认状态_main上的还得pull": 11,
        "KeptSquashed.test_main倒回又关了PR_别人改回的跟倒回后的main一样_saw照样点名": 13, "KeptSquashed.test_main合进了PR分支_没拿回家不许接着推": 10,
        "KeptSquashed.test_main撤掉过提交_开着的分支还带着_先关PR才认": 16, "KeptSquashed.test_pull冲突_合好点名_别的照写": 14,
        "KeptSquashed.test_pull断在一半_重跑拿完再推": 10, "KeptSquashed.test_位置被别的东西占着_不能点名跳过": 11,
        "KeptSquashed.test_倒回以后别人又加了一笔再合掉_撤回过的照样要问": 19, "KeptSquashed.test_倒回掉的那笔main上本来就有了_家里又改_不问": 12,
        "KeptSquashed.test_关过PR又开着一个_saw认过接着推": 14, "KeptSquashed.test_关过几次跟着分支走_换了分支重新数": 14,
        "KeptSquashed.test_分支倒回不加东西就合掉_推过的拿不准_不推回去": 26, "KeptSquashed.test_分支倒回到起点又关了PR_main往前走过_saw照样点名": 25,
        "KeptSquashed.test_分支合掉以后家里改我们没碰过的文件_不算两边都改过": 16, "KeptSquashed.test_分支合进了main带来的没点头语料_不挡记看过_倒回了要问": 10,
        "KeptSquashed.test_分支没了_saw以后main上的还得pull": 12, "KeptSquashed.test_分支被倒回_saw认过接着推_别人那一版还要点名": 17,
        "KeptSquashed.test_分支里合进过main_先pull才认得分支上的改动": 12, "KeptSquashed.test_别人只把main合进分支_不算别人的改动": 13,
        "KeptSquashed.test_别人在我们分支上改的_saw要逐个点名才算用家里的": 18, "KeptSquashed.test_别人把main合进分支时去掉了我们的_push停": 16,
        "KeptSquashed.test_只在旧分支上的文件_新分支从没碰过_不算别人改的": 17, "KeptSquashed.test_合过的内容不在main上了_saw认过另开分支": 13,
        "KeptSquashed.test_换了分支_新分支上撤回删掉的要问": 41, "KeptSquashed.test_换了分支_新分支没碰过认下的文件_照推": 17,
        "KeptSquashed.test_推过的在合掉时没进main_main也改过同一个文件_pull要问": 47,
        "KeptSquashed.test_没点头的语料被别人在分支上改过_没有要推的不算看过_点了头要问": 11, "KeptSquashed.test_第二笔把第一笔撤回_倒回到第一笔再合掉_pull要问": 37,
        "KeptSquashed.test_网页上解冲突选了main那版_拿回家按两边都改过": 12, "KeptSquashed.test_网页上解过冲突_没拿回家不许接着推": 12,
        "KeptSquashed.test_认过的分支关了_又认另一条_合掉又被撤销就要问": 20, "KeptSquashed.test_认过的分支关了_同样的改动又在另一条分支上_要问": 16,
        "Published.test_main上原样公开的不挡_改过就照扫": 12, "Published.test_书比对也一样_main上原样的只打出来_改过就拦": 11,
        "Sneaky.test_名字像公开文件的新文件_密钥和抄书照拦": 11, "Remote.test_PR关掉以后拿回家_照样停": 10, "Remote.test_PR关掉没合_停_看过了另开分支": 11,
        "Remote.test_冲突里data和MEMORY的新内容照样要点名": 16, "Remote.test_冲突里家里删掉的_合并时一起删": 14, "Remote.test_分支没了又没合_停": 11,
        "Remote.test_别人在我们的分支上提交_停_看过才走": 13, "Remote.test_合掉了_合并提交和压成一个都接着走_不算别人改的": 23,
        "Remote.test_合掉以后家里又改过_拿回家不算冲突": 22, "Remote.test_合过的PR分支没删_main被倒回_停": 12,
        "Remote.test_合进main又改回去_看得出来": 20, "Remote.test_同一分支关过PR又开着一个_也停_看过一次就接着推": 14,
        "Remote.test_开着PR的分支被倒回_停_看过才接着推": 15, "Remote.test_拿回家以后分支跟main冲突_照家里的做合并提交_PR合得了": 13,
        "Remote.test_拿回家以后接着推_分支里合进main_PR只剩自己的改动": 11, "Remote.test_老版本的同步记录接得上": 13,
        "Names.test_main上已有的文件名撞上新加的项目名_只打出来不挡": 13, "Exits.test_main上有写不进家里的东西_main改好以后拿回家接着推": 35,
        "Exits.test_main倒回和PR关了_分支没了和倒回_saw认了接着推_压成一个": 37, "Exits.test_main倒回和PR关了_分支没了和倒回_saw认了接着推_合并提交": 37,
        "Exits.test_扫到和扣下过一字不差_改掉或拿走以后推上去的不带它": 26, "Exits.test_清点名单_名单里找不到_没点名_反斜杠_照提示办完合进main": 24,
        "Masked.test_别的几种停下和清单_名字带项目名也打码": 20, "Masked.test_名字命中的文件_整段输出哪儿都不带原字": 19,
        "Again.test_PR合了以后saw认别的_合掉的分支还记得": 12, "Again.test_saw忘掉分支之前_倒回和分支没了_别人在分支上改过删过的先点名": 46,
        "Again.test_saw忘掉分支之前_关了和倒回_别人在分支上改过删过的先点名": 43, "Again.test_分支上别人删了_家里只改了大小写_saw要点名": 26,
        "Again.test_分支上撤回_saw点名用家里的_合进main是家里的": 23, "Again.test_分支上撤回_停下以后照提示合进main再拿_撤掉的不回来": 43,
        "Again.test_分支上撤回又合了_main写回撤回的那版_不悄悄压掉": 20, "Again.test_分支改写过才合掉_推过的拿不准_要主人定": 27,
        "Again.test_分支没合进main_look和pull都说出来": 24, "Again.test_只改大小写_家里没推的改动哪一步断了都还在": 20,
        "Again.test_合掉A_B开着_撤销A再关B_照提示做完A不回来": 16, "Again.test_合掉又撤销掉_家里那版不当别人没看过": 10,
        "Again.test_推了还没合的新文件家里删掉_中间pull过_合进去不写回来": 14, "Again.test_自己撤回过的那版_别人写回main_拿得回来": 13,
        "Again.test_自己的PR合掉以后连推两次_只要求pull一次": 11},
}
def seconds(j): return HEAVY.get(j[0].name, {}).get(j[1], USUAL)
def split(jobs, n):
    load, out = [0] * n, [[] for _ in range(n)]
    for j in sorted(jobs, key=lambda j: -seconds(j)):
        i = load.index(min(load)); out[i].append(j); load[i] += seconds(j)
    return out
t, total, bad = time.time(), 0, 0
todo = jobs
if part: todo = split(jobs, part[1])[part[0]]; print(f"第 {part[0] + 1}/{part[1]} 份，{len(todo)} 条", flush=True)
slow = []  # 这份里各条用了几秒
# 用例大半时间在等自己起的子进程，并发比核多才喂得饱：CI 的 macOS 机器 3 个核、上面给的是 cpu_count=6，6 个并发时「脚本测试」一步 485 秒，12 个 348 秒。再多不见效（四倍 359 秒），还会把量时间的几条用例挤红，别往上加
with concurrent.futures.ThreadPoolExecutor((os.cpu_count() or 4) * (2 if os.environ.get("GITHUB_ACTIONS") == "true" else 1)) as ex:
    for (f, c), t0, r in ex.map(run, todo):
        slow.append((time.time() - t0, f.name, c))
        n = re.search(r"Ran (\d+) test", r.stderr); total += int(n[1]) if n else 0
        if k := re.search(r"(?m)^(?:OK|FAILED) \([^)]*skipped=(\d+)", r.stderr):  # 只有跳过了才重跑一遍带名字的
            skips += int(k[1]); v = subprocess.run([sys.executable, "-I", str(f), c, "-v"], capture_output=True, text=True, timeout=600).stderr
            print(f"跳过  {f.name} {c}\n" + "\n".join(re.findall(r"(?m)^(?:test\S* \(.*\)\n)?.*\.\.\. skipped .*$", v)))
            if skips > most: bad += 1; print(f"累计跳过 {skips} 项，多过允许的 {most} 项")
        print("".join(re.findall(r"(?m)^法器 .*\n", r.stderr)), end="")  # 哪个法器跑了整套、哪个没跑，test_arsenal.py 写在这里
        if r.returncode or not n: bad += 1; print(f"没过  {f.name} {c}\n{r.stderr[-1500:]}")
if part: print("这份最慢的 15 条：" + "，".join(f"{f} {c} {s:.0f} 秒" for s, f, c in sorted(slow, reverse=True)[:15]))
print(f"{total} 项，{bad} 项没过，{time.time() - t:.0f} 秒")
sys.exit(bool(bad))
