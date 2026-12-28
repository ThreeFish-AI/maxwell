# 研究库的规矩

仓库 `ThreeFish-AI/maxwell`，基线 `main`，精读放在 `docs/research/<分组>/NNN-<名字>.md`，不再往 negentropy 里写。

命令里的 `${CLAUDE_SKILL_DIR}` 指本技能的目录（`references/` 的上一层）：这份是按路径读的，变量不会自动换，照抄前换成真实路径。

**编号**：三位数，全库连着排，不按分组排。动笔前和推送前各查一次远端最大号，中间可能被别人占了：

```bash
git fetch origin && git ls-tree -r --name-only origin/main docs/research | grep -oE '/[0-9]{3}-' | sort -u | tail -1
```

经验条目同理，查 `docs/.agents/issue.md` 里最大的 `I-NNN`。

**同一个提交里一起改**：

- 正文，YAML 头写 `title`、`description`、`sidebar_position`、`as-of`；开新分组时带上 `_category_.json`
- `docs/research/readme.md` 对应分组的表
- `docs/.agents/knowledge-map.md` 的「研究文献」
- 原型脚本放同一分组的 `assets/`，名字以 `_lab.py` 结尾
- 有图：文本源 `docs/assets/mermaid/<分类>/<slug>.mmd`，图源 `docs/diagrams/<slug>/<slug>.json`，成品和回执在 `docs/assets/architecture/<分类>/`，做法照 [doc-media-assets.md](../../../docs/.agents/doc-media-assets.md) 第 5 节，再到 `docs/assets/mermaid/README.md` 登记
- 有新坑：`docs/.agents/issue.md`，索引表一行，详情一块

**验收**：在 maxwell 的工作区里跑 `python3 <我的家目录>/skills/internalization/scripts/reading_check.py --number <编号> --group <分组> --corpus <语料库里的名字>`。它除了查上面这些，还要至少一张图的回执和一份 `_lab.py` 原型脚本。

**图片和视频**：单个文件不超过 1,280 KiB，音频、视频、动图不进库，验收脚本查这两条。图用 archify 画；论文原图放 `docs/assets/source-figures/<分组>/`，注明出处和图号，在 [`docs/assets/source-figures/README.md`](../../../docs/assets/source-figures/README.md) 的「清单」里登记。

**对外可见**：仓库是公开的。推送前跑 `python3 "${CLAUDE_SKILL_DIR}/../influence/scripts/public_check.py" --git <worktree> --base origin/main`。

**线上的 Wiki 不会自动更新**：合并只进仓库，发布见 influence 的 `references/wiki.md`。
