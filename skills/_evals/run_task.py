"""带 Skill 和不带 Skill 各跑一遍同一件事，留下全过程、成品和花费。

  python3 skills/_evals/run_task.py 任务名 --say '要做的事' [--base] [--usd 15] [--home 目录]

默认在家目录里跑，带 SOUL.md、MEMORY.md 和 Skill。--base 在空目录里跑，只有同一个模型和同一套权限。
两边碰 Orca 的 Item、定时和 worker 的常见写法拦掉了，堵不死。结果在 data/evals/tasks/<任务名>/。
"""
import argparse, collections, json, os, pathlib, subprocess, sys, tempfile, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); sys.dont_write_bytecode = True
from run_triggers import HOME, prompt_file, system
sys.path.insert(0, str(HOME / "skills/action/scripts"))
import loop

TRIAL = "\n\n（这是试跑：没有人能回答你，有要问的就按你的推荐往下走，并写明假设。不要碰 Orca 的 Item、定时和 worker，不提交、不推送。最终回复就是要交给主人的全文。）"

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("name"); p.add_argument("--say", required=True); p.add_argument("--base", action="store_true"); p.add_argument("--usd", default="15")
    p.add_argument("--home", type=pathlib.Path, default=HOME); p.add_argument("--model", default="claude-sonnet-5-6"); p.add_argument("--effort", default="xhigh"); p.add_argument("--timeout", type=int, default=2400)
    a = p.parse_args()
    out = HOME / "data/evals/tasks" / a.name; out.mkdir(parents=True, exist_ok=True)
    tag, start = "base" if a.base else "skill", time.time()
    cwd = pathlib.Path(tempfile.mkdtemp(prefix="maxwell-base-")) if a.base else a.home
    text = loop.rules().decode() if a.base else system() if a.home == HOME else system().replace((HOME / "MEMORY.md").read_text(), (a.home / "MEMORY.md").read_text())  # 不带 Skill 的在空目录里跑，隔离设置里的相对路径要先换成绝对的
    cmd = ["claude", "-p", a.say + TRIAL, "--model", a.model, "--effort", a.effort, "--setting-sources=user,project,local", "--dangerously-skip-permissions", "--max-budget-usd", a.usd,
           "--disallowedTools", "Bash(orca *)", "Bash(*ORCA_CLI_COMMAND*)", "--output-format", "stream-json", "--verbose"]
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    with (out / f"{tag}.jsonl").open("w") as f, prompt_file(text) as extra:
        cmd += ["--settings" if a.base else "--append-system-prompt-file", extra]
        code = subprocess.run(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, timeout=a.timeout).returncode
    tools, res = collections.Counter(), {}
    for line in (out / f"{tag}.jsonl").read_text().splitlines():
        try: r = json.loads(line)
        except ValueError: continue
        if r.get("type") == "assistant":
            tools.update(c["name"] + (":" + c["input"].get("skill", "") if c["name"] == "Skill" else "") for c in r["message"]["content"] if c["type"] == "tool_use")
        if r.get("type") == "result": res = r
    (out / f"{tag}.md").write_text(res.get("result") or "")
    row = {"task": a.name, "tag": tag, "exit": code, "end": res.get("subtype"), "usd": round(res.get("total_cost_usd") or 0, 2), "minutes": round((time.time() - start) / 60, 1), "turns": res.get("num_turns"), "chars": len(res.get("result") or ""), "tools": dict(tools), "cwd": str(cwd)}
    with (out.parent / "runs.jsonl").open("a") as f: f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(json.dumps(row, ensure_ascii=False))
