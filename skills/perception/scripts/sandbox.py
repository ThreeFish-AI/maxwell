"""装和跑第三方代码用的系统沙箱（macOS 的 sandbox-exec）。brief.py 和 intake.py 共用。只用标准库。"""
import contextlib, json, os, pathlib, signal, subprocess, urllib.parse

SHUT = """(deny lsopen)(deny appleevent-send)(deny job-creation)(deny user-preference-read)(deny user-preference-write)
(deny mach-lookup (global-name-prefix "com.apple.pasteboard") (global-name-prefix "com.apple.windowserver"))
(deny network-outbound (remote unix-socket) (remote ip "localhost:*"))(allow network-outbound (literal "/private/var/run/mDNSResponder"))
(deny file-read-data (subpath "/Users") (subpath "/Volumes") (subpath "/private/tmp") (subpath "/private/var/tmp") (subpath "/private/var/folders") (subpath "/opt/homebrew/var") (subpath "/usr/local/var"))"""  # 不许叫系统在沙箱外面另开程序；剪贴板、屏幕、本机的端口、别的程序的 socket 和临时文件都碰不到，只留查域名的。publish_wiki.py 里也有一份


def run(cmd, timeout, env, box, cwd, read, write=()):
    """关在沙箱里跑 cmd，回 CompletedProcess。env 是它看得到的环境变量，代理从本机挑着给（带密码的不给）。
    只写得进 box 和 write 那几处；/Users、外接磁盘、临时目录和 Homebrew 的数据目录里只读得到 read 那几处，系统和 /Library 里的读得到。"""
    env, door = dict(env), ""
    for k in ("HTTPS_PROXY", "HTTP_PROXY", "NO_PROXY"):
        v = os.environ.get(k) or os.environ.get(k.lower()) or ""; u = urllib.parse.urlsplit(v if "//" in v else "//" + v)
        if v and "@" not in v: env[k] = env[k.lower()] = v  # 代理地址里带密码的不给；大小写两种写法都认、都给
        if k in env and k != "NO_PROXY" and u.hostname in ("localhost", "127.0.0.1", "::1"): door += f'(allow network-outbound (remote ip "localhost:{u.port or 80}"))'  # 代理开在本机的，只放它那一个口
    q = lambda *ps: " ".join(f"(subpath {json.dumps(str(pathlib.Path(p).resolve()))})" for p in ps)
    profile = f'(version 1)(allow default){SHUT}{door}(allow network-outbound {q(box)})(deny file-write*)(allow file-write* {q(box, "/dev/null", "/dev/fd", *write)})(deny file-read-data {q(pathlib.Path.home())})(allow file-read-data {q(*read)})'
    # 不接主人的终端和标准输入；超时或被停，连它带出来的子进程一起停
    with subprocess.Popen(["/usr/bin/sandbox-exec", "-p", profile, *map(str, cmd)], env=env, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True) as p:
        try: out, err = p.communicate(timeout=timeout)
        except BaseException:
            with contextlib.suppress(ProcessLookupError): os.killpg(p.pid, signal.SIGKILL)
            raise
    return subprocess.CompletedProcess(p.args, p.returncode, out, err)
