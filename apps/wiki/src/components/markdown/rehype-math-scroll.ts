import type { Plugin } from "unified";
import { SKIP, visit } from "unist-util-visit";

/**
 * 夹在句子里的公式，KaTeX 排成几个不能折行的整块（`.katex-base`）。有一块比手机屏幕宽，整页就
 * 跟着左右晃。这里给每块外面套一层 `.wiki-math-scroll`，窄屏上由这一层自己滑，样式在 markdown.css。
 * 独占一行的公式（`.katex-display`）整个一起滑，不用套。须挂在 `rehypeKatex` 之后。
 */
export const rehypeMathScroll: Plugin = () => (tree) => {
  visit(tree, "element", (node: HastSpan, index, parent: { children: unknown[] } | undefined) => {
    const classes = node.properties?.className;
    if (!Array.isArray(classes)) return undefined;
    if (classes.includes("katex-display")) return SKIP;
    if (!classes.includes("katex-base") || !parent || index === undefined) return undefined;
    parent.children[index] = {
      type: "element",
      tagName: "span",
      properties: { className: ["wiki-math-scroll"] },
      children: [node],
    };
    return SKIP;
  });
};

/** 只用到这几样，不为它引入 `hast` 类型包。 */
interface HastSpan {
  type: "element";
  properties?: { className?: unknown };
}
