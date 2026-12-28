Opus 5.6 的单价是 Sonnet 5.6 的 2 倍，两款都不按长度加价；Haiku 5.5 最便宜，但 prompt 超过 10 万 token 后，整个请求的单价都变成 5 倍。

单位是美元每百万 token，2026-12-26 查自官方页面：

| 项目 | Opus 5.6 | Sonnet 5.6 | Haiku 5.5（prompt ≤ 10 万） | Haiku 5.5（prompt > 10 万） |
|---|---|---|---|---|
| 输入 | $4 | $2 | $0.10 | $0.50 |
| 输出 | $20 | $10 | $0.50 | $2.50 |
| 读缓存 | $0.20 | $0.10 | $0.01 | $0.05 |
| 5 分钟写缓存 | $5 | $2.50 | $0.125 | $0.625 |
| 1 小时写缓存 | $8 | $4 | $0.20 | $1 |
| 上下文长度（token） | 1M | 1M | 1M | 1M |
| 发布日期 | 2026-12-21 | 2026-12-21 | 2026-10-07 | 2026-10-07 |

- **Haiku 的 10 万怎么算**：读缓存和写缓存的 token 都计入 prompt 长度，所以命中缓存也可能跨进高价档。
- **适用范围**：你没说平台，我按 Claude API 标准价列。Amazon Bedrock 和 Google 托管的 Google Cloud 版本由云厂商另行定价，没查。

来源：[官方价格页](https://platform.claude.com/docs/en/about-claude/pricing)、[Opus 5.6](https://platform.claude.com/docs/en/models/opus-5-6/overview)、[Sonnet 5.6](https://platform.claude.com/docs/en/models/sonnet-5-6/overview)、[Haiku 5.5](https://platform.claude.com/docs/en/models/haiku-5-5/overview)。

下一步建议查一下 coding-proxy 的计价有没有覆盖这三款，重点看 Haiku 的两档价，要做就说一声。