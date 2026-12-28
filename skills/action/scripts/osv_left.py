"""锁文件里装着的公开包，拿去问 OSV 公开漏洞库还中不中。在仓库根跑：osv_left.py [low|medium|high|critical] [--except 放行.tsv]

跟 alerts_left.py 的分工：告警只扫默认分支，那边修好了、这个分支的新文件又带进来的，它看不见。
这里不看告警开没开，只看眼前的锁文件。中了就退出 1；没有修复版的、放行清单里点了名的只列出来。
放行清单一行一条：GHSA 编号<TAB>锁文件<TAB>版本，几个就用逗号隔开<TAB>理由。写到版本：同一个包在一份锁文件里常有几条大版本线，一条卡住了，另一条可能升得动。
只把 pypi.org 和 npm 默认源来的包名和版本发给 api.osv.dev，别的单列一行「没问」。私有 scope 要写在仓库的 .npmrc 里才会跳过；
源写在 pnpm-workspace.yaml 里的（registry、registries、namedRegistries）还不解析，停下不查。
"""
import collections, concurrent.futures as cf, json, pathlib, sys, urllib.request

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from alerts_left import NAME, RANK, lockfiles, packages, unasked, ver

API = "https://api.osv.dev/v1/"
LEVEL = {"LOW": "low", "MODERATE": "medium", "MEDIUM": "medium", "HIGH": "high", "CRITICAL": "critical"}


def ask(path, body=None):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None, headers={"Content-Type": "application/json"})
    for left in (2, 1, 0):
        try:
            with urllib.request.urlopen(req, timeout=40) as r: return json.load(r)
        except OSError:
            if not left: raise


def fixed(vuln, eco, name, version):
    """这条漏洞在 version 之后最早的修复版；没有就回「无」。"""
    got = [e["fixed"] for a in vuln.get("affected", []) if a["package"]["ecosystem"] == eco and a["package"]["name"].lower() == name
           for r in a.get("ranges", []) if r["type"] != "GIT" for e in r["events"] if "fixed" in e and ver(e["fixed"]) > ver(version)]
    return min(got, key=ver) if got else "无"


def scan(files, floor, waived=(), root=".", skipped=None):
    """回 (中了的, 没有修复版的, 放行的, 查了几个版本)，前三样每条是 (级别, 包, 版本, 修复版, 编号, 锁文件)。
    root 是找 .npmrc 最远到哪一层；没问的包名记进 skipped。"""
    where = collections.defaultdict(set)
    for f in files:
        eco = "PyPI" if f.endswith("uv.lock") else "npm"
        for name, v, public in packages(f, root):
            if public: where[eco, name, v].add(f)
            elif skipped is not None: skipped.add(name)
    keys = sorted(where); found = collections.defaultdict(set)
    for i in range(0, len(keys), 1000):
        asking = [(k, {"package": {"ecosystem": k[0], "name": k[1]}, "version": k[2]}) for k in keys[i:i + 1000]]
        while asking:  # 一次没回完的带着 next_page_token 接着要
            res = ask("querybatch", {"queries": [q for _, q in asking]})["results"]
            for (k, _), r in zip(asking, res):
                for x in r.get("vulns") or []: found[x["id"]].add(k)
            asking = [(k, {**q, "page_token": r["next_page_token"]}) for (k, q), r in zip(asking, res) if r.get("next_page_token")]
    with cf.ThreadPoolExecutor(12) as ex: info = dict(zip(found, ex.map(lambda i: ask("vulns/" + i), found)))
    free = {(i, f, v) for i, f, versions, *_ in (x.split("\t") for x in waived if x.strip()) for v in versions.split(",")}
    left, stuck, passed = [], [], []
    for i, v in info.items():
        if v.get("withdrawn"): continue
        sev = LEVEL.get((v.get("database_specific") or {}).get("severity", ""), "high")  # 没写级别的按高危看，宁可多列
        if RANK[sev] < RANK[floor]: continue
        # 同一条漏洞 PYSEC 和 GHSA 常各登记一份：对应的 GHSA 这次也报了同一个版本，才只算 GHSA
        twins = [found[a] for a in v.get("aliases", []) if not i.startswith("GHSA-") and a.startswith("GHSA-") and a in info and not info[a].get("withdrawn")]
        for eco, name, version in found[i]:
            if any((eco, name, version) in t for t in twins): continue
            fix = fixed(v, eco, name, version)
            for f in where[eco, name, version]: (passed if (i, f, version) in free else stuck if fix == "无" else left).append((sev, name, version, fix, i, f))
    return left, stuck, passed, len(keys)


if __name__ == "__main__":
    if {"-h", "--help"} & set(sys.argv): print(__doc__); sys.exit()
    args = sys.argv[1:]; waived = pathlib.Path(args.pop(args.index("--except") + 1)).read_text().splitlines() if "--except" in args else ()
    args = [x for x in args if x != "--except"]; floor = args[0] if args else "high"
    if floor not in RANK: sys.exit(f"级别只认 {'、'.join(RANK)}，不认得 {floor}")
    files, skipped = sorted(lockfiles()), set()
    left, stuck, passed, n = scan(files, floor, waived, skipped=skipped)
    for say, rows in (("", left), ("没有修复版：", stuck), ("放行：", passed)):
        same = collections.defaultdict(set)
        for *what, f in rows: same[tuple(what)].add(f)
        for (sev, name, v, fix, i), fs in sorted(same.items(), key=lambda kv: (-RANK[kv[0][0]], kv[0])):
            print(f"{say}{NAME[sev]} {name} {v} → {fix}  {i}  {min(fs)}" + (f" 等 {len(fs)} 个锁文件" if len(fs) > 1 else ""))
    if skipped: print(unasked(skipped))
    print(f"查了 {len(files)} 个锁文件、{n} 个不重样的版本：中了 {len(left)} 条，没有修复版 {len(stuck)} 条，放行 {len(passed)} 条")
    sys.exit(bool(left))
