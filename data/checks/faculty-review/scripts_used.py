"""数技能自带脚本的真实调用：按脚本和子命令，按会话类。只读。"""
import json, re, collections, concurrent.futures as cf
R = [r for r in json.load(open("sessions3.json")) if r["t0"] > "2026-12-26"]
PAT = re.compile(r"(kb|papers|web|chats|intake|memo|home|repo|loop|patrol|public_check|publish_wiki|translate|videos|brief|reading_check|pdfcheck|wiki_library)\.py[\"']?\s+(--?[\w-]+|[a-z][\w-]*)?")
VAR = re.compile(r"\$\{?(KB|MEMO|IN|LOOP|BRIEF)\}?[\"']?\s+([a-z][\w-]*)"); NAME = dict(KB="kb", MEMO="memo", IN="intake", LOOP="loop", BRIEF="brief")
def one(r):
    c, sk, wf = collections.Counter(), collections.Counter(), collections.Counter()
    seen = set()
    for l in open(r["path"], errors="replace"):
        if '"tool_use"' not in l: continue
        try: d = json.loads(l)
        except ValueError: continue
        for x in ((d.get("message") or {}).get("content") or []):
            if not isinstance(x, dict) or x.get("type") != "tool_use" or x.get("id") in seen: continue
            seen.add(x.get("id")); i = x.get("input") or {}
            if x["name"] == "Bash":
                s = i.get("command", "")
                for a, b in PAT.findall(s): c[(a, b if b and not b.startswith("--git") else b)] += 1
                for a, b in VAR.findall(s): c[(NAME[a], b)] += 1
            elif x["name"] == "Skill": sk[i.get("skill")] += 1
            elif x["name"] in ("WebFetch", "WebSearch", "Agent", "Task", "Edit", "Write", "Read"): wf[x["name"]] += 1
    return r["kind"], r["sub"], c, sk, wf
T, S, W = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
if __name__ == "__main__":
  with cf.ProcessPoolExecutor(8) as ex:
      for k, sub, c, sk, wf in ex.map(one, R, chunksize=4):
          for a, n in c.items(): T[a][k] += n
          for a, n in sk.items(): S[a][k] += n
          for a, n in wf.items(): W[a][k] += n
  print("== 技能加载次数（Skill 工具）")
  for a, c in sorted(S.items(), key=lambda x: -sum(x[1].values())): print(f"{str(a):<24}{sum(c.values()):>4}  {dict(c)}")
  print("== 脚本调用")
  for a, c in sorted(T.items(), key=lambda x: (x[0][0], -sum(x[1].values()))):
    if sum(c.values()) > 1: print(f"{a[0]+' '+a[1]:<28}{sum(c.values()):>5}  {dict(c.most_common(5))}")
  print("== 工具"); 
  for a, c in W.items(): print(a, sum(c.values()), dict(c.most_common(8)))
