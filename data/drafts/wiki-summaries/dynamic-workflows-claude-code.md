这是 Anthropic 发在 Claude 博客上的功能公告，介绍 Claude Code 的 dynamic workflows，针对单个 Agent 一遍做不完的大任务，例如整个代码库查 Bug、改动几百个文件的迁移。Claude 自己写编排脚本，在一个会话里并行跑几十到几百个子 Agent，结果先由别的 Agent 核对、反驳，再汇总给用户，中断后能接着跑。

文中案例是 Jarred Sumner 用它把 Bun 这个项目从 Zig 语言移植到 Rust：约 75 万行 Rust 代码，现有测试通过率 99.8%，从首个提交到合并用了十一天，每个文件配两个评审 Agent。公告也写明两点限制：token 消耗明显多于普通会话，建议先拿范围小的任务试；这次移植当时还没上生产。
