"""把白名单里的文章从语料库取出来，排成网站发布脚本能读的文章目录。白名单外的一篇都不带。

白名单 wiki.json 的 docs 里，每条写一样：license 是许可，写了才放全文；summary 是摘要，写了就只放摘要和原文链接。两样都没有就停。
"""
import json, pathlib, re, shutil, sys

sys.path[:0] = [str(pathlib.Path(__file__).resolve().parents[2] / p) for p in ("internalization/scripts", "perception/scripts")]
from intake import picture

TAIL = re.compile(r"\n+# 补页（转换时丢了[^\n]*\n.*", re.S)  # 补在末尾的 PDF 原样文字给检索用，不上线
KEEP = ("author_name", "author_url", "source_url", "published_at")
CODE = re.compile(r"(?<!`)(`+)(?!`)[^\n]*?(?<!`)\1(?!`)")  # 行内代码里的字原样显示，查写法前先拿掉
ODD = (  # 摘要只许段落、行内链接、强调和行内代码，下面这些停下
    ("表格", r"^\s*\||^(?=.*\|)(?=.*-)[|: -]+$"), ("带括号的网址", r"\]\([^)]*\("), ("反斜杠转义", r"\\[!-/:-@\[-`{-~]|\\$"), ("<网址>", r"<(?:[A-Za-z][A-Za-z0-9+.-]*:|[^<>\s@]+@)[^<>\s]*>"),
    ("HTML", r"</?[A-Za-z][A-Za-z0-9-]*(?:\s[^<>]*)?/?>|<!--"), ("图片", r"!\["), ("引用式链接", r"^ {0,3}\[[^\]\n]+\]:"), ("标题", r"^ {0,3}(?:#{1,6}(?:\s|$)|(?:=+|-+)\s*$)"),
    ("列表", r"^ {0,3}(?:[-*+]|\d{1,9}[.)])\s"), ("引用", r"^ {0,3}>"), ("代码块", r"^ {0,3}(?:```|~~~)|(?:\A|\n\n)(?: {4}|\t)"))


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(data, ensure_ascii=False))


def odd(summary):
    """摘要里用了哪种不收的写法，没有回空串。"""
    text = CODE.sub("", summary); return next((kind for kind, pattern in ODD if re.search(pattern, text, re.M)), "")


def whole(d, corpus, out):
    """全文，连用到的图。"""
    home, key, used = corpus / d["corpus"], d["document_id"], set()
    def local(m):  # 正文是从网上收来的，路径不能信：只认这一篇 assets/ 里的，还得真是图片
        f = (home / m[2]).resolve()
        if not f.is_relative_to((home / "assets").resolve()): raise SystemExit(f"{d['corpus']} 引用的图不在它自己的 assets/ 里：{m[2]}")
        if not f.is_file(): raise SystemExit(f"{d['corpus']} 引用的图不在：{m[2]}")
        if not (kind := picture(f.read_bytes())): raise SystemExit(f"{d['corpus']} 引用的不是图片：{m[2]}")
        if kind == ".svg" or f.suffix.lower() == ".svg": raise SystemExit(f"{d['corpus']} 引用了 SVG：{m[2]}。SVG 能带脚本，不上站，先转成 PNG")
        used.add(f); return f"{m[1]}/assets/{key}/{f.name}{m[3]}"
    body = TAIL.sub("\n", (home / "doc.md").read_text())
    body = re.sub(r"(!\[[^\]]*\]\()(assets/[^)\s]+)([)\s])", local, body); body = re.sub(r'(<img[^>]+src=")(assets/[^"]+)(")', local, body)
    for f in used:
        (out / "assets" / key).mkdir(parents=True, exist_ok=True); shutil.copy2(f, out / "assets" / key / f.name)
    return body


def article(d, corpus, out):
    body = f"# {d['title']}\n\n{d['summary']}\n\n[读原文]({d['source_url']})" if d.get("summary") else whole(d, corpus, out)
    head = {"title": d["title"], "sidebar_position": d["position"], "id": d["entry_id"], "document_id": d["document_id"], "source_file": d["path"].rsplit("/", 1)[1], **{k: d[k] for k in KEEP if d.get(k)}}
    (out / (d["path"] + ".md")).write_text("---\n" + "\n".join(f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in head.items()) + "\n---\n" + body.strip("\n") + "\n")


def build(data, corpus, out):
    """data 里放 wiki.json 和 graph.json。返回篇数；少一篇、少一张图都停。"""
    site, g = (json.loads((data / n).read_text()) for n in ("wiki.json", "graph.json"))
    if bad := [d["corpus"] for d in site["docs"] if not (d.get("license") or d.get("summary") and d.get("source_url"))]: raise SystemExit(f"wiki.json 里这 {len(bad)} 条没写许可 license，也没写摘要 summary 和原文网址，先补上：{'、'.join(bad)}")
    if bad := [f"{d['corpus']}（用了{kind}）" for d in site["docs"] if d.get("summary") and (kind := odd(d["summary"]))]: raise SystemExit(f"wiki.json 里这几条摘要有不收的写法，只许段落、行内链接、强调和代码：{'、'.join(bad)}")
    write(out / "_publication_.json", {"name": "Wiki", "theme": "docs", "description": None, "published_at": "2026-09-24T14:49:01Z", **site["pub"]})
    for d in site["dirs"]: write(out / d["path"] / "_category_.json", {k: d[k] for k in ("label", "position")})
    for d in site["docs"]: article(d, corpus, out)
    write(out / "graph.json", {"publication_id": site["pub"]["id"], "version": g["version"], "status": "ok", "nodes": g["nodes"], "edges": g["edges"], "truncated": g["truncated"], "total_entities": g["totalEntities"], "corpus_ids": []})
    return len(site["docs"])
