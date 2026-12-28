import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [htmlPath, repoRoot, mainHtmlPath] = process.argv.slice(2);
const mod = path.join(os.homedir(), '.agents/skills/archify/renderers/shared/repository-evidence.mjs');
const { verifyRepositoryEvidence } = await import(pathToFileURL(mod));

const open = Buffer.from('<script id="archify-source-evidence-data" type="application/json">');
const html = fs.readFileSync(htmlPath);
const start = html.indexOf(open) + open.length;
const end = html.indexOf('</script>', start);
const old = JSON.parse(html.subarray(start, end).toString('utf8'));

// 引用清单以 origin/main 上的原图为准（16 条）；只有下面四处行号与原图不同
const base = JSON.parse(fs.readFileSync(mainHtmlPath, 'utf8').split(open.toString())[1].split('</script>')[0]);
const moved = { 'tts.py|1398': [1415, 1420], 'tts.py|12': [11, 16], 'tts_server.py|476': [499], 'tts_server.py|115': [117] };
const components = Object.entries(base.nodes).map(([id, refs]) => ({
  id,
  sources: refs.map((r) => {
    const name = path.basename(r.path);
    const [line, endLine] = moved[`${name}|${r.line}`] ?? [r.line, r.endLine];
    return { path: `pipeline/scripts/${name}`, line, ...(endLine ? { end_line: endLine } : {}), label: r.label };
  }),
}));
const evidence = verifyRepositoryEvidence('architecture', {
  meta: { repository: { url: 'https://github.com/ThreeFish-AI/vibe-video', revision: 'f4189503eda4fa79e87ed04dcf5e81f089d48e83' } },
  components,
}, repoRoot);
const json = JSON.stringify(evidence).replaceAll('<', '\\u003c').replaceAll('>', '\\u003e').replaceAll('&', '\\u0026');
fs.writeFileSync(htmlPath, Buffer.concat([html.subarray(0, start), Buffer.from(json), html.subarray(end)]));
console.log('verified=%s referenceCount=%d keys=%s', evidence.verified, evidence.referenceCount, Object.keys(evidence).join(','));

