// node r5-contrast.cjs <bundle> <zh|en> <输出json> [帧,帧…]   临时：逐帧收 ContrastProbe 的日志
const path = require('path'); const fs = require('fs');
const W = '/Users/cm.huang/orca/workspaces/maxwell/s01-viral';
const V = W + '/data/videos/source/episodes/claude-code-viral/s01-agent-loop/video';
const {renderStill, selectComposition, openBrowser} = require(path.join(V, 'node_modules/.pnpm/node_modules/@remotion/renderer'));
const [, , serveUrl, lang, out, only] = process.argv;
(async () => {
  const plan = only ? only.split(',').map(Number) : Object.keys(JSON.parse(fs.readFileSync(W + '/.temp/audit-frames.json', 'utf8'))[lang].frames).map(Number).sort((a, b) => a - b);
  const browser = await openBrowser('chrome'); const inputProps = {lang};
  const composition = await selectComposition({serveUrl, id: 'Main', inputProps, puppeteerInstance: browser});
  const res = []; const q = [...plan]; const t0 = Date.now();
  const work = async () => { while (q.length) { const f = q.shift(); let got = null;
    await renderStill({composition, serveUrl, frame: f, output: null, inputProps, logLevel: 'error', puppeteerInstance: browser, onBrowserLog: (l) => { const s = String(l.text); if (s.startsWith('DBG CONTRAST ')) { try { const j = JSON.parse(s.slice(13)); if (j.frame === f) got = j; } catch (e) {} } }});
    res.push(got || {frame: f, error: '没收到'}); } };
  await Promise.all([work(), work(), work()]);
  await browser.close({silent: true}); res.sort((a, b) => a.frame - b.frame); fs.writeFileSync(out, JSON.stringify(res));
  console.log(lang, res.length, '帧', Date.now() - t0, 'ms，没量到', res.filter((r) => r.error).length);
})().catch((e) => { console.error('ERR', e.message); process.exit(1); });
