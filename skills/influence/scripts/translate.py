"""整篇翻译的两头：切块和核对。中间的翻译由会话逐块做。只用标准库。

  translate.py split corpus/某篇 [--lang zh]   把 doc.md 切到 data/staging/translate-某篇/<语言>/source/（默认 zh），一字不丢
  translate.py join  corpus/某篇 [--lang zh]   逐块核对，代码块按原文写回，全过才拼成 corpus/某篇/doc.zh.md
"""
import argparse, collections, datetime as dt, json, os, pathlib, re, shutil, sys

HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or pathlib.Path(__file__).resolve().parents[3])
MAX = 6000  # 每块最多这么多字符，代码块和表格再长也不切开
OPEN = re.compile(r"^( {0,3})(`{3,}|~{3,})")
HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")


def blocks(text):
    """切成 (种类, 原文) 的列表，拼回去等于原文。段落后面的空行算在这一段里。"""
    lines, out, i = text.splitlines(keepends=True), [], 0
    n, blank, row = len(lines), lambda l: not l.strip(), lambda l: re.match(r" {0,3}\|", l)
    while i < n:
        j, kind = i, "text"
        if i == 0 and lines[0].strip() == "---" and any(l.strip() in ("---", "...") for l in lines[1:]):
            kind, j = "meta", 1
            while lines[j].strip() not in ("---", "..."): j += 1
            j += 1
        elif blank(lines[i]): kind = "blank"
        elif m := OPEN.match(lines[i]):
            kind, j, f = "code", i + 1, m.group(2)
            while j < n and not re.match(r" {0,3}" + re.escape(f[0]) + "{%d,}\\s*$" % len(f), lines[j]): j += 1
            j = min(j + 1, n)
        elif row(lines[i]):
            kind = "table"
            while j < n and row(lines[j]): j += 1
        else:
            while j < n and not (blank(lines[j]) or OPEN.match(lines[j]) or row(lines[j])): j += 1
        while j < n and blank(lines[j]): j += 1
        out.append((kind, "".join(lines[i:j]))); i = j
    assert "".join(t for _, t in out) == text, "切块丢了字"
    return out


def chunks(text, limit=MAX):
    out, cur = [], ""
    for kind, t in blocks(text):
        parts = [t]
        if kind == "text" and len(t) > limit:  # 太长的段落按行再切
            parts = [""]
            for line in t.splitlines(keepends=True):
                if parts[-1] and len(parts[-1]) + len(line) > limit: parts.append("")
                parts[-1] += line
        for p in parts:
            if cur and len(cur) + len(p) > limit: out.append(cur); cur = ""
            cur += p
    out += [cur] if cur else []
    assert "".join(out) == text, "切块丢了字"
    return out


def links(text):
    return collections.Counter([u.strip("<>") for u in re.findall(r"\]\(\s*(<[^>]*>|[^)\s]+)", text)] + re.findall(r"https?://[^\s)\]>'\"，。；）]+", text))


def compare(src, dst):
    """返回 (写回代码块后的译文, 必须改的, 要看一眼的)。"""
    a, b = blocks(src), blocks(dst)
    code = [t for k, t in a if k == "code"]
    if len(code) != sum(k == "code" for k, _ in b): return dst, [f"代码块原文 {len(code)} 个，译文 {sum(k == 'code' for k, _ in b)} 个"], []
    it = iter(code); b = [(k, next(it) if k == "code" else t) for k, t in b]; dst = "".join(t for _, t in b)
    bad, look = [], []
    for name, kind in (("段落", "text"), ("表格", "table")):
        x, y = (sum(k == kind for k, _ in z) for z in (a, b))
        if x != y: bad.append(f"{name}原文 {x} 个，译文 {y} 个")
    rows = [[t.strip().count("\n") + 1 for k, t in z if k == "table"] for z in (a, b)]
    if len(rows[0]) == len(rows[1]) and rows[0] != rows[1]: bad.append(f"表格行数对不上：原文 {rows[0]}，译文 {rows[1]}")
    heads = [[len(h) for k, t in z if k == "text" for h in re.findall(r"(?m)^ {0,3}(#{1,6})\s", t)] for z in (a, b)]
    if heads[0] != heads[1]: bad.append(f"标题层级对不上：原文 {len(heads[0])} 个，译文 {len(heads[1])} 个")
    if lost := list((links(src) - links(dst)).elements()): bad.append("少了链接或图片：" + "、".join(lost[:5]))
    if src.count("$") != dst.count("$"): bad.append("公式的 $ 个数对不上")
    prose = lambda z: [t for k, t in z if k in ("text", "table")]
    if len(prose(a)) == len(prose(b)):
        for s, t in zip(prose(a), prose(b)):
            words = re.findall(r"[A-Za-z]{2,}", re.sub(r"https?://\S+|`[^`]*`|\$[^$]*\$", "", s))
            if len(words) > 25 and len(HAN.findall(t)) < len(words) * 0.3: look.append("像是没翻：" + s.strip()[:60])
    nums = lambda t: collections.Counter(x.replace(",", "") for x in re.findall(r"\d[\d,]*(?:\.\d+)?", "".join(t)) if len(x) > 1)
    if gone := list((nums(prose(a)) - nums(prose(b))).elements()): look.append("译文里没找到这些数：" + "、".join(gone[:12]))
    return dst, bad, look


def place(doc, lang):
    doc = (HOME / doc).resolve() if not pathlib.Path(doc).is_absolute() else pathlib.Path(doc).resolve()
    if not (doc / "doc.md").is_file(): sys.exit(f"没有 {doc / 'doc.md'}：先用 internalization 收录，再翻译")
    return doc, HOME / "data/staging" / f"translate-{doc.name}" / lang


def split(a):
    doc, work = place(a.doc, a.lang); text = (doc / "doc.md").read_text()
    if a.lang == "zh" and len(HAN.findall(text)) > 0.3 * len(re.sub(r"\s", "", text)): sys.exit("这篇本来就是中文")
    if any((work / "translated").glob("*.md")): sys.exit(f"{work} 里已有译文，接着翻就行；要重来先删掉这个文件夹")
    for d in ("source", "translated"): (work / d).mkdir(parents=True, exist_ok=True)
    parts = chunks(text)
    for i, c in enumerate(parts): (work / "source" / f"chunk_{i:04d}.md").write_text(c)
    print(f"{doc.name}：{len(text):,} 字符，切成 {len(parts)} 块\n原文：{work / 'source'}\n译文写到：{work / 'translated'}，文件名相同")


def join(a):
    doc, work = place(a.doc, a.lang); src = sorted((work / "source").glob("chunk_*.md")); out, stop = [], 0
    if not src: sys.exit("还没切块，先跑 split")
    if "".join(p.read_text() for p in src) != (doc / "doc.md").read_text(): sys.exit("切块之后原文变过，删掉这个工作文件夹重新 split")
    for p in src:
        t = work / "translated" / p.name
        if not t.is_file() or not t.read_text().strip(): print(f"{p.stem}：还没翻"); stop += 1; continue
        s, d = p.read_text(), t.read_text()
        end = s[len(s.rstrip()):]; d, bad, look = compare(s, d.rstrip() + end)
        for x in bad: print(f"{p.stem}：要改：{x}")
        for x in look: print(f"{p.stem}：看一眼：{x}")
        stop += bool(bad); out.append(d)
    if stop: print(f"{stop} 块没过，改完再跑"); return 1
    f = doc / f"doc.{a.lang}.md"; f.write_text("".join(out))
    if (doc / "meta.json").is_file():
        m = json.loads((doc / "meta.json").read_text())
        m.setdefault("translations", {})[a.lang] = {"file": f.name, "chars": len("".join(out)), "chunks": len(src), "at": f"{dt.date.today()}"}
        (doc / "meta.json").write_text(json.dumps(m, ensure_ascii=False, indent=1) + "\n")
    shutil.rmtree(work)
    if not any(work.parent.iterdir()): work.parent.rmdir()
    print(f"{len(src)} 块全过，译文在 {f}")
    return 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    for name, fn in (("split", split), ("join", join)):
        c = s.add_parser(name); c.add_argument("doc"); c.add_argument("--lang", default="zh"); c.set_defaults(f=fn)
    a = p.parse_args(); sys.exit(a.f(a) or 0)
