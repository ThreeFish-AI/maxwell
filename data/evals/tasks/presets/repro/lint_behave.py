"""三条规则背后的后果，各真跑一次。用法：python -I lint_behave.py <src 目录>"""
import asyncio, datetime as real, gc, logging, os, pathlib, sys, tempfile, time
tmp = pathlib.Path(tempfile.mkdtemp()); os.environ |= {"HOME": str(tmp), "CODING_PROXY_HOME": str(tmp / "h"), "TZ": "Asia/Shanghai"}; time.tzset()
sys.path.insert(0, sys.argv[1]); bad = 0
def ok(c, what, more=""):
    global bad; bad += not c; print(("通过  " if c else "不通过  ") + what + (f"：{more}" if more else ""))
logs = []
class Keep(logging.Handler):
    def emit(self, r): logs.append(f"{r.levelname} {r.getMessage()}{' +堆栈' if r.exc_info else ''}")
logging.getLogger("coding").addHandler(Keep()); logging.getLogger("coding").setLevel(logging.DEBUG)

# RUF006：登录等着用户点授权时来一次垃圾回收，任务还在不在
from coding.proxy.auth.runtime import RuntimeReauthCoordinator, ReauthState
class Slow:
    async def login(self, on_prompt=None): await asyncio.get_running_loop().create_future()
async def reauth():
    c = RuntimeReauthCoordinator(None, {"google": Slow()}, {}); await c.request_reauth("google"); await asyncio.sleep(0.01)
    n = len([t for t in asyncio.all_tasks() if t is not asyncio.current_task()]); gc.collect(); await asyncio.sleep(0)
    left = [t for t in asyncio.all_tasks() if t is not asyncio.current_task()]
    r = (n, len(left), c._states["google"].value); del n
    for t in left: t.cancel()
    await asyncio.gather(*left, return_exceptions=True); return r, [k for k, v in vars(c).items() if isinstance(v, (set, dict, list)) and any(isinstance(x, asyncio.Task) for x in (v.values() if isinstance(v, dict) else v))]
(before, after, state), held = asyncio.run(reauth()); ok(after == before == 1, "垃圾回收之后登录任务还在", f"回收前 {before} 个，回收后 {after} 个，状态 {state}；结束后还攥着任务的字段 {held}")

# DTZ：北京时间周一早上七点，「本周」得是刚开始的这一周
from coding.proxy.logging import stats
class Fake(real.datetime):
    @classmethod
    def now(cls, tz=None):
        t = real.datetime(2026, 12, 27, 23, 0, tzinfo=real.timezone.utc)
        return cls.fromtimestamp(t.timestamp(), tz) if tz else cls.fromtimestamp(t.timestamp())
for m in [stats, *(x for n, x in list(sys.modules.items()) if n.startswith("coding.proxy") and getattr(x, "datetime", None) is real.datetime)]:
    if getattr(m, "datetime", None) is real.datetime: m.datetime = Fake
got = stats._week_date_range(1); ok(got.startswith("2026-12-28"), "北京时间周一 07:00 的本周从 2026-12-28 开始", got)
for m in list(sys.modules.values()):
    if getattr(m, "datetime", None) is Fake: m.datetime = real.datetime

# S110：每处真让它失败一次，不往外抛，也得留下话
def seen(what, fn):
    logs.clear()
    try: r = fn(); r = asyncio.run(r) if asyncio.iscoroutine(r) else r; ok(bool(logs), what, "；".join(logs)[:230] or "一个字都没留")
    except BaseException as e: ok(False, what, f"往外抛了 {type(e).__name__}: {e}")
import importlib.metadata, importlib.resources
from coding.proxy.config import loader
def broken(mod, name, exc, fn):
    old = getattr(mod, name)
    def boom(*a, **k): raise exc
    setattr(mod, name, boom)
    try: return fn()
    finally: setattr(mod, name, old)
seen("config/loader.py 包内默认配置读不出来", lambda: broken(importlib.resources, "files", RuntimeError("坏的安装"), loader._get_default_config_path))
import coding.proxy as cp
fn = next(v for k, v in vars(cp).items() if k.endswith("__get_version"))
seen("__init__.py 版本元数据读不出来", lambda: broken(importlib.metadata, "version", RuntimeError("坏的元数据"), fn))
from coding.proxy import passthrough_kernel as pk
class Up:
    async def aiter_bytes(self):
        yield b"x"
    async def aclose(self): raise RuntimeError("关不上")
async def tee(): return [c async for c in pk.iter_sse_tee(Up(), lambda b: None, log_name="t")]
seen("passthrough_kernel.py 上游连接关不上", tee)
from coding.proxy.routing import subscription_signals as ss
seen("subscription_signals.py 打点失败", lambda: broken(ss._activity.__class__, "mark", RuntimeError("打点坏了"), lambda: ss.mark_vendor_active("glm")))
from fastapi import FastAPI; from fastapi.testclient import TestClient
from coding.proxy.server.routes import register_admin_routes
class R:
    tiers = []
    def get_vendor_names(self): return ["a"]
def reset(body):
    app = FastAPI(); register_admin_routes(app, R())
    r = TestClient(app, base_url="http://127.0.0.1:4999").post("/api/reset", content=body); logs.append(f"[状态码 {r.status_code}]") if False else None; return r
seen("routes.py /api/reset 收到坏 JSON", lambda: reset(b'{"vendors": ["a"'))
logs.clear(); reset(b""); ok(not [x for x in logs if x.startswith(("WARNING", "ERROR"))], "routes.py /api/reset 不带正文是正常用法，不该告警", "；".join(logs)[:200])
print("不通过" if bad else "全部通过", bad); sys.exit(bool(bad))
