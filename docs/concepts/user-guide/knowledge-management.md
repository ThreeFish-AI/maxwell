---
title: 收资料、问资料、精读
description: 怎么把 PDF 和网页收进语料库、转坏了怎么办、怎么问自己收过的资料，以及精读从收录到进站。
sidebar_position: 5
---

# 收资料、问资料、精读

这一页讲怎么把值得留的材料变成以后查得到的知识。经常收论文和网页、或想照着搭一套个人知识库的人看。内部怎么实现见 [知识库怎么设计](../subsystems/035-the-knowledge-base.md)。

## 收一份材料

直接说：「收一下这篇 `<网址或本地路径>`」。它走 `internalization`，依次做这几步：

1. 先认是不是在售的书。出版社在卖的书，公开仓库里只放元数据和自己写的摘要。
2. 问你能不能公开全文，点头才写进 `skills/internalization/public-corpus.txt`；没点头的只留本机，照样能搜。
3. 转成 Markdown。PDF 每 40 页一段，一段一到八分钟，超过 40 页的放后台跑。只转来源可信的 PDF。
4. 逐页核对。缺的页和段落用 PDF 原文补在文末，丢的图表存成整页图片。
5. 用你平时会问的话入库并当场搜一次。
6. 拿它的主要结论跟旧资料对一遍，讲同一件事、说法打架或已被取代的写进答复。

对应第 3 到第 5 步的命令（占位换成实际值）：

```bash
python3 skills/internalization/scripts/intake.py pdf <路径或网址> --slug <名字>
python3 skills/internalization/scripts/intake.py web <网址> --slug <名字>
python3 skills/internalization/scripts/intake.py add <名字> --ask "<中文问法>" "<english terms>"
```

- 前两条只写进暂存区、打印核对结果；第三条才搬进语料库，成了会打印「入库了，用这个问法排第几」。
- 出现下面任一种情况，它会停下来告诉你缺什么，你点头才强行入库：一成以上的页整页没转出来、有页补不上、网页正文只留下不到七成。

## 转坏了怎么办

先别改转换程序，只重跑坏的那几页：

```bash
python3 skills/internalization/scripts/intake.py redo <名字> --pages <起-止>
```

它会换引擎试，比现在好又没伤到别的页才替换。几类常见情况：

- **扫描版**，没有文字层。先找有文字层的版本，实在没有再让机器认字，认完对着页图抽查。
- **网页只剩外壳**。多半要浏览器才渲染得出来，用隔离的浏览器存下网页再收。
- **登录墙、付费墙、403、验证码**。停，告诉你这页收不了，不找别的办法进去。你自己存成 PDF 或 HTML 给它。

症状对照表和救法见 [fidelity.md](../../../skills/internalization/references/fidelity.md)。

## 问自己收过的资料

说「我收过的资料里怎么说 `<话题>`」。它走 `perception`，先查索引是不是旧的，再中英各给一组关键词搜（要收的资料多半是英文，只给中文词会漏）：

```bash
python3 skills/perception/scripts/kb.py status
python3 skills/perception/scripts/kb.py search "<中文词 中文词>" "<english terms>"
python3 skills/perception/scripts/kb.py show <编号> --around 1
```

检索范围里有三种来源，分量不同，别混着引：

| 来源 | 怎么用 |
|---|---|
| 收录的原文 | 可以直接引 |
| 自己写的精读 | 用来定位，关键数字回原文核 |
| 踩坑记录 | 写着「已完成」的也先看代码再用 |

提示「命中偏弱」或者问题的核心词在库里一次都没出现，多半就是库里没有，它会直说。

## 精读从收录到进站

精读是把一份材料讲透，走四步：

1. 先照上面收录原文，精读里的数字都要能回到它。
2. 加载 [`guided-learn`](../../../skills/arsenal/guided-learn/README.md)，它管通读、讲解、外行测试和定稿。
3. 成稿进仓库的 [研究库](../../research/readme.md)（`docs/research/`），先告诉你落在哪个目录、编号几号，点头后派 worker 开 PR。规矩见 [research-library.md](../../../skills/internalization/references/research-library.md)。
4. PR 合进本仓后，用 `repo.py pull` 拿回家目录，再跑 `kb.py index`，用平时的问法搜得到才算入了库。线上站点不会自动更新，要发布得单独走一遍演练和确认，见 [报告、配图、视频、翻译、发布](reports-and-publishing.md)。

## 怎么知道成了

- **收录**：以 `intake.py add` 打出的「入库了，用这个问法排第几」为准；没有这行，就当没收进去。
- **问答**：以原文链接为准；关键事实用 `kb.py show` 或链接点不回原文的，当它没说。
