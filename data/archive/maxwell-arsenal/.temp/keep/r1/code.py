"""把第 1 轮要改的代码写成 edit.py 认的改动表。"""
import json, pathlib
T, H = "skills/_evals/test_arsenal.py", "skills/internalization/scripts/home.py"
E = [
 (T, "这次改到哪个的目录，才跑它自己的整套；没改到的只跑几秒钟的快检。跑没跑整套写在「法器」开头的行里，run.py 照打。\n",
     "四个每次都过一遍几秒钟的快检；这次改到哪个的目录，再跑它自己的整套。跑没跑整套写在「法器」开头的行里，run.py 照打。\n"),
 (T, 'def touched(root, ci=os.environ.get("GITHUB_ACTIONS") == "true"):\n'
     '    """这次改到了哪几个法器，回（名字, 说明）。CI 检出的是合并结果，跟第一父提交比；本机跟 origin/main 的合并基比，没提交的也算。\n'
     '    比不出来（家目录没有 .git、没有 origin/main）和改了这份测试自己，都当全改到了。"""\n',
     'def touched(root, env=os.environ):\n'
     '    """这次改到了哪几个法器，回（名字, 说明）。CI 上 PR 和推送触发的，检出的是合并结果，跟第一父提交比；本机跟 origin/main 的合并基比，没提交的也算。\n'
     '    比不出来（家目录没有 .git、没有 origin/main）、CI 上手动触发的（检出的是分支头，前几笔改了什么看不出）和改了这份测试自己，都当全改到了。"""\n'
     '    ci = env.get("GITHUB_ACTIONS") == "true"\n'),
 (T, 'return every("这里不是 Git 仓库")\n    base = ',
     'return every("这里不是 Git 仓库")\n    if ci and env.get("GITHUB_EVENT_NAME") not in ("pull_request", "push"): return every("不是 PR 也不是推送触发的")\n    base = '),
 (T, '    """没改到的也看一眼：说明书读得到、站内链接没断、脚本读得通、入口起得来。回问题。"""\n',
     '    """改没改到都先看一眼：说明书读得到、站内链接没断、脚本读得通、入口起得来。它自己的整套不一定查这些。回问题。"""\n'),
 (T, '        if name == "guided-learn" and (code :=', '        if name == "guided-learn" and name not in hit and (code :='),
 (T, '        if more and "vibe-tts" in hit: bad += filter(None, [pytest(name, ["tests/test_vibe_tts_delegation.py", "tests/test_tts_resolve.py"], links, env)[2]])  # 它改了，两家的约定要对一遍\n', ''),
 (T, '        hit, why = touched(home.HOME); t = time.time()\n'
     '        if name not in hit: bad, said = quick(name, hit), "这次没改到，没跑整套，只跑了快检"\n'
     '        elif name == "vibe-video": bad, said = [], f"改到了{why}，整套分 {PILES} 摞跑"\n'
     '        else: bad, said = whole(name); said = f"改到了{why}，跑了整套：{said}"\n',
     '        hit, why = touched(home.HOME); t = time.time(); bad = quick(name, hit)\n'
     '        if name not in hit: said = "这次没改到，没跑整套，只跑了快检"\n'
     '        elif name == "vibe-video": said = f"改到了{why}，整套分 {PILES} 摞跑"\n'
     '        else: more, said = whole(name); bad += more; said = f"改到了{why}，跑了整套：{said}"\n'),
 (T, 'PILES = 24\n', 'PILES = 24\nLEAN = r"tests/test_(tts_\\w+|vibe_tts_delegation)\\.py"  # vibe-video 里靠 vibe-tts 的几份：只改了 vibe-tts 也要跑\n'),
 (T, '    """vibe-video 的整套加起来二十多分钟，分成 24 摞并行，一份文件一个进程。run.py 照源码数用例，所以一摞写一行。"""\n',
     '    """vibe-video 的整套加起来二十多分钟，分成 24 摞并行，一份文件一个进程。只改了 vibe-tts 的，只分靠它的那几份。run.py 照源码数用例，所以一摞写一行。"""\n'),
 (T, '        if "vibe-video" not in touched(home.HOME)[0]: return\n        t, total, bad = time.time(), [0, 0], []\n',
     '        hit, at = touched(home.HOME)[0], home.HOME / AT / "vibe-video"; own = "vibe-video" in hit\n'
     '        which = r"tests/(.+/)?test_[^/]+\\.py" if own else LEAN if "vibe-tts" in hit else "$"\n'
     '        mine = piles(sorted(f for f in (f.relative_to(at).as_posix() for f in home.walk(at)) if re.fullmatch(which, f)))[k - 1]\n'
     '        if not mine: return\n'
     '        t, total, bad = time.time(), [0, 0], []\n'),
 (T, '            at = links / "vibe-video"; mine = piles(sorted(f.relative_to(at).as_posix() for f in at.glob("tests/**/test_*.py")))[k - 1]\n', ''),
 (T, '        say(f"vibe-video 整套第 {k} 摞：过', '        say(f"vibe-video {\'整套\' if own else \'这次没改到，靠 vibe-tts 的几份\'}第 {k} 摞：过'),
 (H, '每一处的链接都指到家里这一份。有哪几个从目录现数，不另记名单。不联网。"""\n    user, bad = real_home(), []\n',
     '每一处的链接都指到家里这一份。有哪几个从目录现数，不另记名单；家里那份没了的数不到，再从链接反过来看。不联网。"""\n    user, bad = real_home(), []\n'),
 (H, '            bad.append(f"{at.name} 在主目录的 {place} {now}，该指到 {at}")\n',
     '            bad.append(f"{at.name} 在主目录的 {place} {now}，该指到 {at}")\n'
     '    here = pathlib.Path(os.path.realpath(HOME / "skills/arsenal"))\n'
     '    for link in (x for place in PLACES if (user / place).is_dir() for x in sorted((user / place).iterdir()) if x.is_symlink() and x.name not in {at.name for at in found}):\n'
     '        to = pathlib.Path(os.path.realpath(link))\n'
     '        if here in to.parents and not os.path.isfile(to / "SKILL.md"): bad.append(f"{link.name} 在主目录的 {link.parent.relative_to(user)} 指着 {to}，那里读不到 SKILL.md，看是不是没从 GitHub 拿全，或者法器撤了、链接没删")\n'),
]
pathlib.Path(__file__).with_name("code.json").write_text(json.dumps(E, ensure_ascii=False, indent=1))
