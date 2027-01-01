"""vibe-stock 里指向 AGENTS.md 的地方换成 CONTRIBUTING.md（版本记录和踩坑记录的旧内容不动）。用法：agents.py <vibe-stock 目录>"""
import pathlib, sys
root = pathlib.Path(sys.argv[1])
FILES = {"batch/README.md": 1, "docs/.agents/knowledge-map.md": 4, "evals/README.md": 1, "references/03-synthesis.md": 1, "references/06-batch-scan.md": 1,
         "references/07-monitor.md": 1, "references/09-outlook.md": 1, "references/10-add-on.md": 2, "references/11-tactical-swing.md": 2, "scripts/adjudicate.py": 1}
for f, n in FILES.items():
    p = root / f; t = p.read_text(encoding="utf-8"); got = t.count("AGENTS.md")
    assert got == n, f"{f}：原以为 {n} 处，实际 {got} 处"
    p.write_text(t.replace("AGENTS.md", "CONTRIBUTING.md"), encoding="utf-8")
print("改了", len(FILES), "份")
