#!/usr/bin/env python3
"""这个系列的画风：共用的只有 skeleton/ 一份，每集带一份拷贝，加一张锁单 look.lock.json。

  python3 look.py sync [集 …]       把共用那份盖到集上，更新锁单；不写集就是全部带锁单的，锁过的跳过
                                    集里有自己写过、改过的同名文件就点名、不盖；确定不要了，加 --force
  python3 look.py check [集 …]      查有没有走样，有一条不过就退出 1
  python3 look.py pin <集> <版本>   发布了，锁住：以后共用的怎么改都不动它，它自己的场景、稿子和通用骨架那几个文件也不许再动
  python3 look.py unpin <集>        要重做，解开

集写目录名或者路径。只用标准库。要渲画面才查得了的四条（橙色、字号、对比度、闪帧）在 frames.py。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parent
SERIES = HOME.name
EPISODES = HOME.parents[1] / "episodes" / SERIES
SKELETON = HOME / "skeleton"
BOOK = HOME / "README.md"
LOCK = "look.lock.json"
PACKAGE = "video/package.json"
#: 只在集里缺的时候给一份，给了就归集自己写。
SEEDS = ("script/planning.md", "video/src/scenes/index.ts", "video/src/design/voice.ts")
LESSONS = [f"s{n:02d}" for n in range(1, 18)]
#: 官方图标只有这一种颜色。
OFFICIAL = "#D97757"


class Stop(Exception):
    """做不下去，说清楚原因就退。"""


# ── 锁单和同步 ───────────────────────────────────────────────────────


def digest(path: Path, rel: str) -> str:
    data = path.read_bytes()
    if rel == PACKAGE:  # 每集的名字和简介不一样，不算进指纹；写坏了就按原样算，自然对不上
        try:
            pkg = {k: v for k, v in json.loads(data).items() if k not in ("name", "description")}
            data = json.dumps(pkg, ensure_ascii=False, sort_keys=True).encode()
        except (ValueError, AttributeError):
            pass
    return hashlib.sha256(data).hexdigest()[:16]


def shared() -> dict[str, str]:
    """共用那份现在有哪些文件，各是什么指纹。"""
    files = {p.relative_to(SKELETON).as_posix(): p for p in sorted(SKELETON.rglob("*")) if p.is_file() and p.name != ".DS_Store" and p.parent.name != "__pycache__"}
    return {rel: digest(p, rel) for rel, p in files.items() if rel not in SEEDS}


def authored(ep: Path, lock: dict) -> dict[str, str]:
    """这一集自己写的、成片要靠它渲出来的文件：参数、口播稿、src 里共用件和通用骨架以外的。锁住的时候记进锁单。"""
    src = ep / "video/src"
    skip = GENERIC | {"series-layers.json"}  # 后面这个列着全系列的集，别处加一集它就变
    files = [ep / "pipeline.toml", *(ep / "script").glob("narration*"), *(p for p in src.rglob("*") if p.relative_to(src).as_posix() not in skip)]
    rels = (p.relative_to(ep).as_posix() for p in sorted(files) if p.is_file() and not p.name.startswith("."))
    return {rel: digest(ep / rel, rel) for rel in rels if rel not in lock["files"]}


def generic(ep: Path, lock: dict) -> dict[str, str]:
    """通用骨架铺到集里的那几个文件。这个系列不改它们，锁住的时候也记，谁动了都认得出。"""
    files = [*(ep / "video/src" / x for x in GENERIC), *(p for x in AROUND for p in ep.glob(x))]
    rels = (p.relative_to(ep).as_posix() for p in sorted(files) if p.is_file())
    return {rel: digest(ep / rel, rel) for rel in rels if rel not in lock["files"]}


def read_lock(ep: Path) -> dict | None:
    path = ep / LOCK
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def write_lock(ep: Path, lock: dict) -> None:
    (ep / LOCK).write_text(json.dumps(lock, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def lesson(ep: Path) -> str:
    """目录名开头的课号，没有就是空。"""
    m = re.match(r"s\d\d(?=-|$)", ep.name)
    return m[0] if m else ""


def sync(ep: Path, force: bool = False) -> str:
    """盖共用件、写锁单。集里有跟共用那份不一样、也不是上次盖过去的文件，就是有人写过的：点名，不盖，除非 force。"""
    lock = read_lock(ep) or {"look": SERIES, "pinned": None, "files": {}}
    if lock["pinned"]:
        return f"{ep.name} 锁在 {lock['pinned']}，没动"
    now, old = shared(), lock["files"]
    touched = [r for r in sorted(now.keys() | old.keys()) if (ep / r).is_file() and digest(ep / r, r) not in (old.get(r), now.get(r))]
    if touched and not force:
        edited, mine = [r for r in touched if r in old], [r for r in touched if r not in old]
        said = [f"{what}：{'、'.join(rs)}" for what, rs in (("里有人改过共用件", edited), ("里有自己写的，跟共用件重名", mine)) if rs]
        raise Stop(f"{ep.name} {'；'.join(said)}。没盖。要留的改动搬进 {SERIES}/skeleton/，不要的加上 --force 再 sync，集里这几份就没了")
    changed = 0
    for rel in now:
        src, dst = SKELETON / rel, ep / rel
        if dst.is_file() and digest(dst, rel) == now[rel]:
            continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        if rel == PACKAGE:
            pkg = json.loads(src.read_text(encoding="utf-8"))
            own = json.loads(dst.read_text(encoding="utf-8")) if dst.is_file() else {"name": ep.name, "description": ""}
            pkg |= {k: own[k] for k in ("name", "description") if k in own}
            dst.write_text(json.dumps(pkg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        else:
            shutil.copyfile(src, dst)
        changed += 1
    for rel in old.keys() - now.keys():
        (ep / rel).unlink(missing_ok=True)
        changed += 1
    for rel in SEEDS:
        if not (ep / rel).exists():
            (ep / rel).parent.mkdir(parents=True, exist_ok=True)
            (ep / rel).write_text((SKELETON / rel).read_text(encoding="utf-8").replace("{{LESSON}}", lesson(ep) or "课号"), encoding="utf-8")
    write_lock(ep, lock | {"files": now})
    over = f"，盖掉了集里原来的 {'、'.join(touched)}" if touched else ""
    return f"{ep.name} 换了 {changed} 个文件{over}" if changed else f"{ep.name} 本来就是最新的"


# ── 扫代码 ───────────────────────────────────────────────────────────

#: 通用骨架带来的件，这个系列不用，也不改，所以不扫。写死确切的名字，别的一律扫。
GENERIC = {
    *("index.ts", "Root.tsx", "types.ts", "timing.ts", "i18n.tsx", "Main.tsx", "design/theme.ts", "visual/index.ts"),
    *(f"components/{x}.tsx" for x in ("NarrationAudio", "Subtitle", "SceneFade", "ChapterProgress", "cards", "VisualLayer", "motifs")),
    *(f"motion/{x}" for x in ("tokens.ts", "window.ts", "schedule.ts", "hooks.ts", "index.ts", "gallery.tsx")),
}
#: 通用骨架铺在 src 外面的。
AROUND = ("scripts/*.py", "video/tsconfig.json", "video/pnpm-workspace.yaml", "video/scripts/*.ts", "video/tests/unit/*.ts")
CODE = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".css"}
NAMED = set(
    "aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon darkseagreen darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue lightslategray lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab orange orangered orchid palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke yellow yellowgreen".split()
)
#: 样式值里常跟色名写在一起的词。
BESIDE = set("solid dashed dotted double groove ridge inset outset none thin medium thick to from at in top right bottom left center circle ellipse transparent currentcolor important no-repeat repeat cover contain fixed".split())
#: 念的词、写给人看的字，碰巧是色名不算。
SPOKEN = re.compile(r"(?:\bword\s*\([^()]*|\b(?:zh|en)\s*:\s*|\btext\s*\(\s*[\w.]+\s*,\s*)$")
#: 属性名、常量名里带这些词，挂的就是颜色。
TINT = set("color colour ink tint paint hue shade palette fill stroke background bg border outline shadow glow skin".split())
PARTS = r"(?:roughness|metalness|clearcoat\w*|sheen\w*|transmission|ior|iridescence\w*|reflectivity|refractionRatio|envMap\w*|emissive\w*|specular\w*|shininess|bumpScale|normalScale|flatShading|wireframe|toneMapped)"
SET = r"\s*[-+*/]?=(?!=)"
HUE = r"(?:\w*[cC]olor|emissive)"
#: 在颜色对象上改：调它的方法，或者直接写红绿蓝。
MIX = rf"(?:\.clone\(\))?\.(?:(?:set\w*|copy\w*|lerp\w*|add\w*|sub|multiply\w*|offsetHSL|convert\w*|applyMatrix3|from(?:Array|BufferAttribute))\s*\(|[rgb]{SET})"
COLOR = "颜色只认 look.json 里的名字，写成 color: 'ink' 这样"
FONT = "字体只有 'text' 和 'code' 两种，写成 font: 'code' 这样"
MATTER = "材质、灯光、镜头都由 look 管，用 mesh、box、extrude、stage、cam"
ICON = "官方图标只有 claude() 和气泡能放，别处不直接读图片"
#: 去掉注释以后整行找，字符串留着。o['color'] 这类写法先由 flatten 换成 o.color，这里只写一种。
IN_CODE = [
    (r"\b0[xX](?:_?[0-9a-fA-F]){6}\b", COLOR),
    (rf"(?<![\w$]){HUE}\s*[:=]\s*(?:[^,;{{}}()\[\]\n]*[?:|&]\s*)?(?:0[xX](?:_?[0-9a-fA-F]){{1,5}}|\d[\d_]*)(?![\w.])", COLOR),
    (r"\bnew\s+(?:\w+\.)?Color\s*\(", COLOR),
    (r"\.(?:setRGB|setHSL|setHex|setStyle|setColorName|offsetHSL|lerpHSL|lerpColors|addColors)\s*\(", COLOR),
    (rf"(?:\.|(?<![\w$.])){HUE}{MIX}", COLOR),
    (r"\b(?:fillStyle|strokeStyle|shadowColor)\s*=(?!=)[^;\n\[('\"`]*['\"`]|\.addColorStop\s*\([^,()]*,\s*['\"`](?!transparent|\$\{)", COLOR),
    (r"\bfontFamily\b|\bfont-family\b|\bFontFace\b|\.font\s*=(?!=)|@fontsource|@remotion/(?:google-)?fonts|\bloadFont\w*\s*\(", FONT),
    (r"\bfont\s*:(?:[^,;{}\n'\"`]|(['\"])(?:text|code)\1)*(['\"`])(?!(?:text|code)\2)", FONT),
    (r"\bnew\s+(?:\w+\.)?\w*(?:Material|Light|Camera|Renderer)\s*\(|\bnew\s+(?:\w+\.)?Scene\s*\(|\.material\s*=(?!=)", MATTER),
    (rf"\.material(?:\s+as\s+[\w.]+\))?\.(?!(?:opacity|transparent)\b)\w+{SET}|\.{PARTS}{SET}|[{{,]\s*{PARTS}\s*:", MATTER),
    (r"claude-mark|\.svg\b|\bnew\s+Image\s*\(|\bdrawImage\s*\(|\bcreateImageBitmap\s*\(|\b\w*TextureLoader\b|<[Ii]mg\b", ICON),
    (r"\.scale\.[xyz]\s*[-+*/]?=(?!=)", "只许等比缩放，用 setScalar，不然图标会被拉歪"),
    (r"from\s+['\"][^'\"]*\blook/[^'\"]+['\"]", "只从 look 的出口引，不直接进 look/ 里面的文件"),
    (r"from\s+['\"][^'\"]*(?:design/theme|components/(?:motifs|cards|Subtitle|ChapterProgress|SceneFade|VisualLayer)|motion/gallery|/visual)['\"]", "这是通用骨架的深底件，这个系列不用"),
]
#: 只在字符串里找。'#133' 这样三四位全是数字的多半是课号，归 paints 看。括号后面紧跟着空格的，是 rgb(${r}, …) 抹掉了变量。
IN_TEXT = [
    (r"(?:^|[\s(,:])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|(?!\d+(?![\w-]))[0-9a-fA-F]{3,4})(?![\w-])", COLOR),
    (r"\b(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color|color-mix)\((?:[^)\n]*[\d%]|\s[\s,/]*\)?|(?:in|from|srgb|xyz)\s)", COLOR),
]
NUMBER = re.compile(r"(?<![\w&/])#\d{3,4}(?![\w-])")
STYLE = re.compile(r"\b(color|background\w*|border\w*|fill|stroke|outline\w*|stopColor|floodColor|caretColor|textShadow|boxShadow)\s*[:=]\s*\{?\s*(['\"`])([^'\"`\n]*)\2")


def strip(src: str) -> tuple[str, str, list[tuple[int, str]]]:
    """去掉注释，行号不变。返回：带字符串的代码；只剩字符串内容、别的都是空格的一份；每个字符串从哪开始、写的什么。"""
    code, text = list(src), [c if c == "\n" else " " for c in src]
    strings: list[tuple[int, str]] = []
    stack: list[str] = []  # 现在在哪种引号里；"{" 是模板串里 ${ } 那一段
    opened: list[int] = []
    i, n = 0, len(src)
    while i < n:
        c, two = src[i], src[i : i + 2]
        inside = bool(stack) and stack[-1] != "{"
        if inside:
            if c == "\\":
                i += 2
                continue
            if c == stack[-1] or (c == "\n" and stack[-1] != "`"):
                stack.pop()
                start = opened.pop()
                strings.append((start, "".join(text[start + 1 : i])))
            elif stack[-1] == "`" and two == "${":
                stack.append("{")
                i += 1
            elif c != "\n":
                text[i] = c
        elif two in ("//", "/*"):
            end = src.find("\n" if two == "//" else "*/", i + 2)
            end = n if end < 0 else end + (0 if two == "//" else 2)
            code[i:end] = [x if x == "\n" else " " for x in src[i:end]]
            i = end
            continue
        elif c == "\\":
            i += 2
            continue
        elif c in "'\"`":
            stack.append(c)
            opened.append(i)
        elif stack and c == "{":
            stack.append("{")
        elif stack and c == "}":
            stack.pop()
        i += 1
    return "".join(code), "".join(text), strings


#: 第一种：点号，前后可以有 ?、! 和换行；第二种：o['color']；第三种：{'color': …}。
MEMBER = re.compile(r"""(?<=[\w$)\]])\s*(?:[?!]\s*)?(?:\.\s*(?=[A-Za-z_$])|(?:\.\s*)?\[\s*(['"`])([A-Za-z_$][\w$]*)\1\s*\])|(?<=[{,])\s*(\[\s*)?(['"`])([A-Za-z_$][\w$]*)\4\s*(?(3)\]\s*)(?=:)""")


def flatten(code: str, text: str) -> tuple[str, list[int]]:
    """取属性的几种写法都换成 o.color 这一种，规则就不用一条写几遍。另一份是每个字符在原来的代码里排第几个。"""
    flat, spot, at = [], [], 0
    for m in MEMBER.finditer(code):
        start = m.end() - len(m[0].lstrip())
        if text[start].strip():  # 字符串里的句号不算
            continue
        new = m[5] or "." + (m[2] or "")
        flat += code[at : m.start()], new
        spot += [*range(at, m.start()), *(start if i < 2 else m.end() - 1 for i in range(len(new)))]
        at = m.end()
    return "".join([*flat, code[at:]]), [*spot, *range(at, len(code))]


def paints(value: str, near: bool = False) -> bool:
    """整串就是一个样式值，里头又有颜色：'orange'、'1px solid red'、'conic-gradient(in oklch, red, gold)'。句子、路径、文件名不算。
    'Gold' 多半是个名字，'#133' 多半是课号，挂在 color、INKS 这类名字底下（near）才算颜色。"""
    words = set(re.findall(r"(?<![\w.%#/-])[a-z][\w-]*(?![\w(-]|[./]\w)", value.lower()))
    if value.isascii() and words & NAMED and (words <= NAMED | BESIDE or "gradient(" in value):
        return near or value == value.lower() or not re.fullmatch(r"[A-Za-z\s]+", value)
    styled = near or re.fullmatch(r"#(\d)\1+", value) or re.search(r"\d(?:px|em)\b|\bsolid\b|gradient\(", value)
    return bool(NUMBER.search(value) and styled)


def tinted(code: str, at: int) -> bool:
    """这个值挂在颜色的名字底下：看它自己的属性名，和外面那个 const 的名字。"""
    head = re.split(r";|=>", code[max(0, at - 400) : at])[-1]
    names = re.findall(r"\b(?:const|let|var)\s+(\w+)", head)[-1:] + re.findall(r"(\w+)\s*(?=(?::|=\{?)\s*[^,;{}\[\]]*(?:\([^;{}()\[\]]*)?$)", head)
    return bool(TINT & {w.lower().removesuffix("s") for x in names for w in re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+", x)})


def symbol(code: str, at: int, end: int) -> bool:
    """这个字符串是个代号，不上色：类型里拿 | 隔开的，type X = 后面的，拿来比较的。"""
    before, after = code[max(0, at - 80) : at].rstrip(), code[end : end + 80].lstrip()
    return bool(re.search(r"(?:(?<!\|)\||[=!]=|\bcase|\btype\s+\w+\s*=)$", before) or re.match(r"\|(?!\|)|[=!]==?", after))


def scan(src: str, inks: set[str], roles: set[str], css: bool = False) -> list[tuple[int, str, str]]:
    """一个文件里有哪些不该写的：(行号, 原文, 该怎么写)。"""
    code, text, strings = strip(src)
    if css:  # 样式表里的值不带引号，整份当字符串看；'ink' 这样的名字在这里也不认
        text, strings, inks = code, [(m.start(1), m[1].strip()) for m in re.finditer(r":\s*([^:;{}]+)", code)], set()
    flat, spot = (code, range(len(code))) if css else flatten(code, text)
    hits: dict[tuple[int, str], str] = {}
    styled = set()  # 这几个字符串连同属性名一起报过了

    def add(at: int, end: int, why: str) -> None:
        hits.setdefault((src.count("\n", 0, at) + 1, " ".join(code[at:end].split())), why)

    # const c = m.color; 以后在 c 上改，也是改颜色
    other = re.findall(rf"\b(?:const|let|var)\s+(\w+)[^=;\n]*=[^;\n]*\.{HUE}\s*(?:as\s[^;\n]*)?[;\n]", flat)
    for where, at, rules in ((flat, spot, IN_CODE + [(rf"(?<![\w$.]){x}{MIX}", COLOR) for x in other]), (text, range(len(text)), IN_TEXT)):
        for pattern, why in rules:
            for m in re.finditer(pattern, where):
                lead = len(m[0]) - len(m[0].lstrip(" \n(,:{"))
                add(at[m.start() + lead], at[m.end() - 1] + 1, why)
    for m in STYLE.finditer(flat):
        key, value, at, end = m[1], m[3], spot[m.start(2)], spot[m.end() - 1] + 1
        if (NAMED & set(re.findall(r"[a-z]+", value.lower())) or NUMBER.search(value)) and not (key == "color" and value in inks) and not symbol(code, at, end):
            add(spot[m.start()], end, COLOR)
            styled.add(at)
    for at, value in strings:
        start = at if css else at + 1
        if at in styled or value in inks or not paints(value, near=True):
            continue
        name = SPOKEN.search(code, max(0, at - 200), at) or symbol(code, at, start + len(value) + 1)
        if not name and paints(value, near=css or tinted(code, at)):
            add(start, start + len(value), COLOR)
    for m in re.finditer(r"\.scale\.set\s*\(([^()]*)\)", flat):
        if len({x.strip() for x in m[1].split(",")}) > 1:
            add(spot[m.start()], spot[m.end() - 1] + 1, "只许等比缩放，用 setScalar，不然图标会被拉歪")
    if roles:
        for m in re.finditer(rf"\b(?:const|let|var|function|class)\s+({'|'.join(sorted(roles))})\b", code):
            add(m.start(), m.end(), "跟固定角色重名，角色只用共用的那个")
    return sorted((line, found, why) for (line, found), why in hits.items())


# ── 检查 ─────────────────────────────────────────────────────────────


def check_icon(look: Path) -> list[str]:
    """图标跟 look.json 里记的是同一个文件，只有官方那一种颜色。"""
    icon = json.loads((look / "look.json").read_text(encoding="utf-8"))["icon"]
    data = (look / icon["file"]).read_bytes()
    bad = []
    if hashlib.sha256(data).hexdigest() != icon["sha256"]:
        bad.append(f"{icon['file']}  图标文件被改过，跟 look.json 里的指纹对不上")
    paints = {x.upper() for x in re.findall(r"#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)", data.decode("utf-8"))}
    if paints != {OFFICIAL} or icon["color"].upper() != OFFICIAL:
        bad.append(f"{icon['file']}  图标只能是官方的 {OFFICIAL}，现在是 {'、'.join(sorted(paints | {icon['color'].upper()}))}")
    return bad


def check_book() -> list[str]:
    """手册里 17 讲一讲一行，每行带锚点。"""
    rows = [re.findall(r'<a id="(s\d\d)"></a>', line) for line in BOOK.read_text(encoding="utf-8").splitlines() if line.startswith("|")] if BOOK.is_file() else []
    got = [r[0] for r in rows if len(r) == 1]
    lost = [x for x in LESSONS if got.count(x) != 1]
    return [f"README.md  画面表要一讲一行、每行一个锚点，这几讲不对：{'、'.join(lost)}"] if lost else []


def check_scenes(ep: Path) -> list[str]:
    """scenes/index.ts 登记的幕，跟场景文件、章节表对得上。"""
    index = ep / "video/src/scenes/index.ts"
    if not index.is_file():
        return ["video/src/scenes/index.ts  没有这个文件，幕要登记在这里"]
    src, *_ = strip(index.read_text(encoding="utf-8"))
    table = re.search(r"\bSCENES\b[^=]*=\s*\{(.*?)\}\s*;?\s*$", src, re.S | re.M)
    acts = re.findall(r"(?:^|,)\s*(\w+)\s*(?=[:,]|$)", table[1]) if table else []
    files = {p.stem for p in index.parent.glob("P*.ts*")}
    used = set(re.findall(r"from\s+['\"]\./(\w+)['\"]", src))
    chapters = ep / "video/src/chapters.json"
    want = [c["scene"] for c in json.loads(chapters.read_text(encoding="utf-8"))] if chapters.is_file() else []
    bad = [f"video/src/scenes/{x}.tsx  写了没登记，scenes/index.ts 里没有引它" for x in sorted(files - used)]
    if table is None:
        bad.append("video/src/scenes/index.ts  找不到 SCENES 这张表")
    if acts and set(acts) != set(want):
        bad.append(f"video/src/scenes/index.ts  登记的幕是 {'、'.join(acts)}，章节表里是 {'、'.join(want) or '空的'}")
    return bad


def check_plan(ep: Path) -> list[str]:
    """策划案链到手册里自己那一讲。"""
    plan = ep / "script/planning.md"
    links = re.findall(rf"\]\([^)\s]*series-assets/{re.escape(SERIES)}/README\.md#(\w+)\)", plan.read_text(encoding="utf-8")) if plan.is_file() else []
    mine = lesson(ep)
    if (mine in links) if mine else (set(links) & set(LESSONS)):
        return []
    return [f"script/planning.md  没有链到手册画面表里 {mine or '哪'} 一行，先读那一行再定画面：series-assets/{SERIES}/README.md#{mine or 's01'}"]


def check(ep: Path) -> list[str]:
    lock = read_lock(ep)
    if lock is None:
        return [f"{LOCK}  没有锁单，跑一次 look.py sync {ep.name}"]
    bad, src = [], ep / "video/src"
    for rel, want in lock["files"].items():
        if not (ep / rel).is_file():
            bad.append(f"{rel}  共用件不见了")
        elif digest(ep / rel, rel) != want:
            bad.append(f"{rel}  共用件在集里被改过；{'这一集锁着，不能动' if lock['pinned'] else '要改去共用那份改，再 sync'}")
    if lock["pinned"]:
        now, was = authored(ep, lock), lock.get("own")
        if was is None:
            bad.append(f"{LOCK}  锁的时候没记这一集自己的文件，先 look.py unpin {ep.name}，再锁一次")
        else:
            if "generic" in lock:  # 第一集 v3 锁的时候还没记这一项，没记过的不比
                now, was = now | generic(ep, lock), was | lock["generic"]
            for rel in sorted(r for r in now.keys() | was.keys() if now.get(r) != was.get(r)):
                bad.append(f"{rel}  锁住以后{'不见了' if rel not in now else '多出来的' if rel not in was else '改过'}；这一集锁在 {lock['pinned']}，要改先 look.py unpin {ep.name}")
    else:
        now = shared()
        bad += [f"{rel}  共用的改了还没同步，跑一次 look.py sync {ep.name}" for rel in sorted(now.keys() | lock["files"].keys()) if now.get(rel) != lock["files"].get(rel)]
    here = {p.relative_to(ep).as_posix() for p in (src / "look").rglob("*") if p.is_file() and p.name != ".DS_Store"}
    bad += [f"{rel}  look/ 里多出来的文件，集自己的东西放 scenes/" for rel in sorted(here - lock["files"].keys())]
    if (src / "look/look.json").is_file() and (src / "look/claude-mark.svg").is_file():
        bad += [f"video/src/look/{x}" for x in check_icon(src / "look")]
        inks = set(json.loads((src / "look/look.json").read_text(encoding="utf-8"))["color"])
        roles = set(re.findall(r"^export (?:const|class|function) (\w+)", (src / "look/cast.ts").read_text(encoding="utf-8"), re.M))
        for p in sorted(src.rglob("*")):
            rel = p.relative_to(src).as_posix()
            if p.suffix in CODE and not rel.startswith("look/") and rel not in GENERIC:
                bad += [f"video/src/{rel}:{line}  {found}  {why}" for line, found, why in scan(p.read_text(encoding="utf-8"), inks, roles, p.suffix == ".css")]
    return bad + check_scenes(ep) + check_plan(ep)


# ── 命令行 ───────────────────────────────────────────────────────────


def find(names: list[str], every: bool) -> list[Path]:
    """写了就按写的找；没写：every 是这个系列的每一集，不然只要带锁单的。"""
    if not names:
        eps = sorted(p for p in EPISODES.iterdir() if (p / "pipeline.toml").is_file() or (p / LOCK).is_file()) if EPISODES.is_dir() else []
        return eps if every else [p for p in eps if (p / LOCK).is_file()]
    found = []
    for name in names:
        ep = next((p.resolve() for p in (EPISODES / name, Path(name)) if p.is_dir()), None)
        if ep is None or ep.parent != EPISODES.resolve():
            raise Stop(f"{EPISODES} 下面没有 {name} 这一集")
        found.append(ep)
    return found


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for cmd in ("sync", "check"):
        sub.add_parser(cmd).add_argument("episodes", nargs="*")
    sub.choices["sync"].add_argument("--force", action="store_true", help="集里自己写过、改过的同名文件也盖掉")
    pin = sub.add_parser("pin")
    pin.add_argument("episode")
    pin.add_argument("version")
    sub.add_parser("unpin").add_argument("episode")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "sync":
            stuck = 0
            for ep in find(a.episodes, every=False):
                try:
                    print(sync(ep, a.force))
                except Stop as e:  # 一集盖不了，别的照盖
                    stuck += 1
                    print(f"✗ {e}", file=sys.stderr)
            return 1 if stuck else 0
        if a.cmd == "check":
            own = check_book() + [f"skeleton/video/src/look/{x}" for x in check_icon(SKELETON / "video/src/look")]
            results = [("共用那份", own)] + [(ep.name, check(ep)) for ep in find(a.episodes, every=True)]
            for name, bad in results:
                print(f"{'✗' if bad else '✓'} {name}")
                for line in bad:
                    print(f"    {line}")
            wrong = sum(len(bad) for _, bad in results)
            print(f"{len(results) - 1} 集，{f'{wrong} 处不对' if wrong else '都对'}")
            return 1 if wrong else 0
        [ep] = find([a.episode], every=False)
        lock = read_lock(ep)
        if lock is None:
            raise Stop(f"{ep.name} 没有锁单，先 sync")
        if a.cmd == "pin":
            if bad := check(ep):
                raise Stop(f"{ep.name} 还没查过，不能锁：\n    " + "\n    ".join(bad))
            mine, bones = authored(ep, lock), generic(ep, lock)
            write_lock(ep, lock | {"pinned": a.version, "own": mine, "generic": bones})
            print(f"{ep.name} 锁在 {a.version}，以后共用的怎么改都不动它；它自己的 {len(mine)} 个文件、通用骨架的 {len(bones)} 个也记下了，再动就红")
        else:
            write_lock(ep, {k: v for k, v in lock.items() if k not in ("own", "generic")} | {"pinned": None})
            print(f"{ep.name} 解开了，跑一次 sync 换成最新的")
        return 0
    except Stop as e:
        print(f"✗ {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
