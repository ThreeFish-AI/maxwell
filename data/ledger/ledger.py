#!/usr/bin/env python3
"""源项目能力备案：列出源仓库里的每个单元，核对每个都有人认领，再拼成给主人看的表。

  ledger.py units            重新清点源仓库，写 units.txt
  ledger.py check [part]     查 parts/*.jsonl：字段齐不齐、哪些单元没人认领
  ledger.py render           全过才写 ../reports/<日期>-feature-ledger.md
"""
import ast, collections, datetime as dt, fnmatch, json, pathlib, re, subprocess, sys, os, pwd

HERE = pathlib.Path(__file__).resolve().parent
SRC = pathlib.Path(pwd.getpwuid(os.getuid()).pw_dir) / 'Documents/projects/aurelius/negentropy'
COMMIT = '318a3f4a6'
FORBIDDEN = re.compile(r'(^|/)(\.env(\..*)?|credentials.*|secrets\..*|.*\.(pem|key|p12|pfx))$')
FIELDS = ('area', 'feature', 'what', 'where', 'evidence', 'weight', 'status', 'by', 'loss', 'covers')
STATUS = ('已转', '这次转', '待批', 'Orca 自带', 'Claude Code 自带', '现成技能', '留在原仓', '没跑通过', '没人用', '单人用不上', '只有设计')
AREAS = ('本我', '感知', '内化', '沉思', '行动', '影响', '平台', '界面', '运维')


def git(*a):
    return subprocess.run(['git', '-C', str(SRC), *a], capture_output=True, text=True, check=True).stdout


def units():
    files = [f for f in git('ls-tree', '-r', '--name-only', COMMIT).splitlines() if not FORBIDDEN.search(f)]
    read = lambda f: git('show', f'{COMMIT}:{f}')
    be, out = 'apps/negentropy/src/negentropy/', set()
    for f in files:
        if f.startswith(be) and f.endswith('.py'):
            rel = f[len(be):]
            if '/migrations/' in rel:
                continue
            parts = rel.split('/')
            if len(parts) > 1 and parts[-1] != '__init__.py':
                out.add('mod:' + '/'.join(parts[:-1] if len(parts) > 3 else parts))
            src = read(f)
            if rel.startswith('agents/tools/'):
                for n in ast.parse(src).body:
                    if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and not n.name.startswith('_'):
                        out.add('tool:' + n.name)
            for m in re.finditer(r'@\w*(?:router|app)\.(get|post|put|patch|delete|websocket)\(\s*"([^"]*)"', src):
                out.add(f'route:{rel}:{m[1].upper()} {m[2]}')
            for m in re.finditer(r'__tablename__\s*=\s*"(\w+)"', src):
                out.add('table:' + m[1])
            for m in re.finditer(r'@mcp\.tool[^\n]*\n(?:\s*@[^\n]*\n)*\s*(?:async )?def (\w+)', src):
                out.add('mcp:' + m[1])
            if rel.startswith('engine/schedulers/handlers/') and parts[-1] != '__init__.py':
                out.add('job:' + parts[-1][:-3])
        elif f.startswith('apps/negentropy-perceives/src/') and f.endswith('.py'):
            rel = f.split('/perceives/', 1)[-1]
            if '/' in rel and not rel.endswith('__init__.py'):
                out.add('perceives:' + '/'.join(rel.split('/')[:-1]))
            src = read(f)
            for m in re.finditer(r'@app\.tool[^\n]*\n(?:[^\n]*\n){0,12}?\s*(?:async )?def (\w+)', src):
                out.add('mcp:' + m[1])
        elif f.endswith('page.tsx') and f.startswith(('apps/negentropy-ui/', 'apps/negentropy-wiki/')):
            out.add('page:' + f[len('apps/negentropy-'):])
        elif re.match(r'\.agent/skills/[^/]+/SKILL\.md$', f):
            out.add('skill:' + f.split('/')[2])
        elif f.startswith('.github/workflows/'):
            out.add('ci:' + pathlib.Path(f).stem)
        elif re.match(r'(scripts|apps/[^/]+/scripts)/[^/]+\.\w+$', f):
            out.add('script:' + f)
        elif re.match(r'docs/concepts/(design|subsystems|operations)/[^/]+\.md$', f):
            out.add('doc:' + f[len('docs/concepts/'):])
        elif re.match(r'apps/negentropy-influence/[^/]+(/[^/]+)?', f):
            out.add('influence:' + '/'.join(f.split('/')[2:4]))
        elif f.startswith('packages/'):
            out.add('package:' + f.split('/')[1])
    gone = git('ls-tree', '-r', '--name-only', 'e8d3e3add^', '--', be + 'agents/')
    for f in gone.splitlines():
        if f.endswith('.yaml'):
            kind = 'preset' if 'routine_presets' in f else 'template'
            out.add(f'{kind}:{pathlib.Path(f).stem}')
    (HERE / 'units.txt').write_text('\n'.join(sorted(out)) + '\n')
    for k, n in sorted(collections.Counter(u.split(':')[0] for u in out).items()):
        print(f'{k:10} {n}')
    print('合计', len(out))


def load(part=None):
    rows, bad = [], []
    for p in sorted((HERE / 'parts').glob(f'{part or "*"}.jsonl')):
        for i, line in enumerate(p.read_text().splitlines(), 1):
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError as e:
                bad.append(f'{p.name}:{i} 不是 JSON：{e}')
                continue
            r['_at'] = f'{p.name}:{i}'
            miss = [k for k in FIELDS if k not in r or r[k] in ('', None)]
            if miss: bad.append(f'{r["_at"]} 缺 {"、".join(miss)}')
            if r.get('status') not in STATUS: bad.append(f'{r["_at"]} 状态不认识：{r.get("status")}')
            if r.get('area') not in AREAS: bad.append(f'{r["_at"]} 归属不认识：{r.get("area")}')
            if r.get('weight') not in (1, 2, 3, 4, 5): bad.append(f'{r["_at"]} weight 要 1 到 5')
            rows.append(r)
    return rows, bad


def check(part=None, quiet=False):
    rows, bad = load(part)
    all_units = (HERE / 'units.txt').read_text().split('\n')[:-1]
    claimed, dead = set(), []
    for r in rows:
        for pat in r.get('covers') or []:
            hit = [u for u in all_units if u == pat or fnmatch.fnmatchcase(u, pat)]
            if not hit and not pat.startswith('-'): dead.append(f'{r["_at"]} 认领了不存在的单元：{pat}')
            claimed.update(hit)
    left = [u for u in all_units if u not in claimed]
    if not quiet:
        print(f'{len(rows)} 条，认领 {len(claimed)}/{len(all_units)} 个单元')
        for b in bad + dead: print('✗', b)
        if not part:
            for u in left: print('没人认领', u)
    return rows, bad + dead, left


RANK = {5: 'P0', 4: 'P1', 3: 'P2', 2: 'P3', 1: 'P3'}
GROUPS = (('已经搬好的', ('已转', '这次转')), ('值得搬，等你点头的', ('待批',)), ('留在原仓库、照旧用的', ('留在原仓',)),
          ('跳过：Orca 自带', ('Orca 自带',)), ('跳过：Claude Code 自带', ('Claude Code 自带',)), ('跳过：已有现成技能', ('现成技能',)),
          ('跳过：没跑通过，或者只有设计', ('没跑通过', '只有设计')), ('跳过：没人用，或单人用不上', ('没人用', '单人用不上')))


def link(where):
    """路径换成钉在提交号上的链接；认不出是仓库里的文件就原样写。"""
    m = re.match(r'([\w./()\[\]-]+?)(?::(\d+)(?:-(\d+))?)?$', where.split('、')[0].split('，')[0].strip())
    if not m or '/' not in m[1]: return where.replace('|', '\\|')
    kind = 'tree' if m[1].endswith('/') else 'blob'
    line = f'#L{m[2]}' + (f'-L{m[3]}' if m[3] else '') if m[2] else ''
    name = '/'.join(m[1].rstrip('/').split('/')[-2:]) + (f':{m[2]}' if m[2] else '')
    return f'[{name}](https://github.com/ThreeFish-AI/negentropy/{kind}/{COMMIT}/{m[1].rstrip("/")}{line})'


def render():
    rows, bad, left = check(quiet=True)
    if bad or left: sys.exit(f'还没齐：{len(bad)} 处格式不对，{len(left)} 个单元没人认领。先跑 check')
    n = collections.Counter(r['status'] for r in rows)
    skip = sum(n[s] for _, ss in GROUPS[3:] for s in ss)
    done = [r for r in rows if r['status'] in GROUPS[0][1]]; ran = lambda *w: sum(r.get('ran', '').startswith(w) for r in done)
    cell = lambda t: re.sub(r'\s+', ' ', str(t)).replace('|', '\\|')
    out = ['# 源项目能力备案', '', f'{dt.date.today()}，对照 negentropy 提交 {COMMIT}。', '',
           f'一共 {len(rows)} 项能力：已经搬好 {len(done)}（真用过 {ran("真用过")}，只测过或跑了一半 {ran("测过", "一半", "正在")}，还没跑过 {ran("没")}），值得搬但等你点头 {n["待批"]}，留在原仓库照旧用 {n["留在原仓"]}，跳过 {skip}。', '',
           f'怎么保证没漏：脚本从源码里列出 {len((HERE / "units.txt").read_text().splitlines())} 个单元（工具、接口、定时、数据表、页面、技能、预设、脚本、CI、设计文档），每个都归到了下面某一项。', '',
           '优先级：P0 每周都在用、没有替代；P1 有它明显更好；P2 有用不急；P3 偶尔或基本用不上。', '']
    for title, ss in GROUPS:
        part = sorted((r for r in rows if r['status'] in ss), key=lambda r: (-r['weight'], AREAS.index(r['area'])))
        if not part: continue
        more = any(r.get('ran') for r in part)
        out += [f'## {title}（{len(part)}）', '', '| 级 | 归属 | 能力 | 旧版实际情况 | 现在由谁接 |' + (' 真跑过没有 |' if more else '') + ' 会丢什么 | 源码 |', '|---' * (8 if more else 7) + '|']
        out += [f'| {RANK[r["weight"]]} | {r["area"]} | **{cell(r["feature"])}**：{cell(r["what"])} | {cell(r["evidence"])} | {cell(r["by"])} |' + (f' {cell(r.get("ran", ""))} |' if more else '') + f' {cell(r["loss"])} | {link(r["where"])} |' for r in part]
        out.append('')
    f = HERE.parent / 'reports/2026-12-26-feature-ledger.md'  # 固定一份，更新日期写在正文里
    f.write_text('\n'.join(out))
    print(f, len(rows), dict(n))


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else ''
    if cmd == 'units': units()
    elif cmd == 'check':
        _, bad, left = check(sys.argv[2] if len(sys.argv) > 2 else None)
        sys.exit(1 if bad or (left and len(sys.argv) < 3) else 0)
    elif cmd == 'render': render()
    else: sys.exit(__doc__)
