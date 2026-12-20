"""论文用例描述表：menus + 开题选用，禁止发明未交付功能。"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from app.bake.schema.usecase_descriptions import (
    DEFAULT_DESC_COUNT,
    build_usecase_description_candidates,
    normalize_desc_count,
    select_usecase_descriptions,
    usecase_description_model,
)
from app.services import usecase_flows as uf
from app.services.asset_seeds import load_seed_json


class UsecaseDescriptionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        load_seed_json.cache_clear()
        uf.invalidate_cache()
        uf.bootstrap_from_seed()

    def _schema(self, stem: str) -> dict:
        path = Path(__file__).resolve().parents[0] / "golden" / "schema" / f"{stem}.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def test_normalize_count(self) -> None:
        self.assertEqual(normalize_desc_count(4), 4)
        self.assertEqual(normalize_desc_count("3"), 3)
        self.assertEqual(normalize_desc_count(99), DEFAULT_DESC_COUNT)

    def test_default_four_skips_login_keeps_candidate(self) -> None:
        """有业务菜单时默认不选登录；候选里仍有登录可供 Overrides 手选。"""
        schema = {
            "roles": {"user": {"label": "买家"}, "admin": {"label": "店员"}},
            "menus": {
                "user": [
                    {"key": "archive", "label": "商品"},
                    {"key": "cart", "label": "购物车"},
                    {"key": "my_orders", "label": "我的订单"},
                ],
                "admin": [{"key": "orders", "label": "订单管理"}],
            },
            "capabilities": ["org_users", "order_lines"],
            "entities": {"archive": {"label": "商品"}},
        }
        cands = build_usecase_description_candidates(schema)
        self.assertTrue(any(c.get("kind") == "auth_login" for c in cands))
        picked = select_usecase_descriptions(cands, count=4)
        self.assertEqual(len(picked), 4)
        self.assertFalse(any(c.get("kind") == "auth_login" for c in picked))
        self.assertTrue(
            any(c.get("menu_key") in ("cart", "my_orders", "archive", "orders") for c in picked)
        )

    def test_hospital_four_cases_from_menus(self) -> None:
        model = usecase_description_model(self._schema("DOM-HOSPITAL"), count=4)
        self.assertEqual(model["count"], 4)
        self.assertIn("仅针对", model["intro"])
        names = [c["name"] for c in model["cases"]]
        kinds = [c["kind"] for c in model["cases"]]
        # 默认四席不预占登录；业务主路径须进席
        self.assertNotIn("auth_login", kinds)
        self.assertTrue(any("医生" in n or "挂号" in n for n in names))
        # 禁止发明开题外/未交付能力
        md = model["markdown"]
        self.assertNotIn("电子病历", md)
        self.assertNotIn("医保", md)
        self.assertNotIn("自习室", md)
        # 表号贴汉字：表3.1 / 见表3.1所示，禁止「表 3.1」
        self.assertRegex(md, r"表\d+\.\d+")
        self.assertNotRegex(md, r"表 \d")
        self.assertNotRegex(md, r"见表 \d")
        for c in model["cases"]:
            self.assertTrue(c["flow"])
            self.assertTrue(c["actor"])
            self.assertTrue(c["summary"])

    def test_proposal_boosts_mentioned_menu(self) -> None:
        schema = self._schema("DOM-HOSPITAL")
        proposal = (
            "患者功能模块划分为：选医生、我的挂号、公告、个人资料。\n"
            "本系统支持患者选医生并完成挂号。"
        )
        model = usecase_description_model(schema, proposal_text=proposal, count=4)
        kinds = [c["kind"] for c in model["cases"]]
        names = " ".join(c["name"] for c in model["cases"])
        # 开题点到的业务进席；登录不因「默认席」抢占
        self.assertNotIn("auth_login", kinds)
        self.assertTrue("挂号" in names or "医生" in names)
        self.assertTrue(
            any(c.get("source") == "function_figure" for c in model["cases"])
        )

    def test_no_invented_menus(self) -> None:
        schema = {
            "title": "最小系统",
            "labels": {"appName": "最小系统"},
            "roles": {"user": {"label": "用户"}, "admin": {"label": "管理员"}},
            "entities": {"archive": {"label": "事项"}},
            "menus": {
                "user": [{"key": "profile", "label": "个人资料"}],
                "admin": [{"key": "users", "label": "用户管理"}],
            },
            "capabilities": ["org_users"],
        }
        model = usecase_description_model(schema, count=4)
        blob = model["markdown"]
        self.assertIn("个人资料", blob)
        self.assertIn("用户", blob)
        self.assertNotIn("购物车", blob)
        self.assertNotIn("挂号", blob)
        self.assertNotIn("自习室", blob)
        # 候选不足 4 时不强凑
        self.assertLessEqual(model["count"], 4)
        self.assertGreaterEqual(model["count"], 2)

    def test_register_only_when_proposal_mentions(self) -> None:
        schema = self._schema("DOM-HOSPITAL")
        without = build_usecase_description_candidates(schema, proposal_text="")
        self.assertFalse(any(c["kind"] == "auth_register" for c in without))
        with_reg = build_usecase_description_candidates(
            schema, proposal_text="用户可注册账号后登录挂号"
        )
        self.assertTrue(any(c["kind"] == "auth_register" for c in with_reg))

    def test_select_dedupes(self) -> None:
        cands = [
            {
                "name": "A",
                "score": 10,
                "side": "user",
                "menu_key": "profile",
                "kind": "profile",
                "flow": ["1"],
                "actor": "用户",
                "summary": "s",
            },
            {
                "name": "A",
                "score": 9,
                "side": "user",
                "menu_key": "profile2",
                "kind": "profile",
                "flow": ["1"],
                "actor": "用户",
                "summary": "s",
            },
            {
                "name": "B",
                "score": 8,
                "side": "user",
                "menu_key": "messages",
                "kind": "messages",
                "flow": ["1"],
                "actor": "用户",
                "summary": "s",
            },
        ]
        picked = select_usecase_descriptions(cands, count=4)
        self.assertEqual(len(picked), 2)
        self.assertEqual({p["name"] for p in picked}, {"A", "B"})

    def test_actor_follows_staff_post_pack_not_admin_label(self) -> None:
        """管理端菜单若落在某 staff_post pack 内，执行者用岗位 label，不用总管称呼。"""
        schema = {
            "title": "测试系统",
            "roles": {
                "user": {"id": "user", "label": "读者"},
                "admin": {"id": "admin", "label": "馆长（总管）"},
                "subadmin": {
                    "id": "subadmin",
                    "label": "馆员",
                    "staffPostId": "lib_clerk",
                },
                "staff_posts": [
                    {"id": "lib_clerk", "label": "馆员", "packs": ["ticket_ops"]},
                ],
            },
            "menus": {
                "user": [{"key": "my_tickets", "label": "我的申请"}],
                "admin": [
                    {"key": "ticket_pending", "label": "待办审核"},
                    {"key": "users", "label": "用户管理", "superOnly": True},
                ],
            },
            "capabilities": ["org_users"],
            "entities": {"archive": {"label": "图书"}},
        }
        cands = build_usecase_description_candidates(schema)
        by = {(c["side"], c["menu_key"]): c for c in cands}
        self.assertEqual(by[("user", "my_tickets")]["actor"], "读者")
        self.assertEqual(by[("admin", "ticket_pending")]["actor"], "馆员")
        self.assertNotIn("馆长", by[("admin", "ticket_pending")]["name"])
        self.assertEqual(by[("admin", "users")]["actor"], "馆长")

    def test_trade_cap_flows_not_generic_open(self) -> None:
        schema = {
            "roles": {"user": {"label": "买家"}, "admin": {"label": "店员"}},
            "menus": {
                "user": [
                    {"key": "archive", "label": "商品"},
                    {"key": "cart", "label": "购物车"},
                    {"key": "my_orders", "label": "我的订单"},
                ],
                "admin": [
                    {"key": "orders", "label": "订单"},
                    {"key": "blind_pools", "label": "盲盒奖池"},
                ],
            },
            "capabilities": ["order_lines"],
            "entities": {"archive": {"label": "商品"}},
            "blindBox": True,
        }
        cands = build_usecase_description_candidates(
            schema, proposal_text="本系统支持盲盒购买，开出后扣库存。"
        )
        by = {(c["side"], c["menu_key"]): c for c in cands}
        box = by[("admin", "blind_pools")]
        self.assertEqual(box["kind"], "blind_pools")
        self.assertIn("奖品", box["summary"])
        self.assertNotIn("完成页面主操作", "".join(box["flow"]))
        order = by[("user", "my_orders")]
        self.assertTrue(any("盒子" in step for step in order["flow"]))
        picked = select_usecase_descriptions(cands, count=3)
        keys = {f"{c['side']}::{c['menu_key']}" for c in picked}
        self.assertIn("admin::blind_pools", keys)

    def test_cinema_performance_forks_seat_not_shop_cart(self) -> None:
        """演艺 performance ≠ 影院 cinema；选座须入选且禁商品/发货腔。"""
        base = {
            "domain": "DOM-CINEMA",
            "cinemaSkin": "performance",
            "labels": {
                "appName": "潮汐演艺票务",
                "cinemaSkin": "performance",
                "seatOrgNoun": "主办方",
            },
            "roles": {
                "user": {"label": "用户"},
                "admin": {"label": "管理员"},
                "staff_posts": [
                    {
                        "id": "shop_merchant",
                        "label": "商家",
                        "packs": ["merchant_ops"],
                    }
                ],
            },
            "menus": {
                "user": [
                    {"key": "seat_shows", "label": "演出选座"},
                    {"key": "cart", "label": "购物车"},
                    {"key": "my_orders", "label": "我的票务订单"},
                ],
                "admin": [
                    {"key": "archive", "label": "场次管理"},
                    {"key": "orders", "label": "订单管理"},
                ],
            },
            "entities": {"archive": {"label": "场次"}},
            "capabilities": ["org_users"],
        }
        prop = "用户选座购票；主办方维护演出场次与出票核销。"
        model = usecase_description_model(base, proposal_text=prop, count=4)
        kinds = [c["kind"] for c in model["cases"]]
        self.assertIn("seat_shows", kinds)
        # 默认四席不预占登录（老师常要代表性业务用例；登录仍在候选可手选）
        self.assertNotIn("auth_login", kinds)
        blob = model["markdown"]
        self.assertIn("选座购票", blob)
        self.assertIn("演出场次", blob)
        self.assertNotIn("确认、发货", blob)
        self.assertNotIn("将商品加入", blob)
        self.assertIn("无物流发货", blob)
        # 材料已写「用户」则跟材料，不再强收成「观众」
        actors = {c["actor"] for c in model["cases"]}
        self.assertIn("用户", actors)
        self.assertNotIn("观众", actors)
        # 场次/订单应能进 4 席（压过购物车）
        self.assertTrue(
            "archive_admin" in kinds or "orders" in kinds,
            kinds,
        )

        cinema = dict(base)
        cinema["cinemaSkin"] = "cinema"
        cinema["labels"] = {**base["labels"], "cinemaSkin": "cinema"}
        m2 = usecase_description_model(cinema, proposal_text=prop, count=4)
        seat = next(c for c in m2["cases"] if c["kind"] == "seat_shows")
        self.assertIn("放映场次", seat["summary"])
        self.assertNotIn("演出场次", seat["summary"])
        perf = next(c for c in model["cases"] if c["kind"] == "seat_shows")
        self.assertIn("演出场次", perf["summary"])

    def test_figure_seats_bind_real_flows_not_open_stub(self) -> None:
        """样例口径：图席只定覆盖；用例名用流程台动词句；禁空壳、禁叶子硬顶名。"""
        from app.bake.schema.module_figure import module_model

        schema = {
            "domain": "DOM-CINEMA",
            "cinemaSkin": "performance",
            "labels": {"appName": "潮汐演艺", "cinemaSkin": "performance"},
            "roles": {
                "user": {"label": "用户"},
                "admin": {"label": "管理员"},
            },
            "menus": {
                "user": [
                    {"key": "seat_shows", "label": "演出选座"},
                    {"key": "archive", "label": "剧目周边"},
                    {"key": "my_orders", "label": "我的订单"},
                    {"key": "guestbook", "label": "留言反馈"},
                ],
                "admin": [
                    {"key": "archive", "label": "演出项目管理"},
                    {"key": "orders", "label": "订单管理"},
                ],
            },
            "entities": {"archive": {"label": "剧目"}},
            "capabilities": [
                "org_users",
                "seat_select",
                "guestbook",
                "archive",
                "order_lines",
            ],
        }
        prop = (
            "用户功能模块划分为：剧目商品、订单、留言反馈、演出项目。\n"
            "管理员功能模块划分为：演出项目管理、订单管理。\n"
        )
        fig = module_model(schema, proposal_text=prop, expand_details=False)
        fig_rows = fig.get("figure_modules") or []
        self.assertTrue(any(r.get("menu_key") for r in fig_rows), fig_rows)

        model = usecase_description_model(schema, proposal_text=prop, count=4)
        self.assertEqual(model["count"], 4)
        md = model["markdown"]
        self.assertNotRegex(md, r"打开.+。\s*<br>\s*\n?\s*2\.\s*完成.+后提示成功")
        self.assertNotIn("用户完成剧目商品", md)
        self.assertNotIn("完成订单后提示成功", md)
        # 用例名称跟流程台，不是功能图叶子「剧目商品」
        names = [c["name"] for c in model["cases"]]
        self.assertNotIn("剧目商品", names)
        kinds = {c["kind"] for c in model["cases"]}
        self.assertTrue(
            {"archive_user", "my_orders", "guestbook_user", "seat_shows"} <= kinds
            or kinds >= {"archive_user", "my_orders", "guestbook_user"},
            kinds,
        )
        for c in model["cases"]:
            self.assertGreaterEqual(len(c.get("flow") or []), 3)
            self.assertNotEqual(c.get("kind"), "figure")
            # 至少一条来自功能图覆盖
        self.assertTrue(
            any(c.get("source") == "function_figure" for c in model["cases"])
        )

    def test_claim_proof_and_make_notes_on_main_path(self) -> None:
        schema = {
            "roles": {"user": {"label": "买家"}, "admin": {"label": "店员"}},
            "menus": {
                "user": [{"key": "my_orders", "label": "我的订单"}, {"key": "my_tickets", "label": "我的认领"}],
                "admin": [{"key": "orders", "label": "订单"}, {"key": "ticket_pending", "label": "认领审核"}],
            },
            "lineCustomPlaceConfirmed": True,
            "entities": {"ticket": {"label": "认领", "requireClaimProof": True}},
        }
        cands = build_usecase_description_candidates(schema)
        by = {(c["side"], c["menu_key"]): c for c in cands}
        self.assertTrue(any("待制作" in step for step in by[("user", "my_orders")]["flow"]))
        self.assertTrue(any("待交凭证" in step for step in by[("user", "my_tickets")]["flow"]))


if __name__ == "__main__":
    unittest.main()
