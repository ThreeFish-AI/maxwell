// 真的用手指划（CDP 触摸手势）：公式自己动、页面不动；划到头还能划回来；竖着划在公式上，页面照样能滚
import * as pw from "playwright"; import { serve, settle } from "./lib.mjs";
const s = await serve(process.argv[2]); const b = await pw.chromium.launch(); const c = await b.newContext({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 }); const page = await c.newPage(); const cdp = await c.newCDPSession(page);
for (const [name, p, sel] of [["独行，最宽那页", "/wiki/harness-engineering/paper/ai-agent-v1-1-pdf/", ".katex-display > .katex"], ["独行，带编号", "/maxwell/research/agent-harness/179-harness-to-harness2/", ".katex-display > .katex:has(.katex-tag)"], ["夹在句子里", "/maxwell/research/agent-infra/240-skill-adapter/", ".wiki-math-scroll"]]) {
  await page.goto(s.url + p, { waitUntil: "load" }); await settle(page);
  const h = await page.evaluateHandle((sel) => [...document.querySelectorAll(sel)].sort((a, b) => (b.scrollWidth - b.clientWidth) - (a.scrollWidth - a.clientWidth))[0], sel); await h.evaluate((e) => e.scrollIntoView({ block: "center", behavior: "instant" })); await page.waitForTimeout(200);
  const st = () => h.evaluate((e) => ({ 公式: Math.round(e.scrollLeft), 最多: e.scrollWidth - e.clientWidth, 页面横: scrollX, 页面竖: Math.round(scrollY) })); const box = await h.boundingBox(); const x = box.x + box.width / 2, y = box.y + box.height / 2; const go = (dx, dy) => cdp.send("Input.synthesizeScrollGesture", { x, y, xDistance: dx, yDistance: dy, gestureSourceType: "touch", speed: 1500, preventFling: true });
  const a0 = await st(); for (let i = 0; i < 5; i++) await go(-300, 0); const a1 = await st(); for (let i = 0; i < 5; i++) await go(300, 0); const a2 = await st(); await go(0, -200); const a3 = await st();
  console.log(name, JSON.stringify({ 开始: a0, 往左划到头: a1, 往右划回来: a2, 竖着划: a3 })); }
await b.close(); s.close();
