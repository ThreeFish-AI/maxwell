"""把白名单里的文章从语料库取出来，排成发布脚本能读的目录。白名单外的一篇都不带。

  wiki_library.py 白名单目录 输出目录      白名单目录里放 wiki.json 和 graph.json
"""
import json, pathlib, re, shutil, sys

HOME = pathlib.Path(__file__).resolve().parents[3] if 'skills' in __file__ else pathlib.Path.home() / ".orca/bots/attention"
TAIL = re.compile(r"\n+# 补页（转换时丢了[^\n]*\n.*", re.S)  # 补在末尾的 PDF 原样文字给检索用，不上线


def build(src, out):
    site = json.loads((src / "wiki.json").read_text()); shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    (out / "_publication_.json").write_text(json.dumps({"name": "Wiki", "theme": "docs", "description": None, "published_at": "2026-09-24T14:49:01Z", **site["pub"]}, ensure_ascii=False))
    for d in site["dirs"]:
        (out / d["path"]).mkdir(parents=True, exist_ok=True); (out / d["path"] / "_category_.json").write_text(json.dumps({k: d[k] for k in ("label", "position")}, ensure_ascii=False))
    for d in site["docs"]:
        home, key = HOME / "corpus" / d["corpus"], d["document_id"]
        body, used = TAIL.sub("\n", (home / "doc.md").read_text()), set()
        def local(m):
            f = home / m[2]
            if not f.is_file(): raise SystemExit(f"{d['corpus']} 引用的图不在：{m[2]}")
            used.add(f); return f"{m[1]}/assets/{key}/{f.name}{m[3]}"
        body = re.sub(r"(!\[[^\]]*\]\()(assets/[^)\s]+)([)\s])", local, body); body = re.sub(r'(<img[^>]+src=")(assets/[^"]+)(")', local, body)
        for f in used:
            (out / "assets" / key).mkdir(parents=True, exist_ok=True); shutil.copy2(f, out / "assets" / key / f.name)
        head = {"title": d["title"], "sidebar_position": d["position"], "id": d["entry_id"], "document_id": key, "source_file": d["path"].rsplit("/", 1)[1], **{k: d[k] for k in ("author_name", "author_url", "source_url", "published_at") if d.get(k)}}
        (out / (d["path"] + ".md")).write_text("---\n" + "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in head.items()) + "\n---\n" + body.strip("\n") + "\n")
    g = json.loads((src / "graph.json").read_text())
    (out / "graph.json").write_text(json.dumps({"publication_id": site["pub"]["id"], "version": g["version"], "status": "ok", "nodes": g["nodes"], "edges": g["edges"], "truncated": g["truncated"], "total_entities": g["totalEntities"], "corpus_ids": []}, ensure_ascii=False))
    return len(site["docs"])


if __name__ == "__main__":
    print(build(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])), "篇")
