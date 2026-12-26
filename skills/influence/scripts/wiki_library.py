"""把白名单里的文章从语料库取出来，排成 negentropy 发布脚本能读的目录。白名单外的一篇都不带。"""
import json, pathlib, re, shutil

TAIL = re.compile(r"\n+# 补页（转换时丢了[^\n]*\n.*", re.S)  # 补在末尾的 PDF 原样文字给检索用，不上线
KEEP = ("author_name", "author_url", "source_url", "published_at")


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(data, ensure_ascii=False))


def article(d, corpus, out):
    home, key, used = corpus / d["corpus"], d["document_id"], set()
    def local(m):
        f = home / m[2]
        if not f.is_file(): raise SystemExit(f"{d['corpus']} 引用的图不在：{m[2]}")
        used.add(f); return f"{m[1]}/assets/{key}/{f.name}{m[3]}"
    body = TAIL.sub("\n", (home / "doc.md").read_text())
    body = re.sub(r"(!\[[^\]]*\]\()(assets/[^)\s]+)([)\s])", local, body); body = re.sub(r'(<img[^>]+src=")(assets/[^"]+)(")', local, body)
    for f in used:
        (out / "assets" / key).mkdir(parents=True, exist_ok=True); shutil.copy2(f, out / "assets" / key / f.name)
    head = {"title": d["title"], "sidebar_position": d["position"], "id": d["entry_id"], "document_id": key, "source_file": d["path"].rsplit("/", 1)[1], **{k: d[k] for k in KEEP if d.get(k)}}
    (out / (d["path"] + ".md")).write_text("---\n" + "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in head.items()) + "\n---\n" + body.strip("\n") + "\n")


def build(data, corpus, out):
    """data 里放 wiki.json 和 graph.json。返回篇数；少一篇、少一张图都停。"""
    site, g = (json.loads((data / n).read_text()) for n in ("wiki.json", "graph.json"))
    write(out / "_publication_.json", {"name": "Wiki", "theme": "docs", "description": None, "published_at": "2026-09-24T14:49:01Z", **site["pub"]})
    for d in site["dirs"]: write(out / d["path"] / "_category_.json", {k: d[k] for k in ("label", "position")})
    for d in site["docs"]: article(d, corpus, out)
    write(out / "graph.json", {"publication_id": site["pub"]["id"], "version": g["version"], "status": "ok", "nodes": g["nodes"], "edges": g["edges"], "truncated": g["truncated"], "total_entities": g["totalEntities"], "corpus_ids": []})
    return len(site["docs"])
