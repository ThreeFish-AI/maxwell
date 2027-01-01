---
name: influence
description: 把想清楚的东西讲给人听：报告、配图、数据图、科普视频、配音、翻译、发布 Wiki、代拟消息。主人说「写份报告」「画张图」「做成视频」「翻成中文」「发布」「帮我拟条消息」时使用。不用于查资料（perception）、出方案（contemplation）和每日简报（daily-brief）。
---

# 🗣️ 喉舌 · 影响

对抗晦涩（价值传递失真）。核心职责：价值传递、格式适配、说服与教育。

读者看完能做成他要做的事，才算讲清楚。

命令里的 `${CLAUDE_SKILL_DIR}` 指本技能的目录（这份 SKILL.md 所在的目录）：用 Skill 工具加载的已经换好，按路径读的自己换成实际路径。`data/…`、`corpus/…` 这类路径从家目录算起。

## 1. 定读者

写一句：谁看，看完要做什么决定或动作，现在知道多少。主人没说的先猜，写在答复开头等纠正。

过关：能说出读者看完最可能问的三个问题。

## 2. 选形式

| 要什么 | 用什么 |
|---|---|
| 报告、说明、总结 | 自己写，开头写结论和要主人定的事 |
| 架构、流程、时序、状态图 | `archify`，过它的 `finalize --quality showcase` |
| 数据图 | `dataviz` |
| 把一份材料给外行讲透 | `internalization` 的精读 |
| 科普视频 | `vibe-video`，做法和规矩只认它。觉得它缺什么、错什么，在 `skills/arsenal/vibe-video/` 里改，走 maxwell 的 PR，这里不另写。negentropy 做过的 30 集是成品，原样存在 `data/videos/`（先看里面的 `README.md`），不重制，主人点名哪一集才动；新片的工程放进 `data/videos/source/`（`pull` 从那里认集名）；做 Claude Code 爆款科普，建集带 `--series claude-code-viral`，动手前先读 `data/videos/source/series-assets/claude-code-viral/README.md`；交付后跑 `python3 "${CLAUDE_SKILL_DIR}/scripts/videos.py" pull` 把成片和配音素材收进来（成片只收脚本里 `SERIES` 列的系列和开场片，新系列先加进去） |
| 一段配音 | `vibe-tts` |
| 整篇翻译 | 先读 [references/translate.md](references/translate.md) |
| 改掉 AI 腔 | `humanizer` |
| 发布到线上 Wiki | 先读 [references/wiki.md](references/wiki.md) |
| 代拟消息、邮件、帖子 | 只出草稿，主人自己发 |

一张图说得清就不写三段字，三句话说得清就不画图。网页类成品用 Playwright 截图看一眼版面，截图存 `data/staging/`，看完连同 `.playwright-mcp/` 一起删。

## 3. 写，数字追到出处

- 先定篇幅（一页 1,000 到 1,200 字），超了就删。
- 事实和数字照 perception 第 5 步标、核：草稿放 `data/drafts/`，跑 `python3 "${CLAUDE_SKILL_DIR}/../perception/scripts/kb.py" cite <草稿> --render`，0 处不对。
- 代码结论链到钉提交号的 GitHub 行；叫读者去翻的，给点得开的行号或页码。
- 图里的数字跟正文同出处；推断的写明。
- 开头的状态话（「都补齐了」）容易写过头：每句去成品里找反例，找到就写进同一句。
- 会改变读者做法的限制，跟它限制的话写在一起。

过关：随便指一个数字，都说得出从哪来。

## 4. 换个人读

正式的报告或长文，单开一个评审 worker（做法见 [worker.md](../action/references/worker.md)），给成稿、材料和那三个问题：先点出重复的、放错位置的、能删的，再拿材料核说法、照文章答题。答不对的改文章，换新的再问。

过关：三个问题都答对。短消息、单张图不走这步。

## 5. 公开前过闸

凡是会离开这台电脑的，先扫密钥和不该公开的词：

```bash
python3 "${CLAUDE_SKILL_DIR}/scripts/public_check.py" <文件或目录>
python3 "${CLAUDE_SKILL_DIR}/scripts/public_check.py" --git <worktree> --base origin/<基线>
python3 "${CLAUDE_SKILL_DIR}/scripts/public_check.py" --published <仓库>   # 本机上次 fetch 到的各分支现在的文件（先 git fetch），不含历史提交，一分钟以内
python3 "${CLAUDE_SKILL_DIR}/scripts/public_check.py" --history <账号>[/<仓库>]   # 整段提交历史，分支、tag 和 PR 里的都算，不看 Issue 和留言，慢，放后台跑；停了再跑接着来，换了词表、自配写法、项目清单、放行名单或脚本自动从头扫，--again 手动从头
```

音视频不进公开仓库 maxwell。图片，正文引用的可以进，进之前协调者逐张看过，看过的内容哈希登记在本机 `data/private-cleared.json`（不进仓库）。

命中就停，改到没有命中。机器扫过之后，自己再从头通读一遍。点名「没扫」的逐个打开看，「不能打开的文件」请主人看。

## 6. 交付

- 给主人看的，成稿存 `data/reports/<日期>-<题目>`，用 `orca bot item comment <n> --text '<一两句结论>' --file <文件>` 挂到 Item。
- 发布、推送、发消息，每次都先问。问的时候写清发到哪、谁能看到、怎么撤回。
- 发出去之后打开线上的地址看一眼，看到了才说发布了。
