"""论文材料表 HTML：三线表口径。"""

from __future__ import annotations

import unittest

from app.bake.schema.thesis_table_html import (
    THICK,
    kv_rows_to_html_table,
    rows_to_html_table,
)


class ThesisTableHtmlTests(unittest.TestCase):
    def test_grid_three_lines_no_vertical_no_border1(self) -> None:
        html = rows_to_html_table(
            [
                ["功能编号", "功能名称"],
                ["1", "字典表同步接口"],
                ["2", "号段查询接口"],
            ]
        )
        self.assertIn('border="0"', html)
        self.assertNotIn('border="1"', html)
        self.assertIn(THICK, html)
        self.assertNotIn("0.5pt solid", html)
        self.assertIn("border-left:none", html)
        self.assertIn("page-break-inside:avoid", html)
        self.assertIn("功能编号", html)
        self.assertIn("号段查询接口", html)
        # 表头底 + 末行底
        self.assertGreaterEqual(html.count(f"border-bottom:{THICK}"), 2)
        self.assertIn('class="thesis-three-line"', html)

    def test_phys_sample_grid_pct_nowrap(self) -> None:
        from app.bake.schema.thesis_phys_table import render_phys_html_table

        html = render_phys_html_table(
            [
                ["序号", "字段", "说明", "数据类型", "长度", "自增", "主外键", "允许空"],
                ["1", "lead_text", "导语", "varchar", "255", "×", "×", "×"],
                ["2", "id", "编号", "int", "11", "√", "主键", "×"],
            ]
        )
        self.assertIn('border="1"', html)
        self.assertIn("table-layout:fixed", html)
        self.assertIn("<colgroup>", html)
        self.assertIn("19.50%", html)
        self.assertIn("white-space:nowrap", html)
        self.assertIn("text-align:center", html)
        self.assertIn('nowrap="nowrap"', html)
        plain = html.replace("\u2060", "")
        self.assertIn("lead_text", plain)
        self.assertIn("\u2060", html)
        self.assertNotIn(">lead_te<", html)

    def test_kv_first_row_is_second_thick_line(self) -> None:
        html = kv_rows_to_html_table(
            [
                ("用例名称", "登录"),
                ("执行者", "用户"),
                ("简要说明", "进入系统"),
            ]
        )
        self.assertIn('border="0"', html)
        self.assertIn("用例名称", html)
        self.assertIn("登录", html)
        self.assertIn(f"border-top:{THICK}", html)
        self.assertIn(f"border-bottom:{THICK}", html)
        self.assertNotIn("0.5pt solid", html)
        # 首行（栏头）有粗底线 = 第二条线
        head = html.split("</tr>", 1)[0]
        self.assertIn(f"border-bottom:{THICK}", head)
        self.assertIn("border-left:none", html)


if __name__ == "__main__":
    unittest.main()
