<p align="center"><img src="data/brand/icon-7c.svg" width="96" alt="Maxwell 的图标"></p>

# Maxwell

Maxwell 是一个跑在 [Orca](https://github.com/stablyai/orca) 里的个人 Bot，用 Claude Code 干活。它把散的信息变成查得到的知识、讲得清的内容、验收过的代码。

这个仓库放的是它的规矩：身份、技能、脚本和测试。2026 年 12 月起用，是真在干活的那一份，不是样例，所以仓库名和新闻来源写的都是作者自己的，拿去用要改几处，见[搬到你的 Bot 上](#搬到你的-bot-上)。文件里说的「主人」就是使用者，「我」是 Bot。

## 六个技能

| 技能 | 什么时候用 | 交什么 |
|---|---|---|
| [perception](skills/perception/SKILL.md) | 查资料、核实说法、问语料库、找论文 | 每条关键事实都点得回原文的答复 |
| [internalization](skills/internalization/SKILL.md) | 收录 PDF 和网页、精读、记住偏好 | 用平时的问法搜得到的材料 |
| [contemplation](skills/contemplation/SKILL.md) | 选型、出方案、找根因、挑毛病 | 能直接拍板的结论 |
| [action](skills/action/SKILL.md) | 改代码、修缺陷、建定时 | 验收过、等主人合并的 PR |
| [influence](skills/influence/SKILL.md) | 报告、配图、视频、翻译、发布 | 成品，公开前扫过密钥和自己配的词 |
| [daily-brief](skills/daily-brief/SKILL.md) | 工作日早上，或问「近 30 天大家怎么说」 | 最多 10 条、每条带一手链接的简报 |

什么话走哪个技能、哪些事必须先问主人，写在 [SOUL.md](SOUL.md)。

## 靠程序把关的地方

模型说「好了」不算，下面几样由脚本判：

- **验收先红后绿**：[loop.py](skills/action/scripts/loop.py) 动手前立契约，同一条命令改之前要不通过，改之后要通过，没红过的不算达标。中间谁动过验收文件，这一轮作废。
- **引用逐条对原文**：[kb.py](skills/perception/scripts/kb.py) 的 `cite` 按编号和网址抓原文，引文有一处对不上就不出成稿，没找到的数字逐条列给人看。
- **转坏的 PDF 认得出来**：[pdfcheck.py](skills/internalization/scripts/pdfcheck.py) 拿 PDF 自带的文字逐页比，缺页、缺段先用原文补上，再点名哪几页要人看。
- **公开前扫一遍**：[public_check.py](skills/influence/scripts/public_check.py) 认密钥格式和自己配的词表，命中就停，密钥不打印。这个仓库自己也过这道闸，没有例外，见 [repo.py](skills/internalization/scripts/repo.py)。
- **发布 Wiki 关在系统沙箱里**：[publish_wiki.py](skills/influence/scripts/publish_wiki.py) 只写得进一个临时目录。先演练给人看，点过头的是哪一份就只推哪一份。
- **第三方采集工具碰不到登录态**：[brief.py](skills/daily-brief/scripts/brief.py) 把它们关在系统沙箱里，单独的 HOME，不带密钥和其他环境变量，只写得进一个文件夹；版本钉在提交号上。

## 目录

| 路径 | 是什么 |
|---|---|
| [SOUL.md](SOUL.md) | 身份、路由表、哪些事能直接做、哪些要先问 |
| [skills/](skills/) | 六个技能，每个一份 `SKILL.md`，细节在 `references/`，脚本在 `scripts/` |
| [skills/_evals/](skills/_evals/README.md) | 脚本测试、检索题、触发测试，还有带技能和不带技能的对照 |
| [.claude/agents/](.claude/agents/) | 两个只读子代理：scout 查资料，reviewer 评审 |
| [data/brief/config/](data/brief/config/horizon.json) | 每日简报的新闻来源 |

没放进来的：记忆 `MEMORY.md`，收录的原文 `corpus/`，草稿、报告和账本，隔离设置 `.claude/settings.json`，扫描用的词表。它们是私人的，或者只对那一台电脑有意义。

## 搬到你的 Bot 上

只在 macOS 27、Python 3.15 上跑过。简报、发布 Wiki 和收视频的脚本用了 `sandbox-exec` 和 APFS 克隆，换系统要改。

1. 在 Orca 里新建一个 Bot，把这里的内容拷进它的家目录。`MEMORY.md` 用 Orca 给你建的那份。
2. 装好 `uv`、`git`、`gh`、`pnpm`、Node 24 和 `pdftotext`（在 poppler 里）。
3. 克隆 [negentropy](https://github.com/ThreeFish-AI/negentropy)，在 `apps/negentropy-perceives` 里跑 `uv sync`：收 PDF 和网页都借它的环境。再把 `data/repos/negentropy` 做成指到这份克隆的软链。
4. 技能里点到的外部技能要自己装：`guided-learn`、`archify`、`vibe-video`、`vibe-tts`、`dataviz`、`humanizer`、`review-once`、`rsi`、`diagnosing-bugs`、`preening-substrate`、`testing-enhance`。没装的，用到那一步会停。
5. 改掉写死的：`SOUL.md` 里的名字和仓库；`grep -rn 'ThreeFish-AI\|feature/1.x.x' skills` 列出来的仓库名和分支。
6. 建 `data/private-terms.txt`，一行一个不能公开的词。没有它，扫描会停下来，不会放行。
7. 建 `.claude/settings.json`，把不想让 Bot 碰的连接器、目录和命令挡掉。
8. `python3 -I skills/daily-brief/scripts/brief.py tools --install`，装简报用的两个第三方工具。
9. `python3 -I skills/_evals/run.py` 跑一遍脚本测试，十几秒，不花钱。

## 来历和许可

前身是 [negentropy](https://github.com/ThreeFish-AI/negentropy) 里的一核五翼：一个主 Agent 带五个专职 Agent。这里收成一个会话加六个技能，不再要常驻后端和 PostgreSQL。

[MIT](LICENSE)。
