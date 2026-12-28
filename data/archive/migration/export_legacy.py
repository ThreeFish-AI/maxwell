"""一次性导出：把旧 negentropy 库里在用的文档搬成 corpus/<slug>/ 文件夹。只读数据库，可重复跑。

用法：python3 -I export_legacy.py            导出并核对
     python3 -I export_legacy.py --verify   只核对已导出的
"""
import base64, hashlib, json, os, pathlib, re, subprocess, sys

HOME = pathlib.Path(__file__).resolve().parents[3]  # data/archive/migration/ 往上三层是家目录
CORPUS, LEGACY = HOME / "corpus", HOME / "data/archive/legacy"
ENV = dict(os.environ, PGOPTIONS="-c default_transaction_read_only=on")
ASSET = re.compile(r"/api/documents/([0-9a-f-]{36})/assets/([^\s\")>?#]+)")

# 旧库 id 前 8 位 -> (文件夹名, 类型, 放哪)
DOCS = {
    "4a43aba4": ("building-ai-coding-agents-terminal", "paper", CORPUS),
    "e154795a": ("knowledge-graphs-intro-history", "paper", CORPUS),
    "013c5ebc": ("context-engineering-2", "paper", CORPUS),
    "5e927c6d": ("agent-harness-engineering-survey", "paper", CORPUS),
    "6a8f65b1": ("effective-harnesses-long-running-agents", "blog", CORPUS),
    "aa3707ea": ("harness-design-long-running-apps", "blog", CORPUS),
    "53224706": ("agentic-design-patterns", "book", CORPUS),
    "616e60d5": ("agentic-ai-survey-architectures", "paper", CORPUS),
    "3f755ff7": ("running-an-ai-native-engineering-org", "blog", CORPUS),
    "b7a03660": ("attention-is-all-you-need", "paper", CORPUS),
    "c9f80764": ("code-as-agent-harness", "paper", CORPUS),
    "246eac3e": ("dynamic-workflows-claude-code", "blog", CORPUS),
    "6334c8fa": ("langchao-zhidian-4e", "book", CORPUS),
    "387cc29b": ("llm-oriented-ir-denoising", "paper", CORPUS),
    "1e0f08e3": ("attention-is-all-you-need-zh", "translation", CORPUS),
    "e669a5ea": ("why-larger-models-learn-more", "paper", CORPUS),
    "666ea2ee": ("self-harness", "paper", CORPUS),
    "6c2b64bf": ("loop-engineering-ieee", "paper", CORPUS),
    "9045a031": ("self-improving-agents-era-of-experience", "paper", CORPUS),
    "1011792b": ("skillopt-lite", "paper", CORPUS),
    "55bc947a": ("understanding-ai-agent-li-bojie", "book", CORPUS),
    "b53eb5f6": ("controlling-reasoning-effort-in-llms", "blog", CORPUS),
    "e54d0ad9": ("self-improvements-modern-agentic-systems", "paper", CORPUS),
    # 只抓到登录墙外壳，没有正文：留底，不进索引
    "7cd48d97": ("x-graph-engineering-with-claude", "shell-only", LEGACY),
    # 旧库里已删、但还挂在线上 Wiki 的两篇旧版：第二批比对 Wiki 时用，不进索引
    "95cef937": ("wiki-harness-design-long-running-apps", "deleted-but-on-wiki", LEGACY),
    "af9b82d3": ("wiki-effective-harnesses-long-running-agents", "deleted-but-on-wiki", LEGACY),
}


def psql(sql, **v):
    args = ["psql", "-d", "negentropy", "-X", "-At", "-v", "ON_ERROR_STOP=1"]
    for k, x in v.items():
        args += ["-v", f"{k}={x}"]
    r = subprocess.run(args, input=sql, capture_output=True, text=True, env=ENV)
    if r.returncode:
        raise SystemExit(f"psql 失败：{r.stderr[:300]}")
    return r.stdout


def blob(key):
    out = psql("select encode(content,'base64') from negentropy.blob_objects where key = :'key';\n", key=key).strip()
    return base64.b64decode(out) if out else None


def sha(b):
    return hashlib.sha256(b).hexdigest()


def arxiv_of(pdf):
    text = subprocess.run(["pdftotext", "-l", "2", str(pdf), "-"], capture_output=True, text=True).stdout
    m = re.search(r"arXiv:(\d{4}\.\d{4,5})(v\d+)?", text)
    return f"https://arxiv.org/abs/{m.group(1)}{m.group(2) or ''}" if m else None


def pages_of(pdf):
    m = re.search(r"^Pages:\s+(\d+)", subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout, re.M)
    return int(m.group(1)) if m else None


def export():
    rows = json.loads(psql("""select json_agg(json_build_object('id',id,'status',status,'title',display_name,'file',original_filename,
      'uri',content_uri,'type',content_type,'hash',file_hash,'md',markdown_content,'created',created_at::date,'score',patrol_score,'meta',metadata,
      'wiki',(select json_agg(distinct w.entry_slug) from negentropy.wiki_publication_entries w where w.document_id=d.id)))
      from negentropy.knowledge_documents d;\n"""))
    byid = {r["id"][:8]: r for r in rows}
    lost = [r["id"][:8] for r in rows if r["status"] == "active" and r["id"][:8] not in DOCS]
    if lost:
        raise SystemExit(f"有在用文档没列进 DOCS：{lost}")
    for short, (slug, kind, base) in DOCS.items():
        r = byid[short]
        d = base / slug
        (d / "assets").mkdir(parents=True, exist_ok=True)
        md, refs = r["md"], ASSET.findall(r["md"])
        missing = []
        for owner, name in sorted(set(refs)):
            f = d / "assets" / name
            if not f.exists():
                key = psql("select key from negentropy.blob_objects where key like :'p' limit 1;\n", p=f"%/derived/{owner}/assets/{name}").strip()
                data = blob(key) if key else None
                if data is None:
                    missing.append(name)
                    continue
                f.write_bytes(data)
        (d / "doc.md").write_text(ASSET.sub(lambda m: f"assets/{m.group(2)}", md))
        key = r["uri"].removeprefix("pgblob://")
        suffix = ".pdf" if r["type"] == "application/pdf" else ".md"
        src = d / f"source{suffix}"
        if not src.exists():
            data = blob(key)
            if data is not None:
                src.write_bytes(data)
        if not any((d / "assets").iterdir()):
            (d / "assets").rmdir()
        m = r["meta"] or {}
        title = r["title"] or m.get("title") or re.sub(r"\.(pdf|md)$", "", r["file"])
        url = m.get("origin_url") or m.get("source_url") or (arxiv_of(src) if suffix == ".pdf" and src.exists() else None)
        meta = {
            "slug": slug, "title": title, "kind": kind, "source_url": url, "original_filename": r["file"],
            "published_at": m.get("published_at"), "author": m.get("author"), "added": str(r["created"]),
            "pages": pages_of(src) if suffix == ".pdf" and src.exists() else None,
            "converted_by": "negentropy-perceives（旧库导出）" if suffix == ".pdf" else "旧库导出",
            "chars": len(md), "images": len({n for _, n in refs}), "images_missing": missing,
            "sha256": {"source": sha(src.read_bytes()) if src.exists() else None, "doc": sha((d / "doc.md").read_bytes())},
            "legacy": {"doc_id": r["id"], "status": r["status"], "file_hash": r["hash"], "score": r["score"], "wiki": r["wiki"]},
        }
        (d / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")
        print(f"{slug:<48} {len(md):>8} 字符  图 {meta['images']:>3}  缺 {len(missing)}  页 {meta['pages'] or '-'}")


def verify():
    """跟数据库逐项对数：字符数、原件大小和哈希、图片数和总字节数。查库只用一条语句。"""
    rows = {r["id"][:8]: r for r in json.loads(psql("""select json_agg(json_build_object('id',d.id,'n',length(d.markdown_content),'hash',d.file_hash,
      'size',(select size from negentropy.blob_objects b where b.key = replace(d.content_uri,'pgblob://','')),
      'imgs',(select coalesce(json_object_agg(regexp_replace(b.key,'^.*/',''),size),'{}'::json) from negentropy.blob_objects b where b.key like '%/derived/'||d.id||'/assets/%')))
      from negentropy.knowledge_documents d;\n"""))}
    bad, note, chars, imgs, pdfs = [], [], 0, 0, 0
    for short, (slug, kind, base) in DOCS.items():
        d, row = base / slug, rows[short]
        meta, text = json.loads((d / "meta.json").read_text()), (d / "doc.md").read_text()
        if "/api/documents/" in text:
            bad.append(f"{slug}：还有旧图链")
        for name in set(re.findall(r"""(?:src=["']|\]\()assets/([^\s"')>?#]+)""", text)):
            if not (d / "assets" / name).is_file():
                bad.append(f"{slug}：缺图 {name}")
        if meta["chars"] != row["n"]:
            bad.append(f"{slug}：字符数 {meta['chars']} ≠ 库里 {row['n']}")
        src = next((d / n for n in ("source.pdf", "source.md") if (d / n).exists()), None)
        if src is None and row["size"]:
            bad.append(f"{slug}：库里有原件，没导出来")
        elif src is None:
            note.append(slug)
        elif src.stat().st_size != row["size"] or sha(src.read_bytes()) != row["hash"]:
            bad.append(f"{slug}：原件大小或哈希和库里不一致")
        mine = list((d / "assets").glob("*")) if (d / "assets").is_dir() else []
        size = {f.name: f.stat().st_size for f in mine}
        off = [n for n, want in row["imgs"].items() if size.get(n) != want]
        if off:
            bad.append(f"{slug}：{len(off)} 张图没导出来或字节数不一致：{off[:5]}")
        if base is CORPUS:
            chars, imgs, pdfs = chars + meta["chars"], imgs + len(mine), pdfs + bool(src and src.suffix == ".pdf")
    print(f"corpus：{sum(b is CORPUS for *_, b in DOCS.values())} 篇，{chars:,} 字符，{imgs} 个图片文件，{pdfs} 个 PDF")
    print("库里本来就没有原件、只有正文的：" + "、".join(note))
    print("\n".join("问题：" + b for b in bad) or "核对通过，没有问题")
    return 1 if bad else 0


if __name__ == "__main__":
    if "--verify" not in sys.argv:
        export()
    sys.exit(verify())
