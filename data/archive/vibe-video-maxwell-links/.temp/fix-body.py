import pathlib, re
p = pathlib.Path(".temp/pr-body.md")
s = p.read_text(encoding="utf-8")

def sub(old, new):
    global s
    assert s.count(old) == 1, (old[:30], s.count(old))
    s = s.replace(old, new)

sub("改指本仓 `f418950`，删 2 条（手改，见下）", "改指本仓 `f418950`，16 条引用全部保留，另改对 2 条原来就指错的行（手改，见下）")
sub("跟着链接会失真的几处措辞一起改准了：「分支」改「原分支」，「合并后位于该仓」改「位于 maxwell 仓」。",
    "跟着链接会失真的几处措辞一起改准了：「分支」改「原分支」，「合并后位于该仓」改「位于 maxwell 仓」，#1226 的链接文字补上「台账 I-246」，`SlotRing` 那行的「需要时从其重制前 git 历史取回」删去（本仓历史里没有它的实现）。")
a = s.index("- 单独一笔提交 `15a747b`")
b = s.index("## Evidence")
s = s[:a] + """- 单独两笔提交 `15a747b`、`3525015`，不认可时两笔一起拿掉。
- 只换了 `voice-cloning--architecture.html` 里 `archify-source-evidence-data` 这一段，段外逐字节与 main 相同；`.mmd` 和两张 PNG 没动。
- 这段 JSON 由 archify 自带的出处核对函数对 `f418950` 核过后生成（`verified` 是它写的），16 条再逐条打开对着标签读过。
- 12 条与旧仓原行逐字一致（`tts.py` 原 1398-1403 行在本仓是 1415-1420）。`tts_sample.py` 53 就是 `DEFAULT_OUT_DIR`（`REPO` 换成 `PROJECT`），`tts.py` 11-16 就是「幂等 + 版本库」。
- 另有 2 条原图就指错了行，顺手改对：「infer_lock 串行」476 改 499（476 是情感向量归一的注释），「sr=22050」115 改 117（115 是探测编码器的说明）。117 行的 `sr = 22050` 是探测用测试音的采样率，这个文件里没有给模型输出采样率赋值的行。

""" + s[b:]
sub("架构图的 14 条引用和 1 个仓库地址同样 200", "架构图的 16 条引用和 1 个仓库地址同样 200")
sub("8 个节点的证据条数与 JSON 一致（`sample`、`tts` 各 1 条），控制台没有消息。", "8 个节点各 2 条证据、共 16 条，控制台没有消息。")
s, n = re.subn(r"- `tests/` 全量：[^\n]*", "- `tests/` 全量：TEST_RESULT。", s)
assert n == 1
p.write_text(s, encoding="utf-8")
