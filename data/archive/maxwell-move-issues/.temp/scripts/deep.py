import pathlib, subprocess, sys
NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"
def git(*a):
    r = subprocess.run(["git", "-C", NEG, *a], capture_output=True, text=True, errors="replace")
    return r.stdout if r.returncode == 0 else ""
A = "apps/negentropy/src/negentropy/"; U = "apps/negentropy-ui/"
KG = A + "knowledge/graph/"
CASES = [
    ("648", U + "features/knowledge/utils/knowledge-api.ts", 2476, 2487, "interface WikiNavTreeItem", "2026-04-26"),
    ("2228", KG + "graph_algorithms.py", 34, 89, "_run_leiden", "2026-05-12"),
    ("2231p", KG + "service.py", 824, 832, "process_chunk(chunk", "2026-05-12"),
    ("2231c", KG + "service.py", 824, 832, "chunk_index 在调度时", "2026-05-12"),
    ("2128g", A + "knowledge/api.py", 3593, 3593, "no_active_grace_seconds", "2026-05-11"),
    ("1309", U + "utils/conversation-tree.ts", 1195, 1204, "runMatches", "2026-04-29"),
    ("1310", U + "utils/conversation-tree.ts", 561, 585, "collapseDefaultTurnDuplicates", "2026-04-29"),
    ("2128", A + "knowledge/api.py", 3593, 3593, "only_active", "2026-05-11"),
    ("2219", KG + "graph_algorithms.py", 142, 158, "VALUES", "2026-05-12"),
    ("2229", KG + "extractors.py", 285, 340, "def call_llm_with_retry", "2026-05-12"),
    ("2231", KG + "service.py", 824, 832, "enumerate(batch", "2026-05-12"),
    ("2289", U + "app/interface/models/page.tsx", 570, 570, "max-w-", "2026-05-12"),
    ("2357", A + "knowledge/api.py", 4126, 4126, "build_embedding_fn", "2026-05-13"),
]
for key, path, a, b, word, date in CASES:
    if len(sys.argv) > 1 and key not in sys.argv[1:]:
        continue
    seen, hits, near = set(), [], []
    for row in git("log", "--full-history", "--format=%h %cs", "291b2f864c", "--", path).split("\n"):
        if not row:
            continue
        ref, day = row.split()
        blob = git("rev-parse", f"{ref}:{path}").strip()
        if not blob or blob in seen:
            continue
        seen.add(blob)
        body = git("cat-file", "-p", blob).split("\n")
        at = [i for i, l in enumerate(body, 1) if word in l]
        inside = [i for i in at if a - 2 <= i <= b + 2]
        if inside and len(body) >= b:
            hits.append((day, ref, inside[0], body[inside[0] - 1].strip()[:70]))
        elif at:
            d = min(at, key=lambda i: abs(i - a))
            near.append((abs(d - a), day, ref, d))
    hits.sort()
    before = [h for h in hits if h[0] <= date]
    best = before[-1] if before else (hits[0] if hits else None)
    print(key, path.rsplit("/", 1)[-1], f"{a}-{b}", "版本数", len(seen), "->", best or ("最近", sorted(near)[:3]))
