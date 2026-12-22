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
from app.services.thesis_impl_shots.capture import (
    _biz_message,
    _login_fail_tip,
    _looks_hashed_password,
)
from app.services.thesis_impl_shots.store import (
    format_shot_failures,
    merge_status,
    operator_capture_error,
    save_manifest,
    shot_file_name,
)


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

    def test_login_fail_tip_operator_plain(self) -> None:
        tip = _login_fail_tip(
            role="staff",
            username="staff",
            err=RuntimeError("登录失败 · staff · 用户名或密码错误"),
            db_name="shop",
            db_users=[
                {"username": "admin", "role": "admin"},
                {"username": "subadmin", "role": "admin"},
                {"username": "user", "role": "user"},
            ],
        )
        self.assertIn("岗位端登录失败", tip)
        self.assertIn("明文密码", tip)
        self.assertIn("（admin）", tip)
        self.assertIn("非密码", tip)
        self.assertIn("subadmin", tip)
        self.assertNotIn("factory-ui", tip)
        self.assertNotIn("闸处理", tip)
        self.assertNotIn("admin(admin)", tip)
        self.assertNotIn("不要粘", tip)

    def test_operator_capture_error_hides_playwright_jargon(self) -> None:
        raw = (
            "browserType.launch: EPERM: operation not permitted, "
            "mkdtemp 'C:\\Users\\x\\AppData\\Local\\Temp\\playwright-artifacts-XXXXXX'"
        )
        msg = operator_capture_error(raw)
        self.assertIn("临时目录", msg)
        self.assertNotIn("EPERM", msg)
        self.assertNotIn("mkdtemp", msg)
        self.assertNotIn("联系维护", msg)
        self.assertIn("登录失败", operator_capture_error("登录失败 · user · 密码错误"))

    def test_format_shot_failures_dedupes_same_reason(self) -> None:
        rows = [
            {"id": f"5.{i}", "detail": "Timeout 30000ms exceeded"}
            for i in range(1, 7)
        ]
        tip = format_shot_failures(rows)
        self.assertEqual(tip.count("页面打开超时"), 1)
        self.assertIn("5.1", tip)
        self.assertIn("5.6", tip)
        self.assertNotIn("5.1:静默采图失败", tip)
        self.assertNotIn("联系维护", tip)

    def test_merge_status_idle_hides_last_capture_error(self) -> None:
        """刚打开/齐度：不回显上次失败，进入等操作态。"""
        sections = [
            {
                "label": "用户",
                "modules": [{"label": "购物车", "side": "user", "menu_key": "cart"}],
            }
        ]
        figs = impl_figures_for_sections(sections)
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td)
            save_manifest(
                ws,
                {
                    "version": 1,
                    "shots": {},
                    "last_error": "browserType.launch: EPERM: operation not permitted",
                },
            )
            idle = merge_status(figs, ws, preview_ok=True)
            self.assertEqual(idle.get("error") or "", "")
            self.assertFalse(idle.get("progress"))
            after = merge_status(
                figs, ws, preview_ok=True, include_capture_feedback=True
            )
            self.assertIn("临时目录", after.get("error") or "")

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

    def test_chapter5_skips_empty_path_no_fake_line(self) -> None:
        """无 path 不再写「不配插图」；实现章只留可配图条目。"""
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
        self.assertNotIn("不配插图", plain)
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

    def test_impl_bind_chrome_dashboard_and_profile(self) -> None:
        """漏绑：工作台/个人资料虽常不在侧栏候选，系统实现仍要能采。"""
        schema = {
            "menus": {
                "admin": [
                    {"key": "dashboard", "label": "数据分析"},
                    {"key": "orders", "label": "订单管理"},
                ],
                "user": [{"key": "profile", "label": "个人中心"}],
            }
        }
        sections = [
            {
                "label": "管理员",
                "modules": [
                    {"label": "数据分析", "side": "admin", "menu_key": ""},
                    {"label": "个人中心", "side": "admin", "menu_key": ""},
                ],
            }
        ]
        figs = impl_figures_for_sections(sections, schema=schema)
        self.assertEqual(figs[0]["path"], "/admin/dashboard")
        self.assertEqual(figs[0]["menu_key"], "dashboard")
        self.assertEqual(figs[0].get("bind_kind"), "menu")
        self.assertEqual(figs[1]["path"], "/admin/profile")
        self.assertEqual(figs[1]["menu_key"], "profile")
        self.assertEqual(figs[1].get("bind_kind"), "menu")

    def test_impl_bind_host_pay_and_aftersale(self) -> None:
        """子流程：支付/申请售后挂宿主页；正文写在宿主完成。"""
        schema = {
            "menus": {
                "user": [
                    {"key": "cart", "label": "购物车"},
                    {"key": "my_orders", "label": "我的订单"},
                ]
            }
        }
        sections = [
            {
                "label": "用户",
                "modules": [
                    {"label": "支付", "side": "user", "menu_key": ""},
                    {"label": "申请售后", "side": "user", "menu_key": ""},
                ],
            }
        ]
        figs = impl_figures_for_sections(sections, schema=schema)
        self.assertEqual(figs[0]["path"], "/cart")
        self.assertEqual(figs[0].get("bind_kind"), "host")
        self.assertEqual(figs[0].get("host_label"), "购物车")
        self.assertEqual(figs[1]["path"], "/orders")
        self.assertEqual(figs[1].get("host_label"), "我的订单")
        plain = chapter5_plain_for_sections(sections, noun="网站", schema=schema)
        self.assertIn("在购物车页面完成本项操作", plain)
        self.assertIn("相关界面如图5.1所示", plain)
        self.assertIn("在我的订单页面完成本项操作", plain)

    def test_impl_bind_trade_aftersale_and_merchant_host(self) -> None:
        """交易多商家：售后→订单；商家管理→用户页签；第5章写在宿主完成。"""
        schema = {
            "domain": "DOM-SHOP",
            "shopMarketplace": True,
            "capabilities": ["order_lines"],
            "menus": {
                "admin": [
                    {"key": "orders", "label": "订单管理"},
                    {"key": "users", "label": "用户管理"},
                ],
                "user": [{"key": "cart", "label": "购物车"}],
            },
        }
        sections = [
            {
                "label": "管理员",
                "modules": [
                    {"label": "商家管理", "side": "admin", "menu_key": ""},
                    {"label": "售后管理", "side": "admin", "menu_key": ""},
                ],
            }
        ]
        figs = impl_figures_for_sections(sections, schema=schema)
        self.assertEqual(figs[0]["path"], "/admin/users?scope=merchants")
        self.assertEqual(figs[0].get("host_label"), "商家管理")
        self.assertEqual(figs[1]["path"], "/admin/orders")
        plain = chapter5_plain_for_sections(sections, noun="网站", schema=schema)
        self.assertNotIn("不配插图", plain)
        self.assertIn("在商家管理页面完成本项操作", plain)
        self.assertIn("在订单管理页面完成本项操作", plain)

    def test_impl_bind_undelivered_omitted_from_chapter5(self) -> None:
        """真·没交付：无订单/无多商家用户页时仍出局，不写「不配插图」。"""
        schema = {
            "menus": {
                "admin": [{"key": "dashboard", "label": "工作台"}],
                "user": [{"key": "cart", "label": "购物车"}],
            }
        }
        sections = [
            {
                "label": "管理员",
                "modules": [
                    {"label": "商家管理", "side": "admin", "menu_key": ""},
                    {"label": "售后管理", "side": "admin", "menu_key": ""},
                ],
            }
        ]
        figs = impl_figures_for_sections(sections, schema=schema)
        self.assertEqual(figs[0]["path"], "")
        self.assertEqual(figs[1]["path"], "")
        plain = chapter5_plain_for_sections(sections, noun="网站", schema=schema)
        self.assertNotIn("不配插图", plain)
        self.assertNotIn("商家管理", plain)
        self.assertNotIn("售后管理", plain)

    def test_impl_bind_ticket_aftersale_not_orders(self) -> None:
        """单据域「售后工单」挂 ticket，不串交易订单。"""
        schema = {
            "domain": "DOM-REPAIR",
            "capabilities": ["ticket_flow", "archive"],
            "menus": {
                "admin": [
                    {"key": "ticket_pending", "label": "待办工单"},
                    {"key": "orders", "label": "订单管理"},
                ],
            },
        }
        from app.bake.schema.module_figure_match import resolve_impl_capture_binding

        bind = resolve_impl_capture_binding(
            name="售后工单", side="admin", schema=schema
        )
        self.assertEqual(bind["menu_key"], "ticket_pending")
        self.assertIn("/admin/tickets", bind["path"])

    def test_impl_bind_cinema_organizer_host(self) -> None:
        """影院多主办方：主办方商家管理→用户页签；退票→订单。"""
        schema = {
            "domain": "DOM-CINEMA",
            "shopMarketplace": True,
            "capabilities": ["order_lines", "seat_select"],
            "menus": {
                "admin": [
                    {"key": "orders", "label": "全局订单管理"},
                    {"key": "users", "label": "用户管理"},
                ],
            },
        }
        from app.bake.schema.module_figure_match import resolve_impl_capture_binding

        m = resolve_impl_capture_binding(
            name="主办方商家管理", side="admin", schema=schema
        )
        self.assertEqual(m["path"], "/admin/users?scope=merchants")
        self.assertEqual(m.get("host_label"), "主办方商家管理")
        r = resolve_impl_capture_binding(name="退票管理", side="admin", schema=schema)
        self.assertEqual(r["path"], "/admin/orders")

    def test_enrich_stale_cache_empty_path(self) -> None:
        """旧缓存空 path 读齐度时补宿主/chrome，不挡成假无页面。"""
        from app.bake.schema.module_figure_tree import enrich_impl_figures_for_capture

        schema = {
            "menus": {
                "user": [
                    {"key": "cart", "label": "购物车"},
                    {"key": "my_orders", "label": "我的订单"},
                ],
                "admin": [{"key": "dashboard", "label": "数据分析"}],
            }
        }
        stale = [
            {"figure_id": "5.9", "name": "支付", "side": "user", "menu_key": "", "path": ""},
            {
                "figure_id": "5.11",
                "name": "申请售后",
                "side": "user",
                "menu_key": "",
                "path": "",
            },
            {
                "figure_id": "5.21",
                "name": "数据分析",
                "side": "admin",
                "menu_key": "",
                "path": "",
            },
            {
                "figure_id": "5.24",
                "name": "商家管理",
                "side": "admin",
                "menu_key": "",
                "path": "",
            },
        ]
        schema["shopMarketplace"] = True
        schema["capabilities"] = ["order_lines"]
        schema["menus"]["admin"] = [
            {"key": "dashboard", "label": "数据分析"},
            {"key": "users", "label": "用户管理"},
            {"key": "orders", "label": "订单管理"},
        ]
        rows = enrich_impl_figures_for_capture(stale, schema=schema)
        self.assertEqual(rows[0]["path"], "/cart")
        self.assertEqual(rows[1]["path"], "/orders")
        self.assertEqual(rows[2]["path"], "/admin/dashboard")
        self.assertEqual(rows[3]["path"], "/admin/users?scope=merchants")

    def test_partition_and_ai_addon(self) -> None:
        """开了 ai_assistant 则补 AI；交易售后/商家进图不出局。"""
        from app.bake.schema.module_figure_tree import (
            _ensure_delivered_addon_modules,
            _partition_capturable_modules,
            _with_figure_operations,
        )

        schema = {
            "domain": "DOM-SHOP",
            "shopMarketplace": True,
            "capabilities": ["ai_assistant", "order_lines"],
            "roles": {
                "user": {"label": "用户"},
                "admin": {"label": "管理员"},
            },
            "menus": {
                "user": [
                    {"key": "cart", "label": "购物车"},
                    {"key": "my_orders", "label": "我的订单"},
                    {"key": "ai_assistant", "label": "AI助手"},
                ],
                "admin": [
                    {"key": "orders", "label": "订单管理"},
                    {"key": "users", "label": "用户管理"},
                    {"key": "ai_knowledge", "label": "AI知识库"},
                ],
            },
        }
        sections = [
            {
                "label": "用户",
                "modules": [
                    {"label": "购物车", "details": []},
                    {"label": "申请售后", "details": []},
                ],
            },
            {
                "label": "管理员",
                "modules": [
                    {"label": "订单管理", "details": []},
                    {"label": "商家管理", "details": []},
                    {"label": "售后管理", "details": []},
                ],
            },
        ]
        drawn = _with_figure_operations(sections, schema)
        drawn = _ensure_delivered_addon_modules(drawn, schema)
        drawn, omitted = _partition_capturable_modules(drawn, schema)
        user_labs = [m["label"] for m in drawn[0]["modules"]]
        admin_labs = [m["label"] for m in drawn[1]["modules"]]
        self.assertIn("AI助手", user_labs)
        self.assertIn("AI知识库", admin_labs)
        self.assertIn("商家管理", admin_labs)
        self.assertIn("售后管理", admin_labs)
        self.assertFalse(any("商家管理" in str(r.get("label")) for r in omitted))
        figs = impl_figures_for_sections(drawn, schema=schema)
        self.assertTrue(all(str(f.get("path") or "").strip() for f in figs))
        ai = next(f for f in figs if f.get("name") == "AI助手")
        self.assertEqual(ai["path"], "/ai-assistant")
        merchant = next(f for f in figs if f.get("name") == "商家管理")
        self.assertEqual(merchant["path"], "/admin/users?scope=merchants")
        aftersale = next(f for f in figs if f.get("name") == "售后管理")
        self.assertEqual(aftersale["path"], "/admin/orders")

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
