# README 重写的验收脚本：交付报告

用法（在被验仓库里跑）：`python3 -B <家目录>/data/checks/readme/check.py [编号 …]`，`--facts` 只打印事实和值。脚本在 [check.py](check.py)，只看已提交的 HEAD，基线取 HEAD 跟 `origin/main` 的合并基点，家目录从 `__file__` 往上三层算。全过退出 0，有没过的退出 1，脚本自己出错退出 2。立契约时被验仓库里的 `data/checks/readme/claims.json` 也该进 `--protect`。

| 被测 | 结果 |
|---|---|
| `origin/main`（`f26406f` 的干净克隆） | 第 4、5、7、8 条红，退出 1（附一） |
| 临时克隆拼的最小 README 加 `claims.json` | 八条全过，退出 0（附二） |
| 同一份换排版（表格列换序、一句加粗、多一个有出处的数字） | 八条全过，退出 0 |
| 逐条弄坏 33 处（第 1 到 8 条各 4、3、3、8、4、5、3、3 处） | 33 处全红，一处一行在 [mutate.log](mutate.log) |
| 现有 README 塞一份空的 `claims.json` | 第 4 条点出 20 个没出处的数字 |

基线四条红都是真有，不是脚本误判。第 4 条红在 `claims.json` 还没有；第 5 条红在现有 README 只写了「巡检」、没写全名「任务巡检：收尾与推进」，也没有线上 Wiki 的网址；第 7 条红在 HEAD 就是基线；第 8 条红在 `public_check.py --git` 碰到没有要推的提交时退出 1，脚本照实转红，worker 提交后就不红。第 1、2、3、6 条在基线上是绿的。耗时在本机基线克隆上量：第 1 到 7 条 3.8 秒，第 8 条另算 2.3 秒，`--facts` 0.2 秒。脚本 300 行，正好压在上限。

## 每条判法

1. **链接和锚点**：README 里 `](…)`、引用式链接、`src`、`href`、`srcset` 指到的相对路径，在 HEAD 的树里要有（文件或目录）。带 `#` 的到目标 `.md` 的 Markdown 标题里找，规则是转小写、去标点、空格换 `-`、重名加 `-1`。别的 `.md`（跳过任务点名的五个目录）链回 `README.md#…` 的，反过来查 README 有没有这个标题。外链只数个数，打在这行末尾，不算没过。
2. **被引用的两处**：照 `skills/_evals/test_scripts.py:954` 同样的切法（`## 收录的原文` 之后到下一个换行加 `## ` 之前）数四条命令，各至少一次；`## 搬到你的 Bot 上` 这行标题原样在。
3. **技能表**：`skills/*/SKILL.md` 的目录名和 README 链到的 `skills/<名字>/SKILL.md` 两个集合互相减，少了的、多了的分开列。
4. **数字有出处**：`claims.json` 每条正则在正文里至少命中一次，命中的 `v` 组要跟 fact 的值或 `fixed` 逐字相等。正文里每段数字要落在某条 claim 或 `uncited` 命中的整段里，紧挨字母、下划线、小数点前缀的不算（`v3.4.0`、`p2`），行首有序列表的序号不算。`uncited` 每条放行了几个数字跟在这行末尾。`corpus.summary_only` 和 `corpus.no_source` 的目录名都要在 README 原文里出现。
5. **在跑的写了**：去掉围栏代码块后的文本里，11 个字符串逐个找，缺哪个点哪个。网址留着不去，不然第 5 条要找的 Wiki 网址先被删了。
6. **写法**：`## ` 4 到 7 个；正文没有 U+2014；段落行紧跟段落行、列表项紧跟缩进续行都红，行尾两个空格、反斜杠、`<br>` 算硬换行不红；表格每行列数等于表头；没有 `TODO`、`TBD`、待补、占位；汉字数加英文单词数不超过 6000。
7. **只动该动的**：基线到 HEAD 的改动清单里，三份白名单文件之外，只许 `docs/`、`skills/`、`memory/`、`SOUL.md`、`MEMORY.md` 下每个改动行（新旧都算）都含 `README` 的文件。只动权限或改名的没有内容行，也列出来让人看。
8. **能公开**：`MAXWELL_HOME` 指到家目录，跑 `public_check.py --git . --base origin/main`，退出 0 才过，没过原样带它输出的最后 30 行。它退出码不是 0 或 1 时算脚本出错，退 2。

## 第 8 条在真词表下

基线克隆上跑第 8 条那条命令：`没有要推的提交，没扫`，退出 1。另外用真词表按路径扫了现有这份 `README.md`：`扫了 2 份，没有命中`，退出 0。真词表确实在起作用，由变异 8a、8b、8c 证明：三种拼接出来的假密钥（Anthropic、AWS、GitHub token 的形状）都在 `README.md:34` 被点名，只报位置、类型和字数。所以这一轮没有真命中，没有位置要交给你。

## 没把握的

- **`videos.episodes` 数的是哪一层**：`data/videos/README.md` 只说 `source/` 是「每集的取证、策划、逐字稿」，没写哪一层是一集。我看 `data/videos/source/README.md` 写着「每集一个 `<series>/<slug>/`」，定了 `source/episodes/<系列>/<集>/` 两层，数出 30。外层 README 同一张表里写的是「90 个视频」，那是成品数，30 是带工程的集数，README 里引哪个要先定。认层规则写死在 `videos()`：`source/README.md` 提到 `episodes/` 就数两层，否则外层 README 同时有 `source/` 和「每集」就数一层，再不然写「算不出」。
- **`wiki.pages` 含非内容页**：取的是 `data/wiki/last-push.json` 里 `pages` 的键数 231，里面有 `404`、`_not-found`。要去掉的话事实要改。
- **`check.py` 自己进仓库会红**：第 7 条的白名单照任务原文只有 `README.md`、`claims.json`、`docs/.agents/issue.md`，`data/checks/readme/` 下只认 `claims.json`。主会话如果把它跟 README 重写放同一个提交，要么分开提交，要么把白名单加上这个路径。
- **按步骤号引用 README 的句子会指错**：`skills/_evals/README.md:9` 写「第 7 步」，`docs/concepts/user-guide/admin.md:37` 写「第 6、7 步」，`docs/concepts/operations/maintenance.md:63` 写「第 1 步」，`docs/concepts/operations/development.md:15` 和 `docs/concepts/subsystems/035-the-knowledge-base.md:32` 写「第 3 步」，一共五处。重写后步骤号一变这五处全错。第 1 条只查锚点在不在，不查步骤号；这五行都含 `README`，第 7 条放行改它们。
- **数字口径的两头**：带连字符的日期拆成三段各查一次，`2026-12-29` 是 2026、12、29。为了不让 `12MB`、`1.2x` 被回溯截成 `1`，前后多挡了数字和「点加数字」，代价是英文句点后紧跟数字的写法会漏数，中文标点不受影响。
- **`claims.json` 不在时第 4 条不做普查**：只记一条红就停。底数我另量过：现有 README 有 20 个数字没出处，分别是 2026、12、80、30、10、26、143、24、19、24、200、40、27、3.15、3.14、3.15、3.9、24、198.18、2.6，照着写 claims 就行。
- **引用块会被当成折行**：第 6 条把 `>` 开头的行当段落，连续两行引用会红。基线没有引用块，没触发；重写要用，得一行写完，或者先改脚本。列表项里缩进的代码围栏（基线第 7 步那块 `json`）不算续行，基线过了。
- **`fact` 和 `fixed` 同时写时按 `fact` 算**，`fixed` 被忽略，不报错。
- **claims 的正则写得太宽也能一次放行很多数字**：比如 `(?P<v>\d+).*` 能盖住一整行。脚本只给 `uncited` 计数，claims 的宽度靠人看 pattern。
- **锚点是近似实现**：跟 [faculty-names 的脚本](../faculty-names/check.py) 同一套，emoji 和全角符号没逐个对过 GitHub 的真实输出。基线上 `#搬到你的-bot-上` 对得上。
- **没在重写后的 README 上跑过**，那个 worker 还没交。

## 附一：`f26406f` 上的原样输出

```text
1 链接和锚点：过；外链 11 个，没查
2 被引用的两处：过
3 技能表：过
4 数字有出处：没过：data/checks/readme/claims.json 不在 HEAD 里，该先写好：每个数字要有出处
5 在跑的写了：没过：正文里没有「任务巡检：收尾与推进」，该写上；正文里没有以 https://threefish-ai.github.io/negentropy/ 开头的线上 Wiki 网址，该链上
6 写法：过
7 只动该动的：没过：基线到 HEAD 没有改动，该改了 README 再验
8 能公开：没过：public_check.py 扫出命中，最后 30 行：
没有要推的提交，没扫
```

`--facts` 的原样输出：

```text
corpus.count 26
corpus.fulltext 24
corpus.with_source 19
corpus.no_source attention-is-all-you-need-zh、dynamic-workflows-claude-code、effective-harnesses-long-running-agents、harness-design-long-running-apps、running-an-ai-native-engineering-org
corpus.summary_only agentic-design-patterns、langchao-zhidian-4e
corpus.summary_only.count 2
corpus.mb 143
skills.count 6
docs.pages 23
wiki.pages 231
videos.episodes 30
```

## 附二：拼好那份上的原样输出

换过排版的那份输出跟这一份逐字相同。

```text
1 链接和锚点：过；外链 1 个，没查
2 被引用的两处：过
3 技能表：过
4 数字有出处：过；uncited「第 \d+ 步」放行 1 个数字
5 在跑的写了：过
6 写法：过
7 只动该动的：过
8 能公开：过
```
