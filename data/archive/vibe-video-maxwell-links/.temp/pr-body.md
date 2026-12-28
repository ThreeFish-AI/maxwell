## Summary

`ThreeFish-AI/negentropy` 的内容搬到了 [maxwell](https://github.com/ThreeFish-AI/maxwell)。本 PR 把指向旧仓的链接改到新地址，没有新地址的去掉链接、保留文字。旧链接共 56 处，全部处理。

| 类别 | 旧链接 | 处理 |
|---|---|---|
| 踩坑记录 | 23 | 换到 maxwell 的 `docs/.agents/issue.md`；21 处带 `#I-xxx`，2 处说不出是哪条的指到文件 |
| 精读 160、257 | 4 | 换到 maxwell 同名文件 |
| PR 链接 1173、1174、1176、1226 | 5 | `ISSUE-200` 那处换到 I-200，#1226 换到 I-246；#1173、#1174、#1176 去链接（#1173 紧邻的 `ISSUE-199` 挂上 I-199） |
| 架构图的源码出处 | 18 | 改指本仓 `f418950`，16 条引用全部保留，另改对 2 条原来就指错的行（手改，见下） |
| 视频工程文件 | 4 | 去链接；`source-map/` 的目录结构改在正文里写明；终端母题那行指向本仓的 `useReveal` |
| README、CHANGELOG 的来历 | 2 | 去链接，仓名与 Apache-2.0 说法保留（`SKILL.md` 里本来就不是链接） |

跟着链接会失真的几处措辞一起改准了：「分支」改「原分支」，「合并后位于该仓」改「位于 maxwell 仓」，#1226 的链接文字补上「台账 I-246」，`SlotRing` 那行的「需要时从其重制前 git 历史取回」删去（本仓历史里没有它的实现）。原来钉提交的那条（I-208）改钉 maxwell 的固定提交。

## 架构图这一段是手改的，需要仓库主人点头

按规矩改图应回到图源重跑，这次是例外。原因：源码出处不在 `.mmd` 里；出图时的 candidate JSON 没有入库；用现在的 archify 3.4.0 重出会改画面（出图时是 2.17.0-dev.1）。

- 单独两笔提交 `15a747b`、`3525015`，不认可时两笔一起拿掉。
- 只换了 `voice-cloning--architecture.html` 里 `archify-source-evidence-data` 这一段，段外逐字节与 main 相同；`.mmd` 和两张 PNG 没动。
- 这段 JSON 由 archify 自带的出处核对函数对 `f418950` 核过后生成（`verified` 是它写的），16 条再逐条打开对着标签读过。
- 12 条与旧仓原行逐字一致（`tts.py` 原 1398-1403 行在本仓是 1415-1420）。`tts_sample.py` 53 就是 `DEFAULT_OUT_DIR`（`REPO` 换成 `PROJECT`），`tts.py` 11-16 就是「幂等 + 版本库」。
- 另有 2 条原图就指错了行，顺手改对：「infer_lock 串行」476 改 499（476 是情感向量归一的注释），「sr=22050」115 改 117（115 是探测编码器的说明）。117 行的 `sr = 22050` 是探测用测试音的采样率，这个文件里没有给模型输出采样率赋值的行。

## Evidence

- **Before:** `git grep -oI 'github.com/ThreeFish-AI/negentropy'` 56 处
  **After:** 0 处
- 换上的地址逐个未登录 `curl`，均 200（文档里带锚点的 20 个地址逐个在目标文件里找到 `<a id="I-xxx">`；架构图的 16 条引用和 1 个仓库地址同样 200）。
- `file://` 打开架构图：8 个节点各 2 条证据、共 16 条，控制台没有消息。
- `tests/` 全量：1624 通过、21 跳过、0 失败。

## Merge Danger

**Door:** two-way

只改链接、紧贴链接的文字和架构图的出处数据，不动脚本与骨架锁文件。

**Blast Radius:** docs

maxwell 的踩坑记录有 1.14 MB，GitHub 不渲染成网页（按纯文本显示），`#I-xxx` 打开后不会跳到那一条，需要页内搜索；旧仓 `feature/1.x.x` 上的同一份记录也是这样。

🤖 Generated with [Claude Code](https://claude.com/claude-code)
