#!/bin/bash
# 立「网站 7 处小毛病」的契约。在家目录里跑
cd /Users/cm.huang/.orca/bots/attention || exit 2
python3 skills/action/scripts/loop.py new site-leftovers \
  --repo /Users/cm.huang/Documents/projects/aurelius/maxwell --base origin/main --risk 中 --rounds 3 --usd 30 \
  --goal '线上 Wiki 和 README 的 7 处小毛病修好，别的页面跟现在一样。哪 7 处、怎么算好，照任务书 /Users/cm.huang/.orca/bots/attention/data/drafts/site-leftovers/design.md' \
  --out '不换图标，不改架构图，不动 corpus/ 和 docs/research/ 的正文，不升级依赖，不顺手重构，不发布网站' \
  --case '宽 32、不在图标目录里的图（论文《Code as Agent Harness》那两张） | 点一下、按 Enter 都打开大图，能用 Tab 走到' \
  --case '图标目录 /data/brand/faculties/ 里的图，写了宽、没写宽、带 style 三种 | 都是行内小图，点了不放大，宽高和 style 原样带上' \
  --case '宽写成 30%、abc、空的 | 不报错，照普通图处理' \
  --case '首页、文章、图谱、「没找到」几种页面 | 每页有且只有一个 id="wiki-main"，是 <main>，接得住焦点' \
  --case '标题开头放图：markdown 写的、带替代文字的、用 <img> 写的，后面都跟普通空格 | 目录的锚点跟 rehype-slug 给正文标题的 id 一样，目录显示的字前后没有空格' \
  --case '只有图没有字的标题、两个一样的标题 | 不报错，后面标题的锚点照样对得上' \
  --case 'docs/concepts 下全部说明页的标题 | 目录锚点跟正文 id 一个不差' \
  --case '代码里的 [x](y)、![alt](src)、[Exp 1]: z：三个反引号、波浪线、套在列表里、没写结尾的代码块，还有行内代码 | 一个字不变' \
  --case '同一篇里代码外的链接和图，链接文字里带行内代码的也算 | 照旧改写' \
  --protect apps/wiki/tests \
  --tests apps/wiki/tests/components/MarkdownRenderer.test.tsx --tests apps/wiki/tests/components/skip-link.test.tsx \
  --tests apps/wiki/tests/lib/markdown-headings.test.ts --tests apps/wiki/tests/exporter/test_wiki_docs_ingest.py \
  --open apps/wiki/exporter/export_wiki_files.py \
  --setup '(cd apps/wiki && pnpm install --frozen-lockfile)' \
  --check 'mkdir -p .temp && uv export --quiet --frozen --no-hashes --script apps/wiki/exporter/export_wiki_files.py -o .temp/exporter.txt && uv run --no-project --python 3.13 --with-requirements .temp/exporter.txt --with pytest==9.0.3 pytest -q apps/wiki/tests/exporter/test_wiki_docs_ingest.py && (cd apps/wiki && pnpm exec vitest run tests/components/MarkdownRenderer.test.tsx tests/components/skip-link.test.tsx tests/lib/markdown-headings.test.ts)'
