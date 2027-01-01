"""验收脚本单写的活，跟 worker 自己写测试的活，第一次评审打回的比例差多少。只读 data/loops/。"""
import json, pathlib, statistics as st, datetime as dt
G = {'单写': [], '自己写': []}
for c in sorted(pathlib.Path('data/loops').glob('*/contract.json')):
    k = json.loads(c.read_text()); L = c.with_name('ledger.jsonl')
    if not L.exists(): continue
    rows = [json.loads(l) for l in L.read_text().splitlines() if l.strip()]
    rv = [r for r in rows if r.get('kind') == 'review' and r.get('findings') is not None]
    if not rv: continue
    must = sum(f.get('level') == '必改' for f in rv[0]['findings'])
    solo = 'data/checks/' in json.dumps(k.get('check'), ensure_ascii=False)
    G['单写' if solo else '自己写'].append((k.get('created', '')[5:16], c.parent.name, must))
for g, v in G.items():
    v.sort(); print(g, len(v), '件，首次评审有必改的', sum(m > 0 for *_, m in v), '件，必改合计', sum(m for *_, m in v), '条')
    for x in v: print('  ', *x)
