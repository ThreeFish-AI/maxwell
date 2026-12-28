import path from "node:path";
import { fileURLToPath } from "node:url";

import { render } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

// layout 和页面模块依赖的两样东西在 vitest 里不可用，换成空实现。
vi.mock("server-only", () => ({}));
vi.mock("next/font/google", () => ({ Inter: () => ({ variable: "", className: "" }) }));

const testDir = path.dirname(fileURLToPath(import.meta.url));
process.env.WIKI_CONTENT_DIR = path.resolve(testDir, "../../content.fixture");

// 模块在加载时就读上面的环境变量，所以不能静态 import。放在顶层加载，转译耗时不算进单条测试的时限。
const { metadata } = await import("@/app/layout");
const { generateMetadata } = await import("@/app/[pubSlug]/[...entrySlug]/page");
const { WikiHeader } = await import("@/components/WikiHeader");
const { buildReservedDocsTab } = await import("@/lib/wiki-api");

describe("站名", () => {
  it("标签页标题用 Maxwell Wiki，没有旧站名", async () => {
    expect(metadata.title).toBe("Maxwell Wiki — 知识库发布站点");
    for (const pubSlug of ["negentropy", "wiki"]) {
      const entrySlug = pubSlug === "wiki" ? ["harness-engineering", "getting-started"] : ["concepts", "overview"];
      const page = await generateMetadata({ params: Promise.resolve({ pubSlug, entrySlug }) });
      expect(page.title).toBe(`${entrySlug.join("/")} — Maxwell Wiki`);
      expect(String(page.description)).not.toMatch(/negentropy/i);
    }
  });

  it("页头的站名、栏目名和图片说明里没有旧站名", () => {
    const { container } = render(
      <WikiHeader reservedTab={buildReservedDocsTab({ reservedExists: true, isReserved: true })} />,
    );
    const shown = [
      container.textContent,
      ...Array.from(container.querySelectorAll("[alt], [aria-label], [title]"), (el) =>
        ["alt", "aria-label", "title"].map((name) => el.getAttribute(name) ?? "").join(" "),
      ),
    ].join(" ");

    expect(shown).toContain("Maxwell Wiki");
    expect(shown).not.toMatch(/negentropy/i);
  });
});
