这一件你是 Maxwell 的 ✋ 妙手 · 知行，只写验收脚本，不改实现。主技能：action，用 Skill 工具加载。派活、审、问主人归主会话。

先读约定：/Users/cm.huang/.orca/bots/attention/data/drafts/reviewer-gate/design.md。实现由另一个 worker 做，你不写、也不在报告里写改法。

写 /Users/cm.huang/.orca/bots/attention/data/checks/reviewer-gate/check.py 和一份不超过 40 行的 report.md，别的文件都不动。
用法照 data/checks/pr37-leftovers/check.py：在 maxwell 的 worktree 根目录跑，验已提交的 HEAD；后面跟编号只跑那几项；全过退出 0，有没过的 1，没验成 2。能抄的结构直接抄。

要验的，都从命令行跑 loop.py，用临时的家目录、临时仓库和现造的会话记录，不碰真账本：
1 过关条件：60 分无必改过；95 分有必改不过；goal_met 为 false 没有必改、缺字段、写了别的档，都记「未评」
2 意见的结果：判错了、不重要没写理由要报错；写了理由就不挡并在 next 里列出来；标修了但没再判过的照样挡；reviews 汇总的数对
3 风险三档：低不要评审；中评一轮改完不用再评；高改完必须再评；不写按高；写低却碰了高风险文件的按高
4 满 3 次评审还有必改就停
5 核模型：全对的收；混了一条别的、全是别的、找不到会话的记「未评」；--unchecked 收下并标明没核；两个参数都没给报错
6 since.patch：只有上次评审以后的改动，不带基线并进来的
7 老账本：把家目录 data/loops 里现有的账本拷到临时目录，新旧两版 loop.py 的 next 结论逐个一样
8 文字：worker.md 里的 JSON 样例能被 review 读过；规矩和说明页里没有再拿 85 分当门槛的话；SOUL.md 评审那条写了按风险定
9 测试：跑现有的脚本测试，全过，每份的项数不比基线少；只动了 design.md 里说到的文件和测试、docs/.agents/issue.md、skills/action/references/patrol.md、skills/influence/SKILL.md

要求：在没改过的 origin/main 上，1 到 6、8 都该红，红因是功能还没有；7、9 可以是绿的。1 到 8 项合起来一分钟左右跑完，互不相干的并行；第 9 项里几份测试同时跑，不减项。
够用就停：每项验到约定写的那几种情况就行，不加约定之外的检查，不做变异测试。约定本身有矛盾或写不成检查的，先用 orca 发消息问我，别自己改约定。
只读本机的 maxwell 克隆 /Users/cm.huang/Documents/projects/aurelius/maxwell（在临时副本里试）。不读 .env 和密钥文件，不整份打印环境变量。不提交、不推送、不开 PR：这份脚本放在家目录，不进这次的 PR。临时文件用完删掉。
报告写：在 main 上每项的红因、耗时、没把握的地方。
