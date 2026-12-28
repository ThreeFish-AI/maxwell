**结论：先别合。** 前 3 条要先修，第 4 到 7 条建议一起改，都实测过。

## 合并前要修

1. **重复用同一个 `--out-name` 会拿到旧音频。** 只要同名 mp3 存在就算缓存命中，不看文本、风格、引擎变没变（`scripts/dub.py:109`、`scripts/dub.py:173`）。我用 `--out-name intro` 连配三段不同内容，后两次返回的都是第一段，还标着 `"cached": true`。
   - 改法：把摘要存在 mp3 旁边，对得上才算命中。

2. **「闲了自动收掉」只在 `say` 正常跑完时成立。** 停服务靠 `say` 的 `finally`，拉起服务那句却在 `try` 外面（`scripts/dub.py:194`、`scripts/dub.py:212`）。下面几种情况服务会一直留着，后面的 `say` 只复用、不收：
   - **中途被打断**：加载模型时按 Ctrl-C，或任何时候被 kill。加载要 1 到 2 分钟，Claude Code 的 Bash 默认 2 分钟超时，很容易碰上。
   - **加载超过 300 秒**：命令报错退出，但没杀掉已拉起的进程，它随后照样起来（`scripts/dub_server_ctl.py:300`）。首次运行还要下载辅助模型，可能超时。
   - **加载期间跑 `server stop`**：返回 `not-running`，停不掉。
   - **`--keep-server` 和 `server start`**：本来就没有空闲回收。

   正常跑完时又收得太急：连配两句，模型加载了两次。
   - 改法：让服务自己空闲几分钟后退出，`say` 不再管停。

3. **两个 `say` 同时冷启动，模型会加载两份。** uvicorn 加载完模型才监听端口，所以「正在加载就等它」的分支（`scripts/dub_server_ctl.py:258`）在加载期间查不到服务，会再拉一个。代码注释写一份常驻约 10 GiB，24 GB 的机器很可能卡死。Agent 并行配几句就会触发。
   - 改法：拉起前按端口加文件锁。

## 建议一起改

4. **服务起不来也要等满 5 分钟才报错。** 等待时不检查子进程是否已退出（`scripts/dub_server_ctl.py:300`），加上这个检查就行。
5. **`server stop` 给远端地址，会停掉本机同端口的服务**（`scripts/dub_server_ctl.py:348`）。`start_server` 里有本机判断，这里漏了。
6. **index-tts 分块会改坏文本**（`scripts/dub_textprep.py:59`、`:103`、`:124`）。拼接时应保留空格和换行处的停顿，英文句末不该补 `。`。听感没测。
   - 英文 `Hello world. How are you? Fine, thanks.` 变成 `Hello world.How are you?Fine, thanks.。`
   - 中文分行如果没有句末标点，会粘成一句。
7. **仓库里没有 `SKILL.md`、`references/` 和 `tests/`。** 我按你说的「整个仓库」理解，如果是后续再补，这条可以忽略。
   - 给外部项目定位用的 `find_dub_root()` 必定失败（`scripts/dub_paths.py:18`）。
   - 报错里指向的 `references/ENGINES.md` 不存在。
   - `CHANGELOG.md:11` 说的「以黄金哈希钉死」没有对应测试。

## 小问题

- `--rate -10%` 是帮助里的示例，实际会报错，得写成 `--rate=-10%`（`scripts/dub.py:389`）。
- 漏写 `--engine index-tts` 时，`--style`、`--ref`、`--final-voice` 会被忽略，直接用 edge 音色出声，没有提示。
- `--server` 末尾带 `/` 时，健康检查能过，合成报 404（`scripts/dub_engine_indextts.py:168`）。
- 显存不足的报错让人调 `--mps-mem-limit-gib`，但 `dub.py server start` 没有这个参数。

## 测试范围

我用同结构的假服务在别的端口上测，没起真服务，也没联网合成。真实内存占用、音质和 edge 的实际合成都没验证。别的客户端正在用时服务没被误停，用完后也正常收掉了。

**下一步**：先修第 1 条，再把 2、3、4 合成一次改动，它们都出在服务由谁起、由谁收上。做不做由你定。