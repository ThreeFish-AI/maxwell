<p align="center"><img src="data/brand/icon-7c.svg" width="96" alt="Maxwell 的图标"></p>

# Maxwell

Maxwell 是一个跑在 [Orca](https://github.com/stablyai/orca) 里的个人 Bot，用 Claude Code 干活。它把散的信息变成查得到的知识、讲得清的内容、验收过的代码。

这个仓库放的是它的规矩：身份、技能、脚本和测试。2026 年 12 月起用，是真在干活的那一份，不是样例，所以仓库名和新闻来源写的都是作者自己的，拿去用要改几处，见[搬到你的 Bot 上](#搬到你的-bot-上)。文件里说的「主人」就是使用者，「我」是 Bot。

## 为什么要有它

用过不少 Agent 的话，这五种熵增你大概都碰过：

- 🌀 **信息过载**：Agent 获取了海量信息，但信号和噪音齐飞，你只得到一堆「有用的废话」
- 🕳️ **金鱼记忆**：上一轮对话的结论，下一轮就被忘得一干二净，仿佛每次都在重启人生
- 🏄 **浅尝辄止**：Agent 只会表面回答，从不会深挖二阶问题，「为什么」永远没人替你问
- 💬 **纸上谈兵**：分析得头头是道，真正需要执行代码、操作文件时就开始「建议您手动操作」
- 🌫️ **晦涩难懂**：明明是专业的洞察，输出却像天书，价值传递的损耗率直逼 80%

**Maxwell 的回答**：一个本我带五翼，每一翼盯住一种熵增。下面图和表里的信息过载、遗忘、肤浅、虚谈、晦涩，按顺序就是上面这五种。本我就是跟你说话的主会话，分析、派活、审、问你合不合；五翼是五个系部，各有一个技能。前身是五个常驻 Agent，这里只沿用名字和分工，做法换了：技能公用，一件活由一个 worker 拿一个主技能做到底，拿了哪个，这一件就按哪个系部叫它。会话是家目录这个本体的化身，散了不丢东西。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture/maxwell/maxwell--faculties-dark.png">
  <img src="docs/assets/architecture/maxwell/maxwell--faculties-light.png" alt="Maxwell 一核五翼图：本我（主会话，正交分解）向五个系部派活，慧眼·感知对抗信息过载，本心·内化对抗遗忘，元神·坐照对抗肤浅，妙手·知行对抗虚谈，喉舌·影响对抗晦涩">
</picture>

| 图腾 | 系部 | 对抗目标 | 核心职责 | 技能 |
|:---:|---|---|---|---|
| 👁️ | 慧眼 · 感知 | 信息过载 | 广域扫描、噪音过滤、多源交叉验证 | [perception](skills/perception/SKILL.md) |
| 💎 | 本心 · 内化 | 遗忘 | 知识结构化、长期记忆管理、一致性维护 | [internalization](skills/internalization/SKILL.md) |
| 🧠 | 元神 · 坐照 | 肤浅 | 二阶思维、策略规划、错误根因分析 | [contemplation](skills/contemplation/SKILL.md) |
| ✋ | 妙手 · 知行 | 虚谈 | 精准执行、代码生成、安全变更 | [action](skills/action/SKILL.md) |
| 🗣️ | 喉舌 · 影响 | 晦涩 | 价值传递、格式适配、说服与教育 | [influence](skills/influence/SKILL.md) |

这些名字是比喻，方便按角色叫它，不涉及任何宗教。

## 六个技能

技能是公用的，谁都用得上：主会话、干活的 worker、定时的固定对话用同一份。派出去的一件活，由一个 worker 拿一个主技能做到底。分工和角色对照见 [整体架构](docs/concepts/framework.md)。`daily-brief` 不在五翼里，单管简报。

| 技能 | 角色 | 什么时候用 | 交什么 |
|---|---|---|---|
| [perception](skills/perception/SKILL.md) | 👁️ 慧眼 · 感知 | 查资料、核实说法、问语料库、找论文 | 每条关键事实都点得回原文的答复 |
| [internalization](skills/internalization/SKILL.md) | 💎 本心 · 内化 | 收录 PDF 和网页、精读、记住偏好 | 用平时的问法搜得到的材料 |
| [contemplation](skills/contemplation/SKILL.md) | 🧠 元神 · 坐照 | 选型、出方案、找根因、挑毛病 | 能直接拍板的结论 |
| [action](skills/action/SKILL.md) | ✋ 妙手 · 知行 | 改代码、修缺陷、建定时、看手上的活跑到哪了 | 验收过、等主人合并的 PR |
| [influence](skills/influence/SKILL.md) | 🗣️ 喉舌 · 影响 | 报告、配图、视频、翻译、发布 | 成品，公开前扫过密钥和自己配的词 |
| [daily-brief](skills/daily-brief/SKILL.md) | 🌊 听潮亭 · 简报 | 工作日早上，或问「近 30 天大家怎么说」 | 最多 10 条、每条带一手链接的简报 |

什么话走哪个技能、哪些事必须先问主人，写在 [SOUL.md](SOUL.md)。评审另开一个只读的 worker，叫 🛡️ 护道人 · 评审。

## 靠程序把关的地方

模型说「好了」不算，下面几样由脚本判：

- **验收先红后绿**：[loop.py](skills/action/scripts/loop.py) 动手前立契约，同一条命令改之前要不通过，改之后要通过，没红过的不算达标。中间谁动过验收文件，或者新加了 `pytest.ini`、`conftest.py` 这些左右得了结果的文件，这一轮作废。命令里点名的文件自动护住，提到目录要么护要么写明不护；基线认远端的，工作分支要包含它。达标只认提交了的内容，判过以后内容变了要重判，换过验收脚本的要重新红一次。账本被改过认得出（只防手滑）。`pyproject.toml`、`package.json` 一类只提醒。依赖目录不查，判定里会写明，以 CI 为准。
- **引用对原文**：[kb.py](skills/perception/scripts/kb.py) 的 `cite` 按编号和网址抓原文。引用标记前那一句里四个字以上的引文对不上，就不出成稿；没找到的数字列给人看。没带标记的引文不比，网页读不全的只列出来让人看。
- **转坏的 PDF 认得出来**：[pdfcheck.py](skills/internalization/scripts/pdfcheck.py) 拿 PDF 自带的文字逐页比，缺页、缺段先用原文补上，再点名哪几页要人看。
- **公开前扫一遍**：[public_check.py](skills/influence/scripts/public_check.py) 认常见的密钥写法和自己配的词表，推送前一个提交一个提交地看，命中就停，密钥不打印。推送前和按路径扫时，图片、压缩包这类扫不了的逐个点名，不算扫过；查已经公开的仓库时这类只报个数，`--all` 才列名字。PDF 里的图和嵌在文件里的图看不了，会点名；`--recent` 和 `--history` 里的 PDF 不打开，只点名。这个仓库自己也过这道闸，见 [repo.py](skills/internalization/scripts/repo.py)：`corpus/` 是整份公开的原文，扫文字；按文件头认得出的图片和 PDF 里的图扫不了，照推；PDF 带附件、链接以外的批注、表单或追加保存的旧版本，或者查不成的，拦下。推之前还把要推的树导出来，照「收录的原文」的命令跑一遍，跑不通不推。
- **第三方采集工具关在系统沙箱里**：[brief.py](skills/daily-brief/scripts/brief.py) 给它们单独的 HOME，环境变量只传代理那几个。平时在家目录、外接磁盘、临时目录和 Homebrew 的数据目录里，只读得到它们自己的程序、uv 装的 Python、数据和新闻来源的配置，只写得进一个文件夹；剪贴板、屏幕、系统设置、别的程序的 socket（查域名的除外）和本机端口（代理那个除外，代理肯转的话经它连得到本机别的端口）碰不到，也不能叫系统在沙箱外面另开程序。安装也在沙箱里，版本钉在提交号上，出简报前先核对。
- **不替网页去碰内网**：[web.py](skills/perception/scripts/web.py) 取网页时只连公网地址，跳转的每一跳都查，本机和内网一律不取。

## 目录

| 路径 | 是什么 |
|---|---|
| [SOUL.md](SOUL.md) | 身份、路由表、哪些事能直接做、哪些要先问 |
| [skills/](skills/) | 六个公用技能，每个一份 `SKILL.md`，细节在 `references/`，脚本在 `scripts/` |
| [skills/_evals/](skills/_evals/README.md) | 脚本测试、触发测试、检索题，还有带技能和不带技能的对照。检索题要换成自己的材料才能跑 |
| [.claude/agents/](.claude/agents/) | scout（查资料）和 reviewer（评审）两份做法，单开 worker 时照着做，评测脚本也用 |
| [data/brief/config/](data/brief/config/horizon.json) | 每日简报的新闻来源 |
| [corpus/](corpus/) | 收录的原文，见下一节 |

除了视频，家目录里的内容都进这个仓库（[repo.py](skills/internalization/scripts/repo.py)）：原文、记忆 `MEMORY.md`、`data/`、`memory/`。下面几类不进：密钥和扫描词表、隔离设置、会话记录（`.jsonl`，手写的评测题和自己的账本除外）和压缩包、`data/brief/sandbox/`（采集的原始数据）、主人扣下的（名单只在本机）、没点过头的语料。扫描命中的一律不推，看不了的图和大文件要主人看过才放行。合进 main 的改动只能用 `repo.py pull` 拿回家，`docs/`、`apps/` 也走它：两边都改过的文件，合好后用 `--mine` 点名留家里的；没拿回家之前 `repo.py push` 不推。`repo.py saw` 只认状态（PR 关了、分支没了、main 被倒回、别人往分支上推过），分支上别人改过、家里又不一样的文件同样要用 `--mine` 逐个点名。换电脑时把 `data/` 下 `private-` 开头的几份一起带走。

## 收录的原文

`corpus/` 是作者收进语料库的论文、博客和书，共 26 份，约 143 MB。一份一个文件夹：

| 文件 | 是什么 |
|---|---|
| `doc.md` | 转成 Markdown 的正文，检索和引用都读它 |
| `meta.json` | 标题、类型、来源网址、收录日期、页数和校验记录 |
| `source.pdf`、`source.html`、`source.md` | 原件，有的才带，收的是哪种就是哪种（24 份全文里 19 份带，没有原件的是 attention-is-all-you-need-zh、dynamic-workflows-claude-code、effective-harnesses-long-running-agents、harness-design-long-running-apps、running-an-ai-native-engineering-org） |
| `source.txt` | 从 PDF 抽出的纯文字，页之间是换页符 |
| `assets/` | 正文里引用的图 |
| `doc.zh.md` | 中文译文，有的才带 |

`langchao-zhidian-4e/`（《浪潮之巅》第四版）和 `agentic-design-patterns/` 是出版社在卖的书，只放 `meta.json` 和 `summary.md`，正文和原件没放。

怎么搜：`python3 skills/perception/scripts/kb.py index` 建索引，再 `python3 skills/perception/scripts/kb.py search "上下文 压缩" "context compaction"`，中英文各给一组词，`kb.py show <编号>` 看原段。不建索引也能直接 `grep -rn '词' corpus --include=doc.md`。两本书没有正文，建索引时点名跳过，克隆下来能搜的是 24 份。

原文的版权归各自作者和出版方，来源记在每份的 `meta.json`（有网址的记网址，没有的记原文件名）。MIT 许可只管作者自己写的代码和说明，不包括这些原文。`repo.py` 只推 [public-corpus.txt](skills/internalization/public-corpus.txt) 里列的目录，照搬这套的话先清空它：不想公开的不写，只许放摘要的写进 `ONLY`。超过 200 页或 40 万字、看过可以放全文的写进 `WHOLE`，两边都没有的长目录 `repo.py` 不推。

## 搬到你的 Bot 上

只在 macOS 27、Python 3.15 上跑过。简报、发布 Wiki、装转换环境和收视频的脚本用了 `sandbox-exec` 和 APFS 克隆，换系统要改。发布 Wiki（`publish_wiki.py`）是给作者自己的站点写的，用不上可以整个不管。

1. 在 Orca 里新建一个 Bot，把这里的内容拷进它的家目录。`MEMORY.md` 用 Orca 给你建的那份。
2. 装好 `python3`（要 3.14 以上，作者用 3.15；macOS 命令行工具带的 3.9 跑不了）、`uv`、`git`、`gh`、`pnpm`、Node 24、`lychee` 和 poppler（要它的 `pdftotext`、`pdfinfo`、`pdfdetach` 和 `pdftoppm`），用 `gh auth login` 登录。代理软件要关掉假地址模式（fake-ip）：域名解析到 198.18 开头的话，收网页、核引用和简报都会失败。网页要浏览器才读得出来的，用隔离的 Playwright：`claude mcp add -s user playwright -- npx @playwright/mcp@0.0.88 --isolated`。
3. `python3 -I skills/internalization/scripts/intake.py tools --install`，装 PDF 和网页转换用的环境：照 `apps/perceives/uv.lock` 装在家目录外的 `~/.local/share/attention/perceives/`（`MAXWELL_PERCEIVES_ENV` 换地方），约 2.6 GB，模型第一次用到时下载。装依赖会执行别人的代码，安装关在系统沙箱里；转换时没有套沙箱，只收信得过的 PDF。
4. 技能里点到的外部技能要自己装，没装的用到那一步会停。它们等于给 Bot 的指令，照括号里的版本装，跟作者在用的一样，要升先看改了什么：
   - 作者的，每个一个仓库：[guided-learn](https://github.com/ThreeFish-AI/guided-learn)（`221227f`）、[vibe-video](https://github.com/ThreeFish-AI/vibe-video)（`53c1f2a`）、[vibe-tts](https://github.com/ThreeFish-AI/vibe-tts)（`321d1e2`）、[review-once](https://github.com/ThreeFish-AI/review-once)（`28b78f5`）、[rsi](https://github.com/ThreeFish-AI/rsi)（`b68a580`）；`pr-feature` 和 `preening-substrate` 在 [skills](https://github.com/ThreeFish-AI/skills)（`10a6eb3`）里。
   - 别人的：[archify](https://github.com/tt-a1i/archify)（v3.4.0）、[humanizer](https://github.com/blader/humanizer)（`3e5f816`），`diagnosing-bugs` 在 [mattpocock/skills](https://github.com/mattpocock/skills)（v1.3.2）里。`dataviz` 是 Claude Code 自带的。
   - 没公开的：`testing-enhance`、`tidy`、`veracity-attestation` 是作者本机的三条命令。补测试和整理文档时用到，换成你自己的，或者从 [presets.md](skills/action/references/presets.md) 里去掉。
5. 改掉写死的：`SOUL.md` 里的名字、仓库和家目录；`grep -rn 'ThreeFish-AI\|feature/1.x.x\|bots/attention\|share/attention' skills` 列出来的仓库名、分支和目录（精读和踩坑记录的链接指到哪个仓库在 `kb.py` 的 `WEB`）；要收自己的视频，改 `videos.py` 的 `SERIES`；`skills/internalization/scripts/repo.py` 里的 `ME`（提交人和邮箱，邮箱前面那串数字是账号 ID，一起换，不换的话提交会记在作者账号名下）；`data/brief/config/horizon.json` 里的新闻来源。
6. 建 `data/private-terms.txt`，一行一个不能公开的词。没有它，扫描会停下来，不会放行。不好用词写的，写成正则放 `data/private-patterns.txt`，一行一条，可以没有。还要 `data/private-notes.md`，里面一行「公开词：项目名（公开说法）、…。」：有词表没有它，扫描同样停。
7. 建 `.claude/settings.json`，把不想让 Bot 碰的连接器、目录和命令挡掉，上面两个词表也别让它读。再把其中必须有的抄进 `data/settings-must.json`，写法一样，自检拿它逐条对，少一条就报。`./` 开头的路径按 Bot 的家目录算，派 worker 前 `loop.py fence` 会换成绝对路径再放过去。最小的一份：

   ```json
   {
     "disableClaudeAiConnectors": true,
     "permissions": {"deny": ["Read(./data/private-terms.txt)", "Read(./data/private-patterns.txt)", "Read(~/.ssh/**)"]}
   }
   ```
8. `python3 -I skills/daily-brief/scripts/brief.py tools --install`，装简报用的两个第三方工具，两分钟左右。
9. `python3 skills/perception/scripts/kb.py index` 建索引，还没收录东西也能建。
10. `python3 -I skills/_evals/run.py` 跑一遍脚本测试，一两分钟，不花钱。
11. 先跑一次 `python3 skills/influence/scripts/public_check.py --history <你的 GitHub 账号>` 把以前推过的看一遍（每周例行第一次只记位置，以前的不看；仓库多要跑很久），再建三条定时：工作日早上的每日简报，每周一次的每周例行，每半小时一次的巡检；简报和每周例行各指到一段固定的对话。跟 Bot 说一声就行，做法在 [action](skills/action/references/lead.md#建定时) 的「建定时」；三条的提示词分别指到 `daily-brief`、[weekly.md](skills/internalization/references/weekly.md) 和 [patrol.md](skills/action/references/patrol.md)，巡检的前置检查是 `python3 skills/action/scripts/patrol.py gate`。
12. `python3 skills/internalization/scripts/home.py snap` 存第一份留底，再跑 `python3 skills/internalization/scripts/home.py doctor` 自检，它会点名缺哪个程序、索引建没建、`gh` 登没登录、定时开没开。外部技能和 Playwright 它不查。

## 来历和许可

前身是 [negentropy](https://github.com/ThreeFish-AI/negentropy) 里的一核五翼：一个主 Agent 带五个专职 Agent。这里名字和分工沿用一核五翼，做法换了：六个公用技能加临时开的会话，一件活由一个 worker 做到底，角色临时配；资料存成文件，不用常驻后端和数据库。

[MIT](LICENSE)。
