"""本地语料库：建索引、检索、看原文、核对引用。只用标准库；索引是一个 SQLite 文件，随时可以重建。

  kb.py index                                重建索引（几秒）
  kb.py status                               有多少篇、索引多旧
  kb.py search "中文词 中文词" "english terms"   两种语言各给一组词，结果交替合并
        [-k 5] [--src corpus|research|issue] [--doc 文件夹名或编号]
  kb.py show 123 [--around 1]                看某一段全文，前后各带几段
  kb.py cite 草稿.md [--render]               核对草稿里的引用；--render 输出换好链接的成稿。当前目录没有这份草稿就从家目录算起
        认四种标记：[k123]、[网页链接]、[路径:行] 或 [路径:行-行]、[钉了 40 位提交号、带 #L行 的 GitHub 链接]。后两种的原话要在那几行里
  kb.py cite [.temp/quotes.md] --changed origin/main [--skip '通配' ...]
                                             在仓库里跑：这次改动新加、改过的后两种，交活单里都要有一条带原话的，路径从仓库根算；--skip 按文件或链接放过整批搬来的，和按约定不打开、没法查的
"""
import argparse, collections, datetime as dt, fnmatch, hashlib, html, json, math, os, pathlib, re, sqlite3, subprocess, sys, unicodedata, urllib.parse

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import web

HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or pathlib.Path(__file__).resolve().parents[3])  # Bot 的家目录，按脚本自己的位置算，目录改名不受影响
CORPUS, DATA = HOME / "corpus", HOME / "data"
DB = DATA / "index/kb.sqlite"
BOOK = "docs/.agents/issue.md"  # 踩坑记录；精读在 docs/research/。都读家目录里现在的文件
REPO = HOME / "data/repos/maxwell.git"  # 推送脚本的本地仓库，只用它认链接钉到哪个提交
WEB = "https://github.com/ThreeFish-AI/maxwell/blob"
UNSURE = "精读和踩坑记录没法确认推没推（没有同步仓库），链接指到 main"
SIZE = 1400  # 一段的目标字符数
WEAK = 0.47  # 最好的一段按词的分量只盖住这么多，就提示偏弱。40 题实测：没答案的 10 题有 9 题在线下，有答案的 30 题有 7 题也在线下，所以只提示、不下结论
CJK = r"㐀-䶿一-鿿豈-﫿"
STOP = set("a an and are as at be by for from how in into is it its of on or that the their this to what when where which who why with".split())


def grams(text):
    """中文切成相邻两字，英文和数字原样留给 FTS5 的 porter 分词。"""
    def cut(m):
        s = m.group(0)
        return " " + " ".join(s[i:i + 2] for i in range(len(s) - 1)) + " " if len(s) > 1 else f" {s} "
    return re.sub(f"[{CJK}]+", cut, text)


def split(md, title):
    """按标题切段，太长的再按段落切。返回 (标题路径, 正文)。"""
    path, buf, fence = [], [], False
    def flush():
        text = "\n".join(buf).strip()
        buf.clear()
        while text:
            head = " > ".join(p for p in path if p)
            if len(text) <= SIZE * 1.4:
                yield head, text
                return
            at = max(text.rfind(s, SIZE // 2, SIZE) for s in ("\n\n", "\n", "。", ". "))
            at = at + 1 if at > 0 else SIZE
            yield head, text[:at].strip()
            text = text[at:].strip()
    for line in md.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        m = None if fence else re.match(r"(#{1,6})\s+(.+)", line)
        if m:
            yield from flush()
            level = len(m.group(1))
            name = re.sub(r"[*_`#]+", "", m.group(2)).strip()
            del path[level - 1:]
            path += [""] * (level - 1 - len(path)) + [name]
        else:
            buf.append(line)
    yield from flush()


def merge(pieces, small=220):
    """不足两百来字的碎段并进后一段，把标题留在正文里，免得一句话单独成段。"""
    held = None
    for head, text in pieces:
        if held:
            head, text = head, f"{held[0].split(' > ')[-1]}\n{held[1]}\n\n{text}"
            held = None
        if len(text) < small:
            held = (head, text)
        else:
            yield head, text
    if held:
        yield held


# ---------- 对页码 ----------

def tokens(text):
    text = unicodedata.normalize("NFKC", html.unescape(text)).replace("\u00ad", "")
    text = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1\2", text).lower()
    return re.findall(r"[a-z0-9]+|[\u3400-\u9fff]", text)


def shingles(ts, n=8):
    return list(zip(*(ts[i:] for i in range(n))))


def untag(md):
    """去掉图片和真的 HTML 标签。正文里的「i < n」不能当标签，不然会把后面一大段吞掉。"""
    return re.sub(r"!\[[^\]\n]*\]\([^)\n]*\)|</?[a-zA-Z][^<>\n]{0,400}>", " ", md)


def poppler(*cmd, **more):
    """pdftotext、pdftoppm 这些打开外来 PDF 的程序：只给 PATH 和 LANG，别的环境变量都不带。"""
    return subprocess.run(cmd, env={k: os.environ[k] for k in ("PATH", "LANG") if k in os.environ}, **more)


def pdf_pages(pdf):
    """PDF 每页的原样文字。第一次抽出来后存成同目录的 source.txt，页之间是换页符。"""
    txt = pdf.with_suffix(".txt")
    if not txt.exists() or txt.stat().st_mtime < pdf.stat().st_mtime:
        poppler("pdftotext", "-enc", "UTF-8", str(pdf), str(txt), check=True)
    return txt.read_text(errors="replace").removesuffix("\f").split("\f")


def scanned(pages):
    """一半以上的页没有文字层，就是扫描版：没有原文可比，逐页核对对它不起作用。"""
    return sum(len(bare(p)) < 40 for p in pages) * 2 > len(pages)


def page_finder(pdf):
    """给一段正文，返回它在 PDF 的第几页（对不上就是 None）。"""
    if not pdf.exists():
        return lambda text: None
    where = {}
    for n, text in enumerate(pdf_pages(pdf), 1):
        for g in shingles(tokens(text), 6):
            where.setdefault(g, n)
    def find(text):
        votes = collections.Counter(where[g] for g in shingles(tokens(untag(text)), 6)[::3] if g in where)
        return votes.most_common(1)[0][0] if votes else None
    return find


def commit():
    """链接钉到哪个提交：上次跟 GitHub 同步到的那个（refs/sync/base）；没有就指到 main。"""
    try:
        return subprocess.run(["git", "--git-dir", str(REPO), "rev-parse", "--verify", "--quiet", "refs/sync/base^{commit}"], capture_output=True, check=True).stdout.decode().strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "main"


def notes():
    """精读和踩坑记录：{家目录里的路径: 文件}。软链不跟。"""
    got = {f.relative_to(HOME).as_posix(): f for f in [*(HOME / "docs/research").rglob("*.md"), HOME / BOOK] if f.is_file() and not f.is_symlink()}
    return dict(sorted(got.items()))


def fingerprint():
    """这些文件现在的样子。增删改、换成更早时间的版本，都会变。"""
    h = hashlib.sha256()
    for name, f in notes().items():
        h.update(name.encode() + b"\0" + hashlib.sha256(f.read_bytes()).digest())
    return h.hexdigest()


def blocks(issues):
    """踩坑记录按条拆开。"""
    return re.split(r"(?m)^(?=## I-\d+)", issues)[1:]


def entry(block):
    """拿来比的一条：下一条前面的空行、分隔线和锚点落在这条末尾，不算它的。"""
    lines = block.split("\n")
    while lines and re.fullmatch(r"\s*(?:-{3,}|<a\s[^>]*></a>)?\s*", lines[-1]): lines.pop()
    return "\n".join(lines)


def unpushed(head):
    """链接钉的那个提交里没有、或内容不一样的精读和踩坑记录，回它们的链接。没有同步仓库时没法比，回 None。"""
    if head == "main": return None
    git = lambda *a: subprocess.run(["git", "--git-dir", str(REPO), *a], capture_output=True, check=True).stdout
    listed = git("ls-tree", "-r", "-z", head, "--", "docs/research", BOOK).split(b"\0")
    there = {name.decode(): meta.split()[2].decode() for meta, name in (line.split(b"\t", 1) for line in listed if line)}
    gone = []
    for name, f in notes().items():
        data = f.read_bytes()
        if there.get(name) == hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest(): continue  # git 给这份内容的编号
        if name != BOOK: gone.append(f"{WEB}/{head}/{name}"); continue
        then = set(map(entry, blocks(git("cat-file", "blob", there[name]).decode("utf-8", "replace")))) if name in there else set()
        gone += [f"{WEB}/{head}/{BOOK}#{re.match(r'## (I-[0-9]+)', b)[1]}" for b in blocks(data.decode("utf-8", "replace")) if entry(b) not in then]  # 踩坑记录一条一条比
    return gone


def front(text):
    """拆开 YAML 头，只取标题、简介和日期。"""
    m = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
    if not m:
        return {}, text
    got = {k: v.strip("\"' ") for k, v in re.findall(r"^\s*(title|description|as-of|date):\s*(.+)$", m.group(1), re.M)}
    return got, text[m.end():]


def sources(head=None):
    """产出 (来源, 编号, 标题, 链接, 日期, 正文, 找页码的函数)。语料库、精读和经验都读家目录里的文件。"""
    bodiless = []  # 只放了元数据和摘要的书
    for meta in sorted(CORPUS.glob("*/meta.json")):
        if not (meta.parent / "doc.md").exists():
            bodiless.append(meta.parent.name)
            continue
        m = json.loads(meta.read_text())
        yield ("corpus", m["slug"], m["title"], m.get("source_url") or "", m.get("published_at") or "",
               (meta.parent / "doc.md").read_text(), page_finder(meta.parent / "source.pdf"))
    if bodiless:
        print(f"没有正文 doc.md，没进索引：{'、'.join(bodiless)}", file=sys.stderr)
    head, files, none = head or commit(), notes(), lambda text: None
    for what, here in (("docs/research，精读", any(n != BOOK for n in files)), (f"{BOOK}，踩坑记录", BOOK in files)):
        if not here: print(f"家目录里没有 {what}没进索引", file=sys.stderr)
    files = {name: f.read_text("utf-8", "replace") for name, f in files.items()}
    issues = files.pop(BOOK, "")
    for name in files:
        info, text = front(files[name])
        h1 = re.search(r"^#\s+(.+)", re.sub(r"^```.*?^```", "", text, flags=re.S | re.M), re.M)
        title = info.get("title") or (re.sub(r"[*_`]+", "", h1.group(1)).strip() if h1 else pathlib.Path(name).stem)
        text = f"{info.get('description', '')}\n\n{text}"
        yield "research", pathlib.Path(name).stem, title, f"{WEB}/{head}/{name}", info.get("as-of") or info.get("date") or "", text, none
    for block in blocks(issues):
        title = re.sub(r"[*_`]+", "", block.splitlines()[0][3:]).strip()
        num = re.match(r"I-\d+", title).group(0)
        yield "issue", num, title, f"{WEB}/{head}/{BOOK}#{num}", "", block, none


def index():
    DB.parent.mkdir(parents=True, exist_ok=True)
    seen, head = fingerprint(), commit()  # 建到一半又改了，下次 status 会说旧了
    tmp = DB.with_suffix(".new")
    tmp.unlink(missing_ok=True)
    con = sqlite3.connect(tmp)
    con.executescript("""create table chunk(id integer primary key, src text, doc text, title text, url text, date text, heading text, ord int, page int, body text);
      create virtual table fts using fts5(title, heading, body, content='', tokenize='porter unicode61 remove_diacritics 2');
      create table info(k text primary key, v text);""")
    n, docs = 0, collections.Counter()
    for src, doc, title, url, date, text, find in sources(head):
        docs[src] += 1
        for ord_, (heading, body) in enumerate(merge(split(text, title))):
            n += 1
            con.execute("insert into chunk values(?,?,?,?,?,?,?,?,?,?)", (n, src, doc, title, url, date, heading, ord_, find(body), body))
            con.execute("insert into fts(rowid,title,heading,body) values(?,?,?,?)", (n, grams(title), grams(heading), grams(html.unescape(body))))
    gone = unpushed(head)
    con.executemany("insert into info values(?,?)", [("built", dt.datetime.now().isoformat(timespec="seconds")), ("docs", json.dumps(docs)), ("chunks", str(n)), ("repo", head), ("notes", seen), ("unpushed", json.dumps(gone))])
    con.commit()
    con.close()
    tmp.replace(DB)
    print(f"索引建好：{dict(docs)}，{n} 段，{DB.stat().st_size / 1e6:.0f} MB，链接指到 {head[:9]}")
    if gone is None: print(UNSURE)
    elif gone: print(f"还没推上去或还没拿回家的 {len(gone)} 条，引用时不给链接：{'、'.join(u.rsplit('#' if '#' in u else '/', 1)[1] for u in gone[:8])}{'……' if len(gone) > 8 else ''}")


def db():
    if not DB.exists():
        raise SystemExit("还没有索引，先跑 kb.py index")
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def lost(con):
    """建索引时比出来的、链接打不开或是旧版的那些；没法比是 None。"""
    got = con.execute("select v from info where k = 'unpushed'").fetchone()
    gone = json.loads(got[0]) if got else []
    return None if gone is None else set(gone)


def mark(r, gone):
    return "〔未推〕" if gone and r["url"] in gone else ""


def terms(text):
    """把一组词变成 FTS5 短语：中文词按相邻两字连成短语，英文去掉虚词。引号里的英文当成一个短语。"""
    out = []
    for quoted, word in re.findall(r'"([^"]+)"|(\S+)', text):
        if quoted:
            out.append((quoted, '"' + grams(quoted).strip().replace('"', "") + '"'))
            continue
        for part in re.findall(f"[{CJK}]+|[A-Za-z0-9][A-Za-z0-9.+#-]*", word):
            if re.match(f"[{CJK}]", part):
                out.append((part, f'"{grams(part).strip()}"' if len(part) > 1 else f'"{part}"*'))
            elif part.lower() not in STOP:
                out.append((part, f'"{part}"'))
    return out


def ranked(con, group, src, doc):
    """按篇排，每篇以最像的一段为准。不截段数：先截前 60 段的话，几本长书就能把别的篇全挤掉。"""
    ts = terms(group)
    if not ts:
        return []
    where, args = "", [" OR ".join(q for _, q in ts)]
    if src:
        where += " and c.src = ?"; args.append(src)
    if doc:
        where += " and c.doc = ?"; args.append(doc)
    rows = con.execute(f"""select c.*, bm25(fts, 3.0, 2.0, 1.0) s from fts join chunk c on c.id = fts.rowid
                           where fts match ?{where} order by s""", args).fetchall()
    best = collections.OrderedDict()
    for r in rows:
        best.setdefault((r["src"], r["doc"]), []).append(r)
    return list(best.items())


def weights(con, ts):
    """每个词的分量：越少见越重。库里一次都没出现过的，分量最大。"""
    n = con.execute("select count(*) from chunk").fetchone()[0]
    df = {t: con.execute("select count(*) from fts where fts match ?", (q,)).fetchone()[0] for t, q in ts}
    return {t: math.log((n + 1) / (d + 0.5)) for t, d in df.items()}, [t for t, d in df.items() if not d]


def hit(con, row, ts):
    """这组词里有哪几个真的在这段里。"""
    return [t for t, q in ts if con.execute("select 1 from fts where fts match ? and rowid = ?", (q, row["id"])).fetchone()]


def search(groups, k, src=None, doc=None):
    con = db()
    lists = [ranked(con, g, src, doc) for g in groups]
    out, seen = [], set()
    for i in range(max(map(len, lists), default=0)):
        for g, rows in zip(groups, lists):
            if i < len(rows) and rows[i][0] not in seen:
                seen.add(rows[i][0])
                out.append((g, *rows[i]))
    return out[:k]


def snippet(body, words, width=260):
    body = re.sub(r"\s+", " ", re.sub(r"<img[^>]*>|!\[[^\]]*\]\([^)]*\)", " ", html.unescape(body))).strip()
    low = body.lower()
    at = min((p for p in (low.find(w) for w in words) if p >= 0), default=0)
    start = max(0, at - 60)
    return ("…" if start else "") + body[start:start + width] + ("…" if start + width < len(body) else "")


def page_note(r):
    return f"（第 {r['page']} 页）" if r["page"] else ""


def cmd_search(a):
    found = search(a.words, a.k, a.src, a.doc)
    if not found:
        print("没有命中。换同义词或上位词再试一次；还没有就直说语料库里没有。")
        return 1
    con, best = db(), 0
    gone = lost(con)
    info = {g: (terms(g), *weights(con, terms(g))) for g in a.words}
    for n, (group, (src, doc), rows) in enumerate(found, 1):
        ts, w, _ = info[group]
        ok = hit(con, rows[0], ts)
        best = max(best, max(sum(w[t] for t in hit(con, r, ts)) for r in rows[:2]) / sum(w.values()))
        when = f"，{rows[0]['date'][:10]}" if rows[0]["date"] else ""
        print(f"{n}. [{src}] {rows[0]['title']}（{doc}{when}）{mark(rows[0], gone)}")
        for r in rows[:2]:
            print(f"   k{r['id']}{page_note(r)} {r['heading'][-90:]}\n      {snippet(r['body'], [x.lower() for x in ok])}")
        print(f"   命中 {len(ok)}/{len(ts)}：{' '.join(ok)}")
    if gone is None and any(src != "corpus" for _, (src, _), _ in found): print(UNSURE)
    never = list(dict.fromkeys(t for _, _, z in info.values() for t in z))
    if never:
        print(f"库里一次都没出现过的词：{'、'.join(never)}")
    if best < WEAK:
        print("命中偏弱。先看没出现过的词是不是这个问题的核心：是，就当库里没有；不是，读完前两篇再下结论。")
    return 0


def cmd_show(a):
    con = db()
    r = con.execute("select * from chunk where id = ?", (int(str(a.id).lstrip("k")),)).fetchone()
    if not r:
        raise SystemExit("没有这一段")
    gone = lost(con)
    print(f"[{r['src']}] {r['title']}（{r['doc']}）{mark(r, gone)}\n{r['url']}\n")
    if gone is None and r["src"] != "corpus": print(UNSURE + "\n")
    for x in con.execute("select * from chunk where src = ? and doc = ? and ord between ? and ? order by ord", (r["src"], r["doc"], r["ord"] - a.around, r["ord"] + a.around)):
        print(f"--- k{x['id']}{page_note(x)} {x['heading']}\n{x['body']}\n")


def cmd_status(a):
    info = dict(db().execute("select k, v from info").fetchall())
    newest = max((p.stat().st_mtime for p in CORPUS.glob("*/doc.md")), default=0)
    head = commit()
    stale = newest > DB.stat().st_mtime or head != info["repo"] or fingerprint() != info.get("notes")
    print(f"{info['docs']}，{info['chunks']} 段，建于 {info['built']}，链接指到 {info['repo'][:9]}（现在是 {head[:9]}）")
    print("索引旧了，先跑 kb.py index" if stale else "索引是新的")


# ---------- 引用核对 ----------

PLACE = r"(?!https?:)(?=[A-Za-z_]|[^\]\n]*[./])[^\[\]\n:「」]+:\d+(?:-\d+)?(?=\](?!\())"  # 路径:行、路径:行-行；[12:30] 这种不算
BLOB = r"https?://(?:www\.)?github\.com/[\w.-]+/[\w.-]+/blob/(?:[^\s()\[\]<>{}\"'`|\\^]|\([^\s()]*\))+?#L\d+(?:C\d+)?(?:-L?\d+(?:C\d+)?)?"  # GitHub 上指到行的链接
TAG = re.compile(rf"\[(k\d+|https?://[^\]\s]+|{PLACE})\]")
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


def norm(text):
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", text, flags=re.S | re.I)
    text = html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"</?(?:p|div|br|li|td|th|tr|h\d)\b[^>]*>", " ", text, flags=re.I)))
    text = re.sub(r"[*_`\\]+", "", text).replace("’", "'").replace("“", '"').replace("”", '"').replace("‐", "-").replace("‑", "-")
    return re.sub(r"\s+", " ", text).lower()


def tight(text):
    return re.sub(r"\s+", "", text)


def bare(text):
    return re.sub(r"[^a-z0-9\u3400-\u9fff]", "", unicodedata.normalize("NFKC", text).lower())


def in_pdf(r, quote, cache={}):
    """引文在 PDF 原文里也有吗。转 Markdown 会转错字，只跟转出来的文字对，错字也能过。没有 PDF 的算有。"""
    pdf = CORPUS / r["doc"] / "source.pdf"
    if r["src"] != "corpus" or not pdf.is_file(): return True
    if pdf not in cache: cache[pdf] = bare("".join(pdf_pages(pdf)))
    return bare(quote) in cache[pdf]


def folded(text):
    """网页的全文和引文都这么压了再比。"""
    return tight(norm(text))


def loose(text):
    """PDF 抽出来的字和引文这么压：连字、全角折回来，空白和断行的连字符去掉。不能走 norm，公式里的 < > 会被当成标签吞掉一大段。"""
    text = unicodedata.normalize("NFKC", text).replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"[\s*_`\\\-\u00ad\u2010\u2011]+", "", text).lower()


def from_pdf(data):
    """链接那头是 PDF：抽出每页的文字。加密的、坏的、扫描版回空。"""
    try: out = poppler("pdftotext", "-enc", "UTF-8", "-", "-", input=data, capture_output=True, check=True, timeout=60).stdout
    except (OSError, subprocess.SubprocessError): return []
    pages = out.decode(errors="replace").removesuffix("\f").split("\f")
    return [] if scanned(pages) else pages


def across(pages, quote):
    """引文跨了两页：上页末尾、下页开头各去掉至多三行（多半是页码、页眉页脚，也可能是正文），接起来有这句。
    回去掉的那几行，接不起来回 None。"""
    rows = [[x.strip() for x in p.split("\n") if x.strip()] for p in pages]
    for a, b in zip(rows, rows[1:]):
        x, y = [loose(t) for t in a], [loose(t) for t in b]
        for i, j in sorted(((i, j) for i in range(min(3, len(a)) + 1) for j in range(min(3, len(b)) + 1)), key=sum):  # 去得越少越好
            if quote in "".join(x[:len(x) - i] + y[j:]): return a[len(a) - i:] + b[:j]


def page(url, cache={}):
    """链接那头的全文和引文要照着压的办法：回 (压好的全文, 压法, PDF 的各页)；没法自动核对回一句给人看的话；打不开回异常。"""
    if url not in cache:
        try:
            data = web.get(url, 25, accept="text/html,*/*")
            if data.startswith(b"%PDF-"):
                pages = from_pdf(data); text = loose("".join(pages))
                cache[url] = (text, loose, pages) if text else "是 PDF，抽不出文字，没法自动核对，要自己打开看"
            else:
                text = norm(data.decode("utf-8", "replace"))
                cache[url] = (tight(text), folded, ()) if len(text) >= 400 else "要浏览器才能读全，没法自动核对，要自己打开看"
        except Exception as e:
            cache[url] = e
    return cache[url]


def git(where, *args, must=False):
    """跑一条 git，去掉末尾换行；没跑成回空串，must 的停下来，打出 git 的报错。"""
    r = subprocess.run(["git", "-C", str(where), *args], capture_output=True, env={**os.environ, "GIT_NO_LAZY_FETCH": "1"})
    if r.returncode and must: raise SystemExit(f"git {args[0]} 没跑成，没有核：{r.stderr.decode('utf-8', 'replace').strip()}")
    return "" if r.returncode else r.stdout.decode("utf-8", "replace").removesuffix("\n")


def locked(name):
    """按约定不打开的：.env、密钥这些，名单认 public_check.py 那一份。用到才引，建索引和查资料不靠它。"""
    if (there := str(pathlib.Path(__file__).resolve().parents[2] / "influence/scripts")) not in sys.path: sys.path.append(there)
    from public_check import LOCKED
    return LOCKED.search(name)


def located(tag):
    """指到行的标记拆成 (文件, 第几行, 到第几行)：文件是本机路径，或者 (仓库, 提交, 路径)。别的标记回 None。"""
    if m := re.fullmatch(r"https?://(?:www\.)?github\.com/([^/]+/[^/]+)/blob/([^/]+)/([^?#]+)(?:\?[^#]*)?#L(\d+)(?:C\d+)?(?:-L?(\d+)(?:C\d+)?)?", tag):
        return (m[1], m[2], urllib.parse.unquote(m[3])), int(m[4]), int(m[5] or m[4])
    if m := re.fullmatch(r"([^:]+):(\d+)(?:-(\d+))?", tag): return m[1], int(m[2]), int(m[3] or m[2])


def lines(at, cache={}):
    """那个文件的一行行。GitHub 上的先看本机仓库有没有这个提交，没有再去网上取。没有的、按约定不打开的、取不到的抛 OSError。"""
    names = [at, at := str(from_home(os.path.expanduser(at)).resolve())] if isinstance(at, str) else [at[2]]  # 换个目录，同名的是另一个文件
    if any(map(locked, names)): raise OSError("按约定不打开")
    if at in cache: return cache[at]
    if isinstance(at, str):
        if not os.path.isfile(at): raise OSError("没有这个文件")
        text = pathlib.Path(at).read_text("utf-8", "replace")
    else:
        slug, ref, name = at
        if not re.fullmatch(r"[0-9a-fA-F]{40}", ref): raise OSError("没钉 40 位提交号，内容会变")
        if where := next((w for w in (".", REPO) if git(w, "rev-parse", "-q", "--verify", ref + "^{commit}")), None):
            if not (blob := git(where, "rev-parse", "-q", "--verify", f"{ref}:{name}")): raise OSError("那个提交里没有这个文件")
        text = where and git(where, "cat-file", "blob", blob) or web.get(f"https://raw.githubusercontent.com/{slug}/{ref}/{urllib.parse.quote(name)}", 25).decode("utf-8", "replace")
    cache[at] = text.removesuffix("\n").split("\n") if text else []
    return cache[at]


def pinned(path):
    """进了仓库的本机文件在 GitHub 上的固定链接：钉到推上去过、内容跟现在一样的最近一个提交。没进仓库、还没推的回空串。"""
    f = from_home(os.path.expanduser(path)).resolve(); top = git(f.parent, "rev-parse", "--show-toplevel")
    where, root, refs = (top, pathlib.Path(top), "--remotes=origin") if top else (REPO, HOME.resolve(), "refs/sync/base")
    slug = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$", git(where, "remote", "get-url", "origin"))
    if not slug or not f.is_relative_to(root): return ""
    name, blob = f.relative_to(root).as_posix(), git(where, "hash-object", "--", str(f))
    sha = next((c for c in git(where, "rev-list", "-100", refs, "--", name).split() if git(where, "rev-parse", "-q", "--verify", f"{c}:{name}") == blob), "")
    return sha and f"https://github.com/{slug[1]}/blob/{sha}/{urllib.parse.quote(name)}" + "?plain=1" * name.endswith(".md")


def fresh(base, draft):
    """跟分叉点比，这次新加、改过的指到行的标记：[(文件, 标记)]，按约定不打开的标记是空的。交活单 draft 自己和 .temp/ 里的不看。从别的文件挪过来的不算；[路径:行] 只在 .md 里找。"""
    top, start = git(".", "rev-parse", "--show-toplevel"), git(".", "merge-base", "--end-of-options", base, "HEAD")
    if not start: raise SystemExit(f"--changed 要在仓库里跑，基线写 origin/分支：没认出 {base}，或者跟它没有共同的提交")
    rows = [r.split("\t", 2) for r in git(top, "diff", "--no-ext-diff", "--no-renames", "--numstat", "-z", start, must=True).split("\0") if r]
    names = {n for *_, n in rows} | set(filter(None, git(top, "ls-files", "-z", "--others", "--exclude-standard", must=True).split("\0")))
    def found(name, text): return set(re.findall(BLOB, text)) | (set(re.findall(rf"\[({PLACE})\]", text)) if name.lower().endswith(".md") else set())
    shut, was, now = [], {}, {}
    for n in sorted(n for n in names if not n.startswith(".temp/") and pathlib.Path(top, n).resolve() != draft.resolve()):
        f = pathlib.Path(top, n)
        if locked(n): shut += [(n, "")] * f.is_file(); continue
        was[n] = found(n, git(top, "cat-file", "blob", f"{start}:{n}")); now[n] = found(n, f.read_text("utf-8", "replace")) if f.is_file() and not f.is_symlink() else set()
    moved = {x for n in was for x in was[n] - now[n]}
    return shut + [(n, x) for n in now for x in sorted(now[n] - was[n] - moved)]


def claims(text):
    """每个引用标记管它前面那一句，往前到上一个句号或换行为止。引文整段算，里面的句号不断句，不然切掉半截就没得比了。"""
    fill = lambda m: "字" * len(m[0])  # 换成一样长的字，位置不变
    flat = TAG.sub(lambda m: " " * len(m[0]), re.sub(r"「(?:(?!\n\s*\n)[^「」])*」|“(?:(?!\n\s*\n)[^“”])*”", fill, text))
    for m in TAG.finditer(text):
        end = len(flat[:m.start()].rstrip(" 。！？.!?"))  # 标记写在句号后面的，管的是句号前面那句
        cut = max(flat.rfind(s, 0, end) for s in ("。", "\n", "！", "？", ". "))
        yield m.group(1), TAG.sub("", text[cut + 1:m.start()]).strip(" ，,;；")


def from_home(path):
    """命令行里给的路径：当前目录没有，就从家目录算起。"""
    return pathlib.Path(path) if pathlib.Path(path).exists() else HOME / path


def cmd_cite(a):
    changed, skip = getattr(a, "changed", None), getattr(a, "skip", None) or []
    if not a.file and not changed: raise SystemExit("写上要核的草稿")
    top = changed and git(".", "rev-parse", "--show-toplevel"); here = lambda p: os.path.join(top, os.path.expanduser(p)) if top else p  # 比改动的只认这个仓库里的，不去家目录找同名的
    draft = pathlib.Path(a.file or here(".temp/quotes.md")) if changed else from_home(a.file); text = "" if changed and not draft.exists() else draft.read_text()  # 没有新链接的，不用写交活单
    con, bad, soft, n = db() if re.search(r"\[k\d+\]", text) else None, [], [], 0
    gone, told, quoted = lost(con) if con else set(), set(), set()
    for tag, claim in claims(text):
        n += 1; least = 4  # 三个字以内的多半是强调，不当引文
        if spot := located(tag):
            at, start, end = spot; least = 1
            if re.search(r"「[^」]+」|“[^”]+”", claim): quoted.add(tag)
            try: got = lines(here(at) if isinstance(at, str) else at)
            except OSError as e:
                bad.append(f"[{tag}] {str(e)[:80]}：{claim[:50]}")
                continue
            if not 1 <= start <= end <= len(got):
                bad.append(f"[{tag}] 行号不对，这个文件一共 {len(got)} 行：{claim[:50]}")
                continue
            if not isinstance(at, str) and git(".", "rev-parse", "-q", "--verify", at[1] + "^{commit}") and not git(".", "for-each-ref", "--contains", at[1], "refs/remotes"):
                note = f"提交 {at[1][:9]} 只在本机，还没推上去，钉它的链接现在打不开"
                if note not in told: told.add(note); soft.append(note)
            flat, fold, where, pages = loose("\n".join(got[start - 1:end])), loose, f"[{tag}]", ()
        elif tag.startswith("k"):
            r = con.execute("select * from chunk where id = ?", (int(tag[1:]),)).fetchone()
            if not r:
                bad.append(f"[{tag}] 编号不存在：{claim[:50]}")
                continue
            if r["src"] != "corpus" and (gone is None or r["url"] in gone):
                note = "精读和踩坑记录没法确认推没推（没有同步仓库），成稿里只写标题、不给链接" if gone is None else f"《{r['title']}》（{r['doc']}）还没推上去或还没拿回家，链接打不开或是旧版"
                if note not in told: told.add(note); soft.append(note)
            near = con.execute("select body from chunk where src=? and doc=? and ord between ? and ?", (r["src"], r["doc"], r["ord"] - 1, r["ord"] + 1))
            flat, fold, where, pages = folded(r["title"] + " " + r["heading"] + " " + " ".join(x[0] for x in near)), folded, f"{r['doc']} {tag}", ()
        else:
            got, where = page(tag), tag
            if isinstance(got, Exception):
                bad.append(f"打不开 {tag}：{str(got)[:80]}")
                continue
            if isinstance(got, str):
                soft.append(f"{tag} {got}")
                continue
            flat, fold, pages = got
        for q in re.findall(rf"「([^」]{{{least},}})」|“([^”]{{{least},}})”", claim):
            q = q[0] or q[1]
            if fold(q) and fold(q) not in flat and (gap := across(pages, fold(q))) is not None:
                soft.append(f"{where} 这句跨了页，中间去掉了：{' / '.join(gap) or '没有整行'}。翻 PDF 核对，去掉的可能是正文：「{q[:60]}」")
            elif not fold(q) or fold(q) not in flat:
                bad.append(f"{where} 里没有这句原文：「{q[:60]}」")
            elif tag.startswith("k") and not in_pdf(r, q):
                at = f"第 {r['page']} 页" if r["page"] else ""
                soft.append(f"{where} 转出来的文字里有这句，PDF 里没找到，可能转错了字，翻 PDF {at}核对：「{q[:60]}」")
        for x in NUM.findall(re.sub(r"「[^」]*」|“[^”]*”", "", claim)):
            if len(x.replace(",", "")) > 1 and x not in flat and x.replace(",", "") not in flat.replace(",", ""):
                soft.append(f"{where} 里没看到数字 {x}：{claim[:60]}")
    for para in re.split(r"\n\s*\n", text):
        if NUM.search(re.sub(r"^\s*\d+[.、]\s*", "", para)) and not TAG.search(para) and not para.lstrip().startswith(("#", "```", "|--")):
            soft.append(f"这段有数字但没有引用：{para.strip()[:60]}")
    new = fresh(changed, draft) if changed else []
    for name, x in new:
        if any(fnmatch.fnmatchcase(y, p) for y in (name, x) for p in skip): print(f"放过 {name}：{x or '没打开'}", file=sys.stderr)
        elif not x: bad.append(f"{name} 按约定不打开，没查有没有新链接，确认没有的用 --skip 放过")
        elif x not in quoted: bad.append(f"{name} 新加的这条，交活单里没有带原话的：{x}")
    for b in bad:
        print("不对：" + b, file=sys.stderr)
    for s in soft:
        print("要看：" + s, file=sys.stderr)
    print(f"{n} 处引用，{len(bad)} 处不对，{len(soft)} 处要人看" + (f"；这次新加的指到行的链接 {sum(bool(x) for _, x in new)} 条" if changed else ""), file=sys.stderr)
    if a.render and not bad:
        def link(m):
            if (spot := located(m.group(1))) and isinstance(spot[0], str):
                path, start, end = spot; name = f"{path} 第 {start}{f' 到 {end}' if end > start else ''} 行"
                return f"（[{name}]({url}#L{start}{f'-L{end}' if end > start else ''})）" if (url := pinned(here(path))) else f"（{name}）"
            if not m.group(1).startswith("k") or spot:
                return f"（[原文]({m.group(1)})）"
            r = con.execute("select * from chunk where id = ?", (int(m.group(1)[1:]),)).fetchone()
            if gone is None and r["src"] != "corpus": return f"（《{r['title'][:60]}》）"  # 没法比就当打不开
            if mark(r, gone): return f"（《{r['title'][:60]}》，还没推上去或还没拿回家）"
            sect = f"第 {r['page']} 页" if r["page"] else r["heading"].split(" > ")[-1][:40]
            name = f"{r['title'][:60]}{'，' + sect if sect and sect != r['title'] else ''}"
            url = r["url"]
            if r["page"] and "arxiv.org/abs/" in url:
                url = url.replace("/abs/", "/pdf/") + f"#page={r['page']}"
            return f"（[{name}]({url})）" if url else f"（{name}）"
        print(TAG.sub(link, text))
    return 1 if bad else 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("index"); s.add_parser("status")
    q = s.add_parser("search"); q.add_argument("words", nargs="+"); q.add_argument("-k", type=int, default=5)
    q.add_argument("--src", choices=["corpus", "research", "issue"]); q.add_argument("--doc")
    q = s.add_parser("show"); q.add_argument("id"); q.add_argument("--around", type=int, default=0)
    q = s.add_parser("cite"); q.add_argument("file", nargs="?"); q.add_argument("--render", action="store_true"); q.add_argument("--changed"); q.add_argument("--skip", action="append", default=[])
    a = p.parse_args()
    sys.exit({"index": lambda a: index(), "status": cmd_status, "search": cmd_search, "show": cmd_show, "cite": cmd_cite}[a.cmd](a) or 0)
