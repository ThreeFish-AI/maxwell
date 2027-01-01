// 让这一集不打灯快跑一遍，报出每一帧的指纹，写进一份 json。render_reuse.py 调它，不单独用。
// 用法：node frame_prints.mjs <集的 video 目录> <打包目录> <出文件.json> <分几份> <props 的 json>
import {createRequire} from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const [video, serveUrl, out, n, props] = process.argv.slice(2);
// pnpm 不把间接依赖摊平，渲染器要从 @remotion/cli 那里找
const cli = createRequire(fs.realpathSync(path.join(video, 'node_modules/@remotion/cli/package.json')));
const {renderFrames, selectComposition} = cli('@remotion/renderer');
process.chdir(video); // 浏览器装在 node_modules/.remotion，不换目录会在跑命令的地方再下一份，四百多兆

const parts = Number(n);
const common = {serveUrl, inputProps: {...JSON.parse(props), prints: parts}, chromiumOptions: {gl: 'angle'}, timeoutInMilliseconds: 600000, logLevel: 'error'};
const composition = await selectComposition({...common, id: 'Main'});
const [rows, strange, near, far, firm] = [[], [], [], [], []];
let head = null;
await renderFrames({
  ...common,
  composition,
  frameRange: [0, parts - 1],
  imageFormat: 'none',
  outputDir: null,
  concurrency: parts,
  muted: true,
  onStart: () => {},
  onFrameUpdate: () => {},
  onBrowserLog: ({text}) => {
    if (!text.startsWith('PRINT ')) {
      return;
    }
    const x = JSON.parse(text.slice(6));
    if (x.rows) {
      x.rows.forEach((r, i) => (rows[x.from + i] = r));
      x.solo.forEach((r, i) => (near[x.from + i] = r));
      x.firm && firm.push(x.from);
    } else if (x.step) {
      x.solo.forEach((r, i) => (far[x.turn + i * x.step] = r));
    } else if (x.strange) {
      strange.push(x.strange);
    } else {
      head = x;
    }
  },
});
const {width, height, fps} = composition;
// 差得这么一点看不出来：绳子的形状动得不到万分之一时不重算，两趟走下来会差出这么多
const loose = near.flatMap((x, f) => (Math.abs(x - far[f]) < 0.02 ? [] : [f]));
fs.writeFileSync(out, JSON.stringify({...head, size: [width, height, fps], rows, strange: [...new Set(strange)], firm, loose}));
