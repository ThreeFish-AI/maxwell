"""报告：加「第 1 轮评审怎么改的」一节，过时的地方跟着改。CI 和验收的数用 @@…@@ 占着，fill.py 再填。用法：report.py"""
import pathlib, re, sys
K = pathlib.Path(__file__).resolve().parent; P = K.parents[1] / "report.md"; t = (K / "report-before.md").read_text(); bad = 0
def sub(old, new, n=1):
    global t, bad
    if t.count(old) != n: print(f"没改：原文出现 {t.count(old)} 次「{old[:50]}」"); bad += 1; return
    t = t.replace(old, new)
sub("四个技能连提交历史搬进来了，PR 开好，本机和 CI 都验过，等你审。\n\n- 验收脚本 10 条在最后这笔 `fbcb5faf` 上全过，清单 4、6 的整套（`--full`）也过。**清单 8 的整套没跑，归协调者。**",
    "第 1 轮评审的 6 条都改了，推到同一个分支，等你判。改在哪、红绿各打什么，见下面「第 1 轮评审怎么改的」。\n\n- 验收脚本默认那遍 10 条在最后这笔 `2a4d04a4` 上@@验收结论@@。清单 4、6 的整套（`--full`）是在上一笔 `fbcb5faf` 上跑的，那以后法器目录里只动了两份 CHANGELOG 各一段。**清单 8 的整套没跑，归你。**")
sub("- 证据：`/Users/cm.huang/orca/workspaces/maxwell/arsenal/.temp/keep/`，808K，git 忽略，不入库。", "- 证据：`/Users/cm.huang/orca/workspaces/maxwell/arsenal/.temp/keep/`，@@证据大小@@，git 忽略，不入库；这一轮的在里面的 `r1/`。")
sec = '''## 第 1 轮评审怎么改的

三笔提交：`0d7e1b04`（第 1、2、3、6 条）、`f91089ca`（第 4 条）、`2a4d04a4`（第 5 条）。前四条都照评审的做法，在系统临时目录的克隆里把真的法器弄坏，新旧代码各跑一遍（`.temp/keep/r1/scenes.py`，输出在同目录的 `scene-*.txt`）。

| # | 改在哪 | 弄坏了，改之前打什么（漏掉的绿） | 弄坏了，现在打什么（红） | 没弄坏，现在打什么（绿） |
|---|---|---|---|---|
| 1 改到的反而少查 | `skills/_evals/test_arsenal.py:153` 的 `one()`：改没改到都先过 `quick()`，改到的再加整套。四个法器走的是同一支，vibe-video 也在里面 | 断链、name 改错、`batch/digest.py` 语法错，三样各一次，都是 `法器 vibe-stock 改到了，跑了整套：9 条自检都过` | `法器 vibe-stock 没过：README.md 里的链接断了：references/没有这一份.md`；`法器 vibe-stock 没过：SKILL.md 里的 name 跟目录名不一样`；`法器 vibe-stock 没过：batch/digest.py:61 语法错`。另外三个法器也各弄坏三样，9 次都在自己那个 PR 里红，点的是自己 | `法器 vibe-stock 改到了，跑了整套：9 条自检都过，9 秒`；没碰的打 `法器 guided-learn 这次没改到，没跑整套，只跑了快检，2 秒` |
| 2 只改 vibe-tts 时补跑太少 | 同一份 `:31` 的 `LEAN`、`:169` 的 `pile()`：`test_tts_*` 和 `test_vibe_tts_delegation` 按文件名现数，眼下 11 份，分到 11 摞并行（机器忙时加起来 72 秒，过了一分钟） | vibe-tts 6 份文件里的默认音色全换掉：`法器 vibe-video 这次没改到，没跑整套，只跑了快检` | `法器 vibe-video 没过：tests/test_tts_lang_mirror.py 退出码 1：… zh: edge 音色镜像漂移`；`法器 vibe-video 没过：tests/test_tts_main_contract.py 退出码 1：…` | `法器 vibe-video 这次没改到，补跑靠 vibe-tts 的，第 1 摞：过 11 条，跳过 0 条，6 秒（tts_lang_mirror）`，11 摞共过 191 条 |
| 3 手动触发会漏 | 同一份 `:47` 的 `touched()`：在 CI 上、`GITHUB_EVENT_NAME` 不是 `pull_request` 或 `push`，当都改到了 | 第一笔弄坏 `lens.py` 的自检、第二笔没碰它，`workflow_dispatch`：`法器 vibe-stock 这次没改到，没跑整套，只跑了快检` | `法器 vibe-stock 没过：scripts/lens.py --selftest 退出码 1：故意弄坏的` | `法器 vibe-stock 改到了（不是 PR 也不是推送触发的，当都改到了），跑了整套：9 条自检都过，12 秒` |
| 4 家里那份没了，自检报好 | `skills/internalization/scripts/home.py:304` 的 `arsenal()`：名单照旧从目录现数，数完再从四处的链接反过来看 | 删掉整个 `vibe-tts`，或只删它的 `SKILL.md`，都是 `(True, '法器 3 个都链着，指的是家里这一份')` | 两种都是 `(False, '法器 2 处要看：vibe-tts 在主目录的 .claude/skills 指着 …/skills/arsenal/vibe-tts，那里读不到 SKILL.md，看是不是没从 GitHub 拿全，或者法器撤了、链接没删；vibe-tts 在主目录的 .agents/skills 指着 …')` | `(True, '法器 4 个都链着，指的是家里这一份')`；指到别处的断链照样不点 |
| 5 两份 CHANGELOG | `skills/arsenal/vibe-video/CHANGELOG.md:11`、`skills/arsenal/vibe-tts/CHANGELOG.md:11` | 文字，没有红绿 | vibe-video 改成：搬家这一笔没动骨架和工作区里的脚本，只换了三份 README 模板里的链接；下面标了「自适配」的照各自说的做 | vibe-tts 改成：2026-10-13 更名以后装的不用动缓存和数据目录；更名以前装的 `dub`，环境变量和数据目录的名字照下一条换 |
| 6 耗时 | `skills/_evals/README.md:13`、`:14`、`:20` | 文字，没有红绿 | 两行都写 8 到 10 分钟 | 「没改到的只查…」改成「四个每次都先查…，改到的接着跑它自己的整套」，补上只改 vibe-tts 和手动触发两种情况 |

**新测试先在旧代码上跑红，再改代码**（`.temp/keep/r1/red-*.txt`、`green-*.txt`）：

| 测试 | 旧代码上 |
|---|---|
| `Wiring.test_清单8_谁弄坏的谁那个PR就红_…` | 12 处没过（四个法器 × 三样毛病），每处都是「弄坏它的那个 PR 没红」。它自己的整套换成总是过的空壳，所以只靠快检也要红；「合进去以后下一个没碰它的 PR」也各跑一遍 |
| `Wiring.test_清单8_只改vibe_tts时_…` | 补跑的那几份一份没跑到 |
| `Wiring.test_清单8_改到哪个法器算哪个_…`（加了手动触发） | 只数出 `b`、`c`，漏了前几笔改的 `a` |
| `Home.test_清单5_家里那份没了_…` | `(True, '法器 1 个都链着…')`，该是 4 处要看 |

**按你的答复没补跑的 5 份**：`test_engine_dispatch`、`test_engine_guard`、`test_hf_skeleton`、`test_stages`、`test_tempo_audio`。它们靠 `import tts` 或 `tempo_audio` 把 vibe-tts 带进去，只在 vibe-tts 整个 import 不进来时才红。这种坏法试过：`法器 vibe-tts 没过：…`，`法器 vibe-video 没过：scripts/tts.py --help 退出码 1`，自己的整套和快检都先红。代码里那一行旁边注了一句。这 5 份是把 vibe-tts 的脚本换成一起来就退出的、再逐份跑出来的；`test_approvals` 太慢没跑，它也会真起 `tts.py`，多半也算一份。

**评审没提、顺手改的两处**：

- 改到的也要过快检以后，提交一份不是 UTF-8 的 `.md` 或 `.py`，原来只抛一个异常、不说是哪一份。现在打 `g.md 不是 UTF-8，读不了`、`scripts/g.py:1 语法错`，写进了快检那条测试。
- vibe-video 那条 CHANGELOG 里我上一轮写错一个名字：骨架里那 8 份脚本报的是「找不到 vibe-video」，写成了 vibe-tts。改对了。另外「旧集没有点头记录会被拦」（I-147）那条没标「自适配」，在搬家那条末尾点了一句。

**没动的**：`.pre-commit-config` 重排 3 份老文件那件。评审那条教训（快检和整套不能二选一）没登记进 `issue.md`，你说别的都不动；要登记说一声。

'''
sub("## 1. 改了什么，为什么\n", sec + "## 1. 改了什么，为什么\n")
sub("| `fbcb5faf` | 测试说明的总数和耗时换成 CI 上量的 |\n", "| `fbcb5faf` | 测试说明的总数和耗时换成 CI 上量的 |\n| `0d7e1b04` `f91089ca` `2a4d04a4` | 第 1 轮评审的 6 条，见上一节 |\n")
sub("验收脚本在 `fbcb5faf` 上：10 条全过，退出码 0，255 秒；清单 4、6 的整套（`--full`）也过，退出码 0，12 分钟。清单 8 的整套没跑，归协调者。", "验收脚本默认那遍在 `2a4d04a4` 上：@@验收细节@@；清单 4、6 的整套（`--full`）在 `fbcb5faf` 上跑过，退出码 0，12 分钟。清单 8 的整套没跑，归你。")
sub("对 `8c304de` 到最后一笔的 738 笔说明" if "对 `8c304de` 到最后一笔的 738 笔说明" in t else "正则扫 `8c304de` 到最后一笔的 738 笔说明", "正则扫 `8c304de` 到最后一笔的 @@笔数@@ 笔说明")
sub("| 5 自检逐条点名 | 链接没有、断了、指着老克隆、换成拷贝、`name` 不一样、几处 `skills` 目录有没有，42 种摆法 | 每种都点到名字和该指到哪，`doctor` 的退出码跟着变 | `test_scripts.py`：`test_清单5_…` 四条 |",
    "| 5 自检逐条点名 | 链接没有、断了、指着老克隆、换成拷贝、`name` 不一样、几处 `skills` 目录有没有，42 种摆法；家里那份整个没了、只没了 `SKILL.md` | 每种都点到名字和该指到哪，`doctor` 的退出码跟着变 | `test_scripts.py`：`test_清单5_…` 五条 |")
sub("| 8 改坏了会红、点得到名 | 弄坏一个技能的测试再跑 `run.py`；再跑一遍一个都没改到的 | 弄坏的退出码不是 0，点的就是那一个；没改到的多 16 秒（机器忙时 24 秒），打出没跑整套的是哪几个 | `test_arsenal.py`：`Wiring` 五条；",
    "| 8 改坏了会红、点得到名 | 弄坏一个技能的测试、链接、`name`、自检碰不到的脚本，再跑 `run.py`；再跑一遍一个都没改到的 | 弄坏的退出码不是 0，在弄坏它的那个 PR 里就红，点的就是那一个；没改到的多 @@没改到秒数@@ 秒，打出没跑整套的是哪几个 | `test_arsenal.py`：`Wiring` 七条；")
a = t.index("**CI**（`fbcb5faf`，运行 `52957563319`）"); b = t.index("**验收脚本的输出**"); t = t[:a] + "@@CI段@@\n\n" + t[b:]
a = t.index("验的是 /Users/cm.huang/orca/workspaces/maxwell/arsenal 的 fbcb5faf4\n过 1 "); b = t.index("```\n\n**清单 4、6 的整套**"); t = t[:a] + "@@验收输出@@\n" + t[b:]
sub("**清单 4、6 的整套**（`--full --only 4,6 --partial-ok`）：", "**清单 4、6 的整套**（`--full --only 4,6 --partial-ok`，在 `fbcb5faf` 上）：")
sub("**名字里带「清单 N」的测试**，除了清单 4 那 28 条，在本机逐条又跑了一遍：\n", "**名字里带「清单 N」的测试**，除了清单 4 那 28 条，第一轮在本机逐条跑过（下面）。这一轮在最后的代码上又跑了 `Home` 整组 24 条、`Wiring`、`Moved`、`Arsenal` 14 条和 vibe-video 的 24 摞，0 条没过（`.temp/keep/r1/home-all.txt`、`arsenal-1.txt`、`arsenal-2.txt`）：\n")
sub("**CI 上**（`fbcb5faf`）：", "**CI 上**（`2a4d04a4`）：")
sub("脚本是 `.temp/keep/tools/gates4.py`、`gates5.py`，参数给工作区路径，各几秒跑完，只在临时目录里写。", "脚本是 `.temp/keep/tools/gates4.py`、`gates5.py`，参数给工作区路径，各几秒跑完，只在临时目录里写。第 1 轮评审改到的五个函数在最后那一段，脚本是 `.temp/keep/r1/gates6.py`。")
gates = (K / "gates6.txt").read_text().strip()
sub("**缓存这一关**：改过的函数没有一个带缓存，", "第 1 轮评审改到的五个：`touched`、`quick`、`Arsenal.one`、`VibeVideo.pile`、`home.arsenal`：\n\n```text\n" + gates + "\n```\n\n**缓存这一关**：改过的函数没有一个带缓存，")
sub("| `home.arsenal`、`home.frontmatter_name` | `test_scripts.py`：`test_清单5_…` 四条 |", "| `home.arsenal`、`home.frontmatter_name` | `test_scripts.py`：`test_清单5_…` 五条 |")
sub("| `touched`、`ran`、`pytest`、`piles`、`quick` | `test_arsenal.py`：`Wiring` 五条 |", "| `touched`、`ran`、`pytest`、`piles`、`quick`、`one`、`pile` | `test_arsenal.py`：`Wiring` 七条 |")
sub("`home.scripts()` 供 `doctor` 用。\n", "`home.scripts()` 供 `doctor` 用。\n\n这一轮改的 `home.arsenal()` 只有 `doctor` 在用，新旧各问一遍（`.temp/keep/r1/diff_arsenal.py`）：126 种摆法，102 种一样；24 种不一样的正好都是「链接指进家里、那里没有 `SKILL.md`」，别的一种没变。\n")
sub("1. **清单 8 的整套没跑**，归协调者。", "1. **清单 8 的整套没跑**，归你。")
a = t.index("5. **README 里的耗时偏小**。"); b = t.index("6. **要 `ffmpeg`、`playwright` 的 4 条没跑过**"); t = t[:a] + "5. **手动触发那种没在 GitHub 上真触发过**，只在克隆里设 `GITHUB_EVENT_NAME=workflow_dispatch` 试的。\n" + t[b:]
P.write_text(t); print("写好" if not bad else f"{bad} 处没改"); print(sorted(set(re.findall(r"@@.+?@@", t)))); sys.exit(bool(bad))
