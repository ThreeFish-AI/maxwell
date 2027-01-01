"""把验收和 CI 的数填进报告。用法：fill.py（验收）；fill.py ci <运行号> <总数> <测试秒数> <整格> <补一句>"""
import pathlib, re, subprocess, sys
K = pathlib.Path(__file__).resolve().parents[1]; P = K.parent / "report.md"; t = P.read_text()
def put(k, v):
    global t
    if f"@@{k}@@" not in t: print("没有这个空：", k)
    t = t.replace(f"@@{k}@@", v)
if len(sys.argv) == 1:
    log = (K / "check-r1.log").read_text().strip(); log = re.sub(r"(?m)^(.{420}).+$", r"\1…", log)
    m = re.search(r"10 条，0 条没过，(\d+) 秒", log); assert m and log.rstrip().endswith("退出码 0"); n = re.search(r"一个都没改到：(\d+) 秒", log)[1]
    put("验收结论", f"全过，退出码 0，{m[1]} 秒"); put("验收细节", f"10 条全过，退出码 0，{m[1]} 秒"); put("没改到秒数", n); put("验收输出", log)
    put("笔数", subprocess.run(["git", "rev-list", "--count", "origin/main..HEAD"], capture_output=True, text=True, cwd=K).stdout.strip())
else:
    _, _, run, total, sec, whole, more = sys.argv
    put("CI段", f"**CI**（`2a4d04a4`，运行 `{run}`）：「脚本」过了，{total} 项、0 项没过、0 项跳过，测试 {sec} 秒，整格 {whole}。{more}上限 25 分钟，你定的是 20 分钟以内。红的只有「公开扫描」和跟着它的「全部通过」：公开扫描 28 条逐条对过，一条不多一条不少。网站和转换程序没改到、跳过。")
P.write_text(t); print("还空着：", sorted(set(re.findall(r"@@.+?@@", t))))
