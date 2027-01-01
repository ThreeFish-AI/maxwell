#!/usr/bin/env python3
"""给 check.py 自己做体检的样子：在系统临时目录里搭一份最小的「做对了」，再各弄坏一处。只用标准库，不碰真的工作区。

  fixture.py build <目录> <maxwell 仓库> <提交号>   从已经合好历史和图的那一笔接着改：清单 4 到 10 要的那几处各写一个最小的
  fixture.py spoil <目录> <哪一处>                 在搭好的上面弄坏一处，提交。先回到搭好的那一笔
"""
import json, os, pathlib, re, subprocess, sys

NAMES = ("vibe-video", "vibe-tts", "guided-learn", "vibe-stock"); AT = "skills/arsenal"
WHO = {f"GIT_{a}_{b}": v for a in ("AUTHOR", "COMMITTER") for b, v in (("NAME", "o"), ("EMAIL", "o@x.y"))}


def git(at, *args, feed=None):
    return subprocess.run(["git", "-C", str(at), *args], check=True, capture_output=True, text=True, input=feed, env={**os.environ, **WHO}).stdout.strip()


def edit(f, *pairs):
    t = f.read_text()
    for a, b in pairs:
        if a not in t: raise SystemExit(f"{f} 里没有 {a[:60]!r}")
        t = t.replace(a, b)
    f.write_text(t)


ARSENAL = '''
def arsenal():
    """自己维护的四个技能：名单从 skills/arsenal/ 现数，每个都要在真实主目录里有链接指回来。"""
    def name(f):
        m = re.search(r"(?m)^name:\\s*(.+?)\\s*$", f.read_text(errors="replace").split("\\n---", 1)[0]); return m[1] if m else ""
    user, bad = real_home(), []; found = sorted((HOME / "skills/arsenal").glob("*/SKILL.md"))
    for f in found:
        right = f.parent
        if name(f) != right.name: bad.append(f"{right.name} 的 SKILL.md 里 name 是 {name(f)}，跟目录名不一样")
        for place in (".claude/skills", ".agents/skills", ".gemini/skills", ".gemini/config/skills"):
            if place != ".claude/skills" and not (user / place).is_dir(): continue
            link = user / place / right.name; to = pathlib.Path(os.path.realpath(link))
            if not link.is_symlink(): bad.append(f"{right.name} 在 ~/{place} {'是真目录，不是链接' if link.exists() else '没有链接'}，该指到 {right}")
            elif to != pathlib.Path(os.path.realpath(right)): bad.append(f"{right.name} 在 ~/{place} {'指到了' if link.exists() else '链接断了，指着'} {to}，该指到 {right}")
    return not bad, f"法器 {len(found)} 个都链着" if not bad else f"法器 {len(bad)} 处要看：" + "；".join(bad)


'''

TEST = '''"""四个技能自己的测试接进来（清单 8）：改到哪个跑哪个的整套，没改到的只看读得到、起得来。python3 -I test_arsenal.py"""
import concurrent.futures as cf, pathlib, subprocess, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]; ARSENAL = ROOT / "skills/arsenal"
NAMES = sorted(f.parent.name for f in ARSENAL.glob("*/SKILL.md"))


def touched():
    git = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)
    base = git("merge-base", "HEAD", "origin/main"); diff = git("diff", "--name-only", base.stdout.strip()) if not base.returncode else base
    return set(NAMES) if diff.returncode else {p.split("/")[2] for p in diff.stdout.splitlines() if p.startswith("skills/arsenal/")}


def run(at, *cmd): return subprocess.run(cmd, cwd=at, capture_output=True, text=True)


def uv(*cmd, deps=()): return ["uv", "run", "--no-project", *(x for d in deps for x in ("--with", d)), *cmd]


def whole(name):
    at = ARSENAL / name
    if name == "guided-learn": return [[sys.executable, "-I", "evals/scripts/lint_skill.py", "--repo", "."]]
    if name == "vibe-stock": return [uv(f"scripts/{s}.py", "--selftest") for s in ("adjudicate", "diagnose", "postmortem", "lens", "addon", "outlook", "agent_postmortem")]
    deps = ("pytest", "numpy", "pillow", "mutagen", "soundfile") if name == "vibe-video" else ("pytest", "numpy", "mutagen", "soundfile", "fastapi", "httpx", "pydantic", "uvicorn")
    return [uv("python", "-m", "pytest", *(str(f.relative_to(at)) for f in part), "-p", "no:cacheprovider", deps=deps) for part in [sorted(at.glob("tests/**/test_*.py"))[i::4] for i in range(4)] if part]


class Arsenal(unittest.TestCase):
    def test_四个技能自己的测试(self):
        yes = touched(); skipped = [n for n in NAMES if n not in yes]
        print(f"法器跑了整套：{'、'.join(sorted(yes & set(NAMES))) or '没有'}；没跑整套：{'、'.join(skipped) or '没有'}", file=sys.stderr)
        jobs = [(n, c) for n in sorted(yes & set(NAMES)) for c in whole(n)]
        with cf.ThreadPoolExecutor(4) as ex: got = list(ex.map(lambda j: (j[0], run(ARSENAL / j[0], *j[1])), jobs))
        bad = [f"{n} 没过：{(r.stdout + r.stderr)[-300:]}" for n, r in got if r.returncode]
        for n in skipped: self.assertTrue((ARSENAL / n / "SKILL.md").read_text())
        if bad: self.fail("\\n".join(bad))


if __name__ == "__main__": unittest.main()
'''


def recipe(*names):
    return "```bash\n" + f'''git clone --depth 1 --filter=blob:none --sparse https://github.com/ThreeFish-AI/maxwell.git ~/maxwell
git -C ~/maxwell sparse-checkout set {' '.join(f'{AT}/{n}' for n in names)}
mkdir -p ~/.claude/skills
''' + "".join(f"ln -sfn ~/maxwell/{AT}/{n} ~/.claude/skills/{n}\n" for n in names) + "```\n"


def build(at, repo, rev):
    at = pathlib.Path(at)
    if not at.exists():
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", "--no-tags", repo, str(at)], check=True)
        git(at, "sparse-checkout", "set", "--no-cone", "/*", "!/corpus/", "!/apps/", "!/data/")
    git(at, "checkout", "-q", "-f", "--detach", rev)
    A = at / AT
    # 技能里面
    git(at, "mv", f"{AT}/vibe-stock/AGENTS.md", f"{AT}/vibe-stock/references/COLLAB.md")
    for f in ("docs/.agents/knowledge-map.md", "references/11-tactical-swing.md"): p = A / "vibe-stock" / f; p.write_text(p.read_text().replace("../../AGENTS.md", "../../references/COLLAB.md").replace("(../AGENTS.md)", "(COLLAB.md)"))
    p = A / "vibe-stock/references/COLLAB.md"; p.write_text(re.sub(r"\]\((?!http)([^)]+)\)", r"](../\1)", p.read_text()))
    edit(A / "vibe-video/tests/test_knowledge_map.py", ('''        ["git", "ls-files", "*.md"], capture_output=True, text=True, check=True''', '''        ["find", ".", "-name", "*.md", "-not", "-path", "*/.*cache/*"], cwd=skill_root(), capture_output=True, text=True, check=True'''), ("for f in out.stdout.splitlines():", "for f in (x[2:] for x in out.stdout.splitlines()):"))
    for n in NAMES: p = A / n / "README.md"; p.write_text(p.read_text() + "\n## 从 maxwell 只装这一个\n\n" + recipe(*([n, "vibe-tts"] if n == "vibe-video" else [n])))
    # maxwell 这边
    p = at / "skills/action/references/external-skills.json"; d = json.loads(p.read_text()); d["skills"] = [x for x in d["skills"] if x["name"] not in NAMES]
    for x in d["skills"]: x["use"] = x["use"].replace("九个外部技能", "五个外部技能")
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
    edit(at / "skills/internalization/scripts/home.py", ('CLONE_REL = ("Documents"', ARSENAL.lstrip("\n") + 'CLONE_REL = ("Documents"'), ("backup, external, clone]", "backup, external, arsenal, clone]"),
         ('SKIP = re.compile(r"(^|/)(__pycache__|', 'SKIP = re.compile(r"(^|/)(__pycache__|\\.venv|\\.temp|\\.pytest_cache|\\.ruff_cache|node_modules|\\.vs[^/]*|'),
         ("not SKIP.search(rel):", 'not SKIP.search(rel) and not (rel.startswith("skills/arsenal/") and re.search(r"(?i)\\.(png|jpe?g|gif|webp|mp[34]|wav)$|/(docs/diagrams|assets/architecture)/.*\\.html$", rel)):'))
    edit(at / "skills/internalization/scripts/repo.py", ("| ^ (?!docs/) (.*/)? \\.agents (/|$)", "| ^ (?!docs/|skills/arsenal/[^/]+/docs/) (.*/)? \\.agents (/|$)"), ("| \\.next | \\.venv) (/|$)", "| \\.next | \\.venv | \\.temp | \\.pytest_cache | \\.ruff_cache | \\.vs[^/]*) (/|$)"))
    edit(at / ".gitignore", ("!/docs/**/.agents/\n", "!/docs/**/.agents/\n!/skills/arsenal/*/docs/.agents/\n"))
    (at / "skills/_evals/test_arsenal.py").write_text(TEST)
    edit(at / "skills/_evals/run.py", ("        if r.returncode or not n: bad += 1;", "        for line in re.findall(r\"(?m)^法器.*$\", r.stderr): print(line)\n        if r.returncode or not n: bad += 1;"))
    # 说法
    for f in git(at, "ls-files", "README.md", "docs/concepts", "skills/action", "skills/influence", "skills/internalization", "skills/contemplation").splitlines():
        p = at / f
        if p.suffix != ".md" or not p.is_file(): continue
        t = "".join(re.sub(r"外部技能(?= ?(?:`|<code>)(?:vibe|guided))|外部技能（比如做视频的", lambda m: "法器" + m[0][4:], re.sub("九个", "五个", l) if re.search("外部技能|agents.md", l) else l) for l in p.read_text().splitlines(True))
        p.write_text(t.replace("去它的仓库 `ThreeFish-AI/vibe-video` 走 `rsi` 开 PR", "改 `skills/arsenal/vibe-video/`，走 maxwell 的 PR").replace("用 `rsi` 把改进以 PR 送回它的仓库", "直接改 `skills/arsenal/` 里那一份"))
    git(at, "add", "-A"); git(at, "commit", "-q", "--no-verify", "-m", "搭好的样子"); git(at, "tag", "-f", "good"); print(git(at, "rev-parse", "good"))


def spoil(at, what):
    at = pathlib.Path(at); git(at, "checkout", "-q", "-f", "--detach", "good"); git(at, "clean", "-qfd"); A = at / AT
    home, repo = at / "skills/internalization/scripts/home.py", at / "skills/internalization/scripts/repo.py"
    def rewrite(fn):
        """把 vibe-tts 带进来的那一支改写一遍，再照原样接回去。只改历史，最后那棵树不动。"""
        merge = next(l.split()[0] for l in git(at, "rev-list", "--merges", "--parents", "good").splitlines() if any(x.startswith(f"{AT}/vibe-tts/") for x in git(at, "ls-tree", "-r", "--name-only", l.split()[2]).splitlines()) and not git(at, "ls-tree", l.split()[2], "README.md"))
        old = git(at, "rev-list", "--topo-order", "--reverse", f"{merge}^2").splitlines(); new = {}
        for i, h in enumerate(old): new[h] = fn(i, h, [new[p] for p in git(at, "show", "-s", "--format=%P", h).split()])
        new = {**new}
        for h in git(at, "rev-list", "--topo-order", "--reverse", "--ancestry-path", f"{merge}^2..good").splitlines(): new[h] = copy(h, [new.get(p, p) for p in git(at, "show", "-s", "--format=%P", h).split()])
        git(at, "checkout", "-q", "-f", "--detach", new[git(at, "rev-parse", "good")])
    def copy(h, parents, msg=None, tree=None):
        a = git(at, "show", "-s", "--format=%an%n%ae%n%aI%n%cn%n%ce%n%cI", h).splitlines(); env = {**os.environ, **dict(zip(("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_AUTHOR_DATE", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "GIT_COMMITTER_DATE"), a))}
        return subprocess.run(["git", "-C", str(at), "commit-tree", tree or f"{h}^{{tree}}", *(x for p in parents for x in ("-p", p))], check=True, capture_output=True, text=True, input=msg or git(at, "show", "-s", "--format=%B", h) + "\n", env=env).stdout.strip()
    def planted(h, path, data):
        """h 那棵树里多一份文件。"""
        ix = {**os.environ, "GIT_INDEX_FILE": str(at / ".git/spoil-index")}; run = lambda *a, i=None: subprocess.run(["git", "-C", str(at), *a], check=True, capture_output=True, input=i, env=ix).stdout.decode().strip()
        run("read-tree", h); run("update-index", "--add", "--cacheinfo", f"100644,{run('hash-object', '-w', '--stdin', i=data)},{path}"); return run("write-tree")
    todo = {
        "少一个文件": lambda: git(at, "rm", "-q", f"{AT}/vibe-stock/evals/golden/risk.json"),
        "历史少一笔": lambda: rewrite(lambda i, h, ps: ps[0] if i == 5 else copy(h, ps)),
        "裸的编号": lambda: rewrite(lambda i, h, ps: copy(h, ps, git(at, "show", "-s", "--format=%B", h).replace("vibe-tts#", "#", 1) + "\n")),
        "历史混进图": lambda: rewrite(lambda i, h, ps: copy(h, ps, tree=planted(h, f"{AT}/vibe-tts/docs/x.png", b"\x89PNG\r\n\x1a\nxx") if i == 6 else None)),
        "找不到 vibe-tts": lambda: edit(A / "vibe-video/scripts/tts.py", ("skills/vibe-tts\").expanduser()", "skills/vibe-tts-old\").expanduser()")),
        "链接指错不报": lambda: edit(home, ("elif to != pathlib.Path(os.path.realpath(right)):", "elif not link.exists():")),
        "留底带上临时": lambda: edit(home, ("|\\.venv|\\.temp|", "|\\.venv|")),
        "推不出文档": lambda: edit(repo, ("(?!docs/|skills/arsenal/[^/]+/docs/)", "(?!docs/)")),
        "fence 放错": lambda: edit(at / "skills/action/scripts/loop.py", ('(HOME / "skills").glob("*/SKILL.md")', '(HOME / "skills").rglob("SKILL.md")')),
        "坏了不红": lambda: edit(at / "skills/_evals/test_arsenal.py", ("if bad: self.fail", "if False: self.fail")),
        "断链": lambda: edit(at / "README.md", ("(skills/action/references/external-skills.json)", "(skills/action/references/external.json)")),
        "还当外部": lambda: edit(at / "skills/influence/SKILL.md", ("| 一段配音 | `vibe-tts` |", "| 一段配音 | 外部技能 `vibe-tts` |")),
        "装不上": lambda: edit(A / "guided-learn/README.md", (f"sparse-checkout set {AT}/guided-learn", "sparse-checkout set skills/guided-learn")),
    }
    todo[what](); git(at, "add", "-A"); git(at, "commit", "-q", "--no-verify", "--allow-empty", "-m", f"弄坏：{what}")


if __name__ == "__main__": {"build": build, "spoil": spoil}[sys.argv[1]](*sys.argv[2:])
