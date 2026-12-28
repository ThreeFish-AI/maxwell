"""把 scripts/tempo_audio.py 逐处改坏一份副本，跑提速测试文件，看红不红。用法：mut.py <仓库> <上一版脚本>"""
import concurrent.futures as cf, pathlib, re, shutil, subprocess, sys, tempfile, time
T = pathlib.Path(sys.argv[1]); PT = pathlib.Path(__file__).parent / "pt.sh"
M = [  # (名字, 原文, 改成)
 ("只报头一句", "    lines = [f\"{bad}。{todo}\" if todo and not shut else str(bad) for bad, todo in rows]\n", "    rows = rows[:1]\n    lines = [f\"{bad}。{todo}\" if todo and not shut else str(bad) for bad, todo in rows]\n"),
 ("不叫删这几句已加速的 mp3", "    if sped_up(t):\n        return f\"{drop}和 {name}\" if drop else f\"删掉 {name}\"\n", "    if sped_up(t):\n        return drop\n"),
 ("不叫删 .tempo", "(\"删掉 public/audio 里全部 .tempo，\" if marked else \"\")", "\"\""),
 ("库里坏的不叫删", "            todo = \"删掉它\" if bad.state == BROKEN else \"\"\n", "            todo = \"删掉它\" if bad.state == BROKEN and bad is not t.raw_bad else \"\"\n"),
 ("整集都缺也走删文件那条路", "    if not any(t.on_shelf for t in takes):", "    if False:"),
 ("没有摘要的句子当成库里没有", "            return bool(self.old)\n", "            return False\n"),
 ("没有摘要的句子当成库里有", "            return bool(self.old)\n", "            return True\n"),
 ("库里坏的当成库里没有", "        return not self.no_raw or self.raw_bad.state == BROKEN\n", "        return not self.no_raw\n"),
 ("整集缺时不提读不出的 .sha", "            if torn\n", "            if False\n"),
 ("目录进不去说成一句没有", "        why = f\"读不了：{shut[0]}\" if shut else f\"{len(takes)} 句一份都没有\"\n", "        why = f\"{len(takes)} 句一份都没有\"\n"),
 ("整集缺、没有 .sha 时不看标记", "any(t.mark.is_file() if t.sha_bad else sped_up(t) for t in takes)", "any(not t.sha_bad and sped_up(t) for t in takes)"),
 ("目录读不了说成一句没有", "    except OSError as e:\n        why = f\"读不了：{e}\"\n", "    except OSError:\n        why = f\"{len(takes)} 句一份都没有\"\n"),
 ("库读不了当成缺了", "    except FileNotFoundError:\n        return 0.0, Fault(GONE, path)\n", "    except (FileNotFoundError, PermissionError):\n        return 0.0, Fault(GONE, path)\n"),
 ("打不开也照样叫人删", "    shut = any(bad.state == SHUT for bad, _ in rows)\n", "    shut = False\n"),
 ("缺的不先让人确认地方", "        if any(t.no_raw and t.raw_bad.state == GONE for t in takes):", "        if False:"),
 ("没标记的一律当 1.0×", "    return t.mp3.stat().st_mtime_ns > t.mp3.with_suffix(\".sha\").stat().st_mtime_ns", "    return False"),
 ("没标记的一律当加过速", "    return t.mp3.stat().st_mtime_ns > t.mp3.with_suffix(\".sha\").stat().st_mtime_ns", "    return True"),
 ("集里坏的不单列（tts 会读）", "and (t.fresh or need_tts):", "and t.fresh:"),
 (".sha 没了就不看库里存过的", "            t.old = [measure(p, duration_fn)[1] for p in kept]\n", "            t.old = [None for _ in kept]\n"),
 ("邻档没了当成 raw 没了", "        return self.raw_bad is not None and self.raw_bad.path == self.raw\n", "        return self.raw_bad is not None\n"),
 ("整集没 .sha 逐句刷屏", "    if bare:  # 整集都没有就合成一行", "    bare = False\n    if bare:  # 整集都没有就合成一行"),
 ("整集缺时不拦着直接跑 tts", "            if any(t.mark.is_file() if t.sha_bad else sped_up(t) for t in takes)\n", "            if False\n"),
 ("--check 不扫就报", "    for t in survey(project, rate, store, duration_fn):\n", "    for t in _peek(project, rate, store, duration_fn):\n"),
 ("对照：只改一处措辞", "再不带 --check 重跑本脚本，会从 raw 重算", "再不带 --check 重跑一次本脚本，会从 raw 重算"),
]
PEEK = '''def _peek(project, rate, store, duration_fn):
    global refusal
    keep, refusal = refusal, lambda takes, shelf: refusal_one(takes, shelf)
    def refusal_one(takes, shelf):
        for t in takes:
            if msg := keep([t], shelf):
                return msg
        return ""
    try:
        return survey(project, rate, store, duration_fn)
    finally:
        refusal = keep


def check_tempo('''
def one(m):
    name, old, new = m
    with tempfile.TemporaryDirectory(dir="/private/tmp", prefix="vvm-") as d:
        d = pathlib.Path(d) / "r"; d.mkdir()   # 只拷这份用例用得到的，每个文件打开都要过一遍扫描，拷全仓太慢
        for n in ("SKILL.md", "pyproject.toml"): shutil.copyfile(T / n, d / n)
        for n in ("scripts", "tests"): shutil.copytree(T / n, d / n, ignore=shutil.ignore_patterns("__pycache__", "test_[!t]*", "test_t[!e]*"))
        (d / "references").mkdir(); shutil.copyfile(T / "references/07-tts-voice.md", d / "references/07-tts-voice.md")
        f = d / "scripts/tempo_audio.py"
        if old is None: shutil.copyfile(new, f)
        elif old:
            s = f.read_text()
            if s.count(old) != 1: return name, f"!! 找到 {s.count(old)} 处"
            s = s.replace(old, new)
            if "_peek(" in new: s = s.replace("def check_tempo(", PEEK)
            f.write_text(s)
        p = subprocess.run([PT, d, "tests/test_tempo_audio.py", "-q", "--maxfail=2"], capture_output=True, text=True); out = p.stdout + p.stderr
    red = sorted(set(re.findall(r"^FAILED \S+?::(\S+)", out, re.M)))
    return name, f"{'红' if p.returncode == 1 else '绿' if p.returncode == 0 else '?? ' + out[-300:]}  {out.strip().splitlines()[-1]}" + ("\n        " + "\n        ".join(red) if red else "")
if __name__ == "__main__":
    t = time.time(); jobs = [("没改坏", "", ""), *M] + ([("上一版脚本配新用例", None, sys.argv[2])] if len(sys.argv) > 2 else [])
    with cf.ThreadPoolExecutor(6) as ex:
        for name, res in ex.map(one, jobs): print(f"{name}：{res}", flush=True)
    print(f"{time.time() - t:.0f} 秒")
