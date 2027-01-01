"""问主人合不合之前看一眼 PR（ask.py 的 --pr、--head）、说合以后等全绿（--green）的自测：python3 -I test_ask.py。测试名里写着清单几。
gh 和 orca 用假的，不上网。等的间隔用 ASK_EVERY 调短，整份几秒钟。"""
import importlib.util, io, itertools, json, os, pathlib, subprocess, sys, tempfile, traceback, unittest, unittest.mock

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("test_small_fixes", pathlib.Path(__file__).with_name("test_small_fixes.py"))
fixes = sys.modules[spec.name] = importlib.util.module_from_spec(spec); spec.loader.exec_module(fixes)
from test_small_fixes import HOME, SKILLS, mod, quiet, write

HEAD, OTHER = "3f02cc9201bf7f07265025be4b7ca8a8971bfdb7", "8d10cdd0d520a1362f98e961a92550a23b77b572"
RUN = "https://github.com/ThreeFish-AI/maxwell/actions/runs/53102710994/job/"
# 问到第几次就回 say/ 里的第几份，问完了一直回最后一份；旁边有同名 .bad 的当成没连上。两个假命令只写一次：macOS 头一回跑一个新文件要多等零点几秒
write(HOME / "bin", {"gh": """#!/bin/sh
cd "$ASK_TEST"; eval "$MEANWHILE"; echo "$*" >> gh.log; n=$(grep -c . gh.log); while [ ! -f "say/$n" ]; do n=$((n - 1)); done
if [ -f "say/$n.bad" ]; then cat "say/$n" >&2; exit 1; fi; cat "say/$n"
""", "orca": """#!/bin/sh
printf '%s\\0' "$@" > "$(mktemp "$ASK_TEST/sent.XXXXXX")"; [ "$ORCA_CODE" = 0 ] || echo "orca 说的错" >&2; exit "$ORCA_CODE"
"""})
for f in (HOME / "bin").iterdir(): f.chmod(0o755)
LOST = "error connecting to api.github.com\ncheck your internet connection or https://githubstatus.com"


def check(name, word="SUCCESS"):
    """一项检查，照 gh 吐出来的样子。word 写结论，还没跑完的写 IN_PROGRESS、QUEUED。"""
    done = word not in ("IN_PROGRESS", "QUEUED"); return {"__typename": "CheckRun", "name": name, "status": "COMPLETED" if done else word, "conclusion": word if done else "", "detailsUrl": RUN + name}


def pr(*checks, **more):
    return {"number": 57, "url": "https://github.com/ThreeFish-AI/maxwell/pull/57", "state": "OPEN", "headRefOid": HEAD, "mergeable": "MERGEABLE", "statusCheckRollup": list(checks), **more}


SCAN, SKIP = check("公开扫描"), check("网站", "SKIPPED")
RUNS, GREEN, RED = pr(SCAN, check("脚本", "IN_PROGRESS"), SKIP), pr(SCAN, check("脚本"), SKIP), pr(SCAN, check("脚本", "FAILURE"), SKIP)
TALK = ("--comment", "第 2 到 17 集的文案定稿了。", "--ask", "PR #57 合吗？", "--option", "合", "--option", "先不合")
GATE = ("--pr", "57", "--head", HEAD)
UNSURE = {**GREEN, "mergeable": "UNKNOWN"}


def forked(call, feed, env):
    """分一个进程跑 call，子进程的话一起接住：(退出码, 标准输出, 标准错误)。从命令行起一次要重新 import，机器忙的时候一秒多，这里几十次。"""
    with tempfile.TemporaryFile("w+") as out, tempfile.TemporaryFile("w+") as err:
        if not (pid := os.fork()):
            code = 70
            try:
                os.environ.update(env); os.dup2(out.fileno(), 1); os.dup2(err.fileno(), 2); sys.stdin = io.TextIOWrapper(io.BytesIO((feed or "").encode())); sys.stdout, sys.stderr = open(1, "w", closefd=False), open(2, "w", closefd=False)
                try: code = call()
                except SystemExit as e: print(e, file=sys.stderr); code = 1
                except BaseException: traceback.print_exc()
                sys.stdout.flush(); sys.stderr.flush()
            finally: os._exit(code)
        code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1]); out.seek(0); err.seek(0); return code, out.read(), err.read()


class Asks(unittest.TestCase):
    def ask(self, *args, gh=(), orca=0, limit=30, feed=None, meanwhile=":", cli=False, item=("94",), clock=None):
        """gh 依次回这几份，回字符串的当没连上，回 bytes 的原样吐。回 (退出码, 标准输出, orca 收到的每次调用)；meanwhile 是问 GitHub 时顺手跑的一句 sh，clock 见 clocked。"""
        self.d = d = pathlib.Path(tempfile.mkdtemp(dir=HOME)); write(d, {"gh.log": ""}); args = [*item, *map(str, args)]
        for n, x in enumerate(gh, 1): write(d / "say", {str(n): x if isinstance(x, (str, bytes)) else json.dumps(x, ensure_ascii=False), **({f"{n}.bad": ""} if isinstance(x, str) else {})})
        env = {"PATH": f"{HOME / 'bin'}:{os.environ['PATH']}", "ASK_TEST": str(d), "ORCA_CODE": str(orca), "MEANWHILE": meanwhile, "ORCA_CLI_COMMAND": str(HOME / "bin/orca"), "ASK_EVERY": "0.01", "ASK_LIMIT": str(limit)}
        if cli: r = subprocess.run([sys.executable, "-B", str(SKILLS / "action/scripts/ask.py"), *args], cwd=d, env={**os.environ, **env}, capture_output=True, text=True, timeout=90); code, out, err = r.returncode, r.stdout, r.stderr
        else:
            script = mod("action/scripts/ask.py"); script.ORCA = env["ORCA_CLI_COMMAND"]; code, out, err = forked(lambda: clock(script, args) if clock else script.main(args), feed, env)
        if {"--pr", "--head"} & set(args): self.assertEqual(err, "")  # 放后台跑的，话都在标准输出里
        self.times = len((d / "gh.log").read_text().splitlines()); return code, out, [x.read_text().split("\0")[:-1] for x in sorted(d.glob("sent.*"))]

    def sends(self, *args, talk=TALK, **how):
        """发了，只发一次，--pr、--head 没转给 orca。回打出来的话。"""
        code, out, sent = self.ask(*args, *talk, **how); self.assertEqual((code, sent), (0, [["bot", "item", "set", "94", *talk, "--status", "needs-you"]]), out); return out

    def holds(self, *said, args=GATE, talk=TALK, **how):
        """一个字没发，退出 1，说清为什么。"""
        code, out, sent = self.ask(*args, *talk, **how); self.assertEqual((code, sent), (1, []), out); self.assertIn("没有发", out)
        for x in said: self.assertIn(x, out)
        return out

    def green(self, *args, **how):
        """--green 那条：不带事项号，什么都不发给 orca。回 (退出码, 打出来的话)。"""
        code, out, sent = self.ask("--green", *(args or GATE), item=(), **how); self.assertEqual(sent, [], out); return code, out

    def passes(self, *args, **how):
        code, out = self.green(*args, **how); self.assertEqual(code, 0, out); return out

    def stops(self, *said, args=GATE, **how):
        code, out = self.green(*args, **how); self.assertEqual(code, 1, out)
        for x in said: self.assertIn(x, out)
        return out

    def clocked(self, *args, gh, item=()):
        """时钟是假的，睡多久走多久：间隔和上限用平时的，不真等。回 (退出码, 打出来的话, 发了几次, 每次睡几秒)。"""
        def clock(script, args):
            patrol, now, naps, left = mod("action/scripts/patrol.py"), [0.0], [], list(gh)
            def nap(s): naps.append(s); now[0] += s; self.assertLess(len(naps), 200, "到点了还在等")
            def ask(*_):
                if isinstance(x := left.pop(0) if left[1:] else left[0], str): raise patrol.Blind(x)
                return x
            for k in ("ASK_EVERY", "ASK_LIMIT"): os.environ.pop(k, None)
            with unittest.mock.patch.object(script.time, "sleep", nap), unittest.mock.patch.object(script.time, "monotonic", lambda: now[0]), unittest.mock.patch.object(patrol, "gh", ask):
                try: return script.main(args)
                except SystemExit as e: print(e); return 1
                finally: print("\n睡了" + json.dumps(naps))
        code, out, sent = self.ask(*args, item=item, clock=clock); out, _, naps = out.rpartition("\n睡了"); return code, out, len(sent), json.loads(naps)

    def test_清单1_还在跑_马上发_不等(self):
        out = self.sends(*GATE, gh=[RUNS], limit=1); self.assertEqual(self.times, 1, out); self.assertIn("还在跑：脚本", out); self.assertIn("--green --pr 57", out); self.assertIn("发出去了", out)
        for x in (GREEN, pr(), pr(statusCheckRollup=None), pr(SCAN, SKIP, check("脚本", "QUEUED"))):  # 一项检查都还没冒出来的也发，合之前 --green 会拦
            with self.subTest(x): self.sends(*GATE, gh=[x], limit=1); self.assertEqual(self.times, 1)
        self.assertIn("https://github.com/ThreeFish-AI/maxwell/pull/57", (self.d / "gh.log").read_text())  # 只写号的算 maxwell 的：主会话的家目录不是 git 仓库，gh 猜不出是哪个
        for gh, code, n in ((RUNS, 0, 1), (RED, 1, 0)):  # 从命令行真跑一遍
            got = self.ask(*GATE, *TALK, gh=[gh], limit=1, cli=True); self.assertEqual((got[0], len(got[2])), (code, n), got[1])

    def test_清单1_还没算出来有没有冲突_隔_20_秒再问_满_2_分钟照发(self):
        still = {**RUNS, "mergeable": "UNKNOWN"}
        for gh, n, naps in (([still], 1, 6), ([still, still, RUNS], 1, 2), ([still, {**RUNS, "mergeable": "CONFLICTING"}], 0, 1), ([still, RED], 0, 1), ([still, LOST], 0, 6), ([LOST, still], 1, 6)):
            with self.subTest(gh): code, out, sent, slept = self.clocked(*GATE, *TALK, gh=gh, item=("94",)); self.assertEqual((code, sent, slept), (1 - n, n, [20.0] * naps), out)

    def test_清单2_清单3_有一项红_点名带链接_跳过的不算(self):
        for no, yes in ((self.holds, lambda **k: self.sends(*GATE, **k)), (self.stops, self.passes)):
            out = no("脚本", RUN + "脚本", gh=[RED]); self.assertNotIn("网站", out); self.assertNotIn("公开扫描", out); self.assertEqual(self.times, 1)
            yes(gh=[pr(SCAN, SKIP, check("可有可无", "NEUTRAL"))])
            for word in ("CANCELLED", "TIMED_OUT", "STARTUP_FAILURE"):  # 排不到机器被取消的也不是绿的
                with self.subTest(word): no("脚本", word, gh=[pr(SCAN, check("脚本", word))])
            no("部署预览", "https://x.com/1", "还在跑：脚本", gh=[pr(check("脚本", "QUEUED"), {"__typename": "StatusContext", "context": "部署预览", "state": "ERROR", "targetUrl": "https://x.com/1"})])  # 老式的状态；已经红了就不陪着等

    def test_清单2_清单3_有冲突_头提交变了_合了关了(self):
        for no, yes in ((self.holds, self.sends), (self.stops, self.passes)):
            for x in (pr(SCAN, mergeable="CONFLICTING"), pr(mergeable="CONFLICTING"), {**RUNS, "mergeable": "CONFLICTING"}): no("冲突", gh=[x], limit=1); self.assertEqual(self.times, 1)  # 有冲突的 PR，GitHub 根本不跑检查，不能卡在「一项都没有」上
            for head in (OTHER, OTHER[:7]): no("头提交变了", HEAD, head, args=("--pr", "57", "--head", head), gh=[RUNS], limit=1)
            for head in (HEAD[:7], HEAD[:9].upper()): yes("--pr=57", f"--head={head}", gh=[GREEN])
            for state, said in (("MERGED", "已经合了"), ("CLOSED", "关了")): no(said, gh=[{**UNSURE, "state": state}], limit=1); self.assertEqual(self.times, 1)  # 合了的 PR 一直是 UNKNOWN，不拦就白等
        self.stops(HEAD, OTHER, gh=[RUNS, pr(SCAN, headRefOid=OTHER)])  # 等到一半又推了新的

    def test_清单3_从在跑到全绿_退出_0_说等了多久(self):
        out = self.passes(gh=[RUNS, RUNS, GREEN]); self.assertRegex(out, r"等了 \d+ 秒"); self.assertEqual(out.count("还在跑：脚本"), 1, out)  # 没变化的不反复打
        self.assertGreaterEqual(self.times, 4); self.passes("--pr=57", "--head", HEAD[:7], gh=[GREEN])
        for gh, want in (([RUNS, GREEN], 0), ([RED], 1)): code, out = self.green(gh=gh, cli=True); self.assertEqual(code, want, out)  # 从命令行真跑一遍

    def test_清单3_后面的检查还没冒出来_不当全绿(self):
        """靠 needs 排在后面的检查，前面的跑完才建。量过 33 次运行，31 次有这么一下：已有的全绿，「脚本」还没出现。"""
        self.stops("脚本", gh=[pr(SCAN), RUNS, RED]); self.passes(gh=[pr(SCAN), LOST, GREEN]); self.assertGreaterEqual(self.times, 4)
        self.passes(gh=[GREEN, RUNS, GREEN]); self.assertGreaterEqual(self.times, 4)  # 绿了又重跑，前一眼的绿不作数
        self.passes(gh=[pr(), pr(statusCheckRollup=None), GREEN]); self.assertGreaterEqual(self.times, 4); self.stops("一项检查都", gh=[pr()], limit=0.3)
        self.passes(gh=[UNSURE, UNSURE, GREEN]); self.assertGreaterEqual(self.times, 4); self.stops("冲突", gh=[UNSURE], limit=0.3)  # 冲突没算出来，这边不放过

    def test_清单3_中间连不上_接着等(self):
        out = self.passes(gh=[RUNS, LOST, b"<html>502</html>", GREEN]); self.assertIn("error connecting", out)
        code, out, _, naps = self.clocked("--green", *GATE, gh=[RUNS, LOST]); self.assertEqual((code, sum(naps)), (1, 1800), out)  # 到点那次也没连上，还说得出哪几项没完
        for x in ("等满 30 分钟", "脚本", "error connecting"): self.assertIn(x, out)

    def test_清单3_平时_20_秒一次_最多_30_分钟_说哪几项没完(self):
        code, out, sent, naps = self.clocked("--green", *GATE, gh=[pr(SCAN, check("脚本", "IN_PROGRESS"), check("全部通过", "QUEUED"))]); self.assertEqual((code, sent, naps), (1, 0, [20.0] * 90), out); self.assertNotIn("公开扫描", out)
        for x in ("等满 30 分钟", "脚本", "全部通过"): self.assertIn(x, out)

    def test_清单3_写错了_当场说(self):
        for said, *args in (("--pr", "--green"), ("一起写", "--green", "--pr", "57"), ("至少 7 位", "--green", "--pr", "57", "--head", ""), ("事项号", "94", "--green", *GATE), ("事项号", "--green", *GATE, *TALK), ("事项号", "--green", *GATE, "--basis", "x | a.py:3")):
            with self.subTest(args): code, out, sent = self.ask(*args, item=(), gh=[GREEN]); self.assertEqual((code, sent, self.times), (1, [], 0), out); self.assertIn(said, out)

    def test_清单4_提问时连不上_隔_20_秒再问_满_2_分钟不发(self):
        code, out, sent, naps = self.clocked(*GATE, *TALK, gh=[LOST], item=("94",)); self.assertEqual((code, sent, naps), (1, 0, [20.0] * 6), out)
        for x in ("没有发", "2 分钟", "error connecting"): self.assertIn(x, out)
        for x in (LOST, b"", b"null", b"[]", b"{}", b"\xff\xfe", b"<html>502</html>"):  # 空的、少字段的、不是文字的，都当没连上
            with self.subTest(x): self.sends(*GATE, gh=[x, RUNS], limit=3); self.assertEqual(self.times, 2); self.holds("没连上", gh=[x], limit=0.1)

    # 都带着 PR 号，左边在问合不合，右边不是
    MERGING = """PR #57 合吗？ | PR #57 现在合吗？ | PR#57合不合？ | pr 57 合并吗？ | 把#57合了行吗？ | 合并 PR #57 吗？ | PR #57 合进 main 吗？ | 见 https://github.com/o/r/pull/57，合吗？ | PR #49 的检查全绿以后就合，行吗？ | PR #57 行不行，合？
        | 四个改地址的 PR 合吗（rsi #75、maxwell #48、skills #8）？ | PR #57 合还是先不合？ | PR #57 整合好了，合吗？ | Merge PR #57? | PR #57 合，同时发布，行吗？ | PR #57 能不能合？"""
    OTHERS = """这版片子行吗？ | 这个 PR 合并吗？ | 合吗？ | PR 3 个都绿，合吗？ | 这 57 条合并吗？ | PR #57 的配色合适吗？ | PR #57 这么写合理吗？ | PR #57 的两段结合得好吗？ | 综合看，PR #57 的文案行吗？ | PR #57 符合你的意思吗？ | PR #57 那两页合成一页吗？
        | PR #57 合完发到线上 Wiki 吗？ | PR #57 合了以后，旧的删掉吗？ | PR #57 合并后发布吗？ | PR #57 合进 main 以后发布吗？ | PR #57 合之前你再看一遍吗？ | PR #57 先不合，等 #58，行吗？"""

    def test_清单5_问合不合没给_pr_不发_别的照发(self):
        out = self.holds("--pr 57 --head", "后台", args=()); self.assertEqual(self.times, 0, out)
        self.sends(talk=("--comment", "PR #57 的样片在附件里。", "--ask", "这版片子行吗？")); self.assertEqual(self.times, 0)
        number = mod("action/scripts/ask.py").merging
        for want, text in ((True, self.MERGING), (False, self.OTHERS)):
            for x in map(str.strip, text.split("|")):
                with self.subTest(x): self.assertEqual(bool(number([("--comment", "PR #1 合吗？"), ("--ask", x)])), want)
        (HOME / "q.md").write_text("PR #57 合吗？\n"); self.holds("--pr 57", args=(), talk=("--ask-file", HOME / "q.md"))  # 问题写在文件里的也认

    def test_依据不全_马上报_不问_GitHub(self):
        talk = ("--comment", "改了 165 条。", *TALK[2:]); self.holds("没依据：改了 165 条。", talk=talk, gh=[RUNS]); self.assertEqual(self.times, 0)
        out = self.holds("没依据：改了 165 条。", "--pr 57", args=(), talk=talk); self.assertEqual(out.count("没有发"), 2)  # 两样都缺，一次说完
        code, out, sent = self.ask(*GATE, *talk, "--basis", "165 条 | a.py:3", gh=[GREEN]); self.assertEqual((code, len(sent)), (0, 1), out); self.assertNotIn("--basis", sent[0])

    def test_写错了_当场说_不白等(self):
        """人手写错的。空的 --head 多半是 $( ) 没跑成，它是任何提交号的开头，放过去就白拦了。"""
        for said, *args in (("一起写", "--pr", "57"), ("一起写", "--head", HEAD), ("一起写", *GATE, "--pr", "58"), ("至少 7 位", "--pr", "57", "--head", ""), ("至少 7 位", "--pr", "57", "--head", HEAD[:6]), ("至少 7 位", "--pr", "57", "--head", "main"),
                            ("号或网址", "--pr", "五七", "--head", HEAD), ("号或网址", "--pr", "https://x.com/o/r/pull/57", "--head", HEAD), ("对不上", "--pr", "58", "--head", HEAD), ("没写内容", "--head", HEAD, "--pr")):
            with self.subTest(args): self.holds(said, args=(), talk=(*TALK, *args), gh=[GREEN]); self.assertEqual(self.times, 0)
        for x in ("GraphQL: Could not resolve to a PullRequest with the number of 57. (repository.pullRequest)", "To get started with GitHub CLI, please run:  gh auth login"): 
            for no in (self.holds, self.stops): no(x, gh=[x]); self.assertEqual(self.times, 1)  # 没有这个 PR、没登录，等也没用
        patrol = mod("action/scripts/patrol.py")
        with unittest.mock.patch.object(patrol, "HOME", self.d / "没有这个目录"):  # 本机起不来 gh 也一样，没装的报错是同一句
            for no in (self.holds, self.stops): self.assertNotIn("分钟", no("No such file", limit=1))
        for x in ("#57", "https://github.com/ThreeFish-AI/maxwell/pull/57/files?a=1#b"): self.sends("--pr", x, "--head", HEAD, gh=[GREEN])

    def test_等的时候要发的文件改了_不发(self):
        """等 GitHub 的工夫里同一个草稿文件又写了别的，照着发就是没核过依据的话。"""
        f = str(HOME / "draft.md"); put = pathlib.Path(f).write_text
        for how, said in ((f"echo 换成别的了 > {f}", "改过"), (f"rm -f {f}", "读不出来")):
            put("定稿了。\n"); self.holds(said, talk=("--comment-file", f, *TALK[2:]), gh=[GREEN], meanwhile=how)
        put("定稿了。\n"); self.sends(*GATE, talk=("--comment-file", f, *TALK[2:]), gh=[GREEN]); self.sends(*GATE, talk=("--comment-file", "-", *TALK[2:]), gh=[GREEN], feed="从标准输入来的。\n")

    def test_orca_没收_说没发出去(self):
        code, out, sent = self.ask(*GATE, *TALK, gh=[GREEN], orca=3); self.assertEqual((code, len(sent)), (3, 1)); self.assertNotIn("发出去了", out)
        for x in ("orca 说的错", "没有发", "3"): self.assertIn(x, out)

    def test_每种状态都试一遍_只有一种能发(self):
        """开没开、头提交、冲突、检查，四样各种取值全配一遍：四样都对才算绿，少一样就说得出在等什么或者为什么不发。"""
        look = mod("action/scripts/ask.py").look; old = lambda state: {"context": "老式", "state": state}
        good = [[SCAN], [SCAN, SKIP], [SKIP], [old("SUCCESS"), SCAN], [{"name": "没写 status", "conclusion": "SUCCESS"}]]; bad = [[], None, [check("脚本", "QUEUED")], [SCAN, check("脚本", "FAILURE")], [{}], [{"name": "跑完了没写结论", "status": "COMPLETED", "conclusion": None}], [{**SCAN, "status": "QUEUED"}], [old("PENDING")], [old("EXPECTED")], [old("FAILURE")], [check("新词", "没见过的")]]
        for state, head, merge, got in itertools.product(("OPEN", None, "MERGED", "CLOSED"), (HEAD, OTHER), ("MERGEABLE", "CONFLICTING", "UNKNOWN", None), good + bad):
            with self.subTest(state=state, head=head, merge=merge, got=got):
                no, wait, green = look(pr(state=state, headRefOid=head, mergeable=merge, statusCheckRollup=got), HEAD[:9]); fine = state in ("OPEN", None) and head == HEAD and merge == "MERGEABLE" and got in good
                self.assertEqual((bool(green), bool(no or wait)), (fine, not fine)); self.assertFalse(no and wait)


if __name__ == "__main__":
    if not unittest.main(exit=False).result.wasSuccessful(): print("没过"); sys.exit(1)
