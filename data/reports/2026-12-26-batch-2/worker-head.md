仓库 ThreeFish-AI/negentropy，你在 worktree ~/orca/workspaces/negentropy/wiki-from-files，分支 wiki-from-files，从 origin/feature/1.x.x（318a3f4a6）切出。

## 为什么要改

- 发布 Wiki 现在第一步就要连 PostgreSQL（`scripts/publish-wiki-pages.sh` 的 Step 1，`apps/negentropy/scripts/export_wiki_content.py`）。那个库已经停用，整站都发不出去。
- 站上 `wiki/` 下的 19 篇文章以前只存在库里，现在正文和图都在仓库外的一个目录，格式见补丁里 `build_library_pack`。仓库只认目录格式，不需要知道是谁准备的。
- 硬约束：发布可以在一份临时克隆里完成，除了这份克隆和临时目录，不往这台电脑的任何地方写。所以不能要求本机有后端的 `.venv`，也不能依赖 `~/.negentropy`。

## 从哪里开始

我有一份能过验收的原型：`~/.orca/bots/attention/data/reports/2026-12-26-batch-2/negentropy.patch`，`git apply` 就能用。它没有测试和说明，写得也赶。你对成品负责：觉得哪里不对、太绕、不合仓库习惯，就改。原型里几处是踩过坑的，改之前先想清楚：

- **按路径加载 `wiki_docs_ingest.py`**：走包导入会先跑 `negentropy/knowledge/__init__.py`，把整个后端带出来。
- **依赖写在脚本头里，用脚本自己的锁文件**：我试过加依赖分组再 `uv lock`，它顺手把无关的 `microsandbox` 从 0.1.8 升到了 0.8.7，所以后端的锁文件不能动。
- **查草稿用 `git status --porcelain --untracked-files=all`**：导出是直接扫磁盘的，没进 git 的草稿也会被发上公网；只看 `git diff` 查不到，不带 `-uall` 只会报到目录。
- **消失的页面逐条跟 `WIKI_PAGES_REMOVED_OK` 比**，不能只比数量：一增一减会骗过去。
- **两份清单的差别用 `comm` 列，不用 `diff <(…) <(…)`**：macOS 自带的 `diff` 在沙箱里读不了进程替换。
- **图片打包进 `/assets/repo/…`**：线上现在有 140 张图直接从 GitHub raw 取，其中 6 张已经 404。

## 除了原型，还要做的

1. **测试**，放在 `apps/negentropy/tests/unit_tests/` 下，这样 CI 会跑到。要盖住：六种该停的情况（没提交的草稿、没推送的提交、没给文章目录、文章里的图缺一张、少一篇文章、消失的网址跟清单对不上）；直接推一份构建好的站点；同目录的文章按序号排、没有序号的排最后；路径里有空格和中文的图。脚本的测试用假的 `pnpm` 和本地裸仓库，不真的构建，也不联网。每条测试都先把它要防的那处改坏，看到它红了再改回来，报告里列出来。
2. **说明**：`docs/reference/wiki/deployment.md` 是这件事的单一事实源，把数据库那条路换成现在这条，写清新增的几个环境变量、六种会停的情况、怎么演练、怎么推演练过的那一份。跟着改 `ops.md`、`user-guide/publishing.md`、`apps/negentropy-wiki/README.md` 里对不上的地方。界面里的「发布」按钮从此推不上线（脚本会因为没给目录而停），要如实写。
3. **图**：`docs/assets/mermaid/wiki/` 里画着「从数据库导出」的图，按仓库现有的图表管线重画；画不了就在报告里说是哪几张，不要留着错图不说。
4. **旧提示**：`scripts/cli.sh`、`scripts/build-wiki-local.sh` 里还在说「DB 未就绪」的提示和注释，改成现在的原因。
5. **经验**：`docs/.agents/issue.md` 按现有格式登记一条，写这次真正踩到的坑。

