# 交接：vibe-video 十一处毛病（PR #134）

停手时间 2026-12-30，用户叫停，说由「rsi 新增 Orca 宿主适配口径并修...」那个会话接管。停的时候没有东西跑到一半。

## 现状

- 分支 rsi-11-fixes，HEAD 984cb4e，已推送，工作区干净，没有 rebase 和 force-push。
- PR https://github.com/ThreeFish-AI/vibe-video/pull/134 ，Draft，合进 main（99b9ab5），可合并，仓库没配 CI，还没有任何留言。没合。
- 验收（HEAD 984cb4e）：1 到 11、13、14 过；12 只差一条审阅回执留言。改前的输出在 .temp/check-before.log，改后的在 .temp/check-after.log 和 .temp/check-12-14.log。
- 测试 1699 条：过 1663、跳过 21、预期失败 15（main 上 1660 条）。故意改坏 31 处，31 处都有测试变红。

## 还没做

1. 审阅回执：协调者已改成由外层单开只读评审 worker 来审、贴到 PR 上，不派子代理。check.py 第 12 条要求留言由维护者账号发，里面有「Context-Reviewer」和「结论：可合并」「结论：修后可合并」「结论：需人工裁决」三者之一。贴完重跑 check.py 12。
2. 报告 .temp/vibe-video-rsi-report.md 没写，要的内容这份里基本都有。
3. worker_done 没发：task_10642608d143，dispatch ctx_69629112efec。协调者那边仍当我在做。
4. 临时目录没删：/private/var/folders/9_/1t5y2715501bn6plsq7fdk6c0000gn/T/rsi-vibe-video-eleven-fixes（1.5G），都是我建的，用完可以整个删。里面 scripts/mutants.py 是那 31 处改坏的脚本，shots/subtitle-before-after.png 是字幕前后对比。
5. 台账 I-153 到 I-163 还是「进行中」，合并以后改成已完成、填日期。

## 提交对照

| 台账 | 提交 |
| :--- | :--- |
| I-153 | fbcb90a |
| I-154 | 304f10a |
| I-155 | 7874835 |
| I-156 | 50f4daa、f96fca4 |
| I-157 | 9d6c50a |
| I-158 | 1919c53 |
| I-159 | 8f7a371 |
| I-160 | e0f2b9a、018af05 |
| I-161 | db6ae3e |
| I-162 | 0fddd1f、fb0e855 |
| I-163 | bdaead3 |
| 台账和更新记录 | 3b448b6、984cb4e |

## 评审时值得多看的

- 四处检查报得比原来少：I-153、I-159、I-161、I-162，PR 开头点了名，要用户定。
- 没有独立 Verifier，也没跑盲评（协调者转达用户的决定），G0 到 G4 都是我自己跑的。
- Remotion 升级比的是我造的一集草渲：435 帧零差异，配音起点 688 变 600 毫秒。终渲没跑。HyperFrames 的字幕只看了代码，没量。
- 老集登记旧代的那段 toml 在临时工作区试过，没碰真实的内容工作区。

## 目标之外看见、没改的

- PIPELINE.md 第九章写「模板四包」，实际是五个 Remotion 包。
- scaffold.py 的说明和提示写着漏登记没有阻塞门，其实 check_series 规则 4 会 FAIL。
- 工作区的 gitignore 模板没有 node_modules。
- 台账缺 I-142；check_series.py 开头写六条规则，实际八条。
- tests/test_skill_spec.py、scripts/landing_anchor_check.py、tests/test_landing_anchor_check.py 不合现在的 ruff 格式，一改就会整份重排；test_skill_spec.py 的断言文案里还写着 4.0.529。
- pnpm-workspace.yaml 里关于 zod 提示的注释，现在只对停在 4.0.529 的老集成立。

## 模型

会话记录里只有 claude-opus-5-6。
