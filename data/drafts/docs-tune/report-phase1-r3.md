# 第一段第三轮返修报告：PR #30（docs-tune）

PR：https://github.com/ThreeFish-AI/maxwell/pull/30
分支：`docs-tune`（基于 `a3679de` 追加 5 个独立提交，一篇一提交）

## 1. 提交清单

| 提交号 | 文档 | 改动说明 |
|---|---|---|
| `25c6732` | `README.md` | 还原「它的规矩」「只」「都」「一起换」「在 Claude Code 里登记」「是给作者自己的站点写的」 |
| `e612470` | `docs/concepts/readme.md` | 补齐每条何时看提示，对齐「怎么量一个技能有没有用」，前移 README 指针到开篇 |
| `d01fc36` | `docs/concepts/framework.md` | 还原原理 2 的主会话链入主语和「本体」行大白话 |
| `2c4dcdc` | `docs/concepts/user-guide/quickstart.md` | 去掉多余的「最」字，补回「每一样打一行」表述 |
| `f746d6c` | `docs/concepts/user-guide/chat-essentials.md` | 按三档权限加不做类别重写表前引导句 |

## 2. 15 处逐条改前改后

### `README.md`（`25c6732`）

1. 首段：`这个仓库放的是它的正本规矩和攒下的东西` → `这个仓库放的是它的规矩和攒下的东西`
2. 一核五翼：`这里沿用名字和分工` → `这里只沿用名字和分工`
3. 目录节：`除了视频，家目录里的内容靠 [repo.py](skills/internalization/scripts/repo.py) 同步进这个仓库：` → `除了视频，家目录里的内容都进这个仓库，靠 [repo.py](skills/internalization/scripts/repo.py) 同步：`
4. 装法第 2 步：`要浏览器才读得出的网页用隔离 Playwright，登记命令：`claude mcp add -s user playwright -- npx @playwright/mcp@0.0.88 --isolated`。` → `要浏览器才读得出的网页用隔离的 Playwright，在 Claude Code 里登记：`claude mcp add -s user playwright -- npx @playwright/mcp@0.0.88 --isolated`。`（注：`假地址模式（fake-ip）` 在上一轮 `e92eba7` 已补回，本轮确认保留。）
5. 装法第 4 步：`作者自己的技能都在 GitHub 的 [ThreeFish-AI](https://github.com/ThreeFish-AI) 名下：` → `作者自己的技能在 GitHub 的 [ThreeFish-AI](https://github.com/ThreeFish-AI) 名下：`
6. 装法第 5 步：`（提交人和邮箱，邮箱前面那串数字是账号 ID，不换的话提交会记在作者名下）` → `（提交人和邮箱，邮箱前面那串数字是账号 ID，一起换，不换的话提交会记在作者名下）`
7. 搬到你的 Bot 上：`发布 Wiki（`publish_wiki.py`）只给作者自己的站点用，用不上可以整个跳过。` → `发布 Wiki（`publish_wiki.py`）是给作者自己的站点写的，用不上可以整个跳过。`

说明：首段「文档调优这一件派过 Antigravity 上的 Gemini」原样保留。

### `docs/concepts/readme.md`（`e612470`）

8. `技能怎么写` 条目：`以及怎么对照评测技能有没有用` → `以及怎么量一个技能有没有用`
9. 读者提示补齐：
   - 整体架构与入门：5 条全部还原原提示（`想看全貌时看。` / `第一次听说时看。` / `要装时看。` / `开始用时看。` / `想找对词时看。`）；其中 `认识 Maxwell` 末尾的 `，帮你判断要不要照搬` 改为 `。第一次听说时看。`
   - 日常使用（8 条）：依次补 `要收材料或搭知识库时看。` / `开始长期用、或想改记忆时看。` / `要跟进 AI 动态或查论文时看。` / `要交给它改代码或整理文档时看。` / `要加停定时或看懂巡检表时看。` / `需要它出成品或发布前看。` / `照着搭或想确认安全边界时看。` / `遇到卡点时按症状查。`
   - 机制与设计取舍（7 条）：依次补 `想搭自己的记忆规矩时看。` / `想了解检索和引文怎么保真时看。` / `想搞懂它凭什么算做完时看。` / `想用多 Agent 又怕互相放水时看。` / `想给自己的 Agent 写技能时看。` / `想看纠正和踩坑怎么回流时看。` / `要把个人项目公开时看。`
   - 开发与日常维护（2 条）：依次补 `要改规矩、技能或脚本时看。` / `长期跑着或准备换电脑时看。`
10. README 指针位置：末尾孤立的 `装法和目录总览见 [README](../../README.md)。` 挪到开头段末尾（「两边说法不一时以规矩为准。」之后）。

### `docs/concepts/framework.md`（`d01fc36`）

11. 原理 2：`开在别处的 worker 先把六个技能链进工作区` → `开在别处的 worker，派活时由主会话把六个技能链进它的工作区`
12. `本体` 行：`一直在的家目录。身份与权限（`SOUL.md`、`AGENTS.md`）、记忆（`MEMORY.md`、`memory/`）、技能和角色卡（`skills/`、`.claude/agents/`）、资产（`corpus/`、`data/`、`docs/`、`apps/`）以及隔离设置（`.claude/settings.json`）都在这里` → `整个家目录，一直在。我是谁（`SOUL.md`、`AGENTS.md`）、记得什么（`MEMORY.md`、`memory/`）、会什么（`skills/` 六个技能、`.claude/agents/` 角色卡）、有什么（`corpus/`、`data/`、`docs/`、`apps/`）、不许碰什么（`.claude/settings.json`）`

### `docs/concepts/user-guide/quickstart.md`（`2c4dcdc`）

13. 试金石：`表里最后一行是最管用的试金石：` → `表里最后一行是管用的试金石：`
14. 自检输出：`自检逐样打「好」或「要看」` → `自检每一样打一行「好」或「要看」`

### `docs/concepts/user-guide/chat-essentials.md`（`f746d6c`）

15. 第 34 行表前引导句：`动作按风险分成四档，只有第一档不用你提前点头：` → `下面前三档要点头的程度不一样，最后一类是根本不做的：`

## 3. 验证与检查结果

- `python3 data/checks/readme/check.py 1 2 3 4 5 6`：全部通过（链接和锚点、被引用的两处、技能表、数字有出处、在跑的写了、写法）。
- 硬折行检测（6 份）：`hardwrap=OK`。
- `public_check.py --git "$PWD" --base origin/main`：`扫了 19 份，没有命中`。
- GitHub CI（PR #30，run `52670214702`，提交 `f746d6c`）：全部通过（`公开扫描` 14s、`改了哪块` 13s、`全部通过` 3s，其余 6 项因只改文档按预期跳过，0 失败 0 取消）。

未改动其他文档、代码、配置或 `docs/.agents/issue.md`，未合并。
