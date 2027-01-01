"""look.py 的测试：共用那份、锁单、扫代码、图标文件、手册。「清单 N」对着协调者 2026-12-31 给的验收清单。

  uv run --no-project --with numpy --with pillow python -m unittest discover -s data/videos/source/series-assets/claude-code-viral/tests
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HOME = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HOME))
try:
    import look

    INKS = set(json.loads((HOME / "skeleton/video/src/look/look.json").read_text(encoding="utf-8"))["color"])
except (ImportError, OSError) as e:  # 退回还没有画风的旧代码上，要每条都报没过，不能一引就崩
    look, INKS, WHY = None, set(), e
ROLES = {"Bubble", "Chat", "claude", "Cord", "Laptop", "plug", "pointer", "socket", "tag"}


class Space(unittest.TestCase):
    """在临时目录里摆一份共用的，加两集：s02 没发布，s03 锁在 v1。整个文件只摆一次，每条用例完了把动过的还原。"""

    root: Path | None = None

    def setUp(self) -> None:
        if look is None:
            self.fail(f"没过：这里没有共用的画风（{WHY}）")
        if Space.root is None:
            self.build()
        self.home, self.eps = Space.root / "series-assets" / HOME.name, Space.root / "episodes" / HOME.name
        self.new, self.old = self.eps / "s02-tool-use", self.eps / "s03-permission"
        self.look = Space.copy
        self.addCleanup(self.restore)

    def build(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        unittest.addModuleCleanup(tmp.cleanup)
        root = Path(tmp.name)
        home, eps = root / "series-assets" / HOME.name, root / "episodes" / HOME.name
        shutil.copytree(HOME / "skeleton", home / "skeleton")
        for name in ("look.py", "README.md"):
            shutil.copy(HOME / name, home)
        spec = importlib.util.spec_from_file_location("look_copy", home / "look.py")
        self.look = Space.copy = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.look)
        for slug in ("s02-tool-use", "s03-permission"):
            (eps / slug).mkdir(parents=True)
            (eps / slug / "pipeline.toml").write_text(f'[episode]\nslug = "{slug}"\n', encoding="utf-8")
            self.ok("sync", slug)
            (eps / slug / "script/narration.md").write_text("## P0 开头\n", encoding="utf-8")
            (eps / slug / "video/src/scenes/bench.ts").write_text("export const UP = 1;\n", encoding="utf-8")
        self.ok("pin", "s03-permission", "v1")
        Space.root, Space.was = root, {p: p.read_bytes() for p in root.rglob("*") if p.is_file()}

    @staticmethod
    def restore() -> None:
        for p in [p for p in Space.root.rglob("*") if p.is_file() and p not in Space.was]:
            p.unlink()
        for p, data in Space.was.items():
            if not p.is_file() or p.read_bytes() != data:
                p.write_bytes(data)
        for d in sorted((d for d in Space.root.rglob("*") if d.is_dir() and not any(d.iterdir())), reverse=True):
            d.rmdir()

    def run_look(self, *argv: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = self.look.main(list(argv))
        return code, out.getvalue()

    def ok(self, *argv: str) -> str:
        code, out = self.run_look(*argv)
        self.assertEqual(code, 0, out)
        return out

    def red(self, *want: str, argv: tuple[str, ...] = ("check",)) -> str:
        code, out = self.run_look(*argv)
        self.assertEqual(code, 1, out)
        for w in want:
            self.assertIn(w, out)
        return out

    def edit(self, path: Path, old: str, new: str) -> None:
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), encoding="utf-8")


class Sync(Space):
    def test_fresh_episode_passes(self) -> None:
        """新集刚同步完就该是绿的，种子文件都给了，课号填好了。"""
        self.assertIn("2 集，都对", self.ok("check"))
        self.assertIn("README.md#s02", (self.new / "script/planning.md").read_text(encoding="utf-8"))
        self.assertTrue((self.new / "video/src/scenes/index.ts").is_file())

    def test_sync_updates_only_unpublished(self) -> None:
        """清单 2：改共用的一处再 sync，没发布的换新，锁过的一个字节不动，检查照过。"""
        before = {p: p.read_bytes() for p in self.old.rglob("*") if p.is_file()}
        self.edit(self.home / "skeleton/video/src/look/look.json", '"subtitle": 48', '"subtitle": 50')
        out = self.ok("sync")
        self.assertIn("s02-tool-use 换了 1 个文件", out)
        self.assertIn("s03-permission 锁在 v1，没动", out)
        self.assertIn('"subtitle": 50', (self.new / "video/src/look/look.json").read_text(encoding="utf-8"))
        self.assertEqual(before, {p: p.read_bytes() for p in self.old.rglob("*") if p.is_file()})
        self.ok("check")

    def test_removed_shared_file_goes_away(self) -> None:
        """清单 2：共用那份删掉的文件，没发布的集跟着删。"""
        (self.home / "skeleton/script/voice-onsets.py").unlink()
        self.ok("sync")
        self.assertFalse((self.new / "script/voice-onsets.py").exists())
        self.assertTrue((self.old / "script/voice-onsets.py").exists())
        self.ok("check")

    def test_python_leftovers_are_not_shared(self) -> None:
        """跑过共用脚本会留下 __pycache__，那不是共用件：记进锁单的话，换台机器、换个干净目录就报共用件不见了。"""
        junk = self.home / "skeleton/script/__pycache__/voice-onsets.cpython-314.pyc"
        junk.parent.mkdir(exist_ok=True)
        junk.write_bytes(b"x")
        self.ok("sync")
        self.assertFalse((self.new / junk.relative_to(self.home / "skeleton")).exists(), "没过：.pyc 也拷进集里、记进锁单了")
        junk.unlink()
        self.ok("check")

    def test_forgot_to_sync(self) -> None:
        """清单 3：改了共用的忘了 sync。"""
        self.edit(self.home / "skeleton/video/src/look/look.json", '"subtitle": 48', '"subtitle": 50')
        out = self.red("✗ s02-tool-use", "video/src/look/look.json  共用的改了还没同步")
        self.assertIn("✓ s03-permission", out)

    def test_shared_file_touched_in_episode(self) -> None:
        """清单 3：在集里动了共用件一个字节；这时候 sync 也不能把人家的改动盖掉。"""
        with (self.new / "video/src/look/kit.ts").open("a", encoding="utf-8") as f:
            f.write(" ")
        self.red("✗ s02-tool-use", "video/src/look/kit.ts  共用件在集里被改过")
        self.red("s02-tool-use 里有人改过共用件：video/src/look/kit.ts", argv=("sync",))

    def test_sync_never_buries_someone_elses_file(self) -> None:
        """集里自己写的 Main.tsx，套没套过画风都一样：先点名，一个字节不盖，锁单也不写；加了 --force 才盖。"""
        mine = "export const Main = () => null; // 我自己写的\n"
        main, lock = self.new / "video/src/Main.tsx", self.new / self.look.LOCK
        kit = self.new / "video/src/look/kit.ts"
        for state in ("套过", "还没锁单"):
            with self.subTest(state):
                main.write_text(mine, encoding="utf-8")
                if state == "还没锁单":
                    lock.unlink()
                    kit.write_text("export {};\n", encoding="utf-8")
                before = {p: p.read_bytes() for p in self.new.rglob("*") if p.is_file()}
                out = self.red("video/src/Main.tsx", "--force", argv=("sync", "s02-tool-use"))
                self.assertIn("改过共用件" if state == "套过" else "自己写的，跟共用件重名：video/src/Main.tsx、video/src/look/kit.ts", out)
                self.assertEqual(before, {p: p.read_bytes() for p in self.new.rglob("*") if p.is_file()})
                self.assertIn("盖掉了集里原来的 video/src/Main.tsx", self.ok("sync", "s02-tool-use", "--force"))
                self.assertEqual(main.read_bytes(), (self.home / "skeleton/video/src/Main.tsx").read_bytes())
                self.ok("check")

    def test_one_stuck_episode_does_not_hold_up_the_rest(self) -> None:
        """一集盖不了，排在后面的照样换新，退出码还是 1；--force 也不动锁住的。"""
        self.ok("unpin", "s03-permission")
        (self.new / "video/src/Main.tsx").write_text("// 改过\n", encoding="utf-8")
        self.edit(self.home / "skeleton/video/src/look/look.json", '"subtitle": 48', '"subtitle": 50')
        self.red("s02-tool-use 里有人改过共用件", "s03-permission 换了 1 个文件", argv=("sync",))
        self.ok("sync", "--force")
        self.ok("pin", "s03-permission", "v2")
        main = self.old / "video/src/Main.tsx"
        main.write_text("// 改过\n", encoding="utf-8")
        self.assertIn("s03-permission 锁在 v2，没动", self.ok("sync", "s03-permission", "--force"))
        self.assertEqual(main.read_text(encoding="utf-8"), "// 改过\n")

    def test_pinned_episode_touched(self) -> None:
        """清单 3：锁过的集被动了。"""
        with (self.old / "video/src/Main.tsx").open("a", encoding="utf-8") as f:
            f.write("\n")
        self.red("✗ s03-permission", "video/src/Main.tsx  共用件在集里被改过；这一集锁着")

    def test_pinned_episode_own_files(self) -> None:
        """清单 3：锁过的集，它自己的场景、落点表、稿子、参数也锁着。改了、少了、多了都点名；没锁的集随便改。"""
        mine = ("video/src/scenes/index.ts", "video/src/design/voice.ts", "script/narration.md", "pipeline.toml")
        for ep in (self.new, self.old):
            (ep / "video/src/scenes/bench.ts").unlink()
            (ep / "video/src/scenes/more.ts").write_text("export {};\n", encoding="utf-8")
            for rel in mine:
                with (ep / rel).open("a", encoding="utf-8") as f:
                    f.write("\n")
        out = self.red("✗ s03-permission", "video/src/scenes/bench.ts  锁住以后不见了", "video/src/scenes/more.ts  锁住以后多出来的", *(f"{rel}  锁住以后改过" for rel in mine))
        self.assertIn("✓ s02-tool-use", out)
        self.ok("unpin", "s03-permission")
        self.ok("check")

    def test_pinned_episode_generic_files(self) -> None:
        """锁的时候通用骨架那几个文件也记，改了、少了、多了都点名；没锁的集不管；解开就不记了。"""
        bones = ("video/src/Root.tsx", "video/src/timing.ts", "video/src/motion/window.ts", "video/tsconfig.json", "scripts/tts.py")
        for ep in (self.new, self.old):
            for rel in bones:
                (ep / rel).parent.mkdir(parents=True, exist_ok=True)
                (ep / rel).write_text("//\n", encoding="utf-8")
        self.ok("unpin", "s03-permission")
        self.ok("pin", "s03-permission", "v2")
        self.assertEqual(set(bones), set(json.loads((self.old / self.look.LOCK).read_text(encoding="utf-8"))["generic"]))
        self.ok("check")
        for ep in (self.new, self.old):
            (ep / "video/src/timing.ts").unlink()
            (ep / "video/src/types.ts").write_text("//\n", encoding="utf-8")
            for rel in ("video/src/Root.tsx", "video/tsconfig.json", "scripts/tts.py"):
                (ep / rel).write_text("// 动了\n", encoding="utf-8")
        out = self.red("✗ s03-permission", *(f"{x}  锁住以后改过" for x in ("video/src/Root.tsx", "video/tsconfig.json", "scripts/tts.py")), "video/src/timing.ts  锁住以后不见了", "video/src/types.ts  锁住以后多出来的")
        self.assertIn("✓ s02-tool-use", out)
        self.ok("unpin", "s03-permission")
        self.assertNotIn("generic", json.loads((self.old / self.look.LOCK).read_text(encoding="utf-8")))
        self.ok("check")

    def test_old_lock_without_generic_files_stays_green(self) -> None:
        """第一集 v3 那张锁单里没有这一项，没记过的不比，也不冒红。"""
        path = self.old / self.look.LOCK
        lock = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps({k: v for k, v in lock.items() if k != "generic"}), encoding="utf-8")
        (self.old / "video/src/Root.tsx").write_text("//\n", encoding="utf-8")
        self.ok("check")

    def test_pin_without_own_files(self) -> None:
        """锁单里没记它自己的文件，等于没锁住，也要红。"""
        path = self.old / self.look.LOCK
        lock = json.loads(path.read_text(encoding="utf-8"))
        path.write_text(json.dumps({k: v for k, v in lock.items() if k != "own"}), encoding="utf-8")
        self.red("✗ s03-permission", "没记这一集自己的文件")

    def test_missing_extra_and_unlocked(self) -> None:
        """清单 3：共用件丢了、look/ 里多了文件、整集没有锁单。"""
        (self.new / "video/src/look/move.ts").unlink()
        (self.new / "video/src/look/mine.ts").write_text("export {};\n", encoding="utf-8")
        (self.eps / "s04-hooks").mkdir()
        (self.eps / "s04-hooks/pipeline.toml").write_text("", encoding="utf-8")
        self.red("video/src/look/move.ts  共用件不见了", "video/src/look/mine.ts  look/ 里多出来的文件", "✗ s04-hooks", "没有锁单")

    def test_package_keeps_own_name(self) -> None:
        """package.json 的名字和简介归集自己，依赖版本归共用的。"""
        path = self.new / "video/package.json"
        pkg = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(pkg["name"], "s02-tool-use")
        path.write_text(json.dumps(pkg | {"description": "第二集"}, ensure_ascii=False), encoding="utf-8")
        self.ok("check")
        path.write_text(json.dumps(pkg | {"dependencies": pkg["dependencies"] | {"three": "0.1.0"}}), encoding="utf-8")
        self.red("video/package.json  共用件在集里被改过")

    def test_pin_refuses_a_red_episode(self) -> None:
        (self.new / "script/planning.md").unlink()
        self.red("s02-tool-use 还没查过，不能锁", argv=("pin", "s02-tool-use", "v1"))
        self.ok("unpin", "s03-permission")
        self.assertIn("本来就是最新的", self.ok("sync", "s03-permission"))


#: 清单 4：每种写法一个样本，后面是报错里该点名的原文。
BAD = [
    ("const c = '#ff0000';", "#ff0000"),
    ("const c = `1px solid #FFF`;", "#FFF"),
    ("const c = {border: '1px solid #ff000080'};", "#ff000080"),
    ("const c = 'rgb(255, 0, 0)';", "rgb(255"),
    ("const c = 'hsla(12 60% 50% / 1)';", "hsla(12"),
    ("const c = 'oklch(0.7 0.1 40)';", "oklch(0"),
    ("const c = 0xff8800;", "0xff8800"),
    ("const c = new THREE.Color(1, 0, 0);", "new THREE.Color("),
    ("c.setHSL(0.1, 1, 0.5);", ".setHSL("),
    ("m.material.color.set(x);", ".color.set("),
    ("q.fillStyle = 'white';", "fillStyle = '"),
    ("const s = {background: 'tomato'};", "background: 'tomato'"),
    ("const s = {color: 'red'};", "color: 'red'"),
    ("<rect fill=\"orange\" />;", 'fill="orange"'),
    ("const s = {fontFamily: MONO};", "fontFamily"),
    ("const s = {font: '700 40px PingFang SC'};", "font: '"),
    ("q.font = f;", ".font ="),
    ("new FontFace('x', u);", "FontFace"),
    ("import '@fontsource/inter';", "@fontsource"),
    ("const m = new THREE.MeshStandardMaterial({});", "new THREE.MeshStandardMaterial("),
    ("o.material = m;", ".material ="),
    ("s.add(new THREE.PointLight());", "new THREE.PointLight("),
    ("const e = new PerspectiveCamera(30);", "new PerspectiveCamera("),
    ("const r = new WebGLRenderer();", "new WebGLRenderer("),
    ("const s = new THREE.Scene();", "new THREE.Scene("),
    ("import u from './claude-mark.svg';", "claude-mark"),
    ("import u from './other.svg';", ".svg"),
    ("const i = new Image();", "new Image("),
    ("q.drawImage(i, 0, 0);", "drawImage("),
    ("new THREE.TextureLoader().load(u);", "TextureLoader"),
    ("<Img src={u} />;", "<Img"),
    ("import {mark} from '../look/cast';", "from '../look/cast'"),
    ("import {C} from '../design/theme';", "from '../design/theme'"),
    ("import {Panel} from '../components/motifs';", "from '../components/motifs'"),
    ("const claude = () => box(1, 1, 1, 0.1, 'white');", "const claude"),
    ("class Laptop {}", "class Laptop"),
    # 色名不紧跟在属性后面：条件式、常量、渐变
    ("q.fillStyle = hot ? 'orange' : 'white';", "orange"),
    ("q.fillStyle = hot ? 'white' : INK;", "fillStyle = hot ? '"),
    ("const s = {color: hot ? 'tomato' : 'ink'};", "tomato"),
    ("const s = {background: hot ? 'red' : 'blue'};", "blue"),
    ("<path fill={on ? '#245' : 'none'} />;", "#245"),
    ("<path stroke={on ? 'none' : 'Gold'} />;", "Gold"),
    ("<path fill={pick(on, '#245')} />;", "#245"),
    ("export const HOT = 'orange';", "orange"),
    ("const INKS = {hot: 'Crimson'};", "Crimson"),
    ("const EDGE = '1px solid red';", "1px solid red"),
    ("const s = {backgroundImage: 'linear-gradient(red, orange)'};", "linear-gradient(red, orange)"),
    ("const s = `linear-gradient(to right, gold 0%, ${c} 100%)`;", "gold"),
    ("const s = {background: 'white'};", "background: 'white'"),
    ("m.color.r = 1;", ".color.r ="),
    ("const s = {font: big ? 'code' : '700 40px serif'};", "font: big"),
    # 不换材质，只改它的参数
    ("o.material.roughness = 0.1;", ".material.roughness ="),
    ("(o.material as THREE.MeshStandardMaterial).metalness = 1;", ".metalness ="),
    ("const m = o.material; m.roughness *= 0.5;", ".roughness *="),
    ("Object.assign(o.material, {roughness: 0.1});", "roughness:"),
    # 不换颜色对象，在它上面改
    ("o.material.color.multiplyScalar(0.3);", ".color.multiplyScalar("),
    ("(o.material as THREE.MeshStandardMaterial).color.multiplyScalar(dim);", ".color.multiplyScalar("),
    ("o.material.color.offsetHSL(0.5, 0, 0);", ".offsetHSL("),
    ("c.offsetHSL(a, b, d);", ".offsetHSL("),
    ("m.emissive.addScalar(0.2);", ".emissive.addScalar("),
    ("m.sheenColor.set(x);", ".sheenColor.set("),
    ("const c = m.color; c.multiplyScalar(0.5);", "c.multiplyScalar("),
    ("const {color} = m; color.multiplyScalar(0.5);", "color.multiplyScalar("),
    ("m.color = m.color.clone().multiplyScalar(0.5);", ".color.clone().multiplyScalar("),
    # 取属性换个写法
    ("o['color'].set(tint);", "['color'].set("),
    ('o.material["color"].copy(tint);', '["color"].copy('),
    ("o.material['color']['r'] = 1;", "['color']['r'] ="),
    ("o?.color?.set(x);", ".color?.set("),
    ("o.material['roughness'] = 0.1;", "['roughness'] ="),
    ("q['fillStyle'] = 'white';", "['fillStyle'] = '"),
    ("const s = {'background': 'white'};", "'background': 'white'"),
    # 颜色函数里全是变量
    ("const pen = `rgb(${r}, ${g}, ${b})`;", "rgb(${r}, ${g}, ${b})"),
    ("const wash = `rgba(${r}, ${g}, ${b}, ${k})`;", "rgba(${r}"),
    ("const s = 'rgb(' + [r, g, b].join() + ')';", "rgb("),
    ("const s = `hsl(${h} ${k} ${l})`;", "hsl(${h}"),
    ("const s = `color-mix(in srgb, ${a}, ${b})`;", "color-mix(in"),
    # 渐变里还写着别的词
    ("const s = {backgroundImage: 'radial-gradient(closest-side, red, transparent)'};", "radial-gradient(closest-side"),
    ("const s = {backgroundImage: 'conic-gradient(in oklch longer hue, red, blue)'};", "conic-gradient(in oklch"),
    ("const s = 'repeating-linear-gradient(45deg in oklch, red, blue 10px)';", "repeating-linear-gradient(45deg"),
    ("const s = 'conic-gradient(from 45deg, white, black)';", "conic-gradient(from"),
    ("g.addColorStop(0, 'white');", ".addColorStop(0, '"),
    # 整数当颜色
    ("const skin = {color: 16711680};", "color: 16711680"),
    ("const wall = {at: 1, 'color': 65280};", "'color': 65280"),
    ("m.color = on ? 16711680 : 255;", "color = on ? 16711680"),
    ("const skin = {emissive: 0xff};", "emissive: 0xff"),
    ("const c = 0XFF_88_00;", "0XFF_88_00"),
    # 三四位全是数字的井号，挂在颜色的名字底下，或者旁边有线宽，就是颜色；#333 这样重复的也是
    ("const s = {color: '#133'};", "color: '#133'"),
    ("const s = {color: on ? 'ink' : '#133'};", "#133"),
    ("const BG = '#369';", "#369"),
    ("const EDGE = '1px solid #133';", "1px solid #133"),
    ("const c = '#333';", "#333"),
    ("const s = {color: 'Gold'};", "color: 'Gold'"),
    ("const lineColor = on ? 'Gold' : x;", "Gold"),
]
#: 看着像、其实没问题的写法，不能误报。
FINE = """
// 注释里写 #ff0000、new THREE.Color(1, 0, 0) 都不算
/* rgb(1, 2, 3)
   fontFamily */
const url = 'https://example.com/a#fade'; // 网址里的井号
text(q, '白字', 0, 0, 1, {color: 'white', font: 'code'});
const s = {background: 'transparent', fill: 'none', color: 'ink'};
const n = 0x10;
const claudeTile = claude();
(o.material as THREE.Material).opacity = 0.5;
g.scale.setScalar(0.8);
if (a.font === b) {}
const t = `第 ${n} 行 ${x ? `#${n}` : ''}`;
const at = c.word('p1-01', '红灯', 'red'); // 念到的词、写给人看的字，碰巧是色名
const says = c.t({zh: '橙子', en: 'orange'});
const line = ['Claude is orange', '把 red 改成 blue', './red', 'to the right'];
const ink = {color: hot ? 'white' : 'ink', font: big ? 'text' : 'code'};
q.fillStyle = look.color[hot ? 'ink' : 'mute'];
const lesson = '#133'; // 课号、PR 号
text(q, c.t({zh: '第 #133 课', en: 'Lesson #133'}), 1, 2, 1.2);
const row = {color: 'ink', no: '#254', list: ['#546', 'Issue #1234']};
export const LIST = ['red.txt', 'gold.png', 'red/blue.txt'];
text(q, 'Gold', 1, 2, 1.2);
text(q, 'orange', 1, 2, 1.2);
const tiers = [{name: 'Gold'}, {name: 'Silver'}];
type Light = 'red' | 'green';
type Shown = {
  color:
    | 'red'
    | 'green';
};
const lamp = (light: 'red' | 'green') => (light === 'red' ? 1 : 'green' !== light ? 2 : 3);
switch (light) { case 'red': break; }
o.material.transparent = true;
(o.material as THREE.Material)['transparent'] = true;
const away = new THREE.Vector3(1, 0, 0).multiplyScalar(2).add(b);
g.scale.multiplyScalar(0.8);
const at = {color: inks[on ? 1 : 0], ratio: 0.5, total: 16711680};
const shade = look['color'];
const was = m.color.getHexString();
v.addColorStop(0, 'transparent');
v.addColorStop(1, `${hex('pc')}33`);
const told = '颜色函数写 rgb()。 color.set 在第 3 节';
"""


class Scan(Space):
    def test_every_bad_sample_is_named(self) -> None:
        """清单 4：场景里自己写颜色、字体、材质，或者直接读图标文件，点名文件和行。"""
        for code, found in BAD:
            with self.subTest(code):
                hits = look.scan(f"// 第一行\n\n{code}\n", INKS, ROLES)
                self.assertTrue(any(line == 3 and found in what for line, what, _ in hits), hits)

    def test_fine_samples_pass(self) -> None:
        self.assertEqual(look.scan(FINE, INKS, ROLES), [])

    def test_line_numbers_survive_odd_layout(self) -> None:
        """一串点号拆成几行写、方括号里有空格、前面垫一大段注释，报的还是原来那一行、原来那句话。"""
        src = f"/* {'字 ' * 4000}\n */\no.material\n  .color\n  .multiplyScalar(0.3);\nq\n  [ 'fillStyle' ] = 'white';\nconst s = {{\n  ['background']: 'gold',\n}};\n"
        hits = [(line, what) for line, what, _ in look.scan(src, INKS, ROLES)]
        self.assertEqual(hits, [(4, ".color .multiplyScalar("), (7, "[ 'fillStyle' ] = '"), (9, "['background']: 'gold'")])
        fold = "const s = {\n  color:\n    on\n      ? '#245'\n      : 'ink',\n};\n"  # 条件式太长，prettier 会折成这样
        self.assertEqual([(line, "#245" in what) for line, what, _ in look.scan(fold, INKS, ROLES)], [(4, True)])

    def test_shared_code_defines_every_rule_target(self) -> None:
        """固定角色的名单是从 cast.ts 现读的，读空了这条规则就白写了。"""
        src = (HOME / "skeleton/video/src/look/cast.ts").read_text(encoding="utf-8")
        self.assertLessEqual(ROLES, set(re.findall(r"^export (?:const|class|function) (\w+)", src, re.M)))

    def test_check_points_at_file_and_line(self) -> None:
        """清单 4：从命令行走一遍，文件和行号都要对。"""
        path = self.new / "video/src/scenes/P0Bad.tsx"
        path.write_text("import {stage} from '../look';\n\nexport const c = '#ff0000';\n", encoding="utf-8")
        self.edit(self.new / "video/src/scenes/index.ts", "import type", "import {c} from './P0Bad';\nimport type")
        self.red("✗ s02-tool-use", "video/src/scenes/P0Bad.tsx:3  #ff0000")

    def test_helper_files_are_scanned_too(self) -> None:
        """清单 4：不是场景的文件、样式表也扫；通用骨架自带的那几个不扫。"""
        (self.new / "video/src/design/mine.css").write_text("p { font-family: x }\np { color: #f00 }\np { border: 1px solid red; color: white }\n", encoding="utf-8")
        (self.new / "video/src/design/theme.ts").write_text("export const C = {bg: '#07090c'};\n", encoding="utf-8")
        css = "video/src/design/mine.css"
        self.assertNotIn("theme.ts", self.red(f"{css}:1  font-family", f"{css}:2  #f00", f"{css}:3  1px solid red", f"{css}:3  white"))

    def test_voice_table_is_scanned(self) -> None:
        """清单 4：落点表归集自己写，也扫。"""
        (self.new / "video/src/design/voice.ts").write_text("export const VOICE = {};\nexport const HOT = '#ff0000';\n", encoding="utf-8")
        self.red("video/src/design/voice.ts:2  #ff0000")

    def test_scene_registry(self) -> None:
        """写了没登记的幕、登记了章节表里没有的幕，都要红。"""
        (self.new / "video/src/scenes/P1Lost.tsx").write_text("export {};\n", encoding="utf-8")
        self.red("video/src/scenes/P1Lost.tsx  写了没登记")
        (self.new / "video/src/chapters.json").write_text('[{"scene": "P0", "title": "开头"}]', encoding="utf-8")
        self.edit(self.new / "video/src/scenes/index.ts", "SCENES: Acts = {}", "SCENES: Acts = {P9: P1Lost}")
        self.edit(self.new / "video/src/scenes/index.ts", "import type", "import {P1Lost} from './P1Lost';\nimport type")
        self.assertNotIn("写了没登记", self.red("登记的幕是 P9，章节表里是 P0"))


class Icon(Space):
    def test_recoloured_icon(self) -> None:
        """清单 5：图标文件改了颜色。集里改红，共用那份改也红。"""
        self.edit(self.new / "video/src/look/claude-mark.svg", "#D97757", "#C96442")
        self.red("✗ s02-tool-use", "claude-mark.svg  图标只能是官方的 #D97757，现在是 #C96442")
        self.edit(self.home / "skeleton/video/src/look/claude-mark.svg", "#D97757", "#141413")
        self.red("✗ 共用那份", "claude-mark.svg  图标文件被改过")

    def test_stretched_icon(self) -> None:
        """清单 5：上场时宽高不等比。代码里先拦一道，渲出来的在 test_frames.py 再拦一道。"""
        for code in ("tile.scale.set(1.4, 1, 1);", "tile.scale.x = 1.4;", "tile.scale.y *= 0.8;"):
            with self.subTest(code):
                self.assertTrue(any("等比" in why for *_, why in look.scan(code, INKS, ROLES)))
        self.assertEqual(look.scan("tile.scale.set(s, s, s);", INKS, ROLES), [])


class Book(Space):
    def test_seventeen_rows(self) -> None:
        """清单 9：手册里 17 讲一讲一行，锚点都在；少一行、重一行都红。"""
        self.ok("check")
        self.edit(self.home / "README.md", '<a id="s09"></a>', "")
        self.red("✗ 共用那份", "这几讲不对：s09")
        self.edit(self.home / "README.md", '<a id="s08"></a>', '<a id="s07"></a>')
        self.red("这几讲不对：s07、s08、s09")

    def test_planning_links_to_its_own_row(self) -> None:
        """清单 9：planning.md 没链到手册就红；链到别人那一讲也红。"""
        plan = self.new / "script/planning.md"
        self.edit(plan, "README.md#s02", "README.md#s05")
        self.red("✗ s02-tool-use", "没有链到手册画面表里 s02 一行")
        plan.write_text("# 策划案\n", encoding="utf-8")
        self.red("没有链到手册画面表里 s02 一行")

    def test_links_in_book_exist(self) -> None:
        """手册里指到仓库文件的链接都打得开。"""
        for target in re.findall(r"\]\((\./[^)#]+)", (HOME / "README.md").read_text(encoding="utf-8")):
            self.assertTrue((HOME / target).exists(), target)


if __name__ == "__main__":
    unittest.main()
