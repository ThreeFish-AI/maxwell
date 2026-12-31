/// <reference lib="dom" />
import fs from "node:fs";
import path from "node:path";
import { describe, expect, it, beforeEach, vi } from "vitest";
import { render, cleanup, fireEvent } from "@testing-library/react";
import { renderToStaticMarkup } from "react-dom/server";
import { WikiArticleMeta } from "@/components/WikiArticleMeta";
import { MarkdownRenderer } from "@/components/markdown/MarkdownRenderer";
import { extractHeadings } from "@/lib/markdown-headings";

beforeEach(() => {
  cleanup();
});

describe("MarkdownRenderer", () => {
  it("透传后端 <img> 的 width / height / style 属性", () => {
    // 模拟后端 _image_to_markdown (assembly.py R7+) 输出的内联 HTML：
    // <img src="./images/fig.png" alt="Figure 1" width="687" height="347"
    //  style="max-width:100%;height:auto;" />
    const md = `<img src="./images/fig.png" alt="Figure 1" width="687" height="347" style="max-width:100%;height:auto;" />`;

    const { container } = render(<MarkdownRenderer content={md} />);
    const img = container.querySelector("img");

    expect(img).not.toBeNull();
    expect(img?.getAttribute("width")).toBe("687");
    expect(img?.getAttribute("height")).toBe("347");
    // rehype-sanitize 会把 CSS 属性转为驼峰内联 style 对象
    const style = img?.style;
    expect(style?.maxWidth).toBe("100%");
    expect(style?.height).toBe("auto");
  });

  it("无 width/height 的标准 markdown 图片仍能正常渲染", () => {
    const md = "![alt text](./images/photo.png)";
    const { container } = render(<MarkdownRenderer content={md} />);
    const img = container.querySelector("img");

    expect(img).not.toBeNull();
    expect(img?.getAttribute("src")).toBe("./images/photo.png");
    expect(img?.getAttribute("alt")).toBe("alt text");
  });

  it("合并后端 style 与站点 borderRadius", () => {
    const md = `<img src="./images/fig.png" width="100" style="max-width:100%;height:auto;" />`;
    const { container } = render(<MarkdownRenderer content={md} />);
    const img = container.querySelector("img");

    expect(img).not.toBeNull();
    const style = img?.style;
    expect(style?.maxWidth).toBe("100%");
    expect(style?.height).toBe("auto");
    expect(style?.borderRadius).toMatch(/var\(--wiki-radius\)/);
  });

  it("大图（width ≥ 400）使用 width:100% 填满容器", () => {
    const md = `<img src="./images/fig.png" width="602" height="332" style="max-width:100%;height:auto;" />`;
    const { container } = render(<MarkdownRenderer content={md} />);
    const img = container.querySelector("img");

    expect(img).not.toBeNull();
    const style = img?.style;
    expect(style?.width).toBe("100%");
    expect(style?.maxWidth).toBe("100%");
    expect(style?.height).toBe("auto");
  });

  it("容器不设 translate 属性，允许浏览器翻译", () => {
    const { container } = render(<MarkdownRenderer content="Hello world" />);
    const body = container.querySelector(".wiki-markdown-body");
    expect(body).not.toBeNull();
    expect(body?.getAttribute("translate")).toBeNull();
  });

  it("小图（width < 400）不添加 width:100% 撑开样式", () => {
    const md = `<img src="./images/icon.png" width="46" height="32" style="max-width:100%;height:auto;" />`;
    const { container } = render(<MarkdownRenderer content={md} />);
    const img = container.querySelector("img");

    expect(img).not.toBeNull();
    const style = img?.style;
    // 小图不应有 width:100%，保持后端 max-width:100% 原样
    expect(style?.width).not.toBe("100%");
    expect(style?.maxWidth).toBe("100%");
  });

  // 行内小图：只有角色图标（data/brand/faculties/）跟着文字走，点了不放大；别的图多小都能放大。
  describe("行内小图", () => {
    const ICON = "/assets/repo/data/brand/faculties/perception.svg";
    const show = (md: string) => {
      const { container } = render(<MarkdownRenderer content={md} />);
      return container.querySelector("img")!;
    };
    /** 点一下、按回车、按空格，哪几样弹出了放大层。 */
    const opens = (img: Element) =>
      (["click", "Enter", " "] as const).filter((act) => {
        if (act === "click") fireEvent.click(img);
        else fireEvent.keyDown(img, { key: act });
        const open = document.querySelector('[role="dialog"]') !== null;
        if (open) fireEvent.keyDown(document, { key: "Escape" });
        return open;
      });

    it.each([
      ["写了宽", `<img src="${ICON}" alt="慧眼" width="20" height="24">`, { width: "20", height: "24", style: null }],
      ["没写宽", `![慧眼](${ICON}) 慧眼 · 感知`, { width: null, height: null, style: null }],
      ["带 style", `<img src="${ICON}" width="18" style="opacity:0.5;height:auto;">`, { width: "18", height: null, style: "opacity: 0.5; height: auto;" }],
    ])("清单 2：角色图标（%s）不弹放大层、不进 Tab 序，宽高和 style 原样带上", (_name, md, attrs) => {
      const img = show(md);
      expect(img.className).toBe("wiki-inline-icon");
      expect(img.getAttribute("tabindex")).toBeNull();
      expect(opens(img)).toEqual([]);
      expect(Object.fromEntries(Object.keys(attrs).map((name) => [name, img.getAttribute(name)]))).toEqual(attrs);
    });

    /** 《Code as Agent Harness》里两张宽 32 的图，标签照抄。 */
    const paperImage = (name: string) =>
      `<img src="/assets/c9f80764/${name}.png" alt="${name}.png" width="32" height="32" style="max-width:100%;height:auto;" />`;
    it.each([
      ["没写宽度的图", "![图](./images/photo.png)"],
      ["清单 1：论文里宽 32 的 img_7_14", paperImage("img_7_14")],
      ["清单 1：论文里宽 32 的 img_7_2", paperImage("img_7_2")],
      ["清单 3：宽写成 30% 的图", '<img src="./images/photo.png" width="30%">'],
      ["清单 3：宽写成 abc 的图", '<img src="./images/photo.png" width="abc">'],
      ["清单 3：宽写成空的图", '<img src="./images/photo.png" width="">'],
    ])("%s：是普通图，点得开，能用 Tab 走到", (_name, md) => {
      const error = vi.spyOn(console, "error").mockImplementation(() => {});
      try {
        const img = show(md);
        expect(img.className).toBe("");
        expect(img.tabIndex).toBe(0);
        expect(img.style.cursor).toBe("zoom-in");
        expect(img.style.width).toBe("");
        expect(opens(img)).toEqual(["click", "Enter", " "]);
        expect(error).not.toHaveBeenCalled();
      } finally {
        error.mockRestore();
      }
    });

    it("样式压得过正文图片那条规则：不占上下边距，跟文字对齐", () => {
      const sheet = document.createElement("style");
      sheet.textContent = fs.readFileSync(path.resolve("src/styles/components/markdown.css"), "utf8");
      document.head.append(sheet);
      try {
        const { display, marginTop, marginBottom, verticalAlign, cursor } = getComputedStyle(show(`![](${ICON}) 慧眼`));
        expect({ display, marginTop, marginBottom, verticalAlign, cursor }).toEqual({
          display: "inline-block", marginTop: "0px", marginBottom: "0px", verticalAlign: "-0.2em", cursor: "default",
        });
      } finally {
        sheet.remove();
      }
    });

    it("标题里图标和名字之间用 &nbsp;，右侧目录跳得到标题", () => {
      const md = `## ![](${ICON})&nbsp;慧眼 · 感知（perception）：查资料和核实`;
      const { container } = render(<MarkdownRenderer content={md} />);
      const [heading] = extractHeadings(md);
      expect(heading.text).toBe("慧眼 · 感知（perception）：查资料和核实");
      expect(container.querySelector("h2")?.id).toBe(heading.slug);
    });
  });

  // notranslate：块级豁免——代码块/公式等不参与浏览器翻译，正文其余仍可翻译。
  describe("notranslate 块级豁免", () => {
    it("fenced 代码块的 <pre> 带 notranslate，内层 <code> 不污染（语言标签不受影响）", () => {
      const md = "```js\nconst enabled = true;\n```";
      const { container } = render(<MarkdownRenderer content={md} />);

      const pre = container.querySelector(".wiki-code-block pre");
      expect(pre).not.toBeNull();
      expect(pre?.classList.contains("notranslate")).toBe(true);

      // 内层 code 不应被追加 notranslate（否则会污染 CodeBlock 的语言标签计算）。
      const code = container.querySelector(".wiki-code-block code");
      expect(code).not.toBeNull();
      expect(code?.classList.contains("notranslate")).toBe(false);
    });

    it("行内代码的 <code> 带 notranslate", () => {
      const md = "使用 `useState` 钩子管理状态。";
      const { container } = render(<MarkdownRenderer content={md} />);

      const inlineCode = container.querySelector("code");
      expect(inlineCode).not.toBeNull();
      expect(inlineCode?.textContent).toBe("useState");
      expect(inlineCode?.classList.contains("notranslate")).toBe(true);
      // 行内代码不进 pre，应为裸 code。
      expect(inlineCode?.closest("pre")).toBeNull();
    });

    it("块级公式 $$...$$ 的 .katex-display 带 notranslate", () => {
      // 独占成行的 $$ 围栏才会被 remark-math 解析为 display 公式（同行 $$...$$ 是行内）。
      const md = "$$\nE = mc^2\n$$";
      const { container } = render(<MarkdownRenderer content={md} />);

      const display = container.querySelector(".katex-display");
      expect(display).not.toBeNull();
      expect(display?.classList.contains("notranslate")).toBe(true);
    });

    it("行内公式 $...$ 的 .katex 带 notranslate", () => {
      const md = "质能方程 $E=mc^2$ 广为人知。";
      const { container } = render(<MarkdownRenderer content={md} />);

      const katex = container.querySelector(".katex");
      expect(katex).not.toBeNull();
      expect(katex?.classList.contains("notranslate")).toBe(true);
    });
  });

  // 标签：代码块右上角只写语言名。rehype-highlight 给 <code> 加的 hljs 不能跟着显示出来。
  describe("代码块的语言标签", () => {
    it.each([
      ["写了语言", "```bash\nls\n```", ["bash"]],
      ["语言名里有符号", "```c++\nint a;\n```", ["c++"]],
      ["不认识的语言", "```foolang\nx\n```", ["foolang"]],
      ["没写语言，不出标签", "```\nls\n```", []],
      ["四个空格缩进的，不出标签", "    ls\n", []],
    ])("%s", (_name, md, labels) => {
      const { container } = render(<MarkdownRenderer content={md} />);
      expect(container.querySelectorAll(".wiki-code-block")).toHaveLength(1);
      expect(Array.from(container.querySelectorAll(".wiki-code-lang"), (el) => el.textContent)).toEqual(labels);
    });

    it("mermaid 照旧画成图，不当代码块", () => {
      const html = renderToStaticMarkup(<MarkdownRenderer content={"```mermaid\ngraph TD\n```"} />);
      expect(html).toContain("wiki-mermaid");
      expect(html).not.toContain("wiki-code-lang");
    });
  });

  // 手机不晃：太长的公式在自己那一块里左右滑，整串的邮箱能折行，都不把整页撑宽。
  describe("手机不晃", () => {
    /** jsdom 不看屏幕多宽，`@media (max-width…)` 里的规则一律当没有：拿出来单放一份，就是手机上的样子。 */
    beforeEach(() => {
      const add = (css: string) => {
        const sheet = document.createElement("style");
        sheet.textContent = css;
        return document.head.appendChild(sheet);
      };
      const files = ["node_modules/katex/dist/katex.min.css", "src/styles/components/markdown.css", "src/styles/components/doc.css"];
      const all = add(files.map((file) => fs.readFileSync(path.resolve(file), "utf8")).join("\n"));
      const narrow = Array.from(all.sheet!.cssRules).filter((rule): rule is CSSMediaRule =>
        /max-width:\s*768px/.test((rule as Partial<CSSMediaRule>).media?.mediaText ?? ""));
      const phone = add(narrow.flatMap((rule) => Array.from(rule.cssRules, (inner) => inner.cssText)).join("\n"));
      return () => [all, phone].forEach((sheet) => sheet.remove());
    });

    it("夹在句子里的公式，每个不能折行的整块各自能滑，字不变", () => {
      const { container } = render(<MarkdownRenderer content="取 $a+b=c$ 为准" />);
      const blocks = Array.from(container.querySelectorAll(".katex-base"));
      expect(blocks.map((block) => block.textContent)).toEqual(["a+", "b=", "c"]);
      for (const block of blocks) {
        const box = block.parentElement!;
        const { overflowX, maxWidth, display } = getComputedStyle(box);
        expect([box.className, box.childNodes.length]).toEqual(["wiki-math-scroll", 1]);
        // inline-flex 换成 inline-block，公式会往上跳。
        expect({ overflowX, maxWidth, display }).toEqual({ overflowX: "auto", maxWidth: "calc(100% + 0.5em)", display: "inline-flex" });
      }
    });

    it("独占一行的公式整个一起滑，编号跟在公式后面，不压在上面", () => {
      const { container } = render(<MarkdownRenderer content={"$$\na+b=c \\tag{1}\n$$"} />);
      expect(getComputedStyle(container.querySelector(".katex-display > .katex")!).overflowX).toBe("auto");
      expect(getComputedStyle(container.querySelector(".katex-tag")!).position).toBe("static");
      expect(container.querySelector(".wiki-math-scroll")).toBeNull();
    });

    it("作者栏里整串的邮箱能折行", () => {
      const { container } = render(<WikiArticleMeta authorName="{zhang,li,wang}@example.com" />);
      expect(getComputedStyle(container.firstElementChild!).getPropertyValue("overflow-wrap")).toBe("anywhere");
    });
  });

  // remark-math-sanitize：净化 PDF 提取语料的病态公式节点（货币误配对/未转义 %/Unicode 符号）。
  describe("remark-math-sanitize", () => {
    it("货币 $ 误配对（数学体含 CJK）降级回正文文本，$ 字面可见", () => {
      // 真实语料形态：相邻货币 $ 被 remark-math 配成 inlineMath，中间中文全进 math mode。
      const md = "按输入 $3/ 百万 token 、输出 $15/ 百万 token 的示例价格计算";
      const { container } = render(<MarkdownRenderer content={md} />);

      expect(container.querySelector(".katex")).toBeNull();
      const text = container.querySelector(".wiki-markdown-body")?.textContent ?? "";
      expect(text).toContain("$3/ 百万 token 、输出 $15/ 百万 token");
    });

    it("正常行内公式（数学体无 CJK）不受影响", () => {
      const md = "质能方程 $E=mc^2$ 广为人知。";
      const { container } = render(<MarkdownRenderer content={md} />);

      expect(container.querySelector(".katex")).not.toBeNull();
    });

    it("\\text{中文} 是合法用法，不触发 CJK 误降级", () => {
      const md = "向量投影 $\\text{A 在 B 上的投影} = \\frac{\\text{点积}}{\\text{B 的长度}}$";
      const { container } = render(<MarkdownRenderer content={md} />);

      expect(container.querySelector(".katex")).not.toBeNull();
    });

    it("未转义的 % 被转义，渲染不再吞掉其后内容（commentAtEnd 修复）", () => {
      const md = "$11.5%\\to15.0%$";
      const { container } = render(<MarkdownRenderer content={md} />);

      const katex = container.querySelector(".katex");
      expect(katex).not.toBeNull();
      // 修复前 % 后内容被当 TeX 注释吞掉，只剩 11.5；修复后应完整可见。
      expect(katex?.textContent).toContain("15.0");
      expect(katex?.textContent).toContain("%");
    });

    it("‖ 归一为 \\Vert，公式正常渲染（unknownSymbol 修复）", () => {
      const md = "KL 散度不对称：KL $(P‖Q) \\neq$ KL $(Q‖P)$";
      const { container } = render(<MarkdownRenderer content={md} />);

      const maths = container.querySelectorAll(".katex");
      expect(maths.length).toBe(2);
    });

    it("• 归一为 \\bullet，公式正常渲染", () => {
      const md = "$•$ Action model: Primary execution model for tool-";
      const { container } = render(<MarkdownRenderer content={md} />);

      expect(container.querySelector(".katex")).not.toBeNull();
    });

    it("病态公式净化后渲染零 KaTeX 告警（循证验证）", () => {
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
      try {
        const md = [
          "三轮调用总共 $0.022 ——看似很便宜。如果完全没有缓存，三轮输入成本约为 $0.029 ，加上输出后合计约 $0.036",
          "$11.5%\\to15.0%$",
          "KL $(P‖Q) \\neq$ KL $(Q‖P)$",
          "$•$ Action model",
          "$$\n    d_{L2}^2 = \\underbrace{\\|a\\|^2 + \\|b\\|^2}_{常数 2}\n$$",
        ].join("\n\n");
        const { container } = render(<MarkdownRenderer content={md} />);
        expect(container.querySelector(".wiki-markdown-body")).not.toBeNull();
        expect(warn).not.toHaveBeenCalled();
      } finally {
        warn.mockRestore();
      }
    });

    it("display 公式下标裸 CJK 包进 \\text{}，渲染为文本模式", () => {
      // mdast-util-math 对 display 公式把值存两份（node.value + data.hChildren 内
      // code>text 副本），须同步更新才能到达 KaTeX——本用例锁住该路径。
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
      try {
        const md = "$$\n    d_{L2}^2 = \\underbrace{\\|a\\|^2 + \\|b\\|^2}_{常数 2} - 2\\underbrace{(a\\cdot b)}_{\\text{点积/Cos}}\n$$";
        const { container } = render(<MarkdownRenderer content={md} />);
        const anns = [...container.querySelectorAll("annotation")].map((a) => a.textContent ?? "");
        const target = anns.find((t) => t.includes("d_{L2}"));
        expect(target).toContain("_{\\text{常数 2}}");
      } finally {
        warn.mockRestore();
      }
    });

    it("\\text{} 内的裸 % 同样被转义（catcode 14 不分模式，否则抛 ParseError）", () => {
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
      try {
        const md = "$\\text{增长 50%}$";
        const { container } = render(<MarkdownRenderer content={md} />);

        const katex = container.querySelector(".katex");
        expect(katex).not.toBeNull();
        // 未转义时 % 会注释掉闭合 }，KaTeX 抛错并渲染 .katex-error。
        expect(container.querySelector(".katex-error")).toBeNull();
        // KaTeX 文本模式把空格输出为 NBSP（U+00A0），归一后再比对。
        expect(katex?.textContent?.replace(/\u00A0/g, " ")).toContain("增长 50%");
        expect(warn).not.toHaveBeenCalled();
      } finally {
        warn.mockRestore();
      }
    });

    it("换行符 \\\\ 紧邻的裸 % 被识别为未转义（奇偶判定，非单字符回看）", () => {
      const warn = vi.spyOn(console, "warn").mockImplementation(() => {});
      try {
        // aligned 环境内 \\ 是合法换行（裸 display 模式下才有 newLineInDisplayMode 告警）。
        const md = "$$\n\\begin{aligned} a \\\\% b \\end{aligned}\n$$";
        const { container } = render(<MarkdownRenderer content={md} />);

        // 单字符回看会把 \\% 的 % 误判为已转义，导致 % 及其后内容被当注释吞掉。
        const ann = container.querySelector("annotation")?.textContent ?? "";
        expect(ann).toContain("\\\\\\%");
        expect(container.querySelector(".katex")?.textContent).toContain("%");
        expect(warn).not.toHaveBeenCalled();
      } finally {
        warn.mockRestore();
      }
    });

    it("已转义的 \\% 不被二次转义（幂等）", () => {
      const md = "$11.5\\% \\to 15.0\\%$";
      const { container } = render(<MarkdownRenderer content={md} />);

      const ann = container.querySelector("annotation")?.textContent ?? "";
      expect(ann).not.toContain("\\\\%");
      expect(container.querySelector(".katex")?.textContent).toContain("11.5%");
    });

    it("\\textrm 等 KaTeX 文本宏内的 CJK 不触发误降级", () => {
      // 文本宏白名单若漏项，其内 CJK 会逃过剥离而被货币误配对分支整条降级。
      const md = "梯度 $g = \\textrm{方向导数}$ 与 $h = \\textnormal{常规}$ 及 $k = \\textsf{无衬线}$";
      const { container } = render(<MarkdownRenderer content={md} />);

      expect(container.querySelectorAll(".katex").length).toBe(3);
    });

    it("下标非 CJK 文本（谚文/emoji）不被包进 \\text{}", () => {
      // CJK 区间若因字形混淆误写下界，会跨越谚文段与代理项而误纳非 CJK 字符。
      const md = "$$\nd_{한글} + e_{L2}\n$$";
      const { container } = render(<MarkdownRenderer content={md} />);

      const ann = container.querySelector("annotation")?.textContent ?? "";
      expect(ann).toContain("d_{한글}");
      expect(ann).not.toContain("\\text{한글}");
    });
  });
});
