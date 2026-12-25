"""论文库表逻辑/物理导出：同源、不编造、对齐样例行文。"""

from __future__ import annotations

import unittest

from app.bake.schema.er_model import schema_model
from app.bake.schema.schema_thesis_export import (
    assert_export_homology,
    physical_tables,
    render_conceptual_design,
    render_logical_design,
    render_physical_design,
    render_thesis_db_export,
    schema_table_summary,
)

_SQL = """
CREATE TABLE `sys_user` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `username` VARCHAR(64) NOT NULL,
  PRIMARY KEY (`id`)
);
CREATE TABLE `category` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `name` VARCHAR(64),
  PRIMARY KEY (`id`)
);
CREATE TABLE `product` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `title` VARCHAR(128),
  `category_id` INT,
  PRIMARY KEY (`id`),
  FOREIGN KEY (`category_id`) REFERENCES `category`(`id`)
);
CREATE TABLE `sys_auth_session` (
  `id` INT PRIMARY KEY,
  `username` VARCHAR(64)
);
CREATE TABLE `sys_login_log` (
  `id` INT PRIMARY KEY,
  `username` VARCHAR(64)
);
"""


class SchemaThesisExportTests(unittest.TestCase):
    def test_physical_lists_sql_tables_only_and_marks_shells(self) -> None:
        m = schema_model(_SQL)
        m["tables"] = list(m["tables"]) + [
            {
                "name": "sys_user:user",
                "label": "买家",
                "role_of": "sys_user",
                "columns": [{"name": "id", "pk": True}],
            }
        ]
        export = render_thesis_db_export(m, db_name="demo_db")
        assert_export_homology(export, sql=_SQL)
        names = set(export["table_names"])
        self.assertEqual(
            names,
            {"sys_user", "category", "product", "sys_auth_session", "sys_login_log"},
        )
        self.assertNotIn("sys_user:user", names)
        phys = export["physical"]
        self.assertIn("共设计5张数据表", phys)
        self.assertIn("辅助表", phys)
        self.assertIn("sys_auth_session", phys)
        self.assertIn("category_id", phys)
        self.assertNotIn("sys_user:user", phys)
        self.assertNotIn("fake_col", phys)
        # 导出八列：…自增/主键/允许空；题注无括号
        self.assertIn("序号\t字段\t说明\t数据类型\t长度\t自增\t主键\t允许空", phys)
        self.assertIn("表4.1", phys)
        self.assertIn("主键", phys)
        self.assertIn("具体内容如表", phys)
        self.assertRegex(phys, r"表4\.\d+ \S+表\w+")
        self.assertNotIn("（category）", phys)
        html = export["physical_html"]
        self.assertIn("<table", html)
        self.assertIn('border="1"', html)  # 样例全框线
        self.assertIn("0.5pt solid #000", html)
        self.assertIn("字段", html)
        self.assertIn("主键", html)
        self.assertNotIn("主外键", html)
        plain_html = html.replace("\u2060", "")
        self.assertIn("category_id", plain_html)
        self.assertIn("\u2060", html)
        self.assertIn("background:#fff", html)
        self.assertIn("color:#000", html)
        self.assertIn("<body", html)
        self.assertIn("table-layout:fixed", html)
        self.assertIn("<colgroup>", html)
        self.assertIn("white-space:nowrap", html)
        self.assertIn('nowrap="nowrap"', html)
        self.assertIn("19.50%", html)  # 字段列样例 pct
        self.assertIn("表4.1", html)
        self.assertIn("category", plain_html)
        self.assertNotIn("（category）", plain_html)

        from app.bake.schema.schema_thesis_export import render_physical_design_docx

        docx = render_physical_design_docx(m, db_name="demo_db")
        self.assertGreater(len(docx), 2000)
        self.assertEqual(docx[:2], b"PK")

    def test_conceptual_lists_entities_and_real_cardinality(self) -> None:
        m = schema_model(_SQL)
        text = render_conceptual_design(m)
        self.assertIn("4.6.1", text)
        self.assertIn("分类实体的属性包括：", text)
        self.assertIn("商品实体的属性包括：", text)
        self.assertIn("用户实体的属性包括：", text)
        self.assertNotIn("sys_auth_session", text)
        self.assertNotIn("sys_login_log", text)
        # 外键不写进实体属性，改在联系里
        product_line = next(ln for ln in text.splitlines() if ln.startswith("（") and "商品实体" in ln)
        self.assertNotIn("category_id", product_line)
        self.assertIn("一个分类对应多个商品（1:n）", text)
        self.assertIn("通过分类", text)
        self.assertNotIn("联系名称为", text)
        export = render_thesis_db_export(m, db_name="demo_db")
        combined = export["combined"]
        self.assertLess(combined.find("4.6.1"), combined.find("4.6.2"))
        self.assertLess(combined.find("4.6.2"), combined.find("4.6.3"))
        self.assertIn("## 4.6.1", export["combined_md"])
        self.assertIn("4.6.1", export["conceptual_html"])

    def test_conceptual_many_to_many_uses_link_table(self) -> None:
        sql = """
CREATE TABLE `sys_user` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `username` VARCHAR(64) NOT NULL,
  PRIMARY KEY (`id`)
);
CREATE TABLE `product` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `title` VARCHAR(128),
  PRIMARY KEY (`id`)
);
CREATE TABLE `user_favorite` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT,
  `product_id` INT,
  PRIMARY KEY (`id`),
  FOREIGN KEY (`user_id`) REFERENCES `sys_user`(`id`),
  FOREIGN KEY (`product_id`) REFERENCES `product`(`id`)
);
"""
        text = render_conceptual_design(schema_model(sql))
        self.assertNotIn("收藏实体的属性包括", text)
        self.assertIn("为多对多（n:m）", text)
        self.assertTrue("用户与商品" in text or "商品与用户" in text)
        self.assertIn("经", text)

    def test_order_review_entity_not_left_in_english(self) -> None:
        sql = """
CREATE TABLE `order_review` (
  `id` INT PRIMARY KEY,
  `score` INT
);
"""
        text = render_conceptual_design(schema_model(sql))
        self.assertIn("订单评价实体的属性包括：", text)
        self.assertNotIn("order_review实体", text)

    def test_submit_prefix_not_used_as_relation_name(self) -> None:
        sql = """
CREATE TABLE `sys_user` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `username` VARCHAR(64) NOT NULL,
  PRIMARY KEY (`id`)
);
CREATE TABLE `cart_line` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `username` VARCHAR(64),
  `qty` INT,
  PRIMARY KEY (`id`),
  FOREIGN KEY (`username`) REFERENCES `sys_user`(`username`)
);
"""
        text = render_conceptual_design(schema_model(sql))
        self.assertIn("一个用户对应多个购物车（1:n）", text)
        self.assertIn("通过用户名相连", text)
        self.assertNotIn("提交购物车", text)

    def test_logical_uses_real_fk_and_hides_shells(self) -> None:
        m = schema_model(_SQL)
        logical = render_logical_design(m)
        self.assertIn("4.6.2", logical)
        self.assertIn("带有波浪线为外键", logical)
        self.assertIn("商品表(", logical)
        self.assertIn("分类表(", logical)
        self.assertNotIn("sys_auth_session", logical)
        self.assertNotIn("sys_login_log", logical)
        # 不再用「一、实体 / 二、联系」旧写法
        self.assertNotIn("一、实体与属性", logical)
        self.assertNotIn("二、实体联系", logical)
        self.assertNotIn("外键→", logical)

    def test_dm_from_to_username_not_same_zh(self) -> None:
        """私信两端列不得都叫「用户账号」，否则逻辑设计会诡异撞名。"""
        sql = """
CREATE TABLE `sys_user` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `username` VARCHAR(64) NOT NULL,
  PRIMARY KEY (`id`)
);
CREATE TABLE `sys_dm_message` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `from_username` VARCHAR(64) NOT NULL,
  `to_username` VARCHAR(64) NOT NULL,
  `body` VARCHAR(512),
  PRIMARY KEY (`id`),
  FOREIGN KEY (`from_username`) REFERENCES `sys_user`(`username`),
  FOREIGN KEY (`to_username`) REFERENCES `sys_user`(`username`)
);
"""
        m = schema_model(sql)
        logical = render_logical_design(m)
        self.assertIn("私信表(", logical)
        self.assertNotIn("用户账号、用户账号", logical)
        self.assertIn("发送方账号", logical)
        self.assertIn("接收方账号", logical)

    def test_cinema_concept_hides_order_logistics_cols(self) -> None:
        """演艺订单 SQL 本身无物流列时，概念/逻辑/物理都不得再写出收货物流。"""
        sql = """
CREATE TABLE `biz_order` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `status` VARCHAR(32),
  `pickup_code` VARCHAR(32),
  `refund_status` VARCHAR(16),
  PRIMARY KEY (`id`)
);
"""
        m = schema_model(sql)
        concept = render_conceptual_design(m)
        order_line = next(
            ln for ln in concept.splitlines() if "订单实体的属性包括" in ln
        )
        self.assertNotIn("收货人", order_line)
        self.assertNotIn("物流单号", order_line)
        self.assertNotIn("退款类型", order_line)
        self.assertNotIn("退款物流单号", order_line)
        logical = render_logical_design(m)
        self.assertNotIn("收货人", logical)
        self.assertNotIn("物流单号", logical)
        phys = render_physical_design(m, db_name="demo")
        self.assertNotIn("tracking_no", phys)
        self.assertNotIn("receiver_name", phys)

    def test_thesis_urgent_zh_no_english_shell_keys(self) -> None:
        """急贴论文：常见壳列/弱后缀不得露英文键或糊成「链接」。"""
        from app.bake.schema.er_zh import _COMMON_COL_ZH

        self.assertEqual(_COMMON_COL_ZH.get("cover_url"), "封面图")
        self.assertEqual(_COMMON_COL_ZH.get("failed_login_count"), "失败登录次数")
        self.assertEqual(_COMMON_COL_ZH.get("partial_ship"), "部分发货")
        self.assertEqual(_COMMON_COL_ZH.get("owner_username"), "店主账号")
        self.assertEqual(_COMMON_COL_ZH.get("replied_at"), "回复时间")
        sql = """
CREATE TABLE `product` (
  `id` INT PRIMARY KEY,
  `cover_url` VARCHAR(255),
  `owner_username` VARCHAR(64),
  `partial_ship` TINYINT
);
CREATE TABLE `sys_user` (
  `id` INT PRIMARY KEY,
  `failed_login_count` INT,
  `lock_until` DATETIME,
  `must_change_password` TINYINT,
  `real_name_acked` TINYINT
);
"""
        logical = render_logical_design(schema_model(sql))
        self.assertIn("封面图", logical)
        self.assertIn("店主账号", logical)
        self.assertIn("失败登录次数", logical)
        self.assertNotIn("failed_login_count", logical)
        self.assertNotIn("cover_url", logical)

    def test_common_zh_overrides_stale_sql_comment(self) -> None:
        """COMMON 精确键优先于过时 COMMENT（急贴论文不被旧注释锁死）。"""
        sql = """
CREATE TABLE `sys_user` (
  `id` INT PRIMARY KEY,
  `email_activated` TINYINT COMMENT '验证邮箱',
  `activation_code` VARCHAR(16) COMMENT '验证编码',
  `admin_tags` VARCHAR(255) COMMENT '管理员编号'
);
"""
        logical = render_logical_design(schema_model(sql))
        self.assertIn("邮箱已激活", logical)
        self.assertIn("激活码", logical)
        self.assertIn("管理标签", logical)
        self.assertNotIn("验证邮箱", logical)
        self.assertNotIn("管理员编号", logical)

    def test_physical_tables_skips_role_entities(self) -> None:
        m = {
            "tables": [
                {"name": "orders", "label": "订单", "columns": [{"name": "id", "pk": True}]},
                {
                    "name": "sys_user:admin",
                    "role_of": "sys_user",
                    "columns": [{"name": "id"}],
                },
            ]
        }
        names = [t["name"] for t in physical_tables(m)]
        self.assertEqual(names, ["orders"])

    def test_table_summary_splits_physical_and_comfort(self) -> None:
        m = schema_model(_SQL)
        s = schema_table_summary(m)
        self.assertEqual(s["physical"], 5)
        self.assertEqual(s["shell"], 2)
        self.assertEqual(s["business"], 3)
        self.assertNotEqual(s["comfort_n"], s["physical"])
        self.assertEqual(s["comfort_n"], s["conceptual"] or s["business"])
        self.assertFalse(s["comfort_ok"])

    def test_homology_rejects_invented_table(self) -> None:
        with self.assertRaises(AssertionError):
            assert_export_homology(
                {"table_names": ["no_such_table"]},
                sql=_SQL,
            )

    def test_agri_mall_pack_sql_homology(self) -> None:
        from pathlib import Path

        from app.bake.schema.er_model import schema_model as build

        pack = Path(r"D:\2027届大连科技学院毕设\李锐莹\agri-mall-app\sql\schema.sql")
        if not pack.is_file():
            self.skipTest("agri-mall-app schema.sql not on disk")
        sql = pack.read_text(encoding="utf-8", errors="ignore")
        m = build(sql)
        export = render_thesis_db_export(m, db_name="agri_produce_mall")
        assert_export_homology(export, sql=sql)
        self.assertGreaterEqual(export["table_count"], 14)
        self.assertIn("sys_auth_session", export["table_names"])
        self.assertIn("product", export["table_names"])
        self.assertNotIn("sys_auth_session", export["logical"])
        self.assertIn("序号\t字段\t说明\t数据类型\t长度\t自增\t主键\t允许空", export["physical"])
        self.assertIn("商品表(", export["logical"])
        self.assertNotIn("\u0332", export["logical"])
        self.assertNotIn("\u0330", export["logical"])
        self.assertIn("| 主键 |", export["combined_md"])
        self.assertIn("## 4.6.3", export["combined_md"])
        # MD/HTML 带主键下划线、外键波浪线标记（非组合字符）
        self.assertIn('class="thesis-fk"', export["logical_md"])
        self.assertIn("<u class=\"thesis-pk\">", export["logical_md"])
        self.assertIn("text-decoration:underline wavy", export["logical_html"])
        self.assertIn("text-decoration:underline;", export["logical_html"])


if __name__ == "__main__":
    unittest.main()
