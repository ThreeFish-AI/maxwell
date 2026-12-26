"""告警清单里，还有哪些在这个工作目录的锁文件里没修掉。在仓库根跑：alerts_left.py 清单.tsv [low|medium|high|critical] [--except 放行.tsv]
每周汇总，在哪跑都行：alerts_left.py --week ThreeFish-AI/negentropy

清单怎么存见 references/presets.md。还有没修的就退出 1；没有修复版的、放行清单里点了名的只列出来，留给主人定。
"""
import collections, datetime as dt, os, pathlib, re, subprocess, sys

RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}
NAME = {"critical": "严重", "high": "高危", "medium": "中", "low": "低"}
JQ = '.[] | [.number, .security_advisory.severity, .dependency.package.ecosystem, .dependency.package.name, .dependency.manifest_path, .security_vulnerability.vulnerable_version_range, (.security_vulnerability.first_patched_version.identifier // "无"), .created_at[0:10]] | @tsv'


def ver(s):
    return ([int(x) for x in re.findall(r"\d+", re.split(r"[-+]|[ab]\d|rc", s)[0])] + [0] * 4)[:4]


def hit(v, rng):
    """版本 v 在不在受影响区间里，区间写法是 GitHub 告警里的那种：>= 1.2.0, < 1.4.1"""
    for part in rng.split(","):
        op, want = re.match(r"\s*(<=|>=|<|>|=)\s*(\S+)", part).groups()
        a, b = ver(v), ver(want)
        if not {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b, "=": a == b}[op]: return False
    return True


def locked(path):
    """锁文件里每个包的全部版本。"""
    text, out = path.read_text(), collections.defaultdict(set)
    pat = r'\[\[package\]\]\nname = "([^"]+)"\nversion = "([^"]+)"' if path.name == "uv.lock" else r"(?m)^  '?((?:@[^/\s]+/)?[^@\s'/]+)@(\d[^:()'\s]*)"
    for name, v in re.findall(pat, text): out[name.lower()].add(v)
    return out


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


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    if sys.argv[1] == "--week":
        repo = sys.argv[2]
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo): sys.exit(f"仓库写成 组织/名字：{repo}")
        r = subprocess.run(["gh", "api", f"repos/{repo}/dependabot/alerts?state=open&per_page=100", "--paginate", "--jq", JQ], capture_output=True, text=True)
        if r.returncode: sys.exit(f"没读到 {repo} 的告警：{r.stderr.strip()[:200]}")
        print("\n".join(week(repo, r.stdout.splitlines(), dt.date.today()))); sys.exit()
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
