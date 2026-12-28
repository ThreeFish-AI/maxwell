"""逐条判定带行号的链接：钉的版本里引用行段有没有正文说的东西；没有就在远端全部版本里找。
用法: judge.py  （清单写在本文件里，行号是当前 issue.md 的行号）"""
import subprocess, sys, urllib.parse

NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"
A = "apps/negentropy/src/negentropy/"
U = "apps/negentropy-ui/"
K = A + "knowledge/"
G = K + "graph/"
P = "apps/negentropy-perceives/src/negentropy/perceives/pipeline/stages/pdf/"


def git(*a, data=None):
    return subprocess.run(["git", "-C", NEG, *a], input=data, capture_output=True, check=True).stdout


def versions(path):
    """[(日期, 提交, 行列表)]，同一内容只留最早的提交。只看推到远端的历史。"""
    log = git("log", "--remotes", "--full-history", "--format=%H %cs", "--", path).decode().split("\n")
    rows = [l.split() for l in log if l]
    blobs = git("cat-file", "--batch-check=%(objectname)", data="".join(f"{h}:{path}\n" for h, _ in rows).encode()).decode().split("\n")
    first = {}
    for (h, day), blob in zip(rows, blobs):
        if " missing" not in blob and (blob not in first or (day, h) < first[blob][:2]):
            first[blob] = (day, h)
    order = sorted((day, h, blob) for blob, (day, h) in first.items())
    out = git("cat-file", "--batch", data="".join(f"{r[2]}\n" for r in order).encode())
    pos, res = 0, []
    for day, h, _ in order:
        end = out.index(b"\n", pos)
        size = int(out[pos:end].split()[-1])
        res.append((day, h[:10], out[end + 1:end + 1 + size].decode(errors="replace").split("\n")))
        pos = end + 2 + size
    return res


CACHE = {}


def check(path, a, b, words):
    """吻合: 行段里每个词都在。返回 [(日期, 提交)]。"""
    if path not in CACHE:
        CACHE[path] = versions(path)
    return [(d, h) for d, h, body in CACHE[path] if len(body) >= b and all(w in "\n".join(body[a - 1:b]) for w in words)]


def body_of(ref, path):
    r = subprocess.run(["git", "-C", NEG, "show", f"{ref}:{path}"], capture_output=True, text=True, errors="replace")
    return r.stdout.split("\n") if r.returncode == 0 else []


# (issue.md 行号, 当前钉, 路径, 起, 止, 行段里应当出现的词)
CASES = [
    (588, "71d448f8e", U + "app/knowledge/catalog/page.tsx", 11, 89, ["useCatalogTree", "export default function"]),
    (588, "89f290a6c", U + "app/knowledge/wiki/page.tsx", 5, 5, ["CatalogSelector"]),
    (588, "89f290a6c", U + "app/knowledge/wiki/page.tsx", 15, 68, ["export default function WikiPage", "catalogId"]),
    (625, "291b2f864c", A + "models/base.py", 99, 103, ["class Base(DeclarativeBase)"]),
    (635, "c0bb18fac", K + "api.py", 4299, 4311, ["nav-tree"]),
    (635, "c0bb18fac", K + "wiki_dao.py", 328, 408, ["nav"]),
    (635, "73ac9ed123", "apps/negentropy-wiki/tests/lib/wiki-api.test.ts", 106, 129, ["getNavTree"]),
    (649, "2146fcf48", U + "features/knowledge/utils/knowledge-api.ts", 2464, 2475, ["interface WikiNavTreeItem", "slug: string"]),
    (852, "8de108904", K + "api.py", 238, 287, ["_map_exception_to_http"]),
    (853, "8de108904", U + "features/knowledge/utils/knowledge-api.ts", 919, 947, ["parseKnowledgeError"]),
    (1309, "74a414294", U + "utils/message-ledger.ts", 71, 73, ["DEFAULT_RUN_ID", "right.runId"]),
    (1310, "980239c57", U + "utils/conversation-tree.ts", 1195, 1204, ["runMatches", "DEFAULT_RUN_ID"]),
    (1311, "980239c57", U + "utils/conversation-tree.ts", 561, 585, ["function collapseDefaultTurnDuplicates"]),
    (1610, "4f6df58d2", U + "components/ui/SessionList.tsx", 169, 169, ["window.confirm"]),
    (1610, "4f6df58d2", U + "components/ui/SessionList.tsx", 188, 188, ["window.confirm"]),
    (1629, "560c9cd1d", A + "agents/tools/paper.py", 295, 295, ["MVP"]),
    (1648, "525cb7407", A + "agents/tools/perception.py", 222, 239, ["semantic_score"]),
    (1672, "197baf702", A + "auth/deps.py", 21, 21, ["def get_current_user"]),
    (1672, "c0bb18fac", A + "auth/api.py", 78, 109, ['"/me"', "AsyncSessionLocal"]),
    (1724, "2d5ead644", U + "app/page.tsx", 15, 15, ["useState<string | null>(null)"]),
    (1724, "c17886e1b", U + "features/session/hooks/useSessionListService.ts", 290, 290, ["setSessionId(id)"]),
    (1724, "c17886e1b", U + "features/session/hooks/useSessionListService.ts", 85, 85, ["nextSessions[0]"]),
    (1746, "94a709e3b", U + "utils/message-ledger.ts", 114, 119, ["startsWith"]),
    (1763, "c17886e1b", U + "features/session/hooks/useSessionListService.ts", 46, 46, ["useState<SessionListView>"]),
    (1952, "291b2f864c", U + "utils/chat-display.ts", 825, 827, ["replyBuilder.segments.length === 0"]),
    (2085, "94a709e3b", A + "config/model_resolver.py", 32, 32, ["openai/gpt-5-mini"]),
    (2129, "e021c6d69", K + "api.py", 3604, 3613, ["no_active_grace_seconds", "only_active=run_id_seen is None"]),
    (2220, "949d77e1c", G + "graph_algorithms.py", 142, 158, ["VALUES", "eid uuid"]),
    (2228, "949d77e1c", G + "graph_algorithms.py", 142, 160, ["VALUES"]),
    (2228, "949d77e1c", G + "graph_algorithms.py", 368, 384, ["VALUES"]),
    (2229, "7588019a5", G + "graph_algorithms.py", 34, 89, ["_run_leiden"]),
    (2230, "7588019a5", G + "extractors.py", 285, 340, ["def call_llm_with_retry", "extra_kwargs"]),
    (2232, "7588019a5", G + "service.py", 840, 848, ["chunk_index=i + offset + 1"]),
    (2259, "291b2f864c", U + "app/knowledge/graph/_components/GraphCanvas3D.tsx", 177, 198, ["borderWidth = 0.5", "borderRadius = 2"]),
    (2290, "de564fd54", U + "app/interface/models/page.tsx", 570, 570, ["max-w-4xl"]),
    (2323, "291b2f864c", G + "repository.py", 1885, 1891, ['"build_run_updated"', "run_id=str(run_id)"]),
    (2358, "c1eac72c0", K + "api.py", 4126, 4126, ["build_embedding_fn()"]),
    (2394, "94a709e3b", A + "engine/consolidation/llm_fact_extractor.py", 70, 70, ["resolve_model_config"]),
    (2394, "94a709e3b", A + "engine/consolidation/memory_summarizer.py", 74, 74, ["resolve_model_config"]),
    (2394, "94a709e3b", A + "engine/consolidation/reflection_generator.py", 69, 69, ["resolve_model_config"]),
    (2394, "94a709e3b", A + "engine/consolidation/pipeline/steps/entity_normalization_step.py", 41, 41, ["resolve_model_config"]),
    (2394, "94a709e3b", A + "engine/summarization.py", 46, 46, ["resolve_llm_config"]),
    (2415, "291b2f864c", K + "retrieval/reranking.py", 95, 95, ["bge-reranker-v2-m3"]),
    (2415, "291b2f864c", K + "retrieval/reranking.py", 217, 217, ["rerank-english"]),
    (2470, "291b2f864c", A + "db/migrations/versions/0001_init_schema.py", 196, 196, ["pluginvisibility"]),
    (2471, "dda324d8c", A + "db/migrations/versions/0031_builtin_tools.py", 82, 82, ["visibility"]),
    (2472, "dda324d8c", A + "models/builtin_tool.py", 30, 34, ["PluginVisibility"]),
    (2967, "c6ff647a3", A + "interface/api.py", 1466, 1466, ["check_plugin_access", "builtin_tool"]),
    (2967, "c6ff647a3", A + "interface/api.py", 1546, 1546, ["check_plugin_access", "builtin_tool"]),
    (2969, "c6ff647a3", A + "interface/api.py", 1318, 1318, ["check_plugin_access", "mcp_server"]),
    (5274, "291b2f864c", U + "app/home-body.tsx", 720, 720, ["switchingSessionRef.current"]),
]

if __name__ == "__main__":
    import re, pathlib
    book = pathlib.Path("docs/.agents/issue.md").read_text().split("\n")
    for line, pin, path, a, b, words in CASES:
        m = re.search(r"negentropy/blob/([0-9a-f]{7,40})/" + re.escape(path) + r"(#[^)]*)?\)", book[line - 1])
        pin = m[1] if m else pin
        body = body_of(pin, path)
        ok = len(body) >= b and all(w in "\n".join(body[a - 1:b]) for w in words)
        if ok:
            continue
        hits = check(path, a, b, words)
        print(f"{line} {path.rsplit('/', 1)[-1]}:{a}-{b} 钉={pin} 不吻合 | 全历史吻合 {len(hits)}: {hits[:4]}{' … ' + str(hits[-2:]) if len(hits) > 4 else ''}")
    print("核了", len(CASES), "个行段")
