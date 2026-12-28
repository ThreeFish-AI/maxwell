# vibe-video 旧仓链接迁移

PR：https://github.com/ThreeFish-AI/vibe-video/pull/132（两笔提交，MERGEABLE / CLEAN，仓里没有 CI）
旧链接 56 处（`github.com/ThreeFish-AI/negentropy`）→ 分支上 0 处。剩下 3 处纯文字仓名（README、CHANGELOG、SKILL.md），是来历说明。

**要主人点头**：第二笔 `15a747b` 手改了架构图 HTML（出处不在 `.mmd`、candidate JSON 没入库、3.4.0 重出会改画面）。不认可可单独拿掉。

## 六类各改几处

| 类 | 处数 | 结果 |
|---|---|---|
| 1 踩坑记录 | 23 | 换到 maxwell 台账：21 处带锚点，2 处指到文件（issue.md:3 泛指整本；issue.md:500 的 ep4 空屏没对上号） |
| 2 精读 160 / 257 | 4 | 换到 maxwell 同名文件，「合并后位于该仓」改「位于 maxwell 仓」 |
| 3 PR 链接 | 5 | ISSUE-200 那处→I-200，#1226→I-246；#1173、#1174、#1176 去链接（#1173 旁的 ISSUE-199 挂 I-199） |
| 4 架构图 | 18 | 仓库与 14 条引用指到本仓 `f418950`，删 2 条 |
| 5 工程文件 | 4 | motifs、source-notes、source-map×2 去链接 |
| 6 仓库来历 | 2 | README、CHANGELOG 去链接；SKILL.md 本来不是链接 |

## 怎么核的

- 文档链接：4 个页面地址未登录 curl 均 200；20 个锚点地址在下载的 maxwell `issue.md` 里各恰好 1 处 `<a id>`，条目标题或正文读过，与引用处是一件事。257 与旧仓 PR 1253 的 blob 相同；160 只差 front matter 和一处措辞。
- 架构图：`verified: true` 由 archify 自带的 `verifyRepositoryEvidence` 对 `f418950` 核过后写出；另用脚本（`.temp/check-evidence.py`）把 14 条逐条比对旧仓原行与 `f418950` 原文，全部一致，段外逐字节与 main 相同。`tts.py` 1398-1403 → 1415-1420。
- 架构图链接：14 条引用 + 仓库地址均 200；三个脚本本地 blob 与 GitHub 一致。
- `file://` 打开：8 个节点证据条数正确（`sample`、`tts` 各 1），面板显示「已验证来源 vibe-video @ f418950」，控制台没有消息。本会话没有 Claude in Chrome 工具，用的 chrome-devtools MCP。
- tests/ 全量两次（每笔提交后各一次）：1624 过、21 跳过、0 失败。全绿，没单跑 origin/main 基线。
- public_check：正文和第一笔退出码 0。**带第二笔后退出码 1**：没有命中，但架构图 HTML「里面嵌了图，图没看」。查过是原有的 28 个内联 SVG 图标（与 main 逐个相同，只有矢量形状），照推了。

## 删掉的

- 链接：PR #1173、#1174、#1176；motifs.tsx；source-map 两处（目录结构写进正文）；source-notes.md；README、CHANGELOG 的旧仓首页。
- 架构图引用：`tts.py` 12-15「幂等 + 版本库」、`tts_sample.py` 53「DEFAULT_OUT_DIR」。

## 没把握的

- maxwell 台账 1.14 MB，GitHub 不渲染，`#I-xxx` 不会自动跳（旧仓同一份记录也不渲染）。
- I-199、I-246 正文没写 PR 号，按内容对上的。
- motifs 那行指到本仓 `useReveal`，只覆盖打字机，不含终端窗口。
- I-208 钉了 maxwell 提交，maxwell 若改写历史会失效。
- issue.md 里「（分支 …）」改成「（原分支 …）」5 处。
- 没加 CHANGELOG / RSI 台账条目（任务限定只改链接）。

---

# 返工（盲审三处），新头 48a1268

PR #132：OPEN / MERGEABLE / CLEAN。新增两笔：`3525015` 架构图、`48a1268` 文字。上文「删 2 条」作废。

## 16 条引用逐条读过

| 标签 | 行 | 对不对得上 |
|---|---|---|
| 输出契约 | tts.py 2-5 | 对 |
| manifest 写盘 | tts.py 1415-1420 | 对 |
| 产物与清理 | tts_sample.py 17-19 | 对 |
| DEFAULT_OUT_DIR | tts_sample.py 53 | 对（补回） |
| indextts 引擎 | tts.py 6-9 | 对 |
| 幂等 + 版本库 | tts.py 11-16 | 对（补回） |
| 单句小样定位 | tts_sample.py 1-6 | 对 |
| 复用 tts.py SSOT | tts_sample.py 25-43 | 对 |
| 端点契约 | tts_server.py 1-11 | 对 |
| synthesize 端点 | tts_server.py 445-446 | 对 |
| lifespan 常驻加载 | tts_server.py 393-418 | 对 |
| infer_lock 串行 | tts_server.py 499 | 对（原 476 指错） |
| 临时目录 WAV | tts_server.py 507-511 | 对 |
| sr=22050 | tts_server.py 117 | 字面对（原 115 指错），见下 |
| encode_mp3 | tts_server.py 144-164 | 对 |
| 编码器双探测 | tts_server.py 114-142 | 对 |

## 拿不准的

- `sr=22050`：117 行是编码器探测用测试音的采样率，不是模型输出采样率；`tts_server.py` 里没有给输出采样率赋值的行。
- 三条范围略短，原图如此，没改：tts.py 6-9 的说明延到第 10 行；tts_sample.py 25-43 的 import 块没收尾；encode_mp3 的 WAV 回退 `return` 在 165 行。

## 文字

- source-map 字段：`rawBase`、`siteBase`、`[[pin]]` 的 `ref`/`readmeFile`/`episodes`、`[[chapter]]` 的 `id`/`slug`/`episode` 必填；`license`、`seriesId`、`repo`、`codeFile`、`sitePaths`、`note` 可选。**和你的措辞有一处出入**：`tests/test_source_map.py` 要求没写 `sitePaths` 的章带 `note`，我在句末保留了这条。
- CHANGELOG 链接文字改为「#1226（台账 I-246）」。
- `SlotRing`：`git log --all -S` 只有提及，本仓历史里没有实现，删掉了「取回」半句。

## 核验

16 条 + 仓库地址 curl 均 200；旧链接 0；`file://` 8 个节点各 2 条、控制台无消息；tests/ 1624 过、21 跳过、0 失败；PR 正文扫描退出码 0。分支扫描没有命中，但退出码 1（架构图 HTML 两个版本里的内联 SVG 图标没扫，同上次）。
