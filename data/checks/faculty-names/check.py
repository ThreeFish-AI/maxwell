"""五个角色照一核五翼来叫：图和说明该对齐。只看当前目录仓库里已提交的 HEAD，基线是 HEAD 跟 origin/main 的合并基点。

  python3 -B check.py <names.json> [编号 …]        全过退出 0，有没过的退出 1，脚本自己出错退出 2
"""
import collections, hashlib, json, pathlib, posixpath, re, shutil, signal, subprocess, sys, tempfile, urllib.parse

SCANNER = pathlib.Path(__file__).resolve().parents[3] / "skills/influence/scripts/public_check.py"
SKILLS = ["perception", "internalization", "contemplation", "action", "influence", "daily-brief"]
ARCH, DIAG, MMD = "docs/assets/architecture/maxwell/", "docs/diagrams/", "docs/assets/mermaid/maxwell/"
NEW, OLD = "maxwell--faculties", "maxwell--framework"
PLAN, ATT = "data/plan/replace-negentropy.md", "data/plan/replace-negentropy-附件.md"


def git(*a):
    return subprocess.run(["git", "-c", "core.quotepath=off", *a], capture_output=True, check=True).stdout


def tree(rev):
    rows = (r.split("\t", 1) for r in git("ls-tree", "-r", "-z", "--full-tree", rev).decode().split("\0") if r)
    return {path: meta.split()[2] for meta, path in rows if meta.split()[1] == "blob"}


class Repo:
    def __init__(self):
        self.head = git("rev-parse", "HEAD").decode().strip()
        self.base = git("merge-base", "HEAD", "origin/main").decode().strip()
        self.now, self.was, self.cache = tree(self.head), tree(self.base), {}
        out = git("diff", "--name-status", "-z", "--no-renames", self.base, self.head).decode().split("\0")
        self.changed = {p: s for s, p in zip(out[::2], out[1::2])}
        self.cat = subprocess.Popen(["git", "cat-file", "--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def raw(self, path, old=False):
        sha = (self.was if old else self.now).get(path)
        if sha is None: return None
        if sha not in self.cache:
            self.cat.stdin.write(sha.encode() + b"\n"); self.cat.stdin.flush()
            size = int(self.cat.stdout.readline().split()[2])
            self.cache[sha] = self.cat.stdout.read(size + 1)[:-1]
        return self.cache[sha]

    def text(self, path, old=False):
        b = self.raw(path, old)
        return None if b is None else b.decode("utf-8", "replace")

    def added(self, path):
        """这份文件里新加的行号。"""
        out = git("diff", "-U0", "--no-renames", self.base, self.head, "--", f":(top){path}").decode("utf-8", "replace")
        return {n for a, c in re.findall(r"(?m)^@@ -\S+ \+(\d+)(?:,(\d+))? @@", out) for n in range(int(a), int(a) + int(c or 1))}


def norm(s): return re.sub(r"[\s*\ufe0f]", "", s)
def loose(s): return re.sub(r"[·•・]", "", norm(re.sub(r"<br\s*/?>|\\n", "", s)))
def short(name): return re.split(r"[·•・]", name)[0].strip()
def has_skill(text, skill): return re.search(rf"(?<![A-Za-z-]){re.escape(skill)}(?![A-Za-z-])", text) is not None


def named(text, name):
    """text 里叫到了这个名字：至少有短名；写了间隔号的话，后半截也得对。"""
    t, s = norm(text).replace("•", "·").replace("・", "·"), short(name)
    return s in t and (s + "·" not in t or norm(name) in t)


def cells(line): return [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def tables(text):
    """[(表头单元格, [(原行, 单元格)])]"""
    out = []
    for block in re.findall(r"(?m)(?:^[ \t]*\|.*(?:\n|$))+", text or ""):
        lines = block.strip("\n").split("\n")
        if len(lines) > 1 and re.fullmatch(r"[\s|:-]+", lines[1]):
            out.append((cells(lines[0]), [(x, cells(x)) for x in lines[2:]]))
    return out


def prose(text):
    """去掉代码块和行内代码，行数不变。"""
    text = re.sub(r"(?ms)^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$", lambda m: "\n" * m[0].count("\n"), text)
    return re.sub(r"`[^`\n]*`", "", text)


def links(text):
    t = prose(text)
    return re.findall(r"\]\(\s*<?([^)\s>]+)>?[^)]*\)", t) + re.findall(r'(?:src|href|srcset)="([^"]+)"', t) + re.findall(r"(?m)^\s*\[[^\]^]+\]:\s*(\S+)", t)


def anchors(text):
    out, seen = set(re.findall(r'<a\s+(?:id|name)="([^"]+)"', text)), collections.Counter()
    body = re.sub(r"(?ms)^[ \t]*(```|~~~).*?^[ \t]*\1[ \t]*$", "", text)
    for head in re.findall(r"(?m)^#{1,6}[ \t]+(.+?)[ \t]*$", body):
        if m := re.search(r"\{#([^}]+)\}$", head): out.add(m[1]); continue
        head = re.sub(r"<[^>]+>|\]\([^)]*\)|[\[`*]", "", head)
        slug = re.sub(r"[^\w\- ]", "", head.lower()).replace(" ", "-")
        out.add(f"{slug}-{seen[slug]}" if seen[slug] else slug); seen[slug] += 1
    return {a.replace("\ufe0f", "") for a in out}


def resolve(repo, src, url, old=False):
    """(目标路径, 问题)。站外链接返回 (None, None)。"""
    if re.match(r"[a-zA-Z][\w+.-]*:|/", url): return None, None
    path, _, frag = url.partition("#")
    frag = urllib.parse.unquote(frag).replace("\ufe0f", "")
    path = urllib.parse.unquote(path.split("?")[0])
    target = posixpath.normpath(posixpath.join(posixpath.dirname(src), path)) if path else src
    files = repo.was if old else repo.now
    if target not in files and not any(f.startswith(target.rstrip("/") + "/") for f in files) and target != ".":
        return target, "文件不在"
    if frag and target.endswith(".md") and target in files and not re.fullmatch(r"L\d+(-L\d+)?", frag) and frag not in anchors(repo.text(target, old)):
        return target, f"没有锚点 #{frag}"
    return target, None


def diagram(repo, name, bad):
    path = f"{DIAG}{name}/{name}.json"
    try:
        d = json.loads(repo.text(path))
        items = d.get("components") or d["nodes"]   # architecture 或 workflow 图源
        comps = {c["id"]: " ".join(str(c.get(k, "")) for k in ("label", "sublabel", "tag")) for c in items}
        lanes = [{"label": x["label"], "wraps": [c["id"] for c in items if c.get("lane") == x["id"]]} for x in d.get("lanes", [])]
        return comps, d.get("connections") or d.get("edges", []), d.get("boundaries") or lanes
    except (TypeError, ValueError, KeyError) as e:
        bad.append(f"{path} {'还没有' if repo.raw(path) is None else f'读不出来（{type(e).__name__}）'}，该是带 components 的图源")


def only(ids, what, bad):
    if len(ids) != 1: bad.append(f"{what}的节点有 {len(ids)} 个，该正好 1 个")
    return ids[0] if len(ids) == 1 else None


# ---- 十三条。每条往 bad 里记「看到了什么，该是什么」

def c1(r, N, bad):
    R = N["retired"]
    allowed = re.findall(r"[\w./-]+\.md", R["工程师"])
    allowed = {a if "/" in a else posixpath.join(posixpath.dirname(allowed[0]), a) for a in allowed}
    for p in sorted(r.now):
        if not (p in ("README.md", "SOUL.md") or p.startswith((".claude/agents/", "skills/", "docs/", "data/plan/", "apps/wiki/"))): continue
        if p.startswith("docs/research/") or p == "docs/.agents/issue.md": continue
        if p.startswith(("docs/assets/", "docs/diagrams/")) and not (p.startswith((ARCH, MMD, DIAG + "maxwell--", "docs/assets/mermaid/README.md")) and not p.endswith(".png")): continue
        b = r.raw(p)
        if b"\0" in b[:8000]: continue
        text = b.decode("utf-8", "replace")
        if p.endswith((".json", ".html")): text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m[1], 16)), text)
        base_lines = set((r.text(p, True) or "").split("\n"))
        for n, line in enumerate(text.split("\n"), 1):
            if p == "docs/assets/mermaid/README.md" and "maxwell" not in line.lower(): continue
            for w in [*R["words"], "工程师"]:
                seen = line
                for keep in re.findall(r"「([^」]*)」", R.get(w, "") if w != "工程师" else ""): seen = seen.replace(keep, "")
                if w not in seen or (w == "工程师" and p in allowed and line in base_lines): continue
                bad.append(f"{p}:{n} 有「{w}」，该没有")


def c2(r, N, bad):
    F = N["faculties"]
    for p in ("README.md", "SOUL.md", "docs/concepts/framework.md", "docs/concepts/user-guide/overview.md", "skills/action/references/worker.md"):
        best = None
        for _, rows in tables(r.text(p)):
            miss = []
            for f in F:
                s = short(f["name"])
                mine = [line for line, _ in rows if s in norm(line) and has_skill(line, f["skill"])]
                if len(mine) != 1: miss.append(f"「{s}」配 {f['skill']} 的行有 {len(mine)} 行，该正好 1 行"); continue
                line = mine[0]
                if not named(line, f["name"]): miss.append(f"{s} 那行名字写错，该是「{f['name']}」")
                if others := [short(g["name"]) for g in F if g is not f and short(g["name"]) in norm(line)]:
                    miss.append(f"{s} 那行还有「{'、'.join(others)}」，该只有自己的名字")
                if p in ("README.md", "docs/concepts/framework.md"):
                    miss += [f"{s} 那行缺{k}「{f[key]}」" for key, k in (("totem", "图腾"), ("against", "对抗目标"), ("duties", "核心职责")) if norm(f[key]) not in norm(line)]
            if best is None or len(miss) < len(best): best = miss
        bad += [f"{p} {m}" for m in (best if best is not None else ["没有表，该有五个系部的表"])]
    p = "docs/concepts/user-guide/skills-basics.md"
    heads = re.findall(r"(?m)^#{2,4} +(.+)$", prose(re.sub(r"(?m)^(#.*)$", lambda m: m[1].replace("`", ""), r.text(p) or "")))
    for f in F:
        mine = [h for h in heads if has_skill(h, f["skill"])]
        if not any(named(h, f["name"]) for h in mine): bad.append(f"{p} {f['skill']} 那节标题是「{mine[0] if mine else '没有'}」，该带「{short(f['name'])}」和技能名")
        bad += [f"{p} 标题「{h}」配了别的系部名" for h in mine if any(short(g["name"]) in h for g in F if g is not f)]


def c3(r, N, bad):
    who = {f["skill"]: f for f in N["faculties"]}
    who["daily-brief"] = next(m for m in N["mine"] if m.get("skill") == "daily-brief")
    old = [*N["retired"]["words"], "工程师"]
    for s in SKILLS:
        p, w = f"skills/{s}/SKILL.md", who[s]
        now, was = r.text(p) or "", r.text(p, True) or ""
        lines = now.split("\n")
        i = next((i for i, x in enumerate(lines) if x.startswith("# ")), None)
        h1 = lines[i] if i is not None else ""
        if norm(w["totem"]) not in norm(h1) or norm(w["name"]) not in norm(h1): bad.append(f"{p} 一级标题是「{h1}」，该有 {w['totem']} 和「{w['name']}」")
        if s != "daily-brief" and i is not None:
            top = norm("".join([x for x in lines[i:] if x.strip()][:5]))
            bad += [f"{p} 开头几行没有「{w[k]}」" for k in ("against", "duties") if norm(w[k]) not in top]
        meta = lambda t: re.findall(r"(?m)^(?:name|description):.*$", t.split("\n---", 1)[0])
        if meta(now) != meta(was): bad.append(f"{p} 开头的 name、description 变了，该跟基线一字不差")
    for p in [f"skills/{s}/SKILL.md" for s in SKILLS] + ["skills/action/references/worker.md", "skills/action/references/lead.md", "SOUL.md"]:
        was, now = r.text(p, True) or "", (r.text(p) or "").split("\n")
        skip = {line for head, rows in tables(was) if {"角色", "你说的事"} & set(head) for line, _ in rows} | {"| " + " | ".join(h) + " |" for h, _ in tables(was) if {"角色", "你说的事"} & set(h)}
        h1 = next((x for x in was.split("\n") if x.startswith("# ")), None)
        for line in was.split("\n"):
            x = line.strip()
            if not x or line == h1 or line in skip or re.fullmatch(r"[|:\s-]+", x) or any(w in x for w in old): continue
            if not any(x in y for y in now): bad.append(f"{p} 丢了基线里的「{x[:30]}…」，该原样还在")
    route = next((rows for h, rows in tables(r.text("SOUL.md", True)) if "你说的事" in h), [])
    have = {c for _, rows in tables(r.text("SOUL.md")) if any(has_skill(x, "perception") for x, _ in rows) for _, row in rows for c in row}
    bad += [f"SOUL.md 路由表里没有原话「{row[0]}」，该一字不差" for _, row in route if row[0] not in have]


def c4(r, N, bad):
    lines = [norm(x) for x in (r.text("README.md") or "").split("\n") if x.strip()]
    for e in N["entropy"]:
        at = [i for i, x in enumerate(lines) if norm(e["text"]) in x]
        if not at: bad.append(f"README.md 没有「{e['name']}」的原话，该一字不差"); continue
        near = "".join(lines[max(0, at[0] - 3):at[0] + 1])
        bad += [f"README.md「{e['name']}」原话旁边没有{k} {e[key]}" for key, k in (("icon", "图标"), ("name", "名字")) if norm(e[key]) not in near]


def c5(r, N, bad):
    F, core, engine = N["faculties"], N["core"]["name"], N["engine"]
    six = [f"{MMD}{NEW}.mmd", f"{DIAG}{NEW}/{NEW}.json"] + [ARCH + NEW + x for x in (".html", "-dark.png", "-light.png", ".finalize-summary.json")]
    bad += [f"缺 {p}" for p in six if p not in r.now]
    if d := diagram(r, NEW, bad):
        comps, conns, bounds = d
        find = lambda *words: [i for i, t in comps.items() if all(loose(w) in loose(t) for w in words)]
        me = only(find(short(core)), f"「{short(core)}」", bad)
        fac = [only(find(f["name"]), f"「{f['name']}」", bad) for f in F]
        foe = [only([i for i in find(f["against"], f["symptom"]) if i not in fac and i != me], f"「{f['against']}（{f['symptom']}）」", bad) for f in F]
        ends = [(c.get("from"), c.get("to"), str(c.get("label", ""))) for c in conns]
        for f, a, b in zip(F, fac, foe):
            if a is None: continue
            if me and not any(x == me and y == a for x, y, _ in ends): bad.append(f"本我到「{f['name']}」没有线")
            if b is None: continue
            mine = [(y if x == a else x, label) for x, y, label in ends if a in (x, y) and me not in (x, y)]
            if not any(o == b and "对抗" in label for o, label in mine): bad.append(f"「{f['name']}」到「{f['against']}」该有写着「对抗」的线")
            bad += [f"「{f['name']}」还连着 {o}，该只连「{f['against']}」" for o, _ in mine if o != b]
        boxes = [set(b.get("wraps", [])) for b in bounds if loose(engine) in loose(str(b.get("label", "")))]
        if not boxes: bad.append(f"没有写着「{engine}」的边界框")
        else:
            if any(i and i not in boxes[0] for i in [me, *fac]): bad.append(f"「{engine}」框该框住本我和五个系部")
            if any(i in boxes[0] for i in foe if i): bad.append(f"「{engine}」框框进了对抗目标，该在框外")
    if (m := r.text(f"{MMD}{NEW}.mmd")) is not None:
        m = loose(re.sub(r"(?m)^\s*%%.*$", "", m))
        want = [short(core), engine] + [f[k] for f in F for k in ("name", "against", "symptom")]
        bad += [f"{NEW}.mmd 里没有「{w}」" for w in want if loose(w) not in m]
    for p in ("README.md", "docs/concepts/framework.md"):
        t, alts = prose(r.text(p) or ""), []
        for block in re.findall(r"(?s)<picture>.*?</picture>|<img\b[^>]*>|!\[[^\]]*\]\([^)]*\)", t):
            urls = re.findall(r'(?:src|srcset)="([^"]+)"', block) + re.findall(r"\]\(\s*([^)\s]+)", block)
            if any(resolve(r, p, u)[0] in (f"{ARCH}{NEW}-dark.png", f"{ARCH}{NEW}-light.png") for u in urls):
                alts.append(" ".join(re.findall(r'alt="([^"]*)"', block) + re.findall(r"!\[([^\]]*)\]", block)))
        if not alts: bad.append(f"{p} 没有嵌 {NEW} 的图")
        elif miss := [short(f["name"]) for f in F if short(f["name"]) not in " ".join(alts)]: bad.append(f"{p} 图的替代文字没点到「{'、'.join(miss)}」")


def c6(r, N, bad):
    F = N["faculties"]
    talk = next(m["name"] for m in N["mine"] if not m.get("skill") and not m.get("card"))   # 会话的叫法
    mmd = r.text(f"{MMD}{OLD}.mmd") or ""
    d = diagram(r, OLD, bad)
    nodes = [(f"{OLD}.json", d[0].values())] if d else []
    nodes.append((f"{OLD}.mmd", re.sub(r"(?m)^\s*%%.*$", "", mmd).split("\n")))
    for where, texts in nodes:
        for f in F:
            mine = [re.sub(r"<br\s*/?>", " ", t) for t in texts if has_skill(re.sub(r"<br\s*/?>", " ", t), f["skill"]) and short(f["name"]) in t]
            if not mine or not all(named(t, f["name"]) and not any(short(g["name"]) in t for g in F if g is not f) for t in mine):
                bad.append(f"{where} 里该有一个节点把「{short(f['name'])}」配给 {f['skill']}")
    if d:
        comps, _, bounds = d
        fac = {i for i, t in comps.items() if any(has_skill(t, f["skill"]) and short(f["name"]) in t for f in F)}
        main = {i for i, t in comps.items() if "主会话" in t or short(N["core"]["name"]) in t}
        boxes = [str(b.get("label", "")) for b in bounds if main & set(b.get("wraps", [])) and (fac or {None}) <= set(b.get("wraps", []))]
        if not any(talk in x for x in boxes): bad.append(f"{OLD}.json 会话那个框写的是「{'、'.join(boxes) or '认不出'}」，该写着「{talk}」")
    if not any(talk in x for x in re.findall(r"(?m)^\s*subgraph\s+(.+)$", mmd)): bad.append(f"{OLD}.mmd 会话那个 subgraph 该写着「{talk}」")
    for p in [f"{DIAG}{OLD}/{OLD}.json"] + [ARCH + OLD + x for x in (".html", "-dark.png", "-light.png", ".finalize-summary.json")]:
        if p not in r.now: bad.append(f"缺 {p}")
        elif r.now[p] == r.was.get(p): bad.append(f"{p} 跟基线一样，该重出过")


def c7(r, N, bad):
    for n in (NEW, OLD):
        sp = f"{ARCH}{n}.finalize-summary.json"
        try:
            s = json.loads(r.text(sp))
            gates = {g: s.get("gates", {}).get(g) for g in ("validate", "deliver", "check", "browser-check")}
            if set(gates.values()) != {"pass"}: bad.append(f"{sp} 四道门是 {gates}，该全是 pass")
            if s.get("quality") != "showcase": bad.append(f"{sp} 质量是 {s.get('quality')}，该是 showcase")
            for key, path in (("specification", f"{DIAG}{n}/{n}.json"), ("artifact", f"{ARCH}{n}.html")):
                got, body = s.get(key, {}), r.raw(path)
                if got.get("path") != path: bad.append(f"{sp} 的 {key}.path 是 {got.get('path')}，该是 {path}")
                if body is None or got.get("sha256") != hashlib.sha256(body).hexdigest(): bad.append(f"{sp} 的 {key}.sha256 跟 {path} 对不上")
        except (TypeError, ValueError, AttributeError):
            bad.append(f"{sp} {'读不出来' if sp in r.now else '还没有'}，该是回执 JSON")
        for p in (f"{ARCH}{n}-dark.png", f"{ARCH}{n}-light.png"):
            b = r.raw(p)
            if b is None: bad.append(f"缺 {p}")
            elif not (b.startswith(b"\x89PNG\r\n\x1a\n") and b[12:16] == b"IHDR" and b"IEND" in b[-12:]): bad.append(f"{p} 不是完整的 PNG")
            elif len(b) > 1280 * 1024: bad.append(f"{p} 有 {len(b) // 1024} KiB，该不超过 1280")
        for p in (f"{ARCH}{n}.html", sp):
            if hit := re.search(r"/Users/[\w.-]+|/private/(?:tmp|var)/|/var/folders/|file:///(?:Users|private|home)|/home/[\w.-]+/", r.text(p) or ""):
                bad.append(f"{p} 里有本机路径 {hit[0][:12]}…，该没有")


def c8(r, N, bad):
    if not r.changed: bad.append("跟基线比没有改动，没得查")
    pages = {p for p in r.changed if p.endswith(".md") and p in r.now}
    for p in sorted(pages):
        was = set(links(r.text(p, True) or ""))
        for u in links(r.text(p)):
            why = resolve(r, p, u)[1]
            if why and not (u in was and resolve(r, p, u, True)[1]): bad.append(f"{p} 链到 {u}：{why}")
    for p in sorted(q for q in r.now if q.endswith(".md") and q not in pages):
        for u in links(r.text(p)) if "#" in r.text(p) else []:
            if "#" in u:
                t, why = resolve(r, p, u)
                if why and (t in r.changed) and not resolve(r, p, u, True)[1]: bad.append(f"{p} 链到 {u}：{why}")
    for url in re.findall(r'"/negentropy/(concepts[^"#]*#[^"]+)"', r.text("apps/wiki/redirects.json") or ""):
        page, frag = url.split("#", 1)
        for p in (f"docs/{page}.md", f"docs/{page}/readme.md"):
            a = urllib.parse.unquote(frag).replace("\ufe0f", "")
            if p in r.changed and a in anchors(r.text(p, True) or "") and a not in anchors(r.text(p) or ""):
                bad.append(f"redirects.json 指到 {p}#{a}，改完该还在")


def c9(r, N, bad):
    path = "skills/_evals/triggers.jsonl"
    was = [x for x in (r.text(path, True) or "").split("\n") if x.strip()]
    now = [x for x in (r.text(path) or "").split("\n") if x.strip()]
    bad += [f"{path} 原来这句变了或没了：{x[:40]}" for x in (collections.Counter(was) - collections.Counter(now))]
    def parse(rows):
        out = []
        for x in rows:
            try: c = json.loads(x); out.append((c["say"], c["want"]))
            except (ValueError, KeyError, TypeError): bad.append(f"{path} 这行读不出 say 和 want：{x[:40]}")
        return out
    old, new = parse(was), parse(list((collections.Counter(now) - collections.Counter(was)).elements()))
    for f in N["faculties"]:
        if not any(short(f["name"]) in say and want == f["skill"] for say, want in new):
            bad.append(f"没有新加带「{short(f['name'])}」、want 是 {f['skill']} 的句子")
    words = [w.strip() for x in [N["core"], *N["faculties"], *N["mine"]] for w in re.split(r"[·•・]", x["name"])]
    if not any(want == "none" and any(w in say for w in words) for say, want in new): bad.append("没有新加提到这类词、want 是 none 的句子")
    runs = collections.defaultdict(list)
    for p in r.changed:
        if p.startswith("data/evals/triggers/") and p.endswith(".json") and r.changed[p] == "A":
            try:
                for say, got in json.loads(r.text(p))["rows"].items(): runs[say] += got
            except (ValueError, KeyError, TypeError, AttributeError): bad.append(f"{p} 读不出 rows")
    mine = {p.split("/")[1] for p in r.now if re.fullmatch(r"skills/[^/]+/SKILL\.md", p)}
    for rows, least in ((new, 3), (old, 1)):
        for say, want in rows:
            got = runs.get(say, [])
            if len(got) < least: bad.append(f"「{say[:20]}」新结果里跑了 {len(got)} 次，该至少 {least} 次")
            if wrong := [g for g in got if not (g == want or (want == "none" and g not in mine))]:
                bad.append(f"「{say[:20]}」要 {want} 得了 {' '.join(wrong)}，该次次都对")


def c10(r, N, bad):
    main, att = r.text(PLAN) or "", r.text(ATT) or ""
    for p, t in ((PLAN, main), (ATT, att)):
        bad += [f"{p}:{n} 还写着「等你发话」" for n, x in enumerate(t.split("\n"), 1) if "等你发话" in x]
    if not any("12-29" in x and re.search("旧仓|negentropy", x) and re.search("不动|留着|留作|保留|不归档|不删", x) and "定" in x for x in f"{main}\n{att}".split("\n")):
        bad.append(f"{PLAN} 该写明旧仓是 12-29 定的、不动")
    def items(old):
        out = {}
        for p in (PLAN, ATT):
            for head, rows in tables(r.text(p, old)):
                if "编号" in head and "结论" in head:
                    for _, row in rows:
                        d = dict(zip(head, row)); out[d.get("编号")] = (d.get("结论"), d.get("批准时定的", ""))
        return out
    was, now = items(True), items(False)
    if set(was) != set(now): bad.append(f"编号变了（少 {sorted(set(was) - set(now))}，多 {sorted(set(now) - set(was))}），该是基线那 {len(was)} 条")
    bad += [f"第 {k} 条结论是「{now[k][0]}」，该是「{was[k][0]}」" for k in was if k in now and was[k][0] != now[k][0]]
    for k, f in zip("45678", N["faculties"]):
        cell, orig = now.get(k, ("", ""))[1], was.get(k, ("", ""))[1]
        head, _, rest = cell.partition("：")
        head = norm(head).replace(norm(f["totem"]), "")
        if not (head.startswith(short(f["name"])) and named(head, f["name"])): bad.append(f"附件第 {k} 条开头是「{cell[:12]}」，该是「{short(f['name'])}」开头")
        elif rest != orig.partition("：")[2]: bad.append(f"附件第 {k} 条冒号后面的话变了")


def c11(r, N, bad):
    pages = [p for p in sorted(r.changed) if p.endswith(".md") and p in r.now and p != "docs/.agents/issue.md"]
    if not r.changed: bad.append("跟基线比没有改动，没得查")
    def shape(t):
        levels = [len(x) for x in re.findall(r"(?m)^(#{1,6}) ", prose(t))]
        return levels.count(2), sum(b > a + 1 for a, b in zip(levels, levels[1:]))
    for p in pages:
        text, new = r.text(p), r.added(p)
        (h2, jumps), (h2_was, jumps_was) = shape(text), shape(r.text(p, True) or "")
        if h2 > max(8, h2_was): bad.append(f"{p} 有 {h2} 个 ##，该不超过 8")
        if jumps > jumps_was: bad.append(f"{p} 标题跳级")
        clean = re.sub(r"\A---\n.*?\n---\n", lambda m: "\n" * m[0].count("\n"), prose(text), flags=re.S).split("\n")
        raw, prev = text.split("\n"), ""
        for n, line in enumerate(clean, 1):
            if n in new and "——" in raw[n - 1]: bad.append(f"{p}:{n} 新加的行有「——」")
            s = line.strip()
            plain = s and not re.match(r"#|\||<|[-*+] |\d+\. |!\[|---|===|:::", s)
            quote = s.startswith(">") and prev.startswith(">") and s.strip("> ") and prev.strip("> ") and not re.match(r">\s*([-*+|#]|\d+\.|\[!)", s)
            if prev and not re.match(r"#|\||<|---|:::", prev) and not prev.endswith(("\\", "<br>")) and (quote or plain and not s.startswith(">")) and (n in new or n - 1 in new):
                bad.append(f"{p}:{n} 跟上一行手动折开了，一段话该占一行")
            prev = s


def c12(r, N, bad):
    ok = (r"README\.md|SOUL\.md|\.claude/agents/.*|skills/(%s)/SKILL\.md|skills/action/references/(worker|lead)\.md|skills/_evals/(triggers\.jsonl|README\.md)|data/evals/triggers/.*|"
          r"docs/README\.md|docs/concepts/.*|docs/assets/mermaid/README\.md|docs/assets/mermaid/maxwell/.*|docs/assets/architecture/maxwell/.*|docs/diagrams/maxwell--[^/]*/.*|"
          r"docs/\.agents/(knowledge-map|issue)\.md|apps/wiki/content\.fixture/.*|data/plan/replace-negentropy(-附件)?\.md") % "|".join(SKILLS)
    if not r.changed: bad.append("跟基线比没有改动，没得查")
    bad += [f"改了 {p}，不在该动的范围里" for p in sorted(r.changed) if not re.fullmatch(ok, p)]


def c13(r, N, bad):
    todo = [p for p, s in r.changed.items() if s != "D" and p in r.now and b"\0" not in r.raw(p)[:8000] and not p.endswith(".png")]
    if not todo: bad.append("跟基线比没有改过的文字文件，没得扫"); return
    tmp = pathlib.Path(tempfile.mkdtemp(prefix="faculty-names-", dir="/private/tmp"))
    try:
        for p in todo:
            dest = tmp / p
            if not dest.resolve().is_relative_to(tmp): raise RuntimeError("路径越界")
            dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(r.raw(p))
        run = subprocess.run([sys.executable, "-B", str(SCANNER), "--all", str(tmp)], capture_output=True, text=True, timeout=60)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if run.returncode == 0: return
    if run.returncode != 1 or not run.stdout.strip(): raise RuntimeError(f"public_check 没跑成：{run.stderr.strip()[-200:]}")
    hits, _, left = re.split(r"(?m)^(有 \d+ 份没扫.*)$", run.stdout, maxsplit=1) if re.search(r"(?m)^有 \d+ 份没扫", run.stdout) else (run.stdout, "", "")
    bad += [f"扫出 {x.strip().replace(f'{tmp}/', '')}" for x in hits.split("\n") if x.strip() and "没有命中" not in x]
    bad += [f"没扫成 {x.strip().replace(f'{tmp}/', '')}" for x in left.split("\n") if x.strip() and "图" not in x.split("没扫  ")[-1]]


CHECKS = [("旧叫法清零", c1), ("名字和技能配对", c2), ("技能正文", c3), ("五种熵增", c4), ("一核五翼图", c5), ("整体架构图", c6), ("两张图都能信", c7),
          ("链接和锚点", c8), ("叫名字也能走对", c9), ("旧仓那件已定", c10), ("写法", c11), ("只动该动的", c12), ("能公开", c13)]


def main():
    if len(sys.argv) < 2 or not all(a.isdigit() and 1 <= int(a) <= len(CHECKS) for a in sys.argv[2:]):
        print(__doc__, file=sys.stderr); return 2
    N = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    repo, failed = Repo(), False
    try:
        for i in [int(a) for a in sys.argv[2:]] or range(1, len(CHECKS) + 1):
            title, check, bad = *CHECKS[i - 1], []
            check(repo, N, bad)
            bad = list(dict.fromkeys(bad))
            failed |= bool(bad)
            rest = f"；还剩 {len(bad) - 12} 处" if len(bad) > 12 else ""
            print(f"{i} {title}：" + (f"没过：{'；'.join(bad[:12])}{rest}" if bad else "过"), flush=True)
    finally:
        repo.cat.stdin.close(); repo.cat.wait()
    return 1 if failed else 0


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    signal.signal(signal.SIGHUP, lambda *_: sys.exit(129))
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as e:
        print(f"脚本出错：{type(e).__name__}: {str(e)[:300]}", file=sys.stderr)
        sys.exit(2)
