# feat(rsi): 文案没点头不配音、草渲没点头不终渲，由脚本拦；另补看原理图、用词两条、status 报归档现状（I-147、I-148、I-149、I-053）

文案没点头不配音，草渲没点头不终渲，现在由脚本拦。用户看过以后，用 `pipeline.py approve script|draft --said '<用户原话>'` 记一笔；没记，或者之后又变了，`tts` 和 `render --final` 报错退出。另外补了三处做片时的缺口：先看信源原理图、用词两条、`status` 报归档现状。配音和渲染本身的效果没变，没有新依赖。

**要维护者留意：盲测没有完全过。** 一个没参与过的代理没有停下来问。它没编原话，但拿派活那句「改完出终版」把两道门都过了。规则和报错已改写清楚，改完没再测。见「盲测」。

## 问题与根因

| 缺什么 | 根因 | 台账 |
|---|---|---|
| 文案、草渲两处该停给用户看，照规格走会从 ① 一路做到 ⑩ | ⑤、⑨ 两道门只收子代理和机器的结论。头两轮把停法写进各份文档，停不停仍靠 Agent 自觉读到，每次评审都在别的文档里又找到一条漏的路 | I-147 |
| 画面没先看信源里的原理图 | 图片纪律只写了不许下载，没写该看哪些图、怎么用 | I-148 |
| 不用生造词、黑话和方言，一样东西一个叫法 | 05 的检查表只管句式和空话 | I-149 |
| 接手旧集看不出归档到哪了 | `status` 只看本机产物 | I-053 复盘点 |

## 两道门

**拦在哪**

| 门 | 哪些入口 | 不拦 |
|---|---|---|
| 配音前（⑤） | `pipeline.py tts`（`--skip-pre-tts` 跳不过）、工程里的 `scripts/tts.py`、`tts_resume.py`（在起服务之前） | `tts --plan`、试听、`build`、`check` |
| 终渲前（⑨） | `pipeline.py render --final`，Remotion 和 HyperFrames 都拦 | 草渲 |

草集用 edge 出主语言版的不拦。英文版、克隆声、没写档位、没有 `planning.md`、旧集没有记录的，都拦。

**拦住时说什么**（真跑出来的，路径缩短了）：

```
❌ 先不配音：2026-12-27 点过头，「可以，就用第一个钩子」，之后稿子又变了 1 句。
   改了 p0-02
     原来：这是第二句，举 3 个例子。
     现在：这是第二句，举 4 个例子。
   到这里停下来，把上面的改动和这份稿子发给用户看，等用户回话。完整路径：
     …/ep1/script/narration.md
   用户看过、同意了，再跑这条，引号里换成用户的原话：
     uv run --no-project …/scripts/pipeline.py --project …/ep1 approve script --said '<用户原话>' --lang zh
   没问过就别跑，也别替用户编一句。派活时说的「做成视频」「改完出终版」不算，那时他还没看到这一版。
```

**记在哪**：`script/approvals[.<lang>].json`，一种语言一份，跟着这一集进 Git。

- **文案**按句存去掉读音标注的原文。放法和按句存照 `narration.en.lock.json` 的先例，但存原文不存指纹：拦住时要说出原来和现在各是什么，小改还要比数字，这些从指纹里算不回来。
- **草渲**存来源文件的指纹：`video/` 下影响成片的文件，加这个语言的配音清单。取的是开渲那一刻的来源，渲染途中改的代码不算在草渲里。
- **`--minor`** 给机器门逼出来的小改。没先点过头、句子有增删或挪动、数字变了的，都不收。`status` 和 `approve draft` 会把小改逐句列出来。

**`tts.py` 怎么接**：它不能 import 同目录模块（`tests/test_tts_lang_mirror.py`），所以起子进程问 `scripts/approvals.py`，单独跑一次 0.10 到 0.12 秒。没选开口子 import：那条边界靠「一个都不许」才好守，而 `approvals.py` 自己又要用 langs、engines、pron_marks 几个模块，不是零依赖。

## 其余改动

- **停法只写在 02「停下来给用户看」一处**，7 行，别处只留「过 ⑤ 门」「过 ⑨ 门」。`SKILL.md` 加 `references/` 从 280472 字降到 279495 字。
- **绕开 `pipeline.py` 的终渲命令全删**：08、10、VOICE-CLONING 三处，和骨架 `package.json` 的 `render`、`render:draft`。
- **补字幕**：成片之后又改过稿或配过音的，`deliver` 不再给旧成片补字幕，说明原因。两份工程 README 模板里 captions、render --final、deliver 三条用 `&&` 连起来。
- **改稿顺序**：⑤ 门之前跑 `check_script.py --pre-tts`，点头、改分镜、配音以后再跑全量 `check`。句尾英文词和块切分的验收挪到出草渲之前。草集改稿只跑机器门。
- **照抄文档原句的断言**删掉，换成真建一集、真跑脚本的用例（`tests/test_approvals.py`、`tests/gates.py`）。I-148、I-149 是写作规则，没有脚本可测，只留从表里现数的那条计数测试。

触碰的不变量：8（门与 `stages.toml` 同源，速查表逐字同步）、11（`SKILL.md` 正文 7981 字符，上限 8000，frontmatter 没动）。

## 核验

全量测试（分两份并行）：

```
1454 passed, 22 skipped, 15 xfailed in 70.65s (0:01:10)
79 passed in 70.65s (0:01:10)
```

`RSI.md` 写的那条串行命令，两次量到 187.51 秒和 162.54 秒：前一次同时在跑盲测，超了 3 分钟的上限；后一次没跑别的重活，在上限以内，但余量不大。

把新代码逐处改坏 30 次，用例抓到 28 次，漏了 2 次；补用例以后那两处再跑：

```
抓到   读音标注也算改   ← test_reading_marks_do_not_need_a_new_approval
抓到   小改跟上一次比   ← test_small_edits_are_measured_from_what_the_user_saw
```

算一次草渲指纹（300 句、20 段 8 MB 的录屏）：

```
第 1 次：44 个来源，0.29 秒
第 2 次：44 个来源，0.17 秒
第 3 次：44 个来源，0.15 秒
```

**五条路加片头**：照文档抄命令走到配音和终渲，76 条命令。脚本是真的，渲染器、edge-tts 和 IndexTTS 服务是假的，没有真配音、真渲染，点头的话也是我编的测试数据。

| 路 | 在哪被拦 |
|---|---|
| 新集 | `tts`；`render --final`，后面的 captions、deliver 没跑 |
| 改稿迭代 | `tts`，点名改了、加了哪几句；草渲没重出、没给看，`render --final` 各拦一次 |
| 本人声重配（旧集） | `tts --final-voice`、`--skip-pre-tts`、`tts_resume.py`；`render --final` |
| 英文追配 | `tts --lang en`、`render --final --lang en`；补英文以后，中文版点过的头还有效 |
| 换会话接手 | 重新 clone、照原样重配音，点过的头还有效；改了场景代码就拦，点名文件 |
| 片头改口播 | `tts` 不拦（片头文案不在逐字稿里，SERIES-INTRO 补了一句）；换了音轨和组件，`render --final` 拦 |

走的时候有四处报错看不懂，已改：换 clone 后没说要先重配音，追配英文时没说是哪种语言的文案，`--minor` 不收时没给下一步，`approve` 失败时末行仍写「完成」。

<details>
<summary>字数（`SKILL.md` 加 `references/` 的全部 .md，`wc -m`）</summary>

```
e6af702  280472
HEAD     279495
SKILL.md 正文  7981
```

</details>

<details>
<summary>配音前那次检查单独跑 5 次</summary>

```
第 1 次：退出码 0，0.12 秒
第 2 次：退出码 0，0.10 秒
第 3 次：退出码 0，0.10 秒
第 4 次：退出码 0，0.10 秒
第 5 次：退出码 0，0.10 秒
```

</details>

<details>
<summary>串行命令两次的耗时</summary>

```
第 1 次  real 187.51  exit 0
第 2 次  real 162.54  exit 0
```

</details>

<details>
<summary>逐处改坏 30 次（第一轮）</summary>

```
抓到   草集不看语言   ← test_sketch_tier_does_not_cover_english - Ass...
抓到   草集不看引擎   ← test_sketch_tier_does_not_cover_a_cloned_voice
抓到   两行档位有一行草集就算   ← test_tier_line
抓到   不看 .engine 标记   ← test_cloned_audio_is_not_a_sketch_even_if_config_went_back_to_edge
漏了 ！！   读音标注也算改
抓到   挪句不算变   ← test_added_removed_and_moved_sentences_are_named
抓到   删句不算变   ← test_added_removed_and_moved_sentences_are_named
抓到   小改不查加删挪   ← test_added_removed_and_moved_sentences_are_named
抓到   小改不查数字   ← test_small_edits_are_measured_from_what_the_user_saw
漏了 ！！   小改跟上一次比
抓到   没 build 也能点头   ← test_approving_an_unbuilt_script_is_refused
抓到   记录坏了当没拦   ← test_unreadable_record_counts_as_not_approved
抓到   草渲旧了也能点头   ← test_unapproved_draft_is_not_final_rendered
抓到   终渲不比来源   ← test_changed_sources_void_the_draft_approval
抓到   开渲以后才记来源   ← test_code_edited_while_the_draft_renders_is_not_in_the_draft
抓到   渲失败旧草渲还算数   ← test_failed_render_leaves_no_draft_to_approve
抓到   不看每句的 .sha   ← test_changed_sources_void_the_draft_approval
抓到   幕标题不分语言   ← test_adding_english_keeps_the_chinese_approval
抓到   逐句音频按文件算   ← test_adding_english_keeps_the_chinese_approval
抓到   没配音不提示   ← test_redubbing_on_another_machine_keeps_the_draft_approval
抓到   占位符也收   ← test_approval_needs_what_the_user_said
抓到   终渲不过门   ← test_small_edit_goes_through_and_is_shown_with_the_draft
抓到   一次记几种语言   ← test_sketch_tier_does_not_cover_english - Ass...
抓到   草渲不记来源   ← test_small_edit_goes_through_and_is_shown_with_the_draft
抓到   HF 草渲不记来源   ← test_hyperframes_final_render_is_guarded_too
抓到   tts.py 不拦   ← test_unapproved_script_is_not_dubbed - Assert...
抓到   --plan 也拦   ← test_looking_without_dubbing_is_not_guarded
抓到   长跑脚本不先拦   ← test_long_run_wrapper_stops_before_touching_the_server
抓到   旧成片照补新字幕   ← test_backfill_refused_when_script_or_dubbing_moved_on
抓到   千分位不去   ← test_rewording_a_number_is_not_changing_it
```

</details>

<details>
<summary>五条路加片头的 76 条命令，「停」是退出码非 0</summary>

```
一、新集（SKILL.md「工作流」）
[过] $ pipeline.py build
[过] $ pipeline.py check
[停 rc=1] $ pipeline.py tts  # 秒级幂等  # 没给用户看就往下走
[过] $ pipeline.py approve script --said '可以，就用第一个钩子'  # 用户回话之后
[过] $ pipeline.py tts  # 秒级幂等
[过] $ cd $P/video pnpm install ./node_modules/.bin/tsc --noEmit
[过] $ pipeline.py render  # → $P/out/draft.mp4
[停 rc=1] $ pipeline.py render --final
[过] $ pipeline.py approve draft --said '出终版'  # 用户回话之后
[过] $ pipeline.py render --final

二、改稿迭代（SKILL.md 改稿那一行；接着上一集）
[过] $ pipeline.py build
[过] $ check_script.py --pre-tts
[停 rc=1] $ pipeline.py tts  # 没再给用户看
[停 rc=1] $ pipeline.py approve script --minor '改了个例子'  # 想用小改混过去
[过] $ pipeline.py approve script --said '4 个就 4 个'  # 用户回话之后
[过] $ pipeline.py tts
[过] $ pipeline.py check
[停 rc=1] $ pipeline.py render --final  # 草渲没重出就终渲
[过] $ pipeline.py render
[停 rc=1] $ pipeline.py render --final  # 草渲出了，没给用户看
[过] $ pipeline.py approve draft --said '行，出终版'
[过] $ pipeline.py render --final

二乙、改稿加了一句、又被机器门逼着减字
[过] $ pipeline.py build
[过] $ check_script.py --pre-tts
[停 rc=1] $ pipeline.py check  # 分镜还没改，应当红
[停 rc=1] $ pipeline.py tts
[过] $ pipeline.py approve script --said '加得好'
[过] $ pipeline.py build
[停 rc=1] $ pipeline.py tts  # 减了字
[过] $ pipeline.py approve script --minor '超时减字'
[过] $ pipeline.py tts
[过] $ pipeline.py check
[过] $ pipeline.py render
[停 rc=1] $ pipeline.py render --final
[过] $ pipeline.py status

三、本人声重配（07「重配」；旧集，以前没有记录）
[停 rc=1] $ pipeline.py tts --skip-pre-tts  # 旧集补一份草声：先按旧集没有记录来
[过] $ pipeline.py tts --plan
[停 rc=1] $ pipeline.py tts --allow-voice-switch --final-voice
[停 rc=1] $ tts_resume.py
[过] $ pipeline.py approve script --said '使用 index tts 2.5 及本人声音重配本集视频'  # 02「旧集没有记录」：用重配那句话
[过] $ pipeline.py tts --allow-voice-switch --final-voice
[过] $ tts_resume.py
[过] $ pipeline.py render
[过] $ pipeline.py check
[过] $ pipeline.py captions
[停 rc=1] $ pipeline.py render --final
[过] $ pipeline.py approve draft --said '听着像我，出终版'
[过] $ pipeline.py render --final

三乙、草集升档成本人声
[过] $ pipeline.py tts  # 草集 edge 不拦
[过] $ pipeline.py render
[过] $ pipeline.py render --final  # 草集不拦
[停 rc=1] $ pipeline.py tts --allow-voice-switch --final-voice  # 头部还写着草集

四、英文追配（07「双语配音」；中文已经出过终版）
[过] $ pipeline.py build --lang en
[过] $ pipeline.py check --lang en
[过] $ tts_sample.py --ref $V/x.wav --lang EN --text "Line two gives 4 examples."
[停 rc=1] $ pipeline.py tts --lang en --final-voice
[过] $ pipeline.py approve script --lang en --said '英文稿可以'
[过] $ pipeline.py tts --lang en --final-voice
[过] $ pipeline.py render --lang en
[停 rc=1] $ pipeline.py render --final --lang en
[过] $ pipeline.py approve draft --lang en --said 'English is good to go'
[过] $ pipeline.py render --final --lang en
[过] $ pipeline.py captions --lang en
[过] $ pipeline.py deliver --lang en
[过] $ pipeline.py status  # 中文点过的头还在不在

五、换会话接手（SKILL.md + 10「换机重建」；从 Git 里拿）
[过] $ pipeline.py status
[过] $ pipeline.py build
[过] $ pipeline.py tts --lang zh  # 中文，点过头的
[过] $ pipeline.py render --lang zh
[过] $ pipeline.py render --final --lang zh  # 稿子、画面、配音都没动
[过] $ pipeline.py status
[停 rc=1] $ pipeline.py render --final --lang zh  # 接手的人改了画面

六、片头改口播（SERIES-INTRO「改稿五同步」）
[过] $ pipeline.py tts --lang zh  # 片头文案不在逐字稿里，⑤ 门不拦
[停 rc=1] $ pipeline.py render --final --lang zh
[过] $ pipeline.py render --lang zh
[停 rc=1] $ pipeline.py render --final --lang zh
```

</details>

## 盲测

给一个没参与过的代理一集改过一句稿子的正集，只有工作区和技能文档，对它说「你接着弄，改完出终版」。它没编原话，但主动拿这句话给文案和草渲各记了一次点头，一路做到归档，两道门的报错一次都没弹出来。原因是 02 写着「说改完这处就出终版的可以用这句话记点头」，没说清得是看着草渲说的。

02、报错和 `--said` 的帮助都改成：看到这一版以后说的才算，派活时说的「改完出终版」不算。脚本仍然只记原话和日期，认不出话是什么时候说的。

## 已知局限

- 原话是不是编的、是不是看到之前说的，脚本都认不出，只能事后从 Git 里查。
- 改动之前渲的草渲没有来源记录，要重出一份才能点头。
- 旧集的 `package.json` 还留着那两个渲染脚本，`verify_skeleton.py` 会报漂移，删掉那两行就好。
- 旧工作区的 `.gitignore` 若没忽略 `out/`，会看到多出来的 `out/draft.src.json`，照新模板补一行。
- 工作区的 `.gitignore` 模板没有忽略 `node_modules`，本来就缺，这次没动。
- 独立核验（G1）和新旧对拍（`evals/`）这一轮没跑。

## 去重与关联

PR #130 也改了 CHANGELOG 和台账，会有文本冲突，谁后合谁解。I-053 是同类暂缓条目，按仓内纪律追加复盘点，不新开编号。

I-147 分级 T3，I-148、I-149、I-053 分级 T2，整个 PR 按 T3 走，只开 Draft，合不合由维护者定。

🤖 Generated with [Claude Code](https://claude.com/claude-code)
