"""路由链上的几个缺陷，全部用内存假供应商走 RequestRouter，不联网。用法：python executor.py <编号>"""
import asyncio, json, sys
from collections.abc import AsyncIterator
import httpx
from coding.proxy.config.schema import FailoverConfig
from coding.proxy.routing.circuit_breaker import CircuitBreaker
from coding.proxy.routing.router import RequestRouter
from coding.proxy.routing.tier import VendorTier
from coding.proxy.vendors.base import BaseVendor, UsageInfo, VendorResponse

class V(BaseVendor):
    def __init__(self, name, send=None, stream=None):
        super().__init__("http://fake.invalid", 30000, FailoverConfig()); self.n, self.send, self.stream, self.calls = name, send, stream, 0
    def get_name(self): return self.n
    async def _prepare_request(self, body, headers): return body, headers
    async def send_message(self, body, headers): self.calls += 1; return await self.send(self, body)
    async def send_message_stream(self, body, headers):
        self.calls += 1
        async for c in self.stream(self, body): yield c
    async def close(self): pass

def http_error(status, content=b"", headers=None):
    req = httpx.Request("POST", "http://fake.invalid/v1/messages")
    return httpx.HTTPStatusError(f"{status}", request=req, response=httpx.Response(status, content=content, headers=headers, request=req))

def router(*vendors):
    return RequestRouter([VendorTier(vendor=v, circuit_breaker=CircuitBreaker(failure_threshold=2, recovery_timeout_seconds=300)) for v in vendors])

TOOL = {"model": "m", "max_tokens": 10, "messages": [{"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": "x"}]}]}
async def drain(r, body):
    out = []
    try:
        async for chunk, who in r.route_stream(body, {"authorization": "Bearer t"}): out.append((who, chunk[:40]))
    except Exception as e: out.append(("抛出", f"{type(e).__name__}: {e}"))
    return out

async def main(k):
    if k == "1":   # 流式、带 tool_result、首家回纯文本 400
        ok = V("second", stream=lambda s, b: _s(b"event: message_start\ndata: {}\n\n"))
        bad = V("first", stream=lambda s, b: _raise(http_error(400, b"Bad Request\n")))
        print(await drain(router(bad, ok), TOOL), "第二家调用", ok.calls)
    elif k == "1b":  # 结构化错误但 message 为 null
        ok = V("second", stream=lambda s, b: _s(b"event: message_start\ndata: {}\n\n"))
        bad = V("first", stream=lambda s, b: _raise(http_error(400, json.dumps({"type": "error", "error": {"message": None}}).encode(), {"content-type": "application/json"})))
        print(await drain(router(bad, ok), TOOL), "第二家调用", ok.calls)
    elif k == "2":  # 非流式成功不记成功：500、200 交替
        v = V("only", send=lambda s, b: _ret(VendorResponse(status_code=500, error_type="api_error", error_message="boom") if s.calls % 2 else VendorResponse(status_code=200, raw_body=b"{}")))
        r = router(v, V("second", send=lambda s, b: _ret(VendorResponse(status_code=200, raw_body=b"{}"))))
        r.tiers[0].circuit_breaker = CircuitBreaker(failure_threshold=3, recovery_timeout_seconds=300)
        for i in range(6):
            resp = await r.route_message({"model": "m", "messages": []}, {"authorization": "Bearer t"})
            print(f"  第 {i + 1} 次：首家{'回 500' if i % 2 == 0 else '回 200' if v.calls == i + 1 else '没被调用'}，首家熔断器 {r.tiers[0].circuit_breaker.state.value}")
    elif k == "3":  # 流发到一半断开
        async def broken(s, b): yield b"event: message_start\ndata: {\"type\":\"message_start\"}\n\n"; raise httpx.ReadError("cut")
        v1 = V("first", stream=broken); v2 = V("second", stream=lambda s, b: _s(b"event: message_start\ndata: {\"type\":\"message_start\"}\n\nevent: message_stop\ndata: {}\n\n"))
        out = await drain(router(v1, v2), {"model": "m", "messages": []}); print("  客户端收到", sum(1 for _, c in out if b"message_start" in (c if isinstance(c, bytes) else b"")), "个 message_start；来源顺序", [w for w, _ in out])
    elif k == "5":  # 真 BaseVendor.send_message 收到 429 空响应体
        from coding.proxy.config.schema import ZhipuConfig, FailoverConfig
        from coding.proxy.routing.model_mapper import ModelMapper
        from coding.proxy.vendors.kimi import KimiVendor
        from coding.proxy.config.schema import KimiConfig
        v = KimiVendor(KimiConfig(enabled=True, api_key="fake"), ModelMapper([]), FailoverConfig())
        v._get_client = lambda: httpx.AsyncClient(base_url="http://fake.invalid", transport=httpx.MockTransport(lambda req: httpx.Response(429, content=b"null", headers={"retry-after": "30", "content-type": "application/json"})))
        for body in (b"", b"null", b'{"error": null}', b'{"error": "slow down"}'):
            v._get_client = lambda body=body: httpx.AsyncClient(base_url="http://fake.invalid", transport=httpx.MockTransport(lambda req: httpx.Response(429, content=body, headers={"retry-after": "30", "content-type": "application/json"})))
            ok = V("second", send=lambda s, b: _ret(VendorResponse(status_code=200, raw_body=b"{}"))); r = router(v, ok)
            try: resp = await r.route_message({"model": "m", "messages": []}, {}); print("  响应体", body, "→ 客户端", resp.status_code, "第二家调用", ok.calls, "首家冷却剩余秒", round(r.tiers[0].rate_limit_remaining_seconds))
            except Exception as e: print("  响应体", body, "→ 抛出", type(e).__name__, e)
        return
        v = V("only", send=lambda s, b: _ret(VendorResponse(status_code=429)))
        try: print("  ", (await router(v).route_message({"model": "m", "messages": []}, {})).status_code)
        except Exception as e: print("  抛出", type(e).__name__, e)
    elif k == "6":  # 首家 500、末家熔断中
        down = V("last"); down.calls = 99; r = router(V("first", send=lambda s, b: _ret(VendorResponse(status_code=500, error_type="api_error", error_message="boom"))), down)
        for _ in range(3): r.tiers[1].record_failure()
        try: resp = await r.route_message({"model": "m", "messages": []}, {}); print("  客户端拿到", resp.status_code, resp.raw_body[:80])
        except Exception as e: print("  抛出", type(e).__name__, e)

async def _s(data): yield data
async def _raise(e): raise e; yield b""
async def _ret(x): return x
asyncio.run(main(sys.argv[1]))
