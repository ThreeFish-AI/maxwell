这一件你是 Maxwell 的 ✋ 妙手 · 知行。
主技能：action。只写验收脚本，不改 maxwell 仓库，不开 PR。
开工前读完 `/Users/cm.huang/.orca/bots/attention/data/drafts/faculty-icons/design.md`；写法和风格参考 `/Users/cm.huang/.orca/bots/attention/data/checks/faculty-names/check.py` 与 `/Users/cm.huang/.orca/bots/attention/data/checks/readme/check.py`。

## 目标

写出独立的验收脚本 `/Users/cm.huang/.orca/bots/attention/data/checks/faculty-icons/check.py`，在 maxwell 的任意 worktree 根目录运行：

```bash
python3 -B /Users/cm.huang/.orca/bots/attention/data/checks/faculty-icons/check.py [编号 …]
```

只验已提交的 `HEAD`（基线为 `merge-base(HEAD, origin/main)`，工作区未提交的改动不算）。不带编号全跑，每项一行清晰结论（报「看到了什么，该是什么」）；全过退出 0，有没过的退出 1，脚本或环境本身出错退出 2。

验收项逐条覆盖 `design.md` 的全部承诺（建议分 5 到 6 项）：
1. **8 个透明 SVG 资产**（`data/brand/faculties/{core,perception,internalization,contemplation,action,influence,daily-brief,reviewer}.svg`）：全部在 `HEAD` 里，合法 XML，根节点 `<svg>` 带 `viewBox="0 0 24 24"`、`width="18"`、`height="18"`、`fill="none"`；无满幅背景 `<rect>`、无内嵌图片（`data:` 链接）、无 `<script>` 或 `on*=` 属性；每份 ≤ 2048 字节；几何元素和色值与 `design.md` §1 对齐。
2. **README 与 4 篇说明页替换完整**：
   - `README.md`、`docs/concepts/framework.md`、`docs/concepts/user-guide/overview.md`、`docs/concepts/user-guide/skills-basics.md`、`docs/concepts/subsystems/040-routine-multi-agent-faculty.md` 这 5 篇不再含那 8 个角色 Emoji（`🔮`、`👁`、`💎`、`🧠`、`✋`、`🗣`、`🌊`、`🛡`）；
   - `README.md` 8 个角色均有对应 `data/brand/faculties/<name>.svg` 引用，且调用 `/Users/cm.huang/.orca/bots/attention/data/checks/readme/check.py` 1 到 6 项全过；
   - 4 篇进 Wiki 的 `docs/concepts/` 必须使用纯 Markdown 空 alt 写法 `![](相对路径)`（禁止这 8 个图标写 `<img src>`），相对路径全部解析到 `HEAD` 里对应的 `data/brand/faculties/<name>.svg`，且对应角色数量与归属完整。
3. **Wiki 行内小图样式、单测与导出**：
   - 在基于 `HEAD` 导出的临时目录（或利用 worktree 既有 `apps/wiki/node_modules` 与 `uv` 环境，严禁把未提交的临时文件留进 worktree，也不能依赖未提交的源码改动）验证：
     - `apps/wiki/src/components/markdown/ZoomableImage.tsx` 与 `apps/wiki/src/styles/components/markdown.css` 具备行内图标豁免逻辑与样式；
     - `apps/wiki` 前端测试（用真实 `vitest` 跑 `MarkdownRenderer.test.tsx`，包含测试确认 `/assets/repo/data/brand/faculties/...svg` 渲染为行内图标、不加 `zoom-in`、点击不弹 Lightbox）；
     - `apps/wiki` 导出器能把 4 篇说明页引用的所有 `data/brand/faculties/*.svg` 打进 `/assets/repo/data/brand/faculties/*.svg`，无断图。
   - 动手前先查清 `apps/wiki` 在本机怎么跑前端测试和 exporter Python 测试（看 `apps/wiki/package.json`、`apps/wiki/pyproject.toml` 和 `.github/workflows/checks.yml`），不要猜命令。
4. **两张架构图（`maxwell--faculties` 与 `maxwell--framework`）去 Emoji、换内置 `nodeIcon` 并过四门**：
   - 两份 `.mmd`、两份 `.json`、两份 `.html` 不再含 8 个角色 Emoji；
   - 两份 `.json` 的节点 `icon` 与 `design.md` §4 的 8 个内置 `nodeIcon` 严格一致（`core`/`main`: `ai`、`perception`/`r_perception`: `eye`、`internalization`/`r_internalization`: `bookmark`、`contemplation`/`r_contemplation`: `star`、`action`/`r_action`: `tool`、`influence`/`r_influence`: `globe`、`timed`: `bell`、`reviewer`: `security`）；
   - 两份 `.finalize-summary.json` 均为 `ok: true`、`status: "pass"`、四道门（`validate`、`deliver`、`check`、`browser-check`）全 `"pass"`、路径为相对路径、`sha256` 分别匹配 `HEAD` 中 `.json` 和 `.html` 的实际 sha256；
   - 两份 `.html` 不含 Archify 新版本更新横幅；4 张 PNG（`-dark.png`、`-light.png`）均为合法 PNG、单文件 ≤ 1,310,720 字节、且内容较 `origin/main` 已更新（blob 变化）。
5. **改动边界与公开扫描**：
   - 改动文件全在 `design.md` §5 白名单内，未触碰 `SOUL.md`、`MEMORY.md`、`skills/**`、`.claude/**`、`.github/**`、`docs/research/**`、`corpus/**`；
   - 对 `HEAD` 跑 `public_check.py --git . --base origin/main`：确认 0 条敏感命中，且所有「没扫」项仅限预期的 2 份 archify HTML 与（未在 `private-cleared.json` 放行前的）4 张新 PNG，8 个 `.svg` 和其余文本文件 0 条未扫、0 条命中。

## 不做

- 不修改 `/Users/cm.huang/Documents/projects/aurelius/maxwell` 或任何其他仓库。
- 不替实现写业务代码或 SVG 文件，不修改 `design.md`（若发现 `design.md` 有无法写成检查的歧义或自相矛盾，停下来发 question 问主会话）。
- 临时目录放系统临时目录下，跑完清掉。

## 自验要求

写完后在 `/Users/cm.huang/Documents/projects/aurelius/maxwell`（当前 `origin/main` = `d7c5de4f0`）上实跑一遍：
- 确认退出码为 `1`（不是 `2`），不报错崩溃；
- 确认各项失败原因正是基线上还没改的那几件事（缺 8 个 SVG、5 篇文档仍有 Emoji、缺行内图标豁免测试、两张架构图仍带 Emoji 且 `icon` 为 `none`），不是缺环境或脚本 Bug；
- 把脚本路径、各项编号说明、基线实跑输出和耗时写进报告交回给我。
