"""两个请求并发走 Antigravity 标准模式，取 token 时会让出控制权：看实际请求地址里的模型名有没有串。"""
import asyncio, httpx
from coding.proxy.config.schema import AntigravityConfig, FailoverConfig, ModelMappingRule
from coding.proxy.routing.model_mapper import ModelMapper
from coding.proxy.vendors.antigravity import AntigravityVendor
rules = [ModelMappingRule(pattern="claude-opus-*", target="opus-upstream", vendors=["antigravity"]), ModelMappingRule(pattern="claude-haiku-*", target="haiku-upstream", vendors=["antigravity"])]
v = AntigravityVendor(AntigravityConfig(enabled=True), FailoverConfig(), ModelMapper(rules))
async def token(): await asyncio.sleep(0.01); return "fake"
v._token_manager.get_token = token; v._project_id_discovery_attempted = True
if hasattr(v, "_discover_project_id"):
    async def none(*a, **k): return ""
    v._discover_project_id = none
def reply(req):
    print("  发往", req.url.path, "，正文第一句：", __import__("json").loads(req.content)["contents"][0]["parts"][0]["text"])
    return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "ok"}], "role": "model"}, "finishReason": "STOP"}]})
v._client = httpx.AsyncClient(transport=httpx.MockTransport(reply), base_url="https://example.invalid")
v._get_client = lambda: v._client
ask = lambda m: v.send_message({"model": m, "max_tokens": 5, "messages": [{"role": "user", "content": "我要 " + m}]}, {})
async def main():
    print("一前一后："); await ask("claude-opus-4-6"); await ask("claude-haiku-4-5")
    print("同时："); r = await asyncio.gather(ask("claude-opus-4-6"), ask("claude-haiku-4-5")); print("  记账模型", [x.model_served for x in r])
asyncio.run(main())
