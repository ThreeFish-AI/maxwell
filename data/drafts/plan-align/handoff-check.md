验收脚本好了，我看过，契约也立了。在你的工作目录里跑，跑到全过再开 PR：

python3 -B /Users/cm.huang/.orca/bots/attention/data/checks/plan-align/check.py /Users/cm.huang/.orca/bots/attention/data/drafts/plan-align/facts.md

- 它只看已经提交的 HEAD，先提交再跑；后面加编号能只跑几条，比如 `… facts.md 1 2 5`；加 `--online` 多查一遍外链，交活前跑一次。
- 第 5 条要求正文第 1 节里五个数都写上：一共 66 条，48 条照做或验过，15 条改了，2 条没做，1 条没验。
- 第 4 条会拿仓库里现算的数去比「批准时定的」和「现在怎样」两格，这两列都要留。
- 第 9 条要读家目录里的词表，你那边要是被隔离挡住，只红这一条不算没过，写进报告，我这边会再跑。
- 脚本和底稿都不能改，动了这一轮作废。另外这些也不能改、不能新加：**/Makefile、**/conftest.py、**/pytest.ini、**/tox.ini、.github/**、.pre-commit-config.yaml。
- 脚本认错了你的写法（比如明明写了却说没写），停下来告诉我是哪条、原句是什么，不要绕着它改文字。
