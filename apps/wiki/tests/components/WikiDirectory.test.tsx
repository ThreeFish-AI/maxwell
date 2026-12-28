import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { WikiDirectory } from "@/components/WikiDirectory";
import { findDirectory, type WikiNavTreeItem } from "@/lib/wiki-api";

const doc = (slug: string, title: string, description: string | null = null): WikiNavTreeItem => ({
  entry_id: slug,
  document_id: `d-${slug}`,
  entry_slug: slug,
  entry_title: title,
  entry_description: description,
  entry_kind: "DOCUMENT",
  is_index_page: false,
});

const tree: WikiNavTreeItem[] = [
  {
    entry_id: "c",
    document_id: null,
    entry_slug: "concepts",
    entry_title: "说明",
    entry_description: "Maxwell 是什么、怎么用",
    entry_kind: "CONTAINER",
    is_index_page: false,
    children: [
      doc("concepts/framework", "整体架构", "一个会话加六个技能"),
      {
        ...doc("concepts/user-guide", "用户指南"),
        document_id: null,
        entry_kind: "CONTAINER",
        children: [doc("concepts/user-guide/faq", "常见问题")],
      },
    ],
  },
  { ...doc("lost", "丢了源文件"), document_id: null },
];

describe("findDirectory", () => {
  it("目录返回它的导航节点", () => {
    const node = findDirectory(tree, { entry_slug: "concepts/user-guide", document_id: null });
    expect(node?.entry_title).toBe("用户指南");
  });

  it("文章、丢了源文件的条目和树里没有的网址不算目录", () => {
    expect(findDirectory(tree, { entry_slug: "concepts/framework", document_id: "d" })).toBeNull();
    expect(findDirectory(tree, { entry_slug: "lost", document_id: null })).toBeNull();
    expect(findDirectory(tree, { entry_slug: "concepts", document_id: null, status: "orphaned" })).toBeNull();
    expect(findDirectory(tree, { entry_slug: "gone", document_id: null })).toBeNull();
  });
});

describe("WikiDirectory", () => {
  it("列出下面每一页的标题和简介，链接指到各自的页面", () => {
    render(<WikiDirectory pubSlug="negentropy" item={tree[0]} />);

    expect(screen.getByText("Maxwell 是什么、怎么用")).toBeDefined();
    const links = screen.getAllByRole("link");
    // 尾斜杠由 next.config 的 trailingSlash 在构建时补上，测试环境里 Link 不补。
    expect(links.map((a) => a.getAttribute("href")?.replace(/\/$/, ""))).toEqual([
      "/negentropy/concepts/framework",
      "/negentropy/concepts/user-guide",
    ]);
    expect(links[0].textContent).toBe("整体架构一个会话加六个技能");
    expect(links[1].textContent).toBe("用户指南");
  });
});
