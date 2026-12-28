"""日志级别写小写能过保存校验，装配日志时才抛；YAML 里 pricing 留空，读配置就抛。只写系统临时目录。"""
import logging.config, pathlib, tempfile
from coding.proxy.config.loader import load_config
from coding.proxy.config.service import boundary_errors
from coding.proxy.logging import build_log_config
print("保存校验报的错：", boundary_errors("logging", {"level": "info"}))
def attempt(what, run):
    try: run(); print(what, "没报错")
    except Exception as e: print(what, type(e).__name__, e)
attempt("用 info 装配日志：", lambda: logging.config.dictConfig(build_log_config("info")))
with tempfile.TemporaryDirectory() as d:
    f = pathlib.Path(d, "c.yaml"); f.write_text("pricing:\n")
    attempt("读 pricing 留空的 YAML：", lambda: load_config(f))
