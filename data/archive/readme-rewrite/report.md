# PR #41 评审修订报告

- **PR**：https://github.com/ThreeFish-AI/maxwell/pull/41（`readme-rewrite` -> `main`，最新提交 `56da669`，状态 `MERGEABLE`，未合并）
- **README 规模**：109 行、9,538 字节（130 行、10,000 字节以内）。

## 12 条评审项修改定位

1. `README.md:104`：「见上一节」改为 `见[收录的原文](#收录的原文)`。
2. `README.md:109`：「除视频外」改为「除视频成片和配音外」。
3. `docs/concepts/design/skills.md:55`：照 `data/plan/replace-negentropy.md:70` 改为 `perception`、`contemplation`、`influence` 各有一项带上更好；找根因和挑毛病四道题打平，语料库问答不带也全对。
4. `docs/concepts/user-guide/install.md:16`（第 4 步）：「有毛病用 `rsi` 送回它自己的仓库改」改为「有毛病送回它自己的仓库改」。
5. `docs/concepts/framework.md:84` 与 `README.md:109`：两处来历均补上「精读、语料库、视频工程和两个程序都是从那边搬过来的」。
6. `docs/concepts/user-guide/skills-scheduling.md:21-25`：补入截至 2026-12-29 的三条定时产出数（简报 3 期、仓库存 2 期；周报 2 份存 `data/reports/weekly/`；巡检清工作区 26 条记 `data/ledger/patrol.jsonl`）。
7. `README.md:105` 与 `docs/concepts/user-guide/reports-and-publishing.md:56`：`171 个网址` 后补「（连目录页和报错页都算）」；发布 Wiki 节补「全部精读、说明页和两个程序的参考说明都在站上，语料库的文章只上了挑出来的一部分」。
8. `README.md:67`：`langchao-zhidian-4e` 注上《浪潮之巅》第四版。
9. `README.md:11`：开头补清「主会话是跟你说话的那个会话（🔮 本我 · 调度核心……），worker 是为一件活单开的会话」。
10. `README.md:49`：「逐跳只放公网」改为「取网页只连公网，跳转的每一跳都查」。
11. `README.md:63`：「现阶段边界」改为「还没做到的」，点出 `internalization`、`daily-brief`、`action` 三个技能还没做过对照。
12. `README.md:5` 与 `README.md:109`：删掉「文里「主人」指使用者，「我」指 Bot。」（正文无这两词）；语料库原文版权只在 `README.md:82` 说一遍，`README.md:109` 只写本仓自写代码与说明采用 MIT 许可。

## 验证与 CI 结果

- `python3 -B /Users/cm.huang/.orca/bots/attention/data/checks/readme/check.py 1 2 3 4 5 6`：全部通过（`uncited` 无条目）。
- `python3 -B /Users/cm.huang/.orca/bots/attention/skills/influence/scripts/public_check.py --git "$PWD" --base origin/main`：扫 35 份 0 命中，看过名单里的 2 张 PNG 放行，仅剩 `maxwell--framework.html` 报内置 SVG 图标未扫。
- CI run `52764218439`（PR #41，`56da669`）：`改了哪块` SUCCESS（12s）、`脚本` SUCCESS（7m0s，首次因 GitHub `macos-26` arm64 runner 容量不足取消，重跑一次通过）、其余 5 项 SKIPPED；`公开扫描`（14s）与 `全部通过`（3s）按预期 FAILURE。
