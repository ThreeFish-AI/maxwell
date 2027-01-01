# guided-learn 门禁回归结果（unknown）

生成时间 2026-12-31T17:18:10+08:00。对象是 references 内嵌的 11 段 bash 围栏，其中 9 段可执行脚本在合成夹具上实跑，SR-05、SR-06 只抽取不执行。判定只看 stdout 的标签与计数。class 含义：basic 是脚本声称要拦的基础错误，silent 是 u8、u10 点名的静默通过形态，benign 是不应报的干净变体，usage 是入参误用（以 ABORT 为检出，给出 FAIL 记误判）；expect 为 assert 的是变换断言，只看断言成立与否。数字一律按 BSD sed 工具链统计，GNU sed 对照单列。基线数字记在 evals/README.md，本文件只是本次运行的结果。

## 0 数字

| 指标 | 数值 |
| :-- | --: |
| 干净运行数 | 4 次，全绿 |
| mutation 总数 | 115 |
| 应报 | 57 |
| 拦住 | 57 |
| 检出率 | 100% |
| 静默通过 | 0 |
| 不应报 | 43 |
| 误报 | 0 |

- 干净夹具：全部全绿（只跑了 FP-06、FP-07、FP-08、FP-09）。共 4 次干净运行：每段按其输入分支各跑一次。
- 其余计数：变换断言（FP-07 生成器产物、SR01-M10 转换结果与内置断言）15 个，成立 15 个；入参误用 7 个，ABORT 拦住 7 个、静默通过 0 个、误判 0 个；夹具或脚本错误 0 个。
- 静默通过的 0 个 mutation 分布：无。
- 误报的 0 个 mutation 分布：无。
- 静默通过最多的形态：。

逐脚本：

| 脚本 | 干净夹具 | mutation | 应报 | 拦住 | 检出率 | 静默通过 | 不应报 | 误报 | 变换断言成立 | 入参误用：ABORT / 静默 / 误判 |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: | --: | :-- |
| FP-06 | 全绿 | 17 | 12 | 12 | 100% | 0 | 5 | 0 | 0/- | 3 / 0 / 0 |
| FP-07 | 全绿 | 21 | 4 | 4 | 100% | 0 | 2 | 0 | 15/15 | 1 / 0 / 0 |
| FP-08 | 全绿 | 23 | 14 | 14 | 100% | 0 | 9 | 0 | 0/- | 2 / 0 / 0 |
| FP-09 | 全绿 | 54 | 27 | 27 | 100% | 0 | 27 | 0 | 0/- | 1 / 0 / 0 |
| 合计 | 全绿 | 115 | 57 | 57 | 100% | 0 | 43 | 0 | 15/15 | 7 / 0 / 0 |

应报项按类别拆开（不含变换断言）：

| 脚本 | 基础错误 | 其中拦住 | 静默通过形态 | 其中仍拦住 |
| :-- | --: | --: | --: | --: |
| FP-06 | 2 | 2 | 7 | 7 |
| FP-07 | 1 | 1 | 8 | 8 |
| FP-08 | 3 | 3 | 9 | 9 |
| FP-09 | 25 | 25 | 1 | 1 |
| 合计 | 31 | 31 | 25 | 25 |

按形态标签（任务点名的 8 个形态排在前面）：

- 空输入（作答原文为空）：拦住 2（FP08-M02、FP08-M02b）
- 未闭合折叠：拦住 1、符合预期 2（FP07-M08、FP07-M09、FP07-M10）
- 入参留空或非法：ABORT 拦住 2（FP06-M03、FP06-M15）
- 摘录未命中：拦住 1（FP08-M01）
- 作答抽取：拦住 2（FP08-M03、FP08-M07）
- 多字节空格归一：符合预期 1（FP08-M11）
- 行话词：拦住 5（FP09-M08、FP09-M09、FP09-M10、FP09-M42、FP09-M43）
- 全角标点：拦住 1、符合预期 1（FP09-M43、FP09-M44）

## 1 逐脚本明细：静默通过与误报

「静默通过」指应报而未报：stdout 与干净夹具同形，痕迹只留在不被判定的位置。「误报」指不应报的干净变体被报了。

### 静默通过


无。

### 误报


无。

## 2 入参误用的下场

- `FP06-M03` 短名 B 留空：grep 报 empty (sub)expression，stdout 照常打印计数：ABORT 拦住。输出：（stdout 为空）
- `FP06-M15` 短名含正则元字符（C++）：ABORT 拦住。输出：（stdout 为空）
- `FP06-M16` F 写绝对路径而 D 为相对路径：自引行漏过排除，被报成 STALE：ABORT 拦住。输出：（stdout 为空）
- `FP07-M20` 成稿路径不存在：ABORT 拦住。输出：ABORT: 成稿缺失
- `FP08-M15` 作答文件不存在：ABORT 拦住。输出：ABORT: 文稿或作答缺失
- `FP08-M16` open.md 缺失（没先跑 FP-07）：ABORT 拦住。输出：ABORT: 文稿或作答缺失
- `FP09-M25` 成稿路径不存在：ABORT 拦住。输出：ABORT: 成稿缺失

## 3 GNU sed 对照（SR-04，nrm() 所在脚本）

本次没有跑 GNU sed 对照（未安装 gsed，或指定了 --no-gsed）。

## 4 干净夹具逐次结果

- FP-06／default／bsd：verdict=PASS，提示性信号正常，rc=0。输出：INBOUND FILES: 4（扫描范围内除本笔记外的文本文件数） ⏎ INBOUND LINES: 8 · ANCHORS: 8
- FP-07／default／bsd：verdict=PASS，提示性信号正常，rc=0。输出：open 64 行 · listen 58 行 ⏎ （无） ⏎ == END ==
- FP-08／default／bsd：verdict=PASS，提示性信号正常，rc=0。输出：CHECKED: 摘引 3 条 · 复述句 3 句 · 编号回答 3 条 ⏎ == END ==
- FP-09／default／bsd：verdict=PASS，提示性信号正常，rc=0。输出：ABBR: （无） ⏎ JARGON: （无） ⏎ NO BRIDGE: （无） ⏎ FOLD KEY: （无） ⏎ PRE-CHECK: 扫描 76 行 · 缩写 0 · 行话 0 · 无正文段 0 · 折叠块机制词 0 · 候选合计 0 · 自测答案块放行 1 ⏎ == END ==

## 5 方法与边界

- 抽取：按文件 + 所在小节标题 + 小节内代码围栏序号定位（定位键在 gate_regression.py 的 SPECS；逐段的定位键、原始与产出 sha256、占位符替换前后的原文行在 index.json）。run 只认与当前 references 一致的抽取产物和未被改动的夹具。
- 工具链：GNU bash, version 3.2.57(1)-release (arm64-apple-darwin26)；grep (BSD grep, GNU compatible) 2.6.0-FreeBSD；BSD sed /usr/bin/sed（无 --version；宿主侧绝对路径 /usr/bin/sed）；awk version 20200816（`/usr/bin/awk`）；对照用 /opt/homebrew/bin/gsed (GNU sed) 4.10。门禁脚本的 PATH 钉成 `/usr/bin:/bin`，GNU sed 对照钉成 `/private/var/folders/9_/1t5y2715501bn6plsq7fdk6c0000gn/T/arsenal-move/gates1/d/runs/_shim/sed:/usr/bin:/bin`，逐项解析结果在 results.json 的 meta.toolchain.resolved_under_pinned_path。
- 夹具指纹运行前后一致：True（97e5c68921e72ed5…）。每个 mutation 都在干净夹具的新副本上应用，跑完即删，不存在还原失败的路径。
- 判定口径：凡有 ABORT 行即记 ABORT。SR-01 要求两段对账为空、UNIT MISS 为 0、END OK 且有 sha 行（html 干净用例先做首次运行预处理）；SR-03 以输出为空为过；SR-04 要求无 EXCERPT MISS、NUMBER MISS、URL UNREG、WORDS OVER，COUNTS 八项全 0，REFS 等于在用加锚点（脚本只给三个数，相等与否由本脚本比），COVERAGE 行的未闭合为 0 且漏写、部分、失真三项为 0（COVERAGE MISS、LANDING MISS、LANDING THIN、LANDING REUSED、UNRESOLVED 与未登记的 COV CHANGED 计入未闭合；NUMBER DRIFT、REF MISS、REF UNANCHORED、QUAL BARE NONE、QUAL BAD NONE 计入 COUNTS 的未命中；QUAL WARN 是增量回执里的降级提示，不计入；回执行末追加的首轮三项不在 stdout 里，不参与判定），另有 FIRST MISSING 与 TIER MISMATCH 计入 Phase 4 出口放行；MECH SHRUNK、COV NOFREEZE 只提示；FP-04 要求 BASELINE 行带基线所在目录、无 NUM MOVED、INV PASS、FENCE OK、REFS OK、FIG OK、无 HEDGE DROP、CLEAN PROSE OK、无 PATCH LOST、PATCH NOT NEW、PATCH NONE、TEMPLATE HEADING、EMPTY SECTION，无 WORDS OVER 或首轮（基线目录 draft）超出不多于 PATCH WORDS 的合计（合计最多按 800 计，PATCH OVER 只提示额度已封顶；只因补阙超出的照常出闸；回 Phase 4 重跑的基线目录是 draft-r<n>，报出即 FAIL），且有 `== END ==`；FP-05 看 ANCHOR MISS COUNT；FP-06 看有无 STALE INBOUND 行；FP-07 是生成器，跑到 `== END ==` 且无 WARN 行算完成，内容由 mutation 自带的断言判；FP-08 三节全空为过（EMPTY INPUT、NO QUOTE 落在摘引一节）；FP-09 要求有 `== END ==`、PRE-CHECK 汇总行候选合计为 0、四节无候选行且无 WARN 行，带 asserts 的不应报变体另须断言成立。REUSE HITS、QUAL WARN、PATCH THIN、PATCH OVER、SECTION THIN、MECH SHRUNK、COV NOFREEZE、MECH NONE 与视觉依赖候选是提示性输出，只在带 signal 的 mutation 里当检出依据；MECH NONE 只在非论文类且识别不到机制小节时出。SR-06 不执行，只用合成进程表单测其选进程的 awk 程序。
- 不在范围内：SR-01 的 repo、tex 分支，SR-05、SR-06 的真实执行，Linux 宿主（mawk、gawk 已用 brew 构建实测，Debian 构建的 mawk、GNU grep 与 bash 5 仍未验证），真实 lab 数据上的误报率。

## 6 复现

```bash
python3 -I evals/scripts/gate_regression.py all                      # extract → build-fixtures → gen-mutations → run
python3 -I evals/scripts/gate_regression.py run --only SR-01,FP-04  # 单独复跑某段
python3 -I evals/scripts/gate_regression.py run --clean-only        # 只看干净夹具
python3 -I evals/scripts/gate_regression.py run --compare <上次输出目录>/results.json
python3 -I evals/scripts/gate_regression.py all --awk /opt/homebrew/bin/mawk --out <另一个目录> --compare <默认 awk 的输出目录>/results.json  # 换 awk 整轮重跑并逐条对比
python3 -I evals/scripts/gate_regression.py extract --list-fences    # 定位失败时查现有围栏的定位键
```

逐次运行的 stdout、stderr、退出码与解析出的信号在 results.json；默认输出目录是 `<仓库根>/.temp/guided-learn-eval/gates`。
