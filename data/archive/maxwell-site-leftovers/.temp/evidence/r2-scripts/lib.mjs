// 本地静态服务 + 页面清单 + 等页面稳定下来。只读 site 目录。
import http from "node:http"; import fs from "node:fs"; import path from "node:path";
const TYPES = { ".html": "text/html; charset=utf-8", ".css": "text/css", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif", ".ico": "image/x-icon", ".woff2": "font/woff2", ".woff": "font/woff", ".ttf": "font/ttf", ".txt": "text/plain; charset=utf-8", ".wasm": "application/wasm" };
export async function serve(root) {
  root = path.resolve(root);
  const server = http.createServer((req, res) => {
    let p; try { p = decodeURIComponent(new URL(req.url, "http://x").pathname); } catch { res.writeHead(400).end(); return; }
    let f = path.normalize(path.join(root, p));
    if (f !== root && !f.startsWith(root + path.sep)) { res.writeHead(403).end(); return; }
    let code = 200; if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, "index.html");
    if (!fs.existsSync(f)) { f = path.join(root, "404.html"); code = 404; }
    res.writeHead(code, { "content-type": TYPES[path.extname(f)] ?? "application/octet-stream", "cache-control": "no-store" }); fs.createReadStream(f).pipe(res);
  });
  await new Promise((r) => server.listen(0, "127.0.0.1", r));
  return { url: `http://127.0.0.1:${server.address().port}`, close: () => server.close() };
}
export const pages = (root) => fs.readdirSync(root, { recursive: true, encoding: "utf8" })
  .filter((f) => f.endsWith(".html") && !/^(_next|assets|pagefind)\//.test(f)).sort()
  .map((f) => "/" + f.replace(/(^|\/)index\.html$/, "$1"));
/** 字体、mermaid 图、懒加载的图都到位以后再量。 */
export async function settle(page) {
  await page.evaluate(async () => {
    const wait = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelectorAll('img[loading="lazy"]').forEach((i) => { i.loading = "eager"; });
    await Promise.race([document.fonts.ready, wait(8000)]);
    const until = async (ok, ms) => { const t = performance.now(); while (!ok() && performance.now() - t < ms) await wait(50); return ok(); };
    window.__settled = {
      mermaid: await until(() => [...document.querySelectorAll(".wiki-mermaid-diagram, .wiki-mermaid")].every((d) => d.querySelector("svg, .wiki-mermaid-error, pre")), 15000),
      images: await until(() => [...document.images].every((i) => i.complete), 15000),
    };
    await document.fonts.ready; await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  });
  return page.evaluate(() => window.__settled);
}
export async function pool(items, n, work) {
  const out = new Array(items.length); let next = 0;
  await Promise.all(Array.from({ length: n }, async (_, w) => { for (;;) { const i = next++; if (i >= items.length) return; out[i] = await work(items[i], w); } }));
  return out;
}
