"""数试搬出来的整站里指着哪些仓库地址。只读，输出存成 site-links.log。"""
import collections, pathlib, re
OUT = pathlib.Path('/private/tmp/claude-501/move-proto/box/src/apps/negentropy-wiki/out')
rx = re.compile(r'<a[^>]+href="https://github\.com/ThreeFish-AI/(negentropy|maxwell)(?:/(blob|tree|raw|pull|issues|commit)/([^"#?]*))?["#?/]')
c, at, where = collections.Counter(), collections.defaultdict(set), collections.Counter()
pages = list(OUT.rglob('index.html'))
for f in pages:
    for repo, kind, rest in rx.findall(f.read_text(encoding='utf-8')):
        c[repo] += 1; at[repo].add(f)
        if repo == 'negentropy': where['仓库首页' if not kind else '标签 fullstack-final（不存在）' if rest.startswith('fullstack-final') else '/'.join([kind, *(rest.split('/')[1:3] if kind in ('blob', 'tree', 'raw') else [])])] += 1
print('页', len(pages)); [print(k, v, '处，在', len(at[k]), '页') for k, v in c.items()]; print(where.most_common(12))
