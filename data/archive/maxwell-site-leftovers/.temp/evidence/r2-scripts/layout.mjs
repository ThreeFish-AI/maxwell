// 两份成品逐页逐个元素比位置和大小（套的那层 .wiki-math-scroll 不算）。用法：node layout.mjs <旧> <新> <engine> <宽,宽>
import * as pw from "playwright"; import { serve, pages, settle, pool } from "./lib.mjs";
const [a, b, engine, widthArg] = process.argv.slice(2); const A = await serve(a), B = await serve(b); const browser = await pw[engine].launch();
const jobs = widthArg.split(",").map(Number).flatMap((w) => pages(a).map((p) => ({ w, p }))); const t0 = Date.now();
const grab = async (url, w) => { const phone = w < 700; const ctx = await browser.newContext({ viewport: { width: w, height: phone ? 844 : 900 }, isMobile: phone, hasTouch: phone, reducedMotion: "reduce" }); const page = await ctx.newPage(); await page.goto(url, { waitUntil: "load" }); await settle(page);
  const r = await page.evaluate(async () => { document.querySelectorAll('aside').forEach((x) => { x.style.scrollBehavior = 'auto'; x.scrollTop = 0; }); window.scrollTo(0, 0); await new Promise((q) => setTimeout(q, 150)); document.querySelectorAll('aside').forEach((x) => { x.scrollTop = 0; }); const out = []; for (const e of document.body.querySelectorAll("*")) { if (e.closest("script, style, template, .wiki-mermaid-diagram svg, canvas") || e.matches(".wiki-math-scroll")) continue; const r = e.getBoundingClientRect(); const c = String(e.className?.baseVal ?? e.className); out.push([e.tagName + "." + c.split(" ").slice(0, 2).join("."), Math.round((r.left + scrollX) * 8) / 8, Math.round((r.top + scrollY) * 8) / 8, Math.round(r.width * 8) / 8, Math.round(r.height * 8) / 8, e.closest(".katex-display") ? "独行公式" : e.closest(".katex") ? "行内公式" : "", (e.textContent ?? "").trim().slice(0, 40)]); } return out; });
  await ctx.close(); return r; };
const rows = await pool(jobs, 4, async ({ w, p }) => { const [x, y] = await Promise.all([grab(A.url + p, w), grab(B.url + p, w)]);
  if (x.length !== y.length) return { w, p, n: x.length, note: `元素个数 ${x.length} → ${y.length}` };
  const diff = []; x.forEach((r, i) => { if (r[0] !== y[i][0] || [1, 2, 3, 4].some((k) => Math.abs(r[k] - y[i][k]) > 0.2)) diff.push([r, y[i]]); }); return { w, p, n: x.length, diff }; });
await browser.close(); A.close(); B.close();
for (const w of widthArg.split(",").map(Number)) { const r = rows.filter((x) => x.w === w), d = r.filter((x) => x.note || x.diff.length);
  console.log(`${engine} 宽 ${w}：${r.length} 页 ${r.reduce((s, x) => s + x.n, 0)} 个元素，有不同的 ${d.length} 页`);
  for (const x of d) { console.log("  ", x.p, x.note ?? `${x.diff.length} 个，不在公式里的 ${x.diff.filter((q) => !q[0][5]).length} 个，页高差 ${(x.diff.find((q) => q[0][0].startsWith("DIV") )?.[1][4] ?? 0) - (x.diff.find((q) => q[0][0].startsWith("DIV"))?.[0][4] ?? 0)}`); if (process.argv[6]) for (const q of (x.diff ?? []).slice(0, +process.argv[6])) console.log("      ", JSON.stringify(q)); } }
console.log("用时", Math.round((Date.now() - t0) / 1000), "秒");
