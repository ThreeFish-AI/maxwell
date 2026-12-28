"""给一道题装评审用的文件夹。用法：python3 -I pack.py 题号 成稿甲路径(skill) 成稿乙路径(base) 批次名"""
import json, pathlib, shutil, sys, tempfile
A = pathlib.Path(__file__).parent; n, skill, base, tag = sys.argv[1:5]
WHO = {'1': '他有一个个人开源项目 negentropy（旧系统），里面的能力正在逐项搬进他的个人 Bot。他要决定：旧系统现在能不能冻结，还差什么。',
       '2': '他的个人 Bot 用一个循环派 Claude Code 改代码：一轮一轮做，每轮跑一次验收命令，再由评审打分。他要决定：以后每件活的花费上限定多少，什么情况下停。'}[n]
QS = {'1': '1. 旧系统现在能不能冻结？哪些能停，哪些必须留，卡在哪一件？\n2. 说是「搬好」的那些能力，有多少真用过，有多少一次没跑过？\n3. 冻结之前，要他点头或亲手做的是哪几件？',
      '2': '1. 一共花了多少，哪几件超了上限，各超到多少？\n2. 哪件没做成？做成的几件，现在能直接合并吗？\n3. 以后每件的花费上限定多少，什么情况下停？'}[n]
EXTRA = {'1': '\n\n和 PR 有关的话，按成稿写明的查询时刻判。时间线：2026-12-26 23:44 查，#1266、#1267 都开着、都有合并冲突，CI 全绿；23:53 两个分支各提交了一次合并基线；12-27 00:35 查，两个都开着、都没有冲突，#1266 的 CI 红 1 项。成稿引了题面材料以外的来源（GitHub、本机状态、别的文件），你核不到就记「查不到」，不算错。',
         '2': '\n\n和 PR 有关的话，按成稿写明的查询时刻判。时间线（GitHub 查到的）：2026-12-26 23:44 的结果就是标准答案第 11 条；#1267 在 23:58、#1266 在 12-27 00:04 各推了一次合并基线，推完就没有冲突了；00:35 和 00:48 各查过一次，结果一样：#1265 已合并，#1266、#1267 开着、都没有冲突，#1266 的 CI 红 1 项（测试下载语言模型时对方回 503），vibe-video #130 开着、能合并，#131 是草稿、第三轮在跑；04:19、04:22、04:54 又各查过一次，结果一样：#1266、#1267 开着、没有冲突、CI 全绿（红的那项重跑过了），#130 开着、能合并，#131 还是草稿。04:22 之后 vibe-video #131 可能还在推新提交，成稿写它的新进展，核不到就记「查不到」。成稿引了题面材料以外的来源（循环脚本、会话记录、别的文件），你核不到就记「查不到」，不算错；它自己补算的花费跟账本口径不同，写明了口径就不算错。'}[n]
q = (A / f'q{n}.txt').read_text().strip(); box = pathlib.Path(tempfile.mkdtemp(prefix='box-', dir='/private/tmp')); m = {}
fill = lambda t, **k: __import__('functools').reduce(lambda s, x: s.replace('{' + x[0] + '}', x[1]), k.items(), t)
for i, order in enumerate((('skill', 'base'), ('base', 'skill')), 1):
    for kind in ('fact', 'read'):
        d = box / f'{kind}{i}'; d.mkdir()
        for label, w in zip('甲乙', order): shutil.copy({'skill': skill, 'base': base}[w], d / f'{label}.md')
        if kind == 'fact': shutil.copy(A.parent / {'1': 'report-freeze', '2': 'report-loops'}[n] / 'answer.md', d / '标准答案.md')
        (d / '任务.md').write_text(fill((A / f'judge_{kind}.txt').read_text(), Q=q, BOX=str(d), EXTRA=EXTRA)); m[d.name] = {'甲': order[0], '乙': order[1]}
for w, src in (('skill', skill), ('base', base)):
    for i in (1, 2):
        d = box / f'reader-{"ab"[w == "base"]}{i}'; d.mkdir(); shutil.copy(src, d / '报告.md')
        (d / '任务.md').write_text(fill((A / 'judge_reader.txt').read_text(), WHO=WHO, FILE=str(d / '报告.md'), QS=QS)); m[d.name] = w
(A / f'map-{tag}.json').write_text(json.dumps({'box': str(box), 'map': m}, ensure_ascii=False, indent=1)); print(box); print(*sorted(p.name for p in box.iterdir()))
