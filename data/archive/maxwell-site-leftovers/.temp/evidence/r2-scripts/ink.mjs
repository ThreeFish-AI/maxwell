// 有没有被切掉笔画：每个滑动块截一次，再把裁切关掉（overflow: visible）截一次，两张在滑动块的宽度内应当一样。滑到最左、最右各比一次。
import fs from "node:fs"; import path from "node:path"; import * as pw from "playwright"; import { PNG } from "pngjs"; import { serve, pages, settle, pool } from "./lib.mjs";
const [site, engine, widthArg] = process.argv.slice(2); const server = await serve(site); const browser = await pw[engine].launch(); const t0 = Date.now();
const list = pages(site).filter((p) => fs.readFileSync(path.join(site, p.endsWith("/") ? p + "index.html" : p), "utf8").includes('class="katex-base"'));
// 一页一页分段截：开着裁切一张、关掉一张
const jobs = widthArg.split(",").map(Number).flatMap((w) => list.map((p) => ({ w, p }))); const bad = []; let total = 0, shots = 0;
await pool(jobs, 8, async ({ w, p }) => {
  const H = 3000; const ctx = await browser.newContext({ viewport: { width: w, height: H }, isMobile: true, hasTouch: true, deviceScaleFactor: 2, reducedMotion: "reduce" }); const page = await ctx.newPage(); await page.goto(server.url + p, { waitUntil: "load" }); await settle(page);
  await page.addStyleTag({ content: ".wiki-header, header, .wiki-mobile-hamburger, footer { visibility: hidden !important } .ink-off .katex-display > .katex, .ink-off .wiki-math-scroll { overflow: visible !important }" });
  const height = await page.evaluate(() => document.documentElement.scrollHeight);
  const boxes = await page.evaluate(() => [...document.querySelectorAll(".katex-display > .katex, .wiki-math-scroll")].map((s) => { const r = s.getBoundingClientRect(); return { x: r.left, y: r.top + scrollY, r: r.right, b: r.bottom + scrollY, long: s.scrollWidth > s.clientWidth + 1, tex: (s.closest(".katex").querySelector("annotation")?.textContent ?? "").replace(/\s+/g, " ").slice(0, 80) }; })); total += boxes.length;
  for (let y = 0; y < height; y += H) { const here = boxes.filter((k) => k.b > y && k.y < y + H); if (!here.length) continue;
    for (const end of here.some((k) => k.long) ? [0, 1] : [0]) {
      const top = await page.evaluate(({ y, end }) => { window.scrollTo(0, y); document.documentElement.classList.remove("ink-off"); document.querySelectorAll(".katex-html, .katex-base").forEach((e) => { e.style.transform = ""; }); document.querySelectorAll(".katex-display > .katex, .wiki-math-scroll").forEach((s) => { s.scrollLeft = end ? 1e6 : 0; }); return scrollY; }, { y, end }); await page.waitForTimeout(60);
      const a = PNG.sync.read(await page.screenshot()); await page.evaluate((end) => { const all = [...document.querySelectorAll(".katex-display > .katex, .wiki-math-scroll")], at = all.map((s) => s.scrollLeft); document.documentElement.classList.add("ink-off"); if (end) all.forEach((s, i) => { if (at[i]) s.firstElementChild.matches(".katex-base") ? (s.firstElementChild.style.transform = `translateX(${-at[i]}px)`) : (s.querySelector(".katex-html").style.transform = `translateX(${-at[i]}px)`); }); }, end); await page.waitForTimeout(60);
      const b = PNG.sync.read(await page.screenshot()); shots += 2;
      for (const k of here) { let n = 0, x0 = 1e9, x1 = -1, y0 = 1e9, y1 = -1; const L = Math.max(0, Math.round((k.x + (end || !k.long ? 0 : 0)) * 2)), R = Math.min(a.width, Math.round(k.r * 2)), t = Math.max(0, Math.round((k.y - top - 12) * 2)), m = Math.min(a.height, Math.round((k.b - top + 12) * 2));
        for (let j = t; j < m; j++) for (let i = L; i < R; i++) { const q = (j * a.width + i) * 4; const d = Math.abs(a.data[q] - b.data[q]) + Math.abs(a.data[q + 1] - b.data[q + 1]) + Math.abs(a.data[q + 2] - b.data[q + 2]); if (d > 60) { n++; x0 = Math.min(x0, i); x1 = Math.max(x1, i); y0 = Math.min(y0, j); y1 = Math.max(y1, j); } }
        if (n) bad.push({ w, p, end, long: k.long, n, dx: [(x0 / 2 - k.x).toFixed(1), (k.r - x1 / 2).toFixed(1)], dy: [(y0 / 2 + top - k.y).toFixed(1), (k.b - top - y1 / 2).toFixed(1)], tex: k.tex }); } } }
  await ctx.close(); });
await browser.close(); server.close(); console.log(engine, widthArg, "滑动块", total, "截了", shots, "张，切掉笔画的", bad.length, "用时", Math.round((Date.now() - t0) / 1000), "秒"); for (const x of bad.slice(0, 14)) console.log("  ", JSON.stringify(x));
