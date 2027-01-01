"""不另起进程跑被测的脚本。

这台机器的杀毒每起一个进程要拦一两秒、每开一个文件十几毫秒，照常一个个 subprocess 起，整份要三分钟。这里改成从
已经起好的 Python 分一个出来（fork），在里面照 `python 脚本 参数` 的样子跑：环境变量、工作目录、输出都是单独的，
崩了、退了也只是那一个。被测脚本自己再起的 uv、python、pnpm、remotion 同样接过来；别的命令照真的起。
"""

from __future__ import annotations

import argparse, concurrent.futures, dataclasses, difflib, hashlib, http.client, json, math, pickle, re, shlex, shutil, tomllib, unicodedata, urllib.request  # noqa: E401, F401 - 先引好，分出来的不用再读盘
import ctypes
import os
import runpy
import signal
import subprocess
import sys
import tempfile
import time
import traceback
from collections.abc import Callable
from pathlib import Path

import shim

HERE = Path(__file__).resolve().parent
PATHS = [p for p in sys.path if p and Path(p).resolve() != HERE]
PREFIX = "viral-kit-"  # 临时目录的名字，凭它认出哪些模块是被测的
REAL = subprocess.run
#: 要真稿子、真片子才查得了的，这里不判，一律当过了。
ELSEWHERE = {"check_script.py", "check_archify_coverage.py", "source_ledger.py", "qa_frames.py", "frames.py"}
_libc = ctypes.CDLL(None, use_errno=True)


def clone(src: Path, dst: Path) -> None:
    """写时复制，不读内容；改了一边，另一边不动。不支持的盘上老实拷。"""
    if hasattr(_libc, "clonefile") and _libc.clonefile(os.fsencode(src), os.fsencode(dst), 1) == 0:
        return
    shutil.copytree(src, dst, symlinks=True) if src.is_dir() and not src.is_symlink() else shutil.copy2(src, dst, follow_symlinks=False)


def _child(job: Callable[[], object], cwd, env, out: int | None, err: int | None) -> None:
    code = 1
    try:
        if out is not None:
            os.dup2(out, 1)
            os.dup2(out if err is None else err, 2)
        sys.stdout = open(1, "w", encoding="utf-8", errors="replace", closefd=False, buffering=1)
        sys.stderr = open(2, "w", encoding="utf-8", errors="replace", closefd=False, buffering=1)
        if cwd:
            os.chdir(cwd)
        if env is not None:
            os.environ.clear()
            os.environ.update({k: str(v) for k, v in env.items()})
        code = job() or 0
    except SystemExit as e:
        code = 0 if e.code is None else e.code if isinstance(e.code, int) else 1
        if isinstance(e.code, str):
            print(e.code, file=sys.stderr)
    except BaseException:  # noqa: BLE001
        traceback.print_exc()
    finally:
        try:
            sys.stdout.flush()
            sys.stderr.flush()
        finally:
            os._exit(int(code) & 255)


def forked(job: Callable[[], object], cwd=None, env=None, out: int | None = None, err: int | None = None, limit: float | None = None) -> int:
    """分一个进程出来跑 job，等它完，返回退出码。limit 秒还没完就连它起的一起停掉，返回 124。"""
    sys.stdout.flush()
    sys.stderr.flush()
    pid = os.fork()
    if pid == 0:
        if limit:
            os.setsid()
        _child(job, cwd, env, out, err)
    end = time.time() + (limit or 1e9)
    while True:
        got, status = os.waitpid(pid, os.WNOHANG if limit else 0)
        if got:
            return os.waitstatus_to_exitcode(status)
        if time.time() > end:
            os.killpg(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
            return 124
        time.sleep(0.005)


def _run_file(argv: list[str]) -> None:
    path = Path(argv[0]).resolve()
    for k, m in list(sys.modules.items()):  # 像新起的一样，被测的模块重新引
        if PREFIX in (getattr(m, "__file__", None) or ""):
            del sys.modules[k]
    sys.argv, sys.path[:] = [str(path), *argv[1:]], [str(path.parent), *PATHS]
    subprocess.run = run
    runpy.run_path(str(path), run_name="__main__")


def known(cmd) -> Callable[[], object] | None:
    """这条命令接不接得过来；接不过来的返回 None，照真的起。"""
    if not isinstance(cmd, (list, tuple)) or not cmd:
        return None
    me, rest = Path(str(cmd[0])).name, [str(x) for x in cmd[1:]]
    if me in ("pnpm", "remotion", "tsc"):
        return lambda: shim.main(me, rest)
    if me == "uv" and rest[:1] == ["run"]:
        asked, rest = rest, rest[1:]
        while rest and rest[0].startswith("-"):
            rest = rest[2 if rest[0] in ("--with", "--python", "-p", "--extra", "--directory") else 1 :]
        if rest and Path(rest[0]).name.startswith("python"):
            rest = rest[1:]
        name = Path(rest[0]).name if rest else ""
        if name in ELSEWHERE or not name:
            return lambda: 0
        if name in ("tts.py", "render_reuse.py"):
            return lambda: shim.main("uv", asked)
        return lambda: _run_file(rest)
    if me.startswith("python") and rest and rest[0].endswith(".py"):
        return lambda: _run_file(rest)
    return None


def run(cmd, *a, cwd=None, env=None, capture_output=False, text=None, encoding=None, errors=None, check=False, **k):
    """顶替 subprocess.run：接得过来的分一个出来跑，别的照旧。"""
    job = known(cmd) if not a and not k else None
    if job is None:
        return REAL(cmd, *a, cwd=cwd, env=env, capture_output=capture_output, text=text, encoding=encoding, errors=errors, check=check, **k)
    if not capture_output:
        done = subprocess.CompletedProcess(cmd, forked(job, cwd, env))
    else:
        with tempfile.TemporaryFile() as o, tempfile.TemporaryFile() as e:
            rc = forked(job, cwd, env, o.fileno(), e.fileno())
            o.seek(0), e.seek(0)
            both = (o.read(), e.read())
        done = subprocess.CompletedProcess(cmd, rc, *((x.decode(encoding or "utf-8", errors or "strict") for x in both) if text or encoding else both))
    if check:
        done.check_returncode()
    return done


def ask(cmd: list[str], cwd: Path, env: dict[str, str], limit: float = 60) -> tuple[int, str]:
    """跑一条，返回退出码和它说的话。"""
    job = known(cmd)
    if job is None:
        try:
            p = REAL(cmd, cwd=cwd, env=env, capture_output=True, text=True, errors="replace", timeout=limit)
        except subprocess.TimeoutExpired:
            return 124, f"{limit:.0f} 秒没跑完"
        return p.returncode, p.stdout + p.stderr
    with tempfile.TemporaryFile() as f:
        rc = forked(job, cwd, env, f.fileno(), limit=limit)
        f.seek(0)
        said = f.read().decode("utf-8", "replace")
    return rc, said + (f"\n{limit:.0f} 秒没跑完" if rc == 124 else "")


class Job:
    """分一个进程去算 fn()，算着不等，要的时候 result()。"""

    def __init__(self, fn: Callable[[], object], at: Path) -> None:
        self.at = at
        sys.stdout.flush()
        self.pid = os.fork()
        if self.pid == 0:
            _child(lambda: at.write_bytes(pickle.dumps(fn())) and 0, None, None, None, None)

    def result(self):
        os.waitpid(self.pid, 0)
        if not self.at.is_file():
            raise RuntimeError("半路没了，原因在上面")
        return pickle.loads(self.at.read_bytes())
