# Maxwell 角色图标换代（方案 A · 7C 双色几何）

目的：把对外展示文档（`README.md`、`docs/concepts/` 与线上 Wiki）以及 Maxwell 架构图里的系统 Emoji，换成与 `data/brand/icon-7c.svg` 同源的简约透明背景矢量图标。

## 1. 8 个透明背景 SVG 资产

目录：`data/brand/faculties/`，全部为纯矢量 SVG，无底色 `<rect>`，不内嵌图片（`data:` 链接），属性统一 `xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none"`（固有尺寸 18×18，纯 Markdown `![]()` 在 GitHub 和 Wiki 均按行内尺寸渲染；5 个主色经 WCAG 校验：深底 ≥ 4.8:1，白底 ≥ 3.1:1）。

1. `data/brand/faculties/core.svg`（本我 · 调度核心，替换 `🔮`）：
```xml
<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none">
  <ellipse cx="12" cy="12" rx="9.6" ry="3.8" transform="rotate(-32 12 12)" stroke="#956CF8" stroke-width="1.45" stroke-opacity="0.82"/>
  <ellipse cx="12" cy="12" rx="9.6" ry="3.8" transform="rotate(28 12 12)" stroke="#0C9CD8" stroke-width="1.45" stroke-opacity="0.82"/>
  <circle cx="12" cy="12" r="4.5" fill="#956CF8" fill-opacity="0.16" stroke="#94A3B8" stroke-width="1.35"/>
  <path d="M8.9 12H10.2L11.1 9.9L12.8 14.1L13.7 12H15.1" stroke="#38BDF8" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
```

2. `data/brand/faculties/perception.svg`（慧眼 · 感知，替换 `👁️`）：
```xml
<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none">
  <path d="M2.4 12C5.1 7.1 8.4 5.2 12 5.2C15.6 5.2 18.9 7.1 21.6 12C18.9 16.9 15.6 18.8 12 18.8C8.4 18.8 5.1 16.9 2.4 12Z" fill="#0C9CD8" fill-opacity="0.14" stroke="#0C9CD8" stroke-width="1.75" stroke-linejoin="round"/>
  <circle cx="12" cy="12" r="3.6" fill="#0C9CD8" fill-opacity="0.20" stroke="#0C9CD8" stroke-width="1.55"/>
  <circle cx="12" cy="12" r="1.45" fill="#0C9CD8"/>
</svg>
```

3. `data/brand/faculties/internalization.svg`（本心 · 内化，替换 `💎`）：
```xml
<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none">
  <path d="M12 2.4L19.2 12L12 21.6L4.8 12Z" fill="#0D9F6E" fill-opacity="0.14" stroke="#0D9F6E" stroke-width="1.75" stroke-linejoin="round"/>
  <path d="M4.8 12L12 14.3L19.2 12" stroke="#0D9F6E" stroke-width="1.2" stroke-opacity="0.5"/>
  <path d="M12 8.2L15.1 12L12 15.8L8.9 12Z" fill="#0D9F6E" fill-opacity="0.26" stroke="#0D9F6E" stroke-width="1.45" stroke-linejoin="round"/>
  <circle cx="12" cy="12" r="1.25" fill="#0D9F6E"/>
</svg>
```

4. `data/brand/faculties/contemplation.svg`（元神 · 坐照，替换 `🧠`）：
```xml
<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none">
  <ellipse cx="12" cy="12" rx="9.4" ry="4.1" transform="rotate(-32 12 12)" stroke="#956CF8" stroke-width="1.55" stroke-opacity="0.72"/>
  <path d="M12 4.5C12.5 9.1 14.9 11.5 19.5 12C14.9 12.5 12.5 14.9 12 19.5C11.5 14.9 9.1 12.5 4.5 12C9.1 11.5 11.5 9.1 12 4.5Z" fill="#956CF8" fill-opacity="0.22" stroke="#956CF8" stroke-width="1.65" stroke-linejoin="round"/>
  <circle cx="19.95" cy="7.02" r="1.5" fill="#956CF8"/>
</svg>
```

5. `data/brand/faculties/action.svg`（妙手 · 知行，替换 `✋`）：
```xml
<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none">
  <path d="M13.6 2.8L5.4 13.2H11.6L10.4 21.2L18.6 10.8H12.4L13.6 2.8Z" fill="#D97706" fill-opacity="0.20" stroke="#D97706" stroke-width="1.75" stroke-linejoin="round"/>
  <circle cx="18.6" cy="5.4" r="1.4" fill="#D97706"/>
</svg>
```

6. `data/brand/faculties/influence.svg`（喉舌 · 影响，替换 `🗣️`）：
```xml
<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none">
  <circle cx="6.2" cy="12" r="2.6" fill="#EC4869" fill-opacity="0.22" stroke="#EC4869" stroke-width="1.65"/>
  <circle cx="6.2" cy="12" r="1.1" fill="#EC4869"/>
  <path d="M10.4 8.3A5.6 5.6 0 0 1 10.4 15.7" stroke="#EC4869" stroke-width="1.75" stroke-linecap="round"/>
  <path d="M13.6 5.9A9.6 9.6 0 0 1 13.6 18.1" stroke="#EC4869" stroke-width="1.75" stroke-linecap="round" stroke-opacity="0.82"/>
  <path d="M16.9 3.6A13.6 13.6 0 0 1 16.9 20.4" stroke="#EC4869" stroke-width="1.65" stroke-linecap="round" stroke-opacity="0.52"/>
</svg>
```

7. `data/brand/faculties/daily-brief.svg`（听潮亭 · 简报，替换 `🌊`）：
```xml
<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none">
  <circle cx="12" cy="6.2" r="1.7" fill="#0891B2" fill-opacity="0.25" stroke="#0891B2" stroke-width="1.5"/>
  <path d="M3 12.2C5 10.2 7 10.2 9 12.2C11 14.2 13 14.2 15 12.2C17 10.2 19 10.2 21 12.2" stroke="#0891B2" stroke-width="1.75" stroke-linecap="round"/>
  <path d="M3.8 17C5.5 15.3 7.3 15.3 9 17C10.7 18.7 12.5 18.7 14.2 17C15.9 15.3 17.7 15.3 19.4 17" stroke="#0891B2" stroke-width="1.65" stroke-linecap="round" stroke-opacity="0.62"/>
</svg>
```

8. `data/brand/faculties/reviewer.svg`（护道人 · 评审，替换 `🛡️`）：
```xml
<svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none">
  <path d="M12 2.8L19 5.5V11.4C19 16.1 16 19.5 12 21.3C8 19.5 5 16.1 5 11.4V5.5L12 2.8Z" fill="#7B8798" fill-opacity="0.16" stroke="#7B8798" stroke-width="1.7" stroke-linejoin="round"/>
  <path d="M9.1 12.1L11.2 14.2L15.2 9.9" stroke="#7B8798" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
```

## 2. 文档替换范围

- `README.md`：第 11、20–24、26 行全部 8 个角色。可用纯 Markdown `![](data/brand/faculties/<name>.svg)` 或 `<img src="data/brand/faculties/<name>.svg" width="18" height="18" alt="">`（保证行内居中对齐，且过 `data/checks/readme/check.py`）。
- 进 Wiki 的 4 篇说明页，按 `docs/.agents/doc-media-assets.md` 必须用纯 Markdown 空 alt 写法 `![](<相对路径>)`（导出器打包到 `/assets/repo/data/brand/faculties/<name>.svg`，TOC 的 `extractHeadings()` 不会带入图片标记）：
  - `docs/concepts/framework.md`（8 个角色）
  - `docs/concepts/user-guide/overview.md`（五系部 + 听潮亭）
  - `docs/concepts/user-guide/skills-basics.md`（6 个 H2 标题）
  - `docs/concepts/subsystems/040-routine-multi-agent-faculty.md`（本我、护道人、慧眼）

## 3. Wiki 行内小图样式与单测

- `apps/wiki/src/components/markdown/ZoomableImage.tsx`：识别行内图标（`/data/brand/faculties/` 路径或 `width <= 32`），渲染为普通行内 `<img>`（不绑 Lightbox 点击和键盘事件、不加 `cursor: zoom-in`、不加圆角）。
- `apps/wiki/src/styles/components/markdown.css`：为行内图标设 `display: inline-block; vertical-align: -0.2em; margin: 0 0.35em 0 0; border-radius: 0; cursor: default;`（不触发 `.wiki-markdown-body img` 的 `margin: 0.75rem 0`）。
- `apps/wiki/tests/components/MarkdownRenderer.test.tsx`：补一条单测覆盖行内图标渲染、无 Lightbox 弹窗。

## 4. 两张架构图（主人 2026-12-30 已定：去 Emoji，换 archify 内置线性图标并重出图）

`maxwell--faculties`（6 处 Emoji）和 `maxwell--framework`（8 处 Emoji）走 `archify` 3.4.0 管线（`/Users/cm.huang/.agents/skills/archify/bin/archify.mjs`）。经查 `common.schema.json`，`archify` 的 `nodeIcon` 只支持 49 个内置单色线性图标或 `"none"`，不支持本地自定义 `.svg`，且 `docs/.agents/doc-media-assets.md` 禁止手改生成的 HTML。

按主人拍板的方案落地，只动这两张图对应的 12 个文件：

- `docs/assets/mermaid/maxwell/maxwell--faculties.mmd`、`docs/diagrams/maxwell--faculties/maxwell--faculties.json`、`docs/assets/architecture/maxwell/maxwell--faculties.{html,finalize-summary.json}`、`docs/assets/architecture/maxwell/maxwell--faculties-{dark,light}.png`
- `docs/assets/mermaid/maxwell/maxwell--framework.mmd`、`docs/diagrams/maxwell--framework/maxwell--framework.json`、`docs/assets/architecture/maxwell/maxwell--framework.{html,finalize-summary.json}`、`docs/assets/architecture/maxwell/maxwell--framework-{dark,light}.png`

具体要求：

1. 两份 `.mmd` 和两份 `.json` 里的节点文案全部去掉角色 Emoji（`🔮`、`👁️`、`💎`、`🧠`、`✋`、`🗣️`、`🌊`、`🛡️`）。
2. 两份 `.json` 的节点 `icon` 统一改为以下内置线性 `nodeIcon`（已核全部在 `common.schema.json` 枚举内）：
   - 本我（`core` / `main`）：`ai`
   - 慧眼（`perception` / `r_perception`）：`eye`
   - 本心（`internalization` / `r_internalization`）：`bookmark`
   - 元神（`contemplation` / `r_contemplation`）：`star`
   - 妙手（`action` / `r_action`）：`tool`
   - 喉舌（`influence` / `r_influence`）：`globe`
   - 听潮亭（`timed`）：`bell`
   - 护道人（`reviewer`）：`security`
3. `maxwell--framework.json` 左侧 5 个系部卡片当前为 `116×38`，加上 `nodeIcon` 后若宽度不够、出现文字截断或拥挤，允许适度调宽该组卡片并同步调整关联边界与连线坐标，直到 `archify finalize` 四门全过且渲染截图无遮挡截断。
4. 重出图严格走 `docs/.agents/doc-media-assets.md` §5 链路：加环境变量 `ARCHIFY_UPDATE_NOTICE_DISABLED=1` 跑 `archify finalize architecture … --quality showcase --repo-root "$PWD"`（确保 HTML 里不含「Archify 新版本可用」更新横幅），回执路径转仓库相对路径，再用 `node docs/.agents/capture-arch-diagram.mjs` 重新采集 `-dark.png` 和 `-light.png`（单文件 ≤ 1280 KiB）。

## 5. 准改文件边界与公开扫描口径

- **准改/新增文件白名单**：
  - 新增 8 个 SVG：`data/brand/faculties/{core,perception,internalization,contemplation,action,influence,daily-brief,reviewer}.svg`
  - 5 篇文档：`README.md`、`docs/concepts/framework.md`、`docs/concepts/user-guide/overview.md`、`docs/concepts/user-guide/skills-basics.md`、`docs/concepts/subsystems/040-routine-multi-agent-faculty.md`
  - Wiki 行内小图与单测：`apps/wiki/src/components/markdown/ZoomableImage.tsx`、`apps/wiki/src/styles/components/markdown.css`、`apps/wiki/tests/components/MarkdownRenderer.test.tsx`（若导出或样式涉及少量相邻单元测试文件，须有明确关联，不得动无关模块）
  - 两张架构图共 12 个文件（见 §4）
  - 仅在踩到新坑时允许追加 `docs/.agents/issue.md`
- **公开扫描口径**：
  - 8 个新 `.svg` 和所有改过的 `.md`、`.tsx`、`.css`、`.mmd`、`.json` 走 `public_check.py --git` 必须 0 条敏感命中、0 条未扫提示。
  - 重出的 4 张 PNG 在协调者目视登记 `data/private-cleared.json` 前会被 `public_check.py` 报未看过；两份 archify HTML 因含内置的 SVG 图标（`data:` 链接）同样会被 `public_check.py` 报未扫（与 main 一致）。验收脚本在检查公开扫描时应验证：零条敏感命中，且未扫项仅限这 2 份 archify HTML 和未登记的这 4 张新 PNG（登记放行后 4 张 PNG 应转放行）。

## 不做

- 不动给模型读的纯文本规约和配置：`SOUL.md`、`MEMORY.md`、`skills/**`、`.claude/**`、`.github/**`。
- 不动精读笔记 `docs/research/**` 和语料库 `corpus/**`。
- 不手改 archify 生成的 HTML，不绕过 `archify finalize` 门禁。
- 本 PR 不自动发布线上 Wiki（与 PR #41、护道人改法按主人安排合完再发）。
