"""papers.py 的自测，不联网：python3 -I test_papers.py。样本截自 2026-12-26 的真页面。"""
import contextlib, datetime as dt, importlib.util, io, json, pathlib, sys, unittest, urllib.error
from unittest import mock

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("papers", pathlib.Path(__file__).resolve().parents[1] / "perception/scripts/papers.py")
papers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(papers)

XGB = '''<meta name="citation_title" content="XGBoost: A Scalable Tree Boosting System" /><meta name="citation_author" content="Chen, Tianqi" /><meta name="citation_author" content="Guestrin, Carlos" /><meta name="citation_doi" content="10.1145/2939672.2939785" />
<td class="tablecell comments mathjax">KDD&#39;16 changed all figures to type1</td>
<div class="submission-history"><h2>Submission history</h2> From: T [<a href="/show-email/x/1603.02754" rel="nofollow">view email</a>] <br/>
<strong><a href="/abs/1603.02754v1" rel="nofollow">[v1]</a></strong> Wed, 9 Mar 2016 01:11:51 UTC (592 KB)<br/>
<strong><a href="/abs/1603.02754v2" rel="nofollow">[v2]</a></strong> Mon, 23 May 2016 22:11:40 UTC (625 KB)<br/>
<strong>[v3]</strong> Fri, 10 Jun 2016 23:23:51 UTC (837 KB)<br/></div>'''
GONE = '''<meta name="citation_title" content="Dual-Gated Time" /><meta name="citation_author" content="Jankowski, Igor" />
<td class="tablecell comments mathjax"><em style="color: unset">This paper has been withdrawn by the author.</em></td>
<div class="submission-history"><strong><a href="/abs/2603.23722v1" rel="nofollow">[v1]</a></strong> Tue, 24 Mar 2026 21:19:06 UTC (1,501 KB)<br/>
<strong>[v2]</strong> Thu, 24 Dec 2026 12:23:02 UTC (1 KB) <em>(withdrawn)</em><br/></div>'''
WORK = {"id": "https://openalex.org/W1", "display_name": "T", "cited_by_count": 2, "referenced_works_count": 1}


def http(code):
    return urllib.error.HTTPError("u", code, "x", {}, None)


def run(fn, *a, get=None):
    out = io.StringIO()
    with mock.patch.object(papers, "get", get), mock.patch.object(papers.time, "sleep"), contextlib.redirect_stdout(out):
        code = fn(*a)
    return code, out.getvalue()


class Ids(unittest.TestCase):
    def test_accepts(self):
        for s, want in {"2609.14858": ("arxiv", "2609.14858", 0), "arXiv:2609.14858v3": ("arxiv", "2609.14858", 3), "https://arxiv.org/pdf/2609.14858v1.pdf": ("arxiv", "2609.14858", 1),
                        "cs/0112017": ("arxiv", "cs/0112017", 0), "10.48550/arXiv.1706.03762": ("arxiv", "1706.03762", 0),
                        "https://doi.org/10.1016/S0140-6736(97)11096-0": ("doi", "10.1016/S0140-6736(97)11096-0", 0)}.items():
            self.assertEqual(papers.parse_id(s), want, s)

    def test_rejects(self):
        for s in ("", "2609.1", "2609.14858v0", "2609.14858; rm -rf ~", "../../etc/passwd", "https://evil.example/2609.14858", "10.1/x", "10.1145/a b", "10.1145/a\nb", "2609.14858?x=1"):
            with self.assertRaises(ValueError, msg=s): papers.parse_id(s)


class Page(unittest.TestCase):
    def test_versions(self):
        p = papers.parse_abs(XGB)
        self.assertEqual([v[0] for v in p["vers"]], [1, 2, 3])
        self.assertEqual((p["vers"][-1][1], p["vers"][-1][2], p["doi"]), (dt.date(2016, 6, 10), False, "10.1145/2939672.2939785"))

    def test_withdrawn(self):
        self.assertTrue(papers.parse_abs(GONE)["vers"][-1][2])

    def test_changed_layout_is_loud(self):
        with self.assertRaises(ValueError): papers.parse_abs("<html>new design</html>")


class Ieee(unittest.TestCase):
    def test_names(self):
        for a, b in {"Gomez, Aidan N.": "A. N. Gomez", "Luong, Minh-Thang": "M.-T. Luong", "van der Maaten, Laurens": "L. van der Maaten", "OpenAI": "OpenAI", "Team, Gemini": "Gemini Team"}.items():
            self.assertEqual(papers.short(a), b)

    def line(self, n, title="T"):
        return papers.ieee({"title": title, "authors": [f"L{i}, F" for i in range(n)], "vers": [(1, dt.date(2026, 9, 14), False)]}, "2609.14858", 2)

    def test_author_counts(self):
        self.assertEqual(self.line(1), 'F. L0, "T," arXiv:2609.14858v2, 2026.')
        self.assertTrue(self.line(2).startswith("F. L0 and F. L1, "))
        self.assertTrue(self.line(3).startswith("F. L0, F. L1, and F. L2, "))
        self.assertTrue(self.line(7).startswith('F. L0 *et al.*, "'))

    def test_question_title(self):
        self.assertIn('"Why?" arXiv', self.line(1, "Why?"))

    def test_doi_line(self):
        raw = "[1]J. Jumper et al., “Highly accurate,” Nature, vol. 596, no. 7873, pp. 583–589, Jul. 2021, doi: 10.1038/x.\n"
        with mock.patch.object(papers, "get", lambda *a, **k: raw):
            self.assertEqual(papers.doi_ieee("10.1038/x"), 'J. Jumper *et al.*, "Highly accurate," *Nature*, vol. 596, no. 7873, pp. 583–589, Jul. 2021, doi: 10.1038/x.')
        with mock.patch.object(papers, "get", lambda *a, **k: "<html>busy</html>"), self.assertRaises(ValueError):
            papers.doi_ieee("10.1038/x")


class About(unittest.TestCase):
    def test_old_version_and_publication(self):
        def get(url, *a, **k):
            if "arxiv.org" in url: return XGB
            if "crossref" in url: return json.dumps({"message": {"updated-by": [{"type": "retraction", "updated": {"date-time": "2010-02-06T00:00:00Z"}}]}})
            return "[1]T. Chen and C. Guestrin, “XGBoost,” Proc. KDD, pp. 785–794, Aug. 2016, doi: 10.1145/2939672.2939785."
        code, out = run(papers.about, ["1603.02754v1"], get=get)
        self.assertEqual(code, 0)
        self.assertIn("最新 v3（2016-06-10），首次提交 2016-03-09。你给的是 v1，已经旧了", out)
        self.assertIn('"XGBoost: A Scalable Tree Boosting System," *Proc. KDD*', out)  # 补回副标题
        self.assertIn("已撤稿（2010-02-06）", out)
        self.assertIn('<a id="ref1"></a>[1] T. Chen and C. Guestrin, "XGBoost: A Scalable Tree Boosting System," arXiv:1603.02754v1, 2016.', out)

    def test_withdrawn_says_why(self):
        self.assertIn("已撤稿：This paper has been withdrawn by the author.", run(papers.about, ["2603.23722"], get=lambda *a, **k: GONE)[1])

    def test_failures_are_named(self):
        def get(url, *a, **k): raise http(404)
        code, out = run(papers.about, ["9999.99999", "nope"], get=get)
        self.assertEqual(code, 1)
        self.assertIn("9999.99999（没有这一篇）", out)
        self.assertIn("nope（认不出的编号", out)
        self.assertIn("没有 v9，最新是 v3", run(papers.about, ["1603.02754v9"], get=lambda *a, **k: XGB)[1])


class Links(unittest.TestCase):
    def openalex(self, count, rows):
        def get(url, *a, **k):
            if "/doi:" in url: return json.dumps({**WORK, "cited_by_count": count})
            return json.dumps({"meta": {"count": count}, "results": rows})
        return get

    def test_lists(self):
        row = {"display_name": "A <i>B</i>", "publication_date": "2026-12-01", "cited_by_count": 1234, "ids": {"arxiv": "https://arxiv.org/abs/2612.00001"}, "doi": None}
        code, out = run(papers.links, "2609.14858", 10, None, get=self.openalex(1, [row]))
        self.assertEqual(code, 0)
        self.assertIn("- A B | 2026-12-01 | 被引 1,234 | https://arxiv.org/abs/2612.00001", out)

    def test_days_filter_goes_into_query(self):
        seen = []
        base = self.openalex(0, [])
        run(papers.links, "2609.14858", 10, 30, get=lambda url, *a, **k: (seen.append(url), base(url))[1])
        self.assertTrue(any("from_publication_date" in u for u in seen))
        self.assertFalse(any("cited_by%3AW1" in u for u in seen))

    def test_no_citations_yet(self):
        self.assertIn("不等于没人引", run(papers.links, "2609.14858", 10, None, get=self.openalex(0, []))[1])

    def test_falls_back_and_says_so(self):
        calls = []
        def get(url, *a, **k):
            if "openalex" in url: raise http(429)
            calls.append(url)
            if len(calls) < 3: raise http(429)  # 退避两次才成
            return json.dumps({"title": "T", "citationCount": 1, "referenceCount": 0, "references": [], "citations": [{"title": "C", "year": 2026, "publicationDate": None, "citationCount": 3, "externalIds": {"DOI": "10.1/x"}}]})
        code, out = run(papers.links, "2609.14858", 10, None, get=get)
        self.assertEqual((code, len(calls)), (0, 3))
        self.assertIn("参考文献没收录。来源 Semantic Scholar；没读到 OpenAlex（429 限流）", out)
        self.assertIn("- C | 2026 | 被引 3 | https://doi.org/10.1/x", out)

    def test_both_limited_is_not_silent(self):
        def get(url, *a, **k): raise http(429)
        code, out = run(papers.links, "2609.14858", 10, None, get=get)
        self.assertEqual(code, 1)
        self.assertEqual(out.strip(), "没读到：OpenAlex（429 限流）、Semantic Scholar（429 限流）")


class Search(unittest.TestCase):
    def test_output_unchanged(self):
        day = dt.date.today().isoformat()
        with mock.patch.object(papers, "hugging", lambda q, d: [("2612.00001", day, "T", "about", 5)]), mock.patch.object(papers, "arxiv", lambda q, d: 1 / 0):
            code, out = run(papers.search, "agent memory", 30, 15)
        self.assertEqual(code, 0)
        self.assertEqual(out, f"「agent memory」最近 30 天 1 篇\n- T | {day} | 5 赞 | https://arxiv.org/abs/2612.00001\n  about\n没读到：arXiv（division by zero）\n")


if __name__ == "__main__":
    unittest.main()
