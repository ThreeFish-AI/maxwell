import json, pathlib
T = "skills/_evals/test_arsenal.py"
E = [
 (T, 'LEAN = r"tests/test_(tts_\\w+|vibe_tts_delegation)\\.py"', 'LEAN = r"tests/test_(tts_[^/]*|vibe_tts_delegation)\\.py"'),
 (T, '    for f in (f for f in every if f.suffix == ".md"):\n        for m in LINK.finditer(CODE.sub("", f.read_text())):\n',
     '    for f in (f for f in every if f.suffix == ".md"):\n        try: text = f.read_text()\n        except UnicodeDecodeError: bad.append(f"{rel(f)} 不是 UTF-8，读不了"); continue\n        for m in LINK.finditer(CODE.sub("", text)):\n'),
 (T, '        try: compile(f.read_text(), str(f), "exec")\n', '        try: compile(f.read_bytes(), str(f), "exec")\n'),
 (T, 't = f"{AT}/vibe-tts"; self.small({f"{t}/SKILL.md": "---\\nname: bie-de', 't = f"{AT}/vibe-tts"; d = self.small({f"{t}/SKILL.md": "---\\nname: bie-de'),
 (T, '        got = quick("vibe-tts"); self.assertEqual(sorted(got[:-1]), sorted(["SKILL.md 里的 name 跟目录名不一样",', '        [(d / t / f).write_bytes("# 中文".encode("gbk")) for f in ("g.md", "scripts/g.py")]  # 点得出是哪一份，不是抛个异常就完\n        got = quick("vibe-tts"); self.assertEqual(sorted(got[:-1]), sorted(["g.md 不是 UTF-8，读不了", "scripts/g.py:1 语法错", "SKILL.md 里的 name 跟目录名不一样",'),
]
pathlib.Path(__file__).with_name("code3.json").write_text(json.dumps(E, ensure_ascii=False, indent=1))
