# 设计同步：外部依据

- Anthropic 的托管评审按改动大小给出的发现率：「on large PRs (over 1,000 lines changed), 84% get findings, averaging 7.5 issues.」「On small PRs under 50 lines, that drops to 31%, averaging 0.5 issues.」[https://claude.com/blog/code-review]
- 同一页说的单次评审时长：「the average review takes around 20 minutes」[https://claude.com/blog/code-review]
- Cloudflare 按改动大小和内容分三档派评审：「The system classifies every MR into one of three risk tiers based on the size and nature of the diff」[https://blog.cloudflare.com/ai-code-review/]
- Anthropic 谈 harness：「every component in a harness encodes an assumption about what the model can't do on its own」[https://www.anthropic.com/engineering/harness-design-long-running-apps]
- 同一篇谈独立评估者什么时候值得：「It is worth the cost when the task sits beyond what the current model does reliably solo.」[https://www.anthropic.com/engineering/harness-design-long-running-apps]
- 反复修同一处的衰减：「most models lose 60-80% of their debugging capability within just 2-3 attempts」[https://arxiv.org/abs/2506.18403]
- 多份评审合并：「significantly boosts ACR performance, increasing F1 scores by up to 43.67%」[https://arxiv.org/abs/2509.01494]
- Cognition 的做法：「we found this technique to work best when the coding and review agents do not share any context beforehand.」[https://cognition.com/blog/multi-agents-working]
- Google Research 对多 Agent 的测量：「multi-agent coordination dramatically improves performance on parallelizable tasks but degrades it on sequential ones」[https://research.google/blog/towards-a-science-of-scaling-agent-systems-when-and-why-agent-systems-work/]
- DORA 对 CI 反馈时长的说法：「The tests should not take more than a few minutes to run, with an upper limit of about 10 minutes」[https://dora.dev/capabilities/continuous-integration/]
