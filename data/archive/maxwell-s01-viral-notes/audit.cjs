// 临时审计（不入库）：node audit.cjs <zh|en>  按 .temp/audit-frames.json 逐帧 renderStill，收 AuditProbe 打出的 JSON，另存静帧到 .temp/audit/。
// bundle 由 remotion bundle 预先出到 .temp/bundle。
const path = require('path');
const fs = require('fs');
const W = '/Users/cm.huang/orca/workspaces/maxwell/s01-viral';
const V = W + '/data/videos/source/episodes/claude-code-viral/s01-agent-loop/video';
const {renderStill, selectComposition, openBrowser} = require(path.join(V, 'node_modules/.pnpm/node_modules/@remotion/renderer'));
const lang = process.argv[2];
const only = process.argv[3] ? new Set(process.argv[3].split(',').map(Number)) : null;
const serveUrl = W + '/.temp/bundle';
const outDir = W + '/.temp/audit';
const tag = process.argv[4] || 'audit';
const plan = JSON.parse(fs.readFileSync(W + '/.temp/audit-frames.json', 'utf8'))[lang];
(async () => {
  fs.mkdirSync(outDir, {recursive: true});
  const browser = await openBrowser('chrome');
  const inputProps = {lang};
  const composition = await selectComposition({serveUrl, id: 'Main', inputProps, puppeteerInstance: browser});
  const result = {};
  const label = (f) => plan.frames[f] || ((plan.rows.find((r) => f >= r.start && f < r.start + r.win) || {}).id || '?');
  const frames = (only ? [...only] : Object.keys(plan.frames).map(Number)).sort((a, b) => a - b);
  const t0 = Date.now();
  for (const f of frames) {
    let got = null;
    await renderStill({
      composition, serveUrl, frame: f, output: path.join(outDir, `${lang}-${f}.png`), inputProps, puppeteerInstance: browser,
      onBrowserLog: (l) => {
        const s = typeof l.text === 'string' ? l.text : JSON.stringify(l.text);
        if (s.startsWith('DBG AUDIT ')) got = s.slice(10, 400000);
      },
    });
    let parsed;
    try { parsed = got ? JSON.parse(got) : null; } catch (e) { parsed = {error: '解析不了：' + String(got).slice(0, 200)}; }
    result[f] = {sentence: label(Number(f)), ...(parsed || {error: '没有收到审计日志'})};
  }
  await browser.close({silent: true});
  fs.writeFileSync(W + `/.temp/${tag}-${lang}.json`, JSON.stringify(result));
  const missing = Object.entries(result).filter(([, r]) => r.error).map(([f, r]) => `${f}:${r.error}`);
  const n = Object.values(result).reduce((a, r) => a + (r.issues ? r.issues.length : 0), 0);
  console.log(`${lang}: ${frames.length} 帧，${Date.now() - t0} ms，问题 ${n} 条，没量到的 ${missing.length} 帧 ${missing.slice(0, 5).join(' | ')}`);
})().catch((e) => { console.error('ERR', e.message); process.exit(1); });
