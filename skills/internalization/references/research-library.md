# 研究库的规矩

仓库 `ThreeFish-AI/maxwell`，基线 `main`，精读放在 `docs/research/<分组>/NNN-<名字>.md`，不再往 negentropy 里写。

**还没搬完**：下面的命令、`reading_check.py` 和 `kb.py` 眼下还按旧仓库写，随[迁移方案](../../../data/plan/replace-negentropy.md)一起改。改好之前要入库新的精读，先告诉主人。

**编号**：三位数，全库连着排，不按分组排。动笔前和推送前各查一次远端最大号，中间可能被别人占了：

```bash
git fetch origin && git ls-tree -r --name-only origin/feature/1.x.x docs/research | grep -oE '/[0-9]{3}-' | sort -u | tail -1
```

经验条目同理，查 `docs/.agents/issue.md` 里最大的 `I-NNN`。

**同一个提交里一起改**：先看最近一次入库动了哪些文件，照着来：

```bash
git log -1 --stat --format='%h %s' --grep='精读入库' origin/feature/1.x.x
```

2026-12 的几次都是这些：正文（YAML 头写 `title`、`description`、`sidebar_position`、`as-of`）；同目录的 `_category_.json`；`docs/research/readme.md` 对应分组的表；`docs/.agents/knowledge-map.md`；`CHANGELOG.md` 的 `[Unreleased]`。有新坑才加 `docs/.agents/issue.md`，索引表一行，详情一块。有图就把图源、成品和回执一起放进 `docs/diagrams/`，再到 `docs/assets/mermaid/README.md` 登记。

**验收**：在 negentropy 的 worktree 里跑 `python3 <我的家目录>/skills/internalization/scripts/reading_check.py --number <编号> --group <分组> --corpus <语料库里的名字>`。它除了查上面这些，还要至少一张图的回执和一份 `_lab.py` 原型脚本。

**图片和视频**：单个文件不超过 1,280 KiB，超了 pre-commit 会拦。图用 archify 画；论文原图注明出处和图号，并在它所在目录的 README 登记。

**对外可见**：仓库是公开的。推送前跑 `python3 skills/influence/scripts/public_check.py --git <worktree> --base origin/feature/1.x.x`。

**线上的 Wiki 不会自动更新**：合并只进仓库，发布见 influence 的 `references/wiki.md`。
