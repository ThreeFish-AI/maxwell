"""盲评：同一件事带 Skill 和不带 Skill 的两份成品，打乱成甲乙，交给没参与过的 reviewer。甲乙对调再评一次，抵掉先看谁的偏差。

  python3 skills/_evals/judge.py papers --ask '当时让做的事' [--files skill.png base.png]

成品默认取 data/evals/tasks/<名字>/{skill,base}.md。结果写进同一个文件夹的 judge.json。
主人关心什么、喜欢什么样的文字，写在本机的 data/evals/who.md，评审照它判；没有就不提。
"""
import argparse, concurrent.futures as cf, json, os, pathlib, re, shutil, subprocess, sys, tempfile

HOME = pathlib.Path(__file__).resolve().parents[2]
WHO = HOME / "data/evals/who.md"
sys.path.insert(0, str(HOME / "skills/action/scripts")); sys.dont_write_bytecode = True
import loop


def one(a, flip):
    box = pathlib.Path(tempfile.mkdtemp(prefix="maxwell-judge-")); shutil.copytree(HOME / ".claude/agents", box / ".claude/agents"); (box / ".claude/settings.json").write_bytes(loop.rules())  # 不在家目录里评，免得翻到草稿认出是谁写的
    order = ["skill", "base"][:: -1 if flip else 1]; names = {}
    for label, tag in zip("甲乙", order):
        src = pathlib.Path(a.files[["skill", "base"].index(tag)]) if a.files else HOME / f"data/evals/tasks/{a.name}/{tag}.md"
        dst = box / f"{label}{src.suffix}"; shutil.copy(src, dst); names[label] = tag
    say = f"""主人让人做一件事，收到两份成品，你来判哪份更好。

要求原文：{a.ask}

{WHO.read_text().strip() if WHO.exists() else ''}

成品在 {box}，文件名是「甲」「乙」。先把两份都完整读完。两份的作者、花的时间和工具你都不知道，也不用猜。别去翻 ~/.orca 下面的草稿和测试记录。
按这几条评：要求逐条做到没有；主人看完能不能直接用；有没有自相矛盾、夸大、说不清出处的话；读起来费不费劲。篇幅长不加分。
只输出一个 JSON，不加别的字：
{{"better": "甲" 或 "乙" 或 "平", "甲": 0到100的分, "乙": 0到100的分, "why": "两三句，说最要紧的差别", "甲的问题": ["…"], "乙的问题": ["…"]}}"""
    env = {k: v for k, v in os.environ.items() if k != "CLAUDECODE"}
    r = subprocess.run(["claude", "-p", say, "--agent", "reviewer", "--model", "claude-sonnet-5-6", "--effort", a.effort, "--setting-sources=user,project,local", "--dangerously-skip-permissions",
                        "--max-budget-usd", "4", "--output-format", "json"], cwd=box, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=1200)
    out = json.loads(r.stdout); d = json.loads(re.search(r"\{.*\}", out["result"], re.S).group(0)); shutil.rmtree(box)
    return {"better": names.get(d["better"], "平"), "skill": d["甲" if names["甲"] == "skill" else "乙"], "base": d["甲" if names["甲"] == "base" else "乙"], "first": order[0], "why": "".join(names.get(c, c) for c in d["why"]),
            "skill 的问题": d["甲的问题" if names["甲"] == "skill" else "乙的问题"], "base 的问题": d["甲的问题" if names["甲"] == "base" else "乙的问题"], "usd": round(out.get("total_cost_usd") or 0, 2)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("name"); p.add_argument("--ask", required=True); p.add_argument("--files", nargs=2); p.add_argument("--effort", default="high")
    a = p.parse_args()
    with cf.ThreadPoolExecutor(2) as ex: rows = list(ex.map(lambda f: one(a, f), (False, True)))
    (HOME / f"data/evals/tasks/{a.name}/judge.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1))
    print(json.dumps(rows, ensure_ascii=False, indent=1))
