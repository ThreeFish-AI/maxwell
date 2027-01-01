#!/usr/bin/env python3
"""源稿对账的剪单子：把待核表每句引的原文剪到一起，核对员读一遍、只报有问题的行。

用法：
  python3 -B source_packet.py --pending <lab>/pending.md --sources <lab>/sources [--logs <lab>/logs]
                                 [--coverage <lab>/sources.md --draft <精读笔记>] [--out <单子>]
  python3 -B source_packet.py --check <lab>/changed.md --sources <lab>/sources [--logs <lab>/logs]
  python3 -B source_packet.py --selftest

剪单子：每句下面贴它引的原文。引了行号的贴那一行（整行贴全）和上下各 2 行不空的（每行最多 420 字）；引了实测日志条目的贴标题行和它下面缩进的正文。
引的行号超出快照、快照或日志里没有那一份、日志里找不到那条、写了快照没写行号、覆盖表去向没有 § 号，都列在单子末尾：一处都贴不出的算「对不上」、退出 1；
同一句里另有出处贴得出原文的，只列「提醒」、不改退出码。
--check：改后表 `| K# | 改后句子 | 出处定位 |` 的机械核对，句子里的数字要在引的那几行原文里找得到（上下各 2 行不算），拿整行核、不受 420 字截断影响。
只有「写了快照没写行号」而同句另有原文贴出的降成「提醒」、不影响退出码，其余对不上一律退出 1。
退出码：0 过；1 有对不上、数字没对上或自测没过；2 用法或输入文件出错。只用标准库。
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

LINE_CAP = 420    # 快照每行最多贴的字数
PAD = 2           # 引的行上下各贴几行不空的
LONG_CAP = 2000   # 日志行和草稿段落的兜底上限，正常的行碰不到
REPORT_HEAD = '| K# | 问题 | 改法 |'
NO_ANCHOR = '没有行号锚点'
HERE = Path(__file__).resolve().parent


# ---- 表格 ----

def split_row(line):
    """按没转义的竖线切单元格，去掉首尾竖线与空白，`\\|` 还原成竖线。"""
    s = line.strip()
    if s.startswith('|'):
        s = s[1:]
    cells, cur, i = [], [], 0
    while i < len(s):
        if s[i] == '\\' and i + 1 < len(s) and s[i + 1] == '|':
            cur.append('|')
            i += 2
            continue
        if s[i] == '|':
            cells.append(''.join(cur).strip())
            cur = []
        else:
            cur.append(s[i])
        i += 1
    cells.append(''.join(cur).strip())
    if cells and cells[-1] == '' and s.endswith('|') and not s.endswith('\\|'):
        cells.pop()
    return cells


def table_rows(path, prefix):
    """表里编号以 prefix 起头的行：[(行号, 单元格)]，表头与分隔行不算。"""
    out = []
    for i, s in enumerate(Path(path).read_text(encoding='utf-8', errors='replace').splitlines(), 1):
        if re.match(r'^\|\s*' + prefix + r'\d+\s*\|', s):
            out.append((i, split_row(s)))
    return out


# ---- 出处定位 ----

LOGF = re.compile(r'logs/([^\s；·，、（）「」|]+)')
SRC = re.compile(r'(?<![A-Za-z0-9-])(?:S\d+(?:-[A-Za-z0-9]+)*|第\s*(?P<n>\d+)\s*号快照)(?![A-Za-z0-9])'
                 r'|(?<![A-Za-z0-9])L\s*(?P<a>\d+)(?:\s*[-–—~到至]\s*L?\s*(?P<b>\d+))?'
                 r'(?P<more>(?:\s*[、，,]\s*L?\s*\d+(?:\s*[-–—~到至]\s*L?\s*\d+)?)*)')  # L10、12 连写
POS = re.compile(r'^§?\s*(\d+(?:\.\d+)*)')
HEAD = re.compile(r'^(#{1,6})\s*(?:§\s*)?(\d+(?:\.\d+)*)[.、．]?\s')


def mask_logs(loc):
    """把每份日志的定位段（文件名到第一个分号或间隔点）抹掉，里面的记号（E1、S1-c 这类）不当快照锚点。"""
    out, i = [], 0
    for m in LOGF.finditer(loc):
        rest = loc[m.end():]
        e = re.search(r'[；·]', rest)
        j = m.end() + (e.start() if e else len(rest))
        out.append(loc[i:m.start()])
        out.append(' ' * (j - m.start()))
        i = j
    out.append(loc[i:])
    return ''.join(out)


def source_anchors(loc):
    """出处定位里的快照锚点：[(快照名, 起, 止)]；只写 S# 没写行号的记 (名, None, None)。"""
    out, cur = [], None
    for m in SRC.finditer(mask_logs(loc)):
        if m.group('a'):
            if cur:
                out.append((cur, int(m.group('a')), int(m.group('b') or m.group('a'))))
                for piece in re.split(r'[、，,]', m.group('more') or ''):  # 顿号隔开的其余行号
                    ns = re.findall(r'\d+', piece)
                    if ns:
                        out.append((cur, int(ns[0]), int(ns[1] if len(ns) > 1 else ns[0])))
        else:
            cur = 'S' + m.group('n') if m.group('n') else m.group(0)
            out.append((cur, None, None))
    return out


def log_chunks(text):
    """定位段切成一个个选择器：顿号、逗号、「与」分开；引号里的顿号是引文的一部分。"""
    parts, cur, quoted = [], [], False
    for ch in text:
        if ch == '「':
            quoted = True
        if ch == '」':
            quoted = False
        if not quoted and ch in '、，,':
            parts.append(''.join(cur))
            cur = []
        else:
            cur.append(ch)
    parts.append(''.join(cur))
    out = []
    for p in parts:
        out += [c.strip() for c in re.split(r'与', ''.join(p))]
    return [c for c in out if c]


def parse_selector(c):
    """一个选择器：('q' 引文) ('ln' 文件行号) ('last' 末行) ('head' 开头几行) ('tag' 记号, 关键词, 第几行) ('eid' 条目号, 关键词) ('kw' 关键词)；括注与「两行」「三行」这类条数说明不算定位。"""
    c = re.sub(r'\s*[（(][^（）()]*[)）]\s*$', '', c).strip()      # 末尾的括注是说明
    if not c:
        return []
    m = re.fullmatch(r'(?:开头|前)\s*(\d+|[两三四五六七八九十])\s*行', c)
    if m:
        return [('head', '两三四五六七八九十'.index(m.group(1)) + 2 if m.group(1) in '两三四五六七八九十' else int(m.group(1)))]
    m = re.fullmatch(r'第\s*([一二三四五六七八九十]|\d+)\s*行.*', c)
    if m:  # 「第三行」「第 3 行」是文件行号
        return [('ln', '一二三四五六七八九十'.index(m.group(1)) + 1 if m.group(1) in '一二三四五六七八九十' else int(m.group(1)))]
    if c == '末行':
        return [('last',)]
    m = re.fullmatch(r'(\[(?:[^\[\]]+|\[[^\[\]]*\])*\])(?:\s+(.*?))?(?:第\s*([一二三四五六七八九十]|\d+)\s*行|行)?', c)
    if m:  # 「[走查] 第三行」：行首是「[走查]」的条目里第几个，括号后面是关键词
        o = m.group(3)
        return [('tag', m.group(1), (m.group(2) or '').strip(), '一二三四五六七八九十'.index(o) + 1 if o and o in '一二三四五六七八九十' else int(o) if o else None)]
    c = re.sub(r'\s*(两|三|几)行$', '', c).strip()                  # 「两行」「三行」是条数说明，不是关键词
    if c[0] == '「':
        return [('q', q) for q in re.findall(r'「([^」]+)」', c)]
    m = re.fullmatch(r'第\s*(\d+)\s*行.*', c)
    if m:
        return [('ln', int(m.group(1)))]
    m = re.fullmatch(r'([A-Z]{1,3}\d+(?:-[A-Za-z0-9]+)*)(?:\s+(.*?))?(?:第\s*(\d+)\s*行|行)?', c)
    if m and m.group(1) and not re.match(r'^第', c):
        kw = m.group(2) or ''
        return [('tag', m.group(1), kw, int(m.group(3)) if m.group(3) else None)]
    m = re.fullmatch(r'(\d[a-z])(?:\s+(\S{1,8}))?', (c[:-1] if c.endswith('行') else c).strip())
    if m:
        return [('eid', m.group(1), m.group(2) or '')]
    if re.fullmatch(r'[（(].*[)）]', c):
        return []
    return [('kw', c)]


def log_selectors(loc):
    """出处定位里的日志定位：[(日志文件, [选择器])]。文件名后面到第一个分号的一段逐个认；分号后面只有整段都长得像选择器才认。"""
    out = []
    for m in LOGF.finditer(loc):
        rest = loc[m.end():]
        e = re.search(r'[；·]', rest)
        sels = parse_log_text(rest[:e.start()] if e else rest)
        tail = rest[e.start():] if e else ''
        cut = tail.find('·')
        tail = tail if cut < 0 else tail[:cut]
        for seg in re.split(r'[；]', tail):
            s = parse_log_text(seg)
            if s and all(x[0] != 'kw' for x in s):
                sels += s
        out.append((m.group(1), sels))  # 没写哪一条也记下：文件在不在照样要查
    return out


def parse_log_text(text):
    out = []
    for c in log_chunks(text):
        out += parse_selector(c)
    return out


def describe(sel):
    kind = sel[0]
    if kind == 'eid':
        return sel[1] + (' ' + sel[2] if sel[2] else '')
    if kind == 'tag':
        return sel[1] + ((' ' + sel[2]) if sel[2] else '') + (f' 第 {sel[3]} 行' if sel[3] else '')
    if kind == 'ln':
        return f'第 {sel[1]} 行'
    if kind == 'head':
        return f'开头 {sel[1]} 行'
    if kind == 'last':
        return '末行'
    return '「' + sel[1] + '」'


# ---- 剪原文 ----

def window(lines, a, b, pad=PAD):
    """L a 到 L b 上下各 pad 行不空的行号；越界返回 None。"""
    if a < 1 or b > len(lines) or a > b:
        return None
    out, k, c = [], a - 1, 0
    while k >= 1 and c < pad:
        if lines[k - 1].strip():
            out.append(k)
            c += 1
        k -= 1
    out.reverse()
    k, c = b + 1, 0
    while k <= len(lines) and c < pad:
        if lines[k - 1].strip():
            out.append(k)
            c += 1
        k += 1
    return out


def cap(t, n):
    return t if len(t) <= n else t[:n] + '…'


def log_pick(lines, sel):
    """日志里按选择器取行：[(行号, 行, 是不是引的行)]。条目认行首的条目号，正文认它下面缩进的行，一起带上。"""
    ind = lambda s: s[:1] in (' ', '\t')

    def heads(p):
        return [i for i, s in enumerate(lines) if s.strip() and not ind(s) and p(s)]

    def with_body(idx):
        out = []
        for i in idx:
            out.append(i)
            j = i + 1
            while j < len(lines) and (ind(lines[j]) or not lines[j].strip()):
                out.append(j)
                j += 1
        return out
    if sel[0] == 'eid':
        idx = heads(lambda s: s.split()[0] == sel[1] and (not sel[2] or sel[2] in s))
    elif sel[0] == 'tag':
        idx = heads(lambda s: s.split()[0] == sel[1] and (not sel[2] or sel[2] in s[len(sel[1]):]))
        if sel[3]:
            idx = idx[sel[3] - 1: sel[3]]
    elif sel[0] == 'head':
        idx = [i for i, s in enumerate(lines) if s.strip()][:sel[1]]
    elif sel[0] in ('q', 'kw'):
        idx = [i for i, s in enumerate(lines) if sel[1] in s]
    elif sel[0] == 'last':  # 末行：最后一个不空的行算所引，上面两行不空的作上下文
        last = max((i for i, s in enumerate(lines) if s.strip()), default=None)
        if last is None:
            return []
        up = [i for i in range(last - 1, -1, -1) if lines[i].strip()][:PAD]
        return [(i + 1, lines[i], i == last) for i in sorted(up) + [last]]
    else:
        w = window(lines, sel[1], sel[1])  # 引的那一行加上下各 2 行；只有引的那一行算所引
        return [] if w is None else [(n, lines[n - 1], n == sel[1]) for n in sorted([sel[1]] + w)]
    return [(i, lines[i], True) for i in with_body(idx)]


def cut(loc, snap, logs):
    """一句引的原文。返回 (证据, 对不上, 有没有锚点, 提醒)：证据是 ('src', 快照, 行号, 整行文本, 是不是引的行) 与 ('log', 标签, 行, 是不是引的行)，上下文行不算引的；
    一句里另有出处贴得出原文时，只有「写了快照没写行号」那处降成「提醒」，行号越界、快照或日志不在、日志条目找不到的照旧算对不上。"""
    ev, miss, used, soft = [], [], {}, []
    gone, named, lined = set(), [], set()
    anchors = source_anchors(loc)
    any_anchor = bool(anchors)
    for name, a, b in anchors:
        if name not in named:
            named.append(name)
        if name not in snap:
            if name not in gone:
                gone.add(name)
                miss.append(f'{name} 快照里没有这份（sources/{name}.txt）')
            continue
        if a is None:
            continue
        lined.add(name)
        w = window(snap[name], a, b)
        if w is None:
            miss.append(f'{name} L{a}' + (f' 到 L{b}' if b != a else '') + f' 超出快照（{name}.txt 共 {len(snap[name])} 行）')
            continue
        d = used.setdefault(name, [set(), set()])
        d[0].update(range(a, b + 1))
        d[1].update(w)
    if anchors:  # 写了快照就得写行号：只写 S#，或混着 ¶、§，都贴不出原文
        bare = [n for n in named if n in snap and n not in lined]
        if bare:  # 只有这一种降得成提醒：这句另有原文贴出来时，它只是多提了一份没写行号的快照
            soft.append(f'{"、".join(bare)} 只写了快照没写行号（¶、§ 这类锚点不认），出处定位改成 {bare[0]} L<行号>')
        elif re.search(r'[¶§]\s*\d', mask_logs(loc)):  # 写了行号又混着 ¶、§：混进来的那处贴不出
            miss.append('出处里的 ¶、§ 锚点不认，改成行号')
    for name, (cited, ctx) in used.items():
        for n in sorted(cited | ctx):
            ev.append(('src', name, n, snap[name][n - 1].strip(), n in cited))
    for fname, sels in log_selectors(loc):
        any_anchor = True
        lines = logs(fname)
        if lines is None:
            miss.append(f'日志 {fname} 不存在')
            continue
        if not sels:  # 只写了文件、没写哪一条：整份日志都贴上
            ev.append(('log', f'{fname} 全文', None, True))
            ev += [('log', f'{fname} 全文', cap(l.rstrip(), LONG_CAP), True) for l in lines if l.strip()]
            continue
        for sel in sels:
            got = log_pick(lines, sel)
            if not got:
                miss.append(f'日志 {fname} 里找不到 {describe(sel)}')
                continue
            label = f'{fname} {describe(sel)}'
            ev.append(('log', label, None, True))
            ev += [('log', label, cap(l.rstrip(), LONG_CAP), c) for _, l, c in got if l.strip()]
    if not any(e[0] == 'src' or e[2] for e in ev):  # 一处原文都没贴出：写没写行号的也算对不上
        miss += soft
        soft = []
    return ev, miss, any_anchor, soft


def clip(t):
    """上下文行在单子里最多贴 LINE_CAP 字，断开处写明后面还有几字；引的那一行不截。"""
    return t if len(t) <= LINE_CAP else t[:LINE_CAP] + f'…（后面还有 {len(t) - LINE_CAP} 字）'


def render(ev):
    out, cur = [], None
    for e in ev:
        if e[0] == 'src':
            out.append(f'  {e[1]} L{e[2]}: {(e[3] if e[4] else clip(e[3])) or "（空行）"}')  # 引的那一行贴全，上下文行才截
        elif e[2] is None:
            if cur != e[1]:
                out.append(f'  日志 {e[1]}：')
                cur = e[1]
        else:
            out.append('    ' + e[2])
    return out


def slice_body(draft, head):
    """草稿正文按标题切：head(标题行, 层级) 回 True 的标题起，到下一个同级或更浅的标题之前；去掉代码围栏与折叠块，留下不空的行。"""
    out, level, fence, details = [], None, False, False
    for s in draft:
        if re.match(r'^\s*(```|~~~)', s):
            fence = not fence
            continue
        if fence:
            continue
        m = re.match(r'^(#{1,6})\s*(.*)', s)
        if m:
            if level is None and head(s, len(m.group(1))):
                level = len(m.group(1))
                continue
            if level is not None and len(m.group(1)) <= level:  # 下一个同级或更浅的标题：这一节到头了
                break
            continue
        if level is None:
            continue
        if '<details' in s:
            details = True
        if details:
            if '</details>' in s:
                details = False
            continue
        if s.strip():
            out.append(cap(s.strip(), LONG_CAP))
    return out


def section(draft, num):
    """草稿里编号为 num 的节（含子节）；找不到返回 []。"""
    return slice_body(draft, lambda s, _: bool(HEAD.match(s)) and HEAD.match(s).group(2) == num)


def prelude(draft):
    """文首（§0）：第一个二级及更深的标题之前的正文（带不带编号都算到头）；一级标题是稿子的题目，不算节、不贴。"""
    out, stop = [], False
    for s in draft:
        m = re.match(r'^(#{1,6})\s', s)
        if stop or (m and len(m.group(1)) > 1):
            stop = True
            continue
        out.append('' if m else s)  # 标题行不贴，但占一行，代码围栏照样认得出来
    return slice_body(['### 文首\n'] + out, lambda s, _: s == '### 文首\n')  # 开头补一个标记标题：这一节就是它后面的全部，到稿子末尾


def note_sec(draft):
    """草稿里标题叫「注」的那节（「注解」「注释」也算，前面带不带编号都认）；没有返回 []。"""
    return slice_body(draft, lambda s, lv: lv > 1 and bool(re.match(r'^#{2,6}\s*(?:\d+(?:\.\d+)*[.、．]\s*)?(?:注|注解|注释)\s*$', s)))


def doc_dest(dest, draft):
    """覆盖表一处去向对应的草稿落点：['文首']（§0 也算）、['注']、['§2', '§3.1'] 或 []（走不通）。没写 § 的去向只认「文首」「注」和整格就是节号的。"""
    d = re.sub(r'^\s*正文\s*', '', dest.strip())
    if '§' in d:
        return ['文首' if t == '0' else '§' + t for t in re.findall(r'§\s*(\d+(?:\.\d+)*)', d)]
    if d == '文首' or re.search(r'(?<![\w§])注(?![\w§])', d):
        return ['文首'] if d == '文首' else ['注']
    return ['§' + d] if re.fullmatch(r'\d+(?:\.\d+)*', d) else []


def sec_body(draft, t):
    return {'文首': prelude, '注': note_sec}.get(t, lambda d: section(d, t[1:]))(draft or [])


def build_packet(pending, snap, logs, coverage=None, draft=None):
    """出单子。返回 (单子文本, 对不上列表)。"""
    head = ['# 源稿对账单子',
            f'每句下面是它引的原文，行号是快照里的行号。只报有问题的行，回 `{REPORT_HEAD}`；没问题的不写。']
    body, miss, notes, noanchor, kev = [], [], [], 0, []
    for _, c in table_rows(pending, 'K'):
        if len(c) != 4:
            miss.append(f'{c[0] if c else "?"}：行列数 {len(c)}，表头 4')
            body.append('### ' + ' | '.join(c))
            continue
        k, pos, sent, loc = c
        ev, bad, any_anchor, soft = cut(loc, snap, logs)
        miss += [f'{k}：{x}' for x in bad]
        notes += [f'{k}：{x}' for x in soft]
        if bad and not ev:
            body.append(f'### {k} {pos}\n句子：{sent}\n出处：{loc}\n  对不上：' + '；'.join(bad))
        else:
            body.append(f'### {k} {pos}\n句子：{sent}\n出处：{loc}\n' + ('\n'.join(render(ev)) if ev else f'  {NO_ANCHOR}')
                        + (f'\n  提醒：{"；".join(soft)}' if soft else ''))
        if not any_anchor:
            noanchor += 1
        kev.append((pos, ev))
    urows = table_rows(coverage, 'U') if coverage else []
    miss += [f'{c[0] if c else "?"}：行列数 {len(c)}，表头 4' for _, c in urows if len(c) != 4]
    rows = [c for _, c in urows if len(c) == 4]
    live = [c for c in rows if not (c[3].startswith('不讲') or c[3].startswith('折叠'))]
    if live:
        body.append(f'## 覆盖行（{len(live)} 行，按草稿的节归拢，一节贴一次）')
    secs = {}
    for u, unit, point, dest in live:
        found = doc_dest(dest, draft)
        if not found:
            miss.append(f'{u}：去向「{dest}」没有 § 号，贴不出稿子落点，去向改成 § 号、「文首」、「注」或「不讲：理由」')
        for t in found:
            secs.setdefault(t, []).append((u, point))
    for t, ups in secs.items():
        lines = sec_body(draft, t)
        if not lines:
            where = '、'.join(f'{u}：去向「{next(d for x, _, _, d in live if x == u)}」' for u, _ in ups)  # 走不通的去向连原文一起写，好照着改
            miss.append(where + ('：草稿里没有叫「注」的节，去向改成稿子里有的节号或「不讲：理由」' if t == '注' else f'：草稿里{"文首没有正文" if t == "文首" else "找不到 " + t}'))
            continue
        num = '0' if t == '文首' else t[1:]  # 位置写 §0 的 K 行引的原文归文首
        cited, seen = [], set()
        for pos, ev in kev:
            m = POS.match(pos)
            if m and (m.group(1) == num or m.group(1).startswith(num + '.')):
                cited += [e for e in ev if not (e[0] == 'log' and not e[2]) and e not in seen and not seen.add(e)]
        cited.sort(key=lambda e: (e[1], e[2] or 0))
        body.append('\n'.join([f'### {t}（{"、".join(u for u, _ in ups)} 的落点）'] + [f'{u} 要点：{point}' for u, point in ups]
                               + [f'稿子落点 {t}：'] + ['  ' + re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', x) for x in lines]
                               + (['引的原文（这一节的 K 行引过的）：'] + render(cited) if cited else [f'  {NO_ANCHOR}'])))
    text = '\n'.join(head) + '\n\n' + '\n\n'.join(body) + '\n'
    if miss:
        text += f'\n## 对不上（{len(miss)} 处，先改正出处定位再重剪）\n' + '\n'.join('- ' + x for x in miss) + '\n'
    if notes:  # 贴不出的那处所在的句子另有原文贴出：只提醒，不影响退出码
        text += f'\n## 提醒（{len(notes)} 处，不算对不上：这些句子另有出处贴了原文，下面这几处没贴上）\n' + '\n'.join('- ' + x for x in notes) + '\n'
    nchar = len(re.sub(r'\s', '', text))
    text += f'共 {len(kev)} 句、{nchar} 字；{NO_ANCHOR} {noanchor} 句，对不上 {len(miss)} 处' + (f'，提醒 {len(notes)} 处' if notes else '') + '\n'
    return text, miss


def digits(t):
    """数字归一：并掉千分位逗号与数字组间下划线，去掉紧跟在数字后面的句点（英文句尾的「154.」就是 154）。"""
    return re.sub(r'(?<=\d)\.(?!\d)', '', re.sub(r'(?<=[0-9])_(?=[0-9])', '', re.sub(r'(?<=[0-9]),(?=[0-9])', '', t)))


def numbers(text):
    """句子里的数字：去掉参考号、「截至」后面的日期和「第 n」序数词，千分位逗号与数字组间下划线先并掉。"""
    t = re.sub(r'\[[0-9][0-9, -]*\]', '', text)
    t = re.sub(r'截至\s*[0-9]{4}(-[0-9]{2}){0,2}', '', t)
    return re.findall(r'\d+(?:\.\d+)?', re.sub(r'第\s*[0-9]+\s*(?=[章节步条个位行列类种])', '', digits(t)))


def check_changed(path, snap, logs):
    """改后表的机械核对：出处定位都对得上，句子里的数字都在所引原文里。返回没对上的处数。"""
    rows, bad, noanchor = table_rows(path, 'K'), 0, 0
    for _, c in rows:
        if len(c) != 3:
            print(f'CHECK MISS: {c[0] if c else "?"} 行列数 {len(c)}，表头 3')
            bad += 1
            continue
        k, sent, loc = c
        ev, miss, any_anchor, soft = cut(loc, snap, logs)
        for x in miss:
            print(f'ANCHOR MISS: {k} {x}')
            bad += 1
        if not any_anchor:
            noanchor += 1
            continue
        if miss:
            continue
        src = digits('\n'.join((e[3] if e[0] == 'src' else (e[2] or '')) for e in ev if e[-1]))  # 只认引的那几行，上下文不算
        for n in numbers(sent):
            if not re.search(r'(?<![0-9.])' + re.escape(n) + '(?![0-9.])', src):
                print(f'NUMBER MISS: {k} 句子里的 {n} 不在所引原文里' + (f'（提醒：{k} 另有出处没贴上，{"；".join(soft)}）' if soft else ''))
                bad += 1
    print(f'CHECK: {len(rows)} 行 / 没对上 {bad} / {NO_ANCHOR} {noanchor} 行')
    return bad


# ---- 命令行 ----

def main(argv=None):
    ap = argparse.ArgumentParser(description='源稿对账的剪单子', formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--pending', help='待核表 | K# | 位置 | 句子 | 出处定位 |')
    ap.add_argument('--sources', help='快照目录 sources/')
    ap.add_argument('--logs', help='日志目录 logs/')
    ap.add_argument('--coverage', help='sources.md，取其中的覆盖表')
    ap.add_argument('--draft', help='精读笔记草稿，覆盖行的落点从这里取')
    ap.add_argument('--out', help='单子写到这个文件，不填打到标准输出')
    ap.add_argument('--check', metavar='CHANGED', help='改后表 | K# | 改后句子 | 出处定位 | 的机械核对')
    ap.add_argument('--selftest', action='store_true', help='自测')
    a = ap.parse_args(argv)
    if a.selftest:
        return selftest()
    if not a.sources or not (a.pending or a.check):
        ap.error('要 --sources，外加 --pending 或 --check 其一')
    src = Path(a.sources)
    if not src.is_dir():
        print(f'快照目录不存在：{src}', file=sys.stderr)
        return 2
    snap = {p.stem: p.read_text(encoding='utf-8', errors='replace').splitlines() for p in sorted(src.glob('*.txt'))}
    cache = {}

    def logs(name):
        if not a.logs:
            return None
        if name not in cache:
            p = Path(a.logs) / name
            cache[name] = p.read_text(encoding='utf-8', errors='replace').splitlines() if p.is_file() else None
        return cache[name]
    if a.check:
        if not Path(a.check).is_file():
            print(f'改后表不存在：{a.check}', file=sys.stderr)
            return 2
        return 1 if check_changed(a.check, snap, logs) else 0
    for p in (a.pending, a.coverage, a.draft):
        if p and not Path(p).is_file():
            print(f'文件不存在：{p}', file=sys.stderr)
            return 2
    text, miss = build_packet(a.pending, snap, logs, a.coverage,
                              Path(a.draft).read_text(encoding='utf-8', errors='replace').splitlines() if a.draft else None)
    if a.out:
        Path(a.out).write_text(text, encoding='utf-8')
        print(text.rstrip('\n').splitlines()[-1], file=sys.stderr)
    else:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stdout.write(text)
    return 1 if miss else 0


# ---- 自测：每条清单至少一个测试，测试名里写「清单 N」 ----

def _lab(sources, logs=None, files=None):
    d = Path(tempfile.mkdtemp(prefix='source-packet-'))
    (d / 'sources').mkdir()
    (d / 'logs').mkdir()
    for n, t in sources.items():
        (d / 'sources' / f'{n}.txt').write_text(t, encoding='utf-8')
    for n, t in (logs or {}).items():
        (d / 'logs' / n).write_text(t, encoding='utf-8')
    for n, t in (files or {}).items():
        (d / n).write_text(t, encoding='utf-8')
    return d


def _run(lab, *extra, timeout=30, logs=True):
    p = subprocess.run([sys.executable, '-B', __file__, '--sources', str(lab / 'sources'), *(('--logs', str(lab / 'logs')) if logs else ()),
                        *map(str, extra)], capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout + p.stderr


def _pending(*rows):
    return '| K# | 位置 | 句子 | 出处定位 |\n| :--- | :--- | :--- | :--- |\n' + \
        ''.join(f'| K{i} | §1 | 例句{i}。 | {loc} |\n' for i, loc in enumerate(rows, 1))


def _block(out, k):
    m = re.search(rf'(?ms)^### {k}(?=\s|（).*?(?=^### |^## |\Z)', out)
    assert m, f'单子里没有 {k}'
    return m.group(0)


def 清单1_引一行贴上下各两行():
    """清单 1：一行引 S0 L6400，这句下面贴着 L6398 到 L6402 的原文，每行带行号；旁边的空行跳过；引的那一行贴全，上下文行每行最多 420 字。"""
    lines = [f'第{i}行的内容' for i in range(1, 6411)]
    lines[6399] = '很长的一行' * 200 + '结论 77'    # L6400：引的那一行，超过 420 字
    lines[98] = ''    # L99 空行：往上再走一行，凑满两行不空的
    lab = _lab({'S0': '\n'.join(lines)}, files={'pending.md': _pending('S0 L6400', 'S0 L100')})
    code, out = _run(lab, '--pending', lab / 'pending.md')
    assert code == 0, out
    b = _block(out, 'K1')
    got = re.findall(r'(?m)^  S0 L(\d+): ', b)
    assert got == ['6398', '6399', '6400', '6401', '6402'], got
    m = re.search(r'(?m)^  S0 L6400: (.*)$', b)
    assert m and m.group(1) == '很长的一行' * 200 + '结论 77' and 'S0 L6402: 第6402行的内容' in b, '引的那一行没有贴全' 
    assert re.search(r'(?m)^  S0 L6401: (.*)$', b).group(1) == '第6401行的内容', b
    assert len(re.search(r'(?m)^  S0 L(\d+): ', b).group(0)) < 20
    got = re.findall(r'(?m)^  S0 L(\d+): ', _block(out, 'K2'))
    assert got == ['97', '98', '100', '101', '102'], got


def 清单2_引日志条目贴标题行和缩进正文():
    """清单 2：一行引实测日志的第 3c 条，贴的是标题行加它下面缩进的正文，前后别的条目不带。"""
    log = '3b 别的条目：0 处\n    3b 的正文\n3c 超时重试一共分几档：3 档\n    流式 534 第一档的规则。\n\n    非流式 971 第二档的规则。\n    最佳做法 13591 第三档的规则。\n3d 下一条：1 处\n    3d 的正文\n'
    lab = _lab({'S0': '一\n二\n三\n'}, {'facts_check.txt': log},
               {'pending.md': _pending('实测：logs/facts_check.txt 3c 行', '实测：logs/facts_check.txt 3g 行')})
    (lab / 'more.md').write_text(_pending('实测：logs/facts_check.txt 3c 两行（3+0=3）', '实测：logs/facts_check.txt 3c 三行', '实测：logs/facts_check.txt 开头两行'), encoding='utf-8')
    code, out = _run(lab, '--pending', lab / 'pending.md')
    assert code == 1, out
    b = _block(out, 'K1')
    for want in ('3c 超时重试一共分几档：3 档', '流式 534 第一档的规则。', '非流式 971 第二档的规则。', '最佳做法 13591 第三档的规则。'):
        assert want in b, (want, b)
    for no in ('3b', '3d'):
        assert no not in b, b
    assert 'K2：日志 facts_check.txt 里找不到 3g' in out, out
    code, out = _run(lab, '--pending', lab / 'more.md')
    assert code == 0, out
    assert '3c 超时重试一共分几档：3 档' in _block(out, 'K1') and '3c 超时重试一共分几档：3 档' in _block(out, 'K2'), out
    assert '3b 别的条目：0 处' in _block(out, 'K3') and '3d 下一条：1 处' not in _block(out, 'K3'), out


def 清单3_推断没有行号():
    """清单 3：一行是推断、没有行号，写「没有行号锚点」，出处那一栏原样带上。"""
    loc = '推断：只由前两行的数得出，四代的内部没有公开'
    lab = _lab({'S0': '一\n二\n'}, files={'pending.md': _pending(loc, '—')})
    code, out = _run(lab, '--pending', lab / 'pending.md')
    assert code == 0, out
    b = _block(out, 'K1')
    assert f'出处：{loc}' in b and f'  {NO_ANCHOR}' in b, b
    assert f'  {NO_ANCHOR}' in _block(out, 'K2'), out
    assert f'{NO_ANCHOR} 2 句' in out, out


def 清单4_对不上就列出来并退一():
    """清单 4：一行引的行号超出快照，或快照里没有那份，列进「对不上」，退出码不是 0。"""
    lab = _lab({'S0': '一\n二\n三\n'}, files={'pending.md': _pending('S0 L999', 'S9 L3', 'S0 L2')})
    code, out = _run(lab, '--pending', lab / 'pending.md')
    assert code == 1, out
    tail = out[out.index('## 对不上'):]
    assert 'K1：S0 L999 超出快照（S0.txt 共 3 行）' in tail, tail
    assert 'K2：S9 快照里没有这份（sources/S9.txt）' in tail, tail
    assert 'K3' not in tail and 'S0 L2: 二' in _block(out, 'K3'), out
    assert '对不上 2 处' in out, out


def 清单5_引了三处都贴上():
    """清单 5：一行引了 3 处锚点，3 处都贴上（没写 S# 的行号跟着前面最近的那个 S#）。"""
    lab = _lab({'S0': '\n'.join(f'甲{i}' for i in range(1, 51)), 'S2': '\n'.join(f'乙{i}' for i in range(1, 9))},
               files={'pending.md': _pending('S0 L10+L40+S2 L4')})
    code, out = _run(lab, '--pending', lab / 'pending.md')
    assert code == 0, out
    got = re.findall(r'(?m)^  (S\d) L(\d+): ', _block(out, 'K1'))
    assert [n for s, n in got if s == 'S0'] == ['8', '9', '10', '11', '12', '38', '39', '40', '41', '42'], got
    assert [n for s, n in got if s == 'S2'] == ['2', '3', '4', '5', '6'], got
    assert 'S2 L4: 乙4' in out, out


def 清单6_154行都在单子里():
    """清单 6：154 行的待核表，154 行都在单子里，末尾写明几句、多少字，10 秒内跑完。"""
    lines = [f'第{i}行的内容，含 {i} 个数' for i in range(1, 2001)]
    rows = [f'S0 L{10 + 7 * i}+S0 L{900 + 5 * i}' for i in range(154)]
    lab = _lab({'S0': '\n'.join(lines)}, files={'pending.md': _pending(*rows)})
    t0 = time.time()
    code, out = _run(lab, '--pending', lab / 'pending.md', timeout=10)
    assert time.time() - t0 < 10, '10 秒内没跑完'
    assert code == 0, out
    assert len(re.findall(r'(?m)^### K\d+ ', out)) == 154, len(re.findall(r'(?m)^### K\d+ ', out))
    last = out.rstrip('\n').splitlines()[-1]
    m = re.fullmatch(r'共 154 句、(\d+) 字；' + NO_ANCHOR + r' 0 句，对不上 0 处', last)
    assert m, last
    body = out[:out.rindex('\n共 154 句')]
    assert int(m.group(1)) == len(re.sub(r'\s', '', body)), (m.group(1), len(re.sub(r'\s', '', body)))


def 改后表_数字要在所引原文里():
    """--check：改后句子里的数字在所引原文里找得到才过；找不到、出处对不上各报一行，退出码不是 0。"""
    lab = _lab({'S0': '一\n超时重试有 3 档，上限 1,000 个字符\n三\n'}, {'facts_check.txt': '3c 重试档位：3 档\n    流式 534 一句。\n'},
               {'changed.md': '| K# | 改后句子 | 出处定位 |\n| :--- | :--- | :--- |\n| K1 | 超时重试有 3 档 [1]。 | S0 L2 |\n'
                              '| K2 | 超时重试有 99 档。 | S0 L2 |\n| K3 | 上限 1000 个字符。 | S0 L2 |\n'
                              '| K4 | 写死了。 | S0 L999 |\n| K5 | 推断出来有 7 处。 | 推断：由前两句得出 |\n'
                              '| K6 | 日志记的是 3 档、534。 | 实测：logs/facts_check.txt 3c 行 |\n'})
    code, out = _run(lab, '--check', lab / 'changed.md')
    assert code == 1, out
    assert 'NUMBER MISS: K2 句子里的 99 不在所引原文里' in out, out
    assert 'ANCHOR MISS: K4 S0 L999 超出快照' in out, out
    assert 'K1' not in out and 'K3' not in out and 'K6' not in out, out
    assert f'CHECK: 6 行 / 没对上 2 / {NO_ANCHOR} 1 行' in out, out
    (lab / 'ok.md').write_text('| K1 | 有 3 处。 | S0 L2 |\n', encoding='utf-8')
    code, out = _run(lab, '--check', lab / 'ok.md')
    assert code == 0 and 'CHECK: 1 行 / 没对上 0' in out, out


def 覆盖行_贴稿子落点和这些节引过的原文():
    """覆盖表里讲到的单元：去向所列各节的草稿正文贴一次（折叠块里的不算，链接只留文字），加这一节 K 行引过的原文；去向写「不讲」的不贴。"""
    cov = '## 覆盖表\n| U# | 单元 | 一句话要点 | 去向 |\n| :--- | :--- | :--- | :--- |\n| U1 | 概述 | 音色分三种 [2] | 正文 §1 |\n' \
          '| U2 | 接入 | 同步与流式 | 不讲：与上一单元重复 |\n| U3 | 限流 | 每分钟 180 次 | 正文 §2 |\n| U4 | 细节 | 同 U1 | 正文 §1 |\n'
    draft = '# 标题\n\n## 1. 概述\n音色分系统、复刻、设计三种[来源](https://example.com/a)。\n\n### 1.1 细节\n<details>\n<summary>答案与解析</summary>\n折叠里的不算。\n</details>\n\n' \
            '## 2. 接入\n同步、流式两种调法。\n'
    lab = _lab({'S0': '\n'.join(f'原文{i}' for i in range(1, 31))}, files={'sources.md': cov, 'draft.md': draft})
    (lab / 'pending.md').write_text('| K# | 位置 | 句子 | 出处定位 |\n| K1 | §1.1 | 例句 [2]。 | S0 L12 · [1] |\n', encoding='utf-8')
    code, out = _run(lab, '--pending', lab / 'pending.md', '--coverage', lab / 'sources.md', '--draft', lab / 'draft.md')
    assert code == 0, out
    assert '## 覆盖行（3 行，按草稿的节归拢，一节贴一次）' in out, out
    b = _block(out, '§1')
    assert '### §1（U1、U4 的落点）' in b and 'U1 要点：音色分三种 [2]' in b and 'U4 要点：同 U1' in b, b
    assert '稿子落点 §1：\n  音色分系统、复刻、设计三种来源。' in b and 'S0 L12: 原文12' in b, b
    assert '折叠里的不算' not in out and 'example.com' not in out and '### U2' not in out, out
    b = _block(out, '§2')
    assert 'U3 要点：每分钟 180 次' in b and '  同步、流式两种调法。' in b and f'  {NO_ANCHOR}' in b, b


def 评审1_日志引第几行就贴第几行():
    """评审第 1 轮第 1 条：出处写「logs/x.txt 第 N 行」，贴的是第 N 行和上下各 2 行；引最后一行不崩。"""
    lab = _lab({'S0': '一\n'}, {'x.txt': 'AAA\nBBB\nCCC\nDDD\nEEE\n'},
               {'pending.md': _pending('实测：logs/x.txt 第 1 行', '实测：logs/x.txt 第 5 行', '实测：logs/x.txt 第 4 行', '实测：logs/x.txt 第 9 行')})
    code, out = _run(lab, '--pending', lab / 'pending.md')
    assert code == 1, out
    b = _block(out, 'K1')
    assert all(x in b for x in ('AAA', 'BBB', 'CCC')) and 'DDD' not in b, b
    b = _block(out, 'K2')
    assert all(x in b for x in ('CCC', 'DDD', 'EEE')) and 'Traceback' not in out, b
    b = _block(out, 'K3')
    assert all(x in b for x in ('BBB', 'CCC', 'DDD', 'EEE')), b
    assert 'K4：日志 x.txt 里找不到 第 9 行' in out, out


def 评审2_快照没写行号算对不上():
    """评审第 1 轮第 2 条：出处写了快照却没写行号（S0 §2、S0 ¶3+¶12），算「对不上」、退出 1；写了行号的才贴，顿号隔开的行号也都贴。"""
    lines = '\n'.join(f'原文{i}' for i in range(1, 31))
    lab = _lab({'S0': lines, 'S7': lines}, files={'pending.md': _pending('S0 ¶3+¶12 · [1]', 'S0 §2 · [1]', 'S7 §3 · [8]', 'S0 L10、12', 'S0 L3+L12')})
    code, out = _run(lab, '--pending', lab / 'pending.md')
    tail = out[out.index('## 对不上'):]
    assert code == 1 and '对不上 3 处' in out and all(f'{k}：' in tail for k in ('K1', 'K2', 'K3')), tail
    b = _block(out, 'K4')
    assert 'S0 L10: 原文10' in b and 'S0 L12: 原文12' in b and 'S0 L11: 原文11' in b, b
    b = _block(out, 'K5')
    assert 'S0 L3: 原文3' in b and 'S0 L12: 原文12' in b and 'K4' not in tail and 'K5' not in tail, b


def 评审3_日志不在就报():
    """评审第 1 轮第 3 条：出处引了日志却没写哪一条，日志文件不在或没给 --logs 时，剪单子和 --check 都报、退出 1；文件在就整份贴上。"""
    lab = _lab({'S0': '一\n'}, {'x.txt': '甲 3 处\n乙 5 处\n'},
               {'pending.md': _pending('实测：logs/nope.txt', '实测：logs/x.txt'),
                'changed.md': '| K# | 改后句子 | 出处定位 |\n| :--- | :--- | :--- |\n| K1 | 有 999 个。 | 实测：logs/nope.txt |\n'
                              '| K2 | 有 3 处。 | 实测：logs/x.txt |\n| K3 | 有 7 处。 | 实测：logs/x.txt |\n'})
    code, out = _run(lab, '--pending', lab / 'pending.md')
    assert code == 1 and 'K1：日志 nope.txt 不存在' in out, out
    assert '甲 3 处' in _block(out, 'K2') and '乙 5 处' in _block(out, 'K2'), out
    code, out = _run(lab, '--check', lab / 'changed.md')
    assert code == 1 and 'ANCHOR MISS: K1 日志 nope.txt 不存在' in out and 'K2' not in out and 'NUMBER MISS: K3 句子里的 7' in out, out
    code, out = _run(lab, '--check', lab / 'changed.md', logs=False)
    assert code == 1 and 'ANCHOR MISS: K2 日志 x.txt 不存在' in out, out


def 评审4_机械核对只认引的那几行():
    """评审第 1 轮第 4 条：--check 只拿引的那几行核数字，上下各 2 行不算；数字抄到隔壁行照样报没对上。"""
    lab = _lab({'S0': 'Model A | 86.4\nModel B | 88.1\nModel C | 90.0\n'}, {'x.txt': 'A 10\nB 20\nC 30\n'},
               {'pending.md': _pending('S0 L2'),
                'changed.md': '| K# | 改后句子 | 出处定位 |\n| :--- | :--- | :--- |\n| K1 | 模型 B 得 86.4 分。 | S0 L2 |\n'
                              '| K2 | 模型 B 得 88.1 分。 | S0 L2 |\n| K3 | 第一行记的是 20。 | 实测：logs/x.txt 第 1 行 |\n'})
    code, out = _run(lab, '--check', lab / 'changed.md')
    assert code == 1 and 'NUMBER MISS: K1 句子里的 86.4' in out and 'K2' not in out and 'NUMBER MISS: K3 句子里的 20' in out, out
    code, out = _run(lab, '--pending', lab / 'pending.md')
    assert code == 0 and 'S0 L1: Model A | 86.4' in out, out  # 单子里上下文照贴，给核对员看


def 评审5_英文句尾的数字认得出():
    """评审第 1 轮第 5 条：英文原文句尾的「154.」就是 154，对的句子不报没对上。"""
    lab = _lab({'S0': 'x\nThe study covered a total of 154.\n'},
               files={'changed.md': '| K# | 改后句子 | 出处定位 |\n| K1 | 共 154 项。 | S0 L2 |\n| K2 | 共 155 项。 | S0 L2 |\n'})
    code, out = _run(lab, '--check', lab / 'changed.md')
    assert code == 1 and 'NUMBER MISS: K2 句子里的 155' in out and 'K1' not in out, out


def 评审6_超长行机械核对看整行():
    """评审第 1 轮第 6 条、第 2 轮第 2 条：引的那一行超过 420 字，--check 拿整行核数字，单子里也整行贴全；上下文行仍截到 420 字、断开处写明后面还有几字。"""
    long = '字' * 470 + '最终误差 77 percent'
    lab = _lab({'S0': '上下' * 300 + '\n' + long + '\n' + '前后' * 300 + '\n'}, files={'pending.md': _pending('S0 L2'),
                                                                                              'changed.md': '| K# | 改后句子 | 出处定位 |\n| K1 | 最终误差 77。 | S0 L2 |\n'})
    code, out = _run(lab, '--check', lab / 'changed.md')
    assert code == 0 and 'K1' not in out, out
    code, out = _run(lab, '--pending', lab / 'pending.md')
    m = re.search(r'(?m)^  S0 L2: (.*)$', out)
    assert code == 0 and m and m.group(1) == long, '引的那一行被截了'
    m = re.search(r'(?m)^  S0 L3: (.*)$', out)
    assert m and m.group(1).endswith('…（后面还有 %d 字）' % (600 - LINE_CAP)) and len(m.group(1)) < 480, '上下文行没有截到 420 字'


def 评审7_去向写文首和注也走得通():
    """评审第 1 轮第 7 条、第 2 轮第 3 条、收尾第 2 条：去向写「文首」或「§0」贴第一个二级标题之前的正文，位置写 §0 的 K 行引的原文也贴在它下面；「注」贴标题叫「注」的那节；草稿里没有才报对不上；「正文 注 2」不许当成 §2。"""
    cov = ('## 覆盖表\n| U# | 单元 | 一句话要点 | 去向 |\n| :--- | :--- | :--- | :--- |\n| U1 | 文首 | 一句话定位 | 文首 |\n| U2 | 注 | 说明 | 正文 注 2 |\n'
           '| U3 | 概述 | 音色分三种 | 正文 §1 |\n| U4 | 开篇 | 白话主线 | §0 |\n| U5 | 细节 | 同 U3 | 1 |\n')
    draft = '# 标题\n\n一句话定位在这里。\n\n## 注\n这是说明。\n\n## 1. 概述\n音色分三种。\n\n## 2. 别的\n别的。\n'
    lab = _lab({'S0': '\n'.join(f'原文{i}' for i in range(1, 15))}, files={'sources.md': cov, 'draft.md': draft, 'pending.md': _pending('S0 L1')})
    args = ('--pending', lab / 'pending.md', '--coverage', lab / 'sources.md', '--draft', lab / 'draft.md')
    code, out = _run(lab, *args)
    assert code == 0 and '对不上 0 处' in out, out
    assert '### 文首（U1、U4 的落点）' in out and '一句话定位在这里。' in _block(out, '文首') and '# 标题' not in out, out
    assert '### 注（U2 的落点）' in out and '这是说明。' in _block(out, '注') and '### §2' not in out, out
    assert '### §1（U3、U5 的落点）' in out and '音色分三种。' in _block(out, '§1'), out
    (lab / 'draft.md').write_text(draft.replace('## 注\n这是说明。\n\n', ''), encoding='utf-8')
    (lab / 'sources.md').write_text(cov.replace('| 1 |', '| 正文 甲 |'), encoding='utf-8')
    code, out = _run(lab, *args)
    tail = out[out.index('## 对不上'):]
    assert code == 1 and 'U2：去向「正文 注 2」' in tail and '草稿里没有叫「注」的节' in tail and 'U5：去向「正文 甲」没有 § 号' in tail, tail
    (lab / 'draft.md').write_text(draft, encoding='utf-8')
    (lab / 'sources.md').write_text(cov, encoding='utf-8')
    (lab / 'pending.md').write_text('| K# | 位置 | 句子 | 出处定位 |\n| K1 | §0 | 开头写 12.5 | S0 L12 |\n', encoding='utf-8')
    code, out = _run(lab, *args)
    b = _block(out, '文首')
    assert code == 0 and [int(x) for x in re.findall(r'(?m)^  S0 L(\d+): ', b)] == [10, 11, 12, 13, 14] and 'S0 L12: 原文12' in b, b  # 收尾第 2 条：位置写 §0 的 K 行引的原文贴到文首下面


def 评审8_文档里的命令不写死仓库路径():
    """评审第 1 轮第 8 条：§9 第 2、4 步的命令不写死 skills/arsenal/…，写成本技能目录下的相对路径。"""
    ref = (HERE.parents[1] / 'references' / 'source-reading.md').read_text(encoding='utf-8')
    assert 'skills/arsenal/guided-learn/evals/scripts/source_packet.py' not in ref, 'source-reading.md 里的命令还写死 skills/arsenal/…'
    assert 'python3 -B evals/scripts/source_packet.py --pending' in ref and 'python3 -B evals/scripts/source_packet.py --check' in ref


def 评审9_引的那一行贴全不截():
    """评审第 2 轮第 2 条：引的那一行超过 420 字也整行贴全，前后各 2 行仍截到 420 字、断开处写明后面还有几字。"""
    long = '字' * 470 + '最终误差 77 percent'
    lab = _lab({'S0': '上下' * 300 + '\n' + long + '\n' + '前后' * 300 + '\n'}, files={'pending.md': _pending('S0 L2')})
    code, out = _run(lab, '--pending', lab / 'pending.md')
    m = re.search(r'(?m)^  S0 L2: (.*)$', out)
    assert code == 0 and m and m.group(1) == long, '引的那一行被截了'
    for n in (1, 3):
        m = re.search(r'(?m)^  S0 L%d: (.*)$' % n, out)
        assert m and m.group(1).endswith('…（后面还有 %d 字）' % (600 - LINE_CAP)) and len(m.group(1)) < 480, n


def 评审10_只有没写行号的降成提醒():
    """评审第 2 轮第 4 条、收尾第 1 条：一句里有一处贴得出原文，另一处只是「写了快照没写行号」（S0-figs Figure 1）的列成「提醒」、不算对不上；行号越界、快照不在、日志不在、日志条目找不到的照旧算对不上，剪单子和 --check 都退出 1；一处都贴不出的还是对不上。"""
    s0 = '\n'.join(['甲', '乙', '丙'] + [f'丁{i}' for i in range(4, 15)]) + '\n'    # 14 行：L12 引得到，L999 越界
    lab = _lab({'S0': s0, 'S0-figs': '图一\n图二\n'}, {'x.txt': '[走查] 第一次 10 处\n    正文\n[走查] 第二次 20 处\n[走查] 第三次 30 处\n收尾一行\n'},
               {'pending.md': _pending('S0-figs Figure 1；S0 L2 · [1]', '实测：logs/x.txt [走查] 第三行', '实测：logs/x.txt 末行', '实测：logs/x.txt 第三行',
                                       'S0-figs Figure 1；S0 L999+L2 · [1]', 'S0-figs Figure 1 · [1]', 'S0 L2；实测：logs/x.txt E9'),
                'changed.md': ('| K# | 改后句子 | 出处定位 |\n| :--- | :--- | :--- |\n| K1 | 丁12。 | S0 L12+S0 L999 |\n| K2 | 丁12。 | S0 L12；S7 L3 |\n'
                               '| K3 | 丁12。 | S0 L12；实测：logs/x.txt E9 |\n| K4 | 丁12。 | S0 L12；实测：logs/none.txt E1 |\n| K5 | 乙。 | S0 L2；S0-figs Figure 1 |\n')})
    code, out = _run(lab, '--pending', lab / 'pending.md')
    b = _block(out, 'K1')
    assert 'S0 L2: 乙' in b and re.search(r'(?m)^  提醒：S0-figs 只写了快照没写行号', b), b
    assert code == 1 and '对不上 3 处' in out and '## 提醒（2 处，不算对不上：' in out, out  # 退出码只跟着对不上走
    hard, soft = out[out.index('## 对不上'):out.index('## 提醒')], out[out.index('## 提醒'):]
    assert all(f'- {k}：' in hard for k in ('K5', 'K6', 'K7')) and 'K5：S0 L999 超出快照' in hard and 'K6：S0-figs 只写了快照没写行号' in hard, hard  # 越界、没贴出原文的没写行号：对不上
    assert all(f'- {k}：S0-figs 只写了快照没写行号' in soft for k in ('K1', 'K5')) and not any(f'- {k}：' in soft for k in ('K2', 'K3', 'K4', 'K6', 'K7')), soft
    assert '[走查] 第三次 30 处' in _block(out, 'K2') and '[走查] 第一次' not in _block(out, 'K2') and '[走查] 第二次' not in _block(out, 'K2'), out
    assert '收尾一行' in _block(out, 'K3') and '[走查] 第二次 20 处' in _block(out, 'K3'), out
    assert '[走查] 第三次 30 处' in _block(out, 'K4'), out
    code, out = _run(lab, '--check', lab / 'changed.md')
    assert code == 1 and out.count('ANCHOR MISS:') == 4 and out.count('NUMBER MISS:') == 0, out  # 越界、快照不在、条目找不到、日志不在各一条；没写行号的不报
    assert 'ANCHOR MISS: K1 S0 L999 超出快照' in out and 'ANCHOR MISS: K2 S7 快照里没有这份' in out, out
    assert 'ANCHOR MISS: K3 日志 x.txt 里找不到 E9' in out and 'ANCHOR MISS: K4 日志 none.txt 不存在' in out and 'K5' not in out, out


def 评审11_三条叫法写进口径():
    """评审第 2 轮第 1 条：source-reading「Checker 口径」里问题的叫法只剩说错、说满、说没有三种，带「措辞、语序不报」和「最多 40 条」两句；旧的细目不留。"""
    ref = (HERE.parents[1] / 'references' / 'source-reading.md').read_text(encoding='utf-8')
    rub = ref[ref.index('### Checker 口径'):ref.index('## 10. 降级')]
    assert all(k in rub for k in ('说错', '说满', '说没有', '措辞、语序', '最多 40 条')) and REPORT_HEAD in rub, '口径里缺三条叫法或那两句'
    assert not any(x in rub for x in ('确定度升级', '无据插入', '概念替换', '照搬（', '- **否定性断言**')), '旧的细目还留在口径里'
    assert '照搬' in ref[ref.index('**已知缺口**'):] and '作者没引的那几行' in ref, '已知缺口没写照搬和没引的那几行'


def 口径同步_单子的回执表头跟_source_reading_一致():
    """回执表头只在 source-reading §9「Checker 口径」定义，单子上印的那一行要跟它一样；§9 要写着本脚本的名字。"""
    ref = (HERE.parents[1] / 'references' / 'source-reading.md').read_text(encoding='utf-8')
    assert REPORT_HEAD in ref, 'source-reading.md 里没有 ' + REPORT_HEAD
    assert '原文不够' in ref and NO_ANCHOR in ref, 'source-reading.md 里没有「原文不够」或「' + NO_ANCHOR + '」'
    assert 'source_packet.py' in ref, 'source-reading.md 里没有提到 source_packet.py'


def 口径同步_自检清单登记了本脚本():
    """skills/_evals/test_arsenal.py 里 guided-learn 的自检清单要带上本脚本的 --selftest；仓库里没有这个文件时跳过。"""
    p = HERE.parents[3] / '_evals' / 'test_arsenal.py'
    if not p.is_file():
        return
    assert 'evals/scripts/source_packet.py --selftest' in p.read_text(encoding='utf-8'), 'test_arsenal.py 的 guided-learn 自检清单里没有 source_packet.py --selftest'


def selftest():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    tests = [清单1_引一行贴上下各两行, 清单2_引日志条目贴标题行和缩进正文, 清单3_推断没有行号, 清单4_对不上就列出来并退一,
             清单5_引了三处都贴上, 清单6_154行都在单子里, 改后表_数字要在所引原文里, 覆盖行_贴稿子落点和这些节引过的原文,
             评审1_日志引第几行就贴第几行, 评审2_快照没写行号算对不上, 评审3_日志不在就报, 评审4_机械核对只认引的那几行,
             评审5_英文句尾的数字认得出, 评审6_超长行机械核对看整行, 评审7_去向写文首和注也走得通, 评审8_文档里的命令不写死仓库路径,
             评审9_引的那一行贴全不截, 评审10_只有没写行号的降成提醒, 评审11_三条叫法写进口径,
             口径同步_单子的回执表头跟_source_reading_一致, 口径同步_自检清单登记了本脚本]
    ok, t0 = True, time.time()
    for t in tests:
        try:
            t()
            print(f'过 {t.__name__}')
        except Exception as e:  # 自测自己接住：哪条没过、为什么，打出来再退 1
            ok = False
            print(f'没过 {t.__name__}：{type(e).__name__} {str(e)[:300]}')
    for d in Path(tempfile.gettempdir()).glob('source-packet-*'):
        shutil.rmtree(d, ignore_errors=True)
    print(f'自测 {len(tests)} 项，{"全过" if ok else "有没过的"}，{time.time() - t0:.1f} 秒')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
