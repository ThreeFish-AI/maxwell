"""并行度存成 0：配置能不能过校验，第一个请求会不会一直等。"""
import asyncio
from coding.proxy.config.schema import ProxyConfig
from coding.proxy.vendors.concurrency import ModelConcurrencyController
cfg = ProxyConfig.model_validate({"vendors": [{"vendor": "zhipu", "enabled": True, "api_key": "fake", "concurrency": {"models": {"glm-5.1": 0}}}]})
c = ModelConcurrencyController(cfg.vendors[0].concurrency)
async def main():
    async def one():
        async with c.track("glm-5.1"): return "进去了"
    try: print("校验通过，上限", cfg.vendors[0].concurrency.get_limit("glm-5.1"), "；", await asyncio.wait_for(one(), 1))
    except TimeoutError: print("校验通过，上限", cfg.vendors[0].concurrency.get_limit("glm-5.1"), "；没有在途请求，等了 1 秒仍没进去")
asyncio.run(main())
