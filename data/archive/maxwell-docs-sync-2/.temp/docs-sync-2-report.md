# docs-sync-2 交活报告

2 处口径差都改好了，PR #33 已开，CI 全绿，没有冲突，等主人定合不合。

- PR：https://github.com/ThreeFish-AI/maxwell/pull/33 （`docs-sync-2` 合进 `main`，2 个文件，+2/-2，`MERGEABLE/CLEAN`）
- CI 运行号：52684901013，https://github.com/ThreeFish-AI/maxwell/actions/runs/52684901013 。「改了哪块」「公开扫描」「全部通过」三格成功；脚本（macOS）、转换程序、网站按只改文档的规则跳过。

## 改前改后

### `d47b6b0` `docs/concepts/design/qa-delivery-pipeline.md` 第 28 行

- 改前：- **你自己配的词表和正则**：`data/private-terms.txt`（必须有，没有就停）和 `data/private-patterns.txt`（可以没有）。
- 改后：- **你自己配的词表、正则和项目名清单**：`data/private-terms.txt`（必须有，没有就停）、`data/private-patterns.txt`（可以没有）和 `data/private-notes.md`（里面列的公司项目名同样拦，命中了也不显示原文；有词表没有这份清单就停）。
- 依据：`public_check.py:16-18`。比原话多一个「也」字：`public_check.py:2` 写明词表里的词和自配写法同样不打原字，不加容易读成只有项目名不显示。

### `e4d8693` `docs/concepts/operations/development.md` 第 31 行

- 改前：新东西放进家目录里，不散到别处；只有视频成片单独放。
- 改后：新东西放进家目录里，不散到别处；视频成片例外，单独放 `~/Documents/video/`。家目录之外另留简报工具、转换环境、要改的仓库，以及诊股的台账和报告（在 `~/.vibe-stock/`，不搬进家目录，也不进公开仓库），见 [本体和会话](../framework.md#本体和会话)。
- 依据：`SOUL.md:85-87`、`docs/concepts/framework.md:24`。没写「四样」这个数，免得以后增减时又对不上。

## 验证

- 临时家目录实跑 `public_check.py`：没有词表，停；有词表没有 `private-notes.md`，停；两份都有、没有 `private-patterns.txt`，照常扫；词表、正则、项目名各一处命中，都打「不显示」。真的那几份名单没打开过。
- `python3 data/checks/readme/check.py 1 2 3 4 5 6`：6 项全过，退出码 0。
- 两份文件的 6 条相对链接和锚点都在，含新加的 `../framework.md#本体和会话`；换成不存在的锚点会报错，说明查得出来。
- 破折号 0 处；硬折行 0 处（故意折行的反例报得出来）。
- 推送前 `public_check.py --git "$PWD" --base origin/main`：扫了 6 份，没有命中；PR 标题和正文单独扫：没有命中。

## 看见了没改

- `qa-delivery-pipeline.md` 第 24 行说三类命中都「只报位置和类型」，内部措辞那一类其实会把命中的词照打出来（`public_check.py:2` 和 `:263`，实跑也是）。PR 正文里也列了。

## 要知道的

- 两个提交的尾部签名照 `commit` 技能的格式写。`main` 的历史里以前没有这种签名，用的是 Claude 署名或不写。
