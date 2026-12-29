# 只改文档的 PR 不排 macOS 的验收脚本：交付报告

用法（在被验仓库里跑）：`python3 -B <家目录>/data/checks/ci-docs/check.py [编号 …]`。脚本在 [check.py](check.py)（290 行），只看已提交的 HEAD，基线取 HEAD 跟 `origin/main` 的合并基点。全过退出 0，有没过的退出 1，脚本自己出错退出 2。新改法是基线那份 `changes` 作业里 `id: pick` 那一步的脚本不动逻辑、只把 `README\.md$` 从 `pick skills` 那一条里拿掉，这条验收脚本只判结果。

| 被测 | 结果 |
|---|---|
| `origin/main`（`f26406f` 的干净克隆） | 第 2、5 条红，退出 1（附一） |
| 临时克隆：把 `README\.md$` 从那一条里拿掉 | 五条全过，退出 0（附二） |
| 同两份，`PATH` 里不放 ruby（走脚本里的小解析器） | 输出跟有 ruby 时逐字相同，小解析器跟 ruby 读出来的结构也相等 |
| 逐条弄坏 18 处（五条各 3、6、3、3、3 处），另加 2 处对照 | 18 处全红，2 处对照全绿，一行一处在 [mutate.log](mutate.log) |

基线两条红都是真有：第 2 条红在只改 `README.md` 的 PR 还是 `skills=true`；第 5 条红在 HEAD 就是基线。耗时在同一台机器上量了三次：5.7 秒、8.2 秒、10.4 秒，机器上别的 worker 在干活、负载 5 到 10。慢在起进程：17 个场景每个要 4 次 git、2 次 bash，机器闲的时候一次 git 十几毫秒，忙的时候一百毫秒上下。

## 每条判法

1. **工作流读得懂**：HEAD 的 `checks.yml` 用 ruby 转成 JSON（`on` 会被读成布尔 `true`，换回来）；没有 ruby 就用脚本里只认这个文件写法的小解析器。顶层要有 `jobs`，里面有 `changes`、`scan`、`skills`、`done`。装了 actionlint 就跑，没装打一句「没装，没查」。
2. **场景演算**：从新旧两份工作流里各抽出 `id: pick` 那一步的 `run:` 原样跑 `bash --noprofile --norc -eo pipefail`（`shell: bash` 时 GitHub 就是这么起的）。每个场景在一个临时仓库里照改动的文件造出一个合并提交，第一父提交是底，跟 PR 检出的合并结果一样，脚本自己 `git diff` 算出改动；环境给 `EVENT`、`RUNNER_TEMP`、`GITHUB_OUTPUT`。表里 11 个场景加拼的 6 个。任务说的先往 `$RUNNER_TEMP/changed` 写改动文件我也写了，但把它的 mtime 设成 1970：基线脚本在 PR 时会自己重写这个文件，跑完 mtime 没变就说明脚本没自己写，算红（GitHub 上没有谁先写它）；push 时不先写。
3. **读 README 的用例还有人跑**：`skills` 作业要 `needs` 里有 `changes`，`if` 去掉空白和 `${{ }}` 后只能是 `needs.changes.outputs.skills == 'true'`（单双引号都行）；第 2 条的 push 场景里 `skills` 必须是 true；`skills/_evals/test_scripts.py` 里基线所有名字带「照README」的用例在 HEAD 都还在，一条都没有也算红。
4. **公开扫描照跑**：`scan` 没有 `needs` 也没有 `if` 才直接过。只有 `if` 时，它在 `pull_request` 下要算出 true（只认 `github.event_name`、`always()`、比较和与或非）。有 `needs` 时必须真有一个在 PR 下为 true 的 `if`，而且要么 `if` 里有 `always()`，要么依赖的作业个个都是没有 `needs`、没有 `if`、什么 PR 都跑的；不然被依赖的作业在只改文档的 PR 上跳过时，`scan` 跟着不跑。
5. **只动该动的**：基线到 HEAD 改过的文件只有 `.github/workflows/checks.yml` 和 `docs/.agents/issue.md`，别的列出来；没有改动也红。`checks.yml` 改了哪几行打在行末给人看。

## 没把握的

- **第 4 条比任务原文多想了一层，可能偏严**：原文是「没有 `needs`，或者它的 `if` 在 `pull_request` 下是 true」。我按「有 `needs` 就得真有一个 `if`」判，所以只给 `scan` 加一行 `needs: changes`（它其实什么 PR 都跑）也会红，提示「去掉 needs，或者 if 里写 always()」。嫌严的话把 `c4` 里 `else not needs` 改成 `else True`，就是只按原文判。
- **「跟基线一样」有两种比法**：三格都写「跟基线一样」的场景比整份输出逐字相等；有写死的格的场景（比如 `skills` 该 false）只比那三格，多出来的输出不比。
- **拼的 6 个场景是固定种子抽的**（20261230）：3 个从表里全部路径里抽 2 到 5 个，3 个只从 `README.md`、`docs/`、`data/` 下的路径里抽。有两组的文件完全一样。全是文档的场景 HEAD 的 `skills` 必须是 false，别的输出跟基线一样；不全是文档的场景三格都要跟基线一样。
- **小解析器只认这个文件用到的写法**：缩进的映射和列表、`|` 块、行内 `[ ]`、单双引号、注释。`>` 块是简单用空格接起来的，行内列表里有逗号的引号串、锚点、多文档都不认，读到不认的写法报「读不懂」而不是悄悄读错。有 ruby 的时候不跑它，所以它对不对只有这次「不放 ruby 跑一遍」证过。
- **`skills` 的条件只认那一种写法**：意思一样、写法不同的（比如 `!= 'false'`）会红，红的那句里带着现在的写法。
- **第 3 条的 push 那半句靠第 2 条的同一个场景**：单跑 `check.py 3` 会红「push 时 skills 不是 true」，要连第 2 条一起跑。
- **第 5 条只看文件名**：`checks.yml` 里跟 `pick` 无关的改动（比如把「脚本测试」那步的 `--max-skips 0` 去掉）不会红，只在行末列出改动的行，得人看一眼。
- **「照README」只查用例名在不在**，不查用例内容还读不读 README。
- **`.gitignore` 改动的 PR 照旧排 macOS**，这是照任务表判的，不是漏了。
- **actionlint 的严慢跟机器有关**：装了 shellcheck、pyflakes 它就一起查，这台机器装了 shellcheck。
- **场景演算的台子自己有个前提**：`changes` 作业的三个输出都得是 `${{ steps.pick.outputs.… }}`，接错了第 2 条直接红，不往下演算。
- **目标之外看见的**：`skills/_evals/README.md` 写 619 项，现在照 `run.py` 的 `cases()` 数是 640 个用例。

## 附一：`f26406f` 上的原样输出

```text
1 工作流读得懂：过
2 场景演算：没过：PR 改 README.md：skills=true，该是 false；PR 改 README.md、data/checks/readme/claims.json、docs/.agents/issue.md：skills=true，该是 false；PR 改 README.md、docs/.agents/issue.md、docs/concepts/readme.md：skills=true，该是 false；PR 改 README.md、data/checks/readme/claims.json、docs/.agents/issue.md、docs/concepts/readme.md：skills=true，该是 false；场景 17 个，拼的 6 个
3 读 README 的用例还有人跑：过
4 公开扫描照跑：过
5 只动该动的：没过：基线到 HEAD 没有改动，该改了 checks.yml 再验
```

## 附二：拼好那份上的原样输出

```text
1 工作流读得懂：过
2 场景演算：过；场景 17 个，拼的 6 个
3 读 README 的用例还有人跑：过
4 公开扫描照跑：过
5 只动该动的：过；checks.yml 改了 2 行：-          pick skills    '^(skills/|README\.md$|\.gitignore$|\.github｜+          pick skills    '^(skills/|\.gitignore$|\.github/)'
```
