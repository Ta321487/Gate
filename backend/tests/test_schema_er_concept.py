"""毕设口径：概念实体 / M:N 中间表 / 实体属性图无外键。"""

from __future__ import annotations

import json
import re
import unittest

from app.bake.schema.er_model import (
    Table,
    Column,
    apply_er_display_mode,
    is_assoc_link,
    schema_model,
)
from app.bake.schema.er_svg import render_er_svg


_SHOP_SQL = """
CREATE TABLE `sys_user` (
  `id` INT PRIMARY KEY,
  `username` VARCHAR(64) NOT NULL
);
CREATE TABLE `product` (
  `id` INT PRIMARY KEY,
  `name` VARCHAR(128),
  `price` DECIMAL(10,2),
  `category_id` INT,
  FOREIGN KEY (`category_id`) REFERENCES `category`(`id`)
);
CREATE TABLE `category` (
  `id` INT PRIMARY KEY,
  `name` VARCHAR(64)
);
CREATE TABLE `cart` (
  `id` INT PRIMARY KEY,
  `username` VARCHAR(64) NOT NULL UNIQUE,
  `created_at` DATETIME,
  FOREIGN KEY (`username`) REFERENCES `sys_user`(`username`)
);
CREATE TABLE `cart_line` (
  `id` INT PRIMARY KEY,
  `cart_id` INT NOT NULL,
  `product_id` INT NOT NULL,
  `qty` INT,
  FOREIGN KEY (`cart_id`) REFERENCES `cart`(`id`),
  FOREIGN KEY (`product_id`) REFERENCES `product`(`id`)
);
CREATE TABLE `biz_order` (
  `id` INT PRIMARY KEY,
  `username` VARCHAR(64),
  `total_amount` DECIMAL(10,2),
  `status` VARCHAR(32),
  `created_at` DATETIME,
  FOREIGN KEY (`username`) REFERENCES `sys_user`(`username`)
);
CREATE TABLE `order_line` (
  `id` INT PRIMARY KEY,
  `order_id` INT NOT NULL,
  `product_id` INT NOT NULL,
  `qty` INT,
  `price` DECIMAL(10,2),
  FOREIGN KEY (`order_id`) REFERENCES `biz_order`(`id`),
  FOREIGN KEY (`product_id`) REFERENCES `product`(`id`)
);
CREATE TABLE `user_favorite` (
  `id` INT PRIMARY KEY,
  `username` VARCHAR(64) NOT NULL,
  `product_id` INT NOT NULL,
  FOREIGN KEY (`username`) REFERENCES `sys_user`(`username`),
  FOREIGN KEY (`product_id`) REFERENCES `product`(`id`)
);
CREATE TABLE `user_address` (
  `id` INT PRIMARY KEY,
  `username` VARCHAR(64),
  `detail` VARCHAR(255),
  FOREIGN KEY (`username`) REFERENCES `sys_user`(`username`)
);
"""

_RESERVATION_SQL = """
CREATE TABLE `sys_user` (
  `id` INT PRIMARY KEY,
  `username` VARCHAR(64)
);
CREATE TABLE `resource_slot` (
  `id` INT PRIMARY KEY,
  `slot_date` DATE,
  `start_time` VARCHAR(8)
);
CREATE TABLE `reservation` (
  `id` INT PRIMARY KEY,
  `username` VARCHAR(64),
  `slot_id` INT,
  `status` VARCHAR(32),
  `remark` VARCHAR(255),
  `created_at` DATETIME,
  FOREIGN KEY (`username`) REFERENCES `sys_user`(`username`),
  FOREIGN KEY (`slot_id`) REFERENCES `resource_slot`(`id`)
);
"""


class ErConceptTests(unittest.TestCase):
    def test_shop_cart_favorite_kept_as_entities(self) -> None:
        """购物车/收藏是论文实体框；夹具里无 title 的 order_line 仍可塌成 m:n。"""
        m = schema_model(_SHOP_SQL)
        links = set(m.get("link_tables") or [])
        self.assertNotIn("user_favorite", links)
        self.assertNotIn("cart_line", links)
        self.assertIn("order_line", links)
        conceptual = set(m.get("conceptual_entities") or [])
        self.assertIn("user_favorite", conceptual)
        self.assertIn("cart_line", conceptual)
        self.assertNotIn("order_line", conceptual)
        self.assertIn("biz_order", conceptual)
        self.assertIn("product", conceptual)
        self.assertIn("cart", conceptual)

        rels = m.get("relations") or []
        for r in rels:
            self.assertNotIn(r["left"], links)
            self.assertNotIn(r["right"], links)

        nm = [
            r
            for r in rels
            if str(r.get("card_left")) == "n" and str(r.get("card_right")) == "m"
        ]
        vias = {r.get("via") for r in nm}
        self.assertNotIn("user_favorite", vias)
        self.assertNotIn("cart_line", vias)
        self.assertIn("order_line", vias)

        svg = render_er_svg(m, mode="total")
        self.assertIn('data-id="entity:user_favorite"', svg)
        self.assertIn('data-id="entity:cart_line"', svg)
        self.assertNotIn('data-id="entity:order_line"', svg)
        self.assertIn('data-kind="rel"', svg)
        self.assertIn("data-left=", svg)
        self.assertIn("data-right=", svg)

    def test_cart_favorite_not_assoc_link(self) -> None:
        cart = Table(
            name="cart_line",
            columns=[
                Column("id", "INT", pk=True),
                Column("username", "VARCHAR(64)", fk=True, fk_table="sys_user"),
                Column("item_id", "INT", fk=True, fk_table="product"),
                Column("qty", "INT"),
            ],
        )
        fav = Table(
            name="user_favorite",
            columns=[
                Column("id", "INT", pk=True),
                Column("username", "VARCHAR(64)", fk=True, fk_table="sys_user"),
                Column("item_id", "INT", fk=True, fk_table="product"),
                Column("created_at", "DATETIME"),
            ],
        )
        others = [
            Table(name="sys_user", columns=[Column("id", "INT", pk=True)]),
            Table(name="product", columns=[Column("id", "INT", pk=True)]),
            cart,
            fav,
        ]
        self.assertFalse(is_assoc_link(cart, others))
        self.assertFalse(is_assoc_link(fav, others))

    def test_sample_hides_ai_aux_keeps_knowledge(self) -> None:
        sql = """
CREATE TABLE `sys_user` (`id` INT PRIMARY KEY, `username` VARCHAR(64));
CREATE TABLE `sys_ai_knowledge` (
  `id` INT PRIMARY KEY, `title` VARCHAR(128), `content` VARCHAR(2000)
);
CREATE TABLE `sys_ai_message` (
  `id` INT PRIMARY KEY, `username` VARCHAR(64), `role` VARCHAR(16), `content` VARCHAR(4000),
  FOREIGN KEY (`username`) REFERENCES `sys_user`(`username`)
);
CREATE TABLE `sys_ai_feedback` (
  `id` INT PRIMARY KEY, `username` VARCHAR(64), `satisfied` TINYINT,
  FOREIGN KEY (`username`) REFERENCES `sys_user`(`username`)
);
"""
        m = schema_model(sql)
        sample = apply_er_display_mode(m, "sample")
        conceptual = set(sample.get("conceptual_entities") or [])
        self.assertIn("sys_ai_knowledge", conceptual)
        self.assertNotIn("sys_ai_message", conceptual)
        self.assertNotIn("sys_ai_feedback", conceptual)
        omitted = set(sample.get("tables_omitted_sample") or [])
        self.assertIn("sys_ai_message", omitted)
        self.assertIn("sys_ai_feedback", omitted)

    def test_cart_user_unique_is_one_to_one(self) -> None:
        m = schema_model(_SHOP_SQL)
        cart_rels = [
            r
            for r in (m.get("relations") or [])
            if r.get("right") == "cart" or (r.get("left") == "cart" and r.get("via") == "username")
        ]
        # 用户 → 购物车：UNIQUE username → 1:1
        found = False
        for r in m.get("relations") or []:
            if r.get("right") == "cart" and r.get("via") == "username":
                self.assertEqual(r.get("card_left"), "1")
                self.assertEqual(r.get("card_right"), "1")
                found = True
        self.assertTrue(found, "expected 1:1 user-cart relation")

    def test_order_part_attrs_exclude_fk(self) -> None:
        m = schema_model(_SHOP_SQL)
        by = {t["name"]: t for t in m["tables"]}
        order = by["biz_order"]
        own = order.get("own_columns") or [
            c for c in order["columns"] if not c.get("fk")
        ]
        fk_names = {c["name"] for c in order["columns"] if c.get("fk")}
        self.assertIn("username", fk_names)
        self.assertTrue(all(not c.get("fk") for c in own))

        svg = render_er_svg(m, mode="part", entity="biz_order")
        # 属性椭圆数 = 非 FK 列
        ellipses = len(re.findall(r'data-kind="attr"', svg))
        self.assertEqual(ellipses, len(own))
        self.assertNotIn("polyline", svg)  # 无 FK 波浪线
        for c in order["columns"]:
            if c.get("fk"):
                self.assertNotIn(f'attr:biz_order.{c["name"]}', svg)

    def test_reservation_with_business_cols_not_link(self) -> None:
        m = schema_model(_RESERVATION_SQL)
        self.assertNotIn("reservation", set(m.get("link_tables") or []))
        self.assertIn("reservation", set(m.get("conceptual_entities") or []))
        # 仍是 1:n 到两边，不是 N:M 塌缩
        nm = [
            r
            for r in (m.get("relations") or [])
            if r.get("card_left") == "n" and r.get("card_right") == "m"
        ]
        self.assertEqual(nm, [])
        t = Table(
            name="reservation",
            columns=[
                Column("id", "INT", pk=True),
                Column("username", "VARCHAR(64)", fk=True, fk_table="sys_user"),
                Column("slot_id", "INT", fk=True, fk_table="resource_slot"),
                Column("status", "VARCHAR(32)"),
                Column("remark", "VARCHAR(255)"),
            ],
        )
        others = [
            Table(name="sys_user", columns=[Column("id", "INT", pk=True)]),
            Table(name="resource_slot", columns=[Column("id", "INT", pk=True)]),
            t,
        ]
        self.assertFalse(is_assoc_link(t, others))

    def test_composite_unique_fk_stays_one_to_n(self) -> None:
        sql = """
CREATE TABLE expense_apply (
  id BIGINT PRIMARY KEY AUTO_INCREMENT
);
CREATE TABLE ticket_expense_line (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  ticket_id BIGINT NOT NULL,
  line_no INT NOT NULL,
  category VARCHAR(32) NOT NULL,
  amount DECIMAL(12,2) NOT NULL,
  UNIQUE KEY uk_ticket_expense_line (ticket_id, line_no),
  CONSTRAINT fk_ticket_expense_line_ticket FOREIGN KEY (ticket_id) REFERENCES expense_apply (id)
);
"""
        m = schema_model(sql)
        names = {t["name"] for t in m["tables"]}
        self.assertIn("ticket_expense_line", names)
        self.assertNotIn("ticket_expense_line", set(m.get("link_tables") or []))
        found = False
        for r in m.get("relations") or []:
            if r.get("right") == "ticket_expense_line" and r.get("via") == "ticket_id":
                self.assertEqual(r.get("left"), "expense_apply")
                self.assertEqual(r.get("card_left"), "1")
                self.assertEqual(r.get("card_right"), "n")
                found = True
        self.assertTrue(found, "申请单应对明细 1:n，不能把联合 UNIQUE 画成 1:1")
        labels = {t["name"]: t["label"] for t in m["tables"]}
        self.assertEqual(labels.get("ticket_expense_line"), "报销明细")
        rel_lab = next(
            r.get("label")
            for r in (m.get("relations") or [])
            if r.get("right") == "ticket_expense_line" and r.get("via") == "ticket_id"
        )
        self.assertEqual(rel_lab, "明细")
        self.assertNotEqual(rel_lab, "进度")
        svg = render_er_svg(m, mode="total")
        self.assertIn('data-id="entity:ticket_expense_line"', svg)

    def test_sample_display_hides_shells_and_collapses_roles(self) -> None:
        """论文概念：壳表不进图；角色拆分收回 sys_user，保证各开题概念图可交。"""
        m = schema_model(_SHOP_SQL)
        m["tables"] = list(m["tables"]) + [
            {
                "name": "sys_auth_session",
                "label": "认证会话",
                "assoc_link": False,
                "columns": [{"name": "id", "pk": True}],
            },
            {
                "name": "sys_user:user",
                "label": "买家",
                "role_of": "sys_user",
                "role_id": "user",
                "columns": [],
            },
            {
                "name": "sys_user:admin",
                "label": "管理员",
                "role_of": "sys_user",
                "role_id": "admin",
                "columns": [],
            },
        ]
        m["relations"] = list(m.get("relations") or []) + [
            {
                "name": "r_sess",
                "left": "sys_user:user",
                "right": "sys_auth_session",
                "via": "username",
                "card_left": "1",
                "card_right": "n",
                "label": "登录",
            },
            {
                "name": "r_hier",
                "left": "sys_user:admin",
                "right": "sys_user:user",
                "via": "appoint",
                "card_left": "1",
                "card_right": "n",
                "label": "管辖",
            },
            {
                "name": "r_order_role",
                "left": "sys_user:user",
                "right": "biz_order",
                "via": "username",
                "card_left": "1",
                "card_right": "n",
                "label": "下单",
            },
        ]
        sample = apply_er_display_mode(m, "sample")
        names = {t["name"] for t in sample["tables"] if isinstance(t, dict)}
        self.assertNotIn("sys_auth_session", names)
        self.assertNotIn("sys_user:user", names)
        self.assertNotIn("sys_user:admin", names)
        self.assertIn("sys_user", names)
        self.assertIn("biz_order", names)
        for r in sample.get("relations") or []:
            self.assertFalse(str(r.get("left") or "").startswith("sys_user:"))
            self.assertFalse(str(r.get("right") or "").startswith("sys_user:"))
            self.assertNotEqual(r.get("left"), r.get("right"))
        self.assertTrue(
            any(
                r.get("left") == "sys_user" and r.get("right") == "biz_order"
                for r in (sample.get("relations") or [])
            )
        )
        self.assertNotIn("sys_auth_session", set(sample.get("conceptual_entities") or []))
        full = apply_er_display_mode(m, "full")
        full_names = {t["name"] for t in full["tables"] if isinstance(t, dict)}
        self.assertIn("sys_user:user", full_names)
        self.assertIn("sys_auth_session", full_names)

    def test_sample_omit_address_when_menu_absent(self) -> None:
        """用户端未挂 addresses → 概念图藏 user_address（跟能力名解耦）。"""
        from app.bake.schema.er_labels import _labels_from_domain_schema
        from app.bake.schema.er_model import sample_omit_tables_from_schema

        bare = set(
            sample_omit_tables_from_schema(
                {"menus": {"user": [{"key": "my_orders", "label": "订单"}]}}
            )
        )
        self.assertIn("user_address", bare)
        self.assertIn("sys_message", bare)
        self.assertIn("user_ledger", bare)
        self.assertIn("cinema_snack", bare)
        kept = set(
            sample_omit_tables_from_schema(
                {
                    "menus": {
                        "user": [
                            {"key": "addresses", "label": "收货地址"},
                            {"key": "messages", "label": "消息"},
                            {"key": "balance_mine", "label": "余额"},
                            {"key": "cinema_snack", "label": "卖品"},
                        ]
                    }
                }
            )
        )
        self.assertEqual(kept, set())
        m = {
            "tables": [
                {"name": "sys_user", "label": "用户"},
                {"name": "user_address", "label": "收货地址"},
                {"name": "biz_order", "label": "订单"},
            ],
            "relations": [],
            "sample_omit_tables": ["user_address"],
        }
        sample = apply_er_display_mode(m, "sample")
        names = {t["name"] for t in sample["tables"] if isinstance(t, dict)}
        self.assertNotIn("user_address", names)
        self.assertIn("user_address", set(sample.get("tables_omitted_sample") or []))
        full = apply_er_display_mode(m, "full")
        self.assertIn(
            "user_address",
            {t["name"] for t in full["tables"] if isinstance(t, dict)},
        )

    def test_sample_omit_user_shell_cols(self) -> None:
        """样例 E-R 用户属性图不画总管/可改资料/启用等壳列；full 仍全列。"""
        from app.bake.schema.er_model import sample_omit_columns_from_schema

        omit = sample_omit_columns_from_schema({"domain": "DOM-CINEMA"})
        for col in ("super_admin", "profile_editable", "enabled", "admin_tags"):
            self.assertIn(col, omit.get("sys_user") or [])
        m = {
            "tables": [
                {
                    "name": "sys_user",
                    "label": "用户",
                    "columns": [
                        {"name": "id", "label": "编号"},
                        {"name": "username", "label": "用户名"},
                        {"name": "super_admin", "label": "总管"},
                        {"name": "profile_editable", "label": "可改资料"},
                        {"name": "enabled", "label": "启用"},
                        {"name": "nickname", "label": "昵称"},
                    ],
                    "own_columns": [
                        {"name": "id", "label": "编号"},
                        {"name": "username", "label": "用户名"},
                        {"name": "super_admin", "label": "总管"},
                        {"name": "profile_editable", "label": "可改资料"},
                        {"name": "enabled", "label": "启用"},
                        {"name": "nickname", "label": "昵称"},
                    ],
                }
            ],
            "relations": [],
            "sample_omit_columns": omit,
        }
        sample = apply_er_display_mode(m, "sample")
        user = next(t for t in sample["tables"] if t["name"] == "sys_user")
        names = {c["name"] for c in user["own_columns"]}
        self.assertIn("username", names)
        self.assertIn("nickname", names)
        self.assertNotIn("super_admin", names)
        self.assertNotIn("profile_editable", names)
        self.assertNotIn("enabled", names)
        full = apply_er_display_mode(m, "full")
        full_user = next(t for t in full["tables"] if t["name"] == "sys_user")
        self.assertIn(
            "super_admin", {c["name"] for c in full_user["columns"]}
        )

    def test_sample_omit_order_logistics_cols_for_cinema(self) -> None:
        """影院/演艺无物流：样例 E-R 藏收货·物流·退款物流列；full 仍全列。"""
        from app.bake.schema.er_model import sample_omit_columns_from_schema

        omit = sample_omit_columns_from_schema(
            {
                "domain": "DOM-CINEMA",
                "entities": {"order": {"fulfillMode": "cinema"}},
                "labels": {"orderFulfillHint": "柜台取票，无物流发货。"},
            }
        )
        self.assertIn("tracking_no", omit.get("biz_order") or [])
        self.assertIn("refund_tracking_no", omit.get("biz_order") or [])
        self.assertIn("receiver_name", omit.get("biz_order") or [])
        shop = sample_omit_columns_from_schema(
            {"domain": "DOM-SHOP", "entities": {"order": {"fulfillMode": "ship"}}}
        )
        self.assertIn("sys_user", shop)
        self.assertNotIn("biz_order", shop)
        m = {
            "tables": [
                {
                    "name": "biz_order",
                    "label": "订单",
                    "columns": [
                        {"name": "id", "label": "编号"},
                        {"name": "pickup_code", "label": "取票码"},
                        {"name": "receiver_name", "label": "收货人"},
                        {"name": "tracking_no", "label": "物流单号"},
                        {"name": "refund_tracking_no", "label": "退款物流单号"},
                        {"name": "refund_type", "label": "退款类型"},
                    ],
                    "own_columns": [
                        {"name": "id", "label": "编号"},
                        {"name": "pickup_code", "label": "取票码"},
                        {"name": "receiver_name", "label": "收货人"},
                        {"name": "tracking_no", "label": "物流单号"},
                        {"name": "refund_tracking_no", "label": "退款物流单号"},
                        {"name": "refund_type", "label": "退款类型"},
                    ],
                }
            ],
            "relations": [],
            "sample_omit_columns": omit,
        }
        sample = apply_er_display_mode(m, "sample")
        order = next(t for t in sample["tables"] if t["name"] == "biz_order")
        names = {c["name"] for c in order["columns"]}
        self.assertIn("pickup_code", names)
        self.assertNotIn("receiver_name", names)
        self.assertNotIn("tracking_no", names)
        self.assertNotIn("refund_tracking_no", names)
        self.assertNotIn("refund_type", names)
        full = apply_er_display_mode(m, "full")
        full_order = next(t for t in full["tables"] if t["name"] == "biz_order")
        self.assertIn(
            "tracking_no", {c["name"] for c in full_order["columns"]}
        )

    def test_er_col_labels_follow_seat_nouns(self) -> None:
        """出图列中文跟 schema.labels 的 seat* 名词；学生包不见皮参数。"""
        import tempfile
        from pathlib import Path

        from app.bake.schema.er_labels import _labels_from_domain_schema
        from app.services import zh_lexicon as zl

        zl.invalidate_cache()
        zl.bootstrap_from_seed()
        raw = {
            "domain": "DOM-CINEMA",
            "cinemaSkin": "performance",
            "labels": {
                "cinemaSkin": "performance",
                "seatHallNoun": "场馆",
                "seatOrgNoun": "主办方",
                "pickupCodeLabel": "取票码",
            },
            "entities": {},
            "menus": {},
        }
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "domain.schema.json"
            p.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")
            _t, cols, _bt, _r, _fk = _labels_from_domain_schema(p)
        self.assertEqual(cols.get("hall_note"), "场馆名称")
        self.assertEqual(cols.get("owner_username"), "主办方账号")
        self.assertEqual(cols.get("pickup_code"), "取票码")
        self.assertNotEqual(cols.get("pickup_code"), "取件码/柜号")
        raw2 = {
            "domain": "DOM-CINEMA",
            "cinemaSkin": "cinema",
            "labels": {
                "cinemaSkin": "cinema",
                "seatHallNoun": "影厅",
                "seatOrgNoun": "影城",
                "pickupCodeLabel": "取票码",
            },
            "entities": {},
            "menus": {},
        }
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "domain.schema.json"
            p.write_text(json.dumps(raw2, ensure_ascii=False), encoding="utf-8")
            _t, cols2, _bt, _r, _fk = _labels_from_domain_schema(p)
        self.assertEqual(cols2.get("hall_note"), "影厅名称")
        self.assertEqual(cols2.get("pickup_code"), "取票码")


if __name__ == "__main__":
    unittest.main()
