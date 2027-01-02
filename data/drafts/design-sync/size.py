"""改动规模和首次评审必改数；两个文件以内的已合 PR 里改了多少行。在仓库根跑：python3 data/drafts/design-sync/size.py。
第二段用 gh 读 ThreeFish-AI/maxwell 已合的 PR。"""
import json, pathlib, subprocess

pairs = []
for f in sorted(pathlib.Path('data/loops').glob('*/ledger.jsonl')):
    for r in (json.loads(x) for x in f.read_text().splitlines() if x.strip()):
        if r.get('kind') == 'review' and r.get('result') == '已评' and r.get('findings') is not None:
            p = f.parent / f"round-{r['round']:02d}" / 'diff.patch'
            if p.exists():
                n = sum(x[:1] in '+-' and x[:3] not in ('+++', '---') for x in p.read_text(errors='replace').splitlines())
                pairs.append((n, sum(x['level'] == '必改' for x in r['findings']), f.parent.name))
            break
for lo, hi, name in ((0, 100, '100 行以内'), (100, 1000, '101 到 1000 行'), (1000, 10**9, '1000 行以上')):
    g = [m for n, m, _ in pairs if lo < n <= hi]
    print(f'{name}：首次评审 {len(g)} 次，有必改 {sum(m > 0 for m in g)} 次，必改 {sum(g)} 条')
got = json.loads(subprocess.run(['gh', 'pr', 'list', '-R', 'ThreeFish-AI/maxwell', '--state', 'merged', '--limit', '1000', '--json', 'number,changedFiles,additions,deletions'], capture_output=True, text=True, check=True).stdout)
got = [p for p in got if p['number'] <= 68]
small = [p for p in got if p['changedFiles'] <= 2]
big = [p for p in small if p['additions'] + p['deletions'] > 100]
print(f'已合 PR（到 #68）{len(got)} 个，两个文件以内 {len(small)} 个，其中超过 100 行 {len(big)} 个：', ' '.join(f"#{p['number']}" for p in sorted(big, key=lambda p: p['number'])))
