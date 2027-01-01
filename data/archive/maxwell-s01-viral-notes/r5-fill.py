"""把 CI、验收、模型条数填进报告，并生成 worker_done 正文。全从日志和命令输出里取，不手抄。"""
import collections, json, re, subprocess
from pathlib import Path
W = Path("/Users/cm.huang/orca/workspaces/maxwell/s01-viral"); R = "52684549806"
sh = lambda *a: subprocess.run(a, cwd=W, capture_output=True, text=True, check=True).stdout.strip()
ci = json.loads(sh("gh", "run", "view", R, "--json", "status,conclusion,headSha,url,jobs"))
head = sh("git", "rev-parse", "HEAD"); assert ci["headSha"] == head and ci["conclusion"] == "success", ci["conclusion"]
ran = [j["name"] for j in ci["jobs"] if j["conclusion"] == "success"]; skipped = [j["name"] for j in ci["jobs"] if j["conclusion"] == "skipped"]
assert len(ran) + len(skipped) == len(ci["jobs"]), ci["jobs"]
log = (W / ".temp/r5-check-3.log").read_text(encoding="utf-8").strip().splitlines()
assert log[-1].strip() == "全部通过", log[-1]
first = next(l for l in log if "被验的是" in l).strip(" ·-"); used = re.search(r"用时 (\d+) 秒", "\n".join(log))[1]; assert head[:7] in first, first
c = collections.Counter(); b = {}
with open("/Users/cm.huang/.claude/projects/-Users-cm-huang-orca-workspaces-maxwell-s01-viral/004f43f6-f4cf-46e6-9066-b5a6c18ee106.jsonl", encoding="utf-8") as f:
    for line in f:
        try: j = json.loads(line)
        except Exception: continue
        if j.get("type") == "assistant": m = j["message"].get("model"); c[m] += 1; b[m] = j.get("timestamp")
assert set(c) == {"glm-5.4", "claude-opus-5-6"}, c
model = f"会话记录里 `type=assistant` 的消息，`message.model` 有两个值：12:23 以前全是 `glm-5.4`，共 {c['glm-5.4']} 条；12:25 起是 `claude-opus-5-6`，数到交回前 {c['claude-opus-5-6']} 条。八步和头两个提交是前一段做的，补看、试修法和后三个提交是后一段做的。任务配置写的是 `claude-opus-5-6`，`effort=max`。"
p = W / ".temp/production-round5-report.md"; s = p.read_text(encoding="utf-8")
fill = {"@@PUSH@@": "13:09 到 13:10", "@@CI1@@": f"run {R} success", "@@CI2@@": f"{ci['url']} ，head `{head[:7]}`，success。跑了的作业：{'、'.join(ran)}；按路径跳过 {len(skipped)} 个",
        "| @@ACC@@ |": f"| 13:10 起 | 验收脚本第三遍（`{head[:7]}`） | 「全部通过」，{used} 秒 |", "@@ACC2@@": f"第三遍的头一行是「{first}」，末行是「全部通过」，用时 {used} 秒。", "@@MODEL@@": model}
for k, v in fill.items(): assert s.count(k) == 1, k; s = s.replace(k, v)
assert "@@" not in s; p.write_text(s, encoding="utf-8")
pr = json.loads(sh("gh", "pr", "view", "27", "--json", "state,mergeable,mergeStateStatus"))
body = f"""做了什么：八步都做完了，中英两版 1080p30 成片 v1 和字幕已终渲、体检、交付并收进家目录，PR #27 开着等主人合并。
发现了什么：v1 有四处画面瑕疵，自动体检和验收脚本都量不出来。这一轮不许改场景，所以没修，修法试过了，一共四行。
还剩什么：要你和主人定这四处修不修、出不出 v2。我建议修。

四处瑕疵（报告第 5 节）：
1. 终端窗口里的命令和三行文件名是黑字压深底，几乎看不见。中文合计约 33 秒、英文约 30 秒，开头第 6 到 10 秒就有。主人看过的草渲里就有。
2. P1 命令卡上的「只是文字」标签看不清，约 4 秒。主人看过的草渲里就有。
3. 顶栏在每一幕结尾有约 8 帧章节名重影。是我上一轮写的顶栏补丁带进来的，主人没见过。
4. 英文 p2-09 的数据点比判断结果早走 8 帧。主人看过的草渲里就有，中文版没有。
修的话：重出草渲、主人再看一遍、重渲交付 v2，口播和配音不动。

成片（在集目录 out/ 下，交付目录里的逐字节相同）：
- out/final.mp4：8064 帧，268.84 秒，md5 c74532e5802f1c9451fc00ce88fe3b61
- out/final.en.mp4：7624 帧，254.19 秒，md5 48b0aeffc5bbed52f859af894b6c83d9
- 都是 1920×1080、30 fps。成片 qa --check 中英各三组，全部 FAIL 0 · WARN 0
字幕：out/captions.srt、captions.vtt、captions.en.srt、captions.en.vtt，各 57 条
交付目录 ~/Documents/video/claude-code-viral/：6 个文件，两部成片（「AI 会写代码，为什么还要你替它按回车？ v1.mp4」和「… v1.en.mp4」）加四份同名字幕
pull 原句：收好了，跟原件逐个一致：92 个视频；finished 542 个文件 4,193 MB；source 1994 个文件 23 MB；takes 12474 个文件 206 MB
check 原句：15012 个文件，0 个不对
新的头：{head}，PR {pr['state']} / {pr['mergeable']} / {pr['mergeStateStatus']}
CI：{ci['url']} ，success
验收脚本在这个头上自己跑过一遍，十项「全部通过」。没跑 loop.py judge。

亲眼看过：中英各 32 个单帧（首帧、每幕首末帧、片尾、点名的四处各 5 帧），又补看了 P0 搬命令、p2-09 和 p2-21 出口、每幕幕尾顶栏的连续帧，和上一轮改过的别处。点名的四处跟上次一样，新毛病就是上面四处。

没做的和要留意的：
- 这一集的配音只有这个工作区里有，不入库，素材库和家目录都没有第二份。删工作区之前要先存走 video/public/audio/。
- 主人点头时看的是修瑕疵之前的草渲，点头照任务书记在重出的草渲上。
- 仓库里那份 videos.py 任务书没点名，我也加了同一行，跟家目录那份一致。
- 封面没做，没人听过配音。
没有卡住的。

实际模型（会话记录里的）：12:23 以前是 glm-5.4（{c['glm-5.4']} 条），12:25 起是 claude-opus-5-6（{c['claude-opus-5-6']} 条）。
"""
(W / ".temp/worker-done-body-r5.txt").write_text(body, encoding="utf-8")
print("报告填好，正文", len(body), "字；", first, "；", used, "秒；", ran, "跳过", len(skipped), "；", pr, "；", dict(c))
