图标换代（PR #43）评审和交活时看见的，都没改，下次动网站时一起修。位置钉在 main `25a498419`。

1. 论文《Code as Agent Harness》里两张宽 32 的小图比同排低 15px、点了不放大：`apps/wiki/src/components/markdown/ZoomableImage.tsx:56` 的「宽不超过 32 就当行内小图」管到了全站，删掉这条，只留按 `data/brand/faculties/` 目录认的那条，图标不受影响。
2. 标题里图标跟着字号变大那条样式（`apps/wiki/src/styles/components/markdown.css:100-103`）没有单测盯着，小图分支的宽高和 `style` 透传也没有，各补一条。
3. 每页的「跳到正文」点了没反应：`apps/wiki/src/app/layout.tsx:63` 指向 `#wiki-main`，页面里没有这个 id。
4. 390 宽的手机上顶栏比屏幕宽 135px，页面能左右晃。
5. 标题开头放图会断右侧目录：根因是 `apps/wiki/src/lib/markdown-headings.ts` 算锚点前多一次 `trim()`，现在用 `&nbsp;` 绕着（I-305）。
6. README 角色表第一列太窄，「慧眼 · 感知」折成两行，换图标之前就这样。
