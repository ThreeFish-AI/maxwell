"""跑一次整篇默认引擎，把转换器自己的日志留下来。"""
import pathlib, sys
sys.path.insert(0, sys.argv[1])
import intake
intake.KEEP += ("HF_HUB_OFFLINE",)
out = pathlib.Path(sys.argv[3])
r = intake.engine("perceives", "parse-pdf", sys.argv[2], "-m", "auto", "-o", str(out / "doc.md"), timeout=1500)
(out / "stderr.log").write_text(r.stderr); (out / "stdout.log").write_text(r.stdout)
print("exit", r.returncode, "stderr", len(r.stderr), "stdout", len(r.stdout))
