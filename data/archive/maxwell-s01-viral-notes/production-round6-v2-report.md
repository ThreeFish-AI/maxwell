# 第六轮报告：s01-agent-loop 修复四处瑕疵并交付 v2（task_c987b3707e72 / ctx_0b4ae4db9bcb）

> 结论：按主人 2026-12-30 在事项 143 的拍板，已合入四行画面修复补丁（提交 `7a47d84`），在不重配、不动逐字稿/分镜/`Subtitle.tsx`/`package.json` 的前提下，重出草渲、记录点头、终渲交付中英两版 1080p30 成片 v2 与四份字幕。六组 `qa --check`（走 `vibe-video@527a931`）全部 `FAIL 0 · WARN 0`，精确抽帧 55/55 目检确认四处瑕疵全部修干净且未引入新毛病，`videos.py pull` 与 `check` 报告 0 个不对。文档与 `issue.md` 更新已提交（`8b44282`）并推送到 `s01-viral`，PR #27 已更新为 v2 待合并（未合并、未关 PR）。

## 1 v2 成片与字幕

集目录：`/Users/cm.huang/orca/workspaces/maxwell/s01-viral/data/videos/source/episodes/claude-code-viral/s01-agent-loop`

| 项目 | 中文 | 英文 |
| --- | --- | --- |
| 工程目录 | `out/final.mp4` | `out/final.en.mp4` |
| 交付目录 `~/Documents/video/claude-code-viral/` | `AI 会写代码，为什么还要你替它按回车？ v2.mp4` | `AI 会写代码，为什么还要你替它按回车？ v2.en.mp4` |
| 规格 | 1920x1080，30 fps，avc1 / mp4a | 同左 |
| 帧数与时长 | 8064 帧，268.84 秒 | 7624 帧，254.19 秒 |
| 大小 | `17,636,117` 字节 | `17,945,485` 字节 |
| md5 | `de2c975bf54fec59c2d0bfe7006c70f9` | `4037edc6b3831f9f16d0e7c1ec9c7b79` |
| sha256 | `fdf66301ae45ffb9fd4876500c8289ca46839adc5e9a1080cbff297fcfa44193` | `7d845769039e6e3c085784c3c145cc8a236b089bbcf458f26805263a3ad63bcb` |
| v1（保留未删） | `17,377,601` 字节，md5 `c74532e5802f1c9451fc00ce88fe3b61` | `17,753,880` 字节，md5 `48b0aeffc5bbed52f859af894b6c83d9` |

草渲（仅在工程 `out/` 内）：`draft.mp4` 为 `19,000,944` 字节、8064 帧、268.84 秒、md5 `06bedf729f2ff68794fb49fbd388d213`；`draft.en.mp4` 为 `19,295,619` 字节、7624 帧、254.19 秒、md5 `928d13e22bd58b22f3db63754ed4ea72`。

| 字幕 | 条数 | 大小 | md5 | 与 v1 对比 |
| --- | --- | --- | --- | --- |
| `out/captions.srt` | 57 | 5087 | `e9e5729ae1ebbca1fbb6ea9b07579ae9` | 逐字节一致 |
| `out/captions.vtt` | 57 | 4933 | `503bd9a5743e2141f8f39bead1b0d003` | 逐字节一致 |
| `out/captions.en.srt` | 57 | 5924 | `9d58396f1a323d29e045e91903a6f3a3` | 逐字节一致 |
| `out/captions.en.vtt` | 57 | 5770 | `48e97d7abd745c9c4d047bb048d209ff` | 逐字节一致 |

`~/Documents/video/claude-code-viral/` 内现有 12 个文件（v1 六份留档 + v2 六份新增），v2 六份已全部用 `cmp` 与 `out/` 校验逐字节一致。

## 2 四行修复内容（提交 `7a47d84`）

来自 `/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/r5-fixtry.patch`，四个文件各改 1 行：

- `data/videos/source/episodes/claude-code-viral/s01-agent-loop/video/src/components/ChapterRule.tsx`：`${FILL} > div:last-child` 加 `top: auto !important; bottom: 0 !important;` 钉住深色字底边。
- `data/videos/source/episodes/claude-code-viral/s01-agent-loop/video/src/components/stage.tsx`：`Win` 正文容器加 `color: theme.text`。
- `data/videos/source/episodes/claude-code-viral/s01-agent-loop/video/src/scenes/P1NoHands.tsx`：`accent={cardIsText ? theme.dim : theme.result}`。
- `data/videos/source/episodes/claude-code-viral/s01-agent-loop/video/src/scenes/P2LoopSignals.tsx`：`leg5 = useProgress(Math.max(tExit - 20, tNoCall + 19), 24, 'decelerate')`。

类型检查与单元测试：`tsc --noEmit` 退出码 0；`pnpm test:visual` 14 过 0 败；`node --test scripts/motion.test.ts` 15 过 0 败。

## 3 流水线执行与工具版本说明

- **英文渲染绕过 PR #134 预检**：`vibe-video` main（`527a931`）合入了 PR #134，修改了模板 `Subtitle.tsx`（`textWrap` 改为 `textWrapStyle`），导致 `pipeline.py render --lang en` 的 `check_skeleton_for_lang` 拦截英文渲染（`Subtitle.tsx` 指纹 `25cfbb0c5558` ≠ `bfaab297fec2`）。按协调者拍板的方案 A，在 `.temp/vibe-video-99b9ab5` 用 `git archive` 导出 v1 同版 `99b9ab5`，仅用于英文草渲与英文终渲，未改 `Subtitle.tsx` 或任何仓库；`approve`（中英）、中文草渲/终渲、`captions`、`qa --check` 六组、`deliver` 均走 `527a931`。导出目录 `.temp/vibe-video-99b9ab5` 已在收尾前删除。
- **批准原话**：`v1 查出的四处画面瑕疵修不修、出不出 v2？ → 修 4 行并直接重渲交付 v2`（`script/approvals.json` 与 `script/approvals.en.json`）。
- **重出草渲与终渲耗时**：zh 草渲 140.0s、en 草渲 130s、zh 终渲 141s、en 终渲 141s、`captions` 0.1s。

## 4 证据原句

### 六组 `qa --check`（均走 `vibe-video@527a931`，并行总耗时 140 秒）

```
过 · zh 全幕：抽 46 帧（至少 30）「>> 自动体检 · FAIL 0 · WARN 0」
过 · zh 末 6 句：抽 6 帧（至少 6）「>> 自动体检 · FAIL 0 · WARN 0」
过 · zh beat 头部：抽 72 帧（至少 40）「>> beat 头部体检 · FAIL 0 · WARN 0（冻帧判定已关闭）」
过 · en 全幕：抽 46 帧（至少 30）「>> 自动体检 · FAIL 0 · WARN 0」
过 · en 末 6 句：抽 6 帧（至少 6）「>> 自动体检 · FAIL 0 · WARN 0」
过 · en beat 头部：抽 72 帧（至少 40）「>> beat 头部体检 · FAIL 0 · WARN 0（冻帧判定已关闭）」
```

日志路径：`/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/r6-qa/` 与 `.temp/r6-qa-summary.log`。

### `videos.py pull` 与 `check`（家目录 `/Users/cm.huang/.orca/bots/attention`）

```
收好了，跟原件逐个一致：94 个视频；finished 548 个文件 4,229 MB；source 1994 个文件 23 MB；takes 12474 个文件 206 MB
15018 个文件，0 个不对
```

### `deliver --dry-run`

- zh：`>> 与最新版本字节一致，跳过（AI 会写代码，为什么还要你替它按回车？ v2.mp4）——内容变化才会升号`
- en：`>> 与最新版本字节一致，跳过（AI 会写代码，为什么还要你替它按回车？ v2.en.mp4）——内容变化才会升号`

### `pipeline.py status`

- zh 与 en 均为：`⑨ out/draft*.mp4 ✅ 新鲜`、`⑨ 草渲点头 ✅ 2026-12-30 点过头，「v1 查出的四处画面瑕疵修不修、出不出 v2？ → 修 4 行并直接重渲交付 v2」`、`⑩ out/final*.mp4 ✅ 新鲜`、`归档 v2（2026-12-30），之后旁白没改`。
- ⑦ 行仍报 `⚠️ 输入已更新（narration*.json）`，属已知 `I-301` 假提示（配音未动）。

### 系列一致性与骨架漂移

- `check_series.py --project episodes/claude-code-viral/s01-agent-loop`：`>> 系列一致性 · 只查 s01-agent-loop · 受检 47 文件 · FAIL 0 · WARN 0`
- `verify_skeleton.py --strict --project episodes/claude-code-viral/s01-agent-loop`（退出码 1，属 PR #134 导致的预期既有漂移，未强行改齐）：
  - `DRIFT video/src/components/Subtitle.tsx · s01-agent-loop（25cfbb0c5558）≠ 参照（bfaab297fec2）`
  - `DRIFT video/package.json · s01-agent-loop（0ff76f3f0f80）≠ 参照（6bc9e63210a8）`

## 5 配音目录校验

- 路径：`data/videos/source/episodes/claude-code-viral/s01-agent-loop/video/public/audio/`
- 校验工具：`.temp/r5-audio.py`（与 `check.py` 同口径）
- 摘要口径说明：任务书提及的 `a1ae90e0e3d4e15a` 为临时拼接算法所得，经协调者确认以 `r5-audio.py` 与 `check.py` 钉定的 `09df256cf0db4df261c034e15454b3604711a2ccd30960249b5a3ad404225c77` 为准。
- 全程校验结果（草渲前、zh 草渲后、en 草渲后、zh 终渲后、en 终渲后、captions 后、收尾复核）：均完全一致，为 `09df256cf0db4df261c034e15454b3604711a2ccd30960249b5a3ad404225c77 232 1798580331.7304258`（232 个文件，磁盘 3.4M / 2,865,995 字节）。

## 6 四处修复抽帧目检

抽帧脚本：`/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/r6-verify.py`（精确帧起点 `-ss`，无 I-302 错位；55/55 帧抽齐）。交叉核对：`remotion still` 渲 `zh-602` 与抽取的 `zh-00602.png` 平均像素差为 `0.79`（对比错一帧 `zh-00603.png` 为 `2.533`）。

验证拼图均保存在 `/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/v2-verify/`：

| 修复项 | 拼图路径 | 抽帧与目检结论 |
| --- | --- | --- |
| 1 终端黑字 | `/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/v2-verify/verify-fix1-term.png` | 中文 180、210、246、270、300、1320 与英文 258、1250：命令与三行 `.py` 文件名均为清晰明亮白字 |
| 2 P1 标签色 | `/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/v2-verify/verify-fix2-label.png` | 中文 990「只是文字」与英文 987「only text」标签及 `$` 均清晰可读 |
| 3 顶栏幕尾重影 | `/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/v2-verify/verify-fix3-topbar.png` | 中文与英文 592、594、596、598：深色与白色章节名基线完全锁齐，无上下劈开重影 |
| 4 英文 p2-09 数据点抢跑 | `/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/v2-verify/verify-fix4-p209-zoom.png`（及全景 `verify-fix4-p209-dot.png`） | 英文 2829 与 2835 仍为 `call` 且数据点停在菱形顶端未起跑；2838 翻成 `no call`；2841、2844 才走上 `Return result`；中文 3039 正常 |
| 首帧与幕界复核 | `/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/v2-verify/verify-seams-zh.png`、`verify-seams-en.png` | 首帧（0）、第 18 帧、P0 到 P4 各幕首末帧与末帧（8063 / 7623）均正常，未引出新毛病 |

## 7 提交、公开扫描、PR 与 CI

- 提交：`7a47d84`（4 个文件各 1 行修复）、`8b44282`（`README.md`、`series.md`、`approvals*.json`、`docs/.agents/issue.md` 更新）。
- 本机未入库更新：`data/videos/source/series.json` 中 `s01-agent-loop` 的 `statusNote` 已同步为 v2。
- 公开扫描：`public_check.py --git . --base origin/main`（扫 149 份，无命中）；`public_check.py .temp/pr-title-v2.txt .temp/pr-body-v2.md`（扫 3 份，无命中）。新增 diff 与 PR 文本 0 破折号，79 个改动文件中 0 个音视频或 `.temp/` 文件。
- PR #27：https://github.com/ThreeFish-AI/maxwell/pull/27 ，状态 `OPEN` / `MERGEABLE`，头 `8b44282991c44767ac2baf066230c37a60ef41bd`，标题已更新为 v2 待合并（未合并、未关 PR）。
- CI：https://github.com/ThreeFish-AI/maxwell/actions/runs/52740248227 ，head `8b44282991c44767ac2baf066230c37a60ef41bd`，结论 `success`（首次运行中「脚本」作业在 macOS 队列排队 15 分钟被取消，执行 `gh run rerun 52740248227 --failed` 后「脚本」7m59s、「改了哪块」14s、「公开扫描」20s、「全部通过」3s 全部 `success`，其余 5 个按路径跳过）。
- 沿用项：集标题沿用策划案暂定 T1，本次不补封面。

## 8 执行模型

Antigravity · Gemini Helium (High)（`model=gemini-helium effort=high`）。
