"""断网启动：凭证没过期，会不会拉起登录。真 provider，传输层换成连不上，登录换成只记一笔的替身。"""
import asyncio, os, pathlib, sys, tempfile, time
tmp = pathlib.Path(tempfile.mkdtemp()); os.environ |= {"HOME": str(tmp), "CODING_PROXY_HOME": str(tmp / "h")}; sys.path.insert(0, sys.argv[1])
import httpx
from coding.proxy.auth.providers import github, google
from coding.proxy.auth.providers.base import ProviderTokens
from coding.proxy.cli import auth_commands as ac
from coding.proxy.config.schema import ProxyConfig
asked = []
def down(req): raise httpx.ConnectError("断网")
for mod, cls in ((github, github.GitHubDeviceFlowProvider), (google, google.GoogleOAuthProvider)):
    init = cls.__init__
    def patched(self, *a, _i=init, **k): _i(self, *a, **k); self._http = httpx.AsyncClient(transport=httpx.MockTransport(down))
    cls.__init__ = patched
    async def login(self, *a, _n=cls.__name__, **k): asked.append(_n); raise RuntimeError("替身：不真登录")
    cls.login = login
class Store:
    def get(self, name):
        return ProviderTokens(access_token="x", refresh_token="y", expires_at=time.time() + 3600, scope=" ".join(getattr(google, "_REQUIRED_SCOPES", getattr(google, "_SCOPES", []))) if name == "google" else "")
    def set(self, *a): pass
cfg = ProxyConfig(vendors=[{"vendor": "copilot", "enabled": True}, {"vendor": "antigravity", "enabled": True}])
ac._build_token_store = lambda p, cfg=None: (cfg, Store())
asyncio.run(ac.auto_login_if_needed(None, cfg=cfg)); print("被要求登录的：", asked)
