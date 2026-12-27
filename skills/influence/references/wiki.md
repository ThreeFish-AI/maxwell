# 发布 Wiki

**主人定的三条**：语料库的文章只从家目录的 `corpus/` 取（negentropy 仓库 `docs/` 里的文章由它的导出脚本一起带上，不过白名单）；推到 negentropy 发布脚本指向的站点仓库；过程里不往电脑的 home 写，也不动家目录以外的本机路径。`publish_wiki.py` 把这三条做进了系统沙箱：只写得进一个临时目录（做完删掉）和 pnpm 的锁目录（不删）。所以只用它发，不直接跑 negentropy 里的脚本，不在主人的克隆里发。

1. **演练**：`python3 skills/influence/scripts/publish_wiki.py rehearse`，约四分钟，放后台跑。站点和报告进 `data/wiki/pending/`，不推送。
2. **读报告**：
   - 说「不能上线」的先解决：缺的图、还从仓库取的图、停发的字（`data/wiki/wiki.json` 的 `stop`，加上本机 `data/private-terms-move.json` 的 `wiki_stop`）。
   - 扫到的词一处一处看上下文，拿不准的问主人。
   - 消失的页面，每一个说得出原因。主人点头的才写进 `data/wiki/removed-ok.txt`。
3. **问主人**：来源和提交、新增哪些、消失哪些、扫到的词怎么处理，附报告。
4. **推**：主人点头后 `python3 skills/influence/scripts/publish_wiki.py push --digest <指纹>`。推的就是演练过的那一份；这期间文件变过就不推。
5. **看线上**：`gh api repos/ThreeFish-AI/threefish-ai.github.io/pages/builds/latest --jq .status` 变成 `built` 之后，打开首页、一篇新文章和一张图。
6. **要退回**：先问主人。

语料库里的新文章要上 Wiki：主人点头后，在 `data/wiki/wiki.json` 的 `docs` 里加一条：放全文的写许可 `license`，只放摘要的写 `summary` 和原文网址 `source_url`，两样都没写演练会停。语料库里没列进去的不会发；`docs/` 里新加的会跟着上站。
