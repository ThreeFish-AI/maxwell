# 发布 Wiki

**主人定的三条**：文章只从家目录的 `corpus/` 取；推到 negentropy 发布脚本指向的站点仓库；过程里不往电脑的 home 写，也不动家目录以外的本机路径。`publish_wiki.py` 把这三条做进了系统沙箱：只写得进一个临时目录，做完删掉。所以只用它发，不直接跑 negentropy 里的脚本，不在主人的克隆里发。

**现在还推不了**：等 negentropy 的 PR「Wiki 改成从文件发布」合并。没合并时演练会停下来报错。合并后删掉这一段。

1. **演练**：`python3 skills/influence/scripts/publish_wiki.py rehearse`，约两分半，放后台跑。站点和报告进 `data/wiki/pending/`，不推送。
2. **读报告**：
   - 说「不能上线」的先解决：缺的图、还从仓库取的图、不进站的文件在别的页面里留下的标题或链接。
   - 扫到的词一处一处看上下文。真是不该公开的就停：先请主人从仓库里拿掉，再重新演练。草稿和译文这类不进站的，文件名写进 `data/wiki/skip.txt`。
   - 收录的文章看许可：没写明可以转载的，只放摘要和原文链接。
   - 消失的页面，每一个说得出原因。主人点头的才写进 `data/wiki/removed-ok.txt`。
3. **问主人**：新增哪些、消失哪些、扫到的词怎么处理、哪些只放摘要，附报告。
4. **推**：主人点头后 `python3 skills/influence/scripts/publish_wiki.py push --digest <指纹>`。推的就是演练过的那一份；这期间文件变过就不推。
5. **看线上**：`gh api repos/ThreeFish-AI/threefish-ai.github.io/pages/builds/latest --jq .status` 变成 `built` 之后，打开首页、一篇新文章和一张图。
6. **要退回**：推送前线上旧版已存成 `master-archive-<时间>` 分支，跟主人确认后从它恢复。

语料库里的新文章要上 Wiki：主人点头后，在 `data/wiki/wiki.json` 的 `docs` 里加一条，许可写在说明里。没列进去的不会发。
