// 每个公式滑动块：真放不下的有几个、两头够不够得到；放得下的有没有冒出多余的滑动
import fs from "node:fs"; import path from "node:path"; import * as pw from "playwright"; import { serve, pages, settle, pool } from "./lib.mjs";
const [site, engine, widthArg, out] = process.argv.slice(2); const server = await serve(site); const browser = await pw[engine].launch();
const list = pages(site).filter((p) => fs.readFileSync(path.join(site, p.endsWith("/") ? p + "index.html" : p), "utf8").includes('class="katex-base"'));
const jobs = widthArg.split(",").map(Number).flatMap((w) => list.map((p) => ({ w, p })));
const rows = await pool(jobs, 8, async ({ w, p }) => {
  const ctx = await browser.newContext({ viewport: { width: w, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2, reducedMotion: "reduce" }); const page = await ctx.newPage();
  await page.goto(server.url + p, { waitUntil: "load" }); await settle(page);
  const r = await page.evaluate(() => {
    const res = { total: 0, long: [], spurious: [], vertical: [], baseline: 0 };
    const extent = (el) => { const walk = document.createTreeWalker(el.querySelector(".katex-html") ?? el, NodeFilter.SHOW_TEXT); let l = Infinity, r = -Infinity; const range = document.createRange(); while (walk.nextNode()) { range.selectNodeContents(walk.currentNode); for (const b of range.getClientRects()) if (b.width > 0.5) { l = Math.min(l, b.left); r = Math.max(r, b.right); } } return [l, r]; };
    for (const s of document.querySelectorAll(".katex-display > .katex, .wiki-math-scroll")) {
      res.total++; const over = s.scrollWidth - s.clientWidth; const tex = (s.closest(".katex").querySelector("annotation")?.textContent ?? "").replace(/\s+/g, " ").slice(0, 90); const kind = s.matches(".wiki-math-scroll") ? "行内" : "独行";
      if (s.scrollHeight - s.clientHeight > 0) res.vertical.push([kind, s.scrollHeight - s.clientHeight, tex]);
      if (over <= 0) continue; if (over <= 4) { res.spurious.push([kind, over, tex]); continue; }
      s.scrollLeft = 0; const box = s.getBoundingClientRect(); const [l] = extent(s); s.scrollLeft = 1e6; const [, r] = extent(s); const at = s.scrollLeft; s.scrollLeft = 0;
      res.long.push({ kind, over, at, left: Math.round((l - box.left) * 10) / 10, right: Math.round((box.right - r) * 10) / 10, h: Math.round(box.height), tag: !!s.querySelector(".katex-tag"), tex });
    }
    return res; });
  await ctx.close(); return { w, p, ...r }; });
await browser.close(); server.close(); if (out) fs.writeFileSync(out, JSON.stringify(rows));
for (const w of widthArg.split(",").map(Number)) { const r = rows.filter((x) => x.w === w), long = r.flatMap((x) => x.long); console.log(engine, w, "有公式的页", r.length, "滑动块", r.reduce((a, x) => a + x.total, 0), "真放不下", long.length, "（行内", long.filter((x) => x.kind === "行内").length, "带编号", long.filter((x) => x.tag).length + "）", "左头露不全", long.filter((x) => x.left < -0.5).length, "右头滑不到", long.filter((x) => x.right < -0.5 || Math.abs(x.at - x.over) > 1).length, "多余的滑动", r.reduce((a, x) => a + x.spurious.length, 0), "上下超出", r.reduce((a, x) => a + x.vertical.length, 0)); }
const ex = rows.flatMap((x) => x.spurious.map((s) => [x.w, x.p, ...s])).slice(0, 12); if (ex.length) console.log("多余的滑动", ex);
const ve = {}; for (const x of rows) for (const v of x.vertical) (ve[v[0] + " " + v[1] + "px"] ??= []).push([x.w, x.p, v[2]]); for (const [k, v] of Object.entries(ve)) console.log("上下超出", k, v.length, "例", v[0]);
const bad = rows.flatMap((x) => x.long.filter((l) => l.left < -0.5 || l.right < -0.5).map((l) => [x.w, x.p, l])); if (bad.length) console.log("够不到", JSON.stringify(bad.slice(0, 6)));
