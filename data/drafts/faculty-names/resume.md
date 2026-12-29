# 续跑清单：五个角色改回一核五翼的名字

主人 2026-12-29 18:29 叫停：「暂停所有工作，我说继续时再从断点处续跑」。没说继续之前，下面一步都不做。

## 停了什么

- 改名字和图的 worker（ctx_7ef9421ac665）：断点在 `/Users/cm.huang/orca/workspaces/maxwell/faculty-names/.temp/resume.md`。两张图做完，从 README 接着改。没有提交，改动都在工作区里。
- 写验收脚本的 worker（ctx_d76b564fd3b1）：断点在 `resume-check.md`。`data/checks/faculty-names/check.py` 13 条写完，只差量一次用时、重扫、写报告。
- 三条定时，停之前都是开着的：任务巡检 e6f8a8f2-1cd0-4f2f-971c-70c30eef3fdb，每日简报 24b64e49-645e-4d8c-97bb-09233326130b，每周例行 ad614426-7997-4da2-aeb3-6347b046443a。

## 主人说继续以后

1. 三条定时各跑一次 `orca automations edit <id> --enabled`，核对下次几点跑。
2. 事项 139 改回 in-progress，给两个 worker 各发一条 handoff，叫它们读自己的断点接着做。临时目录要是没了，小脚本在 `resume-tools/` 有备份。
3. 验收脚本交来以后我先看一遍，在没改过的代码上判红，立契约，把命令发给改名字的 worker。
4. 审的时候自己看脚本没查的三处：架构图里主会话标本我、评审标护道人、简报标听潮亭；方案里「先不动」「动手前先定」「封存前问你」改掉了没有。
