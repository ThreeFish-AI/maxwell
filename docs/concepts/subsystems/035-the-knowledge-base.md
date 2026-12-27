---
title: 知识库怎么设计
description: 一篇资料一个文件夹，从转换、逐页核对到入库、索引、检索和引用核对，以及检索质量怎么量。
sidebar_position: 2
---

# 知识库怎么设计

这一页讲一份 PDF 或网页进知识库后经过哪几关，答复里的引文凭什么信。想照着做，或想知道它查资料靠不靠谱的人看。日常用法见 [收资料、问资料、精读](../user-guide/knowledge-management.md)。

![从收一份材料到引用核对：收 PDF 或网页、转成 Markdown、逐页核对补缺、入库、建索引、用平时的问法搜到，写答复时按编号核对引文](../../assets/architecture/maxwell/maxwell--knowledge-flow-dark.png)

## 一篇一个文件夹

语料库里每份资料是一个文件夹：

| 文件 | 是什么 |
|---|---|
| `doc.md` | 转成 Markdown 的正文，检索和引用都读它 |
| `meta.json` | 标题、类型、来源网址、收录日期、页数和校验记录 |
| `source.pdf` 或 `source.html` | 原件 |
| `source.txt` | 从 PDF 抽出的纯文字，页之间用换页符分开 |
| `assets/` | 正文引用的图 |
| `doc.zh.md` | 中文译文，有的才带 |

在售的书只放元数据和自己写的摘要，正文和原件不放。整个文件夹人能读、脚本能读、能看差异，也能整份拷走。

## 从原件到入库

脚本是 [intake.py](../../../skills/internalization/scripts/intake.py)。`pdf`、`web`、`redo` 只写进暂存区、打印核对结果，`add` 才搬进语料库。

- **转换**。PDF 跑的是家目录 `apps/perceives/` 的代码（[说明](../../reference/perceives/readme.md)），每 40 页一段；要的包装在家目录外。改了代码直接影响收录，改了 `uv.lock` 要按 README [「搬到你的 Bot 上」](../../../README.md#搬到你的-bot-上) 第 3 步重装。网页用正文抽取工具，图片按内容认。
- **逐页核对**。[pdfcheck.py](../../../skills/internalization/scripts/pdfcheck.py) 拿 PDF 自带的文字跟转出来的比：缺页缺段用原文补在文末，丢的图表存成整页图片，对不上的页点名让人看。
- **过闸**。空页、扫描版、单词粘成一串、有页补不上、整页没转出来超过一成、网页正文留下不到七成，任何一条就停，要你点头并写明原因才放行。
- **查重**。同一份原件或同一个网址收过就不再收。

## 索引和检索

索引是一个 SQLite 文件，几秒重建。[kb.py](../../../skills/perception/scripts/kb.py) 按标题切段，太长的再按段落切，碎段并进后一段。中文切成相邻两字，英文做词干还原；排序时标题和小节名比正文权重高，按篇排，每篇取最像的一段。

```bash
python3 skills/perception/scripts/kb.py index
python3 skills/perception/scripts/kb.py search "<中文词 中文词>" "<english terms>"
```

两组词的结果交替合并。范围是收录的原文、自己写的精读和踩坑记录，`--src corpus`、`--src research`、`--src issue` 分开看。最好的一段覆盖太少时提示「命中偏弱」，它只提示、不下结论：实测里没答案的题大多落在线下，有答案的题也有一部分落在线下。

## 引用核对

草稿里每条引用标上语料库段落编号 `[k1234]` 或网址 `[https://…]`，原话放进「」、一字不改，然后：

```bash
python3 skills/perception/scripts/kb.py cite <草稿.md> --render
```

它按编号和网址抓原文：

- 引文在原文里找不到，算「不对」，不出成稿。
- 语料库的引文另对一遍 PDF 原文，转换时认错的字在这里露出来。
- 数字没找到、网页读不全，列成「要看」让人逐条看。
- 有数字却没带标记的段落，列出来。

过了之后 `--render` 把标记换成带页码或小节名的链接。这一步作不了全部担保，关键事实还是点回原文看。

## 检索题怎么量

评测脚本是 `python3 skills/_evals/run_search.py`。题目由没看过检索代码的会话出，检索词由只看到问题的会话写，有答案和没答案的题混在一起。2026-12-27 那次的结果记在 [测试说明](../../../skills/_evals/README.md)：有答案的 30 题全部排进前三，第 1 名 17 题；没答案的 10 题有 9 题提示查不到。

这些题的答案在作者的语料库里，你要量自己的库，得照同样的分工出一套自己的题。
