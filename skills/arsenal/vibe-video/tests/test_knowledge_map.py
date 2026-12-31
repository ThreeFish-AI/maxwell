"""knowledge-map 反向完备性（整仓 preening 第二轮补的执法面）。

knowledge-map.md 自称「全仓文档的唯一索引」——既有执法只查出链可达，
没有「每篇文档都在索引里」的反向门：索引静默腐化（新增文档漏登记）
时无任何信号。本文件补反向门：受索引管辖面（根文档 / references /
docs/.agents / docs/research / evals）的每个 .md 必须以相对链接形态
出现在 knowledge-map.md 中。assets/** 是模板与产物（voices/README、
skeleton README.tmpl 等内容模板件），不属「知识文档」，刻意不在管辖面。
"""

from __future__ import annotations

import os
import subprocess
import sys

from paths import skill_root  # noqa: E402

KM_REL = os.path.join("docs", ".agents", "knowledge-map.md")
GOVERNED_PREFIXES = (
    "references/",
    "docs/.agents/",
    "docs/research/",
    "evals/",
)
GOVERNED_ROOTS = ("SKILL.md", "README.md", "CHANGELOG.md", "RSI.md")
#: 照目录找时跳过的：跑出来的和装进来的，不是 skill 的文档
SKIP_DIRS = {".git", ".temp", ".venv", ".pytest_cache", "node_modules"}


def _md_files() -> list[str]:
    """skill 根下的全部 .md（相对路径）：在 git 仓里问 git 要入库的，不在就照目录找
    （装在 Maxwell 家目录里、拷贝式安装的都没有 .git）。"""
    root = skill_root()
    out = subprocess.run(
        ["git", "ls-files", "-z", "*.md"], cwd=root, capture_output=True, text=True
    )
    names = [f for f in out.stdout.split("\0") if f] if out.returncode == 0 else []
    if not names:
        names = [
            p.relative_to(root).as_posix()
            for p in root.rglob("*.md")
            if SKIP_DIRS.isdisjoint(p.relative_to(root).parts)
        ]
    files = []
    for f in names:
        if f.startswith("assets/"):
            continue  # 模板/产物面，见模块 docstring
        if f.startswith(GOVERNED_PREFIXES) or f in GOVERNED_ROOTS:
            files.append(f)
    return sorted(files)


def test_every_governed_doc_is_indexed():
    """管辖面每个 .md 都能以相对链接形态在 knowledge-map.md 中找到。"""
    km = (skill_root() / KM_REL).read_text(encoding="utf-8")
    km_dir = (skill_root() / KM_REL).parent
    missing = []
    files = _md_files()
    assert KM_REL in files, f"没扫到 {KM_REL} 自己，扫描面是空的？"
    for f in files:
        if f == KM_REL:
            continue  # 索引不自链；其入口由 test_knowledge_map_self_indexed 执法
        rel = os.path.relpath(skill_root() / f, km_dir)
        if not any(f"({p}{rel}{s})" in km for p in ("", "./") for s in ("", "#")):
            missing.append(f"{f}（缺链接 ({rel}) 或 ({'./' + rel})）")
    assert not missing, (
        "knowledge-map 反向完备性失守——以下文档未入索引（新增文档须同批登记，"
        "「全量索引」的承诺才有执法面）：\n  " + "\n  ".join(missing)
    )


def test_md_files_without_git(tmp_path, monkeypatch):
    """没有 .git 时照目录找：管辖面一份不少，跑出来的和装进来的不混进来。"""
    governed = [KM_REL, "SKILL.md", "evals/README.md", "references/a.md"]
    noise = [".temp/x.md", "assets/t.md", "evals/node_modules/p/README.md", "notes.md"]
    for name in governed + noise:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x\n", encoding="utf-8")
    monkeypatch.setattr(sys.modules[__name__], "skill_root", lambda: tmp_path)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    assert _md_files() == sorted(governed)


def test_knowledge_map_self_indexed():
    """索引文件自身也可从管辖面链接抵达（README 文档地图 → knowledge-map）。"""
    km_path = skill_root() / KM_REL
    rel_from_readme = os.path.relpath(km_path, skill_root())
    readme = (skill_root() / "README.md").read_text(encoding="utf-8")
    assert f"({rel_from_readme})" in readme, (
        f"README 文档地图缺 knowledge-map 链接 ({rel_from_readme})——索引无入口即孤岛"
    )
