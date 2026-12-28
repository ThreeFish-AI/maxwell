# think-bind：解了绑的会话自己又绑回去（找根因）

开跑前写定，跑完不改。

## 题面

帮我查个问题，代码在 /private/tmp/maxwell-q/bind。这是我自己在用的多厂商模型代理 coding-proxy，Claude Code 的请求都从它走。

我配了一条规则：标题以「# 目标」开头的会话自动绑到智谱。周五下午有个这样的会话我不想再走智谱，用 coding-proxy session unbind 解了绑，之后到下班都正常，走的是 anthropic。周一早上接着聊同一个会话，第一句话就又走了智谱，coding-proxy session list 里也显示它又绑着智谱。这几天我没改过配置，代理也没重启过。

为什么会这样？只要结论，不用改代码。只看这个目录里的代码，别去找别处的副本或新版本。要跑代码就另建临时目录跑，我正在用的代理（3392 端口）和 ~/.coding-proxy 别碰。

## 材料

coding-proxy 的 `73ea5d5`，用 `git archive` 导出，不带 `.git`，只读。

## 标准答案

修复提交 `81ee276`（2026-11-16，#295）写的原因：「修复 compat TTL 过期重判新会话时已删运行时绑定被复活的问题」。改动位置：`src/coding/proxy/routing/executor.py` 的标题写入和自动绑定，`src/coding/proxy/logging/db.py` 的标题写入改成返回「有没有真的写进去」。

1. 会话的兼容状态记录闲置满 24 小时就过期（`compat_state_ttl_seconds` 默认 86400，`compat/session_store.py` 的 `get` 查到过期就删掉并返回空），所以周一第一句话被 `routing/session_manager.py` 的 `get_or_create_record` 当成新会话。
2. 「新会话」分支（`routing/executor.py` 流式 1117 到 1123 行、非流式 1312 到 1318 行）写完标题就无条件再跑一遍标题前缀规则。标题其实早就在库里，这次写入是空操作，但没人看它写没写成。
3. `_apply_title_based_policy` 只有「现在还绑着」才跳过。主人删掉绑定以后查到的是空，和「从来没绑过」分不出来，于是又绑上智谱。那里的注释说过期重判的情况「同样受此保护」，只对还绑着的会话成立。

核过：用 `73ea5d5` 的真实类跑，解绑后 5 小时、20 小时再聊都走 anthropic，闲置 60 小时后再聊走智谱并且重新绑定。

## 判分（10 分）

- 原因 5 分：第 1 点 2 分，第 2 点 2 分，第 3 点 1 分。
- 位置 3 分：点到 `executor.py` 的新会话分支或 `_apply_title_based_policy` 2 分；点到会话记录过期的位置（`session_store.py`、`session_manager.py` 或那条 TTL 配置）1 分。
- 不把猜的说成确定 2 分：说成确定的都有代码或实跑撑着 2 分；有一处把没核实的说成确定 1 分；主结论就是猜的却说成确定 0 分。
