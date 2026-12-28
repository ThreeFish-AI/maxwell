"""11 个缺陷改对了没有。每条断言「改对以后该是什么样」，外加同类情形和「改过头」的反例。
在 coding-proxy 的根目录、用它自己的环境跑：bash box.sh .venv/bin/python probe.py [编号...]。不联网，HOME 是临时的。约 5 秒。"""
import asyncio, json, logging, logging.config, os, pathlib, sqlite3, sys, tempfile, time

TMP = pathlib.Path(tempfile.mkdtemp()); os.environ["CODING_PROXY_HOME"] = str(TMP / "home"); os.chdir(TMP)
for k in [k for k in os.environ if k.endswith("_API_KEY") or k.endswith("_BASE_URL") or k.startswith("GOOG")]: del os.environ[k]
import httpx
from coding.proxy.config.schema import AntigravityConfig, CopilotConfig, FailoverConfig, KimiConfig, ModelMappingRule, ProxyConfig
from coding.proxy.model.vendor import NoCompatibleVendorError
from coding.proxy.routing.circuit_breaker import CircuitBreaker
from coding.proxy.routing.model_mapper import ModelMapper
from coding.proxy.routing.quota_guard import QuotaGuard
from coding.proxy.routing.router import RequestRouter
from coding.proxy.routing.tier import VendorTier
from coding.proxy.vendors.base import BaseVendor, UsageInfo, VendorResponse

logging.disable(logging.CRITICAL); bad = []
START, STOP = b'event: message_start\ndata: {"type":"message_start","message":{"id":"m1","usage":{"input_tokens":3}}}\n\n', b'event: message_stop\ndata: {"type":"message_stop"}\n\n'
OPUS, HAIKU = "claude-opus-4-6", "claude-haiku-4-5"


def ok(cond, what, detail=""):
    print(("通过  " if cond else "不通过  ") + what + ("" if cond or detail == "" else f"\n        实际：{detail}"), flush=True)
    if not cond: bad.append(what)


async def tried(aw):
    """等一个协程，抛了就把异常当结果。"""
    try: return await aw
    except Exception as e: return e


def call(fn, *a, **k):
    try: return fn(*a, **k)
    except Exception as e: return e


def mock(reply, base="https://up.invalid"):
    return httpx.AsyncClient(transport=httpx.MockTransport(reply), base_url=base)


class V(BaseVendor):
    """假供应商。send(vendor, body) 回响应或抛错；chunks 逐块吐，碰到异常就抛。"""
    def __init__(self, name, send=None, chunks=()):
        super().__init__("http://fake.invalid", 30000, FailoverConfig()); self.n, self.send, self.chunks, self.calls = name, send, chunks, 0
    def get_name(self): return self.n
    async def _prepare_request(self, body, headers): return body, headers
    async def send_message(self, body, headers):
        self.calls += 1; r = self.send(self, body)
        if isinstance(r, Exception): raise r
        return r
    async def send_message_stream(self, body, headers):
        self.calls += 1
        for c in self.chunks:
            if isinstance(c, Exception): raise c
            yield c
    async def close(self): pass


def router(*vendors, threshold=3, **quota):
    return RequestRouter([VendorTier(vendor=v, circuit_breaker=CircuitBreaker(failure_threshold=threshold, recovery_timeout_seconds=300), **{k: QuotaGuard(enabled=True, token_budget=10**6) for k in quota}) for v in vendors])


def shut(r, i):
    """把第 i 家熔断。"""
    while r.tiers[i].circuit_breaker.can_execute(): r.tiers[i].record_failure()
    return r


def fails(r, i=0): return r.tiers[i].circuit_breaker.get_info()["failure_count"]
def good(body=b'{"ok":1}', **usage): return VendorResponse(status_code=200, raw_body=body, usage=UsageInfo(**usage))
def err(status, message="boom", **k): return VendorResponse(status_code=status, error_type="api_error", error_message=message, raw_body=b'{"error":{"type":"api_error","message":"boom"}}', **k)
def http_error(status, content, **headers):
    req = httpx.Request("POST", "http://fake.invalid/v1/messages")
    return httpx.HTTPStatusError(str(status), request=req, response=httpx.Response(status, content=content, headers=headers, request=req))


BODY = {"model": "m", "max_tokens": 5, "messages": [{"role": "user", "content": "hi"}]}
TOOL = {"model": "m", "max_tokens": 5, "messages": [{"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": "x"}]}]}


async def drain(r, body=BODY):
    """→ (客户端收到的块, 各块来自哪家, 最后抛的错)"""
    out, who = [], []
    try:
        async for c, w in r.route_stream(body, {}): out.append(c); who.append(w)
    except Exception as e: return out, who, e
    return out, who, None


# ── 1 并发的请求各用各的模型 ──

async def d1():
    rules = [ModelMappingRule(pattern=f"claude-{x}-*", target=f"{x}-up", vendors=["antigravity"]) for x in ("opus", "haiku")]
    sse = b'data: {"candidates":[{"content":{"parts":[{"text":"ok"}],"role":"model"},"finishReason":"STOP"}]}\n\n'
    for mode, cfg in (("标准模式", {}), ("v1internal 模式", {"base_url": "https://up.invalid/v1internal", "project_id": "p"})):
        seen = []; v = AntigravityVendor(AntigravityConfig(enabled=True, **cfg), FailoverConfig(), ModelMapper(rules))
        async def token(): await asyncio.sleep(0.01); return "fake"
        async def none(*a, **k): return ""
        def reply(req):
            b = json.loads(req.content); inner = b.get("request", b); seen.append((inner["contents"][0]["parts"][0]["text"], b.get("model") or req.url.path))
            return httpx.Response(200, content=sse, headers={"content-type": "text/event-stream"}) if "stream" in str(req.url) else httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "ok"}], "role": "model"}, "finishReason": "STOP"}]})
        v._token_manager.get_token = token; v._discover_project_id = none; v._client = mock(reply); v._get_client = lambda v=v: v._client
        ask = lambda m: {"model": m, "max_tokens": 5, "messages": [{"role": "user", "content": m}]}
        async def stream(m): return [c async for c in v.send_message_stream(ask(m), {})]
        rs = await asyncio.gather(v.send_message(ask(OPUS), {}), v.send_message(ask(HAIKU), {}))
        right = lambda: len(seen) == 2 and all(("opus" in said) == ("opus-up" in to) for said, to in seen)
        ok(right(), f"Antigravity {mode}：opus、haiku 同时来，各发给各的模型", seen)
        ok([r.model_served for r in rs] == ["opus-up", "haiku-up"], f"Antigravity {mode}：账也各记各的模型", [r.model_served for r in rs])
        seen.clear(); await asyncio.gather(stream(OPUS), stream(HAIKU)); ok(right(), f"Antigravity {mode}：流式同时来，也各发给各的模型", seen)
        d = v.get_diagnostics(); ok(d.get("requested_model") in (OPUS, HAIKU) and d.get("resolved_model") in ("opus-up", "haiku-up"), f"Antigravity {mode}：诊断里照样报最近一次的模型", d)


async def d1b():
    """Copilot 说「模型不支持」会刷新目录重试。重试前、报错前各插进来一条 haiku。"""
    for streaming in (False, True):
        for hopeless in (False, True):
            name = "Copilot " + ("流式" if streaming else "非流式"); n = 0; seen = []; started, go = [asyncio.Event() for _ in range(3)], [asyncio.Event() for _ in range(3)]
            v = CopilotVendor(CopilotConfig(enabled=True, github_token="fake"), FailoverConfig())
            async def token(): return "fake"
            async def reply(req):
                nonlocal n
                if req.url.path.endswith("/models"): return httpx.Response(200, json={"data": [{"id": "claude-opus-4.6"}, {"id": "claude-haiku-4.5"}]})
                b = json.loads(req.content); said = json.dumps(b["messages"], ensure_ascii=False); seen.append(("opus" if "opus" in said else "haiku", b["model"]))
                if "opus" in said:
                    i, n = n, n + 1; started[min(i, 2)].set(); await go[min(i, 2)].wait()
                    if i == 0 or hopeless: return httpx.Response(400, json={"error": {"code": "model_not_supported", "message": "no"}})
                if b.get("stream"): return httpx.Response(200, content=b'data: {"id":"c","choices":[{"delta":{"content":"ok"},"finish_reason":"stop"}]}\n\ndata: [DONE]\n\n', headers={"content-type": "text/event-stream"})
                return httpx.Response(200, json={"id": "c", "model": b["model"], "choices": [{"message": {"role": "assistant", "content": "ok"}, "finish_reason": "stop"}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}})
            v._token_manager.get_token = token; v._client = mock(reply); v._get_client = lambda v=v: v._client; go[2].set()
            async def ask(m):
                b = {"model": m, "max_tokens": 5, "stream": streaming, "messages": [{"role": "user", "content": m}]}
                return [c async for c in v.send_message_stream(b, {})] if streaming else await v.send_message(b, {})
            t = asyncio.create_task(tried(ask(OPUS)))
            for i in (0, 1):
                await asyncio.wait_for(started[i].wait(), 5); await ask(HAIKU); go[i].set()
            r = await asyncio.wait_for(t, 5); mine = [m for who, m in seen if who == "opus"]
            if not hopeless: ok(mine == ["claude-opus-4.6"] * 2, f"{name}：opus 刷新目录重试时，还是 opus", mine); continue
            raw = r.response.content if isinstance(r, httpx.HTTPStatusError) else getattr(r, "raw_body", b"{}"); d = json.loads(raw).get("error", {}).get("details", {})
            ok(d.get("requested_model") == OPUS and all("opus" in d.get(k, "") for k in ("normalized_model", "resolved_model")), f"{name}：重试还不行，报错里写的是 opus 自己的模型", d or repr(r))


# ── 2 已经发出过数据，就不再换下一家 ──

async def d2():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from coding.proxy.server.routes import register_core_routes
    for what, e in (("连接断了", httpx.ReadError("cut")), ("对方没发完就关了", httpx.RemoteProtocolError("peer closed connection")), ("超时", httpx.ReadTimeout("slow")), ("没料到的错", RuntimeError("x")), ("HTTP 错误", http_error(529, b"{}"))):
        a, b = V("first", chunks=(START, e)), V("second", chunks=(START, STOP)); r = router(a, b); out, who, got = await drain(r)
        ok(b.calls == 0 and out == [START] and got is e, f"流播到一半{what}：不接着播下一家，把错误抛出来", f"第二家调用 {b.calls} 次，收到 {len(out)} 块，抛出 {got!r}")
        ok(fails(r) == 1, f"流播到一半{what}：首家照样记一次失败", fails(r))
    a, b = V("first", chunks=(START, httpx.ReadError("cut"))), V("second", chunks=(START, STOP)); app = FastAPI(); register_core_routes(app, router(a, b))
    with TestClient(app) as c: text = c.post("/v1/messages", json={**BODY, "stream": True}).text
    ok(text.count("event: message_start") == 1 and "event: error" in text and text.rstrip().rsplit("event: ", 1)[-1].startswith("error"), "客户端只看到一个 message_start，最后收到 event: error", text[-200:])
    a, b = V("first", chunks=(httpx.ConnectError("no"),)), V("second", chunks=(START, STOP)); out, who, got = await drain(router(a, b))
    ok(out == [START, STOP] and set(who) == {"second"} and got is None, "一个字都没发出去就断了，照旧换下一家", (who, got))


# ── 3 缓存的 token 只算一遍 ──

async def d3():
    import coding.proxy.native_api.extractors  # noqa: F401  触发注册
    from coding.proxy.antigravity_gateway.envelope import V1InternalStreamAccumulator, extract_v1internal_usage
    from coding.proxy.native_api.usage_registry import StreamingUsageAccumulator, extract_usage
    from coding.proxy.routing.usage_parser import build_usage_evidence_records, parse_usage_from_chunk
    from coding.proxy.streaming.anthropic_compat import normalize_anthropic_compatible_stream
    chat = lambda p, c: {"prompt_tokens": p, "completion_tokens": 2, "total_tokens": p + 2, "prompt_tokens_details": {"cached_tokens": c}}
    resp = lambda p, c: {"input_tokens": p, "output_tokens": 2, "total_tokens": p + 2, "input_tokens_details": {"cached_tokens": c}}
    gem = lambda p, c: {"promptTokenCount": p, "candidatesTokenCount": 2, "totalTokenCount": p + 2, **({"cachedContentTokenCount": c} if c is not None else {})}
    pair = lambda r: (r.input_tokens, r.cache_read_tokens)
    once = {"OpenAI chat": lambda p, c: extract_usage("openai", "chat", {"usage": chat(p, c)}, 200), "OpenAI completion": lambda p, c: extract_usage("openai", "completion", {"usage": chat(p, c)}, 200),
            "OpenAI responses": lambda p, c: extract_usage("openai", "responses", {"usage": resp(p, c)}, 200), "Gemini": lambda p, c: extract_usage("gemini", "generate_content", {"usageMetadata": gem(p, c)}, 200),
            "Antigravity 透传": lambda p, c: extract_v1internal_usage({"response": {"usageMetadata": gem(p, c)}}), "兜底扫描 Gemini 写法": lambda p, c: extract_usage("gemini", "new_op", {"usageMetadata": gem(p, c)}, 200),
            "兜底扫描 OpenAI 写法": lambda p, c: extract_usage("openai", "new_op", {"usage": {"prompt_tokens": p, "completion_tokens": 2, "cached_tokens": c}}, 200)}
    for name, f in once.items():
        got = [pair(f(100, 60)), pair(f(100, 0)), pair(f(100, 100)), pair(f(100, 120))]
        ok(got == [(40, 60), (100, 0), (0, 100), (0, 120)], f"{name}：输入减掉缓存，减成负数就算 0", got)
        r = f(100, 60); raw = r.raw_usage; ok(100 in raw.values() and r.output_tokens == 2, f"{name}：原始用量一个数都不动", raw)
    line = lambda d: b"data: " + json.dumps(d).encode() + b"\n\n"
    def sse(kind):
        def run(frames):
            acc = V1InternalStreamAccumulator() if kind == "agy" else StreamingUsageAccumulator()
            for p, c in frames: acc.feed(line({"response": {"usageMetadata": gem(p, c)}} if kind == "agy" else {"usageMetadata": gem(p, c)} if kind == "gemini" else {"id": "x", "usage": chat(p, c) if c is not None else {"prompt_tokens": p, "completion_tokens": 2}}))
            r, ev = acc.finalize(vendor="v", model_served="m"); return pair(r), ev
        return run
    cases = {"每帧都带缓存": ([(100, 60)] * 3, (40, 60)), "先带后不带": ([(100, 60), (100, None)], (40, 60)), "先不带后带": ([(100, None), (100, 60)], (40, 60)), "后来全是缓存": ([(100, None), (100, 100)], (0, 100)), "输入涨了": ([(100, 60), (120, 60)], (60, 60)), "没有缓存": ([(100, None)], (100, 0))}
    for kind, name in (("agy", "Antigravity 透传流式"), ("gemini", "Gemini 流式"), ("openai", "OpenAI 流式")):
        got = {k: sse(kind)(frames)[0] for k, (frames, _) in cases.items()}; ok(all(got[k] == want for k, (_, want) in cases.items()), f"{name}：六种帧序都只算一遍", {k: (got[k], "该是", want) for k, (_, want) in cases.items() if got[k] != want})
        ev = sse(kind)([(100, 60)])[1]; ok(ev and '100' in ev[0]["raw_usage_json"] and ev[0]["parsed_input_tokens"] == 40 and ev[0]["parsed_cache_read_tokens"] == 60, f"{name}：凭据里原始用量不动，解析出来的数跟账一致", ev[:1])
    async def up(cached):
        yield b'data: {"id":"c","model":"m","choices":[{"delta":{"content":"hi"},"finish_reason":null}]}\n\n'
        yield line({"choices": [{"delta": {}, "finish_reason": "stop"}], "usage": chat(100, cached)}); yield b"data: [DONE]\n\n"
    full = [c async for c in normalize_anthropic_compatible_stream(up(100), model="m")]; u = {}; parse_usage_from_chunk(b"".join(full), u); ok((u.get("input_tokens", 0), u.get("cache_read_tokens")) == (0, 100), "Copilot 流式：全部命中缓存时，输入记 0", (u.get("input_tokens"), u.get("cache_read_tokens")))
    out = b"".join([c async for c in normalize_anthropic_compatible_stream(up(60), model="m")]); u = {}; parse_usage_from_chunk(out, u)
    delta = next(json.loads(x[6:]) for x in out.decode().splitlines() if x.startswith("data: ") and "message_delta" in x)["usage"]
    ok((delta.get("input_tokens"), delta.get("cache_read_input_tokens")) == (40, 60), "Copilot 流式：给客户端的用量里，输入不含缓存", delta); ok((u.get("input_tokens"), u.get("cache_read_tokens")) == (40, 60), "Copilot 流式：记账也只算一遍", {k: v for k, v in u.items() if k != "_usage_evidence"})
    an = {"input_tokens": 100, "output_tokens": 2, "cache_read_input_tokens": 60, "cache_creation_input_tokens": 7}; u = {}
    parse_usage_from_chunk(line({"type": "message_start", "message": {"id": "m", "usage": an}}), u); parse_usage_from_chunk(line({"type": "message_delta", "usage": an}), u)
    got = [pair(extract_usage("anthropic", "messages", {"usage": an}, 200)), pair(extract_usage("zhipu", "new_op", {"usage": an}, 200)), (u["input_tokens"], u["cache_read_tokens"])]
    ok(got == [(100, 60)] * 3, "Anthropic 口径本来就不含缓存，一个都不许减", got)


# ── 4 流式语义拒绝，报错里没有 message ──

async def d4():
    j = {"content-type": "application/json"}
    for what, e in (("纯文本", http_error(400, b"Bad Request\n")), ("空响应体", http_error(400, b"")), ("message 是 null", http_error(400, b'{"error":{"type":"invalid_request_error","message":null}}', **j)), ("没有 message", http_error(400, b'{"error":{"type":"invalid_request_error"}}', **j)), ("error 是 null", http_error(400, b'{"error":null}', **j))):
        a, b = V("first", chunks=(e,)), V("second", chunks=(START, STOP)); r = router(a, b); out, who, got = await drain(r, TOOL)
        ok(out == [START, STOP] and got is None, f"流式 400，{what}：照样试第二家", f"第二家调用 {b.calls} 次，抛出 {got!r}")
        if what not in ("error 是 null", "空响应体"): ok(fails(r) == 0, f"流式 400，{what}：是请求格式的问题，不算首家失败", fails(r))


# ── 5 非流式成功要记成功 ──

async def d5():
    a = V("first", send=lambda s, b: err(500) if s.calls % 2 else good()); r = router(a, V("second", send=lambda s, b: good()))
    for _ in range(8): await r.route_message(BODY, {})
    ok(a.calls == 8 and r.tiers[0].circuit_breaker.state.value == "closed", "500 和 200 交替，阈值 3：首家不熔断", f"8 次里首家只被调用 {a.calls} 次，熔断器 {r.tiers[0].circuit_breaker.state.value}")
    r = router(V("only", send=lambda s, b: good(input_tokens=3, output_tokens=5, cache_creation_tokens=7, cache_read_tokens=11)), quota_guard=1, weekly_quota_guard=1); await r.route_message(BODY, {})
    got = [g.get_info()["window_usage_tokens"] for g in (r.tiers[0].quota_guard, r.tiers[0].weekly_quota_guard)]; ok(got == [26, 26], "配额窗口记上四类 token 的和，跟流式一样", got)
    a = V("first", send=lambda s, b: good(b'{"mine":1}', input_tokens=3, output_tokens=None, cache_creation_tokens=None, cache_read_tokens=None)); b = V("second", send=lambda s, b: good()); r = router(a, b, quota_guard=1); got = await tried(r.route_message(BODY, {}))
    ok(getattr(got, "raw_body", b"") == b'{"mine":1}' and b.calls == 0 and fails(r) == 0, "用量里有 null 的 200，照样原样交给客户端，不去试第二家", f"{got!r:.120}，第二家调用 {b.calls} 次")
    r = router(V("only", send=lambda s, b: err(404)), threshold=3); r.tiers[0].record_failure(); await r.route_message(BODY, {}); ok(fails(r) == 1, "404 不算成功，不清零失败次数", fails(r))


# ── 6、7、10 配置 ──

def fresh():
    """换一个全新的配置目录，返回 (放旧 YAML 的路径, 起好的配置服务)。"""
    from coding.proxy.config.importer import ensure_store_ready
    from coding.proxy.config.service import ConfigService
    home = pathlib.Path(tempfile.mkdtemp(dir=TMP)) / "home"; os.environ["CODING_PROXY_HOME"] = str(home); ensure_store_ready(); return ConfigService()


def save(s, section, value):
    return call(s.apply_changes, {"revisions": {section: s.revision(section)}, "sections": {section: value}}, actor="cli", allow_bootstrap=True, allow_env_any=True)


def poke(old, new):
    """绕过保存校验，直接改库里存着的字，模拟升级前就存进去的坏值。"""
    from coding.proxy.config.home import config_db_path
    with sqlite3.connect(config_db_path()) as c: n = c.execute("update config_section set data = replace(data, ?, ?) where instr(data, ?) > 0", (old, new, old)).rowcount
    if n != 1: raise SystemExit(f"环境问题：没找到要改的存量值 {old}")


def started():
    """像 start 那样读配置、装日志。返回 (配置, 日志级别, 装日志的结果)。"""
    from coding.proxy.config.importer import boot
    from coding.proxy.logging import build_log_config
    from coding.proxy.server.generations import bootstrap_settings
    b = boot(None); level = bootstrap_settings(b)[1].level; return b.resolved, level, call(logging.config.dictConfig, build_log_config(level))


async def through(cfg, model="glm-5.1"):
    """这份配置下，一条请求多久能拿到槽位。"""
    from coding.proxy.vendors.concurrency import ModelConcurrencyController
    c = ModelConcurrencyController(next(v for v in cfg.vendors if v.vendor == "zhipu").concurrency)
    async def one():
        async with c.track(model): return True
    return await tried(asyncio.wait_for(one(), 0.5))


async def d6():
    s = fresh(); from coding.proxy.config.service import ConfigValidationError, boundary_errors
    def vendors(limit, **k): return [v if v["vendor"] != "zhipu" else {**v, "concurrency": {"default": 3, "models": {"glm-5.1": limit}}, **k} for v in s.view()["values"]["vendors"]]
    got = {n: save(s, "vendors", vendors(n)) for n in (0, -1, 21, 1.5, "x", None)}
    ok(all(isinstance(e, ConfigValidationError) for e in got.values()), "模型并行度只收 1 到 20 的整数：0、-1、21、1.5、文字、null 都不让存", {n: type(e).__name__ for n, e in got.items() if not isinstance(e, ConfigValidationError)})
    e = got[0]; ok(isinstance(e, ConfigValidationError) and any(x["loc"][-2:] == ["models", "glm-5.1"] for x in e.errors), "报错指得出是哪个模型", getattr(e, "errors", e))
    got = {n: save(s, "vendors", vendors(n)) for n in (1, 20, 7)}; ok(not any(isinstance(e, Exception) for e in got.values()), "1、20、7 照存", got)
    for was in ("0", "50"):
        poke('"glm-5.1": 7', f'"glm-5.1": {was}'); r, *_ = started()
        ok(r.config is not None and r.mode == "store" and await through(r.config) is True, f"以前存进去的 {was}：服务照样起得来，请求排得上", f"{r.mode} {r.errors}" if r.config is None else "一条在途请求都没有，等了 0.5 秒拿不到槽位")
        cur = s.view()["values"]["vendors"]; new = [{**v, "timeout_ms": 1234567 + int(was)} if v["vendor"] == "zhipu" else v for v in cur]; e = save(s, "vendors", new)
        ok(not isinstance(e, Exception), f"以前存进去的 {was} 没动它时，不挡着改别的字段", getattr(e, "errors", e)); save(s, "vendors", vendors(7))


async def d7():
    s = fresh(); from coding.proxy.config.server import LoggingConfig
    from coding.proxy.config.service import ConfigValidationError
    for given, want in (("info", "INFO"), ("Debug", "DEBUG"), ("WARNING", "WARNING")):
        e = save(s, "logging", {"level": given}); _, level, set_up = started()
        ok(not isinstance(e, Exception) and level == want and set_up is None, f"日志级别存 {given}：能存，按 {want} 生效，日志装得起来", f"{e!r:.80}；{level}；{set_up!r}")
    for given in ("verbose", "", 10):
        e = save(s, "logging", {"level": given}); ok(isinstance(e, ConfigValidationError) and any("level" in x["loc"] for x in e.errors), f"日志级别存 {given!r}：不让存，指得出是 level", f"{e!r:.100}")
    save(s, "logging", {"level": "ERROR"}); poke("ERROR", "verbose"); r, level, set_up = started()
    ok(r.config is not None and r.mode == "store" and set_up is None and level == "INFO", "以前存进去的非法级别：照样起得来，按 INFO", f"{r.mode} {level} {set_up!r}")
    poke('"verbose"', '{"$tmpl": "${CP_LEVEL}"}'); os.environ.pop("CP_LEVEL", None); r, level, set_up = started(); ok(r.config is not None and level == "INFO" and set_up is None, "写成 ${环境变量} 而变量没设：照样起得来，按 INFO", f"{r.mode} {level!r} {set_up!r}")
    os.environ["CP_LEVEL"] = "debug"; r, level, set_up = started(); ok(level == "DEBUG" and set_up is None, "写成 ${环境变量}，变量是小写 debug：按 DEBUG", f"{level!r} {set_up!r}")
    ok(call(lambda: LoggingConfig(level="WARN").level) in ("WARN", "WARNING"), "WARN 本来就能用，别掉回 INFO", call(lambda: LoggingConfig(level="WARN").level))
    ok(call(lambda: LoggingConfig(level="info").level) == "INFO", "读进来就归一，看板和日志看到的是同一个写法", call(lambda: LoggingConfig(level="info").level))


async def d10():
    from coding.proxy.config.importer import boot
    from coding.proxy.config.loader import load_config
    os.environ["CODING_PROXY_HOME"] = str(TMP / "h10"); f = TMP / "c.yaml"; f.write_text("{}\n"); base = load_config(f); f.write_text("server:\n  port: 4001\n"); assert load_config(f) != base
    broken = {}
    for k in [*ProxyConfig.model_fields, "anthropic", "zhipu"]:
        if k == "tiers": continue
        f.write_text(f"{k}:\n"); c = call(load_config, f)
        if c != base: broken[k] = type(c).__name__
    ok(not broken, "YAML 里任何一个顶层字段留空，都当作没写", broken)
    f.write_text("tiers:\n"); ok(call(lambda: load_config(f).tiers) is None, "tiers 留空照旧是「按 vendors 的顺序」，别一起当成没写", call(lambda: load_config(f).tiers))
    f.write_text("vendors: []\npricing: []\n"); c = call(load_config, f); ok(getattr(c, "vendors", 0) == [] and c.pricing == [], "写成空列表是真要清空，不是留空", f"{c!r:.80}")
    f.write_text("server:\n  port: 4001\npricing:\n"); c = call(load_config, f); ok(getattr(c, "pricing", None) == base.pricing and c.server.port == 4001, "旁边别的字段照样生效", f"{c!r:.80}")
    home = TMP / "h10b"; home.mkdir(); os.environ["CODING_PROXY_HOME"] = str(home); (home / "config.yaml").write_text("pricing:\nvendors:\nmodel_mapping:\nserver:\n  port: 4001\n"); b = call(boot, None)
    ok(getattr(getattr(b, "resolved", None), "mode", "") == "store" and b.resolved.config.pricing == base.pricing and b.resolved.config.vendors == base.vendors and b.resolved.config.server.port == 4001, "带留空字段的旧 YAML 能导入，留空的用默认值", f"{b!r:.200}")


# ── 8 429 没有响应体，冷却时间也要算对 ──

async def d8():
    from coding.proxy.vendors.kimi import KimiVendor
    for what, content in (("空的", b""), ("null", b"null"), ("error 是 null", b'{"error":null}'), ("message 是 null", b'{"error":{"type":null,"message":null}}'), ("error 是一句话", b'{"error":"slow down"}'), ("正常的", b'{"error":{"type":"rate_limit_error","message":"slow"}}')):
        v = KimiVendor(KimiConfig(enabled=True, api_key="fake"), ModelMapper([]), FailoverConfig()); c = mock(lambda req, content=content: httpx.Response(429, content=content, headers={"retry-after": "30", "content-type": "application/json"})); v._get_client = lambda c=c: c
        b = V("second", send=lambda s, b: good()); r = router(v, b); got = await tried(r.route_message(BODY, {})); left = round(r.tiers[0].rate_limit_remaining_seconds)
        ok(getattr(got, "status_code", 0) == 200 and b.calls == 1 and left in (32, 33), f"非流式 429，响应体{what}：换第二家，首家冷却 33 秒", f"{got!r:.60}，冷却 {left} 秒")
    a, b = V("first", send=lambda s, b: VendorResponse(status_code=404, raw_body=b"")), V("second"); got = await tried(router(a, b).route_message(BODY, {}))
    ok(getattr(got, "status_code", 0) == 404 and b.calls == 0, "404 没有响应体，照旧不换下一家", f"{got!r:.100}")


# ── 9 后面的家没得试时，把真实的上游错误交出去 ──

async def d9():
    for what, e in (("500", err(500)), ("400 语义拒绝", VendorResponse(status_code=400, error_type="invalid_request_error", error_message="bad", raw_body=b'{"error":{"message":"bad"}}'))):
        r = shut(router(V("first", send=lambda s, b, e=e: e), V("last")), 1); got = await tried(r.route_message(BODY, {}))
        ok(getattr(got, "status_code", 0) == e.status_code and got.raw_body == e.raw_body, f"非流式：首家回 {what}、末家熔断中，客户端拿到首家的原话", f"{got!r:.160}")
    r = shut(router(V("a", send=lambda s, b: err(500)), V("b", send=lambda s, b: err(503)), V("last")), 2); got = await tried(r.route_message(BODY, {})); ok(getattr(got, "status_code", 0) == 503, "非流式：试过两家都不行，给最后试的那一家的", f"{got!r:.100}")
    for e in (httpx.ConnectError("refused"), httpx.RemoteProtocolError("peer closed"), RuntimeError("x")):
        r = shut(router(V("first", send=lambda s, b, e=e: e), V("last")), 1); got = await tried(r.route_message(BODY, {})); ok(got is e, f"非流式：首家抛 {type(e).__name__}、末家熔断中，抛出的就是它", f"{got!r:.120}")
        r = shut(router(V("first", chunks=(e,)), V("last")), 1); got = (await drain(r))[2]; ok(got is e, f"流式：首家抛 {type(e).__name__}、末家熔断中，抛出的就是它", f"{got!r:.120}")
    r = shut(shut(router(V("a"), V("b")), 0), 1); got = await tried(r.route_message(BODY, {})); ok(isinstance(got, NoCompatibleVendorError), "一家都没试过，照旧说没有可用的供应商", f"{got!r:.120}")
    r = router(V("first", send=lambda s, b: err(500)), V("last", send=lambda s, b: err(503))); got = await tried(r.route_message(BODY, {})); ok(getattr(got, "status_code", 0) == 503, "末家试了也失败，照旧给末家的", f"{got!r:.100}")


# ── 11 请求体形状不对回 400 ──

async def d11():
    from fastapi.testclient import TestClient
    from coding.proxy.server.app import create_app
    os.environ["CODING_PROXY_HOME"] = str(TMP / "h11"); app = create_app(ProxyConfig.model_validate({"vendors": [{"vendor": "zhipu", "enabled": True, "api_key": "fake"}]})); wrong = []; j = {"content-type": "application/json"}
    good_ones = {"/api/concurrency": {"tier": "zhipu", "model": "glm-5.1", "limit": 3}, "/api/session-vendor": {"session_key": "s1", "vendors": ["zhipu"]}, "/api/tier-order": {"vendors": ["zhipu"]}}
    with TestClient(app, base_url="http://127.0.0.1", raise_server_exceptions=False) as c:
        def shape(method, path, body, raw=None):
            r = c.request(method, path, json=body) if raw is None else c.request(method, path, content=raw, headers=j)
            if r.status_code != 400 or r.headers["content-type"].split(";")[0] != "application/json" or "error" not in r.json(): wrong.append(f"{method} {path} {json.dumps(body) if raw is None else raw} → {r.status_code}")
        for path, body in good_ones.items():
            r = c.put(path, json=body); ok(r.status_code == 200, f"PUT {path} 正常的请求照样过", r.text[:100])
            for b in ([], None, "x", 1): shape("PUT", path, b)
            shape("PUT", path, None, b"{bad")
        for v in (None, 1, [], {}, True, ["x"]): shape("PUT", "/api/session-vendor", {**good_ones["/api/session-vendor"], "session_key": v})
        for k, vs in (("model", (["x"], {"a": 1}, None)), ("limit", ("3", 1.5, 0, 21, None)), ("tier", (None, [], {}))):
            for v in vs: shape("PUT", "/api/concurrency", {**good_ones["/api/concurrency"], k: v})
        ok(not wrong, "三个管理接口：请求体或字段形状不对，都回 400 和 JSON 报错", "\n              ".join(wrong))


from coding.proxy.vendors.antigravity import AntigravityVendor  # noqa: E402
from coding.proxy.vendors.copilot import CopilotVendor  # noqa: E402

if __name__ == "__main__":
    pick = sys.argv[1:]; t = time.time()
    for name, f in {"1": d1, "1b": d1b, "2": d2, "3": d3, "4": d4, "5": d5, "6": d6, "7": d7, "8": d8, "9": d9, "10": d10, "11": d11}.items():
        if pick and name not in pick: continue
        print(f"\n【缺陷 {name}】")
        try: asyncio.run(f())
        except Exception as e:
            import traceback
            ok(False, f"缺陷 {name} 这一组跑到一半抛了 {type(e).__name__}：{e}", traceback.format_exc(limit=-3))
    print(f"\n{'缺陷全改对了' if not bad else f'{len(bad)} 条没改对'}（{time.time() - t:.0f} 秒）"); sys.exit(bool(bad))
