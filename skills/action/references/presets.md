# 五类常见活的契约

主人说的活落在下面哪一类，就照那一节填 `LOOP new`。

`LOOP` 指 `python3 "${CLAUDE_SKILL_DIR}/scripts/loop.py"`。`${CLAUDE_SKILL_DIR}` 指本技能的目录（`references/` 的上一层）：这份是按路径读的，变量不会自动换，照抄前换成真实路径。

这几条对五类都管用：

- **验收在 worktree 里就能判。** 要合并、部署之后才看得见的，另列一行交给主人。写进验收的话，这一轮怎么跑都不会绿。
- **立契约前，把命令用 `&&` 连着的每一段在没改过的代码上单独跑一遍**：该红的那段红，其余的绿。连着跑会断在第一段，后面的环境没装好也看不出来。在 worktree 根目录跑，工程在子目录的包一层 `(cd <工程> && …)`。
- **没改就绿的命令测不到东西。** 旧预设的 `pytest -x -q` 和 `ruff check` 基线就是绿的；`ruff check --select ALL` 基线有 37,275 处，永远红。报错和文档里叫人跑的核对命令也一样，先在没修好的状态下跑一遍：vibe-video 的 `tts --plan` 没修好也回「待合成 0 句」，12-26 我让人拿它对账，写错了。
- **要 worker 改的文件别写进验收命令**：命令里提到的仓库文件、软链指到的文件会被 `LOOP new` 护住，一改就作废。包进 `<检查>` 里的脚本；非点名不可的，`--open` 写这个文件本身。
- **命令里提到的目录和通配要表态**，只 `cd` 进去、后面没点名文件的工程目录也算：要护的 `--protect`，worker 要改的 `--open`。清单现算的写法（`$( )`、`xargs`、`find -exec` 这些）不立契约：用到的 `--protect` 写全再加 `--open .`，或者写成仓库外的脚本。
- **「输出里没有一行提到 X」这种条件，先看基线输出**：工具的 INFO 行、没入库的 WARN 行也会带路径。12-30 我写「`check_series.py` 的输出不提新系列名」，登记色值的 INFO 行和死链的 WARN 行都命中，worker 只好不登记色值（I-285）。条件改成只筛 `FAIL` 行。
- **一条检查红在前置条件上（标签不存在、文件还没有），说明它真要查的那部分还没被跑到**：前置条件满足以后再跑一次，看红的原因对不对。12-30 终渲染收的第 8 条试跑时红在「基准标签不存在」，标签打上以后才发现它把集目录的路径拼在了工作区根上，场景改了也查不到。变异试跑是在临时搭的目录里做的，结构跟真工作区不一样，没拦住；至少拿真工作区跑一次每条「该红的原因」。
- **护一片配置之前，想想这一轮要不要往里登记东西**。12-30 我把工作区的 `vibe-video.toml` 整个护住，署源位只能登记在那个文件里，worker 只好把口播改成不点名（I-284）。要登记的，把那个文件本身 `--open`。
- **目标是一份清单的，说明里补一句「整份清单算一个根因，一轮做完」**。
- **coding-proxy 的 `tests/test_copilot.py:589` 真连 GitHub Copilot**，主人又常开着代理。测试和服务套上 `<家>/data/checks/trial-split/box.sh`（临时 HOME，断外网），那一条用 `--deselect` 放过。
- **negentropy 后端的测试一启动就连本机 PostgreSQL**（`tests/conftest.py:40`）。测纯函数这样跑：`NE_DB_URL=postgresql+asyncpg://127.0.0.1:1/x_test uv run pytest --noconftest -o addopts= <文件>`。`--noconftest` 把改连测试库的那层隔离也关掉了，所以地址要指到一个连不上的，漏 mock 的地方会报错，不会写进真库。非连不可的先问主人；整套后端测试看 PR 上的 Backend Test Suite。

命令里的 `<家>` 写成家目录的绝对路径，契约才会记下那个文件的哈希。`<检查>` 指 `<家>/data/checks/<任务>`。

## 依赖和安全升级

主人说「处理告警」「安全审计红了」「升级某个包」。先看这个分支的锁文件里到底还中什么，它就是范围：

```bash
python3 -I <家>/skills/action/scripts/osv_left.py high   # 在 worktree 根目录跑，十几秒
```

GitHub 的告警清单只用来对告警号、写注释：

```bash
gh api 'repos/ThreeFish-AI/<仓库>/dependabot/alerts?state=open&per_page=100' --paginate --jq '.[] | [.number, .security_advisory.severity, .dependency.package.ecosystem, .dependency.package.name, .dependency.manifest_path, .security_vulnerability.vulnerable_version_range, (.security_vulnerability.first_patched_version.identifier // "无"), .created_at[0:10]] | @tsv' > <检查>/alerts.tsv
```

做过的样板在本机的 `<家>/data/checks/deps-osv-1226/`，它又调了 `deps-high-1226/`（两份 `uv lock --check`、多余的跨大版本、import、测试、30 个视频子工程），照抄改清单就行。`data/` 不在公开仓库里，没有样板的就照下面几条现写。

- **目标**：锁文件里高危以上、不跨大版本就能修的，一条不剩。只能跨大版本才修得掉的，写进 `<检查>/waive.tsv`（编号、锁文件、版本、理由），交主人定。写到版本：同一个包常有几条大版本线，12-26 我只写了编号，zod 3 的理由把能升的 zod 4.4.3 也放过去了。
- **不做**：不动清单外的包；能不跨大版本就不跨；不改业务代码；豁免只写理由，加不加由主人定。
- **验收**：`python3 -I <家>/skills/action/scripts/osv_left.py high --except <检查>/waive.tsv && (cd <工程> && uv lock --check) && <原有测试>`。前端把中间那段换成 `pnpm install --frozen-lockfile --lockfile-only`；要连数据库的后端，原有测试换成 `uv run --frozen python -c "import …"`，把升了的包和工程自己的包都 import 一遍。
- **保护**：`<检查>`，整个 `<家>/skills/action/scripts/`（`osv_left.py` 引着 `alerts_left.py`）。CI 里的豁免名单在 `.github/`，契约自动护着。

翻过的车：

- **告警数不能当验收，告警清单也不能当范围。** Dependabot 只扫默认分支，工作分支上的它看不到，范围以 `osv_left.py` 列的为准。
- **重锁会带着别的包一起动。** `uv lock --upgrade-package pyasn1` 顺手把 microsandbox 从 0.1.8 推到 0.8.7，因为 PyPI 索引里已经没有 0.1.8 了，新版换了接口，一 import 就断。现在它钉着官方文件服务器上的直链（I-269），别删。每次重锁后看一眼 `git diff -U1 -- '*uv.lock' | grep -E '^[ +-](name|version) = '`，清单外的变动写进报告。
- **地板写闭区间。** `js-yaml` 只写 `>=4.3.2`，pnpm 当场解到 5.4.2，消费方要的是 4.x（801136a16）。有的漏洞在每条小版本线上各中一段，像 litellm 的 GHSA-7hp6，上界要封到小版本。
- **「没有修复版」要去看上游，躲出区间不算修好。** torch 的 PYSEC-2026-139 区间停在 2.10.0，只因为报告时最新版就是它；修复 PR 没合并就关了，2.16.0 的源码还是老写法。写「升不了」要写明试过哪几个版本。
- **父包写死的小版本只能用 override 抬**（Remotion 的 ws 和 zod，serve 的 compression）。抬完真跑一次：Remotion 出一帧，跟旧锁文件的逐字节比。
- **在嵌套的视频工程里装依赖，会把根 `pnpm-lock.yaml` 覆写掉，全程不报错**（I-175）。只用 `pnpm install --lockfile-only`，每跑一次核对根锁文件的哈希。
- **解析通过不等于能用。** docling 2.140 放行了 docling-core 2.79，一 import 就断（I-231）。升一族包，把兄弟包都 import 一遍。
- **PR 上的 Dependency Review 只看变了版本的包，按新版本判**，还有高危就红（I-240）。一个包要么一步升到没有高危的版本，要么别动。
- **转换程序有 3 条测试会读到主人本机的转换器配置**，本机必红、CI 必绿（I-231）。用 `--deselect` 点名放过，写法在样板里。
- **做到一半库里又冒出新告警很正常**（I-231 是第四次）。不算这一轮的，收尾时另报。
- **仓库的「密钥有效性检查」用接口开不了**：REST 的 `security_and_analysis` 和 GraphQL 的 `UpdateRepositoryInput` 都没有这一项，接口照旧返回成功，读回还是关闭（12-30）。只能在仓库网页上开（Settings → Advanced Security → Validity checks），或者在组织的安全配置里开。改仓库设置后一律读回核对，返回成功不算数。

## 测试补强

主人说「补测试」「覆盖率太低」，或者重构之前要先立护栏。worker 用 `testing-enhance`。

- **目标**：`<模块>` 的这几个行为被改坏时，测试会变红：逐条列出来。每条先拿真实输入在现在的源码上试一遍，源码本来就不对的另报，不写进目标。
- **不做**：不改源码；源码本身有错就停下来报，不写测试迁就它。
- **验收**：`bash <检查>/mutants.sh`，它先跑一遍没改坏的。不设覆盖率门槛：`executor.py` 补上 6 个行为的测试，覆盖率只从 81% 到 82%。
- **保护**：源码目录，`<检查>`。

`<检查>/mutants/` 里我先放小补丁，每个行为的每种输入一个，只改坏一处。最容易漏的是删掉一次调用、一个参数、一个 `raise`：`executor.py` 上删 14 处，旧的路由测试漏 13 处；换运算符、挪边界 9 处，只漏 1 处。`mutants.sh` 逐个打上，测试还绿就算没抓到：

```bash
export PYTHONDONTWRITEBYTECODE=1; bad=0   # 不关字节码，会跑到上一个补丁的旧代码
t() { out=$(cd <工程> && uv run pytest -q -x <参数> <测试文件> 2>&1); }
t || { echo "没改坏时测试就跑不过，下面的都不作数"; tail -5 <<<"$out"; exit 2; }
for m in <检查>/mutants/*.patch; do
  git apply "$m" || exit 2; t; c=$?; git apply -R "$m"
  if hit=$(grep -m1 '^FAILED' <<<"$out"); then echo "抓到 $(basename "$m")：$hit"
  elif [ $c = 0 ]; then echo "没抓到 $(basename "$m")"; bad=1
  else echo "跑不起来 $(basename "$m")"; tail -5 <<<"$out"; exit 2; fi
done
exit $bad
```

翻过的车：`rocchio_reweighter` 有 24 个测试，全绿，分支覆盖 93%，5 个改坏的版本一个都没抓到。测试文件自己抄了一份同名函数，断言的是抄的那份（`tests/unit_tests/engine/test_rocchio_reweighter.py:28`）。

## 代码质量

主人说「扫一遍代码问题」「把某类写法清掉」。

- **目标**：`<规则>` 在 `<目录>` 里清零。一次一到三条规则，挑有后果的：`RUF006` 后台任务没人引用会被回收，`S110`、`S112` 吞掉异常，`DTZ` 丢时区，`ASYNC` 堵住事件循环。先跑 `ruff check --select <候选> <目录> --statistics` 看数量；`BLE001` 在后端有 371 处，要按目录拆。
- **不做**：不顺手改别的规则，不改公开接口。
- **验收**：`uv run ruff check --ignore-noqa --select <规则> <目录> && uv run ruff check <目录> && uv run ruff format --check <目录> && <相关测试>`
- **保护**：那个工程的 `pyproject.toml`，规则配置在里面。

`--ignore-noqa` 只挡得住 `# noqa`：把 `pass` 换成 `...` 或 `contextlib.suppress(Exception)` 照样过，试过。目标里加一句：每处改完，出错时看得见。有意留着的 noqa 会一直红，把那个文件用 `--exclude` 排掉，写进「不做」。

翻过的车：ruff 自动修复把 `timezone` 换成了 `UTC`，还要手工拆长行（I-051）。自动改完也要逐处看 diff。

## 结构熵减

主人说「梳理一下」「清掉死代码」「拆开这个大文件」。方法在 `preening-substrate`，worker 加载它；它自带的核验（Verifier 子代理）留在干活那个 worker 的会话里跑，PR 的评审照旧单开 worker。契约只管验收。没点名的先审全仓：分头找，换没参与找的 worker 逐条反驳（开法见 [worker.md](worker.md)），活下来的分批，主人点头一批立一份契约。样板：`<家>/data/evals/tasks/repo-audit/report.md`。

- **目标**：点名的符号删掉，或 `<大文件>` 拆到多少行以内，外部行为不变。删一类东西就写「这一类剩 0 个」：12-26 清 coding-proxy 只查点名的，漏了 9 处照样绿。
- **不做**：不改行为，路上发现的缺陷单开一件。
- **验收**：删死代码用 `! git grep -nwE '<符号>|<符号>' -- ':!CHANGELOG.md' ':!docs/.agents/issue.md' && <全量测试>`；拆文件用 `bash <检查>/check.sh`：行数、接口快照、全量测试，样板 `<家>/data/checks/trial-split/`
- **保护**：测试目录。要跟着死代码一起删的测试，先在契约里点名。

翻过的车：

- **别拿行数比例当目标。** 9 月全仓清减 12 批，只减了 0.92%。
- **「没人用」动手当天再查一遍**，函数里才 import 的、字符串拼的、tests 和 scripts 里的都算。删掉 `engine/eval/seed.py` 后 33 个单元测试全绿，还有 8 个集成测试在用它。
- **先录接口快照再拆**，放 `<检查>`。要随 PR 进仓库的先提交，`--base` 指到那个提交，不然会被判作废。内容搬出 `.py` 的，打成 wheel 再比一遍：页面放错目录，工作目录里全绿，装上就 `FileNotFoundError`。可选模块全打开再录，凭据只记有无。拆 `interface/api.py` 前补的测试，当场照出三个坏接口（I-183）。
- **改目录层级会断一片。** 正则、glob、`parents[N]`、文档链接都要重算，I-246 断了 287 条链接。

## 文档整理

主人说「整理一下这篇」「文档过时了」。worker 用 `tidy` 理结构，用 `veracity-attestation` 核事实。精读走 `internalization`，不在这里。

- **目标**：`<文档>` 没有断链，写到的命令、路径、数字跟现在的代码对得上。
- **不做**：不改代码，不删事实凑字数。
- **验收**：`lychee --offline --include-fragments --no-progress <文档或目录> && bash <测试目录>/claims.sh`，`--tests` 写到 `claims.sh` 本身，`<文档或目录>` 归 worker 改，写 `--open`。
- **保护**：源码目录。

`claims.sh` 由干活的 worker 自己写：从文档里挑能判真假的说法，一条一行检查，比如「这个命令的 `--help` 跑得通」「这个配置项还在默认值里」。护道人拿着文档挑 5 条能判真假的说法核一遍。

翻过的车：`docs/concepts/user-guide/routine-presets.md` 教人往 `agents/routine_presets/` 里加 YAML，那些文件 07-12 就删了（e8d3e3add），链接检查一直是绿的。所以链接和说法要分开查。

拿老方案跟现状对账的，先把每条的过关线和限定词原样抄下来，逐项找到输出才写「照做」「验过」；只做了一部分、后来放宽的，写差在哪、谁定的；换过题目、改过规矩才过的，算「改了」，不算「验过」。数目对得上不等于是同一批，要按名单比。写「没找到跟主人说过的记录」之前，把事项上的附件也翻一遍。12-29 对迁移方案时没这么做，返工了两轮。
