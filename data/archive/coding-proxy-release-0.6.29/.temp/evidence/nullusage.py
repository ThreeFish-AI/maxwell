"""usageMetadata 为 null 时，两版各怎么样。"""
import asyncio, importlib, inspect, json, sys, pkgutil
import coding.proxy as cp
found = {}
for m in pkgutil.walk_packages(cp.__path__, "coding.proxy."):
    if "gemini" not in m.name and "antigravity" not in m.name:
        continue
    try:
        mod = importlib.import_module(m.name)
    except Exception as e:
        continue
    for n in ("extract_usage", "adapt_sse_stream"):
        f = getattr(mod, n, None)
        if f and f.__module__ == m.name:
            found[n] = f
            print(n, m.name, inspect.signature(f))
body = {"candidates": [{"content": {"role": "model", "parts": [{"text": "hi"}]}, "finishReason": "STOP"}], "usageMetadata": None}
try:
    print("extract_usage ->", found["extract_usage"](body))
except Exception as e:
    print("extract_usage 抛", type(e).__name__, e)
async def src():
    yield ("data: " + json.dumps(body) + "\n\n").encode()
async def main():
    f = found["adapt_sse_stream"]
    try:
        out = []
        async for c in f(src(), "claude-x"):
            out.append(c)
        print("adapt_sse_stream ->", len(out), "段，正常")
    except Exception as e:
        print("adapt_sse_stream 抛", type(e).__name__, e)
asyncio.run(main())
