import Link from "next/link";

import { entryHref, type WikiNavTreeItem } from "@/lib/wiki-api";

/** 目录网址打开看到的内容：下面每一页的标题和简介，都能点。名字和简介由页面放在上面。 */
export function WikiDirectory({ pubSlug, item }: { pubSlug: string; item: WikiNavTreeItem }) {
  return (
    <>
      {item.entry_description && <p className="wiki-text-hint">{item.entry_description}</p>}
      <ul className="wiki-doc-index-list">
        {(item.children ?? []).map((child) => (
          <li key={child.entry_slug}>
            <Link href={entryHref(pubSlug, child.entry_slug)} className="wiki-doc-index-item">
              <strong>{child.entry_title || child.entry_slug}</strong>
              {child.entry_description && <span className="wiki-doc-index-desc">{child.entry_description}</span>}
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}
