// 复核根因：给 style.textWrap 赋空串，会不会把前一句设的 white-space: nowrap 抹掉。
const path = require('path');
const V = '/Users/cm.huang/orca/workspaces/maxwell/s01-viral/data/videos/source/episodes/claude-code-viral/s01-agent-loop/video';
const {openBrowser} = require(path.join(V, 'node_modules/.pnpm/node_modules/@remotion/renderer'));
(async () => {
  const browser = await openBrowser('chrome');
  const page = await browser.newPage({context: null});
  await page.setContent('<div id="a" style="white-space: nowrap">x</div><div id="b">y</div>');
  const r = await page.evaluate(() => {
    const a = document.getElementById('a');
    const out = {};
    out.t0 = getComputedStyle(a).whiteSpace;
    a.style.textWrap = '';
    out.t1_after_empty = getComputedStyle(a).whiteSpace;
    out.t1_ws_attr = a.getAttribute('style');
    a.style.whiteSpace = 'nowrap';
    a.style.textWrap = 'balance';
    out.t2_after_balance = getComputedStyle(a).whiteSpace;
    return out;
  });
  console.log(JSON.stringify(r), await browser.version());
  await browser.close({silent: true});
})().catch((e) => { console.error('ERR', e.message); process.exit(1); });
