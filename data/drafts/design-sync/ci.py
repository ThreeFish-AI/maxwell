"""PR 检查要等多久，其中排队和执行各多少。在仓库根跑：python3 data/drafts/design-sync/ci.py [截止时间]。
取最近 100 次运行里、截止时间之前成功的 PR 检查，用 gh 读每个作业的开始和结束时间。"""
import collections, datetime as dt, json, statistics as st, subprocess, sys

T = lambda s: dt.datetime.fromisoformat(s.replace('Z', '+00:00'))


def gh(*a):
    for left in (2, 1, 0):  # gh 偶尔一次连不上
        r = subprocess.run(['gh', *a, '-R', 'ThreeFish-AI/maxwell'], capture_output=True, text=True)
        if not r.returncode: return json.loads(r.stdout)
        if not left: sys.exit(r.stderr.strip())

end = T(sys.argv[1] if len(sys.argv) > 1 else '2027-01-02T03:00:00Z')
runs = [r for r in gh('run', 'list', '--limit', '100', '--json', 'databaseId,conclusion,createdAt,updatedAt,event')
        if r['event'] == 'pull_request' and r['conclusion'] == 'success' and T(r['createdAt']) < end]
total, wait, ran = [], collections.defaultdict(list), collections.defaultdict(list)
for r in runs:
    total.append((T(r['updatedAt']) - T(r['createdAt'])).total_seconds() / 60)
    for j in gh('run', 'view', str(r['databaseId']), '--json', 'jobs')['jobs']:
        if j['conclusion'] != 'success': continue
        wait[j['name']].append((T(j['startedAt']) - T(r['createdAt'])).total_seconds() / 60)
        ran[j['name']].append((T(j['completedAt']) - T(j['startedAt'])).total_seconds() / 60)
print(f'成功的 PR 检查 {len(total)} 次，中位 {st.median(total):.1f} 分钟，超过 10 分钟 {sum(x > 10 for x in total)} 次')
for n in sorted(ran, key=lambda n: -st.median(ran[n])):
    print(f'  {n}：开始前中位 {st.median(wait[n]):.1f} 分钟，执行中位 {st.median(ran[n]):.1f} 分钟（{len(ran[n])} 次）')
