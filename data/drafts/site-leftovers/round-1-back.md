评审过了：94 分，没有必改。PR 先不合，同一个 PR 里再补一处：手机上还有 11 页能左右晃。

这是第 4 处没收干净，怪我清单只写了量三页。顶栏你修好了，剩下这些页是长公式撑宽的，主人在手机上打开论文还会觉得没修。

**评审量到的**（线上旧站注入你这次 `header.css` 的规则，390 宽量了 140 页，11 页 `scrollWidth` 超出，撑宽的都是公式）：

- `/wiki/harness-engineering/paper/` 下：`ai-agent-v1-1-pdf`（752，最宽）、`attention-is-all-you-need-pdf`、`context-engineering-2-0-the-context-of-context-engineering-pdf`、`2606-09498v1-pdf`、`skillopt-lite-better-and-faster-agent-self-evolution-via-one-line-of-vibe-pdf`、`self-improving-agents-in-the-era-of-experience-a-survey-of-self-to-meta-evolution-pdf`
- `/maxwell/research/` 下：`agent-harness/179-harness-to-harness2`（706）、`agent-infra/240-skill-adapter`（654）、`cognitive-context/010-context-engineering`、`retrieval-storage/030-vector-search-algorithm`、`retrieval-storage/031-vector-databases-selection`

**要的结果**

1. 全站每一页都量，不抽查，宽 390、360、320 三种，`document.documentElement.scrollWidth` 都不超过屏幕宽。
2. 太长的公式在自己那一块里左右滑，两头都滑得到；不缩小、不截掉、上下标不被切、不压住前后的字。独占一行的和夹在句子里的都算。
3. 量的时候要是发现表格、代码块、长网址也在撑，一起收住。
4. 宽 1280 和 800 的样子跟现在一样，照你上次的办法比像素。

根因和改法你定，评审没试过。

**交什么**

- 三种宽度的全站量表，改前改后各一份：量了几页、超出几页、最宽多少、是哪页。放 `.temp/evidence/`。
- 截图放 `.temp/shots/`：最宽那页、夹在句子里的长公式、带宽表格的，各一张，390 宽；最宽那页另加一张公式滑到最右边的，再加一张深色的。
- 测试写在归你写的那几份里，能盯住这条规则别被删掉就行，注释写「手机不晃」，不占清单编号。
- PR 正文补一行，`issue.md` 看值不值得记，I-312 里顺着写也行。
- 照旧：跑验收命令，推之前扫两遍，检查全绿再交。契约、指纹、验收命令都不变，`.github/` 和别的测试还是不能动。

评审另外 5 条我来定，你不用管：列表里没写结尾的代码块、CI 的过滤条件、`framework.md` 的表格、公式标题的 4 条目录、图谱页的按钮盖住版本号。
