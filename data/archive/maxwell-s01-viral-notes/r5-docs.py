"""件四第 6 步：集 README 和 series.md 的状态照实改。每处旧文必须恰好出现一次。"""
from pathlib import Path

WS = Path("/Users/cm.huang/orca/workspaces/maxwell/s01-viral/data/videos/source")
README, SERIES = WS / "episodes/claude-code-viral/s01-agent-loop/README.md", WS / "series.md"


def swap(path: Path, old: str, new: str) -> None:
    s = path.read_text(encoding="utf-8")
    assert s.count(old) == 1, f"{path.name}: 旧文出现 {s.count(old)} 次"
    path.write_text(s.replace(old, new), encoding="utf-8")
    print(f"{path.name}: 改了 1 处")


swap(
    README,
    "> 交付状态：**制作层完成，草渲待审**（2026-12-30）。取证、策划案、中英逐字稿、④⑤ 校验、配音、分镜、五幕场景和中英两版 1080p 草渲都已落盘，内容门和草渲体检零 FAIL。草渲是给主人审片的版本，还没终渲、没出字幕、没交付。标题和封面是从候选里自动选定的，待人工复核，候选表在[策划案](./script/planning.md)第 2 节。发布顺序登记在工作区根的 `series.json`，那是本机文件，不入库。",
    "> 交付状态：**成片已交付 v1**（2026-12-30）。取证、策划案、中英逐字稿、④⑤ 校验、配音、分镜、五幕场景、中英两版 1080p30 终渲成片和字幕都已落盘，内容门和成片体检零 FAIL。主人 2026-12-30 看过两版草渲说可以，点头记在 [approvals.json](./script/approvals.json) 和 `approvals.en.json`。成片实测中文 8064 帧 268.84 秒、英文 7624 帧 254.19 秒，2026-12-30 归档到 `~/Documents/video/claude-code-viral/`，文件名是「集标题 v1」，每版一部成片带 srt、vtt 两份字幕。集标题沿用策划案里暂定的 T1；封面没单独看过，候选表在[策划案](./script/planning.md)第 2 节。发布顺序登记在工作区根的 `series.json`，那是本机文件，不入库。",
)
swap(
    README,
    "| [script/approvals.json](./script/approvals.json) | 主人点头的记录，`approve script` 写入 |",
    "| [script/approvals.json](./script/approvals.json) | 主人点头的记录，`approve script`、`approve draft` 写入；英文版在 `approvals.en.json` |",
)
swap(
    README,
    "# ⑤ 终渲、字幕、交付（主人看过草渲之后才跑；三条连跑，前一条失败后面就不跑）\n"
    "uv run --no-project $T/scripts/pipeline.py --project $P render --final --lang zh &&\n",
    "# ⑤ 草渲点头，然后终渲、字幕、交付（点头写主人原话；后三条连跑，前一条失败后面就不跑。英文版把 --lang 换成 en，点头另记一次）\n"
    "uv run --no-project $T/scripts/pipeline.py --project $P approve draft --lang zh --said '<主人原话>' &&\n"
    "uv run --no-project $T/scripts/pipeline.py --project $P render --final --lang zh &&\n",
)
swap(
    SERIES,
    "**制作层完成，草渲待审**（2026-12-30：取证、策划案、中英逐字稿、④⑤ 校验、配音、分镜、场景完成，中英两版 1080p 草渲实测 4 分 29 秒和 4 分 14 秒；未终渲、未出字幕、未交付；标题与封面待人工复核）",
    "**成片已交付 v1**（2026-12-30：取证、策划案、中英逐字稿、④⑤ 校验、配音、分镜、场景完成；主人看过中英两版草渲说可以；终渲成片实测 4 分 29 秒和 4 分 14 秒，成片体检零 FAIL；中英字幕各 srt、vtt；成片和字幕归档 ~/Documents/video/claude-code-viral/；集标题沿用策划案暂定的 T1；封面没单独看过）",
)
