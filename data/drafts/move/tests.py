"""试搬出来的那一份，把网站的两组测试跑一遍，输出存成 site-tests.log。关在发布用的沙箱里，只写临时目录。"""
import pathlib, re, sys
sys.dont_write_bytecode = True
HOME = pathlib.Path(__file__).resolve().parents[3]
text = (HOME / 'data/drafts/move/proto.py').read_text().rsplit('\nmain()', 1)[0]
M = type(sys)('proto'); exec(compile(text, 'proto.py', 'exec'), M.__dict__); P, BOX = M.P, M.BOX
box = lambda *c, **k: P.boxed(BOX, *c, read=[M.LOCK], write=[M.LOCK], **k)
inst = "cd src && pnpm install --frozen-lockfile --ignore-scripts --filter 'negentropy-wiki...'"
r = box('bash', '-c', f"{inst} --offline --frozen-store --store-dir '{P.USER}/Library/pnpm/store'")
if r.returncode: r = box('bash', '-c', inst, XDG_CACHE_HOME=BOX / 'cache')
out = [f'装前端依赖 退出码 {r.returncode}']
r = box('bash', '-c', 'cd src/apps/negentropy-wiki && pnpm test'); out += ['== pnpm test', re.sub(r'\x1b\[[0-9;]*m', '', r.stdout), f'退出码 {r.returncode}']
r = box('bash', '-c', 'cd src && uv run --no-project --python 3.13 --with pytest --with pytest-xdist --with pydantic-settings==2.14.2 --with pyyaml==6.0.3 pytest -q -n 4 apps/negentropy-wiki/tests/exporter'); out += ['== 导出器', re.sub(r'\x1b\[[0-9;]*m', '', r.stdout), f'退出码 {r.returncode}']
(HOME / 'data/drafts/move/site-tests.log').write_text('\n'.join(out)); print('\n'.join(x for x in '\n'.join(out).splitlines() if re.search(r'退出码|passed|failed|Tests|FAILED|Error', x))[-1800:])
