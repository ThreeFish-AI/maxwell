import path from "node:path";
import { fileURLToPath } from "node:url";

import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

// 页面模块依赖的两样东西在 vitest 里不可用，换成空实现。
vi.mock("server-only", () => ({}));
vi.mock("next/navigation", () => ({
  usePathname: () => "/",
  useRouter: () => ({ push: () => {}, replace: () => {}, prefetch: () => {} }),
  useSearchParams: () => new URLSearchParams(),
}));

const testDir = path.dirname(fileURLToPath(import.meta.url));
process.env.WIKI_CONTENT_DIR = path.resolve(testDir, "../../content.fixture");

// 模块在加载时就读上面的环境变量，所以不能静态 import。
const { default: WikiEntryPage } = await import("@/app/[pubSlug]/[...entrySlug]/page");

describe("目录网址打开的页面", () => {
  it("列出下面每一页，不显示「该文档已失效」", async () => {
    const element = await WikiEntryPage({
      params: Promise.resolve({ pubSlug: "negentropy", entrySlug: ["concepts"] }),
    });
    const page = new DOMParser().parseFromString(renderToStaticMarkup(element), "text/html");

    expect(page.body.textContent).not.toContain("该文档已失效");
    // 侧栏里也有这些链接，只看正文里的目录列表。
    const listed = Array.from(page.querySelectorAll(".wiki-doc-index-list a"), (a) => a.getAttribute("href"));
    expect(listed).toEqual(["/negentropy/concepts/overview", "/negentropy/concepts/user-guide"]);
  });
});
