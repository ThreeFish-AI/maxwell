"""取外面的网页都走这里：用普通的 UA；本机、内网和链路本地的地址一律不取，跳转的每一跳都查。

别的脚本用 get(网址)，取不到一律抛 OSError。
连的就是查过的那个 IP，域名中途改指别处也没用；设了代理的，叫代理去连那个 IP。代理是自己设的，在内网也照用。
有的代理软件会把域名都解析到 198.18 开头的假地址，那时查不出真的指到哪，一律不取。
"""
import base64, http.client, ipaddress, socket, ssl, urllib.parse, urllib.request

UA = "Mozilla/5.0"
NAT64 = ipaddress.ip_network("64:ff9b::/96")  # 只有 IPv6 的网络里，IPv4 的站点长这样，要看里面包着的那个


def outside(address):
    """是不是公网地址。"""
    ip = ipaddress.ip_address(address.split("%")[0])
    if ip.version == 6: ip = ipaddress.ip_address(int(ip) & 0xFFFFFFFF) if ip in NAT64 else ip.ipv4_mapped or ip
    return ip.is_global and not (ip.is_multicast or ip.is_reserved or getattr(ip, "is_site_local", False))


def dial(scheme, host, port, timeout):
    """查过再连，挨个试查过的地址。"""
    ips = sorted(dict.fromkeys(x[4][0] for x in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)), key=lambda a: ":" in a)
    if inside := [a for a in ips if not outside(a)]: raise OSError(f"{host} 指到 {inside[0]}，不是公网地址，不取")
    p = urllib.request.getproxies().get(scheme)
    p = urllib.parse.urlsplit(p if "//" in p else "//" + p) if p and not urllib.request.proxy_bypass(host) else None
    login = {"Proxy-Authorization": "Basic " + base64.b64encode(urllib.parse.unquote(f"{p.username}:{p.password or ''}").encode()).decode()} if p and p.username else {}
    for n, ip in enumerate(ips, 1):
        try:
            if not p: return socket.create_connection((ip, port), timeout)
            c = http.client.HTTPConnection(p.hostname, p.port or 80, timeout=timeout); c.set_tunnel(ip, port, login); c.connect(); return c.sock
        except OSError:
            if n == len(ips): raise


class Http(http.client.HTTPConnection):
    def connect(self): self.sock = dial("http", self.host, self.port, self.timeout)


class Https(http.client.HTTPSConnection):
    def connect(self): self.sock = ssl.create_default_context().wrap_socket(dial("https", self.host, self.port, self.timeout), server_hostname=self.host)  # 证书照样按域名验


class Hop(urllib.request.HTTPSHandler, urllib.request.HTTPHandler):
    def http_open(self, req): return self.do_open(Http, req)
    def https_open(self, req): return self.do_open(Https, req)


OPEN = urllib.request.OpenerDirector()  # 不用现成的 build_opener：它还认 file 和 ftp，跳转到那边就没人查了
for h in (Hop, urllib.request.HTTPRedirectHandler, urllib.request.HTTPErrorProcessor, urllib.request.HTTPDefaultErrorHandler, urllib.request.UnknownHandler): OPEN.add_handler(h())


def get(url, timeout=40, limit=50_000_000, accept="*/*"):
    try:
        with OPEN.open(urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept}), timeout=timeout) as r: data = r.read(limit + 1)
    except (http.client.HTTPException, ValueError) as e: raise OSError(f"{type(e).__name__} {e}") from e  # 读到一半断了，或者网址写得不对
    if len(data) > limit: raise OSError(f"超过 {limit / 1e6:.0f} MB，不取")
    return data
