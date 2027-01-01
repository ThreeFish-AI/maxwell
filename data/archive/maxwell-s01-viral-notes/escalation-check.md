s01-viral-production 的 check.py 第 4 段把 `--lang en` 放在了子命令前面（`pipeline.py --project <P> --lang en qa ...`），pipeline 报 `argument cmd: invalid choice: 'en'` 退出码 2。三项英文 QA（全幕、末 6 句、beat 头部）根本没有体检，脚本因此判红；中文那三项的 flag 是空表，不受影响。

`--lang` 是 qa 的子命令选项，把 flag 挪到 `qa` 之后就行。我没有动脚本，只把 `--lang en` 挪到 `qa` 后面手工跑了同样三条，输出都是 FAIL 0 · WARN 0：
- 全幕：`qa --video out/draft.en.mp4 --scene P0 --scene P1 --scene P2 --scene P3 --scene P4 --check --lang en`
- 末 6 句：`qa --video out/draft.en.mp4 --last-n 6 --check --lang en`
- beat 头部：`qa --video out/draft.en.mp4 --beat-heads 4 --check --lang en`

其余 19 项已过：草渲中文 268.84 秒、英文 254.19 秒，都是 1920×1080、30fps。

请修脚本。我提交推送以后再跑一次 check.py：全绿才判；还红就不判，剩 2 轮，不拿已知的假红去占。
