"""negentropy 做过的视频，原样收进家目录 data/videos/。它们是成品，不重制；原件只读，不动。只用标准库。

  videos.py pull     收三样：finished/ 成片、字幕和配音，source/ 每集的内容工程，takes/ 配音原始素材
                     可以重复跑：前后两样不删文件，同名的会用原件盖掉；source/ 跟仓库走；收完拿原件逐个比对，写 SHA256SUMS 和 README.md
  videos.py check    家里这份跟 SHA256SUMS 逐个对，几秒

只收 SERIES 里列的系列。同一块盘上用 APFS 克隆，几乎不占空间。
"""
import concurrent.futures as cf, datetime as dt, hashlib, io, json, os, pathlib, re, shutil, subprocess, sys, tarfile

HOME = pathlib.Path(os.environ.get("MAXWELL_HOME") or pathlib.Path(__file__).resolve().parents[3])
OUT = HOME / "data/videos"
REPO = HOME / "data/repos/negentropy"  # 指到本机克隆的软链，只读
REF, TREE = "origin/feature/1.x.x", "apps/negentropy-influence"
FILMS = pathlib.Path(os.environ.get("VIBE_VIDEO_DELIVER_ROOT") or "~/Documents/video").expanduser()
TAKES = pathlib.Path(os.environ.get("VIBE_VIDEO_TTS_STORE") or "~/Library/Application Support/vibe-video/tts-store").expanduser()
RENAMED = {"horizon-context": "拆解 Horizon Context：含义怎么治理、答案怎么可信"}  # 改过标题的集，成片还叫旧名字
SERIES = ("agent-infra", "claude-code-chapters", "claude-code-explained", "context-layer", "self-evolution", "统一开场.mp4")


def git(*args):
    return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, check=True).stdout


def episodes():
    """仓库历史里出现过的集目录名，改过名的也算。"""
    log = git("log", REF, "--format=", "--name-only", "--", "apps/*influence*", "apps/*video*").decode()
    return {m[1] for m in re.finditer(r"(?m)/([^/\n]+)/(?:narration\.md|storyboard\.md|pipeline\.toml|video/package\.json)$", log)}


def takes():
    """改过名的集，素材库里新名字是指到旧目录的软链：链接和它指的目录都收，实体目录排前面。"""
    names = episodes() & {p.name for p in TAKES.iterdir()}
    names |= {os.readlink(TAKES / n) for n in names if (TAKES / n).is_symlink()}
    if odd := [n for n in names if "/" in n or not (TAKES / n).is_dir()]: sys.exit(f"素材库里这几项认不出来，先看一眼：{odd}")
    return sorted(names, key=lambda n: ((TAKES / n).is_symlink(), n))


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(1 << 20): h.update(b)
    return h.hexdigest()


def digests(base):
    """base 下每个文件的哈希；访达的 .DS_Store 不算。"""
    got = [f for f in sorted(base.rglob("*")) if f.is_file() and not f.is_symlink() and f.name != ".DS_Store"]
    with cf.ThreadPoolExecutor(4) as ex:
        return dict(zip((f.relative_to(base).as_posix() for f in got), ex.map(digest, got)))


def clone(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["/bin/cp", "-cpR", str(src), str(dst.parent) + "/"], check=True)


def pull():
    wrong = []
    for kind, root, names in (("finished", FILMS, [n for n in SERIES if (FILMS / n).exists()]),
                              ("takes", TAKES, takes())):
        for n in names:
            src, dst = root / n, OUT / kind / n
            clone(src, dst)
            if src.is_symlink(): wrong += [] if os.readlink(src) == os.readlink(dst) else [f"{kind}/{n}"]
            elif src.is_file(): wrong += [] if digest(src) == digest(dst) else [f"{kind}/{n}"]
            else:
                want, have = digests(src), digests(dst)
                wrong += [f"{kind}/{n}/{f}" for f, h in want.items() if have.get(f) != h]
    commit = git("rev-parse", REF).decode().strip()
    with tarfile.open(fileobj=io.BytesIO(git("archive", commit, TREE))) as t:
        blobs = {m.name[len(TREE) + 1:]: t.extractfile(m).read() for m in t if m.isfile()}
    shutil.rmtree(OUT / "source", ignore_errors=True)
    for name, body in blobs.items():
        f = OUT / "source" / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(body)
    for f in OUT.rglob(".DS_Store"): f.unlink()
    if wrong: sys.exit("跟原件不一样，没写清单：\n" + "\n".join(wrong[:20]))
    have = digests(OUT)
    have = {k: v for k, v in have.items() if k not in ("SHA256SUMS", "README.md")}
    (OUT / "SHA256SUMS").write_text("".join(f"{h}  {k}\n" for k, h in have.items()))
    size = lambda p: sum(f.stat().st_size for f in (OUT / p).rglob("*") if f.is_file()) / 1e6
    row = {k: (sum(x.startswith(k + "/") for x in have), size(k)) for k in ("finished", "source", "takes")}
    films = sum(k.startswith("finished/") and k.endswith(".mp4") for k in have)
    nofilm, notake = ("、".join(f"《{x}》" for x in g) or "没有" for g in gaps(have))
    (OUT / "README.md").write_text(f"""# negentropy 做过的视频

成品，原样留存，不重制。主人点名要改哪一集，再按 `vibe-video` 去原仓改，改完重跑 `python3 skills/influence/scripts/videos.py pull`。

| 目录 | 是什么 | 从哪来 | 多少 |
|---|---|---|---|
| `finished/` | {films} 个视频，连同字幕和配音，各版本都在 | 本机的视频交付目录 | {row["finished"][0]} 个文件，{row["finished"][1]:,.0f} MB |
| `source/` | 每集的取证、策划、逐字稿、分镜、画面源码，加实拍项目和分集表 `series.json` | negentropy 仓库 `{TREE}`，提交 `{commit[:9]}` | {row["source"][0]} 个文件，{row["source"][1]:,.0f} MB |
| `takes/` | 每句旁白合成出来的原始素材，按集目录名放；改过名的集，新名字是指到旧目录的软链 | vibe-video 的本机素材库 | {row["takes"][0]} 个文件，{row["takes"][1]:,.0f} MB |

归档目录里没有成片的集：{nofilm}。素材库里没有配音素材的集：{notake}。

收于 {dt.date.today()}，跟原件逐个比过。核对：`python3 skills/influence/scripts/videos.py check`。
""")
    print(f"收好了，跟原件逐个一致：{films} 个视频；" + "；".join(f"{k} {n} 个文件 {mb:,.0f} MB" for k, (n, mb) in row.items()))


def gaps(names):
    """现在的分集表里，哪几集没有成片、哪几集没有素材。成片按集标题认，交付时就是这么起名的。"""
    eps = [e for s in json.loads((OUT / "source/series.json").read_text())["seriesList"] for e in s["episodes"]]
    flat = lambda s: re.sub(r"[\W_]+", "", s)
    films = [flat(pathlib.PurePosixPath(k).name) for k in names if k.startswith("finished/") and k.endswith(".mp4")]
    return ([e["title"] for e in eps if not any(f.startswith((flat(e["title"]), flat(RENAMED.get(e["slug"], e["title"])))) for f in films)],
            [e["title"] for e in eps if not (OUT / "takes" / pathlib.PurePosixPath(e.get("path") or e["slug"]).name).is_dir()])


def check():
    want = dict(reversed(l.split("  ", 1)) for l in (OUT / "SHA256SUMS").read_text().splitlines())
    have = {k: v for k, v in digests(OUT).items() if k not in ("SHA256SUMS", "README.md")}
    bad = [f"少了 {k}" for k in want if k not in have] + [f"变了 {k}" for k in want if k in have and have[k] != want[k]] + [f"多了 {k}" for k in have if k not in want]
    print("\n".join(bad[:20] + [f"{len(want)} 个文件，{len(bad)} 个不对"]))
    return 1 if bad else 0


if __name__ == "__main__":
    if sys.argv[1:] == ["pull"]: pull()
    elif sys.argv[1:] == ["check"]: sys.exit(check())
    else: sys.exit(__doc__)
