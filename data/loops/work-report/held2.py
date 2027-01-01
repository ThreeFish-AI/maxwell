"""留着没告诉 worker 的两条：时区、不重复数。用它自己的测试架子，断言是我手算的。"""
import importlib.util, json, sys, unittest
s = importlib.util.spec_from_file_location("tr", sys.argv.pop(1)); tr = importlib.util.module_from_spec(s); s.loader.exec_module(tr)
T, NOW, world, fill = tr.T, tr.NOW, tr.world, tr.fill
moved = lambda at, a, b: {"id": f"s{T(at)}", "kind": "status", "actor": {"kind": "bot"}, "at": T(at), "data": {"from": a, "to": b}}


class Held(tr.Case):
    def go(self, kind, now, tz, *args):
        said = self.ok(self.cli(now, "begin", kind, *args, TZ=tz)); self.at[kind] = tr.pathlib.Path(tr.re.search(r"草稿的架子在 `?([^`，]+)`?，", said)[1])
        out = self.ok(self.save(kind, now, fill(self.draft(kind)), TZ=tz)); f = max(self.files(kind), key=lambda f: json.loads(f.read_text())["to"])
        return {"名字": f.name, "json": f.read_text(), "md": f.with_suffix(".md").read_text(), "html": f.with_suffix(".html").read_text(), "聊天": out.replace(str(self.h), "家")}

    def test_时区(self):
        got = {}
        for tz in ("Asia/Shanghai", "UTC", "America/Los_Angeles"):
            self.setUp(); self.brief(); got[tz] = [self.go("daily", NOW, tz), self.go("weekly", "2027-01-03 10:05", tz)]
        a = got["Asia/Shanghai"]; self.assertIn("12 月 31 日 周四", a[0]["md"]); self.assertIn("2026-12-27 10:00 到 2027-01-03 10:00", a[1]["md"]); self.assertIn("1 月 3 日 周日", a[1]["md"])
        for tz in ("UTC", "America/Los_Angeles"):
            for i, k in enumerate(("日报", "周报")):
                for part in a[i]: self.assertEqual(got[tz][i][part], a[i][part], f"{tz} 的{k}，{part} 不一样")

    def test_同一个PR挂两件事_只算一个(self):
        w = world(); w["events"]["12"].append(tr.says("12-30 19:58", "顺带用了 https://github.com/o/maxwell/pull/10 。")); w["events"]["14"].append(tr.says("12-31 08:00", "见 https://github.com/o/maxwell/pull/10"))
        w["items"][0]["links"] = [{"kind": "pr", "pr": {"url": "https://github.com/o/maxwell/pull/10"}}]; self.world(w)
        x, *_ = self.report("daily", NOW); self.assertEqual(x["numbers"]["now"]["merged"], 2); self.assertEqual(sum(p["merged"] for p in x["by_project"]), 2)
        y, *_ = self.report("weekly", "2027-01-03 10:05"); self.assertEqual(y["numbers"]["now"]["merged"], 3); self.assertEqual(sum(p["merged"] for p in y["by_project"]), 3)

    def test_做完_重开_又做完_只算一件_按最后一次关的算(self):
        self.report("daily", "12-30 18:30"); self.assertEqual(self.newest("daily")["numbers"]["now"]["done"], 1, "先做完过一次")
        w = world(); i = next(i for i in w["items"] if i["number"] == 13); i |= {"closedAt": T("12-31 07:00"), "lastActivityAt": T("12-31 07:00")}
        w["events"]["13"] += [moved("12-30 18:00", "in_progress", "done"), moved("12-30 19:00", "done", "in_progress"), moved("12-31 07:00", "in_progress", "done")]; self.world(w)
        x, *_ = self.report("daily", NOW); n = x["numbers"]["now"]; self.assertEqual((x["from"], n["done"]), (T("12-30 18:30"), 2)); self.assertEqual(n["cycle"], 62.5, "12 是 106 小时，13 是 12-30 12:00 到 12-31 07:00 共 19 小时")
        y, *_ = self.report("weekly", "2027-01-03 10:05"); self.assertEqual(y["numbers"]["now"]["done"], 3, "11、12、13 各一次"); self.assertEqual(sum(p["done"] for p in y["by_project"]), 3)


unittest.main(argv=["held2", "-v"])
