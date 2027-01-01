## 变更摘要

- 新系列 `claude-code-viral` 的第一集 `s01-agent-loop`，从内容层做到交付：逐字稿 v4、18 镜分镜、edge 配音、词级落点、五幕 Remotion 场景、中英两版 1080p30 终渲成片和字幕。渲染产物、配音和成片不入库。
- **v2 修复（提交 `7a47d84`，按事项 143 拍板）：** 在 v1 基础上只改 4 个文件各 1 行，修掉审出的四处画面瑕疵，未动逐字稿、分镜、章节标题、`Subtitle.tsx`、`package.json` 或配音（232 个文件未动，摘要 `09df256cf0db4df261c034e15454b3604711a2ccd30960249b5a3ad404225c77`）：
  1. `video/src/components/stage.tsx`：`Win` 正文容器补上 `color: theme.text`，修复终端黑字压深底（I-304）。
  2. `video/src/scenes/P1NoHands.tsx`：`accent={cardIsText ? theme.dim : theme.result}`，修复 P1「只是文字 / only text」标签与 `$` 暗得看不清（I-304）。
  3. `video/src/components/ChapterRule.tsx`：`${FILL} > div:last-child` 加上 `top: auto !important; bottom: 0 !important;`，消除顶栏幕尾长回整块时的约 8 帧重影（I-296）。
  4. `video/src/scenes/P2LoopSignals.tsx`：`leg5` 改为 `useProgress(Math.max(tExit - 20, tNoCall + 19), 24, 'decelerate')`，修复英文 p2-09 数据点抢在判断翻面之前起跑（I-303）。
- 同步更新 `script/approvals.json` 与 `approvals.en.json`（记录事项 143 原话）、集 `README.md`、`data/videos/source/series.md`；将 `docs/.agents/issue.md` 中 I-296、I-303、I-304 翻为已完成。
- `skills/influence/scripts/videos.py` 的 `SERIES` 保留 `claude-code-viral`，家目录已收妥 v2（v1 留作历史）。

## 这一集讲什么

一句话：模型连回车都按不了，一个三十来行的循环替它动了手，循环什么时候停还有两个版本。三个要点：模型没有手，只会输出文字；一个循环加两个信号就是 Agent，拿「列出目录里的 Python 文件」走一遍；循环什么时候停有两个版本，网站那版看收尾标记，仓库新版看回答内容，流式回答里标记可能晚到，只看标记会丢调用。

## v2 验证结果（2026-12-30）

- **类型与测试**：`tsc --noEmit` 零错误；视觉层测试 14 过 0 败；运动层测试 15 过 0 败。
- **成片规格**：
  - 中文 `final.mp4`：1920x1080、30 fps、8064 帧、268.84 秒、`17,636,117` 字节，md5 `de2c975bf54fec59c2d0bfe7006c70f9`。
  - 英文 `final.en.mp4`：1920x1080、30 fps、7624 帧、254.19 秒、`17,945,485` 字节，md5 `4037edc6b3831f9f16d0e7c1ec9c7b79`。
  - 字幕：中英各 srt、vtt 共四份，57 条，与 v1 逐字节一致。
- **成片体检（`vibe-video@527a931`，六组并行 `qa --check`）**：
  - zh 全幕 46 帧、末 6 句 6 帧、beat 头部 72 帧：全部 `FAIL 0 · WARN 0`。
  - en 全幕 46 帧、末 6 句 6 帧、beat 头部 72 帧：全部 `FAIL 0 · WARN 0`。
- **抽帧目检**：精确按帧号抽取 55/55 帧（交叉核对 `zh-602` 与 `remotion still` 平均像素差 0.79，对比错一帧 2.533）：终端白字清晰（zh 180、210、246、270、300、1320，en 258、1250）；P1「只是文字 / only text」清晰（zh 990，en 987）；顶栏幕尾无重影（zh/en 592、594、596、598）；英文 p2-09 在 2829、2835 仍为 `call` 未抢跑，2838 翻为 `no call` 后 2841、2844 才走向 `Return result`。首帧与各幕首末帧正常。
- **交付与校验**：`deliver` 归档至 `~/Documents/video/claude-code-viral/`（v2 六份文件与 `out/` 逐字节一致，v1 保留）；重跑 `deliver --dry-run` 跳过；`videos.py pull` 与 `check` 报告 94 个视频、15018 个文件、0 个不对；`check_series.py --project episodes/claude-code-viral/s01-agent-loop` 为 `受检 47 文件 · FAIL 0 · WARN 0`。
- **既有骨架漂移（预期，未改）**：因 `vibe-video` PR #134（`527a931`）已合入 `main`，`verify_skeleton.py --strict --project episodes/claude-code-viral/s01-agent-loop` 报 2 处既有漂移（`video/src/components/Subtitle.tsx` 与 `video/package.json`）。英文渲染因 `527a931` 的预检拦截，经协调者拍板在 `.temp/` 下临时导出 `vibe-video@99b9ab5` 完成英文草渲与终渲（收尾已删除导出目录）；`qa --check` 仍走 `527a931`。
- **沿用项**：集标题沿用策划案暂定的 T1，本次不补封面。

## 风险点

- 本集配音目录 `video/public/audio/` 不入库且当前仅在本工作区有一份，删工作区前须先备份。
- 没人听验过 edge 草声的断句和英文课名读音，只量了波形和落点。
- `series.json` 是本机文件，CI 检出里没有它；成片和字幕也不入库。
