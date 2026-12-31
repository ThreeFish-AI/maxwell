import fs from "node:fs";
import path from "node:path";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { MarkdownRenderer } from "@/components/markdown/MarkdownRenderer";
import { extractHeadings } from "@/lib/markdown-headings";
import { stripLeadingTitleHeading } from "@/lib/strip-leading-title";

describe("extractHeadings", () => {
  it("returns empty array for blank input", () => {
    expect(extractHeadings("")).toEqual([]);
    expect(extractHeadings("   \n  ")).toEqual([]);
  });

  it("keeps only H2/H3/H4 and filters H1/H5/H6", () => {
    const md = `# Title\n\n## Intro\n\n### Why\n\n#### Detail\n\n##### Skipped\n\n###### Skipped\n`;
    const headings = extractHeadings(md);
    expect(headings.map((h) => h.depth)).toEqual([2, 3, 4]);
    expect(headings.map((h) => h.text)).toEqual(["Intro", "Why", "Detail"]);
  });

  it("dedupes repeated heading text the same way as rehype-slug", () => {
    // rehype-slug 与 github-slugger 对重复文本会追加 -1 / -2。
    // 重要：H1 也参与 slug 计数（先 slug 后过滤），以保证与 rehype-slug 完全一致。
    const md = `# Intro\n\n## Intro\n\n## Intro\n`;
    const headings = extractHeadings(md);
    expect(headings.map((h) => h.slug)).toEqual(["intro-1", "intro-2"]);
  });

  it("handles Chinese text via github-slugger transliteration rules", () => {
    const md = `## 设计要点\n\n### 复用驱动\n`;
    const headings = extractHeadings(md);
    expect(headings.length).toBe(2);
    // github-slugger 默认仅做小写化与空格转 dash，中文按字符保留
    expect(headings[0].slug).toBe("设计要点");
    expect(headings[1].slug).toBe("复用驱动");
  });

  it("preserves heading order across mixed depths", () => {
    const md = `## A\n\n### A.1\n\n## B\n\n### B.1\n\n#### B.1.a\n`;
    const headings = extractHeadings(md);
    expect(headings.map((h) => `${h.depth}:${h.text}`)).toEqual([
      "2:A",
      "3:A.1",
      "2:B",
      "3:B.1",
      "4:B.1.a",
    ]);
  });

  it("strips inline formatting in heading text", () => {
    const md = `## **Bold** and *italic* and \`code\`\n`;
    const headings = extractHeadings(md);
    expect(headings[0].text).toBe("Bold and italic and code");
  });
});

// 目录点得动，靠的是 extractHeadings 算的锚点跟 rehype-slug 给正文标题的 id 一样。
describe("目录锚点跟正文标题的 id 对得上", () => {
  const ICON = "/assets/repo/data/brand/faculties/perception.svg";

  /** 正文里有字的 H2–H4 的 id，用的是页面那个渲染器。 */
  const bodyIds = (md: string) => {
    const html = renderToStaticMarkup(createElement(MarkdownRenderer, { content: md }));
    const page = new DOMParser().parseFromString(html, "text/html");
    page.querySelectorAll(".wiki-anchor-link").forEach((link) => link.remove());
    return Array.from(page.querySelectorAll("h2, h3, h4"))
      .filter((heading) => heading.textContent?.trim())
      .map((heading) => heading.id);
  };

  it.each([
    ["markdown 写的", `![](${ICON})`],
    ["带替代文字的", `![慧眼的图标](${ICON})`],
    ["用 <img> 写的", `<img src="${ICON}" width="20">`],
    ["用 <img> 写、带替代文字的", `<img src="${ICON}" alt="慧眼的图标">`],
  ])("清单 5：标题开头放图，%s，后面跟普通空格", (_name, image) => {
    const md = `## ${image} 慧眼 · 感知\n\n### ${image} 怎么用 ${image}\n`;
    const toc = extractHeadings(md);
    expect(toc.map((h) => h.text)).toEqual(["慧眼 · 感知", "怎么用"]);
    expect(toc.map((h) => h.slug)).toEqual(bodyIds(md));
  });

  it("清单 6：只有图没有字的标题不进目录，后面的标题和两个一样的标题照样对得上", () => {
    const md = [
      `## ![](${ICON})`,
      `## ![图标](${ICON})`,
      `## <img src="${ICON}">`,
      "## 图标",
      "## 用法",
      `### ![用法](${ICON}) 用法`,
      "## 用法",
      "##",
      "## 用法",
    ].join("\n\n");
    const toc = extractHeadings(md);
    expect(toc.map((h) => h.text)).toEqual(["图标", "用法", "用法", "用法", "用法"]);
    expect(toc.map((h) => h.slug)).toEqual(bodyIds(md));
  });

  const conceptsDir = path.resolve("../../docs/concepts");
  const concepts = fs
    .readdirSync(conceptsDir, { recursive: true, encoding: "utf8" })
    .filter((name) => name.endsWith(".md"))
    .sort();

  it("清单 7：docs/concepts 的说明页都找到了", () => {
    expect(concepts).toContain("readme.md");
    expect(concepts).toContain("subsystems/040-routine-multi-agent-faculty.md");
  });

  it.each(concepts)("清单 7：docs/concepts/%s", (name) => {
    const raw = fs.readFileSync(path.join(conceptsDir, name), "utf8");
    // 跟页面走同样两步：去掉文件头，去掉跟页面标题重复的 H1。
    const md = stripLeadingTitleHeading(raw.replace(/^---\n[\s\S]*?\n---\n/, ""));
    expect(extractHeadings(md).map((h) => h.slug)).toEqual(bodyIds(md));
  });
});
