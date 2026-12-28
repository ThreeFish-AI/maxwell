"""dashboard 的接口快照：同一组请求打一遍，状态码、响应头、正文、日志都要跟拆之前一样。

  python snapshot.py --write     在没改过的代码上跑，存下标准答案（golden.json 和 page.html）
  python snapshot.py             在工作目录里跑，跟标准答案比
  python snapshot.py --wheel X   改用打好的 wheel 里的代码跑，防止新文件没打进包
"""
import enum, hashlib, json, logging, os, pathlib, sys, tempfile, zipfile

HERE = pathlib.Path(__file__).resolve().parent; args = sys.argv[1:]; tmp = pathlib.Path(tempfile.mkdtemp())
os.environ |= {"HOME": str(tmp), "CODING_PROXY_HOME": str(tmp / ".coding-proxy"), "PI_CODING_AGENT_DIR": str(tmp / "agent")}
root = tmp / "wheel" if "--wheel" in args else pathlib.Path.cwd() / "src"
if "--wheel" in args: zipfile.ZipFile(args[args.index("--wheel") + 1]).extractall(root)
sys.path.insert(0, str(root)); os.chdir(tmp)

from fastapi import FastAPI
from fastapi.testclient import TestClient
from coding.proxy.config.home import load_or_create_admin_token
from coding.proxy.server import dashboard
from coding.proxy.server.dashboard import register_dashboard_routes

if not pathlib.Path(dashboard.__file__).resolve().is_relative_to(root.resolve()): raise SystemExit(f"跑的不是要验的那份代码：{dashboard.__file__}")
logs = []
class Keep(logging.Handler):
    def emit(self, r): logs.append([r.levelname, r.getMessage().split("\n")[0], bool(r.exc_info)])  # 堆栈里有行号，搬家后本来就会变
logging.getLogger("coding").addHandler(Keep()); logging.getLogger("coding").setLevel(logging.DEBUG)

class Cur(enum.Enum):
    CNY = "¥"; USD = "$"
    symbol = property(lambda s: s.value)
class Cost:
    def __init__(self, amount, currency): self.amount, self.currency = amount, currency
class Prices:
    def compute_cost(self, vendor, model, *tokens): return None if vendor == "free" else Cost(sum(tokens) / 1000, Cur.USD if vendor == "anthropic" else Cur.CNY)
ROWS = [dict(date="2026-12-25", vendor=v, model_served=m, client_category=c, operation=None, total_requests=n, total_input=i, total_output=o, total_cache_creation=cc, total_cache_read=cr, total_failovers=f, avg_duration_ms=a)
        for v, m, c, n, i, o, cc, cr, f, a in [("anthropic", "claude-opus", "cc", 3, 100, 20, 5, 900, 1, 1200.5), ("zhipu", "glm-5", "pi", 2, None, 7, None, 0, None, None), ("free", "x", "cc", 0, 0, 0, 0, 0, 0, 50)]]
SESSIONS = [{"session_key": "s1", "title": "修复 <b>标题</b>", "total_tokens": 12}, {"session_key": "s2", "title": "[Chat Namer] 起名"}, {"session_key": "s3"}]
class Usage:
    def __init__(self, broken=False): self.broken, self.calls = broken, []
    def _say(self, what, value, **kw):
        self.calls.append([what, {k: str(v) for k, v in sorted(kw.items())}])
        if self.broken: raise RuntimeError("库读不出来")
        return json.loads(json.dumps(value))
    async def query_usage(self, **kw): return self._say("usage", ROWS, **kw)
    async def query_failover_stats(self, **kw): return self._say("failover", [{"from": "a", "to": "b", "count": 2}], **kw)
    async def query_recent_sessions(self, **kw): return self._say("sessions", SESSIONS, **kw)
class Subs:
    def __init__(self, broken=False): self.broken, self.calls = broken, []
    async def get_status(self, force):
        self.calls.append(sorted(force))
        if self.broken: raise RuntimeError("密钥不该进日志")
        return {"vendors": [{"key": "glm", "plan": "专业版"}]}

def shot(r):
    body = r.content; text = body.decode("utf-8", "replace").replace(str(tmp), "<临时目录>")
    return {"status": r.status_code, "headers": dict(sorted((k, "有" if k in ("etag", "last-modified") else v) for k, v in r.headers.items() if k != "date")), "bytes": len(body) if str(tmp).encode() not in body else None,
            "body": text if len(body) < 6000 else "sha256:" + hashlib.sha256(body).hexdigest()}

def collect():
    got, token = {}, load_or_create_admin_token(); auth = {"X-Coding-Proxy-Admin": token}
    def world(name, usage, subs, prices, asks):
        app = FastAPI(); register_dashboard_routes(app); register_dashboard_routes(app)
        for k, v in (("token_logger", usage), ("subscription_status", subs), ("pricing_table", prices)):
            if v is not None: setattr(app.state, k, v)
        c = TestClient(app, base_url="http://127.0.0.1:4999", raise_server_exceptions=False)
        for method, url, headers in asks:
            logs.clear(); r = c.request(method, url, headers=headers); got[f"{name} {method} {url}{' 带令牌' if headers else ''}"] = shot(r) | {"logs": [x for x in logs]}
        got[f"{name} 传给下层的参数"] = [getattr(usage, "calls", None), getattr(subs, "calls", None)]
        return app, c
    G = lambda *urls: [("GET", u, {}) for u in urls]
    api = "/api/dashboard/"
    app, c = world("正常", Usage(), Subs(), Prices(), G("/dashboard", "/favicon.ico", "/favicon.svg", "/dashboard/", "/dashboard.html", "/openapi.json",
        *(api + x for x in ("summary", "summary?days=0", "summary?days=999", "summary?days=x", "timeline", "timeline?days=-1", "timeline?days=91", "sessions", "sessions?hours=0&limit=0", "sessions?hours=999&limit=999",
                            "clients", "subscriptions", "subscriptions?force=glm", "subscriptions?force=glm,%20antigravity,evil")))
        + [("HEAD", "/dashboard", {}), ("POST", "/dashboard", {}), ("GET", api + "clients", auth), ("POST", api + "clients/pi/setup", {}), ("POST", api + "clients/nope/setup", auth), ("POST", api + "clients/cc/setup", auth), ("POST", api + "clients/pi/setup", auth)])
    page = c.get("/dashboard").content
    got["路由表"] = [[type(r).__name__, getattr(r, "path", ""), sorted(getattr(r, "methods", None) or []), getattr(r, "name", ""), getattr(r, "include_in_schema", None)] for r in app.routes]
    mount = next(r for r in app.routes if getattr(r, "path", "") == "/static").app
    public = sorted(str(f.relative_to(d)) for d in mount.all_directories for f in pathlib.Path(d).rglob("*") if f.is_file())
    got["/static 下能公开访问的文件"] = public
    for f in public + ["dashboard.py", "../dashboard.py"]: got[f"正常 GET /static/{f}"] = shot(c.get(f"/static/{f}"))
    world("没装配", None, None, None, G(*(api + x for x in ("summary", "timeline", "sessions", "subscriptions"))))
    world("下层出错", Usage(True), Subs(True), Prices(), G(*(api + x for x in ("summary", "timeline", "sessions", "subscriptions"))))
    world("没有价格表", Usage(), Subs(), None, G(api + "summary"))
    return json.loads(json.dumps(got, ensure_ascii=False).replace(token, "<令牌>")), page

got, page = collect(); golden, saved = HERE / "golden.json", HERE / "page.html"
if "--write" in args:
    golden.write_text(json.dumps(got, ensure_ascii=False, indent=1) + "\n"); saved.write_bytes(page); print(f"存下 {len(got)} 项，页面 {len(page)} 字节"); raise SystemExit
want = json.loads(golden.read_text()); bad = 0
for k in [*want, *(k for k in got if k not in want)]:
    if got.get(k) == want.get(k): continue
    bad += 1; print(f"变了  {k}"); a, b = want.get(k), got.get(k)
    keys = [x for x in {**a, **b} if a.get(x) != b.get(x)] if isinstance(a, dict) and isinstance(b, dict) else [None]
    for x in keys: print(f"      {x or ''} 原来 {str(a if x is None else a.get(x))[:300]}\n      {x or ''} 现在 {str(b if x is None else b.get(x))[:300]}")
old = saved.read_bytes()
if page != old:
    i = next((n for n, (x, y) in enumerate(zip(old, page)) if x != y), min(len(old), len(page))); line = old[:i].count(b"\n") + 1
    print(f"      页面第 {line} 行开始不一样：\n      原来 {old[i-40:i+60]!r}\n      现在 {page[i-40:i+60]!r}")
print(f"{'wheel' if '--wheel' in args else '工作目录'}：{len(want)} 项快照，{bad} 项变了"); sys.exit(bool(bad))
