# vibe-video PR #130，第三轮

## 1. 最后的提交

`71ccea0`，已推到 https://github.com/ThreeFish-AI/vibe-video/pull/130 ，还是草稿。四条都做了，edge 那条连 import 共六行。

## 2. 第 1 条改前改后的报错

真命令行跑的：集目录改过名，库里还是旧叶名，集里 mp3 和 `.sha` 都在。没修好时 `tts --plan` 回「待合成合计 0 句」。

改前（`b590151`）：

```
ERROR tts-store 里找不到这一集的 raw：$STORE/ep（目录不存在）
ERROR 先核对两处：VIBE_VIDEO_TTS_STORE（现在是 $STORE）指的是不是存这一集的库，盘挂没挂上、读不读得了；集目录名 ep 改没改过，改过就照 references/07-tts-voice.md 的「tts-store 键与集目录改名迁移」迁
ERROR 核对完先跑 tts --plan 对账，再重跑本脚本。对上之前别直接跑 tts：它会整句重录，或者把集里已加速的 mp3 当成 raw 存进库
```

改后：

```
ERROR tts-store 里找不到这一集的 raw：$STORE/ep（目录不存在）
ERROR 先核对两处：VIBE_VIDEO_TTS_STORE（现在是 $STORE）指的是不是存这一集的库，盘挂没挂上、读不读得了；集目录名 ep 改没改过，改过就照 references/07-tts-voice.md 的「tts-store 键与集目录改名迁移」迁
ERROR 核对完直接重跑本脚本，不再报这一条才算对上。对上之前别跑 tts：它会整句重录，或者把集里已加速的 mp3 当成 raw 存进库。也别拿 tts --plan 当准：集里的 mp3 和 .sha 都在时它不查库，没修好也回 0 句
```

照改前的话接着跑 `tts`，库里存进去的是已加速的那份（80 帧，raw 是 100 帧）。照改后的做，迁好键直接重跑，`--check` 退出码 0。

## 3. 验收最后几行

```
通过  改坏会红：路径越界拦截
通过  改坏会红：真 ffmpeg 变速不变调
通过  仓库自己的测试全过
        1463 passed, 23 skipped, 15 xfailed in 51.08s
全部通过（100 秒）
```

## 4. 没做的

1. **三处读标记，有一处没用 `errors="replace"`。** 扫描那句是你验收脚本的锚点，改了会报「找到 0 处」，所以在外面接住异常，效果一样，有用例盯着。
2. **一个旧坑没动，不在这四条里。** 集里的 mp3 没了、`.tempo` 还在、库里也没有时，整集重配之后旧标记会让本脚本跳过，`--check` 报时长偏离，删掉全部 `.tempo` 再跑就好。跟 `tts --force` 之后是同一个坑，台账和 PR 正文写了。
3. **RSI 协议里 PR 之后的上下文审阅没派**，因为任务说不用子代理。
