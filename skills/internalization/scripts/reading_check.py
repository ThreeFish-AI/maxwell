"""精读入库的验收：在 maxwell 的工作目录里跑，约半分钟。只查机器看得准的；讲得对不对、外行懂不懂，由评审看。

  reading_check.py --number 263 --group self-evolution --corpus <语料库里的名字> [--limit 10000] [--base origin/main]
"""
import argparse, json, os, pathlib, re, subprocess, sys

HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or pathlib.Path(__file__).resolve().parents[3])
KEYS = ("title", "description", "sidebar_position", "as-of")
BIG = 1280 * 1024  # 单个文件的上限，pre-commit 也拦
PATCH = 800  # guided-learn 给外行补阙留的额度
MEDIA = (".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus", ".mp4", ".webm", ".mov", ".mkv", ".avi", ".gif", ".apng")  # 音频、视频、动图不进库
LOCAL = re.compile(r"""(?<![A-Za-z0-9_.~-])/(?:Users|home)/[^/\s'"`<>{}()|*$\\]+/""")  # 本机路径；网址里的 /home/、<名字> 这样的占位不算


def words(text):
    """guided-learn 的机械口径：汉字数加拉丁词数，代码和参考条目也算。"""
    return len(re.findall(r"[\u4e00-\u9fff]", text)) + len(re.findall(r"[A-Za-z][A-Za-z0-9'’_-]*", text))


def split(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return (m.group(1), text[m.end():]) if m else ("", text)


def links(body):
    """正文里指到仓库文件的相对链接，图片也算；代码块里的不算。"""
    body = re.sub(r"(?s)```.*?```|`[^`\n]*`", "", body)
    return [u.split("#")[0] for u in re.findall(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", body) if not re.match(r"[a-z][a-z0-9+.-]*:|#", u)]


def numbers(body):
    """小数、百分数和三位以上的整数。参考条目、代码、链接、年份和 arXiv 编号不算。"""
    body = re.split(r"(?m)^##+ .*参考", body)[0]
    body = re.sub(r"(?s)```.*?```|`[^`\n]*`|\]\([^)]*\)|https?://\S+|\b\d{4}\.\d{5}(?:v\d+)?\b|\b20\d\d(?:-\d\d(?:-\d\d)?)?\b", " ", body)
    return sorted({n.replace(",", "") for n in re.findall(r"(?<![\w.])\d[\d,]*\.\d+(?!\.\d)|(?<![\w.])\d[\d,]{2,}(?![\d.]*\w)|(?<![\w.])\d+(?=\s?%)", body)})


def leaks(root, names):
    """names 里哪些文本文件写着本机路径。带 NUL 的当二进制不看，软链看它指向哪。"""
    got = []
    for n in names:
        f = root / n
        data = os.readlink(f).encode() + b"/" if f.is_symlink() else f.read_bytes() if f.is_file() else b""
        if b"\0" not in data and LOCAL.search(data.decode(errors="replace")): got.append(n)
    return got


def check(root, a, run):
    """逐条给出 (过没过, 说的什么, 细节)。"""
    git = lambda *x: run("git", *x)[1]
    yield not git("status", "--porcelain").strip(), "改动都提交了", git("status", "--short")[:300]
    names = lambda *x: [c for c in git("diff", "-z", "--name-only", *x, f"{a.base}...HEAD").split("\0") if c]  # -z：带空格、中文的名字原样给
    changed = names()
    out = [c for c in changed if not c.startswith("docs/")]
    yield bool(changed) and not out, "只动了 docs/", "、".join(out[:5]) or "一个文件都没改"
    added = names("--no-renames", "--diff-filter=A")
    local = leaks(root, added); yield not local, "新增的文件里没有本机路径", "、".join(local[:8])
    docs = [c for c in added if re.fullmatch(rf"docs/research/{re.escape(a.group)}/{a.number}-[a-z0-9-]+\.md", c)]
    yield len(docs) == 1, f"docs/research/{a.group}/ 下新增了一篇 {a.number}", str(docs)
    if len(docs) != 1: return
    path = root / docs[0]; head, body = split(path.read_text())
    yield all(re.search(rf"(?m)^\s*{re.escape(k)}:\s*\S", head) for k in KEYS), "YAML 头写全了", f"要有 {'、'.join(KEYS)}"
    n = words(body); yield n <= a.limit + PATCH, f"字数 {n}，上限 {a.limit}（外行补阙另有 {PATCH}）", ""
    yield "——" not in body, "没有破折号", f"有 {body.count('——')} 处"
    todo = [m for m in ("TODO", "待补", "草稿警示") if m in body]; yield not todo, "没有留下占位和草稿警示", "、".join(todo)
    gone = [u for u in links(body) if not (path.parent / u).exists()]; yield not gone, "相对链接都指得到文件", "、".join(gone[:8])
    big = [c for c in added if (root / c).is_file() and (root / c).stat().st_size > BIG]; yield not big, "没有超过 1,280 KiB 的文件", "、".join(big)
    miss = [f for f in ("docs/research/readme.md", "docs/.agents/knowledge-map.md") if path.name not in (root / f).read_text()]
    yield not miss, "两处登记都有它", "没有：" + "、".join(miss)
    figs = [root / c for c in added if c.endswith(".finalize-summary.json")]
    red = [f.name for f in figs if set((json.loads(f.read_text()).get("gates") or {"": ""}).values()) != {"pass"}]
    yield bool(figs) and not red, f"{len(figs)} 张图，四道门全过", "、".join(red) or "一张图都没有"
    labs = [c for c in added if re.search(r"/assets/[a-z0-9_]+_lab\.py$", c)]; said = ""
    yield len(labs) == 1, "带了一份原型脚本", str(labs)
    for lab in labs[:1]:
        flags = [f for f in ("--selftest", "--experiments") if f in (root / lab).read_text()]
        one, two = ([run(sys.executable, "-I", lab, f) for f in flags] for _ in range(2)); said = "".join(o for _, o in one)
        yield len(flags) == 2 and all(c == 0 for c, _ in one), "原型的 --selftest 和 --experiments 都跑得通", said[-400:]
        yield one == two, "原型跑两遍输出一样", ""
    media = [c for c in added if c.lower().endswith(MEDIA)]
    yield not media, "没有新加音频、视频和动图", "、".join(media[:8])
    src = HOME / "corpus" / a.corpus
    text = "".join(f.read_text(errors="replace") for f in (src / "source.txt", src / "doc.md") if f.exists()).replace(",", "") + said.replace(",", "")
    yield bool(text), "语料库里有原文", str(src)
    odd = [x for x in numbers(body) if not re.search(rf"(?<![\d.]){re.escape(x)}(?!\d|\.\d)", text)]
    print(f"要看  {len(odd)} 个数字在原文和原型输出里都没找到，逐个说得出出处才算：{'、'.join(odd[:60])}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--number", required=True); p.add_argument("--group", required=True); p.add_argument("--corpus", required=True); p.add_argument("--limit", type=int, default=10000); p.add_argument("--base", default="origin/main")
    a = p.parse_args(); root = pathlib.Path.cwd(); bad = []

    def run(*cmd):
        r = subprocess.run([str(c) for c in cmd], cwd=root, capture_output=True, text=True, timeout=300); return r.returncode, r.stdout + r.stderr

    for ok, what, detail in check(root, a, run):
        print(("通过  " if ok else "不通过  ") + what + ("" if ok or not detail else "\n        " + detail.replace("\n", "\n        ")), flush=True)
        if not ok: bad.append(what)
    print("\n" + (f"不通过：{'；'.join(bad)}" if bad else "全部通过")); sys.exit(1 if bad else 0)
