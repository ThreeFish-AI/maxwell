# Changelog

All notable changes to this project will be documented in this file.

## [Unreleased]

### Added

- 阿里 qwen-audio-4-tts 引擎 [vibe_tts_engine_qwenaudio.py](scripts/vibe_tts_engine_qwenaudio.py)，眼下只给 vibe-video 用，`vibe_tts.py say` 还不认它。传声音样本是里面单独一条命令 `upload-sample`，要写主人点头的原话；[VOICE-REFS](references/VOICE-REFS.md) 里「样本不外传」写明了唯一的例外。
- 给 vibe-video 的按句配添两个库函数：[vibe_tts_textprep.py](scripts/vibe_tts_textprep.py) 的 `split_spoken` 把一行口播切成一句一句，小数、文件名、省略号、缩写、引号里的句号都不切，句子拿文件名、缩写或单个字母收尾的照样认得出来；[vibe_tts_audio.py](scripts/vibe_tts_audio.py) 的 `join_spoken` 把各句录音修掉首尾空白、接上停顿，拼成一条 MP3。`vibe_tts.py say` 的行为没变。

## [0.1.1] - 2026-12-31

### Changed

- 源码搬进 [ThreeFish-AI/maxwell](https://github.com/ThreeFish-AI/maxwell/tree/main/skills/arsenal/vibe-tts) 的 `skills/arsenal/vibe-tts/`，提交历史一起带过来。安装命令换成只取这个目录，找不到 vibe-tts 时打印的安装命令跟着换；毛病和经验以后走 maxwell 的 PR（[rsi-hook](references/rsi-hook.md)）；[SKILL.md](SKILL.md) 多一节「在 Maxwell 派的 worker 里跑」；ruff 检查不再装成 Git hook，改成自己跑。老的装法照 [README](README.md#安装) 重新取一份、链接指过去就行：2026-10-13 更名以后从老仓库装的，缓存和数据目录不用动；更名以前装的 `dub`，环境变量和数据目录的名字要照下一条换。

- 仓库与 Skill 更名 `dub` → `vibe-tts`：入口 `scripts/vibe_tts.py`、库模块 `vibe_tts_*` 前缀、六个环境变量 `VIBE_TTS_*`、数据目录与缓存盐同步更名；黄金哈希与引擎摘要格式不变（与 vibe-video 跨仓同值）。

### Added

- 首版：把 vibe-video 的配音（TTS）机制抽成独立 Skill。`dub.py say` 以文本 + 风格产出 mp3，提供 `edge`（微软预置音色）与 `index-tts`（IndexTTS-2.5 本地声音克隆）两个引擎，输出到 `DUB_OUTPUT_DIR`。
- index-tts 服务按需自动拉起；收尾时若实例仍被其他进程占用，不杀，起有界 watchdog 巡检至连续空闲后再停。
- 风格预设（含 story 段落演绎）与缓存摘要格式搬运自 vibe-video 且逐字节不变，以黄金哈希钉死；相关测试一并迁入，vibe-video 不再留副本。

### Fixed

- `server start` 子命令新增 `--mps-mem-limit-gib`（0=不设限）并透传给 `start_server`：长跑防 MPS OOM 的水位线参数此前只在库函数层可达，CLI 侧传参直接被 argparse 拒绝。
