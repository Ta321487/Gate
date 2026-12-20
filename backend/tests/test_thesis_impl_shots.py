"""系统实现图位与落盘齐度（不依赖本机预览）。"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.bake.menu_routes import menu_path_for_key
from app.bake.schema.module_figure_tree import (
    chapter5_plain_for_sections,
    impl_figures_for_sections,
    impl_figures_from_figure_modules,
)
from app.services.thesis_impl_shots.capture import _biz_message, _looks_hashed_password
from app.services.thesis_impl_shots.store import merge_status, save_manifest, shot_file_name


class ImplFiguresTests(unittest.TestCase):
    def test_menu_path_for_key(self) -> None:
        self.assertEqual(menu_path_for_key("user", "cart"), "/cart")
        self.assertEqual(menu_path_for_key("admin", "orders"), "/admin/orders")
        self.assertEqual(menu_path_for_key("user", ""), "")

    def test_figure_numbers_match_chapter5(self) -> None:
        sections = [
            {
                "label": "用户",
                "modules": [
                    {"label": "购物车", "side": "user", "menu_key": "cart"},
                    {"label": "我的订单", "side": "user", "menu_key": "my_orders"},
                ],
            },
            {
                "label": "管理员",
                "modules": [
                    {"label": "订单管理", "side": "admin", "menu_key": "orders"},
                ],
            },
        ]
        figs = impl_figures_for_sections(sections)
        self.assertEqual([f["figure_id"] for f in figs], ["5.1", "5.2", "5.3"])
        self.assertEqual(figs[0]["path"], "/cart")
        self.assertEqual(figs[1]["path"], "/orders")
        self.assertEqual(figs[2]["path"], "/admin/orders")
        plain = chapter5_plain_for_sections(sections, noun="网站")
        self.assertIn("购物车页面如图5.1所示", plain)
        self.assertIn("我的订单页面如图5.2所示", plain)
        self.assertIn("订单管理页面如图5.3所示", plain)

    def test_from_figure_modules_fallback(self) -> None:
        rows = [
            {"identity": "用户", "name": "购物车", "side": "user", "menu_key": "cart"},
            {"identity": "用户", "name": "登录"},
        ]
        figs = impl_figures_from_figure_modules(rows)
        self.assertEqual(figs[0]["figure_id"], "5.1")
        self.assertEqual(figs[0]["path"], "/cart")
        self.assertEqual(figs[1]["path"], "/login")

    def test_login_module_gets_login_path(self) -> None:
        sections = [
            {
                "label": "用户",
                "modules": [{"label": "登录", "side": "user", "menu_key": ""}],
            }
        ]
        figs = impl_figures_for_sections(sections)
        self.assertEqual(figs[0]["path"], "/login")

    def test_biz_message_from_student_pack(self) -> None:
        self.assertEqual(
            _biz_message({"code": 40001, "message": "用户名或密码错误", "data": None}),
            "用户名或密码错误",
        )

    def test_looks_hashed_password(self) -> None:
        self.assertFalse(_looks_hashed_password("user123"))
        self.assertTrue(_looks_hashed_password("$2a$10$abcdefghijklmnopqrstuv"))
        self.assertTrue(_looks_hashed_password("a" * 32))

    def test_merge_status_missing_until_file(self) -> None:
        sections = [
            {
                "label": "用户",
                "modules": [{"label": "购物车", "side": "user", "menu_key": "cart"}],
            }
        ]
        figs = impl_figures_for_sections(sections)
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            st = merge_status(figs, ws, preview_ok=True)
            self.assertFalse(st["ok"])
            self.assertEqual(st["missing_count"], 1)
            shot = ws / "thesis" / "impl-shots" / shot_file_name(1)
            shot.parent.mkdir(parents=True, exist_ok=True)
            shot.write_bytes(b"\x89PNG\r\n\x1a\nfake")
            save_manifest(
                ws,
                {
                    "version": 1,
                    "shots": {"5.1": {"file": shot.name, "path": "/cart", "role": "user"}},
                },
            )
            st2 = merge_status(figs, ws, preview_ok=True)
            self.assertTrue(st2["ok"])
            self.assertEqual(st2["ok_count"], 1)

    def test_no_path_skipped_does_not_block_gate(self) -> None:
        """有可采图 + 无页面跳过：可采的齐了就算齐。"""
        sections = [
            {
                "label": "用户",
                "modules": [
                    {"label": "购物车", "side": "user", "menu_key": "cart"},
                    {"label": "开题独有框", "side": "user", "menu_key": ""},
                ],
            }
        ]
        figs = impl_figures_for_sections(sections)
        self.assertEqual(figs[0]["path"], "/cart")
        self.assertEqual(figs[1]["path"], "")
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            st0 = merge_status(figs, ws, preview_ok=True)
            self.assertEqual(st0["skipped_count"], 1)
            self.assertEqual(st0["missing_count"], 1)
            self.assertFalse(st0["ok"])
            shot = ws / "thesis" / "impl-shots" / shot_file_name(1)
            shot.parent.mkdir(parents=True, exist_ok=True)
            shot.write_bytes(b"\x89PNG\r\n\x1a\nfake")
            save_manifest(
                ws,
                {
                    "version": 1,
                    "shots": {"5.1": {"file": shot.name, "path": "/cart", "role": "user"}},
                },
            )
            st1 = merge_status(figs, ws, preview_ok=True)
            self.assertTrue(st1["ok"])
            self.assertEqual(st1["ok_count"], 1)
            self.assertEqual(st1["skipped_count"], 1)
            self.assertEqual(st1["missing_count"], 0)

    def test_chapter5_no_page_wording(self) -> None:
        sections = [
            {
                "label": "用户",
                "modules": [
                    {"label": "购物车", "side": "user", "menu_key": "cart"},
                    {"label": "独有能力", "side": "user", "menu_key": ""},
                ],
            }
        ]
        plain = chapter5_plain_for_sections(sections, noun="网站")
        self.assertIn("购物车页面如图5.1所示", plain)
        self.assertIn("本包无对应页面，不配插图", plain)
        self.assertNotIn("独有能力页面如图", plain)

    def test_shot_already_ok(self) -> None:
        from app.services.thesis_impl_shots.store import shot_already_ok

        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            self.assertFalse(shot_already_ok(ws, 1))
            shot = ws / "thesis" / "impl-shots" / shot_file_name(1)
            shot.parent.mkdir(parents=True, exist_ok=True)
            shot.write_bytes(b"\x89PNG\r\n\x1a\nfake")
            self.assertTrue(shot_already_ok(ws, 1))

    def test_staff_identity_capture_role(self) -> None:
        """岗位身份用 staff 登录；走 _score_identity_section / _match_staff_post。"""
        from app.bake.schema.module_figure_match import _match_staff_post
        from app.bake.schema.module_figure_tree import (
            _impl_capture_role,
            _side_for_identity,
        )

        schema = {
            "roles": {
                "user": {"label": "买家"},
                "admin": {"label": "平台管理员"},
                "staff_posts": [{"id": "merchant", "label": "商家", "packs": ["trade"]}],
            }
        }
        self.assertIsNotNone(_match_staff_post("商家", schema))
        self.assertIsNone(_match_staff_post("平台管理员", schema))
        self.assertEqual(
            _impl_capture_role(side="admin", identity="商家", schema=schema),
            "staff",
        )
        self.assertEqual(
            _impl_capture_role(side="admin", identity="平台管理员", schema=schema),
            "admin",
        )
        self.assertEqual(
            _impl_capture_role(side="user", identity="买家", schema=schema),
            "user",
        )
        # 岗位侧栏仍 admin 表，但不得再靠汉字硬判
        self.assertEqual(_side_for_identity("商家", schema), "admin")
        self.assertEqual(_side_for_identity("买家", schema), "user")

    def test_menu_key_kept_for_path(self) -> None:
        """菜单叶子带上 key 后，不应因短签重猜丢成无页面。"""
        sections = [
            {
                "label": "管理员",
                "modules": [
                    {
                        "label": "订单管理",
                        "side": "admin",
                        "menu_key": "orders",
                    }
                ],
            }
        ]
        figs = impl_figures_for_sections(sections)
        self.assertEqual(figs[0]["path"], "/admin/orders")
        self.assertEqual(figs[0]["menu_key"], "orders")

    def test_identity_token_home_shared(self) -> None:
        """剥前缀 / 合并标记与打分同源，且历史子集行为不变。"""
        from app.bake.schema.module_figure_match import (
            _IDENTITY_ADMIN_TITLE_TOKENS,
            _IDENTITY_STAFF_TOKENS,
            _IDENTITY_USER_TOKENS,
            _MERGE_MARK_STAFF,
            _MERGE_MARK_USER,
            _ROLE_STRIP_STAFF,
            _ROLE_STRIP_USER,
            _role_prefix_candidates,
            _score_identity_section,
        )

        self.assertEqual(_MERGE_MARK_USER, ("用户",))
        self.assertEqual(_MERGE_MARK_STAFF, ("商家", "商户"))
        self.assertTrue(set(_ROLE_STRIP_USER) <= set(_IDENTITY_USER_TOKENS))
        self.assertTrue(set(_ROLE_STRIP_STAFF) - {"店铺"} <= set(_IDENTITY_STAFF_TOKENS))
        self.assertNotIn("平台", _IDENTITY_ADMIN_TITLE_TOKENS)
        # 剥前缀：买家身份仍能剥「用户/买家」
        prefs = _role_prefix_candidates("买家用户")
        self.assertIn("买家", prefs)
        self.assertIn("用户", prefs)
        # 打分：商家不得轻易挂 admin
        self.assertLess(
            _score_identity_section("商家", slot="admin", role_lab="平台管理员"),
            _score_identity_section("商家", slot="staff", role_lab="商家"),
        )


if __name__ == "__main__":
    unittest.main()
