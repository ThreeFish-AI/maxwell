import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";

import { WikiLayoutShell } from "@/components/WikiLayoutShell";
import { WikiSearchProvider } from "@/components/WikiSearchProvider";

// layout 和页面模块依赖的几样东西在 vitest 里不可用，换成空实现。
vi.mock("server-only", () => ({}));
vi.mock("next/font/google", () => ({ Inter: () => ({ variable: "", className: "" }) }));
vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: () => {}, replace: () => {}, prefetch: () => {} }),
  useSearchParams: () => new URLSearchParams(),
}));

const testDir = path.dirname(fileURLToPath(import.meta.url));
process.env.WIKI_CONTENT_DIR = path.resolve(testDir, "../../content.fixture");

// 模块在加载时就读上面的环境变量，所以不能静态 import。
const { default: RootLayout } = await import("@/app/layout");
const { default: HomePage } = await import("@/app/page");
const { default: PublicationPage } = await import("@/app/[pubSlug]/page");
const { default: EntryPage } = await import("@/app/[pubSlug]/[...entrySlug]/page");
const { default: GraphPage } = await import("@/app/[pubSlug]/graph/page");
const { wikiApi } = await import("@/lib/content-source");

const publication = (pubSlug: string) => PublicationPage({ params: Promise.resolve({ pubSlug }) });
const graph = (pubSlug: string) => GraphPage({ params: Promise.resolve({ pubSlug }) });
const entry = (pubSlug: string, ...entrySlug: string[]) =>
  EntryPage({ params: Promise.resolve({ pubSlug, entrySlug }) });

/** 源文件已经被移走的那一页：内容包里还留着条目，但没有对应的文档。 */
const orphaned = () => {
  const item = { id: "gone", document_id: null, entry_slug: "gone", entry_title: "旧文", is_index_page: false };
  vi.spyOn(wikiApi, "getEntries").mockResolvedValue({ items: [{ ...item, status: "orphaned" }], total: 1 });
  return entry("wiki", "gone");
};

/** 网址哪一页都对不上时，GitHub Pages 给的 404.html。 */
const notFound = async () => {
  const file = path.resolve(testDir, "../../src/app/not-found.tsx");
  expect(fs.existsSync(file), "没有 src/app/not-found.tsx：404 页用的是 Next 自带的，里面没有 <main>").toBe(true);
  const { default: NotFound } = await import(/* @vite-ignore */ file);
  return <NotFound />;
};

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  document.body.innerHTML = "";
});

describe("「跳到主要内容」", () => {
  it.each<[string, () => ReactNode | Promise<ReactNode>, string]>([
    ["首页", HomePage, "从这里开始读"],
    ["文章", () => entry("wiki", "harness-engineering", "getting-started"), "架构示意"],
    ["目录", () => entry("maxwell", "concepts"), "认识 Maxwell"],
    ["一组文章的首页", () => publication("wiki"), "篇文档"],
    ["图谱", () => graph("wiki"), "d3-force"],
    ["没有图谱的图谱页", () => graph("maxwell"), "这一组没有图谱"],
    ["没找到：文档", () => entry("wiki", "nope"), "文档未找到"],
    ["没找到：已失效的文档", orphaned, "该文档已失效"],
    ["没找到：一组文章", () => publication("nope"), "Wiki 未找到"],
    ["没找到：图谱", () => graph("nope"), "Wiki 未找到"],
    ["没找到：404", notFound, "404"],
  ])("清单 4：%s，跳得到正文", async (_name, open, text) => {
    const html = renderToStaticMarkup(<RootLayout>{await open()}</RootLayout>);
    document.body.innerHTML = new DOMParser().parseFromString(html, "text/html").body.innerHTML;

    expect(document.querySelector(".skip-link")?.getAttribute("href")).toBe("#wiki-main");
    const targets = document.querySelectorAll<HTMLElement>('[id="wiki-main"]');
    expect(targets).toHaveLength(1);
    const [main] = targets;
    expect(main.tagName).toBe("MAIN");
    expect(main.textContent).toContain(text);
    expect(document.querySelectorAll("main")).toHaveLength(1);

    main.focus();
    expect(document.activeElement).toBe(main);
    expect(main.tabIndex).toBe(-1); // 只有点了跳转才落到这里，平时按 Tab 不多停一下
  });

  it("焦点在正文上时开搜索再关掉：焦点回到正文，页面不跟着滚", async () => {
    render(
      <WikiSearchProvider pubSlug="wiki">
        <WikiLayoutShell sidebar={null}>正文</WikiLayoutShell>
      </WikiSearchProvider>,
    );
    const main = screen.getByRole("main");
    main.focus();
    const focus = vi.spyOn(main, "focus");

    fireEvent.keyDown(document, { key: "k", metaKey: true });
    const search = screen.getByRole("textbox", { name: "搜索文档" });
    await waitFor(() => expect(document.activeElement).toBe(search));
    fireEvent.keyDown(search, { key: "Escape" });

    expect(document.activeElement).toBe(main);
    expect(focus.mock.calls).toEqual([[{ preventScroll: true }]]);
  });
});
