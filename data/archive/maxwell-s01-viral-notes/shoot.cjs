// 批量出静帧：node shoot.cjs <zh|en> <全局帧>...（一次开浏览器，逐帧 renderStill）。DBG 开头的浏览器日志会打到stdout。
// 用法见 still.sh。bundle 由 remotion bundle 预先出到 .temp/bundle。
const path = require('path');
const fs = require('fs');
const V = '/Users/cm.huang/orca/workspaces/maxwell/s01-viral/data/videos/source/episodes/claude-code-viral/s01-agent-loop/video';
const {renderStill, selectComposition, openBrowser} = require(path.join(V, 'node_modules/.pnpm/node_modules/@remotion/renderer'));
const [lang, ...frames] = process.argv.slice(2);
const serveUrl = '/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/bundle';
const outDir = '/Users/cm.huang/orca/workspaces/maxwell/s01-viral/.temp/stills';
(async () => {
  fs.mkdirSync(outDir, {recursive: true});
  const browser = await openBrowser('chrome');
  const inputProps = {lang};
  const composition = await selectComposition({serveUrl, id: 'Main', inputProps, puppeteerInstance: browser});
  if (process.env.DBG) console.log('duration', composition.durationInFrames);
  for (const f of frames) {
    const t0 = Date.now();
    await renderStill({
      composition, serveUrl, frame: Number(f), output: path.join(outDir, `${lang}-${f}.png`), inputProps, puppeteerInstance: browser,
      onBrowserLog: (l) => { const s = typeof l.text === 'string' ? l.text : JSON.stringify(l.text); if (s.includes('DBG')) console.log(s.slice(0, 600)); },
    });
    if (process.env.DBG) console.log('frame', f, Date.now() - t0, 'ms');
  }
  await browser.close({silent: true});
})().catch((e) => { console.error('ERR', e.message); process.exit(1); });
