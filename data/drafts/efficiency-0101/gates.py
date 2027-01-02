"""最近 10 件活里，每道关各拦下什么。读 data/loops/<任务>/ledger.jsonl，只读。"""
import json, collections, statistics as st, pathlib
T = ['site-leftovers','arsenal','work-report','viral-style-2','render-reuse','render-speed','s01-own-voice','render-tail','s01-own-voice-en','viral-kit']
L = pathlib.Path('data/loops'); tot = collections.Counter(); must = []
for t in T:
    for l in (L/t/'ledger.jsonl').read_text().splitlines():
        r = json.loads(l); k = r.get('kind')
        if k == 'judge':
            tot[r['result']] += 1
            if r['result'] != '通过': print('判没过', t, '第', r['round'], '轮', '退出码', r.get('exit'), r.get('why'))
        if k == 'review':
            for i, f in enumerate(r.get('findings') or [], 1):
                if f.get('level') == '必改': must.append((t, r['round'], i, f['what']))
print('判的轮数', dict(tot)); print('必改', len(must), '条，分在', len({m[0] for m in must}), '件里')
for m in must: print(' ', *m[:3], m[3][:110])
print('留存检查跑过的', sorted(str(p.relative_to(L)) for t in T for p in (L/t).glob('held*') if p.suffix in ('.out', '.txt')))
