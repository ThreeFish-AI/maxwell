"""给 coding-proxy 看板上的 Session 换成一眼能认的标题。默认只看不写；--apply 才写。

名字的来源，依次：会话自己的名字（Orca 起的）、标题开头的「角色：目的」、
Claude Code 自动起的名字、data/session-titles.json 里的规则、去掉开头套话后的第一句。都没有就不动。
只改 session_meta.title 一列，改前把旧标题存成 JSON，--undo <文件> 能退回。
"""
import argparse, glob, json, os, re, sqlite3, sys, time
H = os.path.expanduser
RULES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../data/session-titles.json')
UNDO = H('~/.coding-proxy/title-undo')  # 旧标题里有公司项目名，不放进会公开的家目录
DB = H('~/.coding-proxy/usage.db')
ROLE = re.compile(r'^\W{0,3}\s*(护道人|本心|元神|妙手|喉舌|慧眼|听潮亭)[^：\n]{0,12}：')
NOISE = re.compile(r'^(\s*\[Orca[^\]]*\]\s*)+')

def clean(s, n=60):
    s = ' '.join(s.split())
    return s if len(s) <= n else s[:n - 1] + '…'

def transcripts():
    idx = {}
    for pat in ('~/Library/Application Support/orca/claude-profiles/*/home/projects/*/*.jsonl', '~/.claude/projects/*/*.jsonl'):
        for p in glob.glob(H(pat)):
            idx.setdefault(os.path.basename(p)[:-6], p)
    return idx

def names(path):
    """(自定义名字按先后, 最新的自动名字, 会话所在目录)"""
    custom, auto, cwd = [], None, None
    with open(path, encoding='utf-8', errors='replace') as f:
        for l in f:
            if cwd is None and '"cwd"' in l or '-title"' in l:
                try: r = json.loads(l)
                except ValueError: continue
                cwd = cwd or r.get('cwd')
                if r.get('type') == 'custom-title' and r.get('customTitle') and r['customTitle'] not in custom: custom.append(r['customTitle'])
                if r.get('type') == 'ai-title': auto = r.get('aiTitle') or auto
    return custom, auto, cwd

def bot_name(cwd):
    m = re.match(re.escape(H('~/.orca/bots/')) + r'([^/]+)', cwd or '')
    if not m: return ''
    try: return json.load(open(H('~/.orca/bots/') + m[1] + '/bot.json', encoding='utf-8')).get('name') or ''
    except (OSError, ValueError, AttributeError): return ''

def better(title, path, cfg):
    generic = set(cfg['generic_names'])
    custom, auto, cwd = names(path) if path else ([], None, None)
    bot = bot_name(cwd); own = [re.sub(r' run \d+$', '', c) for c in custom if c not in generic]
    if own:
        t = own[-1]; return ('会话名', f'{bot} · {t}' if bot and '：' not in t else t)
    if custom and bot: return '会话名', f'{bot} · 主聊天'
    first = title.split('\n')[0]
    if ROLE.match(first):
        cut = re.split(r'\s+(?=照 /|你是 Maxwell|只读|核对一篇|主技能)|。\s', first)[0]
        return '角色和目的', cut.rstrip('。 ')
    if auto: return '自动名', auto
    for r in cfg['rules']:
        if title.startswith(r['starts']): return '规则', r['title']
    if NOISE.match(title):
        rest = re.split(r'[。\n]', NOISE.sub('', title).strip())[0]
        if rest: return '去套话', rest
    return None, None

def main():
    a = argparse.ArgumentParser(); a.add_argument('--db', default=DB); a.add_argument('--apply', action='store_true'); a.add_argument('--undo'); a = a.parse_args()
    db = sqlite3.connect(a.db if a.apply or a.undo else f'file:{a.db}?mode=ro', uri=not (a.apply or a.undo), timeout=10)
    if a.undo:
        n = 0
        with db:
            for r in json.load(open(a.undo, encoding='utf-8')): n += db.execute('UPDATE session_meta SET title=? WHERE session_key=? AND title=?', (r['old'], r['key'], r['new'])).rowcount
        print(f'退回 {n} 条'); return
    import urllib.request
    live = json.load(urllib.request.urlopen('http://127.0.0.1:3392/api/dashboard/sessions?limit=500', timeout=15))['sessions']
    now = dict(db.execute('SELECT session_key, title FROM session_meta'))
    for s in live: s['title'] = now.get(s['session_key'], s['title'])
    cfg = json.load(open(RULES, encoding='utf-8')); idx = transcripts(); ch = []; same = []
    for s in live:
        old = s['title'] or ''
        if s['auxiliary'] or not old: continue
        k = s['session_key']
        try: sid = json.loads(k)['session_id']
        except (ValueError, KeyError, TypeError): sid = k.split('_session_')[-1]
        why, new = better(old, idx.get(sid), cfg)
        if new and clean(new) != old: ch.append(dict(key=k, sid=sid[:8], why=why, old=old, new=clean(new)))
        else: same.append((sid[:8], clean(old)))
    for c in ch: print(f"{c['sid']}  [{c['why']}] {c['new']}   ←  {clean(c['old'], 34)}")
    print(f'\n{len(live)} 条：要改 {len(ch)}，不动 {len(same)}'); [print('  不动', *x) for x in same]
    if a.apply and ch:
        os.makedirs(UNDO, mode=0o700, exist_ok=True); b = os.path.join(UNDO, time.strftime('%Y%m%d-%H%M%S.json')); json.dump(ch, open(b, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        with db: n = sum(db.execute('UPDATE session_meta SET title=? WHERE session_key=? AND title=?', (c['new'], c['key'], c['old'])).rowcount for c in ch)
        print(f'写了 {n} 条，退回用 --undo {b}')
main()
