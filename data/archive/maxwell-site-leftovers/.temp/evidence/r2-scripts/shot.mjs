// 用法：node shot.mjs <site> <engine> <宽> <路径> <选择器> <第几个> <输出.png> [light|dark] [滑到右边:1] [整屏:full]
import * as pw from "playwright"; import { serve, settle } from "./lib.mjs";
const [site, engine, w, p, sel, nth, out, scheme = "light", right = "0", full] = process.argv.slice(2);
const s = await serve(site); const b = await pw[engine].launch(); const ctx = await b.newContext({ viewport: { width: +w, height: +w < 700 ? 844 : 900 }, isMobile: +w < 700, hasTouch: +w < 700, deviceScaleFactor: 2, colorScheme: scheme, reducedMotion: "reduce" });
const page = await ctx.newPage(); await page.goto(s.url + p, { waitUntil: "load" }); await settle(page);
const el = page.locator(sel).nth(+nth); await el.evaluate((e, r) => { e.scrollIntoView({ block: "center", behavior: "instant" }); for (const x of [e, ...e.querySelectorAll("*")]) if (r === "1" && x.scrollWidth > x.clientWidth + 1 && getComputedStyle(x).overflowX === "auto") x.scrollLeft = 1e5; }, right);
await page.waitForTimeout(300); const box = await el.boundingBox();
if (full === "full") await page.screenshot({ path: out }); else await page.screenshot({ path: out, clip: { x: 0, y: Math.max(0, box.y - 60), width: +w, height: Math.min(700, box.height + 120) } });
console.log(out, JSON.stringify(box)); await b.close(); s.close();
