# 角色图标换代：验收脚本

脚本写好了：`data/checks/faculty-icons/check.py`。在 `d7c5de4f0` 上实跑退出 1，六项都红，红的正是还没改的那几件事，用时 22 秒，退出前清临时目录再加最多 5 秒。我另做了一份用完即删的样例实现，六项全绿、退出 0，几次跑下来 21 到 32 秒；在它上面改坏 84 处，每处都红在该红的那一项上，另有 9 处换了写法但没违约，照样放行。

## 用法

```sh
python3 -B data/checks/faculty-icons/check.py [编号 …]   # 用绝对路径，在 maxwell 任意 worktree 里跑
```

只验已提交的 `HEAD`，基线是它跟 `origin/main` 的合并基点；工作区没提交的只报个数，不验。全过退出 0，有没过的退出 1，脚本或环境出错、有哪项没验成退出 2。

## 六项各查什么

任务里的第 5 项我拆成了 5 和 6，好分开看。

1. **八个图标**：八份都在，不超过 2048 字节，合法 XML；元素、坐标、颜色逐个跟 `design.md` 第 1 节的原文比。`<rect>`、内嵌图、`<script>`、`on…=` 各有单独的报错。
2. **五篇文档换图标**：八个 Emoji 一个不剩，也不留看不见的 U+FE0F；每个图标后面紧跟对的角色名，处数不少于原来的 Emoji；四篇进 Wiki 的只认 `![](相对路径)`，路径都指得到 `HEAD` 里的文件；README 验收 1 到 6 项全过。
3. **网站行内小图、单测和导出**：真渲染一遍，看算出来的样式、点击、回车、空格和键盘聚焦；宽 32 算图标，宽 33 和普通图照旧能放大；前端测试全过；往组件里放三种毛病，新单测得红得出来；导出器测试 72 条全过；四篇说明页真导出一遍，图标一个不断，右侧目录点得动。
4. **两张架构图**：没有 Emoji，八个 `icon` 对得上，别的字和连线没动；回执四门、相对路径和 sha256；没有更新横幅和本机路径；拿 `HEAD` 的图源重跑 `finalize`、重采 PNG，跟提交的比。所以手改 HTML 再补哈希、交旧截图都过不去。
5. **只动该动的**：白名单照设计第 5 节，`issue.md` 只许加行，相邻测试最多三份。
6. **公开扫描**：零命中；没扫的只许两份架构图 HTML 和四张 PNG。PNG 登记以后转放行，这条也试过。

## 开工前要你知道的

- **设计里有一个没写到的坑，照着写会把目录弄断。** `skills-basics.md` 的标题写成 `## ![](…) 慧眼 · 感知`，图标和名字之间隔一个空格，这一页右侧目录的 6 条就都点不动：目录算的是 `#慧眼--感知…`，标题的 id 是 `#-慧眼--感知…`。现在的 Emoji 版没这个问题，所以第 3 项会拦。两种写法都验过能过：图标紧贴名字，或者中间用 `&nbsp;`。我建议用 `&nbsp;`，GitHub 上不会挤在一起，也不用动白名单外的文件。派实现时把这句带上。
- **框架图挤不挤，脚本看不出来。** 五张 116 宽的卡片不调宽，四门也全过，但「慧眼 · 感知」离右边框只剩 6.5px。要不要调宽，得你看图定。
- **框架图浅色 PNG 离上限很近。** 样例那张 1,283,800 字节，上限 1,310,720，只剩约 2%。要是调宽卡片，记得再看一眼大小。
- **本我那个图标在浅色页面上偏淡。** 主色在白底上都过了设计写的 3.1，但 `core.svg` 还用了 `#38BDF8`（中间的波形）和 `#94A3B8`（圆圈描边），白底只有 2.14 和 2.56。脚本按设计原文的颜色验，不拦这个；嫌淡就先改设计。
- **立契约时把这几份一起锁住**：`design.md`、`data/checks/readme/check.py`、`public_check.py` 和这份脚本。第 1 项的 SVG 原文是从 `design.md` 现读的，改了它就等于改了标准。

## 出图时会碰到的

- 两张图的 `finalize` 别输出到同一个目录，会报 `delivery/concurrent-attempt`，各用各的就好。
- `capture-arch-diagram.mjs` 出完图还要空等约 120 秒才退，看到「全部产物在预算内」就可以停掉。
- 回执除了 `specification.path` 和 `artifact.path`，`evidence`、`codeAnalysisOffer` 里也带本机路径，漏了会红。
- archify 3.5.0 已经出了。本机要是升级，HTML 就没法逐字节比，脚本会改成只提醒一句。

## 没查的

- `pnpm lint`、`pnpm build` 和发布脚本的测试留给 CI。发布脚本那份里有一条 45 秒都没跑完，跟这次改动无关。
- 图标好不好看、GitHub 上的实际效果，要人看。

变异逐条的结果在 [mutate.log](mutate.log)。

## 基线输出

```text
验的是 d7c5de4f0，基线 d7c5de4f0
1 八个图标：没过：data/brand/faculties/ 下缺 core、perception、internalization、contemplation、action、influence、daily-brief、reviewer，该有 8 份，现在 0 份（0 秒）
2 五篇文档换图标：没过：README.md 还有角色 Emoji：🔮 第 11 行、👁 第 20 行、💎 第 21 行、🧠 第 22 行、✋ 第 23 行、🗣 第 24 行、🌊 第 26 行、🛡 第 26 行，该都换成图标，现在一个图标都没有；docs/concepts/framework.md 还有角色 Emoji：🔮 第 38 行、✋ 第 38、45 行、👁 第 42 行、💎 第 43 行、🧠 第 44 行、🗣 第 46 行、🌊 第 52 行、🛡 第 53 行，该都换成图标，现在一个图标都没有；docs/concepts/user-guide/overview.md 还有角色 Emoji：👁 第 35 行、💎 第 36 行、🧠 第 37 行、✋ 第 38 行、🗣 第 39 行、🌊 第 40 行，该都换成图标，现在一个图标都没有；docs/concepts/user-guide/skills-basics.md 还有角色 Emoji：👁 第 22 行、💎 第 31 行、🧠 第 40 行、✋ 第 49 行、🗣 第 58 行、🌊 第 67 行，该都换成图标，现在一个图标都没有；docs/concepts/subsystems/040-routine-multi-agent-faculty.md 还有角色 Emoji：🔮 第 15 行、🛡 第 17 行、👁 第 18 行，该都换成图标，现在一个图标都没有；README 验收 1 到 6 项全过（8 秒）
3 网站行内小图、单测和导出：没过：图标（data/brand/faculties/core.svg）和宽 32 的小图还没当行内小图：点一下、按回车、按空格会弹放大层；还能用键盘聚焦（tabindex）；算出来的样式是 display: inline、vertical-align: （没设）、margin-top: 0.75rem、margin-right: 0px、margin-bottom: 0.75rem、border-radius: var(--wiki-radius)、cursor: zoom-in；静态页里图标的标签还带着放大用的属性：<img src="/assets/repo/data/brand/faculties/core.svg" alt="" loading="lazy" decoding="async" style="border-radius:var(--wiki-radius);cursor:zoom-in" tabindex="0…；MarkdownRenderer.test.tsx 里没有盯行内图标的单测：把组件换回基线那份，23 条照样全过；导出后 concepts/framework 页里一个图标都没有，该有 8 个角色的；导出后 concepts/user-guide/overview 页里一个图标都没有，该有 6 个角色的；导出后 concepts/user-guide/skills-basics 页里一个图标都没有，该有 6 个角色的；导出后 concepts/subsystems/040-routine-multi-agent-faculty 页里一个图标都没有，该有 3 个角色的（22 秒）
4 两张架构图：没过：maxwell--faculties 还有角色 Emoji（.mmd 里 🔮👁💎🧠✋🗣、.json 里 🔮👁💎🧠✋🗣、.html 里 🔮👁💎🧠✋🗣），该都去掉；maxwell--faculties 有 6 个文件跟基线一样（.mmd、.json、.html、.finalize-summary.json、-dark.png、-light.png），六个都该重出过；maxwell--faculties.json 的节点 icon 不对：core 是 none（该是 ai）、perception 是 none（该是 eye）、internalization 是 none（该是 bookmark）、contemplation 是 none（该是 star）、action 是 none（该是 tool）、influence 是 none（该是 globe）；maxwell--framework 还有角色 Emoji（.mmd 里 👁💎🧠✋🗣🔮🌊🛡、.json 里 👁💎🧠✋🗣🔮🌊🛡、.html 里 👁💎🧠✋🗣🔮🌊🛡），该都去掉；maxwell--framework 有 6 个文件跟基线一样（.mmd、.json、.html、.finalize-summary.json、-dark.png、-light.png），六个都该重出过；maxwell--framework.json 的节点 icon 不对：main 是 none（该是 ai）、r_perception 是 none（该是 eye）、r_internalization 是 none（该是 bookmark）、r_contemplation 是 none（该是 star）、r_action 是 none（该是 tool）、r_influence 是 none（该是 globe）、timed 是 none（该是 bell）、reviewer 是 none（该是 security）（10 秒）
5 只动该动的：没过：HEAD 跟基线没有差别，没有改动可查（0 秒）
6 公开扫描：没过：HEAD 没有比 origin/main 多出来的提交，没有东西可扫（0 秒）
6 项没过，用时 22 秒
退出码 1
```
