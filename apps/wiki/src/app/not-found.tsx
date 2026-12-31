import NextNotFound from "next/dist/client/components/builtin/not-found";

/**
 * 网址对不上任何页面时的 404（静态导出成 `404.html`）。
 *
 * 样子就是 Next 自带的那一页，只在外面套一层 `<main>`：自带的没有，「跳到主要内容」没地方落。
 */
export default function NotFound() {
  return (
    <main id="wiki-main" tabIndex={-1}>
      <NextNotFound />
    </main>
  );
}
