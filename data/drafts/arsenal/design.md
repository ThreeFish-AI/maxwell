# 四个技能搬进 maxwell：两边共用的约定

主人 2026-12-31 点的头，原话「四个技能照这样搬」。动手的 worker 和写验收脚本的 worker 都照这一份，说法不一致时以这份为准。

## 要的结果

`vibe-video`、`vibe-tts`、`guided-learn`、`vibe-stock` 以后就在 maxwell 里维护，放在 `skills/arsenal/<名字>/`；六个系部技能还在 `skills/<名字>/`，两类靠路径分开。主人在任何目录里敲 `/vibe-video` 照旧能用。改它们跟改 Maxwell 走同一个 PR。

路径只能这么分：Claude Code 2.1.358 实测，`.claude/skills/<名字>/SKILL.md` 找得到，`.claude/skills/<一层>/<名字>/SKILL.md` 找不到。所以六个系部技能不能往下挪，法器靠 `~/.claude/skills/<名字>` 这条链接加载。

## 搬哪一版

| 名字 | 老仓库 main | 文件 | 提交 | 12-31 在临时克隆里跑的基线 |
|---|---|---|---|---|
| vibe-video | `527a931` | 284 | 417 | 66 份测试文件、1,699 条：64 份全过，`test_record_archify_all.py` 和 `test_record_archify_session.py` 两份在没装 playwright 时整份跳过；一份一个进程、并行 4 个跑了 494 秒，各份加起来 1,567 秒（当时负载 15）；最慢的 `test_approvals.py` 一份就 494 秒，`test_check_series.py` 251 秒，`test_check_script.py` 176 秒 |
| vibe-tts | `321d1e2` | 46 | 13 | 测试全过，20 秒 |
| guided-learn | `94f4c30` | 75 | 182 | `lint_skill.py --repo .` 过 |
| vibe-stock | `8c68e33` | 76 | 115 | 7 个 `--selftest` 全过，7 秒 |

本机克隆在 `/Users/cm.huang/Documents/projects/aurelius/<名字>`，只读：拿它 clone 到系统临时目录，不在里面切分支、不跑测试、不清东西（里面有主人没提交的草稿和一个 stash）。

## 历史怎么带

1. 在临时克隆里用 PyPI 上的 `git-filter-repo`（源码在 newren/git-filter-repo，`uvx git-filter-repo` 就能跑）改写：路径挪到 `skills/arsenal/<名字>/`，作者、日期、说明照旧。
2. 历史里不带图片、音视频和图页 HTML（`docs/diagrams/`、`docs/assets/`、`docs/prototypes/`、`assets/architecture/` 下的 `.html`，和 vibe-stock 历史里那几张嵌了图的 `.svg`）。旧图留在老仓库，老仓库以后只归档、不删。
3. 说明里的 `#12` 写成 `vibe-video#12` 这种，不带账号名。直接带过来，GitHub 会把它连到 maxwell 自己的 12 号；带上账号名，又会在老仓库的 PR 下面刷出几百条引用。说明里 6 处 `@remotion`、`@shot`、`@react-three` 去掉 `@`，免得通知到不相干的人；`Co-Authored-By` 的邮箱不算。说明里 21 处完整的 PR 网址（都是主人自己的仓库）照留。
4. 一个技能一笔合并提交（`git merge --allow-unrelated-histories`），共四笔。所以这个 PR 只能用 merge commit 合，不能 squash，写进 PR 正文。
5. 现在这一版的图单独放一笔提交：只带正文引用的 17 张（文末列着，协调者逐张看过，内容哈希登记在本机放行名单），加 10 份图页 HTML。没被正文引用的不带：vibe-video 3 张 light 图、guided-learn 7 张图和 3 份 `*.visual-check.html`。测试或脚本点名要哪一份的，停下来写信问，不自己补。

## 技能里面改什么

1. **冲突说明并进正文**：`skills/action/references/external-skills.json` 里这四个的 `differs`，写成各自 SKILL.md 里的一小节，讲清「在 Maxwell 派的 worker 里跑」时怎么做：到门口停下、要问的写进报告；自身毛病写进报告交主会话；网页用隔离的 Playwright；推送前先扫。主人自己直接敲 `/vibe-video` 时，做法跟现在一样，不能被这一节带偏。
2. **自己仓库的地址**：安装步骤、Issue 链接、徽章、RSI 去处，换成 maxwell 里的新位置。钉了提交号的老链接不改，归档后照样打得开。CHANGELOG 和踩坑记录里的旧内容不改。
3. **安装说明**：整个 maxwell 有 300 MB 以上，外人只想要一个技能时，给一条只取那一个目录的命令，照抄就能装上。vibe-video 要用到 vibe-tts，写明两个怎么一起装。
4. **自身毛病去哪改**：以后在 maxwell 里改，走 maxwell 的 PR。`ThreeFish-AI/rsi` 的登记表这次不动，写进报告。
5. SKILL.md 的 `name` 和 `description` 一个字不改，改了会影响什么时候触发。有版本号的升 patch，有 CHANGELOG 的记一条。
6. vibe-stock 根下有一份 `AGENTS.md`：Maxwell 的同步脚本不收任何一层的 `AGENTS.md`，家里会缺这份。内容挪进别的文件，指过去的地方跟着改。
7. **当自己是仓库根目录的地方**：家目录不是 Git 仓库，maxwell 里 `git rev-parse --show-toplevel` 指到上面几层。已经看到的：vibe-video `tests/test_knowledge_map.py:30`，guided-learn `evals/scripts/` 下的 `lint_skill.py:1064`、`gate_regression.py:804`、`run_trigger_eval.py:1167`。别的自己找全。

## Maxwell 这边改什么

1. `external-skills.json` 去掉这四个，剩 5 个技能和 `agents.md`。`home.external()` 照旧查那 5 个。
2. `skills/internalization/scripts/home.py` 加 `arsenal()`，回 `(好不好, 一句话)`，放进 `home.CHECKS`。`skills/arsenal/` 下每个带 SKILL.md 的目录都要满足：目录名跟 SKILL.md 里的 `name` 一样；`real_home()/.claude/skills/<名字>` 是链接，指到 `home.HOME/skills/arsenal/<名字>`。`.agents/skills`、`.gemini/skills`、`.gemini/config/skills` 三处，那个目录在的才查，里面缺了、断了、指到别处的一样点名。名单从目录里现数，不另记一份。没过的话里写清是哪一个、在哪个位置、现在指到哪、该指到哪。
3. `home.py snap`：技能在家里跑过以后留下的 `.venv`、`.temp`、`__pycache__`、`.pytest_cache`、`.ruff_cache`、`node_modules`、`.vs*`、渲染产物，还有图片和图页 HTML，都不进留底。四个技能让一份留底多出来的不超过 3.5 MB（441 份文字实测压缩后 2.81 MB，文字都留着，改坏了才退得回去）。仓库里的测试查带没带不该带的文件，不拿大小当线，家里别的内容会慢慢变多。
4. `repo.py`：四个技能的每份文件都推得出、拉得回，跑出来的东西不带。从 main 拉回家以后马上 `look`，要推的是 0 份。
5. `loop.py fence` 往别的仓库的工作区里放的，还是那六个系部技能；`arsenal` 这一层不当成技能。
6. 说到这四个技能的规矩和说明跟着改：`skills/action/`、`skills/influence/`、`skills/internalization/`、`skills/contemplation/`、`README.md`、`docs/`。`SOUL.md` 和 `MEMORY.md` 归协调者改，要改的句子写进报告。
7. 四个技能自己的测试和自检接进 `skills/_evals/run.py`，写成 `skills/_evals/test_arsenal.py`，CI 的「脚本」那格就会跑到，哪个技能坏了点名。`.github/` 不动。这一格现在 6 到 8 分钟，上限 25 分钟，vibe-video 整套加起来 26 分钟，不能每次都跑：**这次改到哪个技能的目录，才跑它自己的整套**（CI 检出的是合并结果，跟第一父提交比；本机跟 `origin/main` 的合并基比；比不出来就当改到了），没改到的只跑几秒钟的快检（SKILL.md 读得到、站内链接没断、脚本能启动）。跑了哪几个、没跑哪几个打出来；`--max-skips 0` 下不能靠跳过。慢的那几份拆到用例一级并行。没改到法器的 PR，这一格多出来的时间不超过 1 分钟；四个都改到的（就是这个 PR），整格 20 分钟以内。

## 不做

- 不动四个老仓库，不归档，不改 `ThreeFish-AI/skills` 和 `ThreeFish-AI/rsi`。
- 不切 `~/.claude/skills` 这些链接，不写家目录：合并以后协调者来切。
- 不改 `.github/`、`.claude/settings.json`、`corpus/`、老的验收脚本和账本。
- 不重写技能的内容，不修它们原来就有的毛病，不合并四份踩坑记录。
- 不搬 `~/.vibe-stock/` 里的台账和报告。
- 不发 Wiki，不合并 PR。

## 公开扫描会红，红在哪是定好的

本机扫（`public_check.py --git … --base origin/main`）只许剩这些：10 份图页 HTML「里面嵌了图，图没看」，和 `skills/arsenal/guided-learn/evals/outcome/injection/paper/claims_clean.json` 第 182 行一处「不该公开的措辞」。后一处是测试数据里引的一句论文原话，说模型权重和运行数据彼此保密，老仓库里已经公开着，README 登记了它的哈希，所以不改。

CI 上没有本机的放行名单，会再多 17 张图。PR #22 加图那次也是这样。除了这些，多一处都不许有。`.github/` 里的检查别的格都要绿。

## 清单

| # | 给什么输入 | 该看到什么 |
|---|---|---|
| 1 | 四个技能在老仓库那一版的每份文件 | 新位置都有，没改过的一个字节不差；只少约定里写明不带的图和页 |
| 2 | 对任意一份文字文件跑 `git log` | 老仓库里碰过它的每一笔都在，作者、日期、标题对得上；带进来的历史里没有图片、音视频、图页 HTML |
| 3 | 老提交说明里的 `#12`、`(#12)`、`Fixes #12`、`@remotion` | 没有一处裸的 `#数字` 和 `@名字`，推上去不会连到、关掉 maxwell 的 Issue 和 PR，也不通知别人 |
| 4 | 把这个分支导出到一个没有 `.git` 的目录当家目录，换一个临时的主目录，四条链接指过去 | 四个技能自带的测试和自检都过；vibe-video 照样找得到 vibe-tts |
| 5 | 四条链接里有一条没了、断了、还指着老克隆、被换成真目录，或者 SKILL.md 里的 `name` 跟目录名不一样 | `home.arsenal()` 逐条点名，退出码 1；都对就报好 |
| 6 | 家里的技能目录下多出 `.venv`、`.temp`、`node_modules`、`__pycache__` 和渲染产物 | `home.py snap` 和 `repo.py look` 都不带；四个技能让一份留底多出来的不超过 3.5 MB；从 main 拉回家马上 `look`，要推 0 份 |
| 7 | 对别的仓库的工作区跑 `loop.py fence` | 链进去的还是六个系部技能，没有 `arsenal` |
| 8 | 改到了某个技能、又把它自己的一条测试弄坏，跑 `skills/_evals/run.py` | 退出码不是 0，点名是哪个技能；不弄坏就全过；一个都没改到时，多出来不超过 1 分钟，并打出哪几个没跑整套 |
| 9 | 规矩、README 和说明页里讲到外部技能的地方 | 数得出的都是 5 个，不再说这四个「只链接、不拷贝」；站内链接没有断的 |
| 10 | 外人在空目录里照抄每个技能 README 的安装命令（地址换成本机仓库来试） | 装得上、SKILL.md 读得到，取下来的比整个仓库小得多 |

## 看过的 17 张图

vibe-video：`assets/quickstart/hello-video.gif`；`docs/diagrams/` 下 anatomy--workflow、modeling-experience--loop、pipeline-layers、prose-refinement--passes 的 dark 和 light，indextts--reference-audio、indextts--synthesis-flow、voice-cloning--architecture 的 dark。

guided-learn：`assets/architecture/` 下 dual-agent-adversarial-protocol、six-phase-autonomous-pipeline 的 dark 和 light，rsi-self-improvement-hook 的 dark。
