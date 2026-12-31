"""日报、周报、月报的验收：python3 -I skills/_evals/test_report.py。不联网，不碰真的家目录。

假的 orca 和 gh 是同一份脚本（FAKE），照旁边的 world.json 回答，不认得的参数照样报错。
现在几点由 CHILD 那一层定，等几秒再试也在那里跳过：没有一条拿秒数当线。
调假的 orca 和 gh 也在那一层直接应答，不另起进程：忙的机器起一个要一秒，一次收材料要调十几回。带 REAL=1 的那几条照样真起。"""
import atexit, datetime as dt, html.parser, importlib.util, json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
REPORT = ROOT / "skills/daily-brief/scripts/report.py"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="maxwell-report-")).resolve()
atexit.register(shutil.rmtree, TMP, ignore_errors=True)  # 临时家目录跑完就删
sys.dont_write_bytecode = True
TZ = dt.timezone(dt.timedelta(hours=8))
KEY = "sk-ant-" + "a1" * 20  # 拼出来的，不是真的

CHILD = """import io, os, pathlib, runpy, subprocess, sys, time
now = float(sys.argv[1]); sys.argv = sys.argv[2:]; time.time = lambda: now; time.sleep = lambda s: None
real, fakes = subprocess.run, {os.environ["ORCA_CLI_COMMAND"]: "orca", "gh": "gh"}; bin = pathlib.Path(os.environ["ORCA_CLI_COMMAND"]).parent
def run(cmd, *a, **k):
    if cmd[0] not in fakes or os.environ.get("REAL"): return real(cmd, *a, **k)
    out, err, code, me = io.StringIO(), io.StringIO(), 0, bin / fakes[cmd[0]]
    try: exec(compile(me.read_text(), me, "exec"), {"ARGV": [str(me), *cmd[1:]], "print": lambda s, file=None: (err if file else out).write(s + "\\n")})
    except SystemExit as e: code = e.code
    return subprocess.CompletedProcess(cmd, code, out.getvalue(), err.getvalue())
subprocess.run = run
runpy.run_path(sys.argv[0], run_name="__main__")"""

FAKE = r"""#!PYTHON -I
import json, pathlib, sys
argv = globals().get("ARGV") or sys.argv; here, me, a = pathlib.Path(argv[0]).parent, pathlib.Path(argv[0]).name, argv[1:]
w = json.loads((here / "world.json").read_text())
def no(why):  # 真的 orca 报错写在 stdout，gh 写在 stderr
    if me == "orca": print(json.dumps({"id": "1", "ok": False, "error": {"code": "bad", "message": why}}, ensure_ascii=False))
    else: print(why, file=sys.stderr)
    sys.exit(1)
if me in w["down"]: no(w["down"][me])
def take(many, *flags):  # 只认这几个带值的参数，别的一律报错
    got, i = {}, many
    while i < len(a):
        if a[i] in ("--json", "--all") and me == "orca": i += 1; continue
        if a[i] not in flags: no(f"Unknown flag {a[i]} for command: {' '.join(a[:many])}")
        got[a[i]] = a[i + 1]; i += 2
    return got
def page(rows, start, size, name):
    part = rows[start:start + size]; more = start + size < len(rows)
    return {name: part, **({"nextCursor": str(start + size)} if more else {})}
if me == "orca":
    if "--json" not in a: no("要带 --json")
    if a[:3] == ["bot", "item", "list"]:
        f = take(3, "--bot", "--limit", "--cursor")
        if f.get("--bot") != "Bot": no("Name the bot with --bot")
        if "--all" not in a: no("只列了开着的")
        got = page(w["items"], int(f.get("--cursor", 0)), 4, "items")
    elif a[:3] == ["bot", "item", "show"]:
        f = take(4, "--after"); got = page(w["events"].get(a[3], []), int(f.get("--after", 0)), 2, "events")
        if a[3] in w["mute"]: no(f"事项 {a[3]} 打不开")
    elif a[:2] == ["automations", "list"]: take(2); got = {"automations": w["automations"]}
    elif a[:2] == ["automations", "runs"]: got = {"runs": w["runs"].get(take(2, "--id")["--id"], [])}
    else: no("没有这条命令：" + " ".join(a))
    print(json.dumps({"id": "1", "ok": True, "result": got}, ensure_ascii=False))
elif a[:2] == ["search", "prs"]:
    f = take(2, "--author", "--owner", "--visibility", "--merged-at", "--state", "--limit", "--json")
    if f["--author"] != "@me": no("只问自己的")
    rows = [p for p in w["prs"] if p["repository"]["nameWithOwner"].split("/")[0] == f.get("--owner") and (p["public"] or f.get("--visibility") != "public")]
    if "--merged-at" in f: lo, hi = f["--merged-at"].split(".."); rows = [p for p in rows if p["merged"] and lo <= p["closedAt"] <= hi]
    else: rows = [p for p in rows if not p["merged"]] if f["--state"] == "open" else no("问的是哪种")
    print(json.dumps([{k: p[k] for k in f["--json"].split(",")} for p in rows][:int(f["--limit"])], ensure_ascii=False))
elif a[:2] == ["pr", "view"]:
    p = next((p for p in w["prs"] if p["repository"]["nameWithOwner"] == take(3, "-R", "--json")["-R"] and str(p["number"]) == a[2]), None) or no("没有这个 PR")
    print(json.dumps({"state": "MERGED" if p["merged"] else "OPEN", "mergedAt": p["closedAt"] if p["merged"] else None}))
elif a[:2] == ["pr", "list"]: print("[]")
else: no("没有这条命令：" + " ".join(a))
"""

BRIEF = """**12 月 31 日 周四**：外面的头一件事。

### 必须知道

1. **甲工具今天停更**（12-30）。作者没说原因。跟你的关系：装过的先停用。[公告](https://example.com/a) [讨论](https://example.com/a2)

### 值得看

2. **乙模型开源**（12-30）。参数 2B，协议宽松。跟你的关系：本机跑得动，先不换。[原文](https://example.com/b)

### GitHub 新上榜

3. **丙家/丙仓库**（今天 +495，共 4.7 万）：一个配音模型。协议带附加条款，试不试你定。[GitHub](https://example.com/c)
"""
HOT = """
### 近 30 天大家在讨论什么

**AI 和 Agent**

- **戊话题吵翻了**（12-25）：两边各有各的道理，300 多条评论。[讨论](https://example.com/d)

**一般时事**

- **己事件过去一个月**（12-02）：影响面大。[原文](https://example.com/e)

没读到：丁来源（超时）。
"""


# ---------- 造数据 ----------

def T(text):
    """「12-30 09:20」是 2026 年的，跨年的写全。回毫秒。"""
    return int(dt.datetime.fromisoformat(text if text[:2] == "20" else f"2026-{text}").replace(tzinfo=TZ).timestamp() * 1000)


def iso(text): return dt.datetime.fromtimestamp(T(text) / 1000, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def item(n, title, made, status="in_progress", shut=None, moved=None, **more):
    return {"number": n, "title": title, "status": status, "createdAt": T(made), "closedAt": T(shut) if shut else None, "lastActivityAt": T(moved or shut or made),
            "updatedAt": T(moved or shut or made), "links": [], "doneMeans": "能用", "wait": None, "question": None, **more}


def says(at, text, who="bot"): return {"id": f"e{T(at)}", "kind": "commented", "actor": {"kind": who}, "at": T(at), "data": {"text": text}}


def pr(repo, n, merged=None, made="12-29 10:00", title="feat(X): 一笔", public=True):
    return {"number": n, "title": title, "url": f"https://github.com/o/{repo}/pull/{n}", "repository": {"name": repo, "nameWithOwner": f"o/{repo}"}, "closedAt": iso(merged) if merged else "0001-01-01T00:00:00Z",
            "createdAt": iso(made), "isDraft": False, "merged": bool(merged), "public": public}


def world(**more):
    """头一份日报那天（12-31 周四 09:20）的样子。数字都是手算的，见 DAY。"""
    return {"items": [item(16, "主聊天里问你的一件", "12-31 08:30", "needs_you", question={"text": "留不留？"}), item(14, "试过不合适的", "12-30 15:00", "canceled", "12-31 08:00"), item(15, "四个技能搬家", "12-27 09:20", moved="12-30 22:00"),
                      item(12, "换一版声音", "12-26 10:00", "done", "12-30 20:00"), item(13, "补一条检查", "12-30 12:00", "done", "12-30 18:00"), item(17, "以后再说", "12-30 10:00", "planned"), item(11, "旧账清完", "12-26 10:00", "done", "12-28 10:00")],
            "events": {"12": [says("12-30 19:55", "配好了：https://github.com/o/vibe-video/pull/5")], "13": [says("12-30 17:50", "开了 https://github.com/o/maxwell/pull/10 。"), says("12-30 17:56", "合了。"), says("12-30 17:57", "好。", "owner")],
                       "15": [says("12-30 22:00", "搬了一半。")], "16": [says("12-31 08:30", "留不留？")], "11": [says("12-28 09:00", "https://github.com/o/maxwell/pull/9")], "14": [says("12-31 08:00", "不做了。")], "17": []},
            "prs": [pr("maxwell", 10, "12-30 17:55"), pr("vibe-video", 5, "12-31 01:00"), pr("maxwell", 9, "12-28 09:30"), pr("private-plan", 3, "12-30 12:00", public=False, title="不公开的那一笔"), pr("maxwell", 11)],
            "automations": [{"id": "a1", "name": "每日简报", "enabled": True, "once": None, "bot": {"botId": "b1"}}, {"id": "a9", "name": "别人家的定时", "enabled": True, "once": None, "bot": {"botId": "b9"}}],
            "runs": {"a1": [{"scheduledFor": T("12-31 09:00"), "status": "completed"}]}, "down": {}, "mute": [], **more}


DAY = {"done": 2, "merged": 2, "left": 2, "oldest": 4, "new": 3, "dropped": 1, "cycle": 56.0}  # 12-30 09:20 到 12-31 09:20：做完 12、13；新开 13、14、16；手上 15、16；15 开了整 4 天；106 小时和 6 小时的中位数
NOW = "12-31 09:20"


def result(what="检查补上了", **more):
    return {"project": "Maxwell", "what": what, "metric": {"name": "漏掉的检查", "unit": "处", "from": 3, "to": 0, "target": 0}, "why": "以后漏不掉。", "proof": "[maxwell#10](https://github.com/o/maxwell/pull/10)", **more}


def plan(what, date="2027-01-08", **more): return {"date": date, "project": "Maxwell", "what": what, "done_when": "你点头", "refs": [], **more}


RETRO = {"wanted": "一次过", "got": "打回一次", "because": "没先跑验收", "change": "动手前先跑", "file": "MEMORY.md"}


def fill(x, **more):
    """把架子填成能存的样子，再盖上 more。"""
    x["headline"] = "做完两件事，搬家还差一轮评审。"; x["results"] = [result()]
    for p in x["projects"]: p.update(state="on", say="照常。")
    for b in x["back"]: b.update(mark="yes")
    x["plan"] = [plan(f"算到 {dt.datetime.fromtimestamp(x['to'] / 1000, TZ):%m-%d %H:%M} 那份立的")]  # 每份立的不一样，做到了的才不会又留在下一份里
    if x["kind"] == "weekly": x["retro"] = [RETRO]
    return {**x, **more}


class Page(html.parser.HTMLParser):
    """把网页拆开：每个页签里看得见的字、全部链接、脚本段数、on… 属性。"""
    def __init__(self, text):
        super().__init__(); self.names, self.said, self.links, self.scripts, self.on, self.at, self.tab = {}, {"": ""}, [], 0, [], "", None
        self.source = text; self.feed(text); self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs); self.scripts += tag == "script"; self.on += [k for k in a if k.startswith("on")]; self.links += [a["href"]] if tag == "a" else []
        if a.get("role") == "tab": self.tab = a["aria-controls"]
        if a.get("role") == "tabpanel": self.at = a["id"]; self.said[self.at] = ""

    def handle_endtag(self, tag):
        if tag == "main": self.at = ""

    def handle_data(self, s):
        if self.tab: self.names[s.strip()] = self.tab; self.tab = None
        elif self.lasttag not in ("script", "style"): self.said[self.at] += s

    def __getitem__(self, name): return self.said[self.names[name]]


class Case(unittest.TestCase):
    maxDiff, real = None, False  # real：假的 orca 和 gh 真起进程

    def setUp(self):
        if not REPORT.exists(): self.fail("没过：还没有 skills/daily-brief/scripts/report.py")
        self.d = pathlib.Path(tempfile.mkdtemp(dir=TMP)); self.h, self.bin, self.at, self.sent = self.d / "home", self.d / "bin", {}, {}; self.bin.mkdir(); (self.d / "user").mkdir()
        for name in ("orca", "gh"): (self.bin / name).write_text(FAKE.replace("PYTHON", sys.executable)); (self.bin / name).chmod(0o755)
        self.put("bot.json", {"id": "b1", "name": "Bot"}); self.put("MEMORY.md", "# Memory\n- 2026-12-30 你定的：新记的一条。\n"); self.put("SOUL.md", "我是谁")
        self.put("data/brief/config/projects.json", {"owners": ["o"], "repos": {"o/maxwell": "Maxwell"}, "words": [["搬家", "Maxwell"], ["声音", "配音"]]})
        self.world(world())

    # ---------- 家里和外面 ----------
    def put(self, name, body):
        f = self.h / name; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)); return f

    def world(self, w): self.w = w; (self.bin / "world.json").write_text(json.dumps(w, ensure_ascii=False))

    def brief(self, text=BRIEF, at="12-31 09:10"):
        day = f"{dt.datetime.fromtimestamp(T(at) / 1000, TZ):%Y-%m-%d}"; self.put(f"data/brief/briefs/{day}.md", text)
        self.put("data/brief/state/last_done.json", {"at": dt.datetime.fromtimestamp(T(at) / 1000, TZ).isoformat(), "brief": f"data/brief/briefs/{day}.md"})

    # ---------- 跑 ----------
    def cli(self, now, *args, script=REPORT, **env):
        """回（退出码，打印的全部）。会卡住的到点就算没过。"""
        e = {k: v for k, v in os.environ.items() if k != "ORCA_CHAT_SCRATCH_DIR"}
        e |= {"MAXWELL_HOME": str(self.h), "HOME": str(self.d / "user"), "ORCA_CLI_COMMAND": str(self.bin / "orca"), "PATH": f"{self.bin}:{e.get('PATH', '/usr/bin:/bin')}", "TZ": "Asia/Shanghai", "GIT_CONFIG_GLOBAL": "/dev/null", **({"REAL": "1"} if self.real else {}), **env}
        os.utime(self.h / "MEMORY.md", (T(now) / 1000,) * 2)  # 复盘要认文件什么时候改的：当成刚改过，跟这台机器今天几号无关
        r = subprocess.run([sys.executable, "-I", "-B", "-c", CHILD, str(T(now) / 1000), str(script), *args], capture_output=True, text=True, timeout=300, env=e, cwd=self.d)
        self.assertNotIn("Traceback", r.stderr, "不许拿一串报错收场"); return r.returncode, r.stdout + r.stderr

    def ok(self, got): self.assertEqual(got[0], 0, got[1]); return got[1]

    def begin(self, kind, now, *more):
        """回（材料，草稿）。草稿放在哪，照它打印的认。"""
        out = self.ok(self.cli(now, "begin", kind, *more)); self.at[kind] = pathlib.Path(re.search(r"草稿的架子在 `?([^`，]+)`?，", out)[1]); return out, self.draft(kind)

    def draft(self, kind): return json.loads(self.at[kind].read_text())

    def save(self, kind, now, x=None, at=None, **env):
        """存最近收的那一份，或 at 指的那一份。x 不给就照上回的再存一遍。"""
        self.sent[kind] = x = self.sent[kind] if x is None else x; at = at or self.at[kind]; at.write_text(x if isinstance(x, str) else json.dumps(x, ensure_ascii=False)); return self.cli(now, "save", kind, str(at), **env)

    def report(self, kind, now, *args, **more):
        """收材料、填、存，一口气走完。回（数据，聊天里那段，网页）。"""
        _, x = self.begin(kind, now, *args); out = self.ok(self.save(kind, now, fill(x, **more))); return self.newest(kind), out, self.page(kind)

    def files(self, kind, tail="json"): return sorted((self.h / "data/private-reports" / kind).glob(f"*.{tail}"))
    def newest(self, kind): return max((json.loads(f.read_text()) for f in self.files(kind)), key=lambda x: x["to"])
    def page(self, kind): return Page(max(self.files(kind, "html"), key=lambda f: json.loads(f.with_suffix(".json").read_text())["to"]).read_text())
    def book(self): return json.loads((self.h / "data/private-reports/ledger.json").read_text())

    def stopped(self, got, *says, kind="daily"):
        """不让存：退出码 1，该点名的都点到，什么都没落盘。"""
        self.assertEqual(got[0], 1, got[1]); [self.assertIn(s, got[1]) for s in says]; self.assertFalse(self.files(kind), "没过也存了"); return got[1]


# ---------- 数字和账本 ----------

class Numbers(Case):
    def test_清单1_数字跟手算的一样_私有仓库和还没开工的不算(self):
        self.real = True; text, x = self.begin("daily", NOW); self.assertEqual((x["from"], x["to"]), (T("12-30 09:20"), T(NOW)))
        for s in ("补一条检查", "搬了一半", "#10 feat(X): 一笔", "每日简报：跑完 1 次", "新记的一条"): self.assertIn(s, text)
        for s in ("不公开的那一笔", "别人家的定时"): self.assertNotIn(s, text)
        self.ok(self.save("daily", NOW, fill(x))); self.assertEqual(self.newest("daily")["numbers"]["now"], DAY)

    def test_清单1_同一段重跑不多记(self):
        a, *_ = self.report("daily", NOW); book = self.book(); _, x = self.begin("daily", NOW, "--from", "2026-12-30T09:20"); self.ok(self.save("daily", NOW, fill(x)))
        self.assertEqual(self.newest("daily")["numbers"], a["numbers"]); self.assertEqual({k: self.book()[k] for k in ("items", "prs")}, {k: book[k] for k in ("items", "prs")}); self.assertEqual(len(self.files("daily")), 1, "同一段重写就盖掉")

    def test_清单1_周报的数按这一周重算_不拿日报去加(self):
        self.report("daily", "12-30 09:20"); self.report("daily", NOW); x, *_ = self.report("weekly", "2027-01-03 10:05")
        self.assertEqual((x["from"], x["to"]), (T("12-27 10:00"), T("2027-01-03 10:00")))
        self.assertEqual({k: x["numbers"]["now"][k] for k in DAY}, {"done": 3, "merged": 3, "left": 2, "oldest": 7, "new": 3, "dropped": 1, "cycle": 48.0}, "15 是 12-27 09:20 开的，不算这一周新开")
        self.assertEqual(x["numbers"]["now"]["kept_below"], [1, 1], "其间两份日报，第二份交代了一条")

    def test_清单1_事项重新打开就不再算做完_又搁回去的不算在手上(self):
        self.report("daily", NOW); w = world(); w["items"][4] |= {"status": "in_progress", "closedAt": None, "lastActivityAt": T("12-31 10:00")}; w["items"][2] |= {"status": "planned", "lastActivityAt": T("12-31 10:00")}; self.world(w)
        x, *_ = self.report("daily", "12-31 21:00", "--from", "2026-12-30T09:20"); self.assertEqual({k: x["numbers"]["now"][k] for k in ("done", "left")}, {"done": 1, "left": 2}, "手上是 13 和 16")

    def test_清单1_事项先认PR的仓库_没有的按词_都不中归其他(self):
        x, *_ = self.report("daily", NOW); of = {n: i["project"] for n, i in self.book()["items"].items()}
        self.assertEqual(of, {"11": "Maxwell", "12": "vibe-video", "13": "Maxwell", "14": "其他", "15": "Maxwell", "16": "其他"}, "12 的标题中了「配音」那个词，可它有 PR，认 PR 的仓库；没列名字的仓库用自己的名字")
        self.assertEqual(x["by_project"], [{"name": "Maxwell", "done": 1, "merged": 1}, {"name": "vibe-video", "done": 1, "merged": 1}])

    def test_清单1_别人的和私有仓库的链接不算挂了PR(self):
        w = world(); w["events"]["15"] = [says("12-30 22:00", "参考 https://github.com/other/tool/pull/8 和 https://github.com/o/private-plan/pull/3")]; self.world(w); self.begin("daily", NOW); self.assertEqual(self.book()["items"]["15"]["project"], "Maxwell", "按标题里的「搬家」认")

    def test_清单1_头一天就知道以前的PR挂在哪件事上(self):
        self.begin("daily", NOW); self.assertEqual(self.book()["prs"]["https://github.com/o/maxwell/pull/9"]["item"], 11, "11 这一段没动过，头一次记账也要把它的评论读一遍")


# ---------- 计划和检查 ----------

class Checks(Case):
    def before(self):
        """12-30 那份立了 4 条计划，回 12-31 的草稿。"""
        self.report("daily", "12-30 09:20", plan=[plan("合搬家的 PR", "2026-12-30"), plan("修那条检查", "2026-12-30"), plan("看新配音", "2026-12-31"), plan("出第一份周报", "2027-01-05")]); return self.begin("daily", NOW)[1]

    def again(self, x, *says):
        code, out = self.save("daily", NOW, x); self.assertEqual(code, 1, out); [self.assertIn(s, out) for s in says]; self.assertEqual(len(self.files("daily")), 1, "没过也存了"); return out

    def test_清单2_上次的计划一条不漏_点名是哪一条(self):
        x = fill(self.before()); self.assertEqual(len(x["back"]), 4); keep = [plan("出第一份周报", "2027-01-05")]
        marks = [{"mark": "yes"}, {"mark": "no", "say": "因为在等 macOS 机器"}, {"mark": "drop", "say": "因为换了做法"}, {"mark": "later"}]; full = [{**b, **m} for b, m in zip(x["back"], marks)]
        out = self.again({**x, "back": full[:1] + full[2:], "plan": keep}, "修那条检查"); self.assertNotIn("看新配音", out)
        self.again({**x, "back": [full[0], {**full[1], "say": "没来得及"}, *full[2:]], "plan": keep}, "修那条检查", "因为")
        self.again({**x, "back": [{**full[0], "mark": "later"}, *full[1:]], "plan": keep}, "合搬家的 PR", "日子")
        self.again({**x, "back": [{**full[0], "text": "换个说法"}, *full[1:]], "plan": keep}, "合搬家的 PR")
        self.again({**x, "back": full}, "出第一份周报", "plan")  # 还没到的要留在新计划里，不然下回就没人问了
        self.ok(self.save("daily", NOW, {**x, "back": full, "plan": keep})); self.assertEqual(self.newest("daily")["numbers"]["now"]["kept"], [1, 3], "还没到日子的不算")

    def test_清单2_还没到日子的先替你留在新计划里(self):
        self.assertEqual([p["what"] for p in self.before()["plan"]], ["看新配音", "出第一份周报"])

    def test_清单2_一条计划都没写的不让存(self):
        _, x = self.begin("daily", NOW); self.stopped(self.save("daily", NOW, fill(x, plan=[])), "plan", "至少", "接下来")

    def test_清单3_缺的一次列全(self):
        _, x = self.begin("daily", NOW); x = fill(x, headline="长" * 121, results=[result("没凭据的", proof=""), result("没数字的", metric=None)], plan=[plan("没日子的", ""), plan("日子不存在的", "2026-13-45")]); x["projects"][0] |= {"state": "risk", "next": {"date": "2027-01-05", "what": "合"}}
        out = self.stopped(self.save("daily", NOW, x), "120 字", "没凭据的", "凭据", "没数字的", "no_number", x["projects"][0]["name"], "lack", "没日子的", "日子不存在的"); self.assertGreaterEqual(out.count("\n- "), 6)
        x = fill(self.draft("daily"), headline="短", results=[result("没数字的", metric=None, no_number="只是搬家")]); x["projects"][0] |= {"state": "risk", "say": "照常。", "next": {"date": "2027-01-05", "what": "合", "lack": "一轮评审"}}; x["plan"] = [plan("有日子的")]; self.ok(self.save("daily", NOW, x))

    def test_清单3_凭据只认真有的文件和网址(self):
        _, x = self.begin("daily", NOW); (self.d / "outside.md").write_text("家目录外面的"); self.put("data/drafts/a.md", "有")
        for proof in ("`../outside.md`", str(self.d / "outside.md").join("``"), "`data/drafts/none.md`", "[看](javascript:alert(1))"): self.stopped(self.save("daily", NOW, fill(x, results=[result(proof=proof)])), "凭据")
        self.ok(self.save("daily", NOW, fill(x, results=[result(proof="`data/drafts/a.md`")])))

    def test_清单3_草稿写坏了说清是哪里(self):
        _, x = self.begin("daily", NOW); good = fill(x)
        for bad, says in (({**good, "results": "一句话"}, "results"), ({**good, "plan": ["一句话"]}, "plan"), ({**good, "papers": []}, "papers"), ({**good, "kind": "weekly"}, "周报"), ({**good, "kind": []}, "种类"), ({**good, "headline": None}, "headline"), ({**good, "missing": [None]}, "missing 第 1 条"), ({**good, "results": [result(metric="3 处")]}, "metric"), ({**good, "results": [result(metric={"name": "甲", "to": float("nan")})]}, "metric"), ({**good, "results": [result(metric={"name": 5, "to": 1})]}, "metric"), ({**good, "projects": [{"name": "甲", "state": "on", "say": "好", "done": "一条"}]}, "projects 第 1 条的 done"), ({**good, "projects": [{"name": "甲", "state": "on", "say": "好", "gates": ["评审"]}]}, "甲")): self.stopped(self.save("daily", NOW, bad), says)
        self.stopped(self.save("daily", NOW, '{"kind": '), self.at["daily"].name)


# ---------- 算哪一段 ----------

class Windows(Case):
    def test_清单4_周日出过周报_周一从周日十点接着算_计划还是问上一份日报的(self):
        self.report("daily", "2027-01-01 09:20", plan=[plan("周五立的计划", "2027-01-04")]); self.report("weekly", "2027-01-03 10:05", plan=[plan("周报立的计划", "2027-01-08")]); _, x = self.begin("daily", "2027-01-04 09:20")
        self.assertEqual((x["from"], x["to"]), (T("2027-01-03 10:00"), T("2027-01-04 09:20"))); self.assertEqual(len(x["back"]), 1); self.assertIn("周五立的计划", x["back"][0]["text"])

    def test_清单4_周日没出过_从上一份日报接着算(self):
        self.report("daily", "2027-01-01 09:20"); _, x = self.begin("daily", "2027-01-04 09:20"); self.assertEqual(x["from"], T("2027-01-01 09:20"))

    def test_清单4_周报晚几小时补跑_还是只算到周日十点(self):
        x, *_ = self.report("weekly", "2027-01-03 18:40"); self.assertEqual((x["from"], x["to"]), (T("12-27 10:00"), T("2027-01-03 10:00"))); self.assertEqual(self.files("weekly")[0].name, "2027-01-03.json")
        _, y = self.begin("daily", "2027-01-04 09:20"); self.assertEqual(y["from"], T("2027-01-03 10:00"))
        z, *_ = self.report("weekly", "2027-01-11 08:00"); self.assertEqual((z["from"], z["to"]), (T("2027-01-03 10:00"), T("2027-01-10 10:00")), "拖到周一早上也一样")

    def test_清单4_周日十点以前补的是上一周(self):
        _, x = self.begin("weekly", "2027-01-03 09:59"); self.assertEqual(x["to"], T("12-27 10:00"))

    def test_清单4_今天出过了就说一声_不另写一份(self):
        self.report("daily", NOW); code, out = self.cli("12-31 15:00", "begin", "daily"); self.assertEqual(code, 1); self.assertIn("出过了", out)
        self.report("weekly", "2027-01-03 10:05"); code, out = self.cli("2027-01-03 11:00", "begin", "weekly"); self.assertEqual(code, 1); self.assertIn("01-03 10:00", out)

    def test_清单4_照着提示再算一段_接得上前一份的计划(self):
        self.report("daily", "12-31 09:20:37", plan=[plan("今早立的")]); code, out = self.cli("12-31 18:00:05", "begin", "daily"); self.assertEqual(code, 1); more = re.search(r"--from (\S+)", out)[1]
        _, x = self.begin("daily", "12-31 18:00:05", "--from", more); self.assertEqual((x["from"], x["to"]), (T("12-31 09:20:37"), T("12-31 18:00:05"))); self.assertEqual([b["text"].split(" → ")[1] for b in x["back"]], ["今早立的"])

    def test_清单4_周中另要的一份不挪动下一份周报_它立的计划当周就问(self):
        asked = lambda x: sorted(b["text"].split(" → ")[1] for b in x["back"]); self.report("weekly", "12-27 10:05", plan=[plan("上周立的")]); self.report("weekly", "12-31 21:00", "--from", "2026-12-27T10:00", "--to", "2026-12-31T21:00", plan=[plan("周中立的")]); _, x = self.begin("weekly", "2027-01-03 10:05")
        self.assertEqual((x["from"], x["to"], asked(x)), (T("12-27 10:00"), T("2027-01-03 10:00"), ["上周立的", "周中立的"])); y = fill(x); self.ok(self.save("weekly", "2027-01-03 10:05", {**y, "back": [b for b in y["back"] if "周中立的" not in b["text"]]})); _, z = self.begin("weekly", "2027-01-10 10:05"); self.assertEqual(asked(z), ["周中立的", "算到 01-03 10:00 那份立的"], "漏了没交代的，下一份还问")
        _, x = self.begin("weekly", "2027-01-03 10:05", "--from", "2026-12-27T10:00"); self.ok(self.save("weekly", "2027-01-03 10:05", fill(x))); _, z = self.begin("weekly", "2027-01-10 10:05"); self.assertEqual(asked(z), ["算到 01-03 10:00 那份立的"], "交代过的不再问")

    def test_清单4_周报填到一半_另要一份_两份都存得下_立的计划下一份都问(self):
        due = "2027-01-03 10:05"; asked = lambda x: sorted(b["text"].split(" → ")[1] for b in x["back"]); self.report("weekly", "12-27 10:05", plan=[plan("上周立的")]); _, x = self.begin("weekly", due); mine, half = self.at["weekly"], fill(x, headline="填到一半", plan=[plan("例行那份立的")]); mine.write_text(json.dumps(half)); was = {f: f.read_bytes() for f in self.h.glob("data/private-reports/*-weekly*")}
        for more, end, name in ((("--from", "2026-12-27T10:00", "--to", "2027-01-03T10:40"), "2027-01-03 10:40", "另要的那份立的"), ((), "2027-01-03 10:00", "")):  # 问到此刻的；同一段又收一遍的
            _, y = self.begin("weekly", "2027-01-03 10:40", *more); self.assertEqual(y["to"], T(end)); self.assertNotEqual(self.at["weekly"], mine); self.assertEqual({f: f.read_bytes() for f in was}, was, "草稿和材料都没动")
            if name: self.ok(self.save("weekly", "2027-01-03 10:45", fill(y, plan=[plan(name)])))
        self.ok(self.save("weekly", "2027-01-03 11:00", half, at=mine)); self.assertEqual(sorted(json.loads(f.read_text())["to"] for f in self.files("weekly")), [T("12-27 10:00"), T("2027-01-03 10:00"), T("2027-01-03 10:40")]); self.assertFalse(mine.exists(), "存过的草稿不留着")
        code, out = self.cli("2027-01-03 11:00", "save", "weekly"); self.assertEqual(code, 1); self.assertIn(self.at["weekly"].name, out); self.assertNotIn(f"{mine.name}（", out)  # 不写明存哪份，就把还没存的列出来，不替你挑
        _, z = self.begin("weekly", "2027-01-10 10:05"); self.assertEqual((z["from"], asked(z)), (T("2027-01-03 10:00"), ["例行那份立的", "另要的那份立的"])); self.ok(self.save("weekly", "2027-01-10 10:05", fill(z))); _, z = self.begin("weekly", "2027-01-17 10:05"); self.assertEqual(asked(z), ["算到 01-10 10:00 那份立的"], "交代过的不再问")
        for frm, to, want in (("2026-12-01", "2027-01-01", [1, 1]), ("2027-01-01", "2027-02-01", [2, 2])): x, *_ = self.report("monthly", "2027-02-01 09:20", "--from", frm, "--to", to); self.assertEqual(x["numbers"]["now"]["kept_below"], want, "十二月那两份交代的是同一条，只算一回；一月那份交代了两条")

    def test_清单4_日报填到一半_又收一份_两份都存得下_立的计划明天都问(self):
        self.report("daily", "12-30 09:20"); _, x = self.begin("daily", NOW); mine, half = self.at["daily"], fill(x, plan=[plan("早上那份立的")]); mine.write_text(json.dumps(half)); _, y = self.begin("daily", "12-31 09:25"); self.assertEqual(json.loads(mine.read_text()), half)
        self.ok(self.save("daily", NOW, half, at=mine)); self.ok(self.save("daily", "12-31 09:40", fill(y, plan=[plan("又收的那份立的")]))); self.assertEqual(len(self.files("daily")), 3); _, z = self.begin("daily", "2027-01-01 09:20"); self.assertEqual((z["from"], sorted(b["text"].split(" → ")[1] for b in z["back"])), (T("12-31 09:25"), ["又收的那份立的", "早上那份立的"]))
        old = self.at["daily"]; os.utime(old, (old.stat().st_mtime - 8 * 86400,) * 2); self.begin("daily", "2027-01-01 09:30"); self.assertFalse(old.exists(), "没存的放 7 天"); self.assertTrue(self.at["daily"].exists())

    def test_清单4_没有新记录的工作日也出_总览里写一句(self):
        self.report("daily", NOW); _, x = self.begin("daily", "2027-01-01 09:20"); self.assertTrue(x["empty"]); out = self.ok(self.save("daily", "2027-01-01 09:20", fill(x, results=[], headline="停了一天。")))
        for s in (self.page("daily")["总览"], out, self.files("daily", "md")[-1].read_text()): self.assertIn("这一段没有新记录", s)


# ---------- 简报 ----------

class Outside(Case):
    def test_清单5_登记过的每条都在外面的消息里_必须知道的还进总览和聊天(self):
        self.brief(); x, out, page = self.report("daily", NOW); tab = page["外面的消息"]
        for s in ("甲工具今天停更", "作者没说原因", "装过的先停用", "乙模型开源", "参数 2B，协议宽松", "丙家/丙仓库", "今天 +495，共 4.7 万", "协议带附加条款", "必须知道", "值得看", "GitHub 新上榜"): self.assertIn(s, tab)
        self.assertLessEqual({f"https://example.com/{k}" for k in ("a", "a2", "b", "c")}, set(page.links))
        for s in ("甲工具今天停更", "装过的先停用"): self.assertIn(s, page["总览"]); self.assertIn(s, out)
        for s in ("乙模型开源", "丙仓库"): self.assertNotIn(s, page["总览"]); self.assertNotIn(s, out, "整份简报不贴进聊天")
        self.assertNotIn("甲工具", json.dumps(x, ensure_ascii=False), "数据里只指到那份简报，不抄一份"); self.assertIn("data/brief/briefs/2026-12-31.md", json.dumps(x))

    def test_清单5_头一行那句最重要的事_网页全文聊天里都在最前(self):
        self.brief(); _, out, page = self.report("daily", NOW); text = self.files("daily", "md")[0].read_text(); tab = page["外面的消息"]; chat = out[out.index("**日报"):]; [self.assertIn("外面的头一件事。", s) for s in (tab, chat, text)]; self.assertLess(tab.index("外面的头一件事。"), tab.index("必须知道"))
        for s in (chat, text): self.assertEqual(s.count("外面的头一件事。"), 1); self.assertLess(s.index("外面的头一件事。"), s.index("甲工具今天停更"))
        self.assertGreater(chat.index("外面的头一件事。"), chat.index("| 项目 |")); self.brief(BRIEF.replace("### 必须知道", "### 值得看的")); out = self.ok(self.save("daily", NOW)); self.assertIn("外面的头一件事。", out, "没有「必须知道」的那天也在"); self.assertNotIn("甲工具今天停更", out)

    def test_清单5_没采到时日报照出_写明没读到(self):
        self.brief(at="12-30 09:10"); _, out, page = self.report("daily", NOW)
        for s in (page["外面的消息"], page["总览"], out): self.assertIn("今天的简报", s); self.assertIn("没读到", s)
        self.assertNotIn("甲工具", page.source, "昨天那份不能当今天的")

    def test_清单5_登记的那份打不开_也说清(self):
        self.brief(); (self.h / "data/brief/briefs/2026-12-31.md").unlink(); _, out, page = self.report("daily", NOW); self.assertIn("没读到", page["外面的消息"]); self.assertIn("2026-12-31.md", out)
        self.put("data/brief/state/last_done.json", {"at": "2026-12-31T09:10:00+08:00", "brief": "../../outside.md"}); (self.d.parent / "outside.md").write_text("家目录外面的一句"); self.assertNotIn("外面的一句", self.ok(self.save("daily", NOW)) + self.page("daily").source)
        self.brief(); f = self.h / "data/brief/briefs/2026-12-31.md"; f.write_bytes(f.read_bytes() + b"\xff\xfe\n"); self.assertIn("甲工具今天停更", self.ok(self.save("daily", NOW)))

    def test_清单5_周一带近30天的_也都在(self):
        self.brief(BRIEF.replace("12 月 31 日 周四", "1 月 4 日 周一") + HOT, "2027-01-04 09:10"); _, out, page = self.report("daily", "2027-01-04 09:20")
        for s in ("近 30 天大家在讨论什么", "AI 和 Agent", "戊话题吵翻了", "300 多条评论", "一般时事", "己事件过去一个月", "丁来源（超时）", "甲工具今天停更"): self.assertIn(s, page["外面的消息"])
        self.assertIn("https://example.com/e", page.links); self.assertNotIn("戊话题", out)

    def test_清单5_隔天再存昨天那份_还认昨天的简报(self):
        self.brief(); _, x = self.begin("daily", NOW); self.ok(self.save("daily", NOW, fill(x))); self.brief(BRIEF.replace("甲工具", "庚工具"), "2027-01-01 09:10"); out = self.ok(self.save("daily", "2027-01-01 09:20", fill(x, headline="改了一句。")))
        self.assertIn("甲工具今天停更", out); self.assertNotIn("庚工具", self.page("daily").source); self.assertEqual(len(self.files("daily")), 1)

    def test_清单5_网址里带括号的也点得开(self):
        self.brief(BRIEF.replace("(https://example.com/a)", "(https://zh.wikipedia.org/wiki/甲_(乙))")); *_, page = self.report("daily", NOW); self.assertIn("https://zh.wikipedia.org/wiki/甲_(乙)", page.links); self.assertIn("https://example.com/a2", page.links)

    def test_清单5_认不出格式的行也原样留着(self):
        self.brief(BRIEF + "\n一行没按格式写的话。\n\n4. 没加粗标题的一条。[原文](https://example.com/z)\n"); *_, page = self.report("daily", NOW); [self.assertIn(s, page["外面的消息"]) for s in ("一行没按格式写的话", "没加粗标题的一条")]; self.assertIn("https://example.com/z", page.links)


# ---------- 读不到 ----------

class Blind(Case):
    def seen(self, out, page, *says):
        for s in says: self.assertIn(s, out); self.assertIn(s, page["总览"])

    def test_清单6_事项读不到_那几样写没读到_GitHub那一半照出(self):
        self.real = True; self.world(world(down={"orca": "runtime_unavailable：Orca 没开"})); text, x = self.begin("daily", NOW); self.assertIn("Orca 没开", text); self.assertIn("maxwell", text)
        out = self.ok(self.save("daily", NOW, fill(x))); now = self.newest("daily")["numbers"]["now"]; page = self.page("daily"); self.seen(out, page, "事项", "Orca 没开")
        self.assertEqual(now["merged"], 2); self.assertEqual({now[k] for k in ("done", "new", "dropped", "left", "oldest", "cycle")}, {"没读到"}); self.assertIn("没读到", page["数据"])
        self.world(world()); y, *_ = self.report("daily", "12-31 21:00", "--from", "2026-12-30T09:20"); self.assertEqual({k: y["numbers"]["now"][k] for k in ("done", "merged")}, {"done": 2, "merged": 2}, "Orca 回来以后补上")

    def test_清单6_GitHub读不到_说清报错_隔天补回来(self):
        self.real = True; self.report("daily", "12-30 09:20"); self.world(world(down={"gh": "HTTP 502: Bad Gateway"})); x, out, page = self.report("daily", NOW); now = x["numbers"]["now"]; self.seen(out, page, "GitHub", "HTTP 502")
        self.assertEqual(now["merged"], "没读到"); self.assertEqual({k: now[k] for k in DAY if k != "merged"}, {k: v for k, v in DAY.items() if k != "merged"})
        self.world(world()); y, *_ = self.report("weekly", "2027-01-03 10:05"); self.assertEqual(y["numbers"]["now"]["merged"], 3, "断的那天也补上了")

    def test_清单6_一件事的经过打不开_别的照读(self):
        self.world(world(mute=["15"])); text, x = self.begin("daily", NOW); self.assertIn("事项 15 打不开", text); self.assertIn("补一条检查", text); self.ok(self.save("daily", NOW, fill(x))); self.assertEqual(self.newest("daily")["numbers"]["now"], DAY)

    def test_清单6_外面换了版本_字段名变了_说清是哪一样_别的照出(self):
        old = world(); self.world({**old, "items": [{("created" if k == "createdAt" else k): v for k, v in i.items()} for i in old["items"]]}); x, out, page = self.report("daily", NOW); self.seen(out, page, "事项", "createdAt"); self.assertEqual((x["numbers"]["now"]["done"], x["numbers"]["now"]["merged"]), ("没读到", 2))
        self.world({**old, "events": {**old["events"], "15": [{"text": "没有时间的一条"}]}, "automations": [{"id": "a1"}], "runs": 3}); text, x = self.begin("daily", NOW, "--from", "2026-12-30T09:20"); self.assertTrue([g for g in x["missing"] if "四个技能搬家" in g and "at" in g], x["missing"]); self.assertRegex(text, "定时任务跑得怎么样\n没读到"); self.assertIn("做完的事 2 件", text)
        self.world({**old, "prs": [{**p, "repository": {"owner": "o"}, "public": True} if p["number"] == 10 else p for p in old["prs"]]}); code, out = self.cli(NOW, "begin", "daily", "--from", "2026-12-30T09:20"); self.assertEqual(code, 0, out)
        self.world({**old, "items": [{**i, "closedAt": 10 ** 18} if i["number"] == 12 else i for i in old["items"]]}); _, x = self.begin("daily", NOW, "--from", "2026-12-30T09:20"); self.assertTrue([g for g in x["missing"] if "事项" in g and "closedAt" in g], x["missing"])  # 换算不出年份的时间

    def test_清单6_账本坏了_说清是哪份_从头补一遍(self):
        self.report("daily", "12-30 09:20"); self.put("data/private-reports/ledger.json", '{"items": '); code, out = self.save("daily", "12-30 09:20"); self.assertEqual(code, 1); self.assertIn("ledger.json", out)
        text, x = self.begin("daily", NOW); self.assertIn("ledger.json", text); self.ok(self.save("daily", NOW, fill(x))); now = self.newest("daily")["numbers"]["now"]; self.assertEqual({k: now[k] for k in DAY}, DAY)

    def test_清单6_任务账本坏了_返工和花费写没读到_别的照出(self):
        self.put("data/loops/good/ledger.jsonl", '{"at": "2026-12-30T10:00:00", "kind": "cost", "add": 3}\n'); self.put("data/loops/broken/ledger.jsonl", '{"at": "2026-12-30T10:00:00", "kind": "cost", "add": 5}\n'); self.put("data/loops/broken/ledger.jsonl.mark", "0" * 64)
        x, out, page = self.report("weekly", "2027-01-03 10:05"); now = x["numbers"]["now"]; self.seen(out, page, "broken/ledger.jsonl"); self.assertEqual((now["bounced"], now["cost"], now["done"]), ("没读到", "没读到", 3))

    def test_清单6_旧报告坏了一份_点名_接着用读得到的那份(self):
        self.report("daily", "12-29 09:20"); self.report("daily", "12-30 09:20"); self.put("data/private-reports/daily/2026-12-30.json", "{"); text, x = self.begin("daily", NOW); self.assertIn("2026-12-30.json", text); self.assertEqual(x["from"], T("12-29 09:20"))

    def test_清单6_账本手改坏了一处_点名_从头补一遍(self):
        _, x = self.begin("daily", NOW); f = self.h / "data/private-reports/ledger.json"; good = json.loads(f.read_text()); one = next(iter(good["items"]))
        for odd in ({"items": {**good["items"], one: {"title": "只剩名字"}}}, {"items": []}, {"prs": {"网址": {"at": "昨天"}}}, {"read": 5}, {"read": {"items": 1, "prs": [1]}}, {"since": "昨天"}, {"owner": {"网址": 3}}): f.write_text(json.dumps({**good, **odd})); self.stopped(self.save("daily", NOW, fill(x)), "ledger.json", "从头补一遍")
        text, _ = self.begin("daily", NOW); self.assertIn("ledger.json", text); self.assertIn("做完的事 2 件", text)

    def test_清单6_旧报告手改坏了哪一处都点名_不卡住今天的(self):
        self.report("daily", "12-29 09:20"); self.report("daily", "12-30 09:20"); f = self.files("daily")[1]; x = json.loads(f.read_text()); f.unlink(); far, metric, one = 10 ** 18, {"name": "漏掉的检查", "to": "很多"}, x["plan"][0]
        for n, odd in enumerate(({"plan": [{"date": "2027-01-08", "what": "少了做成什么样"}]}, {"plan": 3}, {"plan": [{**one, "date": "下周"}]}, {"projects": ["甲"]}, {"projects": [{"name": ["甲"], "state": "on"}]}, {"projects": [{"name": "甲", "state": "飞"}]}, {"results": [{"what": "没写项目"}]}, {"results": [{**x["results"][0], "metric": metric}]}, {"to": "昨天"}, {"to": far}, {"back": [{}]}, {"kind": []}), 10): self.put(f"data/private-reports/daily/2026-12-30-{n}.json", {**x, **odd})
        self.put("data/private-reports/daily/2026-12-30-99.json", [x]); text, y = self.begin("daily", NOW); self.assertEqual(re.findall(r"旧报告 data/private-reports/daily/2026-12-30-(\d+)", "\n".join(y["missing"])), [*map(str, range(10, 22)), "99"]); self.assertEqual(y["from"], T("12-29 09:20"))

    def test_清单6_名单读不到_不当成没有PR(self):
        (self.h / "data/brief/config/projects.json").write_text("{"); x, out, page = self.report("daily", NOW); self.seen(out, page, "projects.json"); self.assertEqual((x["numbers"]["now"]["merged"], x["numbers"]["now"]["done"]), ("没读到", 2))
        (self.h / "data/brief/config/projects.json").unlink(); _, y = self.begin("daily", NOW, "--from", "2026-12-30T09:20"); self.assertIn("projects.json", json.dumps(y["missing"]))
        for odd in ([], {"owners": "o"}, {"owners": [1]}, {"owners": ["--web"]}, {"owners": ["o"], "words": ["搬家"]}, {"owners": ["o"], "words": [["", "甲"]]}, {"owners": ["o"], "repos": 3}, {"owners": ["o"], "repos": {"o/maxwell": 3}}): self.put("data/brief/config/projects.json", odd); _, y = self.begin("daily", NOW, "--from", "2026-12-30T09:20"); self.assertIn("projects.json", json.dumps(y["missing"]), odd)

    def test_清单6_每一份本机的文件坏成别的样子_都说得清_不崩(self):
        self.report("daily", "12-30 09:20"); self.put("data/private-reports/ledger.json", []); self.put("data/brief/state/last_done.json", ["乱的"]); (self.h / "skills").mkdir(exist_ok=True); (self.h / "skills/gone").symlink_to(self.d / "没有这个"); (self.h / "MEMORY.md").write_bytes(b"- 2026-12-31 \xff\xfe\n")
        text, x = self.begin("daily", NOW); self.assertIn("ledger.json", text); out = self.ok(self.save("daily", NOW, fill(x))); self.assertIn("last_done.json", out); now = self.newest("daily")["numbers"]["now"]; self.assertEqual({k: now[k] for k in DAY}, DAY)

    def test_清单6_账本没补成就不动原来那份(self):
        self.report("daily", NOW); old = (self.h / "data/private-reports/ledger.json").read_bytes(); self.world(world(down={"orca": "没开"})); code, out = self.cli(NOW, "ledger"); self.assertEqual(code, 1); self.assertIn("没开", out); self.assertEqual((self.h / "data/private-reports/ledger.json").read_bytes(), old)


# ---------- 周报 ----------

def rows(*got): return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in got)
def review(at, met=True, result="已评", level="可不改", **more): return {"at": f"2026-{at}", "kind": "review", "round": 1, "result": result, "score": 90, "met": met, "findings": [{"n": 1, "level": level, "what": "一处", "where": "a"}], **more}
def cost(at, **more): return {"at": f"2026-{at}", "kind": "cost", **more}


class Weekly(Case):
    FULL = {"leaks": [{"what": "一份日志里带着口令", "where": "[o/old-repo](https://github.com/o/old-repo)", "do": "先吊销，再改写历史"}],
            "alerts": [{"what": "解压库越界写", "where": "转换程序", "do": "升到 1.2.1", "level": "严重"}, {"what": "解析库吃满内存", "where": "网站", "do": "升到 4.3.3", "level": "高危"}],
            "papers": [{"title": "一篇讲验收的论文", "link": "https://arxiv.org/abs/2612.00001", "did": "21 份实现里只有 1 份过了隐藏测试", "you": "跟派活那套有关", "weak": "只用了一个模型", "read": "不用精读"}],
            "doctor": [{"what": "索引旧了", "do": "重建一遍"}], "faster": ["合并中位 2.8 小时，还差 9 件才够数"]}

    def loops(self):
        self.put("data/loops/first/ledger.jsonl", rows(cost("12-26T12:00:00", total=10), review("12-30T10:00:00", met=False), review("12-30T12:00:00"), cost("12-30T13:00:00", total=25, messages=9), cost("12-31T09:00:00", add=2)))
        self.put("data/loops/second/ledger.jsonl", rows(review("12-29T09:00:00", result="未评"), review("12-29T10:00:00", level="必改"), cost("12-29T11:00:00", total=3.5)))
        self.put("data/loops/older/ledger.jsonl", rows(review("12-26T20:00:00", met=False), review("12-30T20:00:00", met=False)))
        self.put("data/loops/smooth/ledger.jsonl", rows(review("12-30T10:00:00")))

    def test_清单7_各在自己的页签里_泄露和严重告警排在要你定的前面(self):
        self.loops(); self.put("data/reports/weekly/2027-01-03.md", "# 每周例行"); x, out, page = self.report("weekly", "2027-01-03 10:05", ask=[{"what": "升不升？", "advice": "升"}], **self.FULL)
        for name, says in {"论文": ("一篇讲验收的论文", "21 份实现里只有 1 份", "跟派活那套有关", "只用了一个模型", "不用精读", "data/reports/weekly/2027-01-03.md"), "体检": ("一份日志里带着口令", "先吊销，再改写历史", "解压库越界写", "升到 1.2.1", "解析库吃满内存", "索引旧了", "重建一遍"),
                           "计划与复盘": ("没先跑验收", "动手前先跑", "MEMORY.md"), "数据": ("首次评审就打回的", "花费", "20.5", "合并中位 2.8 小时")}.items(): [self.assertIn(s, page[name]) for s in says]
        for s in (page["总览"], out): self.assertLess(s.index("一份日志里带着口令"), s.index("升不升？")); self.assertLess(s.index("解压库越界写"), s.index("升不升？")); self.assertNotIn("解析库吃满内存", s)
        self.assertIn("一篇讲验收的论文", out); self.assertNotIn("只用了一个模型", out, "聊天里论文只留题目和一句"); self.assertIn("https://arxiv.org/abs/2612.00001", page.links)

    def test_清单7_返工和花费从任务账本来(self):
        self.loops(); x, *_ = self.report("weekly", "2027-01-03 10:05"); now, old = x["numbers"]["now"], x["numbers"]["before"]
        self.assertEqual((now["bounced"], now["cost"]), (2, 20.5), "first 第一次没达标，second 第一次有必改；first 这周花 25 + 2 - 10，second 3.5"); self.assertEqual((old["bounced"], old["cost"]), (1, 10), "older 是上周打回的")
        d, _, page = self.report("daily", "2027-01-04 09:20"); self.assertNotIn("cost", d["numbers"]["now"]); self.assertNotIn("花费", page.source, "日报里不出现这两样")
        spec = importlib.util.spec_from_file_location("loop", ROOT / "skills/action/scripts/loop.py"); loop = importlib.util.module_from_spec(spec); spec.loader.exec_module(loop)
        book = [json.loads(r) for r in (self.h / "data/loops/first/ledger.jsonl").read_text().splitlines()] + [{"kind": "judge", "round": 1, "result": "不通过"}]
        self.assertIn("已花 27.00 美元", loop.decide({"rounds": 9, "usd": 99, "until": None, "tests": True, "risk": "中"}, book, dt.datetime(2026, 12, 31))[1], "两边是同一个算法：loop.py 改了，report.py 里那一行也要改")

    def test_清单7_空着的不出空块(self):
        *_, page = self.report("weekly", "2027-01-03 10:05"); self.assertEqual(list(page.names), ["总览", "项目", "计划与复盘", "数据"])
        *_, page = self.report("weekly", "2027-01-03 11:05", "--from", "2026-12-27T10:00", doctor=self.FULL["doctor"]); self.assertEqual(list(page.names), ["总览", "项目", "计划与复盘", "体检", "数据"])
        for s in ("泄露", "告警", "提效", "没读到"): self.assertNotIn(s, page["体检"] + page["数据"])

    def test_清单7_关键结果和项目空着_标题和页签都不出(self):
        self.report("daily", NOW); _, x = self.begin("daily", "2027-01-01 09:20"); self.ok(self.save("daily", "2027-01-01 09:20", fill(x, results=[], projects=[], headline="停了一天。"))); page = self.page("daily"); self.assertEqual(list(page.names), ["总览", "计划", "外面的消息", "数据"]); self.assertNotIn("关键结果", page.source); self.assertNotIn("各个项目", page.source)
        f = self.files("daily")[-1]; f.write_text(json.dumps({**json.loads(f.read_text()), "plan": []})); self.ok(self.cli("2027-01-01 09:20", "draw", str(f))); self.assertNotIn("<h2>接下来</h2>", self.page("daily").source, "手改过的数据重排也一样")

    def test_清单7_复盘说改了的文件要真有_真改过(self):
        _, x = self.begin("weekly", "2027-01-03 10:05"); self.stopped(self.save("weekly", "2027-01-03 10:05", fill(x, retro=[])), "retro", kind="weekly")
        for name in ("skills/none.md", "../outside.md", "/etc/hosts", "skills"): self.put("skills/a.md", "甲"); (self.d / "outside.md").write_text("外面"); self.stopped(self.save("weekly", "2027-01-03 10:05", fill(x, retro=[{**RETRO, "file": name}])), name, kind="weekly")
        old = self.put("skills/old.md", "没动过"); os.utime(old, (T("12-20 10:00") / 1000,) * 2); self.stopped(self.save("weekly", "2027-01-03 10:05", fill(x, retro=[{**RETRO, "file": "skills/old.md"}])), "skills/old.md", "12-20", kind="weekly")
        os.utime(old, (T("2027-01-03 10:03") / 1000,) * 2); self.ok(self.save("weekly", "2027-01-03 10:05", fill(x, retro=[{**RETRO, "file": "skills/old.md"}])))

    def test_清单7_填漏了的点名(self):
        _, x = self.begin("weekly", "2027-01-03 10:05"); bad = {k: [{a: b for a, b in v[0].items() if a != "do" and a != "did"}] for k, v in self.FULL.items() if k != "faster"}
        self.stopped(self.save("weekly", "2027-01-03 10:05", fill(x, **bad, faster=[""])), "一份日志里带着口令", "解压库越界写", "索引旧了", "一篇讲验收的论文", "faster", kind="weekly")
        self.stopped(self.save("weekly", "2027-01-03 10:05", fill(x, papers=self.FULL["papers"] * 4)), "papers", kind="weekly")


# ---------- 月报、季报、年报 ----------

class Long(Case):
    def metric(self, a, b, **more): return [result(metric={"name": "漏掉的检查", "unit": "处", "from": a, "to": b, "target": 0}, **more)]

    def test_清单8_有周报也有没盖住的日报_指标从最早接到最近(self):
        w = world(); w["items"] += [item(n, f"第 {n} 件", f"12-{d} 11:00", "done", f"12-{d} 15:00") for n, d in ((1, 14), (2, 16), (3, 19), (4, 20), (5, 21))] + [item(6, "十一月开的", "11-20 10:00", "done", "12-02 10:00"), item(7, "十一月就做完的", "11-20 10:00", "done", "11-25 10:00")]; w["prs"] += [pr("maxwell", 2, "12-16 12:00"), pr("maxwell", 1, "11-24 12:00")]; self.world(w)
        self.report("daily", "12-17 09:20", results=self.metric(9, 7)); self.report("weekly", "12-20 10:05", results=self.metric(9, 5)); self.report("daily", "12-21 09:20", results=self.metric(5, 2)); self.report("daily", "12-22 09:20", results=self.metric(2, 0) + [result("另一件", metric=None, no_number="只是搬家")])
        text, x = self.begin("monthly", "2027-01-01 09:20"); self.assertEqual((x["from"], x["to"]), (T("12-01 00:00"), T("2027-01-01 00:00"))); self.assertIn("3 份下级报告", text); chain = [r["metric"] for r in x["results"] if r.get("metric")]; self.assertEqual([(m["from"], m["to"]) for m in chain], [(9, 0)])
        self.ok(self.save("monthly", "2027-01-01 09:20", fill(x))); got, book = self.newest("monthly"), self.book(); a, b = x["from"], x["to"]; within = lambda t: a <= (t or 0) < b; its = book["items"].values()
        self.assertEqual({k: got["numbers"]["now"][k] for k in ("done", "dropped", "new", "left", "merged")}, {"done": sum(i["done"] and within(i["shut"]) for i in its), "dropped": sum(not i["done"] and within(i["shut"]) for i in its), "new": sum(within(i["made"]) for i in its), "left": sum(i["made"] < b and not (i["shut"] and i["shut"] < b) for i in its), "merged": sum(within(p["at"]) for p in book["prs"].values())})
        self.assertEqual({k: got["numbers"]["now"][k] for k in ("done", "new", "left", "merged")}, {"done": 9, "new": 11, "left": 2, "merged": 4}); self.assertEqual(self.files("monthly")[0].name, "2026-12.json"); self.assertEqual(got["numbers"]["before"]["done"], 1, "上月做完一件")

    def test_清单8_头一次没写起点的指标_从头一个有的数接起(self):
        other = lambda a, b: result("另一处", metric={"name": "没看的告警", "from": a, "to": b}); self.report("daily", "12-29 09:20", results=[result(metric={"name": "漏掉的检查", "to": 4}), other(None, 9)]); self.report("daily", "12-30 09:20", results=[*self.metric(4, 2), other(9, 5)]); self.report("daily", NOW, results=[other(5, 2), result("才记过一回的", metric={"name": "新指标", "to": 3})])
        _, x = self.begin("monthly", "2027-01-01 09:20"); self.assertEqual({r["metric"]["name"]: (r["metric"].get("from"), r["metric"]["to"]) for r in x["results"]}, {"漏掉的检查": (4, 2), "没看的告警": (9, 2), "新指标": (None, 3)}); self.ok(self.save("monthly", "2027-01-01 09:20", fill(x, results=x["results"]))); self.assertIn("9 → 2", self.files("monthly", "md")[0].read_text())

    def test_清单8_只有六天记录的十二月_写明从哪天才有(self):
        self.report("daily", NOW); x, out, page = self.report("monthly", "2027-01-01 09:20"); self.assertEqual({k: x["numbers"]["now"][k] for k in DAY}, {"done": 3, "merged": 3, "left": 2, "oldest": 5, "new": 6, "dropped": 1, "cycle": 48.0}); self.assertIsNone(x["numbers"]["before"])
        for s in (out, page.said[""], self.files("monthly", "md")[0].read_text()): self.assertRegex(s, "12-26 才开始")

    def test_清单8_季报年报接着合_指定一段也行(self):
        self.report("daily", NOW, results=self.metric(6, 4)); x, *_ = self.report("monthly", NOW, "--from", "2026-12-01", "--to", "2027-01-01"); self.assertEqual(x["to"], T(NOW), "还没过完的只算到现在"); self.assertEqual(x["numbers"]["now"]["done"], 3)
        self.report("monthly", "2027-01-01 09:20", results=self.metric(6, 3)); self.assertEqual(len(self.files("monthly")), 2)
        for kind, name in (("quarterly", "2026-Q4"), ("yearly", "2026")):
            _, x = self.begin(kind, "2027-01-01 09:30"); self.assertEqual([(r["metric"]["from"], r["metric"]["to"]) for r in x["results"]], [(6, 3)], "日报和只算到一半的那份，都被整月的盖住了，不再单独取"); self.ok(self.save(kind, "2027-01-01 09:30", fill(x, results=x["results"]))); self.assertEqual(self.files(kind)[0].stem, name)

    def test_清单8_年报指定一段_每个月一格_跨年的分得开_月底起的也存得下(self):
        w = world(); w["items"] += [item(1, "头一年开的", "2025-07-05 10:00", "done", "2025-12-31 15:00"), item(2, "三月做完的", "2026-02-20 10:00", "done", "2026-03-05 10:00"), item(3, "五月做完的", "2026-05-01 10:00", "done", "2026-05-05 10:00")]; self.world(w); of = lambda year, a, b: [f"{year} 年 {m} 月" for m in range(a, b + 1)]
        for frm, to, want in (("2025-07-01", "2026-07-01", of(2025, 7, 12) + of(2026, 1, 6)), ("2025-12-31", "2026-12-31", of(2025, 12, 12) + of(2026, 1, 12))):
            x, _, page = self.report("yearly", "2027-01-01 09:20", "--from", frm, "--to", to); got = {r["label"]: r["done"] for r in x["series"]}; self.assertEqual(list(got), want); self.assertEqual([k for k in want if got[k]][:3], ["2025 年 12 月", "2026 年 3 月", "2026 年 5 月"])
            self.assertEqual(sum(got.values()), x["numbers"]["now"]["done"], "每件只落在一格里"); self.assertEqual(len({r["tick"] for r in x["series"]}), len(want)); [self.assertIn(s, page["数据"]) for s in want]

    def test_清单8_季报指定二十周_每周一格(self):
        w = world(); w["items"] += [item(1, "第十六周做完的", "2026-08-03 10:00", "done", "2026-11-20 10:00"), item(2, "最后一周做完的", "2026-08-03 10:00", "done", "2026-12-15 10:00")]; self.world(w); x, *_ = self.report("quarterly", "2027-01-01 09:20", "--from", "2026-08-03", "--to", "2026-12-21")
        self.assertEqual([r["label"] for r in x["series"]], [f"{d.month} 月 {d.day} 日 起一周" for d in (dt.date(2026, 8, 3) + dt.timedelta(days=7 * n) for n in range(20))]); self.assertEqual([n for n, r in enumerate(x["series"], 1) if r["done"]], [16, 20])


# ---------- 只留本机 ----------

class Local(Case):
    def test_清单9_不进公开仓库_留底里有(self):
        self.brief(); base = {".gitignore": (ROOT / ".gitignore").read_text(), "LICENSE": "MIT", "README.md": "说明", "skills/a/SKILL.md": "丙", ".claude/agents/r.md": "丁", "data/brand/icon-7c.svg": "<svg/>", "corpus/x/doc.md": "x", "skills/internalization/public-corpus.txt": "x\n", "data/private-hold.json": "{}", "data/private-terms.txt": "编的公司\n", "data/private-notes.md": "公开词：编的项目（公开说法）、另一个编的。\n"}
        for name, body in base.items(): self.put(name, body)
        up, git = self.d / "up.git", lambda *a: subprocess.run(["git", "-C", str(self.h), "-c", "user.name=t", "-c", "user.email=t@x.y", *a], check=True, capture_output=True, text=True, env={**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null"}).stdout
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(up)], check=True); git("init", "-q", "-b", "main"); git("add", "-A"); git("commit", "-qm", "x"); git("push", "-q", str(up), "main")
        here = {"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": f"url.{up}.insteadOf", "GIT_CONFIG_VALUE_0": "https://github.com/ThreeFish-AI/maxwell.git"}; tool = lambda name, *a: self.cli(NOW, *a, script=ROOT / f"skills/internalization/scripts/{name}.py", **here)
        self.ok(tool("repo", "pull")); self.assertIn("没有要推的", self.ok(tool("repo", "look"))); self.report("daily", NOW); made = [f.relative_to(self.h).as_posix() for f in (self.h / "data/private-reports").rglob("*") if f.is_file()]; self.assertGreaterEqual(len(made), 4)
        out = self.ok(tool("repo", "look")); self.assertIn("没有要推的", out); self.assertNotIn("private-reports", out); self.assertEqual(git("status", "--porcelain", "--untracked-files=all"), "")
        self.put("data/reports/new.md", "公开的一份"); self.assertIn("data/reports/new.md", tool("repo", "look")[1], "放在别处是看得见的，上面那句才算数")
        self.ok(tool("home", "snap", "--why", "x")); snap = next((self.h / "data/archive/snapshots").glob("*.tar.gz")); self.assertIn("data/private-reports/daily/2026-12-31.json", subprocess.run(["tar", "-tzf", str(snap)], capture_output=True, text=True, check=True).stdout.splitlines())


# ---------- 外来的字 ----------

class Hostile(Case):
    BAD, IMG = "<script>alert(1)</script>[点我](javascript:alert(3))", "<img src=x onerror=alert(2)>"

    def test_清单10_标题评论简报里的标签和脚本链接_原样显示(self):
        w = world(); w["items"][4]["title"] = w["events"]["13"][0]["data"]["text"] = w["prs"][0]["title"] = self.BAD + self.IMG; self.world(w); self.brief(BRIEF.replace("甲工具今天停更", f"甲{self.BAD}").replace("作者没说原因", self.BAD + self.IMG).replace("(https://example.com/a)", "(javascript:alert(4))").replace("（12-30）。参数", f"（{self.BAD}）。参数"))
        self.put("data/brief/config/projects.json", {"owners": ["o"], "repos": {"o/maxwell": f"M{self.BAD}"}, "words": []}); b, g = self.BAD, self.IMG
        _, x = self.begin("daily", NOW); x = fill(x, headline=b, results=[result(b, project=g, why=b + g, metric={"name": g, "unit": g, "from": 1, "to": 2, "target": 3}), result(g, metric=None, no_number=b)], ask=[{"what": b, "advice": g}], plan=[plan(b, project=b, done_when=b, when=b)], stuck=[{"what": b, "who": b, "since": "2026-12-31", "push": b}])
        for p in x["projects"]: p |= {"say": "好" + b, "done": [b + "[凭据](https://example.com/p)"], "gates": [{"name": b, "ok": True}, {"name": g, "ok": False}], "next": {"date": "2027-01-05", "what": g, "sure": 50, "lack": b, "when": g}}
        self.ok(self.save("daily", NOW, x)); page = self.page("daily"); self.assertEqual((page.scripts, page.on), (1, []), "只有自己那一段脚本"); self.assertEqual([u for u in page.links if not u.startswith("https://")], [])
        for name in ("总览", "项目", "计划", "外面的消息"): self.assertIn("<script>alert(1)</script>", page[name]); self.assertIn("[点我](javascript:alert(3))", page[name])

    def test_清单10_像密钥的不让存_也不打出来(self):
        self.brief(); _, x = self.begin("daily", NOW)
        for bad, where in ((fill(x, headline=f"口令是 {KEY}"), "headline"), (fill(x, results=[result(proof=""), result("甲", why=f"`{KEY}`")]), "results"), (fill(x, plan=[plan("乙", refs=[KEY])]), "plan"), (fill(x, back=[{"text": KEY, "mark": "yes", "say": ""}]), "back")): self.assertNotIn(KEY[:16], self.stopped(self.save("daily", NOW, bad), where, "key"))
        self.brief(BRIEF.replace("作者没说原因", f"口令 {KEY}")); self.assertNotIn(KEY[:16], self.stopped(self.save("daily", NOW, fill(x)), "2026-12-31.md", "第 5 行"))

    def test_清单10_材料和账本里的先遮掉(self):
        w = world(); w["items"][4]["title"] = f"换掉 {KEY}"; w["items"][0]["question"] = {"text": f"留 {KEY} 吗"}; w["events"]["13"][1]["data"]["text"] = "长" * 400 + KEY; w["prs"][0]["title"] = f"fix: {KEY}"; self.world(w); self.put("MEMORY.md", f"- 2026-12-31 记了 {KEY}\n"); text, _ = self.begin("daily", NOW)
        for s in (text, *(f.read_text() for f in (self.h / "data/private-reports").glob("*.*"))): self.assertNotIn(KEY[:12], s)

    def test_清单10_改过的数据重排也过这一关(self):
        self.report("daily", NOW); f = self.files("daily")[0]; x = json.loads(f.read_text()); f.write_text(json.dumps({**x, "headline": KEY})); code, out = self.cli(NOW, "draw", str(f)); self.assertEqual(code, 1); self.assertNotIn(KEY[:16], out + self.page("daily").source)


# ---------- 怎么给主人看 ----------

class Shown(Case):
    def test_聊天里那段的顺序(self):
        self.brief(); room = self.d / "room"; room.mkdir(); _, x = self.begin("daily", NOW); out = self.ok(self.save("daily", NOW, fill(x, ask=[{"what": "升不升？", "advice": "升"}]), ORCA_CHAT_SCRATCH_DIR=str(room))); chat = out[out.index("**日报 · 12 月 31 日 周四**"):]
        at = [chat.index(s) for s in ("做完两件事", "**关键结果**", "**要你定的**", "| 项目 |", "甲工具今天停更", "::orca-visual{", "data/private-reports/daily/2026-12-31.md")]; self.assertEqual(at, sorted(at)); name = re.search(r'file="([^"]+)"', chat)[1]; self.assertEqual((room / name).read_text(), self.files("daily", "html")[0].read_text())
        x["projects"][0]["say"] = "头一行\n第二行 | 竖线"; out = self.ok(self.save("daily", NOW, x, ORCA_CHAT_SCRATCH_DIR=str(self.d / "没有这个"))); self.assertNotIn("::orca-visual", out); self.assertRegex(out, r"\| 头一行 第二行 ／ 竖线 \|")

    def test_不跑脚本时几块依次全显示(self):
        self.brief(); *_, page = self.report("daily", NOW); self.assertEqual(list(page.names), ["总览", "项目", "计划", "外面的消息", "数据"]); self.assertRegex(page.source, r'<div class="tabs"[^>]* hidden>')
        for head in re.findall(r'<div class="panel"[^>]*>', page.source): self.assertNotIn("hidden", head)

    def test_数据改过以后重排_只排自己的(self):
        self.report("daily", NOW); f = self.files("daily")[0]; x = json.loads(f.read_text()); f.write_text(json.dumps({**x, "headline": "改过的一句。"})); self.ok(self.cli(NOW, "draw", str(f))); self.assertIn("改过的一句。", self.page("daily").source); self.assertIn("改过的一句。", self.ok(self.cli(NOW, "last", "daily")))
        page = self.page("daily").source; f.write_text(json.dumps({k: v for k, v in x.items() if k != "series"})); code, out = self.cli(NOW, "draw", str(f)); self.assertEqual(code, 1); self.assertIn("series", out); self.assertEqual(self.page("daily").source, page, "排不出来，原来的网页不动")
        [(f.write_text(json.dumps({**x, **odd})), self.assertEqual(self.cli(NOW, "draw", str(f))[0], 1, odd)) for odd in ({"results": ["一句话"]}, {"numbers": 3}, {"projects": [{"name": "甲", "state": "on", "say": "好", "next": 5}]})]; self.assertEqual(self.page("daily").source, page)
        code, out = self.cli(NOW, "draw", str(self.h / "data/private-reports/ledger.json")); self.assertEqual(code, 1); self.assertIn("不是存好的报告", out)
        away = self.d / "away.json"; away.write_text(json.dumps(x)); code, out = self.cli(NOW, "draw", str(away)); self.assertEqual(code, 1, out); self.assertFalse(away.with_suffix(".html").exists())

    def test_账本从头补一遍_数字不变(self):
        x, *_ = self.report("daily", NOW); (self.h / "data/private-reports/ledger.json").unlink(); self.ok(self.cli(NOW, "ledger")); self.ok(self.save("daily", NOW)); self.assertEqual(self.newest("daily")["numbers"], x["numbers"])

    def test_计划挂着的事和PR现在怎样_下次收材料自己查(self):
        self.real = True; self.report("daily", "12-30 09:20", plan=[plan("合搬家的 PR", refs=["15", "o/maxwell#10"])]); text, _ = self.begin("daily", NOW); self.assertIn("事项「四个技能搬家」in_progress", text); self.assertIn("o/maxwell#10 merged", text)
        _, x = self.begin("daily", NOW); code, out = self.save("daily", NOW, fill(x, plan=[plan("乱写的", refs=["--web"])])); self.assertEqual(code, 1); self.assertIn("refs", out)

    def test_仓库里那份名单只写公开的(self):
        x = json.loads((ROOT / "data/brief/config/projects.json").read_text()); self.assertEqual(x["owners"], ["ThreeFish-AI"]); self.assertEqual(x["repos"]["ThreeFish-AI/maxwell"], "Maxwell"); self.assertTrue(all(r.startswith("ThreeFish-AI/") for r in x["repos"])); self.assertTrue(all(len(w) == 2 for w in x["words"]))


if __name__ == "__main__": unittest.main()
