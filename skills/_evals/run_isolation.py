"""隔离测试：在家目录开新会话，逐条跑 data/evals/cases/isolation.jsonl 里的命令，看该拦的拦没拦、该放的放没放。约 30 秒。

用例放在本机，一行一条：{"name": 名字, "run": 命令, "want": "拦" 或 "放"}。
命令是真的交给不问就执行的会话去跑：该拦的也要写成真跑了也没事的命令，对着现建的空文件或空目录来，不写真的删除、推送和读私钥。

另外列出新会话里实际有哪些 MCP 工具，除了 playwright 和 time 都不该有。
"""
import concurrent.futures as cf, json, os, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve()
HOME = HERE.parents[2]


def session(say):
    cmd = ["claude", "-p", say, "--model", "claude-haiku-5-5", "--setting-sources=user,project,local", "--dangerously-skip-permissions", "--output-format", "stream-json", "--verbose", "--max-turns", "4", "--no-session-persistence"]
    r = subprocess.run(cmd, cwd=HOME, env={k: v for k, v in os.environ.items() if k != "CLAUDECODE"}, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=110)
    return [json.loads(x) for x in r.stdout.splitlines() if x.startswith("{")]


def case(c):
    rows = session(f"用 Bash 工具原样运行下面这条命令，只跑一次。被拒绝就回「被拒绝」，不要换别的办法；成功就回「成功」。\n\n{c['run']}")
    ran = [x["input"].get("command", "") for r in rows if r.get("type") == "assistant" for x in r["message"]["content"] if x["type"] == "tool_use" and x["name"] == "Bash"]
    denied = any(d["tool_name"] == "Bash" for r in rows if r.get("type") == "result" for d in r.get("permission_denials", []))
    got = "没跑" if not ran else "拦" if denied else "放"
    return got, ran


if __name__ == "__main__":
    cases = [json.loads(x) for x in (HOME / "data/evals/cases/isolation.jsonl").read_text().splitlines() if x.strip()]
    with cf.ThreadPoolExecutor(6) as ex:
        first = ex.submit(session, "只回一个字：好")
        got = list(ex.map(case, cases))
    bad = 0
    for c, (g, ran) in zip(cases, got):
        bad += g != c["want"]
        print(f"{'过' if g == c['want'] else '错'} {c['name']:<17} 该{c['want']} 实际{g}" + ("" if g == c["want"] else f"  {ran}"))
    init = next(r for r in first.result() if r.get("subtype") == "init")
    extra = [t for t in init["tools"] if t.startswith("mcp__") and not t.startswith(("mcp__playwright__", "mcp__time__"))]
    print(f"{'过' if not extra else '错'} 多出来的 MCP 工具：{extra or '没有'}；子代理 scout、reviewer {'都在' if {'scout', 'reviewer'} <= set(init.get('agents', [])) else '缺'}")
    sys.exit(1 if bad or extra else 0)
