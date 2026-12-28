"""验收：精读 263 收尾。核对表每句都在现稿里，改过和新加的 51 句照现稿重核过、摘录在原文快照里找得到，三道没过的题复测过，有运行回执，原来的 17 项照旧。
在 reading-263 的工作目录里跑，约半分钟，只读。"""
import json, pathlib, re, subprocess, sys
sys.dont_write_bytecode = True
HOME = pathlib.Path(__file__).resolve().parents[3]; LAB = pathlib.Path(".temp/rewriting-lab"); DOC = pathlib.Path("docs/research/self-evolution/263-rewriting-their-own-rules.md"); bad = []


def ok(cond, what, detail=()):
    detail = [detail] if isinstance(detail, str) else [str(x) for x in detail]
    print(("通过  " if cond else "不通过  ") + what + ("" if cond else "".join(f"\n        {x[:240]}" for x in detail[:8]) + (f"\n        还有 {len(detail) - 8} 条" if len(detail) > 8 else "")), flush=True)
    if not cond: bad.append(what)


def table(f):
    """{K#: [各格]}，空表返回 {}"""
    t = f.read_text() if f.is_file() else ""
    return {m[1]: [c.strip() for c in re.split(r"(?<!\\)\|", m[2])] for m in re.finditer(r"(?m)^\|\s*(K\d+)\s*\|(.*)\|\s*$", t)}


flat = lambda s: re.sub(r"[\s*`|]+|\[\d+\]|\\", "", re.sub(r"\]\([^)]*\)", "]", s))
squeeze = lambda s: re.sub(r"\s+", "", s.replace("\\|", "|"))


def inside(sentence, text):
    """句子在正文里；中间用省略号跳过的，每一段都要按顺序出现。"""
    at = 0
    for part in filter(None, (flat(x) for x in re.split(r"…+", sentence))):
        i = text.find(part, at)
        if i < 0: return False
        at = i + len(part)
    return at > 0


now, was = table(LAB / "pending.md"), table(LAB / "pending.before-opus.md"); art = flat(DOC.read_text())
lost = [f"{k}  {c[1][:90]}" for k, c in now.items() if not inside(c[1], art)]
ok(len(now) >= 219 and not lost, f"核对表 {len(now)} 句都在现稿里", lost)
todo = [k for k, c in now.items() if k not in was or was[k][1] != c[1]]; got = table(LAB / "receipts/final.md")
miss = [k for k in todo if k not in got]; ok(len(todo) >= 45 and not miss, f"改过和新加的 {len(todo)} 句都重核了", " ".join(miss))
stale = [k for k in todo if k in got and flat(got[k][1]) != flat(now[k][1])]; ok(not stale, "重核的是现在这一版的句子", " ".join(stale))
no = [f"{k}  {got[k][4]}" for k in todo if k in got and got[k][4] != "完整"]; ok(got and not no, "重核的结论都是「完整」", no or "receipts/final.md 不在")
src = {f.stem: squeeze(f.read_text(errors="replace")) for f in (LAB / "sources").iterdir()}; fake = []
for k in todo:
    if k not in got or not re.search(r"S\d", now[k][2]): continue
    quotes = re.findall(r"(S\d(?:-figs|-pdf)?)：(.+?)(?=；S\d(?:-figs|-pdf)?：|$)", got[k][8])
    if not quotes: fake.append(f"{k}  没有逐字摘录"); continue
    fake += [f"{k}  {s} 里找不到：{q[:80]}" for s, q in quotes for part in re.split(r"…+|\.\.\.", q) if squeeze(part) and squeeze(part) not in src.get(s, "")]
ok(got and not fake, "摘录在原文快照里逐字找得到", fake)

try: r = json.loads((LAB / "run-receipt.json").read_text())
except (OSError, ValueError) as e: r = {}; ok(False, "有运行回执", type(e).__name__)
want = {"skill_revision", "material_type", "started_at", "finished_at", "words", "four_tests", "questions", "repairs", "dispatches", "fidelity", "blind_review", "models", "host"}
if r: ok(want <= r.keys(), "运行回执的字段齐全", sorted(want - r.keys()))
q = {x.get("id"): x for x in r.get("questions", []) if isinstance(x, dict)}; f = r.get("four_tests", {})
ok(all(q.get(i, {}).get("first_pass") in (False, "fail") and q.get(i, {}).get("final_pass") in (True, "pass") and (q[i].get("repair_rounds") or 0) >= 1 for i in ("R1", "T1")) and any(q.get(i, {}).get("final_pass") in (True, "pass") for i in ("S1c", "S1d")), "三道没过的题改完复测过了，首测的结果照实留着", {i: q.get(i) for i in ("R1", "T1", "S1c", "S1d")}.__repr__())
ok(f.get("first_pass", {}).get("read") == "fail" and set((f.get("final_pass") or {"": "没写"}).values()) == {"pass"}, "四测终态都过，首测没改写", json.dumps(f, ensure_ascii=False)[:240])
said = sorted((LAB / "polish/lay/answers").glob("retest*")); ok(len(said) >= 2, "复测的作答和判定都留着", [x.name for x in said])

p = subprocess.run([sys.executable, "-B", HOME / "skills/internalization/scripts/reading_check.py", "--number", "263", "--group", "self-evolution", "--corpus", "rewriting-their-own-rules"], capture_output=True, text=True)
ok(p.returncode == 0, "原来的入库验收照旧全过", [x for x in (p.stdout + p.stderr).splitlines() if not x.startswith("通过")])
d = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all", "--", "docs", "CHANGELOG.md"], capture_output=True, text=True).stdout; ok(not d, "都提交了", d.splitlines())
print("不通过：" + "；".join(bad) if bad else "全部通过"); sys.exit(bool(bad))
