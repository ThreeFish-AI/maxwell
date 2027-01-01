# 角色图标换代：交活报告

README、四篇说明页和两张架构图里的角色 Emoji 全换成了图标，线上 Wiki 会当行内小图显示。验收六项全过，PR 开好了，没有冲突，等合：[PR #43](https://github.com/ThreeFish-AI/maxwell/pull/43)（分支 `faculty-icons`，头提交 `4f25aea`，合进 `main`）。PR #42 到交活时还没合，这个分支没有并过它；拿两边的头试算过合并，没有冲突，谁先合都行。

## 验收命令最后一次的输出

`python3 -B /Users/cm.huang/.orca/bots/attention/data/checks/faculty-icons/check.py`，退出码 0：

```
验的是 4f25aea2b，基线 d7c5de4f0
1 八个图标：过；8 份的元素、坐标和颜色都跟设计第 1 节一致，最大 634 字节（3 秒）
2 五篇文档换图标：过；README 验收 1 到 6 项全过（15 秒）
3 网站行内小图、单测和导出：过；前端测试 18 份 150 条全过，放进三种毛病单测都红得出来；导出器测试 72 条全过；四篇说明页共 24 个图标都导得出、按行内小图渲染，右侧目录都跳得到（49 秒）
4 两张架构图：过；两张图的 HTML 和 4 张 PNG 都跟重跑 finalize、重采的对得上（19 秒）
5 只动该动的：过；改了 29 个文件，都在白名单里（0 秒）
6 公开扫描：过；零命中，没扫的只有 maxwell--faculties-dark.png、maxwell--faculties-light.png、maxwell--faculties.html、maxwell--framework-dark.png、maxwell--framework-light.png、maxwell--framework.html，PNG 看过以后要登记进 private-cleared.json（10 秒）
全部通过，用时 52 秒
```

## PR 检查

运行号 52793422176，跟到底了。

| 哪一格 | 结果 |
|---|---|
| 改了哪块 | 绿 |
| 网站 | 绿，1 分 11 秒 |
| 公开扫描 | 红，在预料之中：扫了 42 份零命中，只有 4 张 PNG 和 2 份 archify HTML 没扫 |
| 全部通过 | 红，跟着上一格红的 |
| 脚本、转换程序那几格 | 没触发，这次没动那几块 |

要登记的 4 张 PNG，我都放大看过，里面只有架构图本身：

| 文件 | 字节 | sha256 |
|---|---|---|
| `maxwell--faculties-dark.png` | 671,853 | `0bf2bae80b75e6269b5605235ce4797fc36908544bb6162e8c32a98123f1757e` |
| `maxwell--faculties-light.png` | 675,763 | `3d8a644f97e9c32480dc2c73b9dd321c31ac66adfe6b8196723cbf17363c54ef` |
| `maxwell--framework-dark.png` | 1,261,624 | `6cafaf067680952b55777f4018e7f5d525514f7cad751a7471125f92aa296b56` |
| `maxwell--framework-light.png` | 1,286,502 | `46372640286759d9db73db916f90ee6965ec2a07b4c3f58ef3b16b2c3fba370f` |

## 截图

- README 角色表，浅色：`/Users/cm.huang/orca/workspaces/maxwell/faculty-icons/.temp/shots/readme-github-light.png`
- README 角色表，深色：`/Users/cm.huang/orca/workspaces/maxwell/faculty-icons/.temp/shots/readme-github-dark.png`
- Wiki「六个技能速查」页，浅色：`/Users/cm.huang/orca/workspaces/maxwell/faculty-icons/.temp/shots/wiki-skills-light.png`
- Wiki「六个技能速查」页，深色：`/Users/cm.huang/orca/workspaces/maxwell/faculty-icons/.temp/shots/wiki-skills-dark.png`

README 两张截的是 GitHub 上的分支页，没登录；Wiki 两张截的是本地导出的站。都用隔离的 Playwright，没碰主人的 Chrome。

## 框架图左边五张卡片：我看着挤，调宽了

宽 116 的时候，名字离右边框 6.5px，顶在圆角上，`internalization` 还被自动缩了字号。改成宽 124，离边框约 11px。`worker` 和「要改的仓库」右移 8px，本我、你、定时对话右移 4px，画布大小没变，连线走法跟原图一样。浅色 PNG 重新量过，1,286,502 字节，比上限 1,310,720 少 1.8%。

## 跟基线对照

- 改的组件只有 `ZoomableImage`，只有 Wiki 正文在用。仓库里 155 份 Markdown 共 683 张图，新旧两版各渲一遍，变了 26 张：24 个角色图标，加两张本来就写着宽 32 的小图。
- 改过的四页，宽 1440 和 390、浅色和深色共 16 组：没有断图，图标逐个点过都不弹大图，控制台没有报错；表格列宽跟基线最多差 4px。
- 「六个技能速查」右边目录六条逐条点过，都跳到了对应标题。

## 我自己定的

- README 的图标加了 `align="absmiddle"`。不加的话图标比字高 3px，GitHub 分支页上看过，生效了。
- Wiki 里没写宽的行内小图用 `max(18px, 1.125em)`，设计里没有这条。固定 18px 时，28px 的标题里图标比字低 6.6px；加了以后标题里是 31.5px，差 0.2px，正文和表格还是 18px。
- 「宽不超过 32」只认像素，`30%` 这种写法不算小图。
- 踩坑记录登记了两条：I-305 Wiki 标题开头放图会断目录，I-306 archify 卡片挪几像素会换布线。

## 没把握的

- `corpus/code-as-agent-harness/doc.md` 第 99、101 行那两张宽 32 的图，点了不再放大。它们是论文插图里拆出来的小图标，我觉得没影响。
- 「六个技能速查」六个标题的锚点变了，比如 `#-本心--内化…` 变成 `#本心--内化…`。仓库里没有链接指向它们，外面收藏过的会落到页首。
- `core.svg` 的 `#38BDF8` 和 `#94A3B8` 在白底上对比度只有 2.14 和 2.56，设计第 1 节说 5 个主色在白底上都不低于 3.1，这两个达不到。我照设计的颜色没改，浅色页面上看得清，就是淡一些，要不要加深归主人定。
- 四篇说明页在 GitHub 上图标比字高约 3px，纯 Markdown 调不了；GitHub 上点图标会打开图片文件，README 也一样。
- 040 那页表格里，左括号有时留在行尾，图标换到下一行。浏览器允许在图片前面断行，纯 Markdown 拦不住。

## 目标之外看见的毛病，没改

- Wiki 每页的「跳到正文」链接是断的：`apps/wiki/src/app/layout.tsx:63` 指向 `#wiki-main`，页面里只有同名的 class，没有这个 id。
- Wiki 在 390 宽的手机上，顶栏比屏幕宽 135px，页面能左右晃，基线就有。
- 目录断链的根因在 `apps/wiki/src/lib/markdown-headings.ts`：算锚点前多了一次 `trim()`。这次用 `&nbsp;` 绕开了。
- `skills/action/references/external-skills.json` 的 `faculty` 字段还有 8 处角色 Emoji，在不许动的范围里。

## 合并以后

- 先 `repo.py pull` 把家目录拉到最新，再发布 Wiki。`publish_wiki.py` 会拿这 8 个 SVG 跟家目录里的比，少了或者不一样就停。

## 另外可以做：架构诊断

archify 自带，在本机跑，这次没跑。想要就回一声「要」，我来跑；图右上角的「架构诊断」按钮随时也能看。

- **放射星图**：成千上万个文件和函数的依赖，一眼看全。
- **能转的 3D 模型**：换着角度看模块怎么连。
- **每个组件的问题数**，直接标在这张图上：哪里最挤，哪里循环依赖，哪些依赖图上没画。
- 每条发现都能点开源码，也能当成修复任务交给 AI。
