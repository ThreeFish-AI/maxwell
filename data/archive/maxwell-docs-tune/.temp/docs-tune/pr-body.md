对 24 份说明文档完成通读与分级排名后，这是第一段 PR：逐篇调优一级的 6 份入口和必经文档（`README.md`、`docs/concepts/readme.md`、`docs/concepts/framework.md`、`docs/concepts/user-guide/overview.md`、`docs/concepts/user-guide/quickstart.md`、`docs/concepts/user-guide/chat-essentials.md`），一篇一个提交。

## 改了什么

- `48e8009` `README.md`：首屏核心定位前置，导航和三条定时产出拆成短列表，精简表格单元格和「搬到你的 Bot 上」第 2、3、4、5、11、12 步长句。`## 收录的原文`、锚点 `## 搬到你的 Bot 上`、`<picture>` 标记和 `claims.json` 全部数字出处保持不动。
- `3f29c3c` `docs/concepts/readme.md`：前置规矩权威来源，理顺分组标题（`按你的目的挑第一页`、`整体架构与入门`、`日常使用`、`机制与设计取舍`、`开发与日常维护`），去掉「整体和入门」五条同构尾巴。
- `7ad9f72` `docs/concepts/framework.md`：拆开首屏和表格密段，收拢重复的技能链入与前身说明，`#角色对照`、`#从一核五翼到现在`、`#三条常用流水线` 三个被链锚点和配图原样保留。
- `3da3dd8` `docs/concepts/user-guide/overview.md`：精简开篇重复定义，把六个技能表提到命名背景之前，拆开「下一步」指引。
- `5afcba8` `docs/concepts/user-guide/quickstart.md`：标清本页第 5 步对应 README 的第 6、7 步，理顺自检、脚本测试和验收顺序。
- `44cf829` `docs/concepts/user-guide/chat-essentials.md`：分清提需求与回应节奏，补权限表引导句，拆出「做错了怎么纠正它」小节。

## 没动但记录下来的不一致（供后续处理）

- `docs/concepts/user-guide/quickstart.md` 第 16 行写「Python 3.14 以上」，而 `README.md` 写脚本最低需要 Python 3.12、作者只用 3.15 跑过。按事实守恒本次未擅自改动。
- `docs/concepts/framework.md` 第 22 行写家目录之外「只剩简报工具和转换环境」与 `~/Documents/video/`，未列要改的仓库和 `~/.vibe-stock/`（见 `SOUL.md`）。本次未添新事实。
- `docs/assets/mermaid/README.md` 仍引用旧锚点 `README.md#为什么要有它`（本 PR 未改该文件）。

## 验证

- `python3 data/checks/readme/check.py 1 2 3 4 5 6`：全部通过（含链接锚点、被引用的两处、技能表、数字出处、在跑项和写法检查）。
- 6 份文档硬折行检测通过，破折号 0 处，相对路径链接无断链。
- `public_check.py --git "$PWD" --base origin/main`：扫了 10 份，没有命中。
- 未改动 front-matter、配图标记、代码、配置或 `docs/.agents/issue.md`。

二、三级共 18 份等本 PR 合进 `main` 后再按阶段单开 PR 推进。
