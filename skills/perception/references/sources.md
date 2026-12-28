# 去哪查，怎么取

命令里的 `${CLAUDE_SKILL_DIR}` 指本技能的目录（`references/` 的上一层）：这份是按路径读的，变量不会自动换，照抄前换成真实路径。

都不用登录。2026-12-26 逐个试过能读。读到 403、登录墙或验证码就算读不到，在答复里点名，换别的一手来源。

| 要什么 | 怎么取 | 要留意 |
|---|---|---|
| 近期论文 | `python3 "${CLAUDE_SKILL_DIR}/scripts/papers.py" "agent memory" --days 30` | 英文，2 到 4 个词。合并了 Hugging Face 和 arXiv 搜索页，约 16 秒。日期是首次提交日，不是最新版的日期 |
| 论文的版本、撤稿、引用格式 | `python3 "${CLAUDE_SKILL_DIR}/scripts/papers.py" --about 2609.14858v1 10.1145/3292500.3330701` | arXiv 编号带上你读的那一版，它会说旧没旧。末尾是带锚点的 IEEE 参考文献；会议名没缩写，要缩写自己改 |
| 谁引了它、它引了谁 | `python3 "${CLAUDE_SKILL_DIR}/scripts/papers.py" --links 2609.14858`，只看新引用加 `--days 30` | 数据来自 OpenAlex，免登录每天约 1,000 次。收录有延迟，「被引 0」不等于没人引。作者名以 arXiv 为准 |
| 论文全文 | `https://arxiv.org/html/<编号>`，没有就 `https://arxiv.org/pdf/<编号>` | 引用写明 v 几。新旧版本的数字可能不同 |
| Claude Code 文档 | `https://code.claude.com/docs/en/<页名>.md` | 加 `.md` 拿到的是原文，不是转述 |
| Claude API 文档和价格 | `https://platform.claude.com/docs/en/<路径>.md` | 同上 |
| 别家的文档 | 先试 `<站点>/llms.txt`，再试网址加 `.md` | 多数新文档站都有其中一个 |
| 开源项目 | `https://api.github.com/repos/<owner>/<repo>`，后面接 `/releases`、`/issues`；文件用 `https://raw.githubusercontent.com/<owner>/<repo>/<提交号>/<路径>` | 不登录每小时 60 次。引代码钉提交号，不链到分支。协议以 LICENSE 文件为准 |
| 包的版本和依赖 | `https://pypi.org/pypi/<包>/json`，`https://registry.npmjs.org/<包>` | 看 `yanked` 和发布日期 |
| Hacker News 讨论 | `https://hn.algolia.com/api/v1/search?query=<词>&tags=story&numericFilters=points>20` | 分数和评论数要跟给出的帖子链接对得上 |
| 近 30 天各平台怎么说 | 走 `daily-brief` 的 `ask` | 眼下主要靠 Hacker News，样本少要直说 |

读不到的：Reddit（403）、知乎、B 站、微博、X（要登录或付费）、YouTube 字幕（没装工具）。

下载 PDF 或网页到本机，放进 `data/staging/` 下各自的空文件夹，读完就删，或者转去收录。
