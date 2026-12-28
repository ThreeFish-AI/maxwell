"""告警清单里，还有哪些在这个工作目录的锁文件里没修掉。在仓库根跑：alerts_left.py 清单.tsv [low|medium|high|critical] [--except 放行.tsv]
每周汇总，在哪跑都行：alerts_left.py --week ThreeFish-AI/negentropy，不写仓库名就把名下每个公开、不是 fork 的仓库看一遍，不到一分钟

清单怎么存见 references/presets.md。还有没修的就退出 1；没有修复版的、放行清单里点了名的只列出来，留给主人定。
"""
import collections, concurrent.futures as cf, datetime as dt, functools, json, os, pathlib, re, subprocess, sys, tempfile, time, tomllib

RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}
NAME = {"critical": "严重", "high": "高危", "medium": "中", "low": "低"}
JQ = '.[] | [.number, .security_advisory.severity, .dependency.package.ecosystem, .dependency.package.name, .dependency.manifest_path, .security_vulnerability.vulnerable_version_range, (.security_vulnerability.first_patched_version.identifier // "无"), .created_at[0:10]] | @tsv'


# 只有从这两处来的包，名字才能发给外面的漏洞库
PYPI = ("https://pypi.org/simple", "https://pypi.org/simple/")
NPM = re.compile(r"https?://registry\.npmjs\.org(/|$)")
REGISTRY = re.compile(r"""(?m)^[ \t]*(?:(@[^\s:=]+):)?registry[ \t]*=[ \t]*["']?([^\s"'#;]+)""")  # .npmrc 里只认这种行
# pnpm-workspace.yaml 里指源的键。有「scope 到地址」「地址到设置」几种写法，不猜，见到就停
SOURCED = re.compile(r"""(?m)(?:^[ \t]*(?:-[ \t]+)?|[{,][ \t]*)["']?(?:(?:@[^\s"':]+:)?registry|registries|namedRegistries)["']?[ \t]*:""")
PHASE = {"dev": 0, "a": 1, "alpha": 1, "b": 2, "beta": 2, "c": 3, "rc": 3, "pre": 3, "preview": 3, "post": 5, "rev": 5, "r": 5}


def ver(s):
    """版本号拿来比大小：(epoch, 正式版号, 阶段, 序号)。预发布排在正式版前面，post 排在后面，+ 后面的不算。"""
    m = re.match(r"\s*v?(?:(\d+)!)?(\d+(?:\.\d+)*)[-._]?([a-z]*)[-._]?(\d*)", s.split("+")[0].lower())
    if not m: return 0, [0] * 4, 4, 0
    epoch, release, tag, n = m.groups()
    return int(epoch or 0), ([int(x) for x in release.split(".")] + [0] * 4)[:4], PHASE.get(tag, 0) if tag or n else 4, int(n or 0)  # 认不得的后缀当预发布


def hit(v, rng):
    """版本 v 在不在受影响区间里，区间写法是 GitHub 告警里的那种：>= 1.2.0, < 1.4.1"""
    for part in rng.split(","):
        op, want = re.match(r"\s*(<=|>=|<|>|=)\s*(\S+)", part).groups()
        a, b = ver(v), ver(want)
        if not {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b, "=": a == b}[op]: return False
    return True


def sourced(text):
    """这份 pnpm-workspace.yaml 里写没写包源。注释里提到的不算。"""
    return SOURCED.search(re.sub(r"""("(?:\\.|[^"\\\n])*"|'[^'\n]*')|(?<!\S)#.*""", lambda m: m[1] or "", text.lstrip("\ufeff")))


def unparsed(name):
    sys.exit(f"{name} 里写了包源（registry、registries 或 namedRegistries），这种写法还不解析：停下不查，一个包名也没发")


def registries(path, root):
    """锁文件所在目录往上到 root 的 .npmrc 里指 registry 的行：{scope 或空串: 地址}，近的盖远的。别的行不看。
    同一段路上的 pnpm-workspace.yaml 里写了源的，停下。"""
    d, root = pathlib.Path(path).resolve().parent, pathlib.Path(root).resolve()
    dirs = [d, *(p for p in d.parents if p.is_relative_to(root))]
    for f in (p / "pnpm-workspace.yaml" for p in dirs):
        if f.is_file() and sourced(f.read_text(errors="replace")): unparsed(f.relative_to(root) if f.is_relative_to(root) else f)
    return dict(x for d in reversed(dirs) if (d / ".npmrc").is_file() for x in REGISTRY.findall((d / ".npmrc").read_text(encoding="utf-8-sig", errors="replace")))


def packages(path, root="."):
    """锁文件里的包：{(名字, 版本, 公开吗)}。公开指从 pypi.org、npm 默认源来的；本项目自己的、私有源的、git 和网址来的都不算。
    一个包都认不出来就停下：认不出不等于干净。"""
    path = pathlib.Path(path); text = path.read_text(errors="replace")
    if path.name == "uv.lock":
        try: data = tomllib.loads(text)
        except tomllib.TOMLDecodeError: data = {}
        listed = data.get("package", [])
        if any(not isinstance(p, dict) or "name" not in p for p in listed): sys.exit(f"{path} 里有认不出的条目（没有 name），没法查（格式变了或文件坏了）")
        out = {(p["name"].lower(), p.get("version", ""), p.get("source", {}).get("registry") in PYPI) for p in listed}
        seen = out or "version" in data and not any(isinstance(x, dict) for v in data.values() if isinstance(v, list) for x in v)  # 后半是真的空
    else:
        if v := re.search(r"(?m)^lockfileVersion:[ \t]*'?(5[.\d]*)", text): sys.exit(f"{path} 是 lockfileVersion {v[1]}（pnpm 7 及更早写的），这种认不了：用新版 pnpm 重新生成再查")
        text = re.sub(r"(?m)^  \? (.*)\n  : ", r"  \1:\n    ", text)  # 超过 1024 字符的键，YAML 写成「? 键」换行「: 值」
        rules, listed, entries, odd = registries(path, root), {}, 0, []
        for section in ("packages", "snapshots"):  # 来源写在 packages 里；只在 snapshots 里出现的也算装着
            for part in re.findall(rf"(?ms)^{section}:\n(.*?)(?=^\S|\Z)", text):
                for entry in re.split(r"(?m)^  (?=\S)", part)[1:]:
                    head, _, body = entry.partition("\n"); entries += 1
                    key = head.rstrip().removesuffix(" {}").removesuffix(":").strip("'\"").removeprefix("/").split("(")[0]
                    if not (m := re.match(r"(?:([^@/\s]+)/)?((?:@[^/@\s]+/)?[^@/\s]+)@(.+)$", key)):
                        if own := re.search(r"(?m)^    name: *'?([^\s'\"]+)", body): listed.setdefault((own[1].lower(), key), False)  # git 来的旧写法，名字写在条目里
                        else: odd.append(key)
                        continue
                    host, name, ref = m.groups()  # host 是旧写法里写在包名前面的别处的源
                    url = re.search(r"\btarball: ?([^\s,}]+)", body)
                    source = url[1] if url else rules.get(name.split("/")[0] if name[0] == "@" else "", rules.get("", "https://registry.npmjs.org/"))
                    listed.setdefault((name.lower(), ref), bool(not host and ref[0].isdigit() and not re.search(r"\b(directory|repo): ", body) and NPM.match(source)))
        if odd: sys.exit(f"{path} 里有 {len(odd)} 条认不出（{'、'.join(odd[:3])}），没法查（格式变了或文件坏了）")
        out = {(*key, public) for key, public in listed.items()}
        seen = out if entries else re.search(r"(?m)^lockfileVersion:", text) and not re.search(r"(?m)^ +version: (?!link:|file:)", text)
        out |= {(name.lower(), ref, False) for name, ref in re.findall(r"(?m)^ +'?([^\s':]+)'?:\n +specifier: .*\n +version: '?((?:link|file):[^\s']*)", text)}
    if not seen: sys.exit(f"{path} 里一个包都认不出来，没法查（格式变了或文件坏了）")
    return out


def locked(path):
    """锁文件里每个包的全部版本。"""
    out = collections.defaultdict(set)
    for name, v, _ in packages(path):
        if v[:1].isdigit(): out[name].add(v)
    return out


def unasked(names):
    return f"没问 {len(names)} 个（本项目自己的、私有源的、git 和网址来的，名字不发出去）：{'、'.join(sorted(names))}"


def norm(pkg, eco):
    return re.sub(r"[-_.]+", "-", pkg.lower()) if eco == "pip" else pkg.lower()


def lock_of(man):
    """告警点名 package.json 的，看仓库根那份锁文件。"""
    return "pnpm-lock.yaml" if man.endswith("package.json") else man


def lockfiles():
    """当前目录下的锁文件，不进依赖目录和隐藏目录。"""
    out = set()
    for d, subs, files in os.walk("."):
        subs[:] = [s for s in subs if s != "node_modules" and not s.startswith(".")]
        out |= {os.path.normpath(os.path.join(d, f)) for f in files if f in ("uv.lock", "pnpm-lock.yaml")}
    return out


def scan(lines, floor, waived=()):
    """回 (没修掉的, 没有修复版的, 放行的, 这里已经没有的锁文件)。
    每个漏洞拿去比这里所有的锁文件，不只比告警点名的那份：锁文件搬了家、别的程序换过版本，都要等合进默认分支才会冒新告警。"""
    seen = collections.defaultdict(collections.Counter)
    for num, sev, eco, pkg, man, rng, fix, _ in (x.split("\t") for x in lines if x.strip()):
        if RANK[sev] >= RANK[floor]: seen[man][sev, eco, norm(pkg, eco), pkg, rng, fix] += 1
    vulns = collections.Counter()
    for c in seen.values(): vulns |= c
    free = {(norm(x.split("\t")[3], x.split("\t")[2]), lock_of(x.split("\t")[4]), x.split("\t")[5]) for x in waived if x.strip()}
    left, stuck, passed = [], [], []
    for f in sorted(lockfiles()):
        got = locked(pathlib.Path(f))
        for (sev, eco, name, pkg, rng, fix), n in sorted(vulns.items()):
            bad = sorted(v for v in got[name] if hit(v, rng)) if (eco == "pip") == f.endswith("uv.lock") else []
            if bad: (stuck if fix == "无" else passed if (name, f, rng) in free else left).extend([(sev, pkg, ",".join(bad), fix, f)] * n)
    return left, stuck, passed, {m for m in seen if not pathlib.Path(m).exists()}


def week(repo, lines, today):
    """每周那一段：总数，近 7 天新开的高危以上。数的是默认分支，feature 上修好了要等合进去才会降。"""
    rows, since = [x.split("\t") for x in lines if x.strip()], (today - dt.timedelta(days=7)).isoformat()
    n = collections.Counter(r[1] for r in rows)
    out = [f"{repo} 默认分支上开着 {len(rows)} 条：" + "、".join(f"{NAME[s]} {n[s]}" for s in NAME if n[s])] if rows else [f"{repo} 没有开着的告警"]
    new = collections.defaultdict(list)
    for r in rows:
        if r[7] >= since and RANK[r[1]] >= 2: new[r[1], r[3], r[6]].append(r[4])
    out.append(f"近 7 天新开的高危以上 {sum(map(len, new.values()))} 条" + ("：" if new else ""))
    for (s, pkg, fix), where in sorted(new.items(), key=lambda kv: (-RANK[kv[0][0]], kv[0])):
        files = sorted(set(where))
        out.append(f"  {NAME[s]} {pkg}，" + ("没有修复版" if fix == "无" else f"修复版 {fix}") + f"，{len(where)} 条，在 {files[0]}" + (f" 等 {len(files)} 个锁文件" if len(files) > 1 else ""))
    return out


def api(path, *more):
    """gh api 只读一次；网络断了、卡住了再试两次，GitHub 明确回绝的不重试。"""
    for wait in (2, 5, 0):
        try: r = subprocess.run(["gh", "api", path, *more], capture_output=True, timeout=40)
        except subprocess.TimeoutExpired: r = subprocess.CompletedProcess(path, 1, b"", "40 秒没回话".encode())
        if r.returncode == 0 or b"(HTTP 4" in r.stderr: break
        time.sleep(wait)
    return r.stdout.decode(errors="replace"), r.stderr.decode(errors="replace").strip()[:160] if r.returncode else ""


def lockfiles_of(repo, into):
    """默认分支上的锁文件取到 into 里，不克隆。pnpm 的连同往上到仓库根的 .npmrc，只留指 registry 的那几行。"""
    text, bad = api(f"repos/{repo}/git/trees/HEAD?recursive=1")
    if bad: return [] if "empty" in bad else sys.exit(bad)  # 空仓库没有文件
    got = json.loads(text)
    if got["truncated"]: sys.exit("文件太多，清单没读全")
    out, blobs = [], {x["path"]: x["sha"] for x in got["tree"] if x["type"] == "blob"}
    @functools.cache
    def fetch(path):
        body, bad = api(f"repos/{repo}/git/blobs/{blobs[path]}", "-H", "Accept: application/vnd.github.raw+json")
        if bad: sys.exit(f"{path} 没取到：{bad}")
        return body.lstrip("\ufeff")
    for path in blobs:
        p = pathlib.PurePosixPath(path)
        if p.name not in ("uv.lock", "pnpm-lock.yaml"): continue
        f = pathlib.Path(into, str(len(out)), p.name); f.parent.mkdir(); f.write_text(fetch(path)); out.append((str(f), path))
        if p.name == "pnpm-lock.yaml":
            for up in p.parents:
                if (ws := str(up / "pnpm-workspace.yaml")) in blobs and sourced(fetch(ws)): unparsed(ws)
            found = [x for up in reversed(p.parents) if (rc := str(up / ".npmrc")) in blobs for x in REGISTRY.findall(fetch(rc))]
            (f.parent / ".npmrc").write_text("".join(f"{scope}{':' if scope else ''}registry={url}\n" for scope, url in found))
    return out


def one(repo, today):
    """一个仓库那一段：读得到告警就用告警，读不到就拿锁文件去问公开漏洞库。"""
    text, bad = api(f"repos/{repo}/dependabot/alerts?state=open&per_page=100", "--paginate", "--jq", JQ)
    if not bad: return week(repo, text.splitlines(), today)
    if "Dependabot alerts are" not in bad: sys.exit(f"没读到 {repo} 的告警：{bad}")
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import osv_left
    with tempfile.TemporaryDirectory(prefix="alerts-left-") as d:
        names, skipped = dict(lockfiles_of(repo, d)), set()
        if not names: return []
        try: left, stuck, _, _ = osv_left.scan(list(names), "high", root=d, skipped=skipped)
        except SystemExit as e:
            why = str(e)
            for local, path in names.items(): why = why.replace(local, path)  # 说仓库里的路径
            sys.exit(why)
    same = collections.defaultdict(list)
    for sev, pkg, v, fix, i, f in left + stuck: same[pkg, v].append((RANK[sev], sev, fix, i, names[f]))
    out = [f"{repo} 按 {len(names)} 份锁文件查，高危以上 {len(same)} 个包" + ("：" if same else "")]
    for (pkg, v), rows in sorted(same.items(), key=lambda kv: (-max(kv[1])[0], kv[0])):
        fixes, where = {r[2] for r in rows}, sorted({r[4] for r in rows}); best = max(fixes - {"无"}, key=ver, default="")
        out.append(f"  {NAME[max(rows)[1]]} {pkg} {v}，" + (f"升到 {best}" + ("，还剩没有修复版的" if "无" in fixes else "") if best else "没有修复版") + f"，{len({r[3] for r in rows})} 条，在 {where[0]}" + (f" 等 {len(where)} 个锁文件" if len(where) > 1 else ""))
    if skipped: out.append(f"  {unasked(skipped)}")
    return out


def everywhere(today, repos=()):
    """点到的仓库各一段，没点名就是名下每个公开、不是 fork 的。回 (各段, 没查成的)。"""
    r = not repos and subprocess.run(["gh", "repo", "list", "--source", "--visibility", "public", "--limit", "1000", "--json", "nameWithOwner", "--jq", ".[].nameWithOwner"], capture_output=True, text=True, timeout=60)
    if r and r.returncode: sys.exit(f"没读到名下有哪些仓库：{r.stderr.strip()[:200]}")
    def safe(repo):
        try: return one(repo, today), None
        except (SystemExit, Exception) as e: return [], f"{repo} 没查成：{e}"
    repos = repos or sorted(r.stdout.split())
    with cf.ThreadPoolExecutor(8) as ex: got = list(ex.map(safe, repos))
    bad = [b for _, b in got if b]; quiet = [n for n, (rows, b) in zip(repos, got) if not rows and not b]
    return [x for rows, _ in got for x in rows] + ([f"没有锁文件，查不了版本：{'、'.join(quiet)}"] if quiet else []), bad


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    if sys.argv[1] == "--week":
        repos, today = sys.argv[2:], dt.date.today()
        if bad := [x for x in repos if not re.fullmatch(r"[\w.-]+/[\w.-]+", x)]: sys.exit(f"仓库写成 组织/名字：{bad[0]}")
        rows, bad = everywhere(today, repos)
        print("\n".join(rows + bad)); sys.exit(bool(bad))
    args = sys.argv[1:]; waived = pathlib.Path(args.pop(args.index("--except") + 1)).read_text().splitlines() if "--except" in args else ()
    args = [x for x in args if x != "--except"]
    left, stuck, passed, gone = scan(pathlib.Path(args[0]).read_text().splitlines(), args[1] if len(args) > 1 else "high", waived)
    for say, rows in (("", left), ("放行：", passed)):
        same = collections.defaultdict(list)
        for *what, p in rows: same[tuple(what)].append(p)
        for (sev, pkg, bad, fix), ps in sorted(same.items(), key=lambda kv: (-RANK[kv[0][0]], kv[0])):
            k = len(set(ps)); print(f"{say}{sev:8} {pkg} {bad} → {fix}  {min(ps)}" + (f" 等 {k} 个锁文件" if k > 1 else "") + f"  ×{len(ps)}")
    for sev, pkg, bad, _, p in sorted(set(stuck)): print(f"没有修复版，要主人定：{sev} {pkg} {bad}  {p}")
    print(f"没修掉 {len(left)} 条，放行 {len(passed)} 条，没有修复版 {len(stuck)} 条；清单里有 {len(gone)} 个锁文件这里已经没有了")
    sys.exit(bool(left))
