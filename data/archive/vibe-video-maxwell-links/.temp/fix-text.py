import pathlib

def sub(f, old, new):
    p = pathlib.Path(f)
    s = p.read_text(encoding="utf-8")
    assert s.count(old) == 1, (f, old[:40], s.count(old))
    p.write_text(s.replace(old, new), encoding="utf-8")

sub("references/01-source-extraction.md",
    "TOML 顶层写 `seriesId` / `repo` / `rawBase` / `siteBase` / `license`；每个钉一条 `[[pin]]`（`ref`、`readmeFile`、可选 `codeFile`、覆盖的集号 `episodes`），每章一条 `[[chapter]]`（目录名 `id`、台账名前缀 `slug`、归属集 `episode`、站点路径 `sitePaths`，没有站点页的章用 `note` 写明原因）。",
    "TOML 顶层的 `rawBase` / `siteBase` 必填，`license`（写进台账的取证说明）、`seriesId`、`repo` 可选；每个钉一条 `[[pin]]`（必填 `ref`、`readmeFile`、覆盖的集号 `episodes`；可选 `codeFile`，写了才派生代码条目），每章一条 `[[chapter]]`（必填目录名 `id`、台账名前缀 `slug`、归属集 `episode`；可选站点路径 `sitePaths`，以及记归属或讲法上特殊处理的 `note`；结构测试要求没写 `sitePaths` 的章带 `note`）。")
sub("CHANGELOG.md", "[#1226](https://github.com/ThreeFish-AI/maxwell/blob/main/docs/.agents/issue.md#I-246)",
    "[#1226（台账 I-246）](https://github.com/ThreeFish-AI/maxwell/blob/main/docs/.agents/issue.md#I-246)")
sub("references/08-remotion-implementation.md", "全系列绝迹；需要时从其重制前 git 历史取回）", "全系列绝迹）")
