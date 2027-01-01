# 手机不晃：全站量表

量的是 `document.documentElement.scrollWidth`。本地成品，全站每一页，手机模式，等字体、图、mermaid 图都到位再量。

| | 引擎 | 屏宽 | 量了几页 | 超出几页 | 最宽 | 最宽的是哪页 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 改前（871bd08） | Chromium | 390 | 173 | 11 | 752 | `/wiki/harness-engineering/paper/ai-agent-v1-1-pdf/` |
| 改前（871bd08） | Chromium | 360 | 173 | 11 | 752 | `/wiki/harness-engineering/paper/ai-agent-v1-1-pdf/` |
| 改前（871bd08） | Chromium | 320 | 173 | 11 | 752 | `/wiki/harness-engineering/paper/ai-agent-v1-1-pdf/` |
| 改前（871bd08） | WebKit（iPhone 的 Safari 内核） | 390 | 173 | 11 | 752 | `/wiki/harness-engineering/paper/ai-agent-v1-1-pdf/` |
| 改前（871bd08） | WebKit（iPhone 的 Safari 内核） | 360 | 173 | 11 | 752 | `/wiki/harness-engineering/paper/ai-agent-v1-1-pdf/` |
| 改前（871bd08） | WebKit（iPhone 的 Safari 内核） | 320 | 173 | 11 | 752 | `/wiki/harness-engineering/paper/ai-agent-v1-1-pdf/` |
| 改后 | Chromium | 390 | 173 | 0 | 390 | 都等于屏宽 |
| 改后 | Chromium | 360 | 173 | 0 | 360 | 都等于屏宽 |
| 改后 | Chromium | 320 | 173 | 0 | 320 | 都等于屏宽 |
| 改后 | WebKit（iPhone 的 Safari 内核） | 390 | 173 | 0 | 390 | 都等于屏宽 |
| 改后 | WebKit（iPhone 的 Safari 内核） | 360 | 173 | 0 | 360 | 都等于屏宽 |
| 改后 | WebKit（iPhone 的 Safari 内核） | 320 | 173 | 0 | 320 | 都等于屏宽 |

## 改前超出的页（Chromium 390 / 360 / 320 → 改后）

| 页 | 改前 | 改后 | 撑宽的是什么 |
| --- | --- | --- | --- |
| `/wiki/harness-engineering/paper/ai-agent-v1-1-pdf/` | 752 / 752 / 752 | 390 / 360 / 320 | 独行公式 |
| `/maxwell/research/agent-harness/179-harness-to-harness2/` | 706 / 706 / 706 | 390 / 360 / 320 | 独行公式 |
| `/maxwell/research/agent-infra/240-skill-adapter/` | 654 / 654 / 654 | 390 / 360 / 320 | 行内公式 |
| `/wiki/harness-engineering/paper/attention-is-all-you-need-pdf/` | 575 / 575 / 576 | 390 / 360 / 320 | 独行公式 |
| `/wiki/harness-engineering/paper/skillopt-lite-better-and-faster-agent-self-evolution-via-one-line-of-vibe-pdf/` | 523 / 523 / 523 | 390 / 360 / 320 | 独行公式 |
| `/maxwell/research/cognitive-context/010-context-engineering/` | 509 / 509 / 509 | 390 / 360 / 320 | 独行公式 |
| `/wiki/harness-engineering/paper/context-engineering-2-0-the-context-of-context-engineering-pdf/` | 492 / 492 / 492 | 390 / 360 / 320 | 独行公式 |
| `/wiki/harness-engineering/paper/self-improving-agents-in-the-era-of-experience-a-survey-of-self-to-meta-evolution-pdf/` | 492 / 491 / 492 | 390 / 360 / 320 | 独行公式 |
| `/maxwell/research/retrieval-storage/031-vector-databases-selection/` | 459 / 459 / 459 | 390 / 360 / 320 | 独行公式 |
| `/maxwell/research/retrieval-storage/030-vector-search-algorithm/` | 421 / 421 / 422 | 390 / 360 / 320 | 独行公式 |
| `/wiki/harness-engineering/paper/2606-09498v1-pdf/` | 395 / 395 / 395 | 390 / 360 / 320 | 独行公式；360 和 320 还有作者栏里的一串邮箱 |

每一页的数在 `r2-width-before.csv` 和 `r2-width-after.csv`。

`ai-agent-v1-1-pdf` 有几次图没等齐就量了，又单独等 106 张图全到齐量过一遍，两个引擎、三种宽度都等于屏宽。
