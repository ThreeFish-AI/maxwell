"""逐条复现 executor 里可疑的地方。只用仓库里的真类，供应商是假的，不联网。"""
import asyncio, json, logging, sys
import httpx
from coding.proxy.routing.circuit_breaker import CircuitBreaker
from coding.proxy.routing.quota_guard import QuotaGuard
from coding.proxy.routing.router import RequestRouter
from coding.proxy.routing.tier import VendorTier
from coding.proxy.config.resiliency import FailoverConfig
from coding.proxy.vendors.base import BaseVendor, UsageInfo, VendorCapabilities, VendorResponse
from coding.proxy.vendors.token_manager import TokenAcquireError
logging.disable(logging.CRITICAL)

class V(BaseVendor):
    def __init__(self, name, *, resp=None, exc=None, chunks=(), after=None):
        super().__init__("http://127.0.0.1:1", 1000, FailoverConfig()); self.n, self.resp, self.exc, self.chunks, self.after, self.calls = name, resp, exc, chunks, after, 0
    def get_name(self): return self.n
    def get_capabilities(self): return VendorCapabilities()
    async def _prepare_request(self, b, h): return b, h
    async def send_message(self, b, h):
        self.calls += 1
        if self.exc: raise self.exc
        return self.resp
    async def send_message_stream(self, b, h):
        self.calls += 1
        if self.exc: raise self.exc
        for c in self.chunks: yield c
        if self.after: raise self.after

def http(status, content, headers=None):
    q = httpx.Request("POST", "http://x"); return httpx.HTTPStatusError(f"{status}", request=q, response=httpx.Response(status, content=content, headers=headers, request=q))
START = b'event: message_start\ndata: {"type":"message_start","message":{"model":"m","usage":{"input_tokens":5}}}\n\n'
DELTA = b'event: content_block_delta\ndata: {"type":"content_block_delta","index":0,"delta":{"type":"text_delta","text":"half"}}\n\n'
STOP = b'event: message_stop\ndata: {"type":"message_stop"}\n\n'
OK = VendorResponse(status_code=200, raw_body=b"{}", usage=UsageInfo(input_tokens=1000, output_tokens=500, cache_read_tokens=8500))
TOOL = {"model": "claude-x", "messages": [{"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t", "content": "r"}]}]}
BODY = {"model": "claude-x", "messages": [{"role": "user", "content": "hi"}]}
async def drain(r, body):
    out = []
    async for c, name in r.route_stream(body, {}): out.append((name, c))
    return out
async def attempt(coro):
    try: return "返回", await coro
    except BaseException as e: return "抛出", f"{type(e).__name__}: {e}"


async def main():
    print("A. 对端直接断开（RemoteProtocolError），最后一家熔断中")
    cb = CircuitBreaker(failure_threshold=1); cb.record_failure()
    print("  ", await attempt(drain(RequestRouter([VendorTier(V("a", exc=httpx.RemoteProtocolError("Server disconnected")), CircuitBreaker()), VendorTier(V("b", chunks=(START,)), cb)]), BODY)))
    print("B. 结构错误的两种写法，下一家被调用几次")
    for m in ("messages: `tool_result` blocks can only be in `user` messages", "messages: tool_result blocks can only be in user messages"):
        a, b = V("a", exc=http(400, json.dumps({"error": {"type": "invalid_request_error", "message": m}}).encode())), V("b", chunks=(START,))
        x = await attempt(drain(RequestRouter([VendorTier(a, CircuitBreaker()), VendorTier(b)]), BODY)); print("  ", m, "->", x[0], "下一家", b.calls, "次")
    print("C. 智谱的额度文案，配额守卫切不切")
    for m in ("已达到 5 小时的使用上限。您的限额将在 2026-12-27 10:00:00 重置。", "quota exceeded"):
        qs = QuotaGuard(enabled=True); a, b = V("zhipu", exc=http(429, json.dumps({"error": {"code": "1308", "message": m}}, ensure_ascii=False).encode())), V("b", chunks=(START,))
        await attempt(drain(RequestRouter([VendorTier(a, CircuitBreaker(), qs), VendorTier(b)]), BODY)); print("  ", m[:16], "->", qs._state.value)
    print("D. 流式：客户端自己的消息结构错，算不算供应商的失败")
    cb = CircuitBreaker(failure_threshold=3); a = V("a", exc=http(400, json.dumps({"error": {"type": "invalid_request_error", "message": "messages must alternate"}}).encode())); b = V("b", chunks=(START,))
    r = RequestRouter([VendorTier(a, cb), VendorTier(b)])
    for _ in range(3): x = await attempt(drain(r, BODY))
    print("  ", x[0], "三次之后第一家熔断器：", cb.state.value, "第二家被调用", b.calls, "次")
asyncio.run(main())
