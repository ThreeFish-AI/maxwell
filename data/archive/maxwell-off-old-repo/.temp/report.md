# 挡住旧仓：交付报告

## 结论

检索、收 PDF、收网页、精读入库、视频登记都不再靠旧仓，说明里没有一步要克隆它。PR：https://github.com/ThreeFish-AI/maxwell/pull/11（base `main`，未合并）。两轮评审的意见改完并推上去了（见文末），全套测试 255 项全过，转换环境已装在默认位置。

还没做的两件事：
- 推送脚本的 PR #12 开着，还没合。合进 `main` 以后等你通知，我再并一次 `main`、重跑测试。
- #9 合了以后，`docs/` 里三句「眼下还读旧仓」要换掉。

`data/checks/off-old-repo/check.py` 我没读、没跑。

## 改了什么

| 文件 | 改法 | 为什么 |
|---|---|---|
| `perception/scripts/kb.py` | 精读、踩坑记录读家目录的文件；链接提交取 `maxwell.git` 的 `refs/sync/base`，没有写 `main`；索引记内容指纹，`docs/` 一改 `status` 就说旧了 | 接口第 1 条。旧仓读不到后这两类会整个从索引里消失 |
| `internalization/scripts/intake.py` | 新增 `tools [--install]`；代码跑 `apps/perceives/src`，环境在 `~/.local/share/attention/perceives/`；`python -I -B`，不写 `apps/` | 接口第 2 条 |
| `perception/scripts/sandbox.py`（新） | 从 `brief.py` 拆出沙箱，`brief.py` 和 `intake.py` 共用 | 任务要求能共用就别抄 |
| `internalization/scripts/home.py` | `tools()` 查新环境，锁文件对不上也点名 | 第 3 条 |
| `internalization/scripts/reading_check.py` | 基线 `origin/main`，知识索引换位置，`CHANGELOG`、两个旧仓脚本去掉，加「没有新加音频、视频和动图」（扩展名照旧仓脚本的清单，另加 `.apng`） | 第 4 条 |
| `influence/scripts/videos.py`、`influence/SKILL.md` | `pull` 不动 `source/`；集名从 `source/` 和已收的 `takes/` 一起认 | 第 5 条。`takes/` 里有 10 个旧系列目录在 `source/` 里没有，只认 `source/` 会漏收 |
| `_evals/score_qa.py`、`run_search.py` | 跟 `kb.py` 读同一处 | 第 6 条 |
| `README.md`、`_evals/README.md`、`internalization/SKILL.md`、`research-library.md`、`fidelity.md`、`presets.md` | 去掉克隆旧仓，命令换成 maxwell 的路径和分支 | 第 7 条 |
| `publish_wiki.py`、`brief.py`、`test_scripts.py` 的注释 | 「`brief.py` 里也有一份」改成 `sandbox.py`；「家目录外只有两个工具的程序」两处改准 | 事实变了 |

追加的两条（软链接）：
- `lock.sha256` 在装好、挪到正式位置之后用 `open(..., "x")` 独占新建。环境目录是软链接、或 `lock.sha256` 是软链接或非普通文件，停下并点名；装到一半冒出来的，删掉这次的半成品，原来那份放回去。
- 同一个道理顺手收紧了两处：旧环境挪到沙箱写不到的 `.old-*`（原来挪进 `.new-*`）；`pyvenv.cfg`、`.venv`、`python` 是软链接就停；改路径挪到换上正式位置之后做。

## 测试前后

改之前：
```
234 项，34 组，0 组没过，143 秒
```

先写测试看它红（节选）：
```
Kb      FAILED (failures=2, errors=1)   精读没进索引、docs 改过 status 没说旧
Convert FAILED (errors=6)               module 'intake' has no attribute 'PERCEIVES'
Home    FAILED (errors=1)               没有 'ENV'
Reading FAILED (failures=2, errors=1)   还在用 origin/feature/1.x.x
Videos  FAILED (errors=1)               git log 旧仓返回 128
软链接  FAIL  SystemExit not raised
```

改之后：
```
247 项，37 组，0 组没过，159 秒
```
把软链接检查那一行删掉，对应测试会变红（试过）。

检索（临时家目录，语料 26、精读 80、踩坑 268，6704 段）：
```
合计 30 题：第 1 名 17，前 3 30，前 5 30，前 10 30
没答案的 10 题里 9 题提示偏弱或没有命中；有答案的 30 题里 6 题也被提示
```
改之前的记录（`data/evals/search-2026-12-27.txt`）是第 1 名 17、前 3 30，有答案的题里 7 题被提示。

## 环境

- 大小：2.5 GiB（约 2.6 GB；`.venv` 2.4 G，Python 67 M），比预估的 2.2 GB 大。装前可用 16 GiB，装后 14 GiB。
- 耗时：8 分 22 秒，走本机代理下载。
- 装了 256 个包（锁文件 317 条，其余是开发组和别的平台的）。现场编译 3 个：`antlr4-python3-runtime 4.9.3`、`pylatexenc 2.10`、`undetected-chromedriver 3.5.5`，沙箱里编译通过，没有放开任何限制。
- `intake.py tools` 退出 0；没有残留的临时目录路径。
- 改了换上去的顺序以后，没有重装这 2.6 GB。用真 `uv` 在临时目录对一个无依赖的小项目装了两遍（第二遍盖掉第一遍），软链和 `sys.prefix` 都对。

## 转 PDF

怎么跑的：临时 `HOME`（不读 `~/.negentropy/` 和 `~/mineru.json`），`HF_HOME` 指本机缓存，`HF_HUB_OFFLINE=1`，代理指到不通的端口，保证不下载模型。`HF_HUB_OFFLINE` 不在 `intake.py` 放行的变量里，我只在测试外壳里加了它。缓存里的模型够用，没缺。

**`loop-engineering-ieee`（11 页，默认引擎）**：128.8 秒，最大内存约 1.9 GiB。跟语料库那篇比：

| 项 | 语料库 | 这次 |
|---|---|---|
| 字符数 | 57,458 | 56,167 |
| 标题 / 代码块 / 整页图 | 9 / 9 / 6 | 9 / 9 / 6（整页图在同样的页） |
| Markdown 表格 | 9 个 | 7 个：表 IV、V 变成整段文字 |
| 补段落的页 | 2、10 | 2、5、9、10 |
| 阅读顺序（不算补页） | 0.86 | 0.90 |

逐页（8 词命中率，原 → 新）：1 页 0.94→0.96，2 页 0.82→0.84，3 页 0.86→0.90，4 页 0.81→0.86，**5 页 0.93→0.75**，6 页 0.86→0.91，7 页 0.91→0.89，8 页 0.92→0.95，**9 页 0.73→0.66**，**10 页 0.73→0.64**，11 页 0.97→0.97。第 5、9 页丢的段落进了文末补页，正文里没有。各阶段都成功（文字 pymupdf，版面、表格、代码 docling，公式和插图阶段按页面特征跳过）。

**对照**：`rewriting-their-own-rules`（25 页，12-26 用旧环境收的）用新环境重转，`doc.md` 逐字节相同，296 秒。

网页抽取（`trafilatura`）和按页切分（`fitz`）在装好的环境里跑通。`fidelity.md` 第 5 节的 `run` 函数照抄跑过一页，能用。

## 没把握的

- `loop-engineering-ieee` 的差别我判断来自旧库导出时的转换器版本或配置：它是 6 月导出的，而 12-26 收的那篇能逐字节复现。没有直接证据，因为不能动旧仓克隆，没法用旧环境重转这一篇。表 IV、V 成了整段文字，要用这两张表得看原 PDF 或 `redo`。
- 转换器还会读 `~/.negentropy/perceives.config.yaml`（位置没改）。这次用临时 `HOME` 没读它；家里有这份配置时结果可能不同。
- 现场编译那 3 个包的构建依赖（`setuptools` 一类）不在锁文件里，安装时现解析。
- 转换本身没套沙箱，跟以前一样。

## 看见了没改的

- `publish_wiki.py`、`wiki_library.py` 还从旧仓取东西，归 #10。
- `_evals/README.md` 第 11 行写的「223 项」过时了（改之前就是 234，现在 255）。
- `reading_check.py` 列新增文件用的是按空白切分，带空格的文件名会认错（原有写法）。
- `public_check.py` 开头的用法示例还写 `origin/feature/1.x.x`。

## 第一轮评审的 8 条

改在 `intake.py`、`kb.py`，外加两处测试和一处说明。「拆掉」一列是 `.temp/mutate.py` 里的改法：每次只拆那一句，跑对应用例，11 种全部变红（记录在 `.temp/mutate.txt`），跑完原样放回。

| 条 | 改在哪 | 拆掉哪一句会红 |
|---|---|---|
| 1 同时装互删 | `alone()`：对 `ENV/.lock` 加 `flock`（不等待），拿不到就退出；拿到锁才清场，装完才放。`install()` 先查 `.lock` 是不是软链接 | 删掉 `flock` 那两行：并发用例红。删掉 `plain(".lock")`：软链接用例红 |
| 2 认错目录 | `ours()`、`installed()`、`sealed()`：只认空目录、`.lock` 里有记号的、或装过完整一份的（含 `.old-*` 里的）。不认就点名退出，锁文件都不建 | `if not ours(root)` 改成 `if False`：认目录用例红 |
| 3 换目录中途断 | `recover()`：正式位置没记号时，先把 `.old-*` 里带记号的那份放回去，再清场 | 删掉 `recover(root)`：换目录用例红 |
| 4 记号写一半 | `build()` 的异常分支：这次新建的 `lock.sha256` 先删，再放旧的 | 删掉那次 `unlink`：记号用例红 |
| 5 停进程 | `stoppable()`：装的这一段把 SIGTERM、SIGHUP 变成退出，出来还原；原来就忽略的不接 | 去掉 `with` 里的 `stoppable`、或去掉还原那个循环：停进程用例都红 |
| 6 没推上去的链接 | `unpushed()`：按 blob 比链接钉的提交，踩坑记录按条比，结果记进索引；`cite` 列进「要看」，`--render` 只写标题；`search`、`show` 带〔未推〕；退到 `main` 时说没法确认。`SKILL.md` 加一行怎么处理 | `gone = unpushed(head)` 改成 `[]`、或 `entry()` 原样返回整块：检索用例红 |
| 7 空测试 | `test_off_old_repo.py`：素材库的「旧集」多放一个 `b.wav`，断言 `pull` 后收进来。`videos.py` 没改 | 删掉 `episodes()` 里并进 `takes` 名字那段：Videos 红 |
| 8 原图登记位置 | `research-library.md` 第 24 行改成 `docs/assets/source-figures/README.md` 的「清单」 | 说明文字，没有用例 |

自查时多补了一处（第 3、4 条之间）：半成品的 `.venv` 删不掉时，原来的写法仍会把旧记号放回去，拼出的半套环境看着像装好了。现在哪样的位置被占着就停在那里，记号最后放，旧的留在 `.old-*`，下次再装时换回来。把这个判断拆回原样，记号用例红。

**真 uv 验过的**（临时目录里装一个没有依赖的小项目）：首次装完有 `.lock .venv lock.sha256 python`；删掉 `.lock` 再装能认出来；第二个并发安装被拒，先装的成功；uv 跑着时发 SIGTERM，退出 1、uv 进程没了、`.new-*` 和 `.old-*` 清掉、原来那份记号在；指到别人的目录被拒，里面的文件没动。

默认位置那份 2.6 GB 没重装，只读验过：`installed`、`ours` 都认，`intake.py tools` 退出 0。

**测试与提交**：253 项，37 组，0 组没过（最后一次 67 秒）。提交 `f17a2ae`、`919e234`、`426515f` 已推，PR 正文已更新。推送前扫过改动和 PR 正文，没有命中。

**没把握的**：半成品连删都删不掉时（权限被改一类），下次安装会带着报错停下，原来那份留在 `.old-*`，要手动处理。〔未推〕是建索引时比的，推上去并拿回家以后 `status` 会说索引旧了，要再跑 `index`。

## 第二轮评审的 3 处

| 条 | 改在哪 | 拆掉哪一句会红 |
|---|---|---|
| 1 重建索引的步骤 | `perception/SKILL.md` 第 64 行：等 PR 合进 `main`、`repo.py pull` 拿回家以后再 `KB index`，不为一个链接自己去推。`pull` 这个子命令在 PR #12 里 | 说明文字，没有用例 |
| 2 没法比时的成稿 | `kb.py` 的 `cite --render`：没有同步仓库时，精读和踩坑记录只写 `（《标题》）`，「要看」里说明；语料库的链接照给，索引里的链接照旧指到 `main` | 删掉那一行判断：新用例 `test_没有同步仓库_…` 红 |
| 3 收尾时被停 | `intake.py` 的 `build()`：记 `done` 之前把 SIGTERM、SIGHUP 设成忽略，出了 `stoppable()` 照旧还原 | 删掉那一行：新用例 `test_装完了在收尾时被停_…` 红 |

`.temp/mutate.py` 现在 13 种拆法全红。全套 255 项，37 组，0 组没过，112 秒。提交 `69779e94d09fca0f8b96997c9f8951b3350be06b` 已推，PR 正文已跟着改，推送前扫过改动和正文，没有命中。

评审提到真 `uv` 验并发和停进程没找到保存的输出：那几项是在对话里直接跑的，没有存成文件。

花费：本会话约 10.7 美元（按会话记录里最后一次累计值 10.11 加上这之后的用量外推）。
