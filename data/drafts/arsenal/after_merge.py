"""合并以后的两步：links 切 16 条链接，timers 改诊股两条定时的脚本路径。不带 --do 只打印。"""
import os, pathlib, plistlib, shutil, subprocess, sys
H = pathlib.Path.home(); HOME = H/'.orca/bots/attention'; NEW = HOME/'skills/arsenal'; OLD = H/'Documents/projects/aurelius'
NAMES = ['vibe-video','vibe-tts','guided-learn','vibe-stock']; SPOTS = ['.claude/skills','.agents/skills','.gemini/skills','.gemini/config/skills']
do = '--do' in sys.argv; bad = 0
def links():
    global bad
    for n in NAMES:
        if do and not (NEW/n/'SKILL.md').is_file(): sys.exit(f'家里还没有 {n}/SKILL.md，先 repo.py pull')
    for s in SPOTS:
        for n in NAMES:
            p = H/s/n
            if not p.is_symlink(): print('不是链接，不动：', p, '在' if p.exists() else '没有'); bad += 1; continue
            now = os.readlink(p)
            if pathlib.Path(now) not in (OLD/n, NEW/n): print('指到别处，不动：', p, now); bad += 1; continue
            if do and pathlib.Path(now) != NEW/n: subprocess.run(['ln','-sfn',str(NEW/n),str(p)],check=True)
            print(f'~/{s}/{n}: {now} -> {os.readlink(p) if do else NEW/n}')
def timers():
    global bad
    keep = HOME/'data/drafts/arsenal/launchagents-old'; keep.mkdir(parents=True, exist_ok=True) if do else None
    for t in ('outlook','postmortem'):
        lab = f'com.threefish.vibestock.{t}'; p = H/'Library/LaunchAgents'/f'{lab}.plist'; d = plistlib.loads(p.read_bytes())
        a = d['ProgramArguments']; b = [x.replace(f'{OLD}/vibe-stock/', f'{NEW}/vibe-stock/') for x in a]
        n = sum(x.count(f'{OLD}/vibe-stock/') for x in a); left = {k:v for k,v in d.items() if k!='ProgramArguments' and str(OLD) in str(v)}
        print(lab, '换', n, '处；别的字段里还有老路径：', left or '没有')
        for x in b:
            for w in x.replace("'",' ').replace('"',' ').split():
                if w.startswith(str(NEW)) and w.endswith('.py'): print('   ', w.replace(str(HOME),'…'), '在' if pathlib.Path(w).is_file() else '还没有'); bad += do and not pathlib.Path(w).is_file()
        if do and not bad and n:
            shutil.copy2(p, keep/p.name); d['ProgramArguments'] = b; p.write_bytes(plistlib.dumps(d))
            subprocess.run(['launchctl','bootout',f'gui/{os.getuid()}/{lab}'],check=True); subprocess.run(['launchctl','bootstrap',f'gui/{os.getuid()}',str(p)],check=True)
            r = subprocess.run(['launchctl','print',f'gui/{os.getuid()}/{lab}'],capture_output=True,text=True).stdout; print('    装上了，新路径在里面：', str(NEW) in r, '，老路径不在：', str(OLD/'vibe-stock') not in r)
{'links':links,'timers':timers}[sys.argv[1]](); sys.exit(1 if bad else 0)
