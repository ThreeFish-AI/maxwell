"""核对 10 篇摘要。在家目录下运行：python3 -I data/drafts/wiki-summaries/check.py"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORPUS = HERE.parents[2] / "corpus"
SLUGS = """attention-is-all-you-need skillopt-lite running-an-ai-native-engineering-org
harness-design-long-running-apps effective-harnesses-long-running-agents dynamic-workflows-claude-code
agentic-design-patterns agent-harness-engineering-survey loop-engineering-ieee
self-improving-agents-era-of-experience""".split()
# 摘要里换算过的写法 -> doc.md 里必须出现的原写法
CONVERSIONS = {"4 万": "40K", "75 万": "750,000"}
BANNED = ["值得一读", "值得", "全面系统", "全面", "深入浅出", "总而言之", "综上", "众所周知", "赋能", "干货", "重磅", "本文"]
NUMBER = re.compile(r"\d+(?:\.\d+)?")


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def flat_numbers(s):
    s = re.sub(r"(?<=\d),(?=\d{3})", "", s)  # 1,300 -> 1300
    s = re.sub(r"(?<=\d\.) (?=\d)", "", s)  # 转换残留的 "0. 7758"
    return s


def numbers(s):
    return set(NUMBER.findall(flat_numbers(s)))


def facts_by_slug():
    out, slug, claim, lineno = {}, None, None, None
    for raw in (HERE / "facts.md").read_text(encoding="utf-8").split("\n"):
        if raw.startswith("### "):
            slug = raw[4:].strip()
            out[slug] = []
        elif m := re.match(r"- (.+) · L(\d+)$", raw):
            claim, lineno = m.group(1), int(m.group(2))
        elif raw.startswith("  > "):
            out[slug].append((claim, lineno, raw[4:]))
    return out


def main():
    failures = []
    facts = facts_by_slug()
    print(f"{'文件':42}{'字数':>5}{'含标点':>6}  段/句      数字(不重复)  facts条数")
    for slug in SLUGS:
        path = HERE / f"{slug}.md"
        if not path.is_file():
            failures.append(f"{slug}: 缺文件")
            continue
        text = path.read_text(encoding="utf-8").strip()
        doc = (CORPUS / slug / "doc.md").read_text(encoding="utf-8")
        doc_lines = doc.split("\n")

        cjk = len(re.findall(r"[\u3400-\u4dbf\u4e00-\u9fff]", text))
        words = len(re.findall(r"[A-Za-z0-9]+(?:[.,\-/_'+%][A-Za-z0-9]+)*", text))
        punct = len(re.findall(r"[\u3000-\u303f\uff00-\uffef\u2018\u2019\u201c\u201d]", text))
        strict, loose = cjk + words, cjk + words + punct
        if strict < 150 or loose > 260:
            failures.append(f"{slug}: 字数 {strict}/{loose} 超出 150 到 260")

        paras = [p for p in text.split("\n\n") if p.strip()]
        sentences = [len(re.findall(r"[。！？]", p)) for p in paras]
        if len(paras) > 2 or any(not 2 <= n <= 4 for n in sentences) or any("\n" in p for p in paras):
            failures.append(f"{slug}: 段落/句数不合 {len(paras)} 段 {sentences}")
        if re.search(r"[\u2012-\u2015\u2e3a\u2e3b]|--", text):
            failures.append(f"{slug}: 有破折号")
        if re.search(r"^#|https?://|\]\(", text, re.M):
            failures.append(f"{slug}: 有标题或链接")
        failures += [f"{slug}: 套话 {w}" for w in BANNED if w in text]

        body = text
        for shown, original in CONVERSIONS.items():
            if shown in body:
                if original not in doc:
                    failures.append(f"{slug}: 换算 {shown} 的原写法 {original} 不在 doc.md")
                if not any(shown in c or original in q for c, _, q in facts.get(slug, [])):
                    failures.append(f"{slug}: 换算 {shown} 没写进 facts.md")
                body = body.replace(shown, "")
        wanted, in_doc = numbers(body), numbers(doc)
        failures += [f"{slug}: 数字 {n} 在 doc.md 找不到" for n in sorted(wanted - in_doc)]
        for n in sorted(wanted):
            if not any(n in numbers(c) and n in numbers(q) for c, _, q in facts.get(slug, [])):
                failures.append(f"{slug}: 数字 {n} 在 facts.md 没有带原文的对照")

        for claim, lineno, quote in facts.get(slug, []):
            if len(quote) > 200:
                failures.append(f"{slug}: L{lineno} 引文超 200 字符")
            if norm(quote) not in norm(doc_lines[lineno - 1]):
                failures.append(f"{slug}: L{lineno} 引文和原行对不上")
        if not facts.get(slug):
            failures.append(f"{slug}: facts.md 没有这一节")

        print(f"{slug:44}{strict:>5}{loose:>7}  {len(paras)}段{str(sentences):8}{len(wanted):>6}{len(facts.get(slug, [])):>12}")

    print(f"\n{len(SLUGS)} 篇，问题 {len(failures)} 个")
    print("\n".join(failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
