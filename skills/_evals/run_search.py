"""检索测试：30 道有答案的题看正确文档排第几，10 道没答案的题看有没有提示查不到。几秒，改 kb.py 之后跑。

要自己的索引：题目的答案在作者的语料库和 negentropy 里，搬走之后换成自己的题。

题目在 questions.jsonl，由没看过检索代码的会话出；检索词在 queries.jsonl，由只看到问题的会话写。
"""
import collections, contextlib, io, json, pathlib, sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "perception/scripts")); sys.dont_write_bytecode = True
import kb


class A:  # cmd_search 要的参数
    k, src, doc = 5, None, None


if __name__ == "__main__":
    rows = [json.loads(x) for x in (HERE / "questions.jsonl").read_text().splitlines() if x.strip()]
    words = {q["id"]: [q["zh"], q["en"]] for q in map(json.loads, (HERE / "queries.jsonl").read_text().splitlines())}
    got, miss, warned, soft = collections.defaultdict(list), [], [], 0
    for r in rows:
        found = [doc for _, (_, doc), _ in kb.search(words[r["id"]], 10)]
        a = A(); a.words = words[r["id"]]
        out = io.StringIO()
        with contextlib.redirect_stdout(out): kb.cmd_search(a)
        weak = "命中偏弱" in out.getvalue() or "没有命中" in out.getvalue()
        if r["type"] == "none":
            warned.append((r["id"], weak, found[:2]))
            continue
        rank = next((i for i, d in enumerate(found, 1) if d in r["docs"]), 99)
        got[r["type"]].append(rank)
        soft += weak
        if rank > 5:
            miss.append(f"{r['id']} 排 {rank if rank < 99 else '10 名外'}：{r['question'][:34]}｜{' ｜ '.join(words[r['id']])}｜前三 {found[:3]}")
    every = sum(got.values(), [])
    for k, v in [*got.items(), ("合计", every)]:
        print(f"{k:<9} {len(v)} 题：第 1 名 {sum(x == 1 for x in v)}，前 3 {sum(x <= 3 for x in v)}，前 5 {sum(x <= 5 for x in v)}，前 10 {sum(x <= 10 for x in v)}")
    print(f"没答案的 {len(warned)} 题里，{sum(w for _, w, _ in warned)} 题提示了偏弱或没有命中；有答案的 {len(every)} 题里有 {soft} 题也被提示（提示只说先读再下结论）")
    print("\n".join(miss + [f"{i} 没提示，前二 {f}" for i, w, f in warned if not w]))
