# guided-learn 门禁回归结果（unknown）

生成时间 2026-12-31T17:17:48+08:00。对象是 references 内嵌的 11 段 bash 围栏，其中 9 段可执行脚本在合成夹具上实跑，SR-05、SR-06 只抽取不执行。判定只看 stdout 的标签与计数。class 含义：basic 是脚本声称要拦的基础错误，silent 是 u8、u10 点名的静默通过形态，benign 是不应报的干净变体，usage 是入参误用（以 ABORT 为检出，给出 FAIL 记误判）；expect 为 assert 的是变换断言，只看断言成立与否。数字一律按 BSD sed 工具链统计，GNU sed 对照单列。基线数字记在 evals/README.md，本文件只是本次运行的结果。

## 0 数字

| 指标 | 数值 |
| :-- | --: |
| 干净运行数 | 1 次，全绿 |
| mutation 总数 | 115 |
| 应报 | 77 |
| 拦住 | 77 |
| 检出率 | 100% |
| 静默通过 | 0 |
| 不应报 | 38 |
| 误报 | 0 |

- 干净夹具：全部全绿（只跑了 FP-04）。共 1 次干净运行：每段按其输入分支各跑一次。
- 其余计数：变换断言（FP-07 生成器产物、SR01-M10 转换结果与内置断言）0 个，成立 0 个；入参误用 5 个，ABORT 拦住 5 个、静默通过 0 个、误判 0 个；夹具或脚本错误 0 个。
- 静默通过的 0 个 mutation 分布：无。
- 误报的 0 个 mutation 分布：无。
- 静默通过最多的形态：。

逐脚本：

| 脚本 | 干净夹具 | mutation | 应报 | 拦住 | 检出率 | 静默通过 | 不应报 | 误报 | 变换断言成立 | 入参误用：ABORT / 静默 / 误判 |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: | --: | :-- |
| FP-04 | 全绿 | 115 | 77 | 77 | 100% | 0 | 38 | 0 | 0/- | 5 / 0 / 0 |
| 合计 | 全绿 | 115 | 77 | 77 | 100% | 0 | 38 | 0 | 0/0 | 5 / 0 / 0 |

应报项按类别拆开（不含变换断言）：

| 脚本 | 基础错误 | 其中拦住 | 静默通过形态 | 其中仍拦住 |
| :-- | --: | --: | --: | --: |
| FP-04 | 42 | 42 | 30 | 30 |
| 合计 | 42 | 42 | 30 | 30 |

按形态标签（任务点名的 8 个形态排在前面）：

- 全角冒号：符合预期 2（FP04-M33、FP04-M34）
- 数字改动：拦住 5（FP04-M01、FP04-M17、FP04-M18、FP04-M19、FP04-M20）
- 限定词丢失：拦住 3（FP04-M02、FP04-M14、FP04-M15）
- 参考条目增删：拦住 3（FP04-M07、FP04-M08、FP04-M09）
- 行话词：拦住 3、符合预期 1（FP04-M11、FP04-M29、FP04-M53、FP04-M56）
- 裸露字段标签：拦住 18、符合预期 3（FP04-M12、FP04-M22、FP04-M23、FP04-M24、FP04-M25、FP04-M26、FP04-M27、FP04-M28、FP04-M48、FP04-M49、FP04-M50、FP04-M51、FP04-M52、FP04-M54、FP04-M55、FP04-M83、FP04-M84、FP04-M85、FP04-M86、FP04-M87、FP04-M88）
- 基线与快照陈旧：ABORT 拦住 2（FP04-M32、FP04-M44）
- 字数门：拦住 2、符合预期 2（FP04-M57、FP04-M58、FP04-M59、FP04-M60）
- 入参留空或非法：ABORT 拦住 3（FP04-M61、FP04-M62、FP04-M63）
- 回 Phase 4 重拍：符合预期 1、拦住 1（FP04-M64、FP04-M103）
- 补阙登记行：拦住 15、符合预期 14（FP04-M65、FP04-M66、FP04-M67、FP04-M68、FP04-M73、FP04-M74、FP04-M75、FP04-M76、FP04-M77、FP04-M78、FP04-M79、FP04-M80、FP04-M81、FP04-M82、FP04-M89、FP04-M90、FP04-M91、FP04-M92、FP04-M93、FP04-M94、FP04-M95、FP04-M96、FP04-M97、FP04-M98、FP04-M99、FP04-M100、FP04-M101、FP04-M102、FP04-M104）
- 全角标点：符合预期 3、拦住 1（FP04-M69、FP04-M70、FP04-M71、FP04-M72）

## 1 逐脚本明细：静默通过与误报

「静默通过」指应报而未报：stdout 与干净夹具同形，痕迹只留在不被判定的位置。「误报」指不应报的干净变体被报了。

### 静默通过


无。

### 误报


无。

## 2 入参误用的下场

- `FP04-M43` 基线草稿缺失（draft/ 未快照）：ABORT 拦住。输出：ABORT: 基线或成稿缺失
- `FP04-M44` 进度清单 lab/progress.md 缺失：基线 sha256 无处核对，应 ABORT：ABORT 拦住。输出：ABORT: 基线 sha256 8674f3d3a7f41f83e3b537a38b7783c1db4522a5efe16ca3d782771cd6ac1d14 未在进度清单 {WS}/lab/progress.md 登记；登记后再跑，严禁用现稿重建基线
- `FP04-M61` 字数上限填 abc：ABORT 拦住。输出：ABORT: WL 须为正整数或 -（不计字数），现为：abc
- `FP04-M62` 字数上限填 0：ABORT 拦住。输出：ABORT: WL 须为正整数或 -（不计字数），现为：0
- `FP04-M63` 基线目录填 draft-r1 而 lab/draft-r1/ 不存在：基线缺失，应 ABORT：ABORT 拦住。输出：ABORT: 基线或成稿缺失

## 3 GNU sed 对照（SR-04，nrm() 所在脚本）

本次没有跑 GNU sed 对照（未安装 gsed，或指定了 --no-gsed）。

## 4 干净夹具逐次结果

- FP-04／default／bsd：verdict=PASS，提示性信号正常，rc=0。输出：BASELINE: draft/013-tinycache.md sha256 8674f3d3a7f4（已在进度清单登记） ⏎ FENCE OK ⏎ REFS OK ⏎ FIG OK（基线原图 1 张、署名 1 条） ⏎ INV PASS（丢失 0 / 新增 0） ⏎ CLEAN PROSE OK ⏎ == 模板标题 0 处 · 空节 0 处 · 过薄节 0 处 == ⏎ WORDS: 基线 864 / 成稿 997 / 上限 10000 / 余量 9003 ⏎ PATCH…

## 5 方法与边界

- 抽取：按文件 + 所在小节标题 + 小节内代码围栏序号定位（定位键在 gate_regression.py 的 SPECS；逐段的定位键、原始与产出 sha256、占位符替换前后的原文行在 index.json）。run 只认与当前 references 一致的抽取产物和未被改动的夹具。
- 工具链：GNU bash, version 3.2.57(1)-release (arm64-apple-darwin26)；grep (BSD grep, GNU compatible) 2.6.0-FreeBSD；BSD sed /usr/bin/sed（无 --version；宿主侧绝对路径 /usr/bin/sed）；awk version 20200816（`/usr/bin/awk`）；对照用 /opt/homebrew/bin/gsed (GNU sed) 4.10。门禁脚本的 PATH 钉成 `/usr/bin:/bin`，GNU sed 对照钉成 `/private/var/folders/9_/1t5y2715501bn6plsq7fdk6c0000gn/T/arsenal-move/gates1/b/runs/_shim/sed:/usr/bin:/bin`，逐项解析结果在 results.json 的 meta.toolchain.resolved_under_pinned_path。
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
