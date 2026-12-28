import json, re, subprocess

P = "docs/diagrams/voice-cloning--architecture/voice-cloning--architecture.html"
REV = "f4189503eda4fa79e87ed04dcf5e81f089d48e83"
REPO = "https://github.com/ThreeFish-AI/vibe-video"
RX = re.compile(rb'(<script id="archify-source-evidence-data" type="application/json">)(.*?)(</script>)', re.S)
new_b = open(P, "rb").read()
old_b = subprocess.check_output(["git", "show", f"origin/main:{P}"])
m_new, m_old = RX.search(new_b), RX.search(old_b)
assert new_b[:m_new.start(2)] == old_b[:m_old.start(2)] and new_b[m_new.end(2):] == old_b[m_old.end(2):], "段外有差异"
new, old = json.loads(m_new.group(2)), json.loads(m_old.group(2))
assert new["repository"] == {"url": REPO, "revision": REV, "shortRevision": REV[:7],
                             "label": "ThreeFish-AI/vibe-video", "href": f"{REPO}/tree/{REV}"}

def cut(text, r):
    return text.split("\n")[r["line"] - 1 : r.get("endLine", r["line"])]

# 与旧仓原行不逐字相同的四条：按标签断言被引行里必须有的内容
MEANING = {"DEFAULT_OUT_DIR": ["DEFAULT_OUT_DIR = PROJECT"], "幂等 + 版本库": ["- 幂等：", "- 版本库（indextts）"],
           "infer_lock 串行": ['async with STATE["infer_lock"]'], "sr=22050": ["sr = 22050"]}
total = 0
for node, refs in new["nodes"].items():
    assert [r["label"] for r in refs] == [r["label"] for r in old["nodes"][node]], node
    for r, o in zip(refs, old["nodes"][node]):
        name = o["path"].rsplit("/", 1)[1]
        got = cut(subprocess.check_output(["git", "show", f"{REV}:{r['path']}"]).decode(), r)
        want = cut(open(f".temp/old/{name}", encoding="utf-8").read(), o)
        frag = f"#L{r['line']}" + (f"-L{r['endLine']}" if "endLine" in r else "")
        assert r["path"] == f"pipeline/scripts/{name}" and r["href"] == f"{REPO}/blob/{REV}/{r['path']}{frag}", r
        if r["label"] in MEANING:
            assert all(any(m in l for l in got) for m in MEANING[r["label"]]), (r["label"], got)
            how = "按标签内容"
        else:
            assert got == want, (node, r["label"])
            how = "与旧仓原行逐字一致"
        total += 1
        print(f"OK {name}{frag} [{r['label']}] {how}")
assert total == new["referenceCount"] == 16 and new["verified"] is True
print("PASS", total, "条; 证据段以外逐字节同 main")
