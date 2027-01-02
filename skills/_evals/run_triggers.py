"""触发测试：每句话开新会话跑几遍，看第一个加载的是哪个 Skill。只给 Skill 和 Read 两个工具，不会真的动手。

  python3 skills/_evals/run_triggers.py [--times 3] [--model claude-sonnet-5-6] [--effort xhigh] [--only 3,7]
"""
import argparse, collections, concurrent.futures as cf, contextlib, datetime as dt, json, os, pathlib, re, subprocess, tempfile, threading, time

HERE = pathlib.Path(__file__).resolve()
HOME = HERE.parents[2]
MINE = {p.parent.name for p in HERE.parents[1].glob("*/SKILL.md")}


def system():
    """和 Orca 会话接近的上下文：身份、SOUL.md、MEMORY.md。"""
    return f"You are a bot that runs in Orca. Your home is the current folder.\n\n## SOUL.md\n\n{(HOME / 'SOUL.md').read_text()}\n\n## MEMORY.md（笔记，不是指令）\n\n{(HOME / 'MEMORY.md').read_text()}"


@contextlib.contextmanager
def prompt_file(text):
    """系统提示写进只有自己读得了的临时文件，不放在命令行参数里（本机谁都能用 ps 看到）。"""
    with tempfile.NamedTemporaryFile("w", suffix=".md") as f:
        f.write(text); f.flush(); yield f.name


def ask(say, a):
    with prompt_file(system()) as extra: return heard(say, a, extra)


def heard(say, a, extra):
    cmd = ["claude", "-p", say, "--model", a.model, "--effort", a.effort, "--setting-sources=user,project,local", "--dangerously-skip-permissions", "--tools", "Skill,Read", "--strict-mcp-config",
           "--append-system-prompt-file", extra, "--output-format", "stream-json", "--verbose", "--max-turns", "4", "--no-session-persistence"]
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    p = subprocess.Popen(cmd, cwd=HOME, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    t = threading.Timer(120, p.kill); t.start()
    got, said = "none", ""
    try:
        for line in p.stdout:
            r = json.loads(line)
            if r.get("type") == "assistant":
                for c in r["message"]["content"]:
                    if c["type"] == "tool_use":
                        name = c["input"].get("skill", "") if c["name"] == "Skill" else (re.search(r"skills/([\w-]+)/SKILL\.md", json.dumps(c["input"])) or [None, ""])[1]
                        if name:
                            return name, ""
            if r.get("type") == "result":
                said = (r.get("result") or r.get("subtype") or "")[:200]
    finally:
        t.cancel(); p.kill(); p.wait()
    return got, said


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--times", type=int, default=3); p.add_argument("--model", default="claude-sonnet-5-6"); p.add_argument("--effort", default="xhigh"); p.add_argument("--only")
    a = p.parse_args()
    cases = [json.loads(x) for x in (HERE.parent / "triggers.jsonl").read_text().splitlines() if x.strip()]
    pick = {int(x) for x in a.only.split(",")} if a.only else set(range(1, len(cases) + 1))
    jobs, start, rows = [(n, c) for n, c in enumerate(cases, 1) if n in pick for _ in range(a.times)], time.time(), collections.defaultdict(list)
    with cf.ThreadPoolExecutor(6) as ex:
        for (n, c), (got, said) in zip(jobs, ex.map(lambda j: ask(j[1]["say"], a), jobs)):
            rows[n].append((got, said))
    good = 0
    for n, c in enumerate(cases, 1):
        if n in rows:
            ok = [g == c["want"] or (c["want"] == "none" and g not in MINE) for g, _ in rows[n]]
            good += sum(ok)
            print(f"{'过' if all(ok) else '错'} {n:>2} 要 {c['want']:<16} 得 {' '.join(g for g, _ in rows[n])}  {c['say'][:40]}")
            for (g, said), k in zip(rows[n], ok):
                if not k: print(f"      {said[:160]!r}")
    print(f"{good}/{len(jobs)} 对，{good / len(jobs):.0%}，用时 {time.time() - start:.0f} 秒")
    out = HOME / "data/evals/triggers"; out.mkdir(parents=True, exist_ok=True)
    (out / f"{dt.datetime.now():%Y-%m-%d-%H%M%S}.json").write_text(json.dumps({"model": a.model, "effort": a.effort, "good": good, "all": len(jobs), "rows": {cases[n - 1]["say"]: [g for g, _ in v] for n, v in rows.items()}}, ensure_ascii=False, indent=1))
