import subprocess, re, pathlib
NEG = "/Users/cm.huang/orca/workspaces/negentropy/converter-mineru"
def show(spec):
    return subprocess.run(["git", "-C", NEG, "show", spec], capture_output=True, text=True).stdout
t = show("72782cdb8:docs/.agents/issue.md")
b = re.search(r"^## I-175\b.*?(?=^## I-\d)", t, re.M | re.S)[0]
for l in b.split("\n"):
    if re.search(r"17→18|frozen|受门|提交|PR #|#\d{3,}", l):
        print("I-175:", l.strip()[:170])
k = re.search(r"^## I-220\b.*?(?=^## I-\d)", t, re.M | re.S)[0]
for m in re.finditer(r"!\[[^\]]*\]\(([^)]*)\)", k):
    print("I-220 原图链接:", m[1][:120])
for l in subprocess.run(["git", "-C", NEG, "log", "--remotes", "--format=%h %ad %s", "--date=short", "--abbrev=10", "--grep=I-175\\|ISSUE-175"], capture_output=True, text=True).stdout.split("\n")[:6]:
    print("log:", l[:120])
