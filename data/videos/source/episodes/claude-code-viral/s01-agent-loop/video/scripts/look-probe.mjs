// 体检第一步：不打灯快跑一遍，记下每块字多大、在哪、停稳没有，图标在哪、拉没拉歪，每样东西怎么走。判断在 series-assets/<系列>/frames.py。
// 用法：node scripts/look-probe.mjs <zh|en> <出文件.jsonl> [每几帧看一次，默认 15] [现成的打包目录]
import {createRequire} from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const video = path.resolve(import.meta.dirname, '..');
// pnpm 不把间接依赖摊平，这两个包要从 @remotion/cli 那里找
const cli = createRequire(fs.realpathSync(path.join(video, 'node_modules/@remotion/cli/package.json')));
const {renderFrames, selectComposition} = cli('@remotion/renderer');
const {bundle} = cli('@remotion/bundler');

const [lang, out, every = '15', ready] = process.argv.slice(2);
if (!['zh', 'en'].includes(lang) || !out) {
  console.error('用法：node scripts/look-probe.mjs <zh|en> <出文件.jsonl> [每几帧看一次] [现成的打包目录]');
  process.exit(2);
}
const [to, from] = [out, ready].map((x) => x && path.resolve(x));
process.chdir(video); // 浏览器装在 node_modules/.remotion，不换目录会在跑命令的地方再下一份，四百多兆
const serveUrl = from ?? (await bundle({entryPoint: path.join(video, 'src/index.ts')}));
const common = {serveUrl, inputProps: {lang, report: Number(every)}, chromiumOptions: {gl: 'angle'}, timeoutInMilliseconds: 120000, logLevel: 'error'};
const composition = await selectComposition({...common, id: 'Main'});
const rows = new Map();
await renderFrames({
  ...common,
  composition,
  everyNthFrame: Number(every),
  imageFormat: 'none',
  outputDir: null,
  concurrency: 3,
  onStart: () => {},
  onFrameUpdate: () => {},
  onBrowserLog: ({text}) => {
    if (text.startsWith('LOOK ')) {
      const row = JSON.parse(text.slice(5));
      rows.set(row.f, row);
    }
  },
});
const want = Math.ceil(composition.durationInFrames / Number(every));
if (rows.size < want) {
  console.error(`只收到 ${rows.size} 帧，该有 ${want} 帧`);
  process.exit(1);
}
fs.writeFileSync(to, [...rows.values()].sort((a, b) => a.f - b.f).map((r) => JSON.stringify(r)).join('\n') + '\n');
console.log(`${lang} ${rows.size} 帧 → ${out}`);
