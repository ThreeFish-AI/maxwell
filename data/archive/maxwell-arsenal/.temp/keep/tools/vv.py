import json, sys
M = "https://github.com/ThreeFish-AI/maxwell"; T = f"{M}/tree/main/skills/arsenal"; B = f"{M}/blob/main/skills/arsenal"
E = []
def e(f, old, new): E.append([f, old, new])

# ---- SKILL.md
e("SKILL.md", '  version: "0.1.0"', '  version: "0.1.1"')
e("SKILL.md", "- **RSI 纪律**：本 Skill 自身缺陷与改进走 [RSI.md](RSI.md) 回路（登记 ledger → 另起子代理 → G0–G4 门禁 → PR 回流）；制作中 `$T` 机制文件只读（例外仅 ledger 与建模手册候选区两处仅追加），禁顺手改。\n",
  "- **RSI 纪律**：制作中 `$T` 机制文件只读（例外仅 ledger 与建模手册候选区两处仅追加），禁顺手改；回路见文末。\n")
e("SKILL.md", "- **Stage ⑦ 配音**住 [vibe-tts](https://github.com/ThreeFish-AI/vibe-tts)（缺位大声退出）；单段文本转 mp3 直接 `/vibe-tts`。\n",
  "- **Stage ⑦ 配音**住 vibe-tts（缺位大声退出，装法见 [README](README.md)）；单段文本转 mp3 直接 `/vibe-tts`。\n")
e("SKILL.md", "## 自改进回路（RSI）\n\n制片中发现**本 Skill 自身**缺陷或改进项走 RSI：登记 [ledger](docs/.agents/issue.md)，另起子代理调研并核验；视频内容问题走既有 QA 回路。G0–G4 门禁全过后发 PR 并回报链接。内容侧例外：认可/否决的动效建模方法追加进有界的 [建模手册](references/MODELING-PLAYBOOK.md) 候选区。",
  "## 自改进回路（RSI）\n\n**本 Skill 自身**的缺陷或改进走 [RSI.md](RSI.md)：登记 [ledger](docs/.agents/issue.md)，另起子代理调研并核验，G0–G4 全过后向 ThreeFish-AI/maxwell 发 PR 并回报链接；视频内容问题走既有 QA 回路。内容侧例外：认可/否决的动效建模方法追加进有界的 [建模手册](references/MODELING-PLAYBOOK.md) 候选区。\n\n"
  "## 在 Maxwell 派的 worker 里跑\n\n只管 Maxwell 派出来的 worker（任务说明开头写着「你是 Maxwell 的…」）；用户自己敲 `/vibe-video` 不看这节。⑤ ⑨ 两道门到门口就停，要问的写进报告，主会话问过用户再接着做；本 Skill 的毛病、ledger 条目、候选行也写进报告，不写 `$T`；网页用隔离的 Playwright；推送前先扫。")

# ---- README.md
e("README.md", "全程不打开任何剪辑软件。\n",
  f"全程不打开任何剪辑软件。\n\n源码在 [ThreeFish-AI/maxwell]({T}/vibe-video) 的 `skills/arsenal/vibe-video/`。文档里说的「本仓」「仓库根」都指这个目录，脚本和测试也在这个目录里跑。\n")
e("README.md", "| [ThreeFish-AI/vibe-tts](https://github.com/ThreeFish-AI/vibe-tts) | 配音机制原语（TTS SSOT）：`scripts/tts.py` import 时即定位，缺位即退出并打印安装命令（edge 草声也依赖）。安装：`git clone https://github.com/ThreeFish-AI/vibe-tts ~/projects/vibe-tts && ln -sfn ~/projects/vibe-tts ~/.claude/skills/vibe-tts`，或设 `VIBE_TTS_HOME=<clone 根>`；完整定位顺序见",
  f"| [vibe-tts]({T}/vibe-tts) | 配音机制原语（TTS SSOT）：`scripts/tts.py` import 时即定位，缺位即退出并打印安装命令（edge 草声也依赖）。下面的安装命令把它一起装上；放在别处的设 `VIBE_TTS_HOME=<vibe-tts 目录>`，完整定位顺序见")
e("README.md", """```bash
git clone https://github.com/ThreeFish-AI/vibe-video ~/projects/vibe-video
ln -s ~/projects/vibe-video ~/.claude/skills/vibe-video
```
""", """整个 maxwell 有 500 MB 以上，下面只取 vibe-video 和它要用的 vibe-tts 两个目录，整段照抄：

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/ThreeFish-AI/maxwell.git ~/projects/maxwell
git -C ~/projects/maxwell sparse-checkout set skills/arsenal/vibe-video skills/arsenal/vibe-tts
mkdir -p ~/.claude/skills
ln -sfn ~/projects/maxwell/skills/arsenal/vibe-video ~/.claude/skills/vibe-video
ln -sfn ~/projects/maxwell/skills/arsenal/vibe-tts ~/.claude/skills/vibe-tts
```

照这个办法装过 `skills/arsenal/` 下别的技能的，跳过第一条，第二条的 `set` 换成 `add`。
""")
e("README.md", "vibe-tts 的多宿主挂载同理：同一 clone 再链 `~/.agents/skills/vibe-tts`，或设 `VIBE_TTS_HOME` 指向 clone 根。\n",
  "vibe-tts 的多宿主挂载同理：同一目录再链到 `~/.agents/skills/vibe-tts`，或设 `VIBE_TTS_HOME` 指向它。\n")
e("README.md", "npx skills add ThreeFish-AI/vibe-video   # 交互选择宿主；--copy 可选固化副本\n",
  "npx skills add ThreeFish-AI/maxwell --skill vibe-video vibe-tts   # 交互选择宿主；--copy 可选固化副本\n")
e("README.md", "- **多宿主共享**：把同一 clone 再链到 `~/.agents/skills/vibe-video`，或设 `VIBE_VIDEO_HOME=<clone 根>` 指到任意安装位置",
  "- **多宿主共享**：把同一目录再链到 `~/.agents/skills/vibe-video`，或设 `VIBE_VIDEO_HOME=<vibe-video 目录>` 指到任意安装位置")
e("README.md", "- CLI 冒烟：`uv run --no-project <clone 根>/scripts/scaffold.py --help` 可正常打印；",
  "- CLI 冒烟：`uv run --no-project ~/.claude/skills/vibe-video/scripts/scaffold.py --help` 可正常打印；")
e("README.md", "- 更新：clone 目录内 `git pull`（软链自动生效），或 `npx skills update`。\n",
  "- 更新：`git -C ~/projects/maxwell pull`（软链自动生效），或 `npx skills update`。\n")
e("README.md", "同一作者的配套技能：[guided-learn](https://github.com/ThreeFish-AI/guided-learn)", f"同一作者的配套技能：[guided-learn]({T}/guided-learn)")
e("README.md", "[vibe-tts](https://github.com/ThreeFish-AI/vibe-tts)（单段文本配音与 IndexTTS 服务起停；Stage ⑦ 的配音机制原语 SSOT，安装见「前置依赖」）。",
  f"[vibe-tts]({T}/vibe-tts)（单段文本配音与 IndexTTS 服务起停；Stage ⑦ 的配音机制原语 SSOT，安装见「安装」）。")
e("README.md", "反馈欢迎在仓库开 Issue，或按", f"反馈欢迎在 [ThreeFish-AI/maxwell]({M}/issues) 开 Issue，或按")

# ---- RSI.md
e("RSI.md", "（`$T` 非 git 仓时不落本地，登记改走第八节 GitHub Issue 草稿路径）", "（`$T` 非 git 仓时不落本地，登记改走第八节 GitHub Issue 草稿路径；Maxwell 家目录里的那一份例外，照常登记，见第八节）")
e("RSI.md", "- 子代理只在隔离 clone 上工作（统一协议 §4；本仓实操 `<项目根>/.temp/rsi/<repo-key>/repo/<slug>`，不占用户当前检出）；",
  f"- 子代理只在隔离 clone 上工作（统一协议 §4；本仓实操 `<项目根>/.temp/rsi/<repo-key>/repo/<slug>`，不占用户当前检出），克隆的是 [ThreeFish-AI/maxwell]({M})，改动只落在 `skills/arsenal/vibe-video/`；")
e("RSI.md", "仓内机器执法命令（统一适配档案 `machine_checks` 引用同一份；", "仓内机器执法命令，在 `skills/arsenal/vibe-video/` 里跑（统一适配档案 `machine_checks` 引用同一份；")
e("RSI.md", "- 分支 `ThreeFish-AI/rsi-<NNN>-<topic>`；base = `main`（本仓惯例，无长期 feature 基线分支）；RSI 编号入 PR 标题。\n",
  f"- 去处：[ThreeFish-AI/maxwell]({M}) 的 PR，改动只落在 `skills/arsenal/vibe-video/`；统一仓库的适配档案写着别处时以这条为准。\n"
  "- 分支 `ThreeFish-AI/rsi-<NNN>-<topic>`；base = `main`（本仓惯例，无长期 feature 基线分支）；RSI 编号入 PR 标题。\n"
  "- 推送前在 maxwell 的根目录跑 `python3 skills/influence/scripts/public_check.py --git . --base origin/main`，PR 检查跑的是同一份；有命中先改掉再推。\n")
e("RSI.md", "拷贝式安装（无 `.git`）时**大声退出**（对齐仓内哨兵文化），绝不直接改无版本控制的副本——出路：GitHub 开 Issue（附 ledger 条目草稿），或 clone 正式仓迁移条目后走标准回路；",
  f"拷贝式安装（无 `.git`）时**大声退出**（对齐仓内哨兵文化），绝不直接改无版本控制的副本——出路：在 [ThreeFish-AI/maxwell]({M}/issues) 开 Issue（附 ledger 条目草稿），或 clone 它迁移条目后走标准回路；")
e("RSI.md", "\n## 九、不变量保护清单（统一 G3 勾验面）\n",
  "\nMaxwell 的家目录也没有 `.git`，但不算拷贝式安装：那里的改动由 Maxwell 的同步脚本推上 GitHub。`$T` 的真实路径是 `<家目录>/skills/arsenal/vibe-video`、`<家目录>` 下有 `SOUL.md` 的就是它。ledger 照第二节写在原处；修复照样在隔离 clone 里做、走 PR。\n"
  "\n## 九、不变量保护清单（统一 G3 勾验面）\n")
e("RSI.md", "16. TTS 机制 SSOT 在 [vibe-tts 仓](https://github.com/ThreeFish-AI/vibe-tts)：", f"16. TTS 机制 SSOT 在 [vibe-tts]({T}/vibe-tts)：")
e("RSI.md", "否则 pull 被本地改动拦住，或同一 VOTE 在下一批重复计入。\n",
  "否则 pull 被本地改动拦住，或同一 VOTE 在下一批重复计入。Maxwell 家目录里的 `$T` 没有 git：候选行赶在下次同步之前交给策展子代理（带着候选行推上去，`test_modeling_playbook` 会红），撤已交出的行改成手工删。\n")

# ---- references、scripts、模板
e("references/PIPELINE.md", "# skill 根（机制的家 = 本仓；env VIBE_VIDEO_HOME 或任意 clone + 软链皆可）", "# skill 根（机制的家 = 本仓；env VIBE_VIDEO_HOME 或任意位置 + 软链皆可）")
e("references/PIPELINE.md", "服务脚本本身住 [vibe-tts](https://github.com/ThreeFish-AI/vibe-tts)，", f"服务脚本本身住 [vibe-tts]({T}/vibe-tts)，")
e("references/PIPELINE.md", "| vibe-tts 仓的 `vibe_tts_server.py`（[vibe-tts 仓](https://github.com/ThreeFish-AI/vibe-tts)） |", f"| vibe-tts 仓的 `vibe_tts_server.py`（[vibe-tts 仓]({T}/vibe-tts)） |")
e("references/VOICE-CLONING.md", "服务脚本住 [vibe-tts 仓](https://github.com/ThreeFish-AI/vibe-tts)（TTS 机制 SSOT）", f"服务脚本住 [vibe-tts 仓]({T}/vibe-tts)（TTS 机制 SSOT）")
e("references/07-tts-voice.md", "都在 [vibe-tts 仓](https://github.com/ThreeFish-AI/vibe-tts)，", f"都在 [vibe-tts 仓]({T}/vibe-tts)，")
e("references/10-final-render.md", "1. **装 skill**：clone 本仓并软链或设 `VIBE_VIDEO_HOME`（见 [PIPELINE.md §路径变量约定](./PIPELINE.md)）——",
  "1. **装 skill**：照 [README 的安装](../README.md#三安装)取下来并软链，或设 `VIBE_VIDEO_HOME`（见 [PIPELINE.md §路径变量约定](./PIPELINE.md)）——")
e("scripts/tts.py", '''        + "\\n安装：git clone https://github.com/ThreeFish-AI/vibe-tts ~/projects/vibe-tts"
        " && ln -sfn ~/projects/vibe-tts ~/.claude/skills/vibe-tts（或设 VIBE_TTS_HOME）"
''', f'''        + "\\n安装：照 vibe-tts 的 README「安装」一节装上，或设 VIBE_TTS_HOME 指向它的目录：\\n"
        "  {B}/vibe-tts/README.md"
''')
e("assets/workspace/README.md.tmpl", "[vibe-video](https://github.com/ThreeFish-AI/vibe-video)", f"[vibe-video]({T}/vibe-video)")
for eng in ("video", "hyperframes"):
    e(f"assets/{eng}-skeleton/README.md.tmpl", "https://github.com/ThreeFish-AI/vibe-video/blob/main/references/PIPELINE.md", f"{B}/vibe-video/references/PIPELINE.md")
    e(f"assets/{eng}-skeleton/README.md.tmpl", f"https://github.com/ThreeFish-AI/vibe-video/blob/main/assets/{eng}-skeleton/skeleton.toml", f"{B}/vibe-video/assets/{eng}-skeleton/skeleton.toml")
json.dump(E, sys.stdout, ensure_ascii=False)
