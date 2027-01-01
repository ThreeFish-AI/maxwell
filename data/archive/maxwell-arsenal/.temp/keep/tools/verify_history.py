"""verify_history.py <老克隆目录> <改写后的目录> <名字>：逐笔对，不抽样。作者、提交人、日期、父提交、说明、整棵树。"""
import pathlib, re, subprocess, sys
sys.path.insert(0, str(pathlib.Path(sys.argv[4]))); sys.dont_write_bytecode = True
import rules
old, new, name = f"{sys.argv[1]}/{sys.argv[3]}", f"{sys.argv[2]}/{sys.argv[3]}", sys.argv[3]
def git(at, *a, feed=None): return subprocess.run(["git", "-C", at, *a], input=feed, capture_output=True, check=True).stdout
def commits(at, tip):
    raw = git(at, "log", "--format=%H%x01%P%x01%an%x01%ae%x01%ad%x01%cn%x01%ce%x01%cd%x01%B%x00", "--date=raw", tip).decode()
    return {f[0]: f[1:] for r in raw.split("\0") if (f := r.lstrip("\n").split("\x01")) and len(f) == 9}
def tree(at, c): return {p.decode(): m.split()[0] + b" " + m.split()[2] for row in git(at, "ls-tree", "-r", "-z", c).split(b"\0") if row for m, p in [row.split(b"\t", 1)]}
a, b = commits(old, rules.PINS[name]), commits(new, "HEAD")
pairs = dict(x.split() for x in pathlib.Path(new, ".git/filter-repo/commit-map").read_text().splitlines()[1:])
bad, dropped, empty = [], set(), []
if len(a) != len(b) or set(pairs) != set(a) or set(pairs.values()) != set(b): bad.append(f"笔数对不上：{len(a)} → {len(b)}")
for o, n in pairs.items():
    x, y = a[o], b[n]
    if [pairs[p] for p in x[0].split()] != y[0].split(): bad.append(f"{o[:7]} 父提交")
    for k, what in enumerate(("作者", "作者邮箱", "作者日期", "提交人", "提交人邮箱", "提交日期"), 1):
        if x[k] != y[k]: bad.append(f"{o[:7]} {what}：{x[k]} → {y[k]}")
    if rules.said(name, x[7]) != y[7]: bad.append(f"{o[:7]} 说明对不上")
    was, now = tree(old, o), tree(new, n); gone = {p for p in was if rules.dropped(p)}; dropped |= gone
    if {f"skills/arsenal/{name}/{p}": v for p, v in was.items() if p not in gone} != now: bad.append(f"{o[:7]} 树对不上")
    if len(y[0].split()) == 1 and git(new, "rev-parse", f"{n}^{{tree}}") == git(new, "rev-parse", f"{y[0]}^{{tree}}"): empty.append(f"{o[:7]} {x[7].splitlines()[0]}")
allnames = {p for p in git(new, "log", "--format=", "-m", "--name-only", "--no-renames", "-z", "HEAD").decode().split("\0") if p.strip()}
odd = sorted(p for p in allnames if re.search(r"(?i)\.(png|jpe?g|gif|webp|svg|html?|mp[34]|wav|m4a|mov|pdf|ico)$", p))
text = "\0".join(v[7] for v in b.values())
hashes = re.findall(r"(?<![A-Za-z0-9_])#\d+", text); ats = [m for m in re.findall(r"(?<![A-Za-z0-9_.+-])@[A-Za-z0-9][\w-]*", text)]
print(f"{'过' if not bad and not odd and not hashes and not ats else '没过'} {name}：{len(b)} 笔逐笔对过（{sum(len(v[0].split()) > 1 for v in b.values())} 笔合并），作者、日期、说明、整棵树都一样；历史里没带 {len(dropped)} 个路径的图和页，剩下的图、页、音视频 {odd}；裸 #数字 {hashes[:5]}，裸 @名字 {ats[:5]}；空提交 {empty}")
for x in bad[:20]: print("  ", x)
