修 [网站几处小毛病](item:163) 时量出来、看见的，原来就有，那次没动。不急，下次动网站时一起修。位置钉在 PR #46 的 `ee3c84dc4`。

1. 屏幕宽 769 以上，长公式右边看不全，滑也滑不到。宽 800 时 4 页：`179-harness-to-harness2`、`240-skill-adapter`、`ai-agent-v1-1-pdf`、`attention-is-all-you-need-pdf`；手机横过来（844）是前三页。从 `apps/wiki/src/styles/components/markdown.css:85` 那个 `max-width: 768px` 放宽起步，代价是 800 宽的样子会变，要重新比一遍。
2. 说明页的角色表在 GitHub 上把「慧眼 · 感知」折成两行：`docs/concepts/framework.md:42`、`docs/concepts/user-guide/skills-basics.md:15`。README 那张换成 HTML 表格就好了，照着改；网站上怎么显示要一起看。
3. 目录还有 4 条点不动，在两篇论文里，标题里都有公式：`apps/wiki/src/lib/markdown-headings.ts:37`，原因在 I-305。
4. 手机 390 宽看图谱，右上角那排按钮盖住左上角的版本号：`apps/wiki/src/styles/components/graph.css:106`。
5. 只改 `docs/concepts` 的 PR 不跑网站测试：`.github/workflows/checks.yml:53` 的过滤条件没有它。动 `.github` 按高风险走。
6. `ai-agent-v1-1-pdf` 那页一打开，控制台就报 React #418（服务端和浏览器画的不一样），线上现在也有。
7. 两条站内链接打不开：《Agentic AI》综述里的 `2024`，和 `ai-agent-v1-1-pdf` 里的 `/docs`，都是收录的正文自带的。
8. 作者名太长时，前面的圆头像被挤成椭圆。
