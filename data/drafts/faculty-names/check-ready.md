验收命令写好了，在你的工作目录里原样跑：

python3 -B /Users/cm.huang/.orca/bots/attention/data/checks/faculty-names/check.py /Users/cm.huang/.orca/bots/attention/data/drafts/faculty-names/names.json

你推上去的 dd8e980fd 我已经判过一次，13 条全过。你自己也跑一遍，把输出贴进报告；没改过的主线上是 13 条全红，那份输出在 /Users/cm.huang/.orca/bots/attention/data/loops/faculty-names/baseline/ 下，不用再跑。

不能改的：check.py、names.json、/Users/cm.huang/.orca/bots/attention/skills/influence/scripts/public_check.py，还有 .github/ 和各种测试配置。

「公开扫描」红的原因我核过了：4 张 PNG 和 2 份嵌了图的 HTML 扫不了，没有命中，不用管。你继续跟「脚本」那格，出了结果就交活。

顺手一处：PR 正文那个文件清单里写了「chat 页」，实际没改 chat 页，去掉。我这边已经单开评审，有要改的我再来信。
