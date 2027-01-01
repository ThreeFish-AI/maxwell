# ci-slow 交付报告：脚本测试提速

**结论先行。** 契约五条里前四条实测过了，第五条没到：PR 自己那次 CI 上「脚本测试」一步 **417 秒**（上限 300 秒）；同一个头手动开的另一次 342 秒，是最近的一次，差 42 秒；返工以后现在的头 `f4976c9` 那次 384 秒。分支 `ci-slow`，头 `f4976c9`（盲审打回的两处已在 `7f00af2` 改掉），PR [#29](https://github.com/ThreeFish-AI/maxwell/pull/29)（base `main`），检查全绿，没合并。

## 1. 契约五条对照

| 条 | 要求 | 实测 | 在哪量的 |
| --- | --- | --- | --- |
| 1 | git 进程数不超过 37118 | 28555 个（基线 74236，降到 38%） | 验收命令，头 `f4976c9` |
| 2 | 用例一个不少 | 646 条（基线 640，加 main 中途合进来的 6 条），少 0 条 | 同上 |
| 3 | 没有新增跳过 | 跳过的写法 3 处，跟基线一样；646 条全过 | 同上；CI 上 `--max-skips 0` 全绿 |
| 4 | 断言没删 | 1807 处（基线 1778，多的是那 6 条新用例里的），验收命令判「没放宽」过 | 同上 |
| 5 | CI 上「脚本测试」一步 300 秒以内 | **没到**：PR 那次 417 秒（[52625315564](https://github.com/ThreeFish-AI/maxwell/actions/runs/52625315564)）；同一个头手动开的另一次 342 秒（[52628030606](https://github.com/ThreeFish-AI/maxwell/actions/runs/52628030606)），是最近的一次，差 42 秒；现在的头 `f4976c9` 那次 384 秒（[52636753845](https://github.com/ThreeFish-AI/maxwell/actions/runs/52636753845)） | `check.py --run` 读的 |

## 2. 改了什么，为什么

慢的根子是 [repo.py](../skills/internalization/scripts/repo.py) 一条命令里逐个问 git：`test_sync.py` 一个文件起了 59301 个，占全套八成。按起 git 进程最多的路排，改了三处。

**一、`repo.py` 逐个问 git（`test_sync.py` 59301 → 约 2 万个）。** 抽 31 条用例按调用者数进程：

| 路 | 原来 | 现在 | 31 条里 |
| --- | --- | --- | --- |
| `ref()` 读一个 ref | 一个 `rev-parse` | `for-each-ref` 一次读全 `refs/sync/` 和 `refs/remotes/`，`fetch()`、`save()` 动过跟着改 | 2447 → 18 |
| `entries()` 列一个提交的文件 | 一个 `ls-tree -r` | 常驻一个 `cat-file --batch`，自己拆原始的树，一层一层问；一条命令里读过的树不再读 | 1920 → 0 |
| `save()` | 五个 `update-ref` | 一次 `update-ref --stdin` | 760 → 152 |
| `ancestor()`、`merge-base` | 两个 `rev-parse` 加一个 `merge-base` | 认提交号问常驻的那个；同一个提交不问；只认对象号的 `merge-base`、`rev-list`、`diff-tree` 问过就记着 | 490 → 250 |
| `look()` 列新加、去掉、改过的 | 三个 `diff --name-only`，另起进程取树号 | 一次 `diff --name-status -z` 分三堆；树没变就不比 | 364 → 84 |
| `scan()`、`unlisted()`、`write()`、`clone()` 读 blob | 每份起一个 `cat-file blob` | 都问常驻的那个；文件多大在 `hash-object` 那步顺手记下 | 626 → 0 |
| `push()`、`unmerged()` 等处的 `for-each-ref` | 各起一个 | 从一次读全的那份里取 | 49 → 0 |

**二、`test_sync.py` 的助手做一次提交起六七个进程（约 2 万 → 15851 个）。** `seed()`、`commit()` 改成一次 `git fast-import`；分支头直接读 `refs/heads` 下的文件；`merge()` 里两次 `update-ref` 并成一次。断言、用例、跳过没动。

**三、CI 上并发不够。** 用例大半时间在等自己起的子进程，CI 的 macOS 机器 3 个核、上面给的是 `cpu_count=6`。[run.py](../skills/_evals/run.py) 在 CI 上开到核数的两倍，本机照旧。四倍试过不行：359 秒、370 秒，不比两倍快，还把两条量时间的用例挤红了。一个用例一个进程、600 秒超时、`--max-skips` 的判定没动。

**四、盲审打回的两处（`7f00af2`）。** `merge()` 就地改 `entries()` 回来的字典，`alone` 里 `entries()` 回的是记下的那一本，改过以后同一条命令里再读这棵树，读到的就是改过的；现在一条命令只调一回 `where()`，没出事，改成先拷一份再改。`alone()` 开头只清了 `asked`、没置空 `refs`，靠的是每个命令都先 `fetch()`，开头一并置空。核过的办法：借 `test_sync.py` 的夹具走一遍「分支开着 PR、main 改了同一个文件、家里也改了」的冲突合并，在 `merge()` 里偷看记下的那本，再绕开它现读原树。改之前，记下的那本里 `docs/Wicker.md` 是家里的版本（blob `ef9562` 开头），原树里是带冲突标记的那份（`9160ed` 开头），两边不一样；进 `alone` 时 `refs` 是上一条命令留下的 7 条。改以后两边一样、`refs` 是空的；退出码、打印的话、分支上的文件、main 上和家里那个文件，前后一样。脚本是 [rework-check.py](ci-slow-evidence/rework-check.py)，两份输出是 [rework-before.json](ci-slow-evidence/rework-before.json) 和 [rework-after.json](ci-slow-evidence/rework-after.json)。

PR 里的提交：`dbbdfad`（repo.py）、`c437a7e`（test_sync.py）、`326118e` 加 `e50c656`（run.py 四倍再收回两倍）、`934feba` 加 `956cc85`（踩坑记录 I-281 撞号顺延成 I-286）、`7f00af2`（盲审打回的两处）、`35536dd`（I-286 补两条防范），另有四个合 main 的提交。

## 3. 本机前后两张表

带垫片量、同时跑 4 个。分文件的数在 `c98b79e` 上逐用例量过（`check.py --time`），`d4519ae` 和最终头 `f4976c9` 上整跑的合计放在最后两行：

| 文件 | 用例 | git 进程 | 秒 |
| --- | --- | --- | --- |
| `test_sync.py` | 182 | 59301 → 15851 | 2922 → 1035 |
| `test_small_fixes.py` | 105 | 8416 → 8416 | 541 → 359 |
| `test_scripts.py` | 256 | 6222 → 3886 | 771 → 421 |
| 其余 5 个文件 | 97 | 297 → 297 | 83 → 41 |
| 基线那 640 条合计 | 640 | 74236 → 28450 | 4317 → 1856 |
| main 中途加的 6 条（#25） | 6 | 105 | 8 |
| 头 `d4519ae` 整跑 | 646 | 28555 | 1863（墙钟 471 秒） |
| 最终头 `f4976c9` 整跑 | 646 | 28555 | 2184（墙钟 551 秒） |

逐用例的秒数和 git 进程数在 [time-after.json](ci-slow-evidence/time-after.json)（`check.py --time` 在 `c98b79e` 上的输出，646 条），基线的逐用例数在验收脚本自己的 `baseline.json` 里；上一节按调用者数的那两份在 [where-base.json](ci-slow-evidence/where-base.json) 和 [where-now.json](ci-slow-evidence/where-now.json)（抽的一批用例，合计 9043 → 2401 个）。

秒数只给人看：基线量的时候机器负载 10 到 14，这回 4 到 5，没动过的 `test_small_fixes.py` 秒数也降了，那是机器闲了。最终头那回起一个 git 进程要 9.9 毫秒（`d4519ae` 那回 6.9 毫秒），机器那会儿慢，秒数高出一截，git 进程数一个不差。最慢的几条：`Again.test_分支上撤回_…` 1516 → 405 个、63.9 → 22.8 秒；`Kept.test_换了分支_…` 1058 → 257 个、40.8 → 15.2 秒。

## 4. CI 上实测

| 跑的是什么 | 并发 | 「脚本测试」 | 运行 |
| --- | --- | --- | --- |
| main（`f26406f`） | 6 | 652 秒；PR #23 那次 815 秒 | [52522918297](https://github.com/ThreeFish-AI/maxwell/actions/runs/52522918297)、[52520299170](https://github.com/ThreeFish-AI/maxwell/actions/runs/52520299170) |
| 什么用例都不做（正文换成 pass 的探针） | 6 | 66 秒：640 个进程光启动、导入就要这么多 | [52596295322](https://github.com/ThreeFish-AI/maxwell/actions/runs/52596295322) |
| 只改 `repo.py`、`test_sync.py`（`c437a7e`） | 6 | 485 秒，全绿 | [52599518717](https://github.com/ThreeFish-AI/maxwell/actions/runs/52599518717) |
| 合了 main、并发两倍（探针 `aec053c`，分支已删） | 12 | 348 秒，全绿 | [52616206984](https://github.com/ThreeFish-AI/maxwell/actions/runs/52616206984) |
| 并发四倍（`a793cdb`） | 24 | 359 秒、370 秒，两次都红 2 项 | [52622367484](https://github.com/ThreeFish-AI/maxwell/actions/runs/52622367484)、[52623609786](https://github.com/ThreeFish-AI/maxwell/actions/runs/52623609786) |
| **PR #29 自己那次（`d4519ae`）** | 12 | **417 秒，全绿** | [52625315564](https://github.com/ThreeFish-AI/maxwell/actions/runs/52625315564) |
| 这个分支手动开的一次（`d4519ae`） | 12 | 342 秒，这一步过；那次运行整次不算绿（「转换程序·测试 (macos-26)」在 macOS 队列里排了 15 分钟被取消，跟这次改动无关） | [52628030606](https://github.com/ThreeFish-AI/maxwell/actions/runs/52628030606) |
| **改了打回的两处、并了 main 以后（`f4976c9`，现在的头）** | 12 | **384 秒，全绿** | [52636753845](https://github.com/ThreeFish-AI/maxwell/actions/runs/52636753845) |

四倍红的两条：`Scan.test_二十万字的单行两秒内扫完_known里不存整行` 断言小于 2 秒，实测 2.15 秒；`Brief.test_核对装好的工具时_它自己的git设置带的命令伤不到外面` 里沙箱中的 git 超过 60 秒的超时。断言不能动，并发停在两倍。

另有 5 次探针和手动运行在 macOS 队列里排了十几二十分钟被取消（52605446146、52607382706、52617979873、52618009377、52624958562），18 个并发那一档没量到。

## 5. `repo.py` 行为没变的依据

- 验收命令五条全过，退出 0；`skills/_evals/` 里断言、用例、跳过一条没动。
- 直接对着输出原话和退出码的是 `test_sync.py` 的 182 条（`stop()`、`ok()` 逐句 `assertIn` 的 `Remote`、`Exits`、`Again`、`Gate`、`Kept`、`KeptSquashed`，软链、撞名、往外跳的 `Home`，中途停下再重跑要接得上的 `Slips`），全过。
- 新旧写法逐个对过：本仓库 121 个提交（含空树）上 `entries()` 连次序一样、`tree_of()` 跟 `rev-parse ^{tree}` 一样；122 对提交上 `look()` 的新加、去掉、改过三堆跟三次 `--diff-filter` 一样。
- 边角照原来的样子对齐：短号、分支名进来照 `rev-parse x^{commit}` 换成全号；`merge-base(X, X)` 在 X 不是提交时照旧报错停；大小只对普通文件取 `stat`，软链现读 blob 来量；不经 `alone` 直接调时记忆不跨命令，换了家目录常驻的 `cat-file` 重起。

## 6. 没动的，和离 300 秒还差什么

PR 那次 417 秒，离 300 差 117 秒；同一个头手动开的一次 342 秒，差 42 秒；现在的头 `f4976c9` 那次 384 秒，差 84 秒。并发这条路走到头了：24 个并发不比 12 个快，还红。剩下的是实打实的 CPU，下面四块都没动：

- **`skills/action/scripts/loop.py` 起的 10043 个**（`test_small_fixes.py` 8416、`test_scripts.py::Loop` 1627），占剩下 28555 个的 35%。它读的是随时会变的工作目录，一次判定约 56 个 git，没敢改。要往下走这是最大的一块。
- **`repo.py` 省不掉的**：每条命令开头一次 `git fetch`（本机 260 毫秒上下）、每次 `push`（约 440 毫秒）。抽样 37 条，它俩占等 git 子进程时间的一半（57.8 秒里的 29.2 秒）。git 自己在里面还起 `upload-pack`、`pack-objects`、自动维护，不走 `PATH`，垫片数不到：同一条重用例垫片记 256 个，按 `GIT_TRACE2_EVENT` 数是 378 个。所以进程数降了六成多，秒数只降两三成。试过往测试环境里塞 `maintenance.auto=false`、`gc.auto=0` 关掉自动维护，四轮交替量没差别（墙钟中位都是 10.5 秒，CPU 都是 9.4 秒），没用上。
- **不靠 git 慢的三条**，都在 `public_check.py` 里，按约定没动：`Older.test_main现行规则命中的一处不少` 23.3 秒、`Older.test_家目录里的文件旧版命中的一处不少` 21.6 秒，一条的 19 秒里 9 秒是把语料 PDF 整份喂给 pdftotext（Python 3.15 的 `subprocess.run` 一小块一小块地写 stdin，60 万次 select 加 write），7 秒是新旧两套正则各扫一遍；`Scan.test_整段历史_…` 22.6 秒、352 个 git，是 9 次 `public_check.py --history` 子进程。
- **640 个进程各自起解释器、导入**：本机量，每个进程到「找用例」要 0.33 到 0.62 秒，导入散在 190 到 240 个模块里（`unittest.mock` 连 `asyncio` 40 到 50 毫秒，其余是 `web`、`intake`、`kb`、`public_check` 各几十毫秒加零碎的标准库），没有单个大头；在 CI 上合起来就是那 66 秒。要省只能让 `run.py` 先导入再 fork 出子进程，子进程就不是干净的解释器了，没做。

## 7. 没把握的

- CI 秒数噪声大：同一份代码 main 上 652 秒、PR #23 上 815 秒；同样 12 个并发量了四次：348、342、417、384 秒。两倍并发比 6 个并发快多少，只有 485 秒对这四个，把握不大，但方向是一致的。
- 两倍并发下两条量时间的用例余量变小了：前一条本机单跑 0.07 秒，后一条 0.4 到 0.9 秒；12 个并发跑了四次，这两条都过，没量过它们这时在 CI 上各要几秒。以后再有量时间的用例，并发往上加之前先看它。
- `update-ref --stdin` 一次送五个，真出错时 git 报错的原文跟逐个起时不完全一样，平时走不到。
- 要扫的文件在 `hash-object` 和取大小之间被人改了的话，大小会差一点；原来读的是 blob 自己的大小。
- 常驻 `cat-file` 启动以后仓库被重新打包它会认不出挪了地方的对象，现在的办法是取不到就重起再问一回；这条是推演出来的，没有真触发过。
- 跟 main 合了四次（`c98b79e`、`a793cdb`、`d4519ae`、`f4976c9`），前三次踩坑记录都撞在同一处，第四次（#24 进来）没冲突，I-282 自动排到了 I-286 前面。PR #27 合进来时 `issue.md` 还会再撞一次号，I-284、I-285 是它的，I-286 是这条。

## 8. 证据和验收命令前后两次的输出

命令：`python3 -B /Users/cm.huang/.orca/bots/attention/data/checks/ci-slow/check.py`，在仓库根目录跑。完整原文（含最慢的 20 条）在 [accept-before.txt](ci-slow-evidence/accept-before.txt) 和 [accept-after.txt](ci-slow-evidence/accept-after.txt)。

动手前（`f26406f`，没改动，应该不过）：

```text
640 个用例，合计 3510.8 秒，git 进程 74236 个，没过 0 个，墙钟 891 秒
1 用例没少：过
  新加 0 个
2 没放宽：过
  跳过的写法 3 处，断言 1778 处
3 全过：过
4 真变快了：没过：全部用例起的 git 进程加起来 74236 个，超过基线 74236 个的一半 37118 个，没有变快
  全部秒数：基线 4317.0，现在 3510.8（带着垫片量的，只给人看，不参与判过没过）
  git 进程数：基线 74236，现在 74236
  用例数：基线 640，现在 640；起过 git 进程的：基线 360 个，现在 360 个
  起一个 git 进程：量基线时 8.4 毫秒，现在 8.8 毫秒（只作提示）
  负载（1 分钟平均，开头和收尾各量一次）：量基线时 [10.4, 9.1]，现在 [5.1, 5.1]
  在 HEAD 上带着垫片跑了一遍，同时 4 个
5 只动该动的：没过：基线到 HEAD 没有改动，该改了再验
python3 -B /Users/cm.huang/.orca/bots/attention/data/checks/ci-slow/check.py  621.12s user 745.91s system 152% cpu 14:59.08 total
exit=1
```

交活时（`d4519ae`）：

```text
646 个用例，合计 1863.4 秒，git 进程 28555 个，没过 0 个，墙钟 471 秒
1 用例没少：过
  新加 6 个
2 没放宽：过
  跳过的写法 3 处，断言 1807 处
3 全过：过
4 真变快了：过
  全部秒数：基线 4317.0，现在 1863.4（带着垫片量的，只给人看，不参与判过没过）
  git 进程数：基线 74236，现在 28555
  用例数：基线 640，现在 646；起过 git 进程的：基线 360 个，现在 364 个
  起一个 git 进程：量基线时 8.4 毫秒，现在 6.9 毫秒（只作提示）
  负载（1 分钟平均，开头和收尾各量一次）：量基线时 [10.4, 9.1]，现在 [5.5, 5.5]
  在 HEAD 上带着垫片跑了一遍，同时 4 个
5 只动该动的：过
  skills/ 别的子目录改了 skills/internalization/scripts/repo.py（能不改就不改）
  run.py 也改了，核一下「没过」的判定和 --max-skips 没被放宽
  改了：docs/.agents/issue.md、skills/_evals/run.py、skills/_evals/test_sync.py、skills/internalization/scripts/repo.py
exit=0
```

留下的证据都在这个目录的 `ci-slow-evidence/` 里，合计约 110 KB：前两份验收输出各 3.5 KB，`time-after.json` 70 KB，两份 `where-*.json` 共 6 KB，`failed-52622367484.log` 9 KB（四倍并发那次红的两项的日志，2.15 秒那句在里头），返工这一轮的 `accept-after-rework.txt`、`rework-check.py`、`rework-before.json`、`rework-after.json` 共 13 KB。动手过程中用的测量脚本和中间结果放在 `/tmp/ci-slow-work/` 和 `/tmp/ci-slow-fix/`，收工前都删了；要看哪条数是怎么来的，报告里写了量法。

PR 的正文另有一份在 [#29](https://github.com/ThreeFish-AI/maxwell/pull/29) 上，跟这份报告的数一致。手动开的那次运行（52628030606）整次是红的：`脚本` 作业过了，「转换程序·测试 (macos-26)」作业排队 15 分钟被平台取消，这个作业跟这次改动无关；PR 自己那次（d4519ae 那个头上的 52625315564）全绿，返工以后现在的头那次（52636753845）全绿，「脚本测试」384 秒。

返工以后（`f4976c9`，原文在 [accept-after-rework.txt](ci-slow-evidence/accept-after-rework.txt)）：

```text
  已跑 50/646，7 秒
  已跑 100/646，15 秒
  已跑 150/646，42 秒
  已跑 200/646，78 秒
  已跑 250/646，123 秒
  已跑 300/646，133 秒
  已跑 350/646，143 秒
  已跑 400/646，184 秒
  已跑 450/646，251 秒
  已跑 500/646，291 秒
  已跑 550/646，367 秒
  已跑 600/646，444 秒
646 个用例，合计 2183.7 秒，git 进程 28555 个，没过 0 个，墙钟 551 秒
1 用例没少：过
  新加 6 个
2 没放宽：过
  跳过的写法 3 处，断言 1807 处
3 全过：过
4 真变快了：过
  全部秒数：基线 4317.0，现在 2183.7（带着垫片量的，只给人看，不参与判过没过）
  git 进程数：基线 74236，现在 28555
  用例数：基线 640，现在 646；起过 git 进程的：基线 360 个，现在 364 个
  起一个 git 进程：量基线时 8.4 毫秒，现在 9.9 毫秒（只作提示）
  负载（1 分钟平均，开头和收尾各量一次）：量基线时 [10.4, 9.1]，现在 [3.9, 3.9]
  在 HEAD 上带着垫片跑了一遍，同时 4 个
5 只动该动的：过
  skills/ 别的子目录改了 skills/internalization/scripts/repo.py（能不改就不改）
  run.py 也改了，核一下「没过」的判定和 --max-skips 没被放宽
  改了：docs/.agents/issue.md、skills/_evals/run.py、skills/_evals/test_sync.py、skills/internalization/scripts/repo.py
exit=0
```
