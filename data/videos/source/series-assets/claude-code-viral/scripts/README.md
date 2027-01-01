# 第 2 集起的文案

2027-01-01 写好、定稿的 16 集文案先放在这里，做到哪一集，那一集的稿子就搬走。

| 文件 | 是什么 |
|---|---|
| [series-plan.md](./series-plan.md) | 全系列编导案：一句主线、同一个小项目怎么长大、每集交出去哪件活、前后呼应 |
| [series-check.md](./series-check.md) | 17 集放在一起核过的结果，核到句号 |
| `sNN-*/narration.md` | 这一集的口播，一行一句，带画面备注 |
| `sNN-*/directing.md` | 这一集的编导：定位、分镜、道具、边界，每句话的出处 |
| `sNN-*/narration.en.md` | 这一集的英文口播，句号跟中文一对一 |
| [onscreen-en.md](./onscreen-en.md) | 画面上的中文标签，英文版各写什么 |
| [check.py](./check.py) | 查稿子的脚本，中英一起查，只用标准库 |
| [course-words.txt](./course-words.txt) | 画面上可以出现、口播没念的英文，每个都记着在课程或官方文档的哪个文件 |

## 做一集时怎么搬

在 `data/videos/source` 下跑，拿第 3 集举例：

```sh
uv run --no-project ../../../skills/arsenal/vibe-video/scripts/scaffold.py s03-permission --title "放手让 AI 改电脑前，先给它装上这三道闸" --series claude-code-viral
git mv series-assets/claude-code-viral/scripts/s03-permission/{narration,narration.en,directing}.md episodes/claude-code-viral/s03-permission/script/
```

标题照抄 `narration.md` 第一行。这里不留底稿：同一集两处都有，以后改了一份忘了另一份，`check.py` 会直接报错。挪走以后它照样查得到那一集，`series-plan.md` 里的呼应也照样对得上句号。

## 改稿以后怎么查

```sh
python3 series-assets/claude-code-viral/scripts/check.py                      # 全查，几秒钟
python3 series-assets/claude-code-viral/scripts/check.py --material <材料目录>  # 再加上出处
```

- 改一集也要全查：套话是 17 集一起数的，这一集多一句「你再也不用」，超的可能就是它。
- 改了中文，英文那一句跟着改：句号要一对一，少一句、多一句都报，意思对不对得人看。还没有英文稿的集会跳过，说一声。
- 材料是课程和官方文档的拷贝，不进仓库。没给 `--material`，出处里的原话搜不搜得到、`course-words.txt` 里的词是不是真有，这两样就不查，最后会说一声。改了出处的，在有材料的机器上带着它再跑一遍。
- 画面上要多写一个英文词：课程里有的，加进 `course-words.txt`，写上在哪个文件；课程里没有的，改成中文或者画色块。观众自己会敲的命令（`/compact` 这类），官方文档里有也行。
- 提交以后 CI 会跑 [tests/test_scripts.py](../tests/test_scripts.py)，跑的是同一份 `check.py`。
