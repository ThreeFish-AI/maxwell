"""演练出来的站点 对 线上：wiki/ 页面的字、图；整站有没有指向仓库的图、找不到的图；停发词的痕迹。"""
import concurrent.futures as cf, json, os, pathlib, re, sys
from html.parser import HTMLParser


def words(key):
    """本机的词表 data/private-terms-move.json（不进仓库）。读不到、没有这一项、空的都停，不能当成没有要查的词。"""
    f = pathlib.Path(__file__).resolve().parents[2] / "private-terms-move.json"
    try: got = json.loads(f.read_text(encoding="utf-8"))[key]
    except (OSError, ValueError, KeyError, TypeError) as e: raise SystemExit(f"读不到要查的词：{f} 的 {key}（{type(e).__name__}）")
    if not isinstance(got, list) or not got or not all(isinstance(w, str) and w.strip() for w in got): raise SystemExit(f"{f} 的 {key} 要是一组非空的词")
    return got


TRACES = words("wiki_check_traces")
class P(HTMLParser):
    def __init__(s): super().__init__(convert_charrefs=True); s.d = s.skip = 0; s.t = []; s.i = []
    def handle_starttag(s, t, a):
        if t in ('script', 'style'): s.skip += 1
        if t == 'main': s.d += 1
        if t == 'img' and s.d: s.i.append(dict(a).get('src') or '')
    def handle_endtag(s, t):
        if t in ('script', 'style'): s.skip -= 1
        if t == 'main': s.d -= 1
    def handle_data(s, x):
        if s.d and not s.skip: s.t.append(x)
def read(f):
    p = P(); p.feed(f.read_text(encoding='utf-8')); return re.sub(r'\s+', ' ', ''.join(p.t)).strip(), p.i
def pages(r): return {str(f.parent.relative_to(r)) for f in r.rglob('index.html') if '.git' not in f.parts}
def one_of(a):
    global O, L; O, L = map(pathlib.Path, a[:2]); return one(a[2])
def one(p):
    a, ai = read(O/p/'index.html'); b = bi = None
    if (L/p/'index.html').exists(): b, bi = read(L/p/'index.html')
    raw = (O/p/'index.html').read_text(encoding='utf-8')
    return p, a, ai, b, bi, [i for i in ai if i.startswith('/') and not (O/i.lstrip('/').split('?')[0]).exists() and not (O/__import__('urllib.parse').parse.unquote(i.lstrip('/'))).exists()], [i for i in ai if 'githubusercontent.com/ThreeFish-AI/negentropy' in i or 'github.com/ThreeFish-AI/negentropy' in i], [k for k in TRACES if k in raw]
if __name__ == '__main__':
    O, L = map(pathlib.Path, sys.argv[1:3])
    n, l = pages(O), pages(L); print('页面 新', len(n), '线上', len(l), '新增', len(n-l), '消失', len(l-n))
    with cf.ProcessPoolExecutor(5) as ex: rows = list(ex.map(one_of, [(str(O), str(L), p) for p in sorted(n)], chunksize=8))
    tot = sum(len(r[2]) for r in rows); print('整站图片', tot, '找不到', sum(len(r[5]) for r in rows), '还指向仓库', sum(len(r[6]) for r in rows), '外链', sum(1 for r in rows for i in r[2] if i.startswith('http')))
    print('带停发词的页面', [(r[0], r[7]) for r in rows if r[7]])
    for r in rows:
        if r[0].startswith('wiki') and r[3] is not None:
            same = r[1] == r[3]; w = lambda t: re.findall(r'[A-Za-z]{3,}|[\u4e00-\u9fff]|\d+', t)
            A, B = w(r[1]), w(r[3]); sa, sb = ({tuple(x[i:i+6]) for i in range(len(x)-5)} for x in (A, B))
            print(f"{r[0][:78]:78} 字{'一样' if same else '不同'} 新{len(A)} 线上{len(B)} 线上的都在新版里 {len(sa&sb)/max(1,len(sb)):.4f} 图 新{len(r[2])} 线上{len(r[4])} 名字{'一样' if [i.rsplit('/',1)[-1] for i in r[2]]==[i.rsplit('/',1)[-1] for i in r[4]] else '不同'}")
    for r in rows:
        for x in r[5][:2]: print('  找不到', r[0], x)
        for x in r[6][:2]: print('  指向仓库', r[0], x)
