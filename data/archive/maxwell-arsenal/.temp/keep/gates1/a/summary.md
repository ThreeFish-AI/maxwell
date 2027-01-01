# guided-learn 门禁回归结果（unknown）

生成时间 2026-12-31T17:17:48+08:00。对象是 references 内嵌的 11 段 bash 围栏，其中 9 段可执行脚本在合成夹具上实跑，SR-05、SR-06 只抽取不执行。判定只看 stdout 的标签与计数。class 含义：basic 是脚本声称要拦的基础错误，silent 是 u8、u10 点名的静默通过形态，benign 是不应报的干净变体，usage 是入参误用（以 ABORT 为检出，给出 FAIL 记误判）；expect 为 assert 的是变换断言，只看断言成立与否。数字一律按 BSD sed 工具链统计，GNU sed 对照单列。基线数字记在 evals/README.md，本文件只是本次运行的结果。

## 0 数字

| 指标 | 数值 |
| :-- | --: |
| 干净运行数 | 4 次，全绿 |
| mutation 总数 | 116 |
| 应报 | 73 |
| 拦住 | 72 |
| 检出率 | 99% |
| 静默通过 | 1 |
| 不应报 | 42 |
| 误报 | 0 |

- 干净夹具：全部全绿（只跑了 SR-04）。共 4 次干净运行：每段按其输入分支各跑一次。
- 其余计数：变换断言（FP-07 生成器产物、SR01-M10 转换结果与内置断言）1 个，成立 1 个；入参误用 6 个，ABORT 拦住 6 个、静默通过 0 个、误判 0 个；夹具或脚本错误 0 个。
- 静默通过的 1 个 mutation 分布：SR-04 1 个。
- 误报的 0 个 mutation 分布：无。
- 静默通过最多的形态：参考号锚点 1 个。

逐脚本：

| 脚本 | 干净夹具 | mutation | 应报 | 拦住 | 检出率 | 静默通过 | 不应报 | 误报 | 变换断言成立 | 入参误用：ABORT / 静默 / 误判 |
| :-- | :-- | --: | --: | --: | --: | --: | --: | --: | --: | :-- |
| SR-04 | 全绿 | 116 | 73 | 72 | 99% | 1 | 42 | 0 | 1/1 | 6 / 0 / 0 |
| 合计 | 全绿 | 116 | 73 | 72 | 99% | 1 | 42 | 0 | 1/1 | 6 / 0 / 0 |

应报项按类别拆开（不含变换断言）：

| 脚本 | 基础错误 | 其中拦住 | 静默通过形态 | 其中仍拦住 |
| :-- | --: | --: | --: | --: |
| SR-04 | 53 | 52 | 14 | 14 |
| 合计 | 53 | 52 | 14 | 14 |

按形态标签（任务点名的 8 个形态排在前面）：

- 空回执：ABORT 拦住 3（SR04-M14、SR04-M16、SR04-M34）
- 判定格留空：ABORT 拦住 2（SR04-M15、SR04-M22）
- 摘录含竖线：ABORT 拦住 1（SR04-M17）
- 摘录未命中：拦住 5（SR04-M01、SR04-M10、SR04-M11、SR04-M12、SR04-M13）
- 数字改动：拦住 3（SR04-M02、SR04-M03、SR04-M21）
- URL 未登记：拦住 2（SR04-M04、SR04-M05）
- 参考条目增删：拦住 2（SR04-M06、SR04-M07）
- 判定为负面：拦住 1（SR04-M08）
- 局限未映射：拦住 1（SR04-M09）
- 多字节空格归一：符合预期 1（SR04-M26）
- 字数门：拦住 7、符合预期 6（SR04-M38、SR04-M39、SR04-M40、SR04-M41、SR04-M42、SR04-M43、SR04-M74、SR04-M117、SR04-M118、SR04-M119、SR04-M120、SR04-M124、SR04-M125）
- 入参留空或非法：ABORT 拦住 4（SR04-M44、SR04-M107、SR04-M108、SR04-M45）
- 覆盖对账：拦住 23、符合预期 16（SR04-M46、SR04-M47、SR04-M48、SR04-M49、SR04-M50、SR04-M51、SR04-M52、SR04-M53、SR04-M54、SR04-M55、SR04-M56、SR04-M57、SR04-M58、SR04-M75、SR04-M76、SR04-M77、SR04-M78、SR04-M79、SR04-M80、SR04-M81、SR04-M82、SR04-M83、SR04-M84、SR04-M93、SR04-M94、SR04-M95、SR04-M96、SR04-M109、SR04-M110、SR04-M111、SR04-M112、SR04-M113、SR04-M114、SR04-M115、SR04-M116、SR04-M121、SR04-M122、SR04-M123、SR04-M126）
- 参考号锚点：符合预期 4、拦住 2、放过 1（SR04-M89、SR04-M90、SR04-M91、SR04-M92、SR04-M68、SR04-M69、SR04-M87）
- 限定词裸无：拦住 6、符合预期 5（SR04-M59、SR04-M60、SR04-M61、SR04-M62、SR04-M63、SR04-M64、SR04-M65、SR04-M66、SR04-M85、SR04-M86、SR04-M67）
- 候选正则：符合预期 1（SR04-M70）
- 全角标点：符合预期 4（SR04-M71、SR04-M72、SR04-M73、SR04-M88）

## 1 逐脚本明细：静默通过与误报

「静默通过」指应报而未报：stdout 与干净夹具同形，痕迹只留在不被判定的位置。「误报」指不应报的干净变体被报了。

### 静默通过


**SR-04**（1 个）

- `SR04-M68` K4 出处定位并引了在用信源的参考号 [1]，而 S0 不在出处定位的锚点里：应报 REF UNANCHORED（未编号）。输出：WORDS: 草稿 997 / 上限 10000 / 余量 9003 ⏎ WORDS FIRST: 首稿 864 ⏎ MECH WORDS: 首稿 198 / 出口 210 ⏎ SECTION MISS: §0 开篇（## 1 之前） ⏎ SECTION MISS: §1 ## 1. 提示词越来越长，重复段落占了大头 ⏎ SECTION MISS: §2.1 ### 2.1 检索 ⏎ SECTION MISS: §2.3 ### 2.3 生成 ⏎ SECTION MISS: …

### 误报


无。

## 2 入参误用的下场

- `SR04-M32` 精读笔记路径不存在：ABORT 拦住。输出：ABORT: F 不存在：{WS}/doc/missing.md
- `SR04-M33` sources.md 缺失：ABORT 拦住。输出：ABORT: sources.md 缺失：{WS}/lab/sources.md
- `SR04-M44` 字数上限填 0：ABORT 拦住。输出：ABORT: WL 须为正整数或 -（不计字数），现为：0
- `SR04-M107` 字数上限来源 WLS 填 foo（不是 default 或 user）：ABORT 拦住。输出：ABORT: WLS 须为 default（未给定、按材料类型）或 user（用户给定），现为：foo
- `SR04-M108` 字数上限来源 WLS 留空：ABORT 拦住。输出：ABORT: WLS 须为 default（未给定、按材料类型）或 user（用户给定），现为：
- `SR04-M45` 增量开关 INC 填 2：ABORT 拦住。输出：ABORT: INC 须为 0（全量）或 1（增量）：2

## 3 GNU sed 对照（SR-04，nrm() 所在脚本）

SR-04 的 116 次运行在 GNU sed 下重跑（PATH 最前面放一个只含 sed → gsed 符号链接的目录，/opt/homebrew/bin/gsed (GNU sed) 4.10），verdict 与结论都和 BSD sed 相同的有 116 次。
- 干净输入 final：GNU sed 下 verdict=PASS，EXCERPT MISS 0 条。干净夹具的 K1 行就是探针：快照该句含 NBSP、em 空格与 `**` 残留，摘录用普通空格。
- 干净输入 draft：GNU sed 下 verdict=PASS，EXCERPT MISS 0 条。干净夹具的 K1 行就是探针：快照该句含 NBSP、em 空格与 `**` 残留，摘录用普通空格。
- `SR04-M26`（另加一句含 NBSP 与 em 空格的 K9 行）：GNU sed 下 verdict=PASS，EXCERPT MISS 0 条。
- 结论：本机 GNU sed 4.10 认识正则里的 `\xHH` 字节转义，nrm() 的 15 条折叠在两种 sed 下结果一致；u8 F-07 依据 GNU sed 4.7 源码推断的「折叠全部不生效」在本机不成立。

## 4 干净夹具逐次结果

- SR-04／final／bsd：verdict=PASS，提示性信号正常，rc=0。输出：WORDS: 草稿 997 / 上限 10000 / 余量 9003 ⏎ WORDS FIRST: 首稿 864 ⏎ MECH WORDS: 首稿 198 / 出口 210 ⏎ SECTION MISS: §0 开篇（## 1 之前） ⏎ SECTION MISS: §1 ## 1. 提示词越来越长，重复段落占了大头 ⏎ SECTION MISS: §2.1 ### 2.1 检索 ⏎ SECTION MISS: §2.3 ### 2.3 生成 ⏎ SECTION MISS: …
- SR-04／final／gsed：verdict=PASS，提示性信号正常，rc=0。输出：WORDS: 草稿 997 / 上限 10000 / 余量 9003 ⏎ WORDS FIRST: 首稿 864 ⏎ MECH WORDS: 首稿 198 / 出口 210 ⏎ SECTION MISS: §0 开篇（## 1 之前） ⏎ SECTION MISS: §1 ## 1. 提示词越来越长，重复段落占了大头 ⏎ SECTION MISS: §2.1 ### 2.1 检索 ⏎ SECTION MISS: §2.3 ### 2.3 生成 ⏎ SECTION MISS: …
- SR-04／draft／bsd：verdict=PASS，提示性信号正常，rc=0。输出：WORDS: 草稿 864 / 上限 10000 / 余量 9136 ⏎ WORDS FIRST: 首稿 864 ⏎ MECH WORDS: 首稿 198 / 出口 198 ⏎ SECTION MISS: §0 开篇（## 1 之前） ⏎ SECTION MISS: §1 ## 1. 提示词越来越长，重复段落占了大头 ⏎ SECTION MISS: §2.1 ### 2.1 检索 ⏎ SECTION MISS: §2.3 ### 2.3 生成 ⏎ SECTION MISS: …
- SR-04／draft／gsed：verdict=PASS，提示性信号正常，rc=0。输出：WORDS: 草稿 864 / 上限 10000 / 余量 9136 ⏎ WORDS FIRST: 首稿 864 ⏎ MECH WORDS: 首稿 198 / 出口 198 ⏎ SECTION MISS: §0 开篇（## 1 之前） ⏎ SECTION MISS: §1 ## 1. 提示词越来越长，重复段落占了大头 ⏎ SECTION MISS: §2.1 ### 2.1 检索 ⏎ SECTION MISS: §2.3 ### 2.3 生成 ⏎ SECTION MISS: …

## 5 方法与边界

- 抽取：按文件 + 所在小节标题 + 小节内代码围栏序号定位（定位键在 gate_regression.py 的 SPECS；逐段的定位键、原始与产出 sha256、占位符替换前后的原文行在 index.json）。run 只认与当前 references 一致的抽取产物和未被改动的夹具。
- 工具链：GNU bash, version 3.2.57(1)-release (arm64-apple-darwin26)；grep (BSD grep, GNU compatible) 2.6.0-FreeBSD；BSD sed /usr/bin/sed（无 --version；宿主侧绝对路径 /usr/bin/sed）；awk version 20200816（`/usr/bin/awk`）；对照用 /opt/homebrew/bin/gsed (GNU sed) 4.10。门禁脚本的 PATH 钉成 `/usr/bin:/bin`，GNU sed 对照钉成 `/private/var/folders/9_/1t5y2715501bn6plsq7fdk6c0000gn/T/arsenal-move/gates1/a/runs/_shim/sed:/usr/bin:/bin`，逐项解析结果在 results.json 的 meta.toolchain.resolved_under_pinned_path。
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
