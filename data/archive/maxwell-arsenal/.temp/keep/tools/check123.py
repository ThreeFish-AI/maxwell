"""check123.py <老克隆目录> <maxwell 工作区> <规则目录> <提交>：清单 1、2，逐份文件对。"""
import concurrent.futures as cf, pathlib, re, subprocess, sys
sys.path.insert(0, sys.argv[3]); sys.dont_write_bytecode = True
import rules
SRC, TOP, AT = sys.argv[1], sys.argv[2], sys.argv[4]
def git(at, *a): return subprocess.run(["git", "-C", at, *a], capture_output=True, check=True).stdout.decode()
def tree(at, rev, *path): return {p: m.split()[0] + " " + m.split()[2] for row in git(at, "ls-tree", "-r", "-z", rev, *path).split("\0") if row for m, p in [row.split("\t", 1)]}
now, total, fine = tree(TOP, AT, "skills/arsenal/"), 0, True
for name, pin in rules.PINS.items():
    old = tree(f"{SRC}/{name}", pin); pre = f"skills/arsenal/{name}/"
    gone = sorted(p for p in old if pre + p not in now); diff = sorted(p for p in old if pre + p in now and now[pre + p] != old[p]); extra = sorted(p[len(pre):] for p in now if p.startswith(pre) and p[len(pre):] not in old)
    print(f"清单 1  {name}：老的 {len(old)} 份，新位置有 {len(old) - len(gone)} 份，内容或权限变了 {len(diff)} 份，多出 {len(extra)} 份；没带的 {len(gone)} 份：{'、'.join(p.rsplit('/', 1)[-1] for p in gone) or '无'}")
    fine &= all(re.search(r"\.png$|\.visual-check\.html$", p) for p in gone) and not diff and not extra
    texts = [p for p in old if not rules.dropped(p)]
    fmt = "--format=%an%x01%ae%x01%ad%x01%s"
    def log(p):
        a, b = git(f"{SRC}/{name}", "log", fmt, "--date=raw", pin, "--", p), git(TOP, "log", fmt, "--date=raw", AT, "--", pre + p)
        a = "\n".join("\x01".join([*x.split("\x01")[:3], rules.said(name, x.split("\x01")[3])]) for x in a.splitlines())
        return p, a.count("\n") + 1, a == b.strip("\n")
    with cf.ThreadPoolExecutor(4) as ex: got = list(ex.map(log, texts))
    bad = [p for p, _, ok in got if not ok]; fine &= not bad
    print(f"清单 2  {name}：{len(texts)} 份文字文件逐份 git log，共 {sum(n for _, n, _ in got)} 笔次，作者、日期、标题对不上的 {len(bad)} 份 {bad[:3]}")
names = {p for p in git(TOP, "log", "--format=", "-m", "--name-only", "--no-renames", "-z", f"8c304de..{AT}^").split("\0") if p.strip() and p.startswith("skills/arsenal/")}
odd = [p for p in names if re.search(r"(?i)\.(png|jpe?g|gif|webp|svg|html?|mp[34]|wav|m4a|mov|ico)$", p)]
print(f"清单 2  带进来的历史里 {len(names)} 个路径，图、音视频、图页 {len(odd)} 个"); fine &= not odd
said = git(TOP, "log", "--format=%B", f"8c304de..{AT}")
bare, ats = re.findall(r"(?<![A-Za-z0-9_])#\d+", said), re.findall(r"(?<![A-Za-z0-9_.+-])@[A-Za-z0-9][\w-]*", said)
print(f"清单 3  {git(TOP, 'rev-list', '--count', f'8c304de..{AT}').strip()} 笔说明里，裸的 #数字 {len(bare)} 处，裸的 @名字 {len(ats)} 处"); fine &= not bare and not ats
print("全过" if fine else "没过"); sys.exit(not fine)
