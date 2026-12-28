"""给每条带行号的链接挑提交：被引的那几行里要出现指定的词。先找条目完成日之前最近的版本。"""
import importlib.util, pathlib, subprocess

spec = importlib.util.spec_from_file_location("aim", pathlib.Path(__file__).with_name("aim_lib.py"))
L = importlib.util.module_from_spec(spec); spec.loader.exec_module(L)

# (issue.md 行号, 文件名, 起, 止, 句子里说的东西)
WANT = [
    (587, "catalog/page.tsx", 11, 89, ["useCatalogTree", "export default function"]),
    (587, "wiki/page.tsx", 5, 5, ["CatalogSelector"]),
    (634, "knowledge/api.py", 4299, 4311, ["nav"]),
    (634, "wiki_dao.py", 328, 408, ["nav"]),
    (648, "knowledge-api.ts", 2476, 2487, ["Wiki"]),
    (851, "knowledge/api.py", 238, 287, ["_map_exception_to_http"]),
    (852, "knowledge-api.ts", 919, 947, ["parseKnowledgeError"]),
    (1308, "message-ledger.ts", 71, 73, ["DEFAULT_RUN_ID"]),
    (1309, "conversation-tree.ts", 1195, 1204, ["runMatches"]),
    (1310, "conversation-tree.ts", 561, 585, ["collapseDefaultTurnDuplicates"]),
    (1609, "SessionList.tsx", 169, 169, ["window.confirm"]),
    (1628, "paper.py", 295, 295, ["MVP"]),
    (1647, "perception.py", 222, 239, ["semantic_score"]),
    (1671, "auth/deps.py", 21, 21, ["get_current_user"]),
    (1671, "auth/api.py", 78, 109, ["/me"]),
    (1723, "app/page.tsx", 15, 15, ["useState<string | null>(null)"]),
    (1723, "useSessionListService.ts", 290, 290, ["setSessionId(id)"]),
    (1723, "useSessionListService.ts", 85, 85, ["nextSessions[0]"]),
    (1745, "message-ledger.ts", 114, 119, ["startsWith"]),
    (1762, "useSessionListService.ts", 46, 46, ["SessionListView"]),
    (2084, "model_resolver.py", 32, 32, ["openai/gpt-5-mini"]),
    (2128, "knowledge/api.py", 3593, 3593, ["only_active"]),
    (2219, "graph_algorithms.py", 142, 158, ["VALUES", "UPDATE"]),
    (2227, "graph_algorithms.py", 142, 160, ["VALUES"]),
    (2228, "graph_algorithms.py", 34, 89, ["leiden"]),
    (2229, "extractors.py", 285, 340, ["call_llm_with_retry"]),
    (2231, "service.py", 824, 832, ["enumerate", "batch"]),
    (2289, "models/page.tsx", 570, 570, ["max-w-"]),
    (2357, "knowledge/api.py", 4126, 4126, ["build_embedding_fn"]),
    (2393, "llm_fact_extractor.py", 70, 70, ["resolve_model_config"]),
    (2393, "memory_summarizer.py", 74, 74, ["resolve_model_config"]),
    (2393, "reflection_generator.py", 69, 69, ["resolve_model_config"]),
    (2393, "entity_normalization_step.py", 41, 41, ["resolve_model_config"]),
    (2393, "summarization.py", 46, 46, ["resolve_llm_config"]),
    (2470, "0031_builtin_tools.py", 82, 82, ["visibility"]),
    (2471, "builtin_tool.py", 30, 34, ["PluginVisibility"]),
    (2966, "interface/api.py", 1466, 1466, ["check_plugin_access"]),
    (2966, "interface/api.py", 1546, 1546, ["check_plugin_access"]),
    (2968, "interface/api.py", 1318, 1318, ["mcp_server"]),
]


def versions(path, date, n=60):
    """条目完成日之前的最近 n 个版本（新到旧），再加之后最早的 n 个。"""
    log = lambda *a: L.git("log", "291b2f864c", "--format=%h", *a, "--", path).split()
    before = log(f"--before={date}T23:59:59+08:00", f"-{n}")
    after = log(f"--after={date}T23:59:59+08:00")
    return before, after[::-1][:n]


def fits(ref, path, a, b, words):
    body = L.git("show", f"{ref}:{path}").split("\n")
    if len(body) < b:
        return False
    seg = "\n".join(body[max(0, a - 1):b])
    return all(w in seg for w in words)


def pick(issue_line, name, a, b, words):
    for i, m, p, rng in L.links():
        if i == issue_line and p.endswith(name) and rng == (a, b):
            date = L.INFO[i][1]
            before, after = versions(p, date)
            for ref in before:
                if fits(ref, p, a, b, words):
                    return p, ref, f"完成日前第 {before.index(ref) + 1} 个版本", len(before)
            for ref in after:
                if fits(ref, p, a, b, words):
                    return p, ref, "完成日之后", len(before)
            return p, None, "找不到", len(before)
    raise SystemExit(f"没有这条链接: {issue_line} {name} {a}-{b}")


if __name__ == "__main__":
    import sys
    for row in WANT[int(sys.argv[1]) if len(sys.argv) > 1 else 0:]:
        p, ref, how, _ = pick(*row)
        body = L.git("show", f"{ref}:{p}").split("\n") if ref else []
        seg = body[row[2] - 1:row[3]]
        hit = next((x.strip() for w in row[4] for x in seg if w in x), "")
        print(f"{row[0]} {row[1]}:{row[2]}-{row[3]} -> {ref} {how} | {hit[:80]}")
