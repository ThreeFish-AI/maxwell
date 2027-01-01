"""成片体检六组，各在集目录的临时复制品里并行跑（与验收脚本同法），完整日志留 .temp/r5-qa/。用法：r5-qa.py"""
import concurrent.futures as cf, pathlib, re, shutil, sys, tempfile, time

sys.path.insert(0, "/Users/cm.huang/.orca/bots/attention/data/checks/s01-viral-final")
import check  # noqa: E402

logs = pathlib.Path(sys.argv[1])
logs.mkdir(parents=True, exist_ok=True)
project, out = check.P, check.P / "out"


def one(job):
    i, (lang, sfx, (label, extra, floor, want)) = job
    with tempfile.TemporaryDirectory(prefix="r5-qa-") as tmp:
        copy = pathlib.Path(tmp) / project.name
        shutil.copytree(project, copy, ignore=shutil.ignore_patterns("node_modules", "out", ".temp", "__pycache__"))
        (copy / "out").mkdir()
        shutil.copy2(out / f"final{sfx}.mp4", copy / "out" / f"final{sfx}.mp4")
        flag = ["--lang", lang] if lang != "zh" else []
        t0 = time.time()
        code, text = check.run(check.pipeline(copy, "qa", "--video", f"out/final{sfx}.mp4", *extra, *flag, "--check"), check.WS)
    (logs / f"{lang}-{label}.log").write_text(f"$ qa --video out/final{sfx}.mp4 {' '.join(extra)} {' '.join(flag)} --check\n（退出码 {code}，{time.time() - t0:.0f} 秒）\n\n{text}", encoding="utf-8")
    frames = len(re.findall(r"^\S+ @ [\d.]+s -> ", text, re.M))
    skipped = [line.strip() for line in text.splitlines() if "跳过未知句 id" in line]
    sumline = next((line.strip() for line in reversed(text.splitlines()) if "FAIL" in line and "WARN" in line), "")
    ok = code == 0 and frames >= floor and sumline.startswith(want) and not skipped
    return f"{'过' if ok else '没过'} · {lang} {label}：抽 {frames} 帧（至少 {floor}）「{sumline}」" + ("" if ok else f"，退出码 {code}" + (f"，{skipped[0]}" if skipped else ""))


jobs = list(enumerate((lang, sfx, group) for lang, sfx in check.LANGS for group in check.QA_GROUPS))
t0 = time.time()
with cf.ThreadPoolExecutor(6) as ex:
    for row in ex.map(one, jobs):
        print(row, flush=True)
print(f"六组并行共 {time.time() - t0:.0f} 秒")
