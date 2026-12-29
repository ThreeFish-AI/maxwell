# 外部技能自检那一段的 review-once 记录

已收敛（独立复审）：对 `skills/internalization/scripts/home.py` 新写的那一段跑了三次 review-once，一共修掉 5 处（4 处 P3、1 处 P2），最后一次过门时独立 reviewer 没有 Finding，`Home` 的 14 项和 `Place` 的 1 项测试在最后一次改动之后通过。前两次运行的结论没有留到最后，原因见「前两次运行」。

## 结论

| 字段 | 内容 |
|---|---|
| Review 状态 | 已收敛（独立复审） |
| 运行 Mode | Git fallback，这个会话没有 Conductor 的 Diff 和 Comments 工具 |
| 审查范围 | 收窄：`skills/internalization/scripts/home.py` 里这次新写的五处（`import` 多的 `pwd`、常量 `MANIFEST`、`real_home()`、`external()`、`CHECKS` 末尾多的 `external`）。来源原话「用它评这次改动里的 skills/internalization/scripts/home.py（你新写的那段）」，默认范围是工作区全部改动 |
| Review 轮次 | 最后一次运行 1 轮；前两次分别是 1 轮和 2 轮 |
| 运行预算 | S 档（51 行新增、2 行删除，不是机械类改动）。最后一次运行从起点到过门返回约 245 秒。Token：reviewer 四个实例实测 86,731、68,445、73,275、75,523；主 Agent 三次运行合计估算约 4M（按每轮上下文 15 万到 18 万 token、二十几轮估，没有实测） |
| 收敛方式 | 独立 reviewer，全新上下文，按盲审信息包送审，每次过门换新实例 |
| 覆盖镜头 | 行为正确性、契约一致性、修复回归、仓库惯例，四项都查了，明细见各次运行 |
| Checks 面板 | 不适用 |

## 最后一次运行

起点 12-30 00:03:01，S 档，1 轮，已收敛（独立复审）。

- **自审四个镜头，仓库惯例查出 1 条 P2**：`external()` 的「要看」消息用 `~/` 开头写主目录下的路径，踩了 `Place` 那条不变量（`skills/` 下的脚本和说明只许点到说好的几处），全套脚本测试 646 项里 1 项没过。
- **修了**：消息改成相对主目录的路径，不带 `~/`，比如「.claude/skills/alpha 没有链接，重新链接」。范围外跟着改了两处：`Home` 里四处断言；清单 `vibe-stock` 那一项不再写它的目录，改成指向 `SOUL.md`。
- **验证**：`python3 -I skills/_evals/test_scripts.py Home` 14 项通过，`python3 -I skills/_evals/test_scripts.py Place` 通过；在真实主目录上跑 `external()` 回「好」。
- **收敛门**：新的 reviewer 实例（75,523 token，203 秒）无 Finding，四个镜头都查了；返回后逐文件 sha256 跟送审时一致，reviewer 没有写过仓库。

## 前两次运行

**第一次**：起点 12-29 23:30:25，1 轮，记「有界停止（预算时限）」，不算收敛。

- 自审查出 2 条 P3，都修了：往清单 `skills` 里塞两项没有名字的条目，`external()` 照样回「好」，只报 9 个；docstring 写死「九个外部技能」，实现是按清单数。
- 收敛门实例（86,731 token）无 Finding，但送审包是坏的：主 Agent 发出的材料里三处 Diff 占位符忘了替换，reviewer 自己用 `git diff` 取了全量 Diff，修复 Delta 拿不到，「修复回归」镜头是降级看的。它返回时已经到运行起点后 412 秒，再派一个实例赶不上 540 秒的检查点，所以不按收敛算。
- 它提的两条范围外观察，第二次运行之前处理了：`docs/concepts/user-guide/quickstart.md` 第 53 行还写着「外部技能它不查」，已对齐；`real_home()` 原先没有用例跑到，补了一条。

**第二次**：起点 12-29 23:39:44，2 轮，当时已收敛；之后又动了 `home.py`，按状态机结论作废。

- 第 1 轮：自审查出 1 条 P3，清单写坏时的三条「要看」只说原因、不写怎么办，而 `maintenance.md` 里写着每条都写。修了，`Home` 14 项通过。收敛门实例 1（68,445 token）报 1 条 P3，认定真实：上一处修复把「，重新链接」统一挂在每条后面，「读不通」的规约文档也成了「重新链接」，照做修不好，这是修复带出来的回归。
- 第 2 轮：办法并进原因本身，`pointed()` 回的三种原因各带怎么办，「读不通」写「看链接指到的那份文件」，读不通那条断言改成整句。`Home` 14 项通过。重入门实例 2（73,275 token）无 Finding，收敛。
- 收敛之后全套脚本测试查出上面那处 P2。改了 `home.py`，这一次的结论就作废了，所以才有第三次运行。

## 基线和送审

- **基线**：三次运行的 `HEAD` 都是 `f26406f37070f5202084e29999881072c314c569`，`origin/main` 跟它是同一个提交，工作区有未提交的改动（已跟踪的 9 到 11 个文件，未跟踪的 1 到 2 个路径），`git status --porcelain -z` 的清单记在每次运行的输出里。
- **被评的 Diff**：`git diff HEAD -- skills/internalization/scripts/home.py`，每次运行全量只读一遍，后续只读改动过的文件。
- **修复 Delta 怎么取的**：每次改动之前把 `home.py`、`skills/_evals/test_scripts.py`（第三次还有清单）按原目录结构拷到仓库外的临时目录，Delta 用 `git diff --no-index` 比快照和现状。范围内没有新建的文件。临时目录收工时删了。
- **送审一致性**：每次送审前记逐文件 sha256，reviewer 回来后核一遍，四次都一致。
- **相邻契约**（范围外，只拿来对照）：`skills/action/references/external-skills.json`、`skills/_evals/test_scripts.py` 里 `Home` 和 `Place` 的用例、`docs/concepts/operations/maintenance.md` 的自检表、`docs/concepts/user-guide/quickstart.md` 第 53 行。
- **reviewer 在哪跑**：四个实例都留在干活的这个 worker 会话里，主人 12-29 放行的。

## 验证

| 命令 | 结果 |
|---|---|
| `python3 -I skills/_evals/test_scripts.py Home` | 最后一次改动之后 14 项通过，约 6 秒 |
| `python3 -I skills/_evals/test_scripts.py Place` | 通过 |
| `python3 -B skills/internalization/scripts/home.py doctor`（不带 `MAXWELL_HOME`，在工作区里跑） | 多了一行「好    外部技能 9 个技能和 agents.md 都链着，版本跟清单对得上，8 份规约文档读得通」，「13 样」 |
| `external()` 单独计时 | 0.12 秒；reviewer 在临时目录里量的几次是 0.20 到 0.29 秒 |
| 没跑的 | `git` 每次调用 10 秒的超时没有实测；全套脚本测试不在这几轮预算里，另跑，结果见 `report.md` |

## 效果与影响、剩余问题

- **收益**：清单写坏、链接缺了断了、版本对不上，每条都写该怎么办；读不通那一条给了对的办法，有整句断言盯着；没有名字的条目会被报出来；消息不再踩 `Place` 那条不变量。
- **代价**：行为没变，只改文案，doctor 那一行变长；「是拷进来的，不是链接，换成链接」这条办法的后半句没有断言盯，用例只盯到「是拷进来的，不是链接」。
- **剩余问题**：无明确值得修复的缺陷。
- **改进建议**（几次收敛门查到、不够 Finding 门槛的，都没改）：

  - 清单条目的类型没有校验。`{"name": 7}`、`"rules": 5`、`name` 写成绝对路径都会抛异常，doctor 的 `one()` 兜住后打「external 查不了：TypeError …」，仍是「要看」，但没写怎么办。只有手改坏仓库里的清单才触发。
  - 清单 `skills` 为空时报「好」，话里带 0。要求是以清单为准，验收脚本又钉死正好 9 项。
  - 环境里带 `GIT_DIR` 时，所有克隆会解析成同一个 HEAD。没找到会给 doctor 设这个变量的调用方。
  - 正常路径要串行起 11 个 `git` 进程，克隆在掉线的网络盘上会远超一秒，这是推断，没测。

## 下一步

- 由主人或主会话定：`README.md` 第 119 行还写着「外部技能和 Playwright 它不查」，这次不让动 README，要等正在重写它的那件活对齐。
