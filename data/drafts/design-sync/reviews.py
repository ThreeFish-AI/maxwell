"""设计同步这件事引用的本机数字。在仓库根跑：python3 data/drafts/design-sync/reviews.py。只读 data/loops/*/ledger.jsonl，
只数 2027-01-02T11:00:00 以前记的行：账本还在长，不钉时间下次跑就不是这组数。"""
import collections, json, pathlib

books = [f for f in sorted(pathlib.Path('data/loops').glob('*/ledger.jsonl'))
         if json.loads(f.read_text().split('\n', 1)[0]).get('at', '') < '2027-01-02T11:00:00']
first, later, judges = collections.Counter(), collections.Counter(), collections.Counter()
crash = 0
models = collections.Counter()
for f in books:
    rows = [r for r in (json.loads(x) for x in f.read_text().splitlines() if x.strip()) if r.get('at', '') < '2027-01-02T11:00:00']
    nth = 0
    for r in rows:
        k = r.get('kind')
        if k == 'judge': judges[r['result']] += 1
        if k == 'crash': crash += 1
        if k == 'review' and r.get('result') == '已评' and r.get('model'): models[r['model']] += 1
        if k == 'review' and r.get('result') == '已评' and r.get('findings') is not None:
            nth += 1
            c = first if nth == 1 else later
            c['次'] += 1
            c['必改'] += sum(x.get('level') == '必改' for x in r['findings'])
print('账本', len(books), '份')
print('首次评审', first['次'], '次，必改', first['必改'], '条')
print('第 2 次起', later['次'], '次，必改', later['必改'], '条')
print('判定', dict(judges), '；没验成', crash, '次')
print('记了模型的评审', dict(models))
