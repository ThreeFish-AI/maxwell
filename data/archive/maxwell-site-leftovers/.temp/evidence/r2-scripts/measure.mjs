// 用法：node measure.mjs <site> <out.json> <chromium|webkit> <宽,宽,…> [desktop]
import fs from "node:fs"; import * as pw from "playwright"; import { serve, pages, settle, pool } from "./lib.mjs";
const [site, out, engine, widthArg, mode] = process.argv.slice(2); const widths = widthArg.split(",").map(Number);
const server = await serve(site); const list = pages(site); const browser = await pw[engine].launch();
const jobs = widths.flatMap((w) => list.map((p) => ({ w, p }))); const t0 = Date.now();
const rows = await pool(jobs, 8, async ({ w, p }) => {
  const ctx = await browser.newContext({ viewport: { width: w, height: w < 700 ? 844 : 900 }, ...(mode === "desktop" ? {} : { isMobile: true, hasTouch: true, deviceScaleFactor: 2 }), reducedMotion: "reduce" });
  const page = await ctx.newPage(); const errors = []; page.on("pageerror", (e) => errors.push(e.message.slice(0, 200))); page.on("console", (m) => { if (m.type() === "error") errors.push(m.text().slice(0, 200)); });
  try {
    await page.goto(server.url + p, { waitUntil: "load", timeout: 60000 }); const settled = await settle(page);
    const r = await page.evaluate((w) => {
      const root = document.documentElement, clips = (e) => { for (let x = e.parentElement; x && x !== document.body && x !== root; x = x.parentElement) if (getComputedStyle(x).overflowX !== "visible") return true; return false; };
      const kind = (e) => e.closest(".katex-display") ? "独行公式" : e.closest(".katex") ? "行内公式" : e.closest("table") ? "表格" : e.closest("pre") ? "代码块" : e.closest("a") ? "链接" : e.closest("code") ? "行内代码" : e.closest(".wiki-mermaid-diagram") ? "mermaid" : e.tagName.toLowerCase() + "." + String(e.className?.baseVal ?? e.className).split(" ")[0];
      const res = { sw: root.scrollWidth, cw: root.clientWidth, iw: innerWidth, sticking: {} };
      if (res.sw > w) for (const e of document.body.querySelectorAll("*")) {
        const b = e.getBoundingClientRect(); if (b.right + scrollX <= w + 0.5 || !b.width || clips(e)) continue;
        const k = kind(e); const s = res.sticking[k] ??= { n: new Set(), max: 0, text: "" };
        s.n.add(e.closest(".katex-display, .katex, table, pre, a, code") ?? e); if (b.right + scrollX > s.max) { s.max = Math.round((b.right + scrollX) * 10) / 10; s.text = (e.closest(".katex")?.querySelector("annotation")?.textContent ?? e.textContent ?? "").trim().slice(0, 160); }
      }
      for (const s of Object.values(res.sticking)) s.n = s.n.size;
      return res;
    }, w);
    return { w, p, ...r, settled, errors };
  } catch (e) { return { w, p, fail: String(e).slice(0, 300) }; } finally { await ctx.close(); }
});
await browser.close(); server.close(); fs.writeFileSync(out, JSON.stringify(rows));
const bad = rows.filter((r) => r.fail || !r.settled?.mermaid || !r.settled?.images); console.log(engine, "量了", rows.length, "次，用时", Math.round((Date.now() - t0) / 1000), "秒；没量成或没等到图", bad.length, bad.slice(0, 5).map((r) => [r.p, r.fail ?? r.settled]));
for (const w of widths) { const r = rows.filter((x) => x.w === w && !x.fail), o = r.filter((x) => x.sw > w).sort((a, b) => b.sw - a.sw); console.log(`宽 ${w}：${r.length} 页，超出 ${o.length} 页，最宽 ${Math.max(...r.map((x) => x.sw))}${o[0] ? " " + o[0].p : ""}`); }
const errs = {}; for (const r of rows) for (const e of r.errors ?? []) errs[e] = (errs[e] ?? 0) + 1; console.log("控制台报错", errs);
