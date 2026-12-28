"""缓存 token 会不会算两遍钱：OpenAI 透传口径，用默认价格表里的 gpt-5.4。"""
import coding.proxy.native_api.extractors  # noqa: F401  触发注册
from coding.proxy.config.defaults import packaged_defaults_raw
from coding.proxy.config.schema import ModelPricingEntry
from coding.proxy.native_api.usage_registry import extract_usage
from coding.proxy.pricing import PricingTable
entries = [ModelPricingEntry.model_validate(e) for e in packaged_defaults_raw()["pricing"]]
row = next(e for e in entries if "gpt-5.4" in e.model)
r = extract_usage("openai", "chat", {"id": "x", "model": row.model, "usage": {"prompt_tokens": 100000, "completion_tokens": 0, "total_tokens": 100000, "prompt_tokens_details": {"cached_tokens": 90000}}}, 200)
t = PricingTable(entries)
print("记下来的：input", r.input_tokens, "cache_read", r.cache_read_tokens)
f = lambda i, c: t.compute_cost(row.vendor, row.model, i, 0, 0, c)
print("现在算出", f(r.input_tokens, r.cache_read_tokens).format(4), "；减掉缓存应为", f(r.input_tokens - r.cache_read_tokens, r.cache_read_tokens).format(4))
