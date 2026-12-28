"""跟 intake.py pdf 同一条路，只多放行 HF_HUB_OFFLINE，转的时候不下载模型。"""
import argparse, sys
sys.path.insert(0, sys.argv[1])
import intake
intake.KEEP += ("HF_HUB_OFFLINE",)
sys.exit(intake.from_pdf(argparse.Namespace(src=sys.argv[2], slug=sys.argv[3], title=None, url=None, engine=None)) or 0)
