# Maxwell 文档首页

这里是 Maxwell 收录和写的精读、它们的图，和两个工具的说明。

## 去哪找什么

| 要找什么 | 去哪 |
| :--- | :--- |
| Maxwell 怎么用、怎么设计 | [说明总览](./concepts/readme.md)，想装一个先看[快速上手](./concepts/user-guide/quickstart.md) |
| 按主题找精读 | [研究索引](./research/readme.md) |
| 研究结论跟 negentropy 的实现怎么对应 | [机制映射汇总](./research/mapping-negentropy.md) |
| 网站程序和转换程序的说明 | [参考索引](./reference/readme.md) |
| 文档清单，每条讲什么、什么时候看 | [知识索引](./.agents/knowledge-map.md) |
| 以前踩过的坑和处理办法 | [踩坑记录](./.agents/issue.md) |
| 图片、动效、视频和交互 HTML 怎么放进文档 | [文档媒体资产规范](./.agents/doc-media-assets.md) |
| 文档在 Wiki 上的先后顺序 | [Wiki 文档排序元数据规范](./.agents/wiki-docs-ordering.md) |

## 建议先读

- [Context Engineering 通俗全解](./research/cognitive-context/010-context-engineering.md)：讲上下文工程是什么、为什么是构建可靠 Agent 系统的核心学科。刚接触这个方向时看。
- [Learn Claude Code 五层 Harness 精读总览](./research/agent-harness/170-claude-code-harness-overview.md)：从执行、规划、记忆、时机到协作五层怎么层层依赖。想看清 Agent 运行时外壳时看。
- [Context Layer 技术蓝图](./research/cognitive-context/013-context-layer-blueprint.md)：Agent 系统的上下文怎么供给、治理、装配和验证。做上下文层设计时看。
- [Agent Skills 开放标准精读](./research/agent-infra/230-agent-skills-standard.md)：一个文件夹加一份 `SKILL.md` 的知识打包格式。要写或接入 Skill 时看。
- [Rewriting Their Own Rules 精读](./research/self-evolution/263-rewriting-their-own-rules.md)：AI 改自己的提示词时，一句禁令能不能留下，看判分用的测试有没有错。做提示词自动改写或评测时看。
