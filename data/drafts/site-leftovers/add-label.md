加一处小的，跟 7 处一起修，同一个 PR：每个有高亮的代码块，右上角的语言标签现在写成「HLJS BASH」，应该只写「BASH」。

- 看到的地方：https://threefish-ai.github.io/maxwell/concepts/subsystems/039-the-routine-system/ 「判定」下面那个代码块。
- 我读代码猜的原因，你核：`rehype-highlight` 给 `<code>` 加了 `hljs` 这个 class，`MarkdownRenderer.tsx` 从 className 里取语言时把它一起带上了，`CodeBlock.tsx:31` 原样显示。
- 要的结果：只显示 `language-` 后面那个词；没写语言的代码块不出标签；`mermaid` 等另有处理的照旧。
- 测试写在你本来就要改的 `apps/wiki/tests/components/MarkdownRenderer.test.tsx` 里，注释写「标签」，不占清单编号。契约、指纹、验收命令都不变。
- 报告和 PR 正文里提一句。别的地方不用跟着扩。
