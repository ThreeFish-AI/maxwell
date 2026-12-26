"""翻本 Bot 以前的对话。范围写死在自己的家目录，别处的对话不在这里找。

  chats.py '<词>' [--since 2026-12-01] [--limit 10]
"""
import argparse, os, pathlib, subprocess, sys

HOME = pathlib.Path(__file__).resolve().parents[3]

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("word"); p.add_argument("--since"); p.add_argument("--limit", type=int, default=10)
    a = p.parse_args()
    cmd = [os.environ.get("ORCA_CLI_COMMAND") or "orca", "search", "--query", a.word, "--scope", "conversation", "--path", str(HOME), "--limit", str(a.limit), *(["--since", a.since] if a.since else [])]
    sys.exit(subprocess.run(cmd).returncode)
