# 护道人怎么改：语料库和一手资料里的依据

- Anthropic 的 Claude Code 团队发现，评审反复标出来的代码约「59%」从第一轮就在 [https://claude.dev/blog/solving-code-review-at-anthropic/]。
- 他们的四条改法：「A round cap.」 [https://claude.dev/blog/solving-code-review-at-anthropic/]，「Diff-only re-review after the first few passes.」 [https://claude.dev/blog/solving-code-review-at-anthropic/]，「Flag the class of bug, so the author fixes every instance, not one line.」 [https://claude.dev/blog/solving-code-review-at-anthropic/]，「No repeats of findings already posted.」 [https://claude.dev/blog/solving-code-review-at-anthropic/]。
- 改完以后，平均轮数从 2.08 降到 1.32，要五轮以上的从 8.9% 降到 1.5% [https://claude.dev/blog/solving-code-review-at-anthropic/]。
- 意见分三类，「Each is tagged Important, Nit, or Pre-existing」 [https://claude.dev/blog/solving-code-review-at-anthropic/]。
- 评审器该不该上，看任务难度：「It is worth the cost when the task sits beyond what the current model does reliably solo.」 [k1744]
- 多个评委没有更好：「a single LLM call with a single prompt outputting scores from 0.0-1.0 and a pass-fail grade was the most consistent」 [k998]
- 评审自己也要被测：「The evaluator should be treated as a component under test, not as an oracle outside the system.」 [k109]
- 评审用的模型要写明：「This includes the exact foundation model version」 [k2991]
