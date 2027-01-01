"""rewrite.py <老仓库的临时克隆目录> <输出目录> <名字>：git-filter-repo 改写一个仓库。"""
import pathlib, shutil, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); sys.dont_write_bytecode = True
import rules
src, out, name = pathlib.Path(sys.argv[1]) / sys.argv[3], pathlib.Path(sys.argv[2]) / sys.argv[3], sys.argv[3]
if out.exists(): shutil.rmtree(out)
subprocess.run(["git", "clone", "-q", "--no-local", "--single-branch", "--branch", "main", str(src), str(out)], check=True)
assert subprocess.run(["git", "-C", str(out), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() == rules.PINS[name]
tools = str(pathlib.Path(__file__).resolve().parent)
say = f"import sys\nsys.path.insert(0, {tools!r}); sys.dont_write_bytecode = True\nimport rules\nreturn rules.said({name!r}, message.decode()).encode()"
subprocess.run(["uvx", "git-filter-repo", "--force", "--quiet", "--invert-paths", *(x for p in rules.DROP for x in ("--path-regex", p)),
                "--to-subdirectory-filter", f"skills/arsenal/{name}", "--message-callback", say,
                "--preserve-commit-hashes", "--prune-empty", "never", "--prune-degenerate", "never"], cwd=out, check=True)
print(name, subprocess.run(["git", "-C", str(out), "rev-list", "--count", "HEAD"], capture_output=True, text=True).stdout.strip(), "笔")
