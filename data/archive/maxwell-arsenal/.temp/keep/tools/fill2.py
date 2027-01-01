"""填清单逐条那一节。用法：fill2.py <工作区>。验收日志要齐：check-final.log、check-full46.log。"""
import pathlib, re, sys
R = pathlib.Path(sys.argv[1]); K = R / ".temp/keep"; rp = R / ".temp/report.md"; t = rp.read_text(encoding="utf-8")
read = lambda n: (K / n).read_text(encoding="utf-8")
def sub(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a[:60]); t = t.replace(a, b)
def cut(text, n=420): return "\n".join(l[:n] + ("…" if len(l) > n else "") for l in text.strip().splitlines())
full, final = read("check-full46.log"), read("check-final.log")
assert "退出码 0" in final and "10 条，0 条没过" in final, "10 条那遍没全过"
assert "退出码 0" in full and re.search(r"(?m)^过 4 ", full) and re.search(r"(?m)^过 6 ", full), "整套那遍没全过"
sub("@@验收提交@@", "fbcb5faf")
sub("@@验收结果@@", "10 条全过，退出码 0，255 秒；清单 4、6 的整套（`--full`）也过，退出码 0，12 分钟。清单 8 的整套没跑，归协调者。")
sub("@@清单表@@", f"""| 清单 | 输入 | 输出 | 留在仓库里的测试 |
|---|---|---|---|
| 1 每份文件都在 | `check123.py` 在还没改内容的 `714e949a` 上逐份对；验收脚本在最后一笔上再对 | 老的 481 份，带来 468 份，哈希和权限全一样；没带的 13 份都是图和截图页。改过之后还有 421 份一字不差，改过 46 份，`AGENTS.md` 改名 1 份 | 一次性，不留 |
| 2 老提交都在 | `verify_history.py` 四个仓库逐笔对，不抽样；441 份文字文件逐份 `git log` | 417、13、182、115 笔的作者、提交人、日期、父提交、说明、整棵树全对上；2,813 笔次的作者、日期、标题 0 处不对；历史里 616 个路径，图、音视频、图页 0 个 | 一次性，不留 |
| 3 说明里没有裸的 `#数字`、`@名字` | 正则扫 `8c304de` 到最后一笔的 738 笔说明；早先还把说明交给 GitHub 的 markdown 接口渲染过 | 0 处；渲染出来只连到 19 处完整写着网址的 PR，没有一处连到 maxwell 自己的 Issue | 一次性，不留 |
| 4 没有 `.git` 的家里照旧能用 | 导出一份没有 `.git` 的家，换临时主目录，建四条链接，跑四个技能自己的测试 | 见第 3 节，0 条没过；vibe-video 找得到 vibe-tts | `test_arsenal.py`：`Arsenal` 四条、`VibeVideo` 24 条 |
| 5 自检逐条点名 | 链接没有、断了、指着老克隆、换成拷贝、`name` 不一样、几处 `skills` 目录有没有，42 种摆法 | 每种都点到名字和该指到哪，`doctor` 的退出码跟着变 | `test_scripts.py`：`test_清单5_…` 四条 |
| 6 留底和同步不带跑出来的东西 | 在四个技能里造出 `.venv`、`.temp`、`out/`、音频这些，跑 `snap`、`look`、`push`、`pull` | 留底从 0.46 MB 到 3.24 MB，多 2.78 MB，上限 3.5；468 份拉回来一字不差，拉完马上看要推 0 份 | `test_scripts.py`、`test_sync.py`、`test_arsenal.py` 各一条 `test_清单6_…` |
| 7 别的仓库的工作区不变 | 在一个别的仓库的工作区跑 `loop.py fence` | 还是六个系部技能，没有 `arsenal` | `test_scripts.py`：`test_清单7_…` |
| 8 改坏了会红、点得到名 | 弄坏一个技能的测试再跑 `run.py`；再跑一遍一个都没改到的 | 弄坏的退出码不是 0，点的就是那一个；没改到的多 16 秒（机器忙时 24 秒），打出没跑整套的是哪几个 | `test_arsenal.py`：`Wiring` 五条；`test_small_fixes.py`：`test_清单8_…` |
| 9 外部技能都数成 5 个，链接没断 | 数清单文件和各处说明，逐个点站内链接 | 都是 5 个；没有新断的。原来就断着的 2 处照旧 | `test_arsenal.py`：`test_清单9_…` |
| 10 照 README 装得上 | 照抄四份 README 的命令，在空目录里真装 | 四个都装得上，取下来 23.7、1.5、8.8、3.0 MB，整个仓库 531 MB | `test_arsenal.py`：`test_清单10_…` |

**CI**（`fbcb5faf`，运行 `52957563319`）：「脚本」过了，752 项、0 项没过、0 项跳过，测试 615 秒，整格 11 分 16 秒；前一笔 `c54c6cb7` 上是 488 秒、整格 9 分 9 秒。上限 25 分钟，你定的是 20 分钟以内。红的只有「公开扫描」和跟着它的「全部通过」，网站和转换程序没改到、跳过。

**验收脚本的输出**（`python3 -B …/data/checks/arsenal/check.py`，`ARSENAL_SLOTS=2`）：

```text
{cut(final)}
```

**清单 4、6 的整套**（`--full --only 4,6 --partial-ok`）：

```text
{cut(full)}
```

它数 1,694 条，第 3 节数 1,702 条，差的 8 条是：`skeleton`、`hf_skeleton` 跳过的 5 条，`record_archify_*` 整份跳过的 2 条，和这次给 `knowledge_map` 补的 1 条。它的基线没把这几条数进去。

**清单 1、2、3，我自己的脚本**：

```text
$ python3 -B verify_history.py <老克隆目录> <改写后的目录> <名字> <规则目录>
{cut(read('verify-history.txt'), 260)}

$ python3 -B check123.py <老克隆目录> <工作区> <规则目录> 714e949a
{cut(read('check123.txt'), 260)}
```

**公开扫描**，推送前两遍输出一样，退出码都是 1，跟约定写死的名单逐条对过，11 条，一条不多一条不少：

```text
$ python3 -B .claude/skills/influence/scripts/public_check.py --git "$PWD" --base origin/main
{cut(read('scan-2.txt'), 260)}
```

CI 上那格是 28 条：上面这 11 条，加 17 张图（放行名单不进仓库，CI 不认）。也逐条对过，一条不多一条不少。PR 的标题和正文另外扫过，没有命中。

**名字里带「清单 N」的测试**，除了清单 4 那 28 条，在本机逐条又跑了一遍：

```text
{chr(10).join(l for l in read('listed.log').splitlines() if 'test_清单' in l or '法器的命令' in l)}
```""")
rp.write_text(t, encoding="utf-8"); print("还剩：", re.findall(r"@@[^@\n]+@@", t))
