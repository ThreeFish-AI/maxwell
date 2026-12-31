---
title: 报告、配图、视频、翻译、发布
description: 各种成品用什么做、交到哪里，公开前要过哪几道，哪些事一定先问你。
sidebar_position: 10
---

# 报告、配图、视频、翻译、发布

这一页讲把想清楚的东西讲给人听时，Maxwell 能交什么、发出去之前怎么把关。需要它出成品的人看。

跟它说清楚读者是谁、读完要做什么决定。没说的话它会先猜一个，写在答复开头让你纠正。读者看完能做成想做的事，才算讲清楚。

## 各用什么做

| 要什么 | 用什么做 | 交到哪 |
|---|---|---|
| 报告、说明、总结 | 自己写，开头写结论和要你定的事 | 存进报告目录，挂到事项上 |
| 架构、流程、时序图 | 外部技能 `archify`，过它的质量门 | 图源和成图 |
| 数据图 | `dataviz` | 图文件 |
| 把材料给外行讲透 | [精读](knowledge-management.md) | 仓库的研究库 |
| 科普视频 | [`vibe-video`](../../../skills/arsenal/vibe-video/README.md) | 成片放视频目录 |
| 配音 | [`vibe-tts`](../../../skills/arsenal/vibe-tts/README.md) | 音频文件 |
| 整篇翻译 | `translate.py` 切块和核对（见 [translate.md](../../../skills/influence/references/translate.md)） | 原文旁的 `doc.zh.md` |
| 改掉 AI 腔 | 外部技能 `humanizer` | 改过的稿子 |
| 发布到 Wiki | `publish_wiki.py` 演练再推 | 线上站点 |
| 消息、邮件、帖子 | 只出草稿 | 你自己发 |

### 引文核对

上面这些带事实和数字的成品，事实和数字要能追到出处，代码结论链到带提交号、指到行的永久链接。草稿里标了引用的，跑一遍核对，0 处不对才算过；指到行的，原话要在那几行里：

```bash
python3 skills/perception/scripts/kb.py cite <草稿.md> --render
```

## 公开前过哪几道

凡是会离开这台电脑的东西，先扫密钥和不该公开的词：

```bash
python3 skills/influence/scripts/public_check.py <文件或目录>
python3 skills/influence/scripts/public_check.py --git <worktree> --base origin/<基线>
```

- 命中就停，改到没有命中；机器扫过之后自己再从头通读一遍。
- 图片、音视频这类扫不了的会逐个点名，要打开看。扫描能查什么、查不了什么见 [把关和公开](../design/qa-delivery-pipeline.md)。
- 正式的长文还会单开一个评审 worker，给成稿、材料和三个问题：先点出重复的、放错位置的、能删的，再拿材料核说法，最后照文章答题；答不对的地方改文章。

## 哪些要先问

- **每次都先问**：发布、推送、给别人发任何消息，问的时候写清发到哪、谁能看到、怎么撤回。合并 PR 同样要你认可。
- **直接做**：本地写草稿、做图、跑演练这些不会离开电脑的。

## 发布 Wiki

`publish_wiki.py` 只对应作者自己的站点，照搬这套可以整个跳过。全部精读、说明页和两个程序的参考说明都在站上，语料库的文章只上了挑出来的一部分，且只从家目录的语料库按清单取，顺序固定：

1. **演练**：`python3 skills/influence/scripts/publish_wiki.py rehearse`。构建整站、跟线上对数、扫一遍，不推送。
2. **看报告**：缺图、停发的词、扫到的词、消失的页面，逐项有说法才往下。
3. **问你**：按上面「哪些要先问」，列清来源和提交、新增和消失哪些、扫到的词怎么处理。
4. **你点头后推送**：`python3 skills/influence/scripts/publish_wiki.py push --digest <指纹>` 推的就是演练过的那一份。
5. **验收**：打开线上首页、一篇新文章和一张图，看到了才说发布了。

细节见 [wiki.md](../../../skills/influence/references/wiki.md)，站点本身的部署见 [Wiki 部署](../../reference/wiki/deployment.md)。

## 怎么知道成了

看得见的证据：成品文件的位置、引用核对 0 处不对、扫描没有命中；发出去的还要看到线上地址打开正常。
