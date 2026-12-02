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
