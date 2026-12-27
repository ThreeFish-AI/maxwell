"""找论文，查一篇论文的版本、撤稿和引用关系。都不用登录。

  papers.py "agent memory" [--days 30] [-n 15]      近期论文：Hugging Face 论文搜索加 arXiv 搜索页，合并去重，按日期倒排
  papers.py --about 2609.14858v1 [更多编号或 DOI]     最新是 v 几、撤稿没有、正式发表在哪，末尾是 IEEE 格式的参考文献
  papers.py --links 2609.14858 [-n 10] [--days 30]   它引了谁、谁引了它；给了 --days 就只列这些天里新引用它的
"""
import argparse, concurrent.futures as cf, datetime as dt, html, json, pathlib, re, sys, time, urllib.error, urllib.parse

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import web

ARXIV = re.compile(r"(?:https?://arxiv\.org/(?:abs|pdf|html)/|arxiv:)?(\d{4}\.\d{4,5}|[a-z-]+(?:\.[a-z]{2})?/\d{7})(?:v([1-9]\d{0,2}))?(?:\.pdf)?", re.I)
DOI = re.compile(r"(?:https?://(?:dx\.)?doi\.org/|doi:\s*)?(10\.\d{4,9}/[^\s\"'<>\\{}|^`]{1,200})", re.I)
quote = urllib.parse.quote


def get(url, timeout=40, accept="*/*"):
    return web.get(url, timeout, accept=accept).decode("utf-8", "replace")


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def why(e):
    if isinstance(e, urllib.error.HTTPError):
        e.close()
        return {404: "没有这一篇", 429: "429 限流"}.get(e.code, f"HTTP {e.code}")
    return str(e)[:80] or type(e).__name__


def hugging(q, days):
    out = []
    for x in json.loads(get("https://huggingface.co/api/papers/search?" + urllib.parse.urlencode({"q": q, "limit": 100}))):
        p = x.get("paper", x)
        out.append((p["id"], p["publishedAt"][:10], p["title"], p.get("summary", ""), p.get("upvotes", 0)))
    return out


def arxiv(q, days):
    """用搜索页，不用 API：API 常回 429。日期取首次提交日。超过一年的按起止日期搜。"""
    words, today = f'"{q}"' if " " in q else q, dt.date.today()
    span = {"date-filter_by": "past_12"} if days <= 365 else {"date-filter_by": "date_range", "date-from_date": str(today - dt.timedelta(days=days)), "date-to_date": str(today + dt.timedelta(days=1))}
    page = get("https://arxiv.org/search/advanced?" + urllib.parse.urlencode({
        "advanced": "", "terms-0-operator": "AND", "terms-0-term": words, "terms-0-field": "abstract", **span,
        "date-date_type": "submitted_date_first", "abstracts": "show", "size": 100, "order": "-submitted_date"}))
    out = []
    for item in re.split(r'<li class="arxiv-result">', page)[1:]:
        pid = re.search(r"arxiv\.org/abs/(\d{4}\.\d{4,5})", item)
        title = re.search(r'<p class="title[^"]*">(.*?)</p>', item, re.S)
        body = re.search(r'<span class="abstract-full[^"]*"[^>]*>(.*?)<a', item, re.S)
        when = re.search(r"v1</span>\s*submitted\s*(\d{1,2} \w+, \d{4})", item) or re.search(r"Submitted</span>\s*(\d{1,2} \w+, \d{4})", item)  # 改过版的，前一个日期是最新版的
        clean = lambda m: text(m.group(1)) if m else ""
        if pid and when:
            out.append((pid.group(1), dt.datetime.strptime(when.group(1), "%d %B, %Y").strftime("%Y-%m-%d"), clean(title), clean(body), 0))
    return out


def search(q, days, n):
    cut, found, bad = (dt.date.today() - dt.timedelta(days=days)).isoformat(), {}, []
    with cf.ThreadPoolExecutor(2) as ex:
        for name, job in {"Hugging Face": ex.submit(hugging, q, days), "arXiv": ex.submit(arxiv, q, days)}.items():
            try:
                for pid, day, title, about, up in job.result():
                    old = found.get(pid) or (day, title, about, up)
                    found[pid] = (min(day, old[0]), title, about, max(up, old[3]))
            except Exception as e:
                bad.append(f"{name}（{str(e)[:80]}）")
    rows = sorted(((k, v) for k, v in found.items() if v[0] >= cut), key=lambda x: x[1][0], reverse=True)
    print(f"「{q}」最近 {days} 天 {len(rows)} 篇" + (f"，列前 {n} 篇" if len(rows) > n else ""))
    for pid, (day, title, about, up) in rows[:n]:
        about = re.sub(r"\s+", " ", about)[:280]
        print(f"- {title} | {day} | {up} 赞 | https://arxiv.org/abs/{pid}\n  {about}")
    if bad:
        print("没读到：" + "、".join(bad))
    return 1 if len(bad) == 2 else 0


# ---- 一篇论文的身份：编号、版本、撤稿、IEEE

def parse_id(s):
    """认 arXiv 编号（可带 v 几）、DOI 和它们的网址，返回（arxiv 或 doi, 编号, 版本或 0）。认不出就报错，不往网址里拼。"""
    m = ARXIV.fullmatch(s.strip())
    if m:
        return "arxiv", m[1], int(m[2] or 0)
    m = DOI.fullmatch(s.strip())
    if not m:
        raise ValueError(f"认不出的编号：{s[:60]!r}")
    own = re.fullmatch(r"10\.48550/arxiv\.(.+)", m[1], re.I)  # arXiv 自己发的 DOI
    return parse_id(own[1]) if own else ("doi", m[1], 0)


def parse_abs(page):
    """arXiv 摘要页。作者以这里为准。"""
    meta = lambda k: [html.unescape(x) for x in re.findall(rf'<meta name="{k}" content="([^"]*)"', page)]
    cell = lambda k: text((re.search(rf'<td class="tablecell {k}">(.*?)</td>', page, re.S) or [0, ""])[1])
    hist = (re.search(r'<div class="submission-history">(.*?)</div>', page, re.S) or [0, ""])[1]
    vers = [(int(v), dt.datetime.strptime(d, "%d %b %Y").date(), bool(w)) for v, d, w in re.findall(
        r"\[v(\d+)\](?:</a>)?</strong>\s*\w{3}, (\d{1,2} \w{3} \d{4})[^<]*(<em>\(withdrawn\)</em>)?", hist)]
    if not (meta("citation_title") and meta("citation_author") and vers):
        raise ValueError("摘要页的格式变了，没认出标题、作者或版本")
    return {"title": text(meta("citation_title")[0]), "authors": meta("citation_author"), "vers": vers, "note": cell("comments mathjax"),
            "doi": (meta("citation_doi") or [""])[0], "jref": cell("jref")}


def short(name):
    """「Gomez, Aidan N.」写成「A. N. Gomez」；团队名原样，摘要页会把 Gemini Team 拆成「Team, Gemini」。"""
    last, _, first = name.partition(", ")
    if not first or last.lower() in ("team", "collaboration", "consortium", "group", "lab", "project"):
        return f"{first} {last}".strip()
    return " ".join("-".join(x[0].upper() + "." for x in w.split("-") if x) for w in first.split()) + " " + last


def ieee(p, pid, version):
    a = [short(x) for x in p["authors"]]
    who = a[0] + " *et al.*" if len(a) > 6 else a[0] if len(a) == 1 else f"{a[0]} and {a[1]}" if len(a) == 2 else ", ".join(a[:-1]) + ", and " + a[-1]
    return f'{who}, "{p["title"]}{"" if p["title"][-1] in "?!" else ","}" arXiv:{pid}v{version}, {p["vers"][0][1].year}.'


def doi_ieee(doi):
    """doi.org 自己就能按 IEEE 排好，期刊、卷期、页码都有。"""
    s = text(get("https://doi.org/" + quote(doi, safe="/"), accept="text/x-bibliography; style=ieee; locale=en-US"))
    s = re.sub(r"^\[1\]\s*", "", s).replace("“", '"').replace("”", '"')
    if '"' not in s or len(s) > 1500:
        raise ValueError("doi.org 没给出引用格式")
    s = re.sub(r'([,?!]" )([^\d,"*][^,"]*)', r"\1*\2*", s, count=1)  # 刊名斜体
    return re.sub(r"(?<!\*)et al\.", "*et al.*", s)


def doi_updates(doi):
    """出版方登记的撤稿和更正。查的是 Crossref，里面并了 Retraction Watch 的数据。"""
    kinds = {"retraction": "已撤稿", "partial_retraction": "部分撤稿", "withdrawal": "已撤稿", "removal": "已撤下", "expression_of_concern": "期刊声明存疑"}
    ups = json.loads(get("https://api.crossref.org/works/" + quote(doi, safe="")))["message"].get("updated-by") or []
    return sorted({f'{kinds.get(u.get("type"), "有更正")}（{(u.get("updated") or {}).get("date-time", "")[:10]}）' for u in ups})


def about(ids):
    refs, bad = [], []
    for i, raw in enumerate(ids):
        try:
            kind, pid, want = parse_id(raw)
            if i: time.sleep(1)  # arXiv 请自动程序慢点来
            published = pid if kind == "doi" else ""
            if kind == "arxiv":
                p = parse_abs(get("https://arxiv.org/abs/" + pid))
                (last, day, gone), first = p["vers"][-1], p["vers"][0][1]
                if want > last:
                    raise ValueError(f"没有 v{want}，最新是 v{last}")
                print(f'{p["title"]} | https://arxiv.org/abs/{pid}\n  最新 v{last}（{day}），首次提交 {first}' + (f"。你给的是 v{want}，已经旧了" if 0 < want < last else ""))
                print("  已撤稿：" + (p["note"] or "没写原因") if gone else "  arXiv 上没有撤稿")
                if p["jref"]: print("  期刊信息：" + p["jref"])
                refs.append(ieee(p, pid, want or last))
                published = p["doi"]
            if published:
                line = doi_ieee(published)
                cut = re.match(r'[^"]*"(.+?)[,.?!]?"', line)
                if kind == "arxiv" and cut and p["title"].lower().startswith(cut[1].lower() + ":"):
                    line = line.replace(cut[1], p["title"], 1)  # 出版方把副标题登记在别处，doi.org 会漏掉
                if kind == "doi": refs.append(line)
                print(("  正式发表：" if kind == "arxiv" else "") + line)
                try:
                    print("  出版方登记：" + ("、".join(doi_updates(published)) or "没有撤稿或更正"))
                except Exception as e:
                    print(f"  撤稿没查到：Crossref（{why(e)}）")
        except Exception as e:
            bad.append(f"{raw[:60]}（{why(e)}）")
    if refs:
        print("\n参考文献（IEEE）：")
        for n, r in enumerate(refs, 1):
            print(f'<a id="ref{n}"></a>[{n}] {r}')
    if bad:
        print("没读到：" + "、".join(bad))
    return 1 if bad else 0


# ---- 引用关系：OpenAlex 为主。Semantic Scholar 不带 key 时 20 次请求只成了 2 次，只当备用

def openalex(kind, pid, n, days):
    base = "https://api.openalex.org/works"
    doi = "10.48550/arxiv." + pid if kind == "arxiv" else pid
    try:
        w = json.loads(get(f"{base}/doi:{quote(doi, safe='/')}?select=id,display_name,cited_by_count,referenced_works_count"))
    except urllib.error.HTTPError as e:
        if e.code != 404 or kind != "arxiv": raise
        hit = json.loads(get(base + "?" + urllib.parse.urlencode({"filter": "ids.arxiv:" + pid, "select": "id,display_name,cited_by_count,referenced_works_count"})))["results"]
        if not hit: raise
        w = hit[0]
    wid = w["id"].rsplit("/", 1)[-1]
    if not re.fullmatch(r"W\d+", wid): raise ValueError("OpenAlex 的编号认不出")

    def ask(cond, sort):
        d = json.loads(get(base + "?" + urllib.parse.urlencode({"filter": cond, "sort": sort, "per-page": n, "select": "display_name,publication_date,cited_by_count,ids,doi"})))
        return d["meta"]["count"], [(text(x["display_name"]) or "无标题", x["publication_date"] or "日期不详", x["cited_by_count"], x["ids"].get("arxiv") or x["doi"] or x["ids"]["openalex"]) for x in d["results"]]
    since = f",from_publication_date:{dt.date.today() - dt.timedelta(days=days)}" if days else ""
    new, citing = ask(f"cites:{wid}{since}", "publication_date:desc" if days else "cited_by_count:desc")
    refs = [] if days else ask(f"cited_by:{wid}", "cited_by_count:desc")[1]
    return {"title": w["display_name"], "cited": w["cited_by_count"], "refs": w["referenced_works_count"], "new": new, "citing": citing, "list": refs}


def semantic(kind, pid, n, days):
    sub = [f"{side}.{f}" for side in ("citations", "references") for f in ("title", "publicationDate", "year", "citationCount", "externalIds")]
    url = "https://api.semanticscholar.org/graph/v1/paper/" + quote(("ARXIV:" if kind == "arxiv" else "DOI:") + pid, safe=":/") + "?" + urllib.parse.urlencode(
        {"fields": ",".join(["title", "citationCount", "referenceCount", *sub])})
    for wait in (3, 8, None):
        try:
            d = json.loads(get(url))
            break
        except urllib.error.HTTPError as e:
            if e.code != 429 or wait is None: raise
            e.close()
            time.sleep(wait)

    def rows(side):
        out = []
        for x in d.get(side) or []:
            ext = x.get("externalIds") or {}
            link = "https://arxiv.org/abs/" + ext["ArXiv"] if ext.get("ArXiv") else "https://doi.org/" + ext["DOI"] if ext.get("DOI") else "没有链接"
            out.append((x.get("title") or "无标题", x.get("publicationDate") or str(x.get("year") or "日期不详"), x.get("citationCount") or 0, link))
        return sorted(out, key=lambda r: -r[2])
    citing = rows("citations")
    if days:
        cut = (dt.date.today() - dt.timedelta(days=days)).isoformat()
        citing = sorted((r for r in citing if len(r[1]) == 10 and r[1] >= cut), key=lambda r: r[1], reverse=True)
    return {"title": d["title"], "cited": d["citationCount"], "refs": d["referenceCount"], "new": len(citing), "citing": citing[:n], "list": [] if days else rows("references")[:n]}


def links(raw, n, days):
    kind, pid, _ = parse_id(raw)
    bad = []
    for name, ask in (("OpenAlex", openalex), ("Semantic Scholar", semantic)):
        try:
            d = ask(kind, pid, n, days)
            break
        except Exception as e:
            bad.append(f"{name}（{why(e)}）")
    else:
        print("没读到：" + "、".join(bad))
        return 1
    show = lambda rows: [print(f"- {t} | {day} | 被引 {c:,} | {u}") for t, day, c, u in rows]
    print(f'{d["title"]}：被引 {d["cited"]:,} 次，{"引了 " + format(d["refs"], ",") + " 篇" if d["refs"] else "参考文献没收录"}。来源 {name}' + ("；没读到 " + "、".join(bad) if bad else ""))
    if days:
        print(f'\n最近 {days} 天新引用它的 {d["new"]:,} 篇，按日期倒排' + (f"，列前 {n} 篇" if d["new"] > n else ""))
        show(d["citing"])
    else:
        print("\n谁引了它，按被引次数排：" if d["citing"] else "\n还没收录到引用它的论文。新论文常见，不等于没人引")
        show(d["citing"])
        print("\n它引了谁，按被引次数排：" if d["list"] else "\n没收录它的参考文献，去原文末尾看")
        show(d["list"])
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("query", nargs="?"); p.add_argument("--about", nargs="+", metavar="编号"); p.add_argument("--links", metavar="编号")
    p.add_argument("--days", type=int); p.add_argument("-n", type=int)
    a = p.parse_args()
    if sum(map(bool, (a.query, a.about, a.links))) != 1:
        p.error("给一组关键词，或者 --about、--links 选一个")
    if a.days is not None and not 0 < a.days <= 3650 or a.n is not None and not 0 < a.n <= 100:
        p.error("--days 在 1 到 3650，-n 在 1 到 100")
    try:
        sys.exit(about(a.about) if a.about else links(a.links, a.n or 10, a.days) if a.links else search(a.query, a.days or 30, a.n or 15))
    except ValueError as e:
        sys.exit(f"没做成：{e}")
