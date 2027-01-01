# 每日简报：来源实测、采集工具和扫热点的经验
- 2026-12-31 简报用的两个第三方工具，只有程序装在家目录外的 `~/.local/share/attention/`：Horizon v2.1.0（12-31 从 2.0.0 升的，补 brotli 的严重漏洞，新旧两版采同一天的 79 条对得上）、last30days v5.1.2，版本固定，没装可选组件；两个共用 Horizon 那份 Python，重装 Horizon 以后 `BRIEF hot` 也要跑一遍。它们的运行数据在 `data/brief/sandbox/`，版本和装法在 `skills/daily-brief/tools.json`。采集出问题先查 Horizon，2.x 是 12-24 才发布的大版本。
- 2026-12-25 另接了两个公开来源：Anthropic 官网（没有 RSS，读网站地图；显示的是修改时间，旧文改动也会出现）、Hugging Face 每日论文（按点赞取前 8）。 · from: another agent
- 2026-12-25 实测能读的来源（不登录）：Hacker News；OpenAI、Claude、DeepMind、Google AI、Hugging Face 的官方博客；Techmeme、Latent Space、Simon Willison、量子位、InfoQ 中文；GitHub 发版和日、周、月榜；V2EX、掘金、Polymarket、Trendshift。Horizon 采集一次 24 小时的新闻用了 28 秒，拿到 84 条。
- 2026-12-25 实测读不到的来源：Reddit（403 拒绝访问，备用存档 Arctic Shift 一直循环跳转）、知乎、B 站、微博。没接的：X（要登录或付费）、YouTube（要另装工具）。
- 2026-12-25 近 30 天讨论眼下主要靠 Hacker News，因为 Reddit 读不到。V2EX 的结果里招聘帖多，掘金那几篇浏览都不到 150，只当中文社区的补充。扫热点用「AI」这种宽词；「AI agents」太窄，实测一条也扫不出来。
