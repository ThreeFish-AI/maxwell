"""扫图里的字：先用 ocr.swift 认字，再拿公开前检查的规则和不进站的标题去对。用法：python3 -B scan.py 图片清单 结果目录。只读图。"""
import collections, json, pathlib, re, subprocess, sys
sys.dont_write_bytecode = True
HOME = pathlib.Path(__file__).resolve().parents[3]; sys.path.insert(0, str(HOME / 'skills/influence/scripts'))
import public_check as pc
listing, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
tool = out / 'ocr'
if not tool.exists(): subprocess.run(['swiftc', '-O', str(HOME / 'data/checks/image-text/ocr.swift'), '-o', str(tool)], check=True)
want = [x for x in listing.read_text().split('\n') if x]
r = subprocess.run([str(tool)], input='\n'.join(want) + '\n', capture_output=True, text=True, check=True)
rows = [json.loads(x) for x in r.stdout.splitlines() if x]; (out / 'text.jsonl').write_text(r.stdout)
bad = [x['file'] for x in rows if x.get('error')]; empty = [x['file'] for x in rows if not x.get('error') and not x['text']]
missing = set(want) - {x['file'] for x in rows}
print(f"要看 {len(want)} 张，认出字的 {len(rows) - len(bad) - len(empty)}，一个字都没认出来的 {len(empty)}，打不开的 {len(bad)}，漏掉的 {len(missing)}")
rules = pc.rules(); hits = []
for x in rows:
    t = '\n'.join(x.get('text') or [])
    for flat in (t, t.replace('\n', '')): hits += [(x['file'], h) for h in pc.scan(pathlib.PurePath(x['file']).name, flat, rules)]
seen = collections.OrderedDict((f"{pathlib.PurePath(f).name}  {re.sub(r'^.*?:[0-9]+ ', '', h)}", 1) for f, h in hits)
print(f'命中 {len(seen)} 处'); [print(' ', k[:200]) for k in seen]
for n in ('没认出字', '打不开'): [print(n, pathlib.PurePath(f).name) for f in (empty if n == '没认出字' else bad)[:30]]
