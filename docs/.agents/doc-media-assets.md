# 文档媒体资产规范（doc-media-assets）

> 适用范围：`docs/**` 与仓库根 `README.md` 内的图片 / 动效 / 视频 / 交互 HTML。
> **本文只写判据与决策，不复述实现**：所有行为描述都指向代码坐标，代码变更时以代码为准。

## 1. 先判一件事：这篇文档进不进 wiki

`docs/**` 有 wiki 和 GitHub 两条渲染链路，媒体写法的选择完全由此决定。收哪些文件，单一事实源是
[`wiki_docs_settings.py`](../../apps/wiki/exporter/wiki_docs_settings.py)（`include_dirs` /
`include_root_readme` / `exclude_dir_names` / `exclude_suffixes`）。不想收某个一级目录，就把它从 `include_dirs` 里拿掉。

| 文档 | 进 wiki | 可用写法 |
| :--- | :---: | :--- |
| `docs/README.md`、`docs/{reference,research}/**.md` | ✅ | **仅**纯 markdown `![alt](相对路径)` |
| `docs/.agents/**`、仓库根 `README.md` | ❌ | 可用 `<picture>` / `<img width>` 等 GitHub 富标签 |

原因：[`wiki_docs_ingest.py`](../../apps/wiki/exporter/wiki_docs_ingest.py) 只重写 **markdown 语法**的链接和图片路径，
[`export_wiki_files.py`](../../apps/wiki/exporter/export_wiki_files.py) 再把用到的图打包进站点的 `/assets/repo/<仓库内路径>`。
**HTML 属性里的相对路径不在重写射程内**：`<source srcset>` 原样输出，在 wiki 静态站上 404；`<img src>` 写相对路径会被发布前的图片检查拦下，整次发布停住。引用式写法的图片（`![说明][图1]`）同样会让发布停住，一律用行内写法。

## 2. 决策表

| 需求 | 写法 | 约束 / 证据 |
| :--- | :--- | :--- |
| 静态图（进 wiki 的文档） | `![alt]` + 指向 `docs/assets/<域>/x.png` 的相对路径 | 打包进站点，线上地址是 `/assets/repo/<仓库内路径>`；文件不存在时发布会停 |
| 信源原图（精读引用第三方材料自带的图） | 本地 PNG 副本落 [`docs/assets/source-figures/<分组>/`](../assets/source-figures/README.md)，`![alt]` 相对路径嵌入，题注写出处与许可 | 不热链外站（活体网页会改图失链）；SVG 栅格化、透明底烘底；许可禁止再分发的默认只给链接（经用户明示决策入库的例外可入库，署名学习引用并在该目录 README 注明授权）；出处与许可登记在该目录 README |
| 双主题静态图（不进 wiki 的文档） | `<picture>` + `<source media="(prefers-color-scheme: …)">` | `<img>` 兜底必填 |
| 就地播放的动效 | **只有 GIF**（进 wiki 的文档写 `![]()`） | wiki 侧 [`MarkdownRenderer.tsx`](../../apps/wiki/src/components/markdown/MarkdownRenderer.tsx) 只在 `rehype-sanitize` 的 `defaultSchema` 上加白 `figure` / `figcaption`，默认白名单不含 `video` / `audio`，会被剥掉 |
| 高清视频 | 落盘 + markdown 链接，**不内嵌** | wiki 上非图片链接改写成 GitHub 源码页，点击可看但不内联 |
| 折叠长文本 / 图示源码 | `<details>` + `<summary>` | `defaultSchema` 含这两个标签；折叠内的 ```mermaid 由 `MermaidDiagram` 在 `useEffect` 里渲染，不依赖折叠状态 |
| 交互 HTML | markdown 链接 | wiki 上落到 GitHub 源码页，**无交互**，文案须如实说明「下载到本地打开」 |

## 3. 硬门限

- **单文件 ≤ 1,310,720 B（1280 KiB）**。选型阶段就要估算，别等落盘才撞；动效类一律按「帧间差分失效」保守估。
- **`docs/` 的改动必须已提交并推送才能发布**：[发布脚本](../../apps/wiki/scripts/publish-wiki-pages.sh)会检查文章和图片都提交过、`docs/` 没有未推送的提交（页面上指向源码的链接钉在提交上，没推送就是 404）。步骤见[部署指引 §3.5b](../reference/wiki/deployment.md#35b-发布到-github-pages)。

## 4. 已知有界降级

- wiki 的暗色态由 `<html data-color-scheme>` 驱动（[`wiki-color-scheme.ts`](../../apps/wiki/src/lib/wiki-color-scheme.ts)），而 `<img>` 内嵌 SVG 内部的 `@media (prefers-color-scheme)` 只读**系统**偏好，读不到这个属性。读者手动把 wiki 主题拨到与系统相反时，双主题 SVG 配色会反向。导出图自带不透明底色，只是观感差异；**进 wiki 的正文内嵌一律用单主题 PNG 规避**。

## 5. 架构图的派生链路

架构图走同一条单向链路，顺序不可逆（图目与文本源清单见 [`docs/assets/mermaid/README.md`](../assets/mermaid/README.md)）：

1. 改 [`docs/assets/mermaid/<分类>/<slug>.mmd`](../assets/mermaid/README.md)，**文本源以它为准**。`.mmd` 头部有 `%% source / %% slug / %% type / %% derived` 溯源注释，注释之后是图体；
2. 改图源 `docs/diagrams/<slug>/<slug>.json`（没有的图按 `.mmd` 新写一份），用 archify（Claude Code 的 `/archify` 技能）的 `finalize` 过四道门（validate / deliver / check / browser-check）生成 `docs/assets/architecture/<分类>/<slug>.html` 和回执；HTML 整体替换，**严禁手改**；
3. 回执里的绝对路径换成仓库内相对路径；
4. 在仓库根跑 [`capture-arch-diagram.mjs`](capture-arch-diagram.mjs) 采集 `<slug>-dark.png` / `<slug>-light.png`（文档内嵌一律用暗色 PNG）；
5. 核对消费文档中的引用（图片和 `.mmd` / `.html` 链接）。

```bash
node <archify 技能目录>/bin/archify.mjs finalize <类型> docs/diagrams/<slug>/<slug>.json docs/assets/architecture/<分类>/<slug>.html --quality showcase --repo-root "$PWD"
node docs/.agents/capture-arch-diagram.mjs --html docs/assets/architecture/<分类>/<slug>.html --out-dir docs/assets/architecture/<分类> --slug <slug>
```

**范围与例外**：`erDiagram` / `timeline` / `mindmap` / `quadrantChart` / `gantt` 等没有 archify 对应类型的块**原地保留**在原文档（不建 `.mmd`，避免文本源双份）；研究文档里直接写的 mermaid 代码块不进本管线。

采集脚本的关键事实（改脚本前必读）：

- 静态图走产物内置的 `Archify.exportMenu.run()`（`RASTER_SCALE=4` 原生矢量栅格化），**不用整页截图**：页面内的图受 reader 宽度上限约束，整页截图有效像素远低于内置导出。
- 拦截导出 blob 必须「记录但**透传**」`URL.createObjectURL`：`rasterize()` 会先为中间态 SVG 建一次 objectURL，吞掉它会让中间态 `Image` 永远 load 不了、导出**静默失败**。取 `seen[seen.length-1]`。
- PNG 尺寸断言按每图 viewBox 动态计算：两轴分别完整包含 viewBox ≥3×，且两轴缩放差 ≤40%，防半幅或空图。
- 零 npm 依赖，需要 Node 22 以上和本机 Chrome；Chrome 不在默认位置时用 `ARCHIFY_CHROME` 指定。
- 结束时打印交付收据：逐文件字节数和 1280 KiB 门判定。
