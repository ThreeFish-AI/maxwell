"""同样走命令行入口，多打一行：每个阶段用了哪个引擎。"""
import pathlib, sys
sys.path.insert(0, sys.argv[1])
import intake
intake.KEEP += ("HF_HUB_OFFLINE",)
intake.CLI = """import sys, json; sys.path.insert(0, sys.argv.pop(1))
import negentropy.perceives.pipeline as P
real = P.run_pdf_pipeline
async def probe(*a, **k):
    r = await real(*a, **k)
    print('STAGES', json.dumps({n: [s.get('engine_used', s.get('engine')), s.get('success'), str(s.get('error') or '')[:200]] for n, s in (r.stage_results or {}).items()}, ensure_ascii=False), file=sys.stderr)
    return r
P.run_pdf_pipeline = probe
from negentropy.perceives.cli.app import app
sys.argv[0] = 'perceives'; app()"""
out = pathlib.Path(sys.argv[3])
r = intake.engine("perceives", "parse-pdf", sys.argv[2], "-m", "auto", "-o", str(out / "doc.md"), timeout=1500)
(out / "stderr.log").write_text(r.stderr)
print("exit", r.returncode); print("\n".join(l for l in r.stderr.splitlines() if l.startswith("STAGES")))
