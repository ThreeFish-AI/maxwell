"""在踩坑记录末尾登记新条目：索引表补一行，文末加详情。用法：issues.py <issue.md>"""
import pathlib, sys
f = pathlib.Path(sys.argv[1]); text = f.read_text()
NEW = [
    ("I-317", "把别的仓库连历史搬进来：老提交说明里的 `#12` 会连到、关掉这边的 12 号，`@名字` 会通知不相干的人。合进来之前改写成「仓库名#12」，推之前拿 GitHub 的渲染接口数一遍", """\
- **问题描述**：四个技能连 727 笔老提交搬进 `skills/arsenal/`。原样合进来，说明里的 `(#12)`、`Fixes #12` 在这边指的是另一件事：推上去就在那个号下面多一条引用，合进 `main` 还会把它关掉。`@remotion` 这种包名会通知到同名的账号。
- **表因 / 根因**：GitHub 按提交所在的仓库认 `#数字`，不管它从哪搬来。推上去才发现，就只能改写历史。
- **处理方式**：在临时克隆里用 `git-filter-repo` 改：`#12` 写成 `vibe-video#12`，包名去掉 `@`，路径挪到新位置，图和图页不带进历史。不带账号名：写成 `账号/vibe-video#12` 会反过来在老仓库的 PR 下面刷出几百条引用。
- **验证**：732 笔说明交给 GitHub 的 `markdown` 接口按这个仓库渲染，只连出 19 处本来就写了完整网址的 PR。老仓库现在有的每份文字文件，碰过它的提交在新位置都在，作者、日期、标题对得上。
- **后续防范**：再搬仓库，先渲染、再推。PR 只能用 merge commit 合，squash 会把历史压掉，`git log <文件>` 就断在搬家那天。
- **同类问题影响**：原来把自己当仓库根目录的代码也要找一遍：搬进来以后 `git rev-parse HEAD`、`git ls-files` 说的是外面那个仓库，不报错，只是答非所问。这次改了 `guided-learn` 三处取提交号的和 `vibe-video` 查知识索引的那条测试。
"""),
    ("I-318", "PR 里改了 `repo.py` 的放行规则，合并后头一次 `pull` 用的还是家里的老规则，新放行的 7 份文件没拿回来。拉两遍", """\
- **问题描述**：`repo.py` 原来只放行仓库根下的 `docs/.agents/`，法器自己的 `docs/.agents/` 推不出去也拿不回来。放行的改动和这 7 份文件在同一个 PR 里：合并后在家里 `pull`，7 份都没写，末尾说「不归同步管，没碰」。
- **表因 / 根因**：正在跑的是家里那份老脚本，新脚本是它这一遍才写下去的，下一遍才用得上。
- **处理方式**：再跑一遍 `pull`。
- **验证**：临时的家里放老脚本、`main` 换成这个分支：头一遍缺 7 份，第二遍拿全，接着 `look` 说「跟 main 一样，没有要推的」。
- **后续防范**：PR 里动了 `repo.py` 的 `NEVER` 或 `home.py` 的 `SKIP`，在正文写明合并后要拉两遍；看到「不归同步管」点名的文件是这个 PR 刚加的，就是这个原因。
- **同类问题影响**：反过来，规则收紧的那次，头一遍会照老规则把不该来的写进家里，要自己删。
"""),
]
for i, title, body in NEW:
    if f'<a id="{i}"></a>' in text: sys.exit(f"{i} 已经有了")
    lines = text.splitlines(keepends=True); rows = [n for n, x in enumerate(lines) if x.startswith("| I-")]
    lines.insert(rows[-1] + 1, f"| {i} | {title} | ✅ 已完成 | 2026-12-31 | [详情](#{i}) |\n"); text = "".join(lines).rstrip("\n") + f'\n\n<a id="{i}"></a>\n\n## {i}：{title}（2026-12-31）\n\n{body}'
f.write_text(text); print("登记了", [i for i, *_ in NEW])
