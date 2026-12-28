"""并行度存成 0 会不会让请求永远排队；两个接口该回 400 却回 500；加新客户端类别会不会被 422 拒。只用内存里的 app，不起服务。"""
import asyncio
from fastapi.testclient import TestClient
from coding.proxy.config.schema import ProxyConfig
from coding.proxy.server.app import create_app
from coding.proxy.vendors.concurrency import ModelConcurrencyController
async def slot(limit):
    c = ModelConcurrencyController({"m": limit}, default=3) if "default" in ModelConcurrencyController.__init__.__code__.co_varnames else None
    return c
import inspect; print(inspect.signature(ModelConcurrencyController.__init__))
print([n for n in dir(ModelConcurrencyController) if not n.startswith("__")])
app = create_app(ProxyConfig.model_validate({"vendors": [{"vendor": "zhipu", "enabled": True, "api_key": "fake"}]}))
with TestClient(app, base_url="http://127.0.0.1", raise_server_exceptions=False) as c:
    for m, p, b in (("PUT", "/api/concurrency", []), ("PUT", "/api/session-vendor", {"session_key": None})):
        r = c.request(m, p, json=b); print(m, p, b, "→", r.status_code, r.text[:90])
