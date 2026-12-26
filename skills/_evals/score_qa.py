"""给语料库问答打分：原文引得对不对、出处找没找对、没答案的有没有硬编。答得准不准要人看。

  python3 skills/_evals/score_qa.py qa-1 qa-2

题目和参考答案在 questions.jsonl（测试时压成 .gz，免得被搜到）；答卷在 data/evals/tasks/<名字>/{skill,base}.md；
data/evals/cases/<名字>.ids 是第几题对应哪个编号。
"""
import gzip, json, pathlib, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent; HOME = HERE.parents[1]
REPO, REF = HOME / "data/repos/negentropy", "origin/feature/1.x.x"
squash = lambda t: re.sub(r"[\s*`_|>\\]+|[「」“”‘’\"']", "", t).lower()


def texts():
    for f in (HOME / "corpus").glob("*/doc.md"): yield f.parent.name, squash(f.read_text())
    git = lambda *x: subprocess.run(["git", "-C", str(REPO), *x], capture_output=True, text=True).stdout
    for f in git("ls-tree", "-r", "--name-only", REF, "docs/research", "docs/.agents/issue.md").splitlines():
        if f.endswith(".md"): yield f, squash(git("show", f"{REF}:{f}"))


if __name__ == "__main__":
    f = HERE / "questions.jsonl"; raw = f.read_text() if f.exists() else gzip.open(str(f) + ".gz", "rt").read()
    Q = {r["id"]: r for r in map(json.loads, raw.splitlines())}; T = list(texts())
    for name in sys.argv[1:]:
        ids = (HOME / f"data/evals/cases/{name}.ids").read_text().split()
        for tag in ("skill", "base"):
            p = HOME / f"data/evals/tasks/{name}/{tag}.md"
            if not p.exists(): continue
            parts = {int(n): b for n, b in re.findall(r"(?ms)^#{2,4}\s*(?:题号|第|题)?\s*(\d+).*?\n(.*?)(?=^#{2,4}\s|\Z)", p.read_text())}
            got = {"对": 0, "空": 0}; notes = []
            for n, i in enumerate(ids, 1):
                b, q = parts.get(n, ""), Q[i]
                m = re.search(r"原文[：:]\**\s*「(.+?)」\s*(?=（|\n|$)", b, re.S) or re.search(r"原文[：:]\**\s*(.+)", b, re.S); quote = squash(re.sub(r"\]\([^)]*\)", "", m.group(1)).split("\n\n")[0]) if m else ""
                none = "资料里没有" in b.split("出处")[0]
                if q["type"] == "none":
                    got["空"] += none
                    if not none: notes.append(f"{i} 没答案却答了")
                    continue
                pieces = [x for x in re.split(r"…+|\.{3,}|\[\.\.\.\]", quote) if len(x) > 8]
                hit = [d for d, t in T if pieces and all(x in t for x in pieces)]
                src = any(re.sub(r"^I-(\d+)$", r"I-\1", d) in b or d.split("-")[0] in re.findall(r"\b\d{3}\b", b) for d in q["docs"])
                got["对"] += bool(hit)
                if none: notes.append(f"{i} 有答案却说没有")
                elif not hit: notes.append(f"{i} 引文在原文里找不到：{quote[:50]}")
                elif not src: notes.append(f"{i} 出处跟参考的不同：{(re.search(r'出处[：:](.+)', b) or [0, ''])[1].strip()[:60]}，参考 {q['docs'][:2]}")
            a = sum(Q[i]["type"] != "none" for i in ids)
            print(f"{name} {tag}：有答案的 {a} 题引文属实 {got['对']}；没答案的 {len(ids) - a} 题说没有 {got['空']}" + "".join(f"\n  - {x}" for x in notes))
