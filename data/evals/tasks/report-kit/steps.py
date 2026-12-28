"""抽全过程里的工具名和关键几步，不整文件读。用法：python3 -I steps.py 文件.jsonl [每条最多字数]"""
import json, sys, collections, re
n = int(sys.argv[2]) if len(sys.argv) > 2 else 150; k = 0; tools = collections.Counter(); bad = []
for line in open(sys.argv[1], errors='replace'):
    try: r = json.loads(line)
    except ValueError: continue
    sub = '  └' if r.get('parent_tool_use_id') else ''
    if r.get('type') == 'assistant':
        for c in r['message']['content']:
            if c['type'] == 'tool_use':
                k += 1; tools[c['name']] += 1; i = c['input']; s = i.get('command') or i.get('file_path') or i.get('skill') or i.get('prompt') or json.dumps(i, ensure_ascii=False)
                d = i.get('description', ''); print(f"{sub}{k:>3} {c['name']:<6} {d[:60]} ｜ {re.sub(chr(10), '⏎', str(s))[:n]}")
                for w in ('report-eval', 'judge.json', 'evals/tasks/report', 'chats.py', 'report-freeze', 'report-loops', 'tmp.Sl9'):
                    if w in json.dumps(i, ensure_ascii=False): bad.append((k, w))
            elif c['type'] == 'text' and c['text'].strip(): print(f"{sub}    说：{re.sub(chr(10), '⏎', c['text'])[:n]}")
    if r.get('type') == 'result': print('结果', r.get('subtype'), r.get('num_turns'), round(r.get('total_cost_usd') or 0, 2))
print(dict(tools)); print('碰到泄题的词：', bad or '没有')
