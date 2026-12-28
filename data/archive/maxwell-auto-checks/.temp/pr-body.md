## 改了什么

加一个工作流 `.github/workflows/checks.yml`，PR、推 `main`、手动触发时自动跑。

```text
改了哪块                 PR 按改动路径挑；推 main 和手动触发全挑
├─ 脚本                  macOS：run.py 全套，有一项跳过就红
├─ 转换程序·测试          ubuntu；推 main 和手动触发再加 macOS
├─ 转换程序·ruff 和 mypy
├─ 转换程序·bandit 和 pip-audit
├─ 转换程序·打包          构建 wheel，装上能导入、命令能起
└─ 网站                  lint、前端测试、导出器和发布脚本测试、用样例内容构建
公开扫描                  每次都跑，扫这次新增的内容
全部通过                  汇总一格：跳过的算过，失败和取消算没过
```

只改文章、语料、数据的 PR 只跑公开扫描。例外：`docs/reference/perceives/` 和 `docs/reference/wiki/` 下的说明被测试读，改它会跑对应那块；`README.md`、`.gitignore` 归脚本那块。还有一处要知道：#12 合进来以后，有一条脚本测试会读真仓库的 `corpus/` 和 `data/checks/`，只改语料的 PR 不跑它，推进 `main` 时兜底。权限只给 `contents: read`，fork 提的 PR 跑同一套。第三方 action 只用官方的 `actions/*`、`astral-sh/setup-uv`、`pnpm/action-setup`，钉到提交号。

脚本放 macOS 跑：ubuntu 整格快（64 秒对 159 秒），但 37 组里有 6 组过不了（[那次运行](https://github.com/ThreeFish-AI/maxwell/actions/runs/52195832085)；没有 `sandbox-exec`、`cp -c`、`/private/tmp`、PDFKit）。

为了在 GitHub 机器上跑得起来的改动（没动业务代码）：

- `skills/_evals/run.py`：有跳过就把跳过的项和原因打出来，`--max-skips N` 超了算没过。带这个参数时还用 `ast` 对一遍数：源码里写了 `test_` 却没收进来的（`IsolatedAsyncioTestCase`、多基类、模块级函数这类写法）直接红，日志里打出文件和名字。改动插在 #12 没动的行之间，能自动合上。
- `apps/wiki/tests/exporter/test_publish_wiki_pages.py`：备份分支名只到秒，回滚测试在快机器上同一秒撞名，改成等到下一秒。
- `apps/perceives/tests/integration/test_e2e_performance.py`：两条性能基准在 auto 模式下会跑真流水线，换成替身（跟 #13 的改法一样）。
- 脚本那格用检出的历史建一个裸仓库 `data/repos/maxwell.git`：#12 有两条新旧扫描规则对比的测试要从这里取旧版，没有就跳过。
- `apps/perceives/tests/integration/test_e2e_error_resilience.py`：去掉一条「超过 5 秒就红」的断言。这条用例查的是数据有没有丢，macOS 上跑出过 5.56 秒，同一份代码另外两次是过的。

### 转换程序在 CI 里不跑的测试

跳过数有上限（ubuntu 24，macOS 16），多跳一条就红，是哪几条看日志里的 `SKIPPED` 行。

| 原因 | ubuntu | macOS |
|---|---|---|
| 缺 PDF（`apps/perceives/assets/` 不进仓库） | 12 | 12 |
| 要 GPU | 6 | 0 |
| 要 macOS（MPS） | 2 | 0 |
| 要联网（`RUN_NETWORK_TESTS=1`） | 1 | 1 |
| 测试里找不到要用的工具或方法，自己跳了 | 3 | 3 |
| 标了 slow，`-m "not slow"` 不选（不算在跳过里） | 55 | 55 |

说明文档三处补了一句 PR 会自动跑。`pip-audit` 的放行清单逐条重核过，31 条减到 10 条，理由写在工作流注释里。

## 证据

最终提交连着两次全绿：https://github.com/ThreeFish-AI/maxwell/actions/runs/52234967806

| 格 | 第 1 次 | 第 2 次 |
|---|---|---|
| 脚本 | 175 秒 | 178 秒 |
| 转换程序·测试（ubuntu） | 240 秒 | 248 秒 |
| 转换程序·ruff 和 mypy | 118 秒 | 109 秒 |
| 转换程序·bandit 和 pip-audit | 78 秒 | 68 秒 |
| 转换程序·打包 | 64 秒 | 61 秒 |
| 网站 | 69 秒 | 71 秒 |
| 公开扫描 | 12 秒 | 12 秒 |
| 改了哪块 | 10 秒 | 11 秒 |
| 全部通过 | 4 秒 | 2 秒 |

各弄坏一处，对应那格变红，随后还原：

- 跳过上限：ubuntu 的上限故意调到 23，转换程序那格红（「跳过 24 条，上限 23」）。https://github.com/ThreeFish-AI/maxwell/actions/runs/52234285361/job/161529048168
- 脚本：拿掉触发测试的 MCP 开关，`test_触发测试不带MCP` 失败。https://github.com/ThreeFish-AI/maxwell/actions/runs/52202987411
- 转换程序：保真格式化原样返回，4 条格式化测试失败。https://github.com/ThreeFish-AI/maxwell/actions/runs/52203608856
- 网站：站内链接不补结尾斜杠，`wiki-href` 测试失败。https://github.com/ThreeFish-AI/maxwell/actions/runs/52204694951

#12、#13 合进来以后这份工作流不用改。验的是 #12 `d901145` 和 #13 `9452b5b`（它们两个之间 `skills/_evals/README.md` 有一处冲突，取了 #12 那边），在临时分支上合了跑，跑完删掉：

- https://github.com/ThreeFish-AI/maxwell/actions/runs/52234225914 ：脚本 573 项、0 跳过、没有漏收的用例，那格 10.8 分钟；转换程序 ubuntu 跳过 24 条、macOS 跳过 16 条，都在上限内；网站和扫描全过。脚本那格前两次没分到 macOS 机器，重跑后通过。
- 跳过闸在合进 #12 后拦下过一次（2 项跳过，红），于是加了上面的裸仓库那一步：https://github.com/ThreeFish-AI/maxwell/actions/runs/52204668755
- #12 把脚本测试改成一个用例一个进程，脚本那格一度要 12.8 分钟；给 Python 加 `-X cpu_count=6` 降到 9.3 分钟：https://github.com/ThreeFish-AI/maxwell/actions/runs/52215103224

## 合并风险

**Door:** two-way。删掉工作流文件就回到现在。

**Blast Radius:** CI

- `pip-audit` 遇到新公告会红，跟 PR 改了什么无关。
- GitHub 的 macOS arm64 机器紧时，脚本那格会排满 15 分钟被取消，要手动重跑；验证这半天里 macOS 任务碰到过 11 次。免费的 Intel 机器试过不行：上面没有现成的 poppler 包，从源码编 15 分钟装不完。
- 转换程序的 macOS 测试只在推 `main` 和手动触发时跑，PR 上看不到。
- 分支历史里有几笔标着「验证用」的提交和对应的还原，最终内容里没有；不想留就用 squash 合。
- 「全部通过」还没设成合并前必过，要不要设看你。

🤖 Generated with [Claude Code](https://claude.com/claude-code)
