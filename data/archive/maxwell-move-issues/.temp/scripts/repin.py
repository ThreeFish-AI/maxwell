"""把指错版本的旧仓链接改钉到有那段代码的提交。只改网址里的提交号（个别加行锚点），文字不动。"""
import pathlib, re, urllib.parse

BOOK = pathlib.Path("docs/.agents/issue.md")
LINK = re.compile(r"(https://github\.com/ThreeFish-AI/negentropy/blob/)([0-9a-f]{7,40})/([^)#\s]+)(#L\d+(?:-L\d+)?)?")

# (行号, 路径结尾, 第几个这样的链接(从 0 起, None 表示这一行的全部), 提交, 锚点)
REPIN = [
    (587, "knowledge/catalog/page.tsx", None, "71d448f8e", None),
    (587, "knowledge/wiki/page.tsx", None, "89f290a6c", None),
    (634, "knowledge/api.py", None, "c0bb18fac", None),
    (634, "knowledge/wiki_dao.py", None, "c0bb18fac", None),
    (648, "utils/knowledge-api.ts", None, "2146fcf48", "#L2464-L2475"),
    (844, "knowledge/api.py", None, "8de108904", None),
    (851, "knowledge/api.py", None, "8de108904", None),
    (852, "utils/knowledge-api.ts", None, "8de108904", None),
    (1308, "utils/message-ledger.ts", None, "74a414294", None),
    (1309, "utils/conversation-tree.ts", None, "980239c57", None),
    (1310, "utils/conversation-tree.ts", None, "980239c57", None),
    (1609, "components/ui/SessionList.tsx", None, "4f6df58d2", None),
    (1628, "agents/tools/paper.py", None, "560c9cd1d", None),
    (1647, "agents/tools/perception.py", None, "525cb7407", None),
    (1671, "negentropy/auth/deps.py", None, "197baf702", None),
    (1671, "negentropy/auth/api.py", None, "c0bb18fac", None),
    (1723, "negentropy-ui/app/page.tsx", None, "2d5ead644", None),
    (1723, "hooks/useSessionListService.ts", None, "c17886e1b", None),
    (1724, "negentropy-ui/app/page.tsx", None, "15a7879c4", None),
    (1745, "utils/message-ledger.ts", None, "94a709e3b", None),
    (1762, "hooks/useSessionListService.ts", None, "c17886e1b", None),
    (2051, "app/api/knowledge/_proxy.ts", None, "c0bb18fac", None),
    (2051, "negentropy/knowledge/api.py", None, "94a709e3b", None),
    (2058, "app/api/knowledge/_proxy.ts", None, "73327ee39", None),
    (2084, "config/model_resolver.py", None, "94a709e3b", None),
    (2128, "knowledge/api.py", None, "e021c6d69", None),
    (2219, "graph/graph_algorithms.py", None, "949d77e1c", None),
    (2227, "graph/graph_algorithms.py", None, "7588019a5", None),
    (2228, "graph/graph_algorithms.py", None, "7588019a5", None),
    (2229, "graph/extractors.py", None, "7588019a5", None),
    (2231, "graph/service.py", None, "7588019a5", "#L840-L848"),
    (2289, "interface/models/page.tsx", None, "de564fd54", None),
    (2357, "knowledge/api.py", None, "c1eac72c0", None),
    (2363, "knowledge/api.py", None, "c1eac72c0", None),
    (2393, "consolidation/llm_fact_extractor.py", None, "94a709e3b", None),
    (2393, "consolidation/memory_summarizer.py", None, "94a709e3b", None),
    (2393, "consolidation/reflection_generator.py", None, "94a709e3b", None),
    (2393, "steps/entity_normalization_step.py", None, "94a709e3b", None),
    (2393, "engine/summarization.py", None, "94a709e3b", None),
    (2402, "interface/task-models/page.tsx", None, "a244c74c4", None),
    (2429, "negentropy-ui/app/page.tsx", None, "f93807cb61", None),
    (2467, "negentropy/interface/api.py", None, "7b270eb4f", None),
    (2470, "versions/0031_builtin_tools.py", None, "dda324d8c", None),
    (2471, "models/builtin_tool.py", None, "dda324d8c", None),
    (2954, "negentropy/interface/api.py", None, "86ababbee8", None),
    (2960, "app/api/interface/_proxy.ts", None, "c0bb18fac", None),
    (2966, "negentropy/interface/api.py", None, "c6ff647a3", None),
    (2968, "negentropy/interface/api.py", None, "c6ff647a3", None),
]

lines = BOOK.read_text().split("\n")
log = []
for number, tail, nth, ref, anchor in REPIN:
    line, seen, changed = lines[number - 1], 0, 0

    def swap(m):
        global seen, changed
        path = urllib.parse.unquote(m[3])
        if not path.endswith(tail):
            return m[0]
        seen += 1
        if nth is not None and seen - 1 != nth:
            return m[0]
        changed += 1
        log.append((number, path, m[2], ref, anchor or m[4] or ""))
        return f"{m[1]}{ref}/{m[3]}{anchor or m[4] or ''}"

    lines[number - 1] = LINK.sub(swap, line)
    if not changed:
        raise SystemExit(f"没改到: {number} {tail}")
BOOK.write_text("\n".join(lines))
print(len(log), "个链接")
pathlib.Path(".temp/repin.tsv").write_text("".join("\t".join(map(str, r)) + "\n" for r in log))
