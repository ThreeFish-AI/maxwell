# 护道人评审改法：约定（主人 2026-12-30 点头）

目的：评审少来回、不放松。依据在同目录 `evidence.md`。改的是 maxwell 仓库的 `skills/action/scripts/loop.py`、`.claude/agents/reviewer.md`、`skills/action/references/{worker,lead}.md` 和说到这些规矩的说明页。下面的命令和字段名是定死的，验收照它写，实现照它做。

## 1. 评审交什么

`loop.py review` 读的 JSON：

{"goal_met": true/false, "score": 0-100, "findings": [{"level": "必改|可不改|原来就有", "where": "文件:行号", "what": "谁、什么情况下、出什么事", "proof": "跑出来的|读出来的", "evidence": "命令和输出，或原句", "same": "全仓搜过的同类位置，没有就写无"}], "evidence": "目标怎么核的", "lesson": "给下一轮的一句话"}

- `findings` 可以是空数组。`level`、`proof` 只认上面的字；`where`、`what`、`evidence` 不能空。缺字段、写了别的字、JSON 读不出，都记「未评」。
- `goal_met` 为 false 却没有一条「必改」，自相矛盾，记「未评」。
- 每条意见连同序号（从 1 起）记进账本。

## 2. 过不过

- 过：验收命令通过，`goal_met` 为 true，没有还挡着的「必改」。分数只记下、看趋势，不当门槛：60 分没有必改也过，95 分有一条必改也不过。
- 账本里没有 `findings` 的老评审，照老规矩判（85 分以上且目标达到）。现有账本的 `next` 结论不许变。

## 3. 每条意见的结果

`loop.py mark <任务> --round <第几轮> --note '1 修了' --note '2 判错了：理由' --note '3 不重要：理由'`

- 结果只有「修了」「判错了」「不重要」三种。后两种必须写理由，不写就报错、不记。
- 「必改」标了「判错了」或「不重要」就不再挡，`next` 说达标时把这几条和理由原样列出来，好让我转告主人。
- 「必改」标「修了」，要在那次评审之后又 `judge` 通过过才算数。
- 每一轮的「必改」都要标结果。没标的一直挡着，后一轮评审干净也一样；`next` 说清是第几轮第几条还没标。
- `loop.py reviews`：把全部账本里有 `findings` 的评审汇总，打印轮数、意见数、三种结果各多少、没标的多少。

## 4. 按风险定要不要评审

`loop.py new … --risk 低|中|高`，不写按高。老契约没有这个字段，也按高。

- 低（错字、链接、清单）：验收通过就达标，不要评审；`next` 提醒主会话自己看 diff。
- 中（一般代码和文档）：评一轮。必改都标了结果、改完又判过一次通过，就达标，不用再评。那次评审写了 `goal_met` 为 false 的也一样，但至少要有一条必改是「修了」；必改全靠「判错了」「不重要」驳回的，要另评一轮。
- 高：改完的内容必须评过才达标，跟现在一样。
- 改动碰到这些文件的，不管写的什么都按高：`public_check.py`、`repo.py`、`loop.py`、`patrol.py`、`web.py`、`sandbox.py`、`.claude/`、`.github/`，文件名以 `settings` 开头的 `.json`（哪个目录都算），`skills/internalization/public-corpus.txt`，`data/public-ok.txt`，`data/private-cleared.json`。名单写成一个常量，`next` 说明是哪个文件把它抬上去的。

## 5. 轮数

已评的评审满 3 次，还有挡着的必改或目标没达到，`next` 说「停」，理由里写明满 3 轮、先回头想做法、问主人。

## 6. 核模型

`loop.py review <任务> --file <json> --worktree <路径> [--model claude-opus-5-6]`

- 默认要求 `claude-opus-5-6`。到这个工作目录的会话记录里找评审那段会话（第一条用户消息里有 `reviewer.md`，并且点名了这次的 `--file` 文件名；有几段取最新的），看它每条回复的模型。
- 有一条不是指定的模型（`<synthetic>` 除外），或者找不到会话，记「未评」，把实际的模型写进原因。
- 别的 Agent 评的，本机没有会话记录：写 `--unchecked '<哪个 Agent、为什么>'`，照记，但账本和 `next` 都标明「模型没核」。`--worktree` 和 `--unchecked` 必须给一个。

## 7. 后几轮给评审看什么

前面评过一轮，再 `judge` 时在 `round-NN/` 多写一份 `since.patch`：从上次评审过的内容到现在的改动，不带基线并进来的。算不出来就明说，不写空文件。

## 8. 角色卡和派活说明

- 第一轮：一次报全，同类毛病全仓搜一遍一起列；每条写明是跑出来的还是读出来的。
- 第二轮起：只给 `since.patch` 和上一轮意见的结果，只查上轮的必改和这轮新改的；报过的不重复报；老内容里新发现的，只有会造成实际损失才报，标「原来就有」。
- 不是这次改动带来的，标「原来就有」，不挡。
- 主会话先筛再打回：只发必改，可不改的由主会话定。
- `worker.md` 里的 JSON 样例要能直接被 `loop.py review` 读过。
- 别处还写着「85 分」当门槛的一起改：`docs/concepts/subsystems/039-the-routine-system.md`、`040-routine-multi-agent-faculty.md`、`SOUL.md`「评审」那条补一句按风险定。

- 闭环图上的「85 分起才算达标」一起改，照 `docs/assets/mermaid/README.md` 的流程重出，加 `ARCHIFY_UPDATE_NOTICE_DISABLED=1`，除了这句话画面不变。只动这 6 个文件：`docs/assets/mermaid/maxwell/maxwell--task-loop.mmd`，`docs/diagrams/maxwell--task-loop/maxwell--task-loop.json`，`docs/assets/architecture/maxwell/maxwell--task-loop` 的 `.html`、`-dark.png`、`-light.png`、`.finalize-summary.json`。
- 准改的说明页：`docs/concepts/` 下的 `.md` 和根目录 `README.md`。

## 不做

不加多个评审投票，不建评审考题集，不动 `.github/`，不删、不跳过、不改松已有测试（写死老门槛的断言可以照新规矩改，在 PR 里逐条说明）。老测试里交的评审数据（没有 `findings`）和手写给 `loop.new`、`loop.review` 的参数，可以照新格式补字段，断言要查的东西不变，改了哪几处在 PR 里列出来。
