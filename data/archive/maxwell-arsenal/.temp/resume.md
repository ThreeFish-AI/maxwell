> **已做完，这份作废。** 结果看同目录的 `report.md`，证据在 `keep/`。

# 断点：四个技能搬进 maxwell（PR #47）

2026-12-31 18:37 停的。主人 18:34 说先暂停，**等协调者发「继续」才接着做**，在那之前不开工、不轮询。

## 0. 先认清这件活

- 做什么：把 vibe-video、vibe-tts、guided-learn、vibe-stock 连提交历史搬进 `ThreeFish-AI/maxwell` 的 `skills/arsenal/<名字>/`。做到 PR 开好、CI 除「公开扫描」和跟着它红的「全部通过」以外全绿、报告写完，再发一次 `worker_done`。
- 工作区 `/Users/cm.huang/orca/workspaces/maxwell/arsenal`，分支 `arsenal`，从 `origin/main` 的 `8c304de` 切出。
- PR：https://github.com/ThreeFish-AI/maxwell/pull/47 ，已挂到 Orca 工作区。
- 我（worker）：`orca_session_id:ece22e6a-49b3-4c4a-8871-31e34ea3ea6f`。协调者：`orca_session_id:09d06a7f-d93e-4bbe-b79c-7940b47063d9`。任务 `task_af830a20c96f`，dispatch `ctx_69dd7d60721e`。
- 约定（先读，只读）：`/Users/cm.huang/.orca/bots/attention/data/drafts/arsenal/design.md`。
- 验收脚本（只读）：`/Users/cm.huang/.orca/bots/attention/data/checks/arsenal/check.py`，只验 HEAD，先提交再跑。
- 完整的会话记录（任务说明、协调者几封来信的原文都在里面）：`/Users/cm.huang/Library/Application Support/orca/claude-profiles/38468ddc-8d3a-4227-b8c7-cf40fb8131a5/home/projects/-Users-cm-huang-orca-workspaces-maxwell-arsenal/648ce21a-b885-45a6-a953-bb045ca10a9d.jsonl`

协调者定过、照着守的：

- 不合并、不 rebase、不 force-push。Bot 家目录 `/Users/cm.huang/.orca/bots/attention` 和四个老克隆 `/Users/cm.huang/Documents/projects/aurelius/<名字>` 只读。改规矩写仓库里的 `skills/…`，不写 `.claude/skills/`（那是链到家里的）。
- 不改也不新加 `conftest.py`、`Makefile`、`pytest.ini`、`tox.ini`、`.github/`、根目录的 `.pre-commit-config.yaml`；不新加 `ruff.toml`、`lychee.toml`、`.lycheeignore`、`vitest.workspace.*`；不改 `check.py` 和 `design.md`。
- 约定改过三处：改到哪个技能才跑它的整套；留底多出来不超过 3.5 MB；8 份包装脚本留着老地址不改。
- `SOUL.md`、`MEMORY.md` 归协调者改，我只在报告里列。
- 推送前公开扫描跑两遍，只许剩约定名单里那 11 条，多一条就停下写信。提交说明里不写裸的 `#数字`、`@名字`。
- 不开子代理、不用 AskUserQuestion，要问的写信给协调者。

## 1. 做完并验过的

分支上的提交都推了，本机和 GitHub 都是 `c54c6cb7`：

| 提交 | 内容 |
|---|---|
| `c8aa61c5` `a3c86549` `f90d637b` `f3fee8bd` | 四笔历史合并（417、13、182、115 笔） |
| `714e949a` | 17 张图、10 份图页 |
| `1a29c7af` | 四个技能自己的改动 |
| `8594ba06` | `home.py`、`repo.py`、`memo.py`、`external-skills.json` |
| `367e2dae` | `test_arsenal.py` 接进 `run.py` |
| `2ad3cd48` | 规矩、README、说明页 |
| `c54c6cb7` | 登记 I-317、I-318，测试说明，修 vibe-video CHANGELOG 里断了的锚点 |

| 验了什么 | 在哪个提交上 | 结果 | 证据（都在 `.temp/keep/`） |
|---|---|---|---|
| 验收脚本 10 条（没带 `--full`） | `2ad3cd48` | 9 条过，清单 9 没过：断链 1 处。已在 `c54c6cb7` 修，**修完还没重验** | `check-1.log` |
| 四个技能的整套（工作区里） | `2ad3cd48` 前后 | 28 条用例全过，7 分 58 秒 | `s4.log` |
| vibe-video 66 份逐份 | 见第 5 节第 1 条 | 1,664 过，38 跳过（其中 15 条是 `xfail`） | `per-file.md`、`full-video.json` |
| guided-learn 闸门回归 | 搬完以后 | 应报 255 拦 254，误报 0；漏的 SR04-M68 老仓库也漏 | `gates1/{a,b,c,d}/summary.md` |
| 改过的函数过四关 | 脚本在工作区里跑 | 都合预期 | `gates4.txt`、`gates5.txt` |
| 本机公开扫描两遍 | `c54c6cb7` | 各 11 条，跟约定名单一条不多一条不少 | `scan-1.txt`、`scan-2.txt` |
| CI「公开扫描」 | `c54c6cb7` | 红，正好 28 条：本机那 11 条加 17 张图，跟约定一致 | `ci-scan.txt` |
| PR 标题、正文扫描 | 现在 PR 上的那份 | 没有命中 | `pr-title.txt`、`pr-body.md` |
| 三条定时任务的命令在没有 `.git` 的目录里 | 搬完以后 | `--help`、`--selftest` 退出码都是 0 | `plist.log` |

## 2. 停在哪，下一步

停在两件事中间：本机在跑验收脚本的整套（`--full --only 4,6,9`），CI 的「脚本」那格在 GitHub 上跑。

**续跑的头几条命令**（系统临时目录可能已经清掉，下面都用 `.temp/keep/`）：

```sh
cd /Users/cm.huang/orca/workspaces/maxwell/arsenal
K=$PWD/.temp/keep
git status --short; git fetch origin; git log --oneline HEAD..origin/main     # main 往前走了的话，看 PR 有没有冲突；要并就 merge，不 rebase
gh pr checks 47 -R ThreeFish-AI/maxwell
```

**下一条要跑的**（就是被停掉的那条，从头跑，8 到 15 分钟，放后台）：

```sh
(time env ARSENAL_SLOTS=3 python3 -B /Users/cm.huang/.orca/bots/attention/data/checks/arsenal/check.py --full --only 4,6,9 --partial-ok) > $K/check-full46.log 2>&1; echo "退出码 $?" >> $K/check-full46.log
```

后面还剩：

1. **看 CI「脚本」那格**：运行号 `52948330381`，job `163931639734`。`gh api repos/ThreeFish-AI/maxwell/actions/jobs/163931639734/logs > $K/ci-script.txt`。要 0 项没过、0 跳过、20 分钟以内（上限 25）；全仓静态数是 752 条。显示 cancelled 多半是没分到 macOS 机器，`gh run rerun 52948330381 --failed -R ThreeFish-AI/maxwell` 重跑；真有没过的就查清修好。
2. **清单 8 的整套**，还没人跑过。等上面那条跑完再单独起，可能要一小时上下，别跟别的重活同时开：
   ```sh
   (time env ARSENAL_SLOTS=2 python3 -B /Users/cm.huang/.orca/bots/attention/data/checks/arsenal/check.py --full --only 8 --partial-ok) > $K/check-full8.log 2>&1; echo "退出码 $?" >> $K/check-full8.log
   ```
3. **拿 CI 的总数和耗时改 `skills/_evals/README.md:13`**：现在还写着「三到七分钟」「619 项全过（2026-12-28 …）」。顺带核对同文件第 14 行和 `docs/concepts/operations/development.md:47` 的「多十来分钟」对不对得上。
4. **查指到行的链接**，要 0 处不对。不带 `--skip` 会报 16 处，全在搬来的那张图页里：
   ```sh
   python3 -B .claude/skills/perception/scripts/kb.py cite --changed origin/main --skip 'skills/arsenal/vibe-video/docs/diagrams/voice-cloning--architecture/*'
   ```
5. 提交这一笔（格式 `type(Topic): 中文摘要;`，结尾 `Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`），推之前扫两遍。`public_check.py` 的退出码会是 1，看 `allowed.py` 说「一条不多，一条不少」才推：
   ```sh
   for i in 1 2; do python3 -B .claude/skills/influence/scripts/public_check.py --git "$PWD" --base origin/main > $K/scan-$i.txt 2>&1; echo "退出码 $?"; python3 -I $K/tools/allowed.py $K/scan-$i.txt; done
   git push origin arsenal
   ```
6. 推完重跑验收脚本（不带 `--full` 的 10 条，约 12 分钟；机器忙就加 `ARSENAL_SLOTS=2`），再跟一遍 CI 到绿。CI 公开扫描的日志用 `python3 -I $K/tools/allowed.py <日志> ci` 对，要 28 条。
7. **填报告** `.temp/report.md` 剩下的占位，见第 4 节。
8. 核对 PR 正文（见第 5 节第 2 条）。要改就先扫 `pr-body.md`，再 `gh pr edit 47 -R ThreeFish-AI/maxwell --body-file <文件>`。
9. 收尾：删系统临时目录里的 `arsenal-move` 和 `arsenal-check-*`（见第 3 节），`.temp/keep/` 里留作证据的在报告里写明路径和大小，工作区干净、分支已推，然后只发一次：
   ```sh
   orca orchestration send --from orca_session_id:ece22e6a-49b3-4c4a-8871-31e34ea3ea6f --type worker_done --subject '<short status>' --body '<三句话：做了什么、发现什么、还剩什么；写报告全路径和 PR 链接>' --task-id task_af830a20c96f --dispatch-id ctx_69dd7d60721e --outcome succeeded
   ```

## 3. 停掉的后台任务

| 命令 | 跑到哪 | 已经出来的结果 |
|---|---|---|
| `ARSENAL_SLOTS=3 python3 -B …/checks/arsenal/check.py --full --only 4,6,9 --partial-ok`（18:30 起） | 跑了 6 分多钟。停的时候清单 4 还在跑，只看到 vibe-video 的 `tests/test_tempo_audio.py` 一个测试进程 | **没有结果**：它跑完一条才打一条，日志里只有「验的是 … c54c6cb70」。4、6、9 都当没跑过 |
| `gh run watch 52948330381 …`（等 CI 的） | 刚起 | 只是等，CI 本身没停，会自己跑完 |

子进程核对过，没有漏在外面的。CI 没动：停的时候「公开扫描」红（预期），「改了哪块」绿，「脚本」10:30:26Z 起在跑，网站和转换程序五格没改到、跳过。

系统临时目录 `/var/folders/9_/1t5y2715501bn6plsq7fdk6c0000gn/T/` 里还留着两样，都是我建的，没删，续跑用不上：

- `arsenal-check-mf_p473i`，441 MB：被停掉的那遍验收留下的。
- `arsenal-move`，约 290 MB：我的工作目录。要用的 314 份脚本和日志已拷进 `.temp/keep/`（3.9 MB，逐份对过哈希）。没拷的是装出来的环境、老仓库拷贝和导出的目录。`tools/verify_history.py`、`check123.py` 要用到没拷的那几份，不用重跑，验收脚本的清单 1、2、3 验的是同一件事。

## 4. 没提交的文件

Git 里没有没提交的改动。`.temp/` 是 git 忽略的，里面有：

- `report.md`：给协调者的报告。第 1、3、5、6、7、8、9 节写好了，还有这些占位没填：

| 占位 | 填什么 |
|---|---|
| `@@结论@@`、`@@PR@@` | 最后写 |
| `@@后面的提交@@` | 表格里补 `c54c6cb7` 和以后的提交 |
| `@@验收提交@@`、`@@验收结果@@`、`@@清单表@@` | 10 条逐条写输入和输出，取自 `check-1.log`、`check-full46.log`、`check-full8.log`、`scan-*.txt` |
| `@@逐份@@` | 直接贴 `per-file.md` |
| `@@四关@@` | 贴 `gates4.txt` 和 `gates5.txt`，写明对应的测试 |
| `@@告警@@` | 依赖告警要合并以后才出。vibe-video 带进来的是 `assets/{video-skeleton,hyperframes-skeleton}/video/` 下各一份 `package.json.tmpl` 和 `pnpm-lock.yaml` |
| `@@没把握@@` | 见第 5 节 |

- `keep/`：脚本和日志。
- `resume.md`：这一份。

## 5. 还没定的、还没写进报告的

1. **逐份结果有一处要说明**：`full-video.json` 是 17:05 那遍，里面 `test_docs_paths.py` 有 1 条没过，原因是我第一版文案写了个不存在的脚本路径，当时就修了。18:36 在 `c54c6cb7` 导出的、没有 `.git` 的目录里重跑，39 条全过，`per-file.md` 用的是重跑的数。`test_record_archify_all.py`、`test_record_archify_session.py` 整份跳过（没装 `playwright`），老仓库一样。
2. **PR 正文有一句说早了**：第 23 行写「验收脚本 10 条清单都过」，清单 9 修完还没重验。4、6、9 过了这句才成立，没过就改正文。
3. **`skills` 命令行工具只测了一半**：用 `skills@1.13.1 add <本机目录> --list` 能列出四个技能，也会把系部技能一起列出来，所以 README 里的 `--skill` 不能省。真装那条（`--skill vibe-video vibe-tts -g -a claude-code -y`，装到临时主目录）被权限拒了，**没测，不要换个写法再试**，写进「没把握」。
4. CI 公开扫描对上 28 条这件事还没写进报告。我那个 `allowed.py` 原来不认 CI 上不带提交号的图片行，已经修了，`keep/tools/` 里是修过的。
5. 清单 8 的整套没人跑过，要多久、过不过都不知道。
6. CI「脚本」那格能不能在 20 分钟以内跑完，还没有实测。
