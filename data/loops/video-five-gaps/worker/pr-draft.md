<!-- 标题：feat(rsi): 补做片五处缺口：两处停给用户看、先看信源原理图、用词两条、status 报归档现状（I-147、I-148、I-149、I-053） -->

## 问题

对照内容仓 8 到 12 月真实做片的过程，用户指出 5 处规格没写，Agent 照规格走就会做错或做漏。复现于 origin/main `53c1f2a`：

| # | 缺什么 | 锚点 | 台账 |
|---|---|---|---|
| 1 | 文案审完才做分镜和画面 | `references/stages.toml:72`、`references/02-planning.md:13` 只说「用户已可读、可改」，没要求停 | I-147 |
| 2 | 草渲给用户看过才终渲 | `references/stages.toml:111`、`references/10-final-render.md:3`「人工目检通过」没写是谁看 | I-147 |
| 3 | 画面先找信源里的原理图，看懂后重做成动图 | `references/01-source-extraction.md:66` 只写了严禁下载，`02`、`06` 全文没有「原理图」 | I-148 |
| 4 | 不用生造词、黑话和方言，一样东西全片一个叫法 | `references/05-prose-refinement.md` 第八节 Z1 到 Z14 没有对应条目 | I-149 |
| 5 | 接手旧集时看得出归档现状 | `scripts/pipeline.py` 的 `cmd_status` 只看本机产物，新 worktree 里全是「待产出」 | I-053 复盘点 |

## 根因与规约溯源

- **1、2**：⑤ 的门由 [PR #18](https://github.com/ThreeFish-AI/vibe-video/pull/18) 引入，⑨ 的门是最初抽取时（`f418950`）就有的，两道门都只收子代理和机器的结论，没有「用户看过」这一项。02 的成本档位由 [PR #53](https://github.com/ThreeFish-AI/vibe-video/pull/53) 引入，初衷是开工前报量级、拦住隐性长跑，没管做到一半停不停。
- **3**：01 的图片纪律初衷是避开版权风险、保持画面风格一致，只写了「不许怎样」，没写该看哪些图、看到什么程度、怎么用。这条禁令原样保留。
- **4**：检查表取材自「AI 文本特征」清单，管句式和空话，没管外行听不听得懂这个词。
- **5**：`status` 的设计约束是实时派生、不建状态文件，这条保留；缺的是没去看归档目录。I-053 原来把「登记数字对账」整体暂缓，这次只收归档计数一项。

## 变更

| 单点定义处 | 条件 | 做法 | 坑位 |
|---|---|---|---|
| [stages.toml](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/references/stages.toml) ⑤、⑨ 的 `gate`；[SKILL.md](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/SKILL.md) 速查表逐字同步 | 正集、大集 | ⑤ 加「另须用户审过文案」，⑨ 加「另须用户看过草渲并同意终渲」；自动体检和成文评审的原有要求一字未动 | 机器判不了「用户点头」，没有给 `pipeline.py` 加放行开关，靠 Agent 照规格停 |
| [02「两处停给用户看」](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/references/02-planning.md) | 正集、大集；草集两处都不停 | 停下来给产物完整路径和要用户定的事；没人在场的会话就停在那里，把这两样写进收尾消息；草渲出来以后说「出终版」算同意，说「改完这处就出终版」的，改完这处并过抽帧 QA 就可以终渲；旧集没写档位的现判一次，判不准按正集停 | 开工时说的「做成视频」「直接出终版」不算同意，那时还没有草渲可看 |
| [05 第十节](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/references/05-prose-refinement.md)、[09 新节](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/references/09-render-qa.md) | 同上 | 各写自己那一处给用户看什么、要用户定什么；审过后逐字稿头部标「用户已审」，换会话能接上 | 审过之后又改稿或重渲的，改之前的同意不算数 |
| [10 前置](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/references/10-final-render.md) | 全部档位 | 「人工目检通过」拆成三件事：自动体检零 FAIL；Agent 照清单看抽帧，没有遗留问题；正集和大集由用户看草渲 | 原句读起来像有人看过，实际是 Agent 自己看的 |
| [02「视觉语言」](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/references/02-planning.md)；[06](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/references/06-storyboard.md) 指过去 | 定视觉锚点之前 | 找出讲机制的图逐张看懂，挑几张重做成动图，每张记一行；没有就写「无」 | 只取图里的原理：不下载、不截图当素材，不贴进片子，也不照描原图；精读产物自带的 archify 图例外，照 01 接着用 |
| [05 第八节](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/references/05-prose-refinement.md) Z15、Z16 | 中文稿 | 出现一处就改，不等命中特征簇；信源自己定义的术语和行业通行的英文术语照用，首次出现时解释一句 | 换完整句念一遍，别拿一个生硬的词顶替另一个；按 03 只上角标的英文专名不算另一个叫法 |
| [pipeline.py](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/scripts/pipeline.py) `status` | 每种语言一行 | 形如 `归档  v10（2026-03-07），之后旁白改了 2 句（和 2026-03-01 提交的那份比）`，都现算；归档前的稿子在本地和远端所有分支里找 | squash 合并后原分支又删了的会多算或查不出；没重配音就终渲的会漏算。括号里的日期离归档越远越不能信 |
| [07 重配与英文追配](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/references/07-tts-voice.md) | 换声重渲之后 | 终渲前过 ⑨ 门，请用户看换声后的草渲 | 换声以后声音和时间轴都变了，换声前的同意不算 |
| [deliver.py](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/scripts/deliver.py) | 供 `status` 复用 | 「列目录、扫版本」抽成 `list_versions`；slug 不一致的提醒从 `locate_episode` 挪到 `main` | `deliver` 自己的输出、检查顺序、退出码不变 |

同步的指针：[PIPELINE.md](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/references/PIPELINE.md)（环境变量表、⑩ 前置、归档行说明）、[README.md](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/README.md)、照抄就会跳过停顿的几处命令和步骤（[08](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/references/08-remotion-implementation.md)、[08b](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/references/08b-hyperframes-implementation.md)、两份分集 README 模板、[scaffold.py](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/scripts/scaffold.py) 打印的步骤）、[研究文档](https://github.com/ThreeFish-AI/vibe-video/blob/video-five-gaps/docs/research/prose-refinement.md)（检查表范围）。SKILL.md 正文上限 8000 字符，现在 7998；删了「按需加载」表里的 RSI.md 一行腾位置，SKILL.md 里另有两处仍指向它。

**触碰的不变量**：8（门与 stages.toml 同源，速查表逐字同步，由 `test_router_gates_match_stages` 执法）、11（SKILL.md 改了速查表两格、任务表两格、工作流两句注释，删一行重复指针；frontmatter 没动）。

## 可证伪预测

| 若修复有效 | 否则（或可能的回归） |
|---|---|
| 正集、大集的会话在 ⑤ 之后停一次、⑨ 之后停一次，消息里有产物路径和要用户定的事 | 一路做到 ⑩，或停了却没说要用户定什么 |
| 草集照旧免问直接开工 | 草集也停下来问，说明档位条件没写清 |
| 无人值守的正集停在 ⑤ 或 ⑨，收尾消息写明停在哪 | 自己往下走，或空转不收尾 |
| 正集的 planning.md「视觉语言」里有原理图的记录行，或写着「无」 | 没有记录行，或把信源图片贴进了片子 |
| 成文评审遇到「坏法」「牛马」能引 Z15 判 REWRITE，遇到信源自己的术语不误判 | 误判术语，或仍然判不了 |
| 新 worktree 里 `status` 看得出归档到第几版、哪天的；归档用的原分支还在时，句数也准 | 原分支多半已删，句数经常查不出或虚高（公开内容仓的 32 个旁白提交全是 squash 合并），就要让 `deliver` 归档时把旁白也存一份 |

## 核验回执（G0 ~ G4）

| 门禁 | 结论 | 证据摘要 |
| :--- | :--- | :--- |
| G0 预检 | ✅ | open PR 0、open issue 0，历史 PR 没改过这 5 处；基线 `53c1f2a`，交付前重新 fetch 未前进 |
| G1 属实与正确性 | 第一轮 ❌，已修，未复核 | 独立核验在 `7654390` 上发现两条路能绕过「用户看草渲」（评审后重配音；开工时说「出终版」也算同意），在 `bb1963c` 修掉。第一轮 1035 条相对链接、153 个锚点 0 失效 |
| G2 方案与收益 | 未跑 | 盲评回放没跑，不计通过。方案比选、自述与 diff 覆盖、双遍判读在第一轮过 |
| G3 非回归 | 第一轮 ❌，已修，未复核 | 第一轮发现第二处停顿没有测试守着，已补，实施方逐句改坏 111 处全部变红。不变量触碰 8、11 且有同步，其余未破坏；反刷分为空；全量 1490 passed、22 skipped、15 xfailed |
| G4 安全隐私 | 第一轮 ❌，已修 | 测试里的示例邮箱换掉后，G4a 只剩提交署名（豁免②）；作者与提交者全是 noreply；新增 URL 3 个，都指向上游台账条目；G4b 私有词扫描为空；无新依赖 |

四个修复提交（`bb1963c`、`ac88edb`、`f1c51ae`、`51e552b`）没有再做独立核验。`evals/` 新旧对拍没跑：description 没动，任务表的去向没变，只删了一行重复指针。

## 去重与关联

检索词：草渲、文案审批、原理图、生造词、黑话、归档、deliver status、human approval、schematic、jargon、archive version。2026-12-26 查得 open PR 0 个、open issue 0 个；历史 PR 里没有改过这 5 处的。I-053 是同类暂缓条目，按仓内纪律追加复盘点，不新开编号。

## 触发来源

用户指出（已脱敏） · I-147 分级 T3，I-148、I-149 与 I-053 分级 T2 · 整个 PR 按 T3 走 · 实施与核验为两个独立子代理。

🤖 Generated with [Claude Code](https://claude.com/claude-code)
