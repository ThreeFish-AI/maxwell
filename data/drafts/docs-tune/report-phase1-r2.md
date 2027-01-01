# 第一段返修报告：PR #30（docs-tune）

PR：https://github.com/ThreeFish-AI/maxwell/pull/30
分支：`docs-tune`（基于上一轮 `44cf829` 追加 4 个独立提交，一篇一提交）

## 1. 提交清单

| 提交号 | 文档 | 改动说明 |
|---|---|---|
| `e92eba7` | `README.md` | 改准执行代理事实，补回安装理由、扫不了的主语和自然说法 |
| `f0738b3` | `docs/concepts/framework.md` | 把通则放回两处例外前面 |
| `c4fdc8a` | `docs/concepts/user-guide/overview.md` | 改用 Orca 里能调用的本地 Agent 说法 |
| `a3679de` | `docs/concepts/user-guide/quickstart.md` | 前提条件改为 Orca 和本地 Agent |

## 2. 逐处改前改后

### (1) 「谁在干活」三句

- `README.md` 首屏：
  - 改前：`到现在为止，主会话、worker 和三条定时跑的都是 Claude Code，别的 Agent 还没在 Maxwell 的活上跑过。`
  - 改后：`到现在为止，多数活是 Claude Code 干的（主会话和三条定时跑的也都是它），文档调优这一件派过 Antigravity 上的 Gemini；别的 Agent 还没在 Maxwell 的活上验过。`
- `docs/concepts/user-guide/overview.md` 第 13 行：
  - 改前：`Maxwell 是一个跑在 [Orca](https://github.com/stablyai/orca) 里的个人 Bot，用 Claude Code 干活，把散的信息变成查得到的知识、讲得清的内容、验收过的代码。`
  - 改后：`Maxwell 是一个跑在 [Orca](https://github.com/stablyai/orca) 里的个人 Bot，用 Orca 里能调用的本地 Agent 干活，把散的信息变成查得到的知识、讲得清的内容、验收过的代码。`
- `docs/concepts/user-guide/quickstart.md` 第 14 行：
  - 改前：`- **Orca 和 Claude Code**。Bot、会话、定时和事项归 Orca，模型由 Claude Code 跑。`
  - 改后：`- **Orca 和本地 Agent**。Bot、会话、定时和事项归 Orca，活交给 Orca 里能调用的本地 Agent 跑；装法按 Claude Code 写，换别的 Agent 要自己补几样（见 README）。`

### (2) `README.md` 补回三处理由和中文解释

- 装法第 2 步：
  - 改前：`代理软件要关掉 fake-ip：`
  - 改后：`代理软件要关掉假地址模式（fake-ip）：`
- 装法第 3 步：
  - 改前：`安装依赖关在系统沙箱里；转换时没套沙箱，只收信得过的 PDF。`
  - 改后：`装依赖会执行别人的代码，所以安装关在系统沙箱里；转换时没套沙箱，只收信得过的 PDF。`
- 装法第 4 步：
  - 改前：`它们等于给 Bot 的指令，只链接、不拷贝：克隆到本机后，在 ~/.claude/skills/ 下建同名链接指过去。`
  - 改后：`它们等于给 Bot 的指令，源头在各自的仓库，只链接、不拷贝：克隆到本机后，在 ~/.claude/skills/ 下建同名链接指过去。`

### (3) `README.md` 表里 `public_check.py` 一格补回主语

- 改前：`扫已公开仓库（--published、--history）时只报个数，加 --all 才列名字。`
- 改后：`扫已经公开的仓库（--published、--history）时，扫不了的只报个数，加 --all 才列名字。`

### (4) `README.md` 四处改回自然说法

- 表里 `brief.py` 一格：
  - 改前：`只读自己的程序、uv 装的 Python、数据和新闻来源配置，只写一个文件夹；碰不到剪贴板、屏幕、系统设置、别的程序通道和本机端口（查域名和走代理除外），也不能在沙箱外另开程序。`
  - 改后：`只读得到自己的程序、uv 装的 Python、数据和新闻来源的配置，只写得进一个文件夹；剪贴板、屏幕、系统设置、别的程序的通道和本机端口都碰不到（查域名和走代理除外），也不能叫系统在沙箱外面另开程序。`
- 装法第 12 步：
  - 改前：`逐样打「好」或「要看」：缺程序、索引未建、gh 未登录、定时未开、外部技能和全局规约没链上或版本对不上清单，都会点名，全部检查项见[日常维护](docs/concepts/operations/maintenance.md)。`
  - 改后：`逐样打「好」或「要看」：缺哪个程序、索引建没建、gh 登没登录、定时开没开、外部技能和全局规约有没有链上或者版本跟清单对不对得上，都会点名。它查哪几样见[日常维护](docs/concepts/operations/maintenance.md)。`
- 「本仓」「原仓」改回：
  - 目录节：`除视频外，家目录内容靠 [repo.py](skills/internalization/scripts/repo.py) 同步进本仓：` → `除了视频，家目录里的内容靠 [repo.py](skills/internalization/scripts/repo.py) 同步进这个仓库：`
  - 装法第 4 步：`有毛病用 rsi 送回原仓改，不在这里改。` → `有毛病用 rsi 送回它自己的仓库改，不在这里改。`
- 目录节指针改具体：
  - 改前：`同步规则和冲突处理见[改它自己](docs/concepts/operations/development.md)。`
  - 改后：`哪些进、哪些不进，两边都改过怎么办，见[改它自己](docs/concepts/operations/development.md)。`

### (5) `docs/concepts/framework.md` 通则放回例外前面

- 改前：`两处例外：小改动（一个根因、两个文件以内、一眼看得出对错）由主会话看完 diff 直接问你，不单开评审；不进仓库的活不开 PR，你点头就算完。一步能做完的事主会话自己做，不走这一圈；分工细节见 [主会话、worker 和评审](subsystems/040-routine-multi-agent-faculty.md)。`
- 改后：先写 `一步能做完的事主会话直接做，不走这一圈；别的活一律派给 worker，分工细节见 [主会话、worker 和评审](subsystems/040-routine-multi-agent-faculty.md)。`，空一行后再写 `两处例外：小改动（一个根因、两个文件以内、一眼看得出对错）由主会话看完 diff 直接问你，不单开评审；不进仓库的活不开 PR，你点头就算完。`

## 3. 验证与检查结果

- `python3 data/checks/readme/check.py 1 2 3 4 5 6`：全部通过（第 7 项仅因本 PR 同时改了 `docs/concepts/` 下的 5 份说明页按预期报错）。
- 硬折行检测（6 份）：`hardwrap=OK`。
- `public_check.py --git "$PWD" --base origin/main`：`扫了 14 份，没有命中`。
- GitHub CI（PR #30，run `52669602535`，提交 `a3679de`）：全部通过（`公开扫描` 13s、`改了哪块` 15s、`全部通过` 2s，其余 6 项因只改文档按预期跳过，0 失败 0 取消）。

未改动其他文档、代码、配置或 `docs/.agents/issue.md`，未合并。
