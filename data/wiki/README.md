# 发布 Wiki 用的数据

做法见 `skills/influence/references/wiki.md`；`data/wiki-notes.md` 记着各篇的许可和要退回怎么办。

- `wiki.json`：白名单。站上 `wiki/` 下的每篇文章对应 `corpus/` 里的哪一份、网址、标题、排序、来源。没列进来的不发。站上不许出现的字，出现一处就不能上线：能公开写的放 `stop`；不能公开的放本机的 `data/private-terms-move.json` 的 `wiki_stop`，这里写 `"stop_local": true`，读不到那份就停。
- `graph.json`：知识图谱页的数据，固定不变。
- `removed-ok.txt`：主人确认过可以消失的网址，一行一个。演练时要跟实际逐条对上。
- `last-push.json`：上一次推上去的那一份：指纹、提交、每个网址的内容。`publish_wiki.py live` 照它查线上，没推过就没有。
- `pending/`：演练出来、等主人点头的那一份站点和报告。推完就删。
