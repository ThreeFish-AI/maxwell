"""法器带进来的锁文件里有哪些公开漏洞，哪些是仓库里别的锁文件原来就有的：在仓库根跑。"""
import collections, importlib.util, subprocess, sys
sys.dont_write_bytecode = True; sys.path.insert(0, "skills/action/scripts")
spec = importlib.util.spec_from_file_location("osv_left", "skills/action/scripts/osv_left.py"); o = importlib.util.module_from_spec(spec); spec.loader.exec_module(o)
files = sorted(o.lockfiles()); mine = [f for f in files if f.startswith("skills/arsenal/")]; print("法器的锁文件：", *mine, sep="\n  ")
left, stuck, passed, n = o.scan(files, "low"); rows = left + stuck
old = {r[:5] for r in rows if not r[5].startswith("skills/arsenal/")}; got = collections.defaultdict(list)
for r in rows:
    if r[5].startswith("skills/arsenal/"): got[r[:5]].append(r[5].split("/")[4])
print(f"一共 {sum(map(len, got.values()))} 条（一份锁文件里一条漏洞算一条），{len(got)} 个不重样的，其中仓库里原来没有的 {sum(k not in old for k in got)} 个")
for (sev, name, v, fix, i), where in sorted(got.items(), key=lambda kv: (-o.RANK[kv[0][0]], kv[0])): print(f"{o.NAME[sev]} | {name} {v} → {fix} | {i} | {'、'.join(sorted(where))} | {'原来就有' if (sev, name, v, fix, i) in old else '新的'}")
