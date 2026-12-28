# 发布 Wiki

命令里的 `${CLAUDE_SKILL_DIR}` 指本技能的目录（`references/` 的上一层）：这份是按路径读的，变量不会自动换，照抄前换成真实路径。

**主人定的三条**：整站从家目录里维护的文件发；推到 `apps/wiki/scripts/publish-wiki-pages.sh` 指向的站点仓库；过程里不往电脑的 home 写，也不动家目录以外的本机路径。语料库的文章只从 `corpus/` 按白名单取。`docs/` 和网站程序 `apps/wiki/` 从仓库 `ThreeFish-AI/maxwell` 的 `main` 取，演练时跟家目录逐个文件比，对不上就停；`docs/` 里的文章不过白名单。`publish_wiki.py` 把这些做进了核对和系统沙箱：只写得进一个临时目录（做完删掉）和 pnpm 的锁目录（不删）。所以只用它发，不直接跑仓库里的脚本，不在主人的克隆里发。

1. **演练**：`python3 "${CLAUDE_SKILL_DIR}/scripts/publish_wiki.py" rehearse`，约四分钟，放后台跑。站点和报告进 `data/wiki/pending/`，不推送。家目录里没有 `docs/`、`apps/wiki/` 就先 `repo.py pull`；演练说家目录跟提交对不上时（`docs/`、`apps/wiki/`，加上文章引用的其他仓库图），家里改过的推上去、合进 `main`，仓库里更新的用 `repo.py pull` 拿回来。`--source`、`--branch` 换了来源的只能看，推不上去。站点里有软链接，或者已经有 `publish-stamp.txt`，演练会停。
2. **读报告**：
   - 说「不能上线」的先解决：缺的图、还从仓库取的图、停发的字（`data/wiki/wiki.json` 的 `stop`，加上本机 `data/private-terms-move.json` 的 `wiki_stop`）、只放摘要的页带了全文或没有摘要。
   - 扫到的词一处一处看上下文，拿不准的问主人。
   - 消失的页面，每一个说得出原因。主人点头的才写进 `data/wiki/removed-ok.txt`。
   - 自动跳转的旧网址，看一眼跳到的页对不对。
3. **问主人**：来源和提交、新增哪些、消失哪些、扫到的词怎么处理，附报告。
4. **推**：主人点头后 `python3 "${CLAUDE_SKILL_DIR}/scripts/publish_wiki.py" push --digest <指纹>`。推的就是演练过的那一份；这期间文件变过就不推。
5. **看线上**：过几分钟 `python3 "${CLAUDE_SKILL_DIR}/scripts/publish_wiki.py" live`。它先取站点里的标记文件 `publish-stamp.txt`（内容由整站算出来，推之前放进去的），跟 `data/wiki/last-push.json` 记的对上了，才逐个网址打开比内容，查首页标题、一张图和只放摘要的页，不登录。说「还没换成」是 GitHub 没构建完，过一会儿再跑；说「没连上」多半是本机网络，「服务端暂时出错」是 429 或 5xx，这两种都重试过一次，不算发坏了；说「取不到标记文件」照着状态码查。刚推完 15 分钟内个别页面旧的或 404，可能是缓存，过 10 分钟再跑。
6. **要退回**：先问主人。

语料库里的新文章要上 Wiki：主人点头后，在 `data/wiki/wiki.json` 的 `docs` 里加一条：放全文的写许可 `license`（照实写原文上的字样，原文没写就写「原文没写」），只放摘要的写 `summary` 和原文网址 `source_url`（`summary` 只用段落、行内链接、强调和行内代码；用了表格、标题、列表、引用、图片、代码块、HTML、引用式链接、带括号的网址、反斜杠转义或 `<网址>` 会停下点名），两样都没写演练会停。语料库里没列进去的不会发；`docs/` 里新加的会跟着上站。
