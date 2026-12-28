# 转坏了怎么救

`IN pdf` 打印了「整页补了 N 页」「要看」「没转出来的图表」「扫描版」，`IN web` 说只抽到几百字，或者读着不对劲时用。原则：先只重跑坏的那几页，再手工补，最后才改转换程序。

`IN` 指 `python3 "${CLAUDE_SKILL_DIR}/scripts/intake.py"`，`CHECK` 指 `python3 "${CLAUDE_SKILL_DIR}/scripts/pdfcheck.py"`。

命令里的 `${CLAUDE_SKILL_DIR}` 指本技能的目录（`references/` 的上一层）：这份是按路径读的，变量不会自动换，照抄前换成真实路径。

## 1. 先认症状

`CHECK data/staging/<名字> --pages 1-<总页数>` 列出转换器自己没转好的页，再打开 PDF 对应页比一眼。别用 `-v`，它把自动补上去的页也算「在」。毛病在 `doc.md` 里才算转坏；`doc.md` 是对的、只是网页上显示错，那是 Wiki 前端的事。

| 症状 | 先做 | 还不行 |
|---|---|---|
| 整页没转出来、缺段落 | `redo` | 补页区已有 PDF 原文，字没丢，只是顺序断了；一成以内可以入库 |
| 双栏串了栏（参考文献从 [23] 开头） | `redo --engine docling` | `--engine pymupdf` 顺序也对，但双栏参考文献会变成假表格 |
| 标题全没了，或整段正文进了代码块 | `redo` 从出错的第一页到恢复的那页 | 手工改 `doc.md` 的 `#` 和代码块围栏 |
| 表格散成一行行字 | `redo --engine docling` | 看题注后面贴的整页图，照图手工写表 |
| 公式坏了、少了 | `redo --engine mineru`，一次几页，机器闲着时约 30 秒一页，四个 worker 同时跑时一页用了 387 秒 | 看那一页的图手工写 LaTeX |
| 图丢了 | 不用管：自动把那一整页存成图，贴在题注后面 | 要单张图就 `pdftoppm` 截 |
| 扫描版（没有文字层） | 见第 3 节 | |
| 网页只剩外壳、登录墙 | 见第 4 节 | |

## 2. 只重跑几页

```bash
IN redo <名字> --pages 11-16            # 依次试 docling、auto、pymupdf，够好就停，取最好的
IN redo <名字> --pages 8 --engine mineru
```

- 它把新转的几页接回原来的位置，再把整篇核对一遍：别的页变差了，或者没比现在好，就不换，正文原样留着。
- 名字已经入库的，它先抄一份到暂存区再改。看过没问题，`IN add <名字> --ask "…" --replace`，旧版挪进 `data/archive/replaced/`。换完告诉主人换了哪几页、旧版在哪。
- 一次只跑一个，四到六页约 20 秒；三个引擎都试约两分钟。
- 接缝处读三行：前一页的最后一段、新接的头尾、后一页的第一段。跨页的那一段可能重复半句，手工删掉。
- 它只比文字、题注和先后顺序，**公式和表格对不对它看不出来**，这两样自己对着 PDF 看。

实跑过的：一篇 16 页的论文，235 条参考文献全丢，18 秒接回来，六页命中率从 0.00 到 0.94；另一篇第 34 到 37 页从 0.26 到 0.99。

**手工补**：用 Read 打开 PDF 的那一页（一次最多 20 页），照着写进 `doc.md`，再跑 `CHECK <文件夹>`。只补主人会引用到的：关键表格、核心公式、结论段。整页没转出来的超过一成，手写补齐了 `add` 照样拦（补过的页数只增不减），报给主人，他点头再加 `--force`。补过的地方在后面写一行 `<!-- 第 N 页手工补 -->`。

## 3. 扫描版

`IN pdf` 认出是扫描版就停，什么都不转。没有文字层就没有原文可比，`CHECK` 的命中率和 `redo` 都用不上，对不对只能看着页图核。按这个顺序选：

1. **先找有文字层的版本**：拿标题搜一遍，出版社或 arXiv 的版本多半有。
2. **20 页以内**：`IN pdf <文件> --slug <名字> --engine docling` 先把图和文件夹备好，再用 Read 看 PDF 的页图，照着写 `doc.md`，写完跑 `CHECK <文件夹>`。
3. **更长的**：`--engine mineru` 让机器认字，等机器空下来再跑，放后台，15 页一段，一段七八分钟；哪段转出来是空的会报，`add` 会拦，多半是超时，重跑一次。图它一张也交不出来，会自动补整页图。实测 3 页英文用了 94 秒：不算空格，字对了 83% 到 88%；但 1,735 个词粘成了 917 个，搜不到，`add` 会拦。逐页把空格补回来（只加空格，不改字），再跑 `CHECK`。每 10 页抽 1 页对着图看，数字和人名必看；有一处数字或人名认错，那 10 页全对一遍。中文扫描件和长文没测过。

## 4. 网页

- **只剩外壳**（抽到不足 600 字，或正文没留下七成）：多半要浏览器渲染。用隔离的 Playwright `browser_navigate` 打开，等正文出来，再 `browser_evaluate` 跑 `() => document.documentElement.outerHTML`，`format` 填 `string`，`filename` 填 `.playwright-mcp/<名字>.html`，然后 `IN web <网址> --slug <名字> --html .playwright-mcp/<名字>.html`。收完删掉 `.playwright-mcp/`。
- **登录墙、付费墙、403、验证码**：停，告诉主人这页收不了。不登录，不换身份，不找绕过的办法。主人自己存成 PDF 或 HTML 给我，就照上面的 `pdf` 或 `--html` 收。
- 有 PDF 版的（论文、报告）优先收 PDF。

## 5. 改转换程序

同一种毛病在三篇以上出现，或者每次都要手工补，才值得改。它在 `ThreeFish-AI/maxwell` 的 `apps/perceives`，算写仓库：先给主人方案，点头后走 `action`。旧巡检 57 条任务花了 970 美元，过线 16 篇，摊下来一篇约 60 美元，所以一次只修一种毛病。

**验收命令**：在 `data/checks/<任务>/check.sh` 写两组，要修的页，加至少三篇本来就好的（防止改好这篇、弄坏别篇）。在 maxwell 的工作区根目录跑，转的是工作区里的代码，环境用装好的那份：

```bash
set -e
E=${MAXWELL_PERCEIVES_ENV:-$HOME/.local/share/attention/perceives}/.venv
run() { PATH="$E/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD/apps/perceives/src" "$E/bin/python" -c 'from negentropy.perceives.cli.app import app; app()' "$@"; }
one() {  # PDF 起始页 结束页
  d=$(mktemp -d); ln -s "$1" "$d/source.pdf"
  run parse-pdf "$1" --page-start $(($2-1)) --page-end "$3" -m auto -o "$d/doc.md"
  python3 <家目录>/skills/internalization/scripts/pdfcheck.py "$d" --pages "$2-$3"
}
one <家目录>/corpus/<坏的那篇>/source.pdf 11 16
one <家目录>/corpus/<好的那篇>/source.pdf 1 10
```

改到 `uv.lock` 的，先照它另装一份：`MAXWELL_HOME=$PWD MAXWELL_PERCEIVES_ENV=<临时目录> python3 -I <家目录>/skills/internalization/scripts/intake.py tools --install`，再让 `E` 指过去。

有一页没转出来、丢了图表，或阅读顺序低于 0.85，就退出 1；补页不算数。先在没改过的 worktree 上跑一遍：坏的那篇应该是红的，好的那几篇本来就绿才放进来。0.85 只拿几篇试过：串栏的 0.79，正常的 0.96，有一篇好论文整篇只有 0.82。

**旧巡检留下的红线**，写进给 worker 的说明：

- 一轮只修一个根因，最多动 3 个文件；同一处修五次不成就记下来，放弃。
- 不改验收脚本，不改被测的 `doc.md`、`source.pdf`：改了它们，分数就不作数。
- 改完要从头转：转换器按 PDF 内容缓存切片，`output/.batch_state/` 不清，跑的还是旧代码。
- 不把试转的 Markdown 和图提交进 PR；没改代码就不开 PR。
- 不为一篇文档写死规则；修法要说得出是哪一类排版。
- 公式的改动要到浏览器里看一眼渲染，Markdown 看着对，KaTeX 也可能报错。

目录页变成空标题是有意过滤，不是毛病。
