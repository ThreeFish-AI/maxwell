# s01-viral 断点续做记录（每做完一步更新）

更新时间：2026-12-30 约 01:10

## 任务
Learn Claude Code 第 1 章爆款版：新系列 claude-code-viral、第一集 s01-agent-loop。只做内容层（① 取证 → ② 策划案 → ③ 中英逐字稿 → ④⑤ 校验），停在 ⑤ 的门等主人看文案。
- worktree：/Users/cm.huang/orca/workspaces/maxwell/s01-viral（分支 s01-viral，自 origin/main f26406f）
- 内容工作区：data/videos/source（.vibe-video-root 在）
- 验收命令原样存在 /var/folders/9_/1t5y2715501bn6plsq7fdk6c0000gn/T/s01-viral.aAUgeV/accept.sh（临时目录，收工前删）
- 基线输出：同目录 accept-before.log（exit=1，第一段 build 缺 pipeline.toml）

## 已做
1. 读了 influence / vibe-video / action 三个技能和 vibe-video 的 references：stages、01、02、03、04、05、ENGINE-ROUTING、MODELING-PLAYBOOK、DIRECTING-CRAFT、PIPELINE
2. 读了旧集 chapters-01-loop 的 gl-notes、sources.toml、planning、narration、README；series.json / series.md / vibe-video.toml
3. 基线验收命令：exit=1（缺 episodes/claude-code-viral/s01-agent-loop/pipeline.toml）
4. check_series 基线：4 系列 / 30 集 / FAIL 264 / WARN 33；verify_skeleton 基线 147 行

## 摸清的约束（写内容时必须守）
- check_series 规则 4 对每个有 accents 的系列打一行 `INFO 规则4：<系列 id> 已用色：…`。验收命令要求 check_series 输出里没有一行提到 claude-code-viral → series.json 里这一集不登记 accents（accents 是可选字段）。
- check_series 规则 5 扫工作区全部 .md 的相对链接，目标未入库/被忽略只 WARN，但那一行会带 episodes/claude-code-viral/… 路径 → 新集所有 md 的相对链接目标必须是已入库文件；不能链接 series.json。
- 口播禁词：上一集|上集|上期|下一集|下集|第N集|前一集|本系列；en：previous|next|last episode、episode N、this series。
- 渲染引擎判定：F3 双语 → R3 → remotion（回退 无）。成本档位：正集。
- PATH 上的 pnpm 是 corepack 的 11.25.0，低于 README 下限 ≥12；/Users/cm.huang/Library/pnpm/bin/pnpm 是 12.26.0，用它（绝对路径，不装不升级）。
- 模板 remotion 4.0.529，registry 最新 4.0.552；vibe-video.toml 在禁改名单里、登记不了 drift，这一轮不升版本。
- vibe-video.toml 在禁改名单：不能登记 source_credit、drift。规则 7 只管 course_series_ids（不含新系列）。

5. scaffold 建集并挪到 episodes/claude-code-viral/s01-agent-loop（标题暂用《一个循环，让 AI 自己动手》， package.json description 同）；verify_skeleton 对新集零漂移
6. series.json 已登记新系列 claude-code-viral + 这一集（无 accents、status=draft；本机文件，不提交；原件备份在临时目录 series.json.orig）。series.md 还没加
7. pipeline.toml 已写（3–5 分钟窗、zh+en、chars_per_min=269、words_per_min=180、en 窗 3–5、edge、remotion）
8. 预检全通：doctor 退出码 0；pnpm 用 /Users/cm.huang/Library/pnpm/bin/pnpm（12.26.0）裸装 exit 0，lockfile / pnpm-workspace.yaml / package.json 与宿主仓库零变更；tsc --noEmit exit 0；
   edge 样音（rate +4%）：zh 11 句 259 字 纯语音 294.9 字/分、含停顿 269.3 字/分；en 11 句 150 词 纯语音 199.6 词/分、含停顿 179.7 词/分。量音脚本和 mp3 在临时目录 rate/ 下。
   渲一帧这一轮不做（没有场景）。remotion 模板 4.0.529，registry 最新 4.0.552，这一轮不升（vibe-video.toml 禁改，登记不了 drift）。

## 下一步
- README.md 模板里有 `../../series.json` 死链（check_series 规则 5 FAIL），要重写 README
- theme.ts 换概念色（不登记 accents，自己手算对 bg #0E1116 的对比度 ≥ 4.5:1）
- ① 取证：冻结 gl-notes、台账补英文站点条目、重抓指纹、穿透、复算 lab selftest
- series.md 加新系列一节：冻结 gl-notes、台账补英文站点条目、重抓指纹、穿透、复算 lab selftest
5. ② planning.md → ③ narration.md + narration.en.md → ④A/B/C → ⑤
6. 提交、推送、开 PR、报告

## 2026-12-30 续：① 收尾、②③ 写完（第二次压缩后）

- ①：gl-notes 附录 B.4 补了走查例构造（五个条目、`find . -name "*.py"` 输出三行）和 P3 假设轮；头部口播英文清单加了 AI 和课名。
- ②：`$P/script/planning.md` 六节齐，头部两行声明（成本档位 / 渲染引擎），五幕分幕表，钩子 H1–H5（自动选定 H1），标题 T1–T3（自动选定 T1）。
- ③：`$P/script/narration.md` v1 56 句 1051 字（五幕 P0 回车键 / P1 模型没有手 / P2 循环与信号 / P3 什么时候该停 / P4 收束），`narration.en.md` 688 词同 id 对齐。build、pre-TTS（zh/en）、pron-gate 都过。
- 标题统一成 T1《AI 会写代码，为什么还要你替它按回车？》：README、series.md 新增一节、series.json（本机）、video/package.json description。
- 发现：`check_script.py --term-density` 没有 storyboard.md 就直接退出，这一轮术语密度只能人工数；`build --lang en` 报 p2-04 p2-23 p3-11 译稿待复核（译文不用改，收尾时 `--accept`）。
- 下一步：④A/④B/④C 三个新子代理各出一张表 → 改稿 → ⑤ 留底到 `$P/.temp/prose-before/`（不入库）→ 四层 pass → 新子代理成文评审 → 改动句复核 → review/ 定稿 → 验收脚本 → 提交推送开 PR → 报告。
- 派生物不忽略、要入库：script/narration.json、narration.en.json、narration.en.lock.json、video/src/chapters.json、video/src/series-layers.json。out/、音频、node_modules、集内 .temp 不入库。

## 2026-12-30 续：④ 第一轮回来、v2 落盘

- ④ 第一轮（v1）：④A ✅51 ⚠️3 ❌2（p3-05 把两版差别归因到流式；p4-04 对象放大）；④B REWRITE 4（p1-02 模型先用后讲、p1-04 循环先用后讲、p2-24 问偏、p3-01 没宾语）；④C ✅50 ⚠️6，0 RISKY。第一轮的表留在 `$T/review-round1/`。
- 抓到规则 7：全系列执法，口播不能出现「课程」和来源名；署源位在禁改的 vibe-video.toml 里。v2 改成匿名归属「有人核查过」，删了片尾署源句（要不要登记署源位加回来，问主人）。
- v2：56 句 1069 字（4.0 分钟），英文 710 词；P3 加了 p3-12「网站那份代码不是流式的」；口播统一用「轮」「中间人」「代码」。build、pre-TTS zh/en、pron-gate 过；术语密度只剩 p0-01（专名，接受）和 p3-07（机器把 Claude Code 拆两个词）两处 WARN。
- 第二轮 ④（三个新子代理）正在复核 v2，表会覆盖 `script/review/4*.md`。
- 已登记 I-281、I-282 到 docs/.agents/issue.md。分支与 origin/main 齐平（f26406f），还没有上游。
- 接下来：第二轮清零 → 留底到 `$P/.temp/prose-before/`（不入库）→ ⑤ 四层 pass → 新子代理成文评审 → 改动句复核 → review/ 定稿（只留 ✅/⚠️，加 README 索引、改动表、评审记录）→ `build --lang en --accept` → 头部改 v3 → 验收脚本 → 公开扫描 → 提交推送 → pr-feature → 报告。

## 2026-12-30 续：④ 清零、⑤ 成文评审清零

- ④ 第二轮（v2）：④A ✅52 ⚠️4，④B REWRITE 0 四门过，④C ✅55 ⚠️1；表留在 `$T/review-round2/`。
- ⑤：留底在 `$P/.temp/prose-before/`（narration.md、narration.en.md、planning.md、gl-notes.md，不入库）。v3 改了 13 句中文、14 句英文、三行画面备注，策划案小标题和边界节；改动表 `script/review/5-change-log.md`。成文评审三轮（8 → 1 → 0），记录在 `script/review/5-prose-review.md`。
- v3：56 句 1088 字（4.0 分钟），英文 716 词。build、pre-TTS 过。
- 正在跑：改动句复核三个新子代理（④A、④B、④C），它们会就地更新 `script/review/4A/4B/4C` 三个文件。
- 接下来：复核清零 → `build --lang en --accept …` 刷锁 → review/README.md 索引 → 删 `.temp/prose-before/`（留底事后清理）→ 验收脚本 → 公开扫描 → 分批提交 → 推送 → pr-feature → 跟检查 → worker_done → 报告。
- 2026-12-30：验收脚本 exit=0（日志 `/var/folders/9_/1t5y2715501bn6plsq7fdk6c0000gn/T/s01-viral.aAUgeV/accept-after.log`）；两个提交 374ebcc（集 + series.md）、7030dcc（issue.md）；公开扫描三遍无命中；正在推送开 PR。

## 2026-12-30 收工

- PR https://github.com/ThreeFish-AI/maxwell/pull/27 开好（s01-viral → main），检查全绿，无冲突，已挂到 Orca workspace。没合并，分支和工作区留着。
- 报告：`.temp/report-s01-agent-loop-content.md`；证据：`.temp/evidence-s01/`（236K）。
- 等主人：挑钩子和标题、定片尾署源、定 accents、定时长余量；点头后才写分镜、配音、渲染。
