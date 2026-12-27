"""逐页核对 PDF 和转出来的 Markdown：哪一页、哪一段的正文没转出来，哪张图、哪张表丢了，能补的补上。

  pdfcheck.py <文件夹>            里面要有 source.pdf、doc.md，图在 assets/fig_p<页码>_*.png
  pdfcheck.py <文件夹> --patch    缺的页和段落原样补到 doc.md 末尾，丢的图表把那一整页存成图片贴在题注后面，再核对一遍
  pdfcheck.py <文件夹> -v         列出每一页的命中率
  pdfcheck.py <文件夹> --pages 11-16   只看这几页，有一页不过或阅读顺序乱了就退出 1，不改 doc.md（source.txt 没有或比 PDF 旧时会现抽一份写进文件夹）。改转换程序时拿它当验收
"""
import bisect, collections, concurrent.futures as cf, datetime as dt, json, pathlib, re, subprocess, sys, unicodedata

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "perception/scripts"))
sys.dont_write_bytecode = True
from kb import pdf_pages, shingles, tokens, untag

GONE, DOUBT = 0.30, 0.55  # 连续 8 词的命中率：低于前者可能缺页，两者之间要人看
NAMES = {"图": r"Figure|FIGURE|Fig\.?|图", "表": r"Table|TABLE|表"}
CAPTION = re.compile(rf"^\s*(?:({NAMES['图']})|{NAMES['表']})\s*(\d+(?:[.\-–]\d+)*)\s*([.:：|｜]?)\s*(\S.*)$", re.M)
TALK = re.compile(r"(?:in|and|shows?|illustrates?|presents?|lists?|compares?|reports?|summari[sz]es|provides?|gives?)\b|[的是中里，、]|展示|呈现|所示|给出|列出|对比了|总结了")
PATCH = "# 补页（转换时丢了，下面是 pdftotext 原样文字）"


def squeeze(text):
    return re.sub(r"[^a-z0-9\u3400-\u9fff]", "", unicodedata.normalize("NFKC", text).lower())


def wordy(line):
    """像一行正文，不是公式、页码或坐标轴。"""
    s = squeeze(line)
    return (len(s) > 24 and len(re.findall(r"[a-z\u3400-\u9fff]", s)) / len(s) > 0.75) or len(re.findall(r"[\u3400-\u9fff]", s)) > 12


def lost_parts(text, flat):
    """这一页里连续 3 行以上在转出来的正文里找不到的段落。页面整体命中率高，也可能丢掉其中一段。"""
    parts, run, count = [], [], 0
    for line in [*text.splitlines(), None]:
        if line is None or (wordy(line) and squeeze(line) in flat):
            if count >= 3:
                parts.append("\n".join(run).strip())
            run, count = [], 0
        elif wordy(line):
            run.append(line.strip()); count += 1
        elif run and line.strip():
            run.append(line.strip())
    return parts


def is_toc(text):
    return len(re.findall(r"(?:\. ?){6,}|…{2,}", text)) >= 5


def captions(pages):
    """每张图、表的题注在哪一页：{"图 3": (页码, 题注)}。带冒号的优先，「Figure 3 shows…」折到行首的排最后。"""
    hits = {}
    for n, text in enumerate(pages, 1):
        for m in CAPTION.finditer(text):
            hits.setdefault(f"{'图' if m[1] else '表'} {m[2]}", []).append((not m[3], bool(TALK.match(m[4])), n, m[4].strip()))
    return {k: min(v)[2:] for k, v in hits.items()}


def caption_line(lines, key, title):
    """正文里这条题注在第几行，没有就是 None。"""
    kind, no = key.split(" ")
    head = re.compile(rf"\W*(?:{NAMES[kind]})\s*{re.escape(no)}(?![\d.\-–]*\d)")
    return next((i for i, l in enumerate(lines) if head.match(l) and squeeze(title)[:12] in squeeze(l)), None)


def scanned(pages):
    """一半以上的页没有文字层，就是扫描版：没有原文可比，逐页核对对它不起作用。"""
    return sum(len(squeeze(p)) < 40 for p in pages) * 2 > len(pages)


def glued(text):
    """机器认字常把英文单词粘成一串，粘了就搜不到。数长过 18 个字母的词占多少：正常文章是 0，mineru 认出来的有 16%。"""
    words = re.findall(r"[A-Za-z]+", untag(text))
    return sum(len(w) > 18 for w in words) / max(1, len(words))


def order(text, flat):
    """原文的行在转出来的正文里有多少还照原来的先后，1 是全对。双栏串了栏会掉到 0.8 以下。"""
    heads = [squeeze(l)[:40] for l in text.splitlines()]; seen = collections.Counter(heads)  # 每页都有的页眉不参加比较
    at, tail = [p for s in heads if len(s) >= 20 and seen[s] == 1 and (p := flat.find(s)) >= 0], []
    for p in at: tail[(i := bisect.bisect_left(tail, p)):i + 1] = [p]
    return len(tail) / len(at) if at else 0.0


def seam(lines, pages, first, last):
    """正文里第 first 到 last 页占哪几行，返回 (起, 止)。一行在哪一页的原文里找得到就算哪一页的；整页都丢了，起止就是该插回去的地方。"""
    flat = [squeeze(p) for p in pages]; here = "".join(flat[first - 1:last])
    text = lambda l: squeeze(re.sub(r"\]\([^)]*\)|<[^>]*>", "", l))
    often = {t for t, c in collections.Counter(map(text, lines)).items() if t and c > 2}  # 每页重复的页眉页脚：认不出是哪页，夹在中间就一起换掉
    def where(l):
        if m := re.search(r"(?:fig|page)_p(\d+)[_.]", l): return {int(m[1])}
        s = text(l)
        if s in often: return set()
        found = [{n for n, f in enumerate(flat, 1) if bit in f} for bit in (s[:32], s[len(s) // 2 - 16:len(s) // 2 + 16], s[-32:])] if len(s) >= 32 else []
        return set().union(*(h for h in found if len(h) == 1))
    at = [where(l) for l in lines]
    early, late = [bool(h) and min(h) < first for h in at], [bool(h) and max(h) > last for h in at]
    known = [bool(h) for h in at]
    def cut(left, lowest, choose):  # 左边该全是 left，右边该全不是；错得最少的一刀
        wrong = sum(left[lowest:]); best = [(wrong, lowest)]
        for i in range(lowest, len(lines)):
            wrong += (known[i] and not left[i]) - left[i]; best.append((wrong, i + 1))
        return choose(i for w, i in best if w == min(best)[0])
    start = cut(early, 0, min) if first > 1 else 0
    end = cut([k and not l for k, l in zip(known, late)], start, max) if last < len(pages) else len(lines)
    mine = lambda l: not l.strip() or text(l) in often or (text(l) in here if len(text(l)) >= 4 else "$" not in l and "|" not in l)
    full = [k for k in range(start, end) if lines[k].strip()]  # 紧挨着接缝、认不出又不像这几页的（多半是公式），留给前后两页
    if any(early):
        while full and not known[full[0]] and not mine(lines[full[0]]): start = full.pop(0) + 1
    if any(late):
        while full and not known[full[-1]] and not mine(lines[full[-1]]): end = full.pop()
    return start, end


def unpatch(tail, first, last):
    """补页区里去掉第 first 到 last 页的，剩下的原样留着；全空就连标题一起去掉。"""
    keep = [b for b in re.split(r"(?m)^(?=## 第 \d+ 页)", tail) if (m := re.match(r"## 第 (\d+) 页", b)) and not first <= int(m[1]) <= last]
    return "\n" + "".join(keep) if keep else ""


def check(folder, patched=True):
    """每页一行：(页码, 8 词命中率, 整行命中率, 状态, 丢的图表, 丢的段落)。表格页阅读顺序会变，所以两种命中率有一种够高就算在。patched=False 只看转换器自己转出来的，不算补页。"""
    folder = pathlib.Path(folder)
    raw = (folder / "doc.md").read_text(); raw = raw if patched else raw.partition(PATCH)[0]; md, lines_md = untag(raw), raw.partition(PATCH)[0].splitlines()
    have, flat = set(shingles(tokens(md))), squeeze(md) + squeeze(raw.partition(PATCH)[2])  # 补上去的是 PDF 原样文字，里面的尖括号不是标签
    assets = {p.name for sub in ("assets", "images") for p in (folder / sub).glob("*")}  # images 是转换器直接吐出来的文件夹名
    pages, gone = pdf_pages(folder / "source.pdf"), {}
    near = lambda n, span: any(a.startswith((f"fig_p{k}_", f"page_p{k}.")) for a in assets for k in range(n - span, n + span + 1))
    for key, (n, title) in captions(pages).items():
        at = caption_line(lines_md, key, title)
        table = at is not None and any(re.match(r"\s*\|.*\|", l) or "<table" in l for l in lines_md[max(0, at - 45):at + 45])
        if not (near(n, 1) if key[0] == "图" else table or near(n, 0)): gone.setdefault(n, []).append(key)
    rows = []
    for n, text in enumerate(pages, 1):
        want = shingles(tokens(text))
        rate = sum(g in have for g in want) / len(want) if want else 0
        lines = [s for s in map(squeeze, text.splitlines()) if len(s) > 14]
        whole = sum(s in flat for s in lines) / len(lines) if lines else 0
        if len(want) < 40:
            state = "整页图" if any(a.startswith((f"fig_p{n}_", f"page_p{n}.")) for a in assets) else "字很少"
        elif rate >= DOUBT or whole >= 0.8:
            state = "在"
        elif is_toc(text):
            state = "目录页"
        else:
            state = "要看" if rate >= GONE or whole >= 0.5 else "缺页"
        rows.append((n, rate, whole, state, gone.get(n, []), [] if state in ("缺页", "目录页") else lost_parts(text, flat)))
    return rows


def garbled(folder):
    """反过来查：转出来的字，在 PDF 里找不到的行。多半是代码块和图里的中文认错了。公式不查，写法本来就不同。返回 {行号: 开头}。"""
    folder = pathlib.Path(folder); flat = squeeze("".join(pdf_pages(folder / "source.pdf"))); out = {}
    for i, l in enumerate((folder / "doc.md").read_text().partition(PATCH)[0].splitlines(), 1):
        t = re.sub(r"\]\([^)]*\)|[*_`]", "", l); s = squeeze(t)
        if "\\" in l or "$" in l or len(s) < 20 or not wordy(t) or re.match(r"\s*(?:\||!\[|<|#(?!.*[\u4e00-\u9fff]))|.*(?:src|style)=\"", l): continue
        bits = [s[k:k + 10] for k in range(0, len(s) - 9, 5)]
        if sum(b not in flat for b in bits) > len(bits) / 2: out[i] = t.strip()[:50]
    return out


def patch(folder, rows):
    """返回 (补了哪些整页, 哪些页补了段落)。"""
    doc = pathlib.Path(folder) / "doc.md"; done = {int(n) for n in re.findall(r"^## 第 (\d+) 页(?:缺的段落)?$", doc.read_text().partition(PATCH)[2], re.M)}
    gone, part = [r[0] for r in rows if r[3] == "缺页" and r[0] not in done], {r[0]: r[5] for r in rows if r[5] and r[0] not in done}
    if gone or part:
        pages = pdf_pages(pathlib.Path(folder) / "source.pdf")
        extra = "".join(f"\n## 第 {n} 页\n\n{pages[n - 1].strip()}\n" if n in gone else f"\n## 第 {n} 页缺的段落\n\n" + "\n\n".join(part[n]) + "\n" for n in sorted([*gone, *part]))
        doc.write_text(doc.read_text().rstrip() + (f"\n\n{PATCH}\n" if PATCH not in doc.read_text() else "\n") + extra)
    return gone, sorted(part)


def photo(folder, rows):
    """丢的图和表，把那一整页存成图片，贴在题注后面；正文里没有题注就放到文末。返回 {"图 3": 7}。"""
    folder = pathlib.Path(folder); want = {k: r[0] for r in rows for k in r[4]}
    if not want: return {}
    (folder / "assets").mkdir(exist_ok=True)
    shoot = lambda n: subprocess.run(["pdftoppm", "-r", "120", "-jpeg", "-jpegopt", "quality=80", "-f", str(n), "-l", str(n), "-singlefile", str(folder / "source.pdf"), str(folder / f"assets/page_p{n}")], check=True)
    with cf.ThreadPoolExecutor(4) as ex: list(ex.map(shoot, sorted(set(want.values()))))
    titles, doc = captions(pdf_pages(folder / "source.pdf")), folder / "doc.md"
    body, mark, tail = doc.read_text().partition(PATCH); lines, rest = body.split("\n"), []
    for key, n in want.items():
        pic, at = f"![{key} 所在的整页（PDF 第 {n} 页）](assets/page_p{n}.jpg)", caption_line(lines, key, titles[key][1])
        if at is None: rest.append(f"\n## 第 {n} 页的{key}\n\n{titles[key][1]}\n\n{pic}\n")
        else: lines[at + 1:at + 1] = ["", pic]
    body = "\n".join(lines)
    doc.write_text(body + mark + tail if not rest else (body + mark + tail).rstrip() + ("\n" if mark else f"\n\n{PATCH}\n") + "".join(rest))
    return want


def record(folder, rows):
    """结果写进 meta.json，看图或核对时知道该翻 PDF 的哪一页。可能转错字的只记行号：meta.json 会公开，里面不能带原文。"""
    f = pathlib.Path(folder) / "meta.json"
    if f.exists():
        meta = json.loads(f.read_text())
        wrong = garbled(folder); old, text = meta.get("check", {}), (f.parent / "doc.md").read_text(); added = text.partition(PATCH)[2]
        meta["check"] = {"date": dt.date.today().isoformat(), "pages": len(rows),
                         "patched": sorted(set(old.get("patched", [])) | {int(n) for n in re.findall(r"^## 第 (\d+) 页$", added, re.M)}),
                         "patched_parts": sorted({int(n) for n in re.findall(r"^## 第 (\d+) 页缺的段落$", added, re.M)}),
                         "gone": [r[0] for r in rows if r[3] == "缺页"], "look": [r[0] for r in rows if r[3] == "要看"],
                         "as_page_image": {k: int(n) for k, n in re.findall(r"!\[([图表] \S+) 所在的整页（PDF 第 (\d+) 页）\]", text)},
                         "in_pdf_only": {k: r[0] for r in rows for k in r[4]}, "garbled": sorted(wrong)}
        if scanned(pdf_pages(f.parent / "source.pdf")):  # 照着页图手写完再跑一次，字数和粘词也跟着更新
            meta["chars"] = len(text); meta["check"] |= {"scanned": True, "glued": round(glued(text), 3)}
        f.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")
        if wrong: print(f"  可能转错字的 {len(wrong)} 行（行号在 meta.json）：{'；'.join(list(wrong.values())[:3])}")


def report(folder, rows, verbose=False):
    def pick(s):
        return [r[0] for r in rows if r[3] == s]
    figs = [(r[0], f) for r in rows for f in r[4]]
    if verbose:
        for n, rate, whole, state, lost, parts in rows:
            print(f"p{n:<4} {rate:.2f} {whole:.2f}  {state}  {'丢 ' + '、'.join(lost) if lost else ''}{f' 缺 {len(parts)} 段' if parts else ''}")
    print(f"{pathlib.Path(folder).name}：{len(rows)} 页，正文在 {len(pick('在'))}，整页图 {len(pick('整页图'))}，字很少 {len(pick('字很少'))}，目录 {len(pick('目录页'))}")
    if pick("缺页"): print(f"  缺页：{pick('缺页')}")
    if pick("要看"): print(f"  要看：{pick('要看')}")
    if any(r[5] for r in rows): print(f"  缺段落：{[r[0] for r in rows if r[5]]}")
    if figs: print(f"  没转出来的图表 {len(figs)} 张：{'、'.join(f'{f}（p{n}）' for n, f in figs[:12])}{'……' if len(figs) > 12 else ''}")
    return pick("缺页"), pick("要看"), figs


def gate(folder, first, last):
    """第 first 到 last 页转换器自己转得行不行，补页不算。返回 (不过的页, 阅读顺序)。"""
    folder = pathlib.Path(folder); rows = check(folder, patched=False)[first - 1:last]
    tidy = order("\n".join(pdf_pages(folder / "source.pdf")[first - 1:last]), squeeze((folder / "doc.md").read_text().partition(PATCH)[0]))
    return [r for r in rows if r[3] in ("缺页", "要看") or r[4] or r[5]], tidy


if __name__ == "__main__":
    if "--pages" in sys.argv:
        first, last = (int(n) for n in (sys.argv[sys.argv.index("--pages") + 1].split("-") * 2)[:2])
        bad, tidy = gate(sys.argv[1], first, last)
        for n, rate, _, state, lost, parts in bad: print(f"第 {n} 页：{state}，命中率 {rate:.2f}{'，丢 ' + '、'.join(lost) if lost else ''}{f'，缺 {len(parts)} 段' if parts else ''}")
        print(f"第 {first} 到 {last} 页：{last - first + 1 - len(bad)} 页过，{len(bad)} 页不过，阅读顺序 {tidy:.2f}{'（低于 0.85，多半串了栏）' if tidy < 0.85 else ''}")
        sys.exit(1 if bad or tidy < 0.85 else 0)
    folder, rows = sys.argv[1], check(sys.argv[1])
    if "--patch" in sys.argv[2:]:
        gone, part, pics = *patch(folder, rows), photo(folder, rows)
        print(f"整页补了 {len(gone)} 页：{gone}；补段落的有 {len(part)} 页：{part}；存成整页图片的图表 {len(pics)} 张" if gone or part or pics else "没有要补的")
        rows = check(folder)
    record(folder, rows)
    gone, *_ = report(folder, rows, "-v" in sys.argv[2:])
    sys.exit(1 if gone else 0)
