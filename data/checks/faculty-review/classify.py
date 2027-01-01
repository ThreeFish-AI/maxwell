import json, re, collections, datetime as dt
R = json.load(open("sessions.json"))
SK = ["perception","internalization","contemplation","action","influence","daily-brief"]
def task(t):
    m = re.search(r"=== (?:YOUR )?TASK ===\s*(.*)", t, re.S)
    return (m.group(1) if m else t)
for r in R:
    t = r["first"]; body = task(t); r["worker"] = "You are a dispatched worker" in t
    m = re.search(r"主技能[:：]\s*`?([\w-]+)`?", body); r["main"] = m.group(1) if m else None
    m = re.search(r"这一件你是 Maxwell 的\s*([^。\n，]+)", body); r["role"] = m.group(1).strip() if m else None
    r["review"] = bool(re.search(r"reviewer\.md|你没参与过这件事|评审", body[:1500])) and not r["main"]
    r["body"] = body
    a, b = (dt.datetime.fromisoformat(x.replace("Z","+00:00")) for x in (r["t0"], r["t1"])); r["mins"] = (b-a).total_seconds()/60
json.dump(R, open("sessions2.json","w"), ensure_ascii=False)
if __name__ == "__main__":
    W = [r for r in R if not r["sub"]]
    print("顶层", len(W), "worker", sum(r["worker"] for r in W))
    print(collections.Counter((r["worker"], r["main"]) for r in W).most_common(40))
    for r in sorted(W, key=lambda r: r["t0"]):
        print(r["t0"][5:16], "W" if r["worker"] else "-", (r["main"] or "·")[:8], "评" if r["review"] else " ", f'{r["mins"]:.0f}m', f'${r["usd"]}', f'e{r["errs"]}', f'c{r["comp"]}', ",".join(x or "" for x in dict.fromkeys(r["skills"]))[:60], "|", re.sub(r"\s+"," ", r["body"])[:90])
