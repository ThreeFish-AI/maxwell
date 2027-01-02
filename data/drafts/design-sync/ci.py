"""PR 检查要等多久，其中排队和执行各多少。在仓库根跑：python3 data/drafts/design-sync/ci.py
默认读同目录的快照 ci-runs.json，重跑多少次都是同一组数。
--fetch 用 gh 重取快照：截止 2027-01-02T03:00:00Z 建的、成功的、只跑过一次的全部 PR 检查。
重跑过的不算：它的结束时间是重跑那次的，中间等人的时间会算进时长。"""
import collections, datetime as dt, json, pathlib, statistics as st, subprocess, sys

T = lambda s: dt.datetime.fromisoformat(s.replace('Z', '+00:00'))


def gh(*a):
    for left in (2, 1, 0):  # gh 偶尔一次连不上
        r = subprocess.run(['gh', *a, '-R', 'ThreeFish-AI/maxwell'], capture_output=True, text=True)
        if not r.returncode: return json.loads(r.stdout)
        if not left: sys.exit(r.stderr.strip())

SNAP = pathlib.Path(__file__).with_name('ci-runs.json')
if '--fetch' in sys.argv:
    runs = [r for r in gh('run', 'list', '--limit', '1000', '--created', '<=2027-01-02T03:00:00Z', '--json', 'databaseId,conclusion,createdAt,updatedAt,event,attempt')
            if r['event'] == 'pull_request' and r['conclusion'] == 'success' and r['attempt'] == 1]
    for r in runs:
        r['jobs'] = [{k: j[k] for k in ('name', 'conclusion', 'startedAt', 'completedAt')} for j in gh('run', 'view', str(r['databaseId']), '--json', 'jobs')['jobs']]
    SNAP.write_text('[\n' + ',\n'.join(json.dumps(r, ensure_ascii=False) for r in sorted(runs, key=lambda r: r['createdAt'])) + '\n]\n')
runs = json.loads(SNAP.read_text())
total, wait, ran = [], collections.defaultdict(list), collections.defaultdict(list)
for r in runs:
    total.append((T(r['updatedAt']) - T(r['createdAt'])).total_seconds() / 60)
    for j in r['jobs']:
        if j['conclusion'] != 'success': continue
        wait[j['name']].append((T(j['startedAt']) - T(r['createdAt'])).total_seconds() / 60)
        ran[j['name']].append((T(j['completedAt']) - T(j['startedAt'])).total_seconds() / 60)
print(f'成功的 PR 检查 {len(total)} 次，中位 {st.median(total):.1f} 分钟，超过 10 分钟 {sum(x > 10 for x in total)} 次')
for n in sorted(ran, key=lambda n: -st.median(ran[n])):
    print(f'  {n}：开始前中位 {st.median(wait[n]):.1f} 分钟，执行中位 {st.median(ran[n]):.1f} 分钟（{len(ran[n])} 次）')
