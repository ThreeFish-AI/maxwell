# negentropy 做过的视频

成品，原样留存，不重制。主人点名要改哪一集，按 `vibe-video` 改 `source/` 里的工程，改完重跑 `python3 skills/influence/scripts/videos.py pull`。

| 目录 | 是什么 | 从哪来 | 多少 |
|---|---|---|---|
| `finished/` | 94 个视频，连同字幕和配音，各版本都在 | 本机的视频交付目录 | 548 个文件，4,229 MB |
| `source/` | 每集的取证、策划、逐字稿、分镜、画面源码，加实拍项目和分集表 `series.json` | 原来在 negentropy 仓库 `apps/negentropy-influence`，现在这份是正本 | 1994 个文件，23 MB |
| `takes/` | 每句旁白合成出来的原始素材，按集目录名放；改过名的集，新名字是指到旧目录的软链 | vibe-video 的本机素材库 | 12474 个文件，206 MB |

归档目录里没有成片的集：《上线之后，AI 才开始上学》、《AI 如何自己变强？》、《会写代码的 AI，开始给自己写代码》。素材库里没有配音素材的集：《上线之后，AI 才开始上学》、《AI 如何自己变强？》、《会写代码的 AI，开始给自己写代码》。

收于 2026-12-30，跟原件逐个比过。核对：`python3 skills/influence/scripts/videos.py check`。
