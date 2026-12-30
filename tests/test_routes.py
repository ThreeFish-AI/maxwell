"""离线核对 SOUL.md 路由表：诊股、复盘、加仓三类请求走 contemplation 并点名 vibe-stock。"""
import pathlib
import re
import unittest

SOUL = pathlib.Path(__file__).resolve().parents[1] / "SOUL.md"


def parse_routes(text):
    """解析 SOUL.md 路由表中的 (触发词, 加载说明) 行。"""
    rows = []
    for line in text.splitlines():
        if not line.startswith("|") or line.startswith("|---") or "你说的事" in line:
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 2:
            rows.append((cells[0], cells[1]))
    return rows


class StockRoutingTest(unittest.TestCase):
    """盯住 SOUL.md 的诊股路由行，改坏触发词、技能名或点名都会红。"""

    def setUp(self):
        self.routes = parse_routes(SOUL.read_text(encoding="utf-8"))

    def assert_routed_to_stock(self, sample, keyword):
        matched = [
            load
            for trigger, load in self.routes
            if keyword in trigger
            and re.search(r"`contemplation`", load)
            and re.search(r"点名\s*`?vibe-stock`?", load)
        ]
        self.assertTrue(
            matched,
            f"请求「{sample}」没在 SOUL.md 路由表里命中带「{keyword}」、加载 contemplation 且点名 vibe-stock 的行",
        )

    def test_诊股请求走contemplation并点名vibe_stock(self):
        self.assert_routed_to_stock("帮我诊股 600519", "诊股")

    def test_复盘请求走contemplation并点名vibe_stock(self):
        self.assert_routed_to_stock("复盘上次的建议", "复盘")

    def test_加仓请求走contemplation并点名vibe_stock(self):
        self.assert_routed_to_stock("持仓该不该加仓", "加仓")


if __name__ == "__main__":
    unittest.main()
