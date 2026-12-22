"""dm 一对一私信：开题扫描、域默认、SQL 注入、Spec 挂载。"""

from __future__ import annotations

import unittest

from app.bake.capabilities import resolve_accept, scan_out_of_scope
from app.bake.domain_schema import attach_accept
from app.bake.domains import DOMAIN_CAPABILITIES
from app.bake.engine import count_create_tables, domain_sql
from app.bake.features.dm import (
    DM_CAP,
    apply_dm_to_spec,
    merge_dm_capabilities,
    scan_dm,
)
from app.bake.features.opening_align import scan_opening_delivery_gaps
from tests.helpers.normalize import normalize_sql


class DmCapabilityTests(unittest.TestCase):
    def test_dm_peer_mode_follows_proposal(self) -> None:
        from app.bake.features.dm import (
            DM_PEER_ALL,
            DM_PEER_MERCHANT,
            resolve_dm_peer_mode,
            scan_dm_merchant_peers,
        )

        self.assertTrue(scan_dm_merchant_peers("客服模块（与商家在线沟通）"))
        self.assertTrue(scan_dm_merchant_peers("用户可与店铺客服一对一沟通"))
        self.assertFalse(scan_dm_merchant_peers("多商家入驻与购物车下单，另有站内私信"))
        self.assertEqual(
            resolve_dm_peer_mode("客服模块（与商家在线沟通）", domain="DOM-SHOP"),
            DM_PEER_MERCHANT,
        )
        self.assertEqual(
            resolve_dm_peer_mode("多商家商城，支持用户私信", domain="DOM-SHOP"),
            DM_PEER_ALL,
        )
        # 多店 + 客服（未写用户互聊）→ 店铺客服
        self.assertEqual(
            resolve_dm_peer_mode(
                "商家入驻多店商城，用户客服模块与订单发货",
                domain="DOM-SHOP",
            ),
            DM_PEER_MERCHANT,
        )
        farm_opening = (
            "留言反馈模块（与管理员沟通)、客服模块（与商家在线沟通)、评价模块。"
            "商家：客服模块（与用户在线沟通)。管理员：商家管理模块。"
        )
        self.assertEqual(
            resolve_dm_peer_mode(farm_opening, domain="DOM-SHOP"),
            DM_PEER_MERCHANT,
        )
        merchant_spec = apply_dm_to_spec(
            {
                "domain": "DOM-SHOP",
                "capabilities": ["archive", "order_lines", "dm"],
                "entities": [],
                "features": [],
                "schema": {
                    "shopMarketplace": True,
                    "menus": {"admin": [], "user": []},
                    "labels": {"dmPageTitle": "客服"},
                },
                "gate": {},
            },
            "客服模块（与商家在线沟通）",
        )
        self.assertTrue(merchant_spec["schema"].get("dmShopCs"))
        self.assertNotIn("dmPeerMode", merchant_spec["schema"])
        self.assertEqual(merchant_spec["schema"]["labels"].get("dmPageTitle"), "客服")
        self.assertEqual(merchant_spec["schema"]["labels"].get("dmNewTitle"), "联系商家客服")
        admin_menus = (merchant_spec["schema"].get("menus") or {}).get("admin") or []
        dm_admin = next((m for m in admin_menus if isinstance(m, dict) and m.get("key") == "dm"), None)
        self.assertIsNotNone(dm_admin, "商家客服须挂管理端菜单（供商家岗装载）")
        self.assertEqual(dm_admin.get("label"), "客服")
        self.assertFalse(dm_admin.get("superOnly"))
        self.assertTrue(
            dm_admin.get("clerkOnly"),
            "店铺客服：平台总管无客服模块（clerkOnly），仅商家岗可见",
        )
        self.assertIn("dmMerchantPageLead", merchant_spec["schema"].get("labels") or {})
        from app.bake.staff_posts import PACK_ADMIN_MENUS
        from app.bake.schema.module_figure_tree import _model_by_identity_from_schema
        from app.bake.schema.usecase_build import _side_menu_items
        from app.bake.schema.usecase_desc_cases import _resolve_case_actor

        self.assertIn("dm", PACK_ADMIN_MENUS["merchant_ops"])
        # 材料：总管侧栏无客服；岗包仍可有
        admin_uc = _side_menu_items(merchant_spec["schema"], "admin")
        self.assertFalse(any(x.get("key") == "dm" for x in admin_uc))
        sch = dict(merchant_spec["schema"])
        sch["roles"] = {
            "staff_posts": [
                {
                    "id": "shop_merchant",
                    "label": "商家",
                    "kind": "clerk",
                    "packs": ["merchant_ops"],
                }
            ],
            "admin": {"id": "admin", "label": "管理员"},
            "user": {"id": "user", "label": "用户"},
        }
        # 客服在 merchant_ops 岗包 → 执行者是商家（不靠 clerkOnly 旁路）
        self.assertEqual(
            _resolve_case_actor(
                sch, side="admin", menu_key="dm", menu_item=dm_admin
            ),
            "商家",
        )
        model = _model_by_identity_from_schema(sch, title="农产")
        import json

        kids = ((model.get("root") or {}).get("children")) or []
        admin_sec = next(
            (s for s in kids if isinstance(s, dict) and "管理" in str(s.get("label") or "")),
            None,
        )
        merchant_sec = next(
            (s for s in kids if isinstance(s, dict) and "商家" in str(s.get("label") or "")),
            None,
        )
        # 仅 clerkOnly 的 dm 挂 admin 时，总管枝可空；若有枝则不得含客服
        if admin_sec is not None:
            self.assertNotIn("客服", json.dumps(admin_sec, ensure_ascii=False))
        self.assertIsNotNone(merchant_sec)
        self.assertIn("客服", json.dumps(merchant_sec, ensure_ascii=False))
        open_spec = apply_dm_to_spec(
            {
                "domain": "DOM-SHOP",
                "capabilities": ["archive", "order_lines", "dm"],
                "entities": [],
                "features": [],
                "schema": {
                    "shopMarketplace": True,
                    "menus": {"admin": [], "user": []},
                    "labels": {"dmPageTitle": "客服", "dmPageLead": "与店铺客服一对一沟通"},
                },
                "gate": {},
            },
            "多商家入驻，用户之间可站内私信",
        )
        self.assertFalse(open_spec["schema"].get("dmShopCs"))
        self.assertEqual(open_spec["schema"]["labels"].get("dmPageTitle"), "私信")
        self.assertEqual(open_spec["schema"]["labels"].get("dmNewTitle"), "新建私信")
        open_admin = (open_spec["schema"].get("menus") or {}).get("admin") or []
        open_dm = next((m for m in open_admin if isinstance(m, dict) and m.get("key") == "dm"), None)
        self.assertIsNotNone(open_dm, "非店铺客服也须挂管理端私信入口")
        self.assertEqual(open_dm.get("label"), "私信")
        self.assertFalse(
            open_dm.get("clerkOnly"),
            "非店铺客服：管理端私信不对总管隐藏",
        )

    def test_scan_dm_keywords(self) -> None:
        self.assertTrue(scan_dm("支持用户实时私信与回帖审核"))
        self.assertTrue(scan_dm("会员之间可一对一私聊"))
        self.assertTrue(scan_dm("即时私信功能"))
        self.assertFalse(scan_dm("仅公告与跟帖，无其它互动"))

    def test_single_shop_admin_dialogue_hangs_dm(self) -> None:
        from app.bake.features.dm import DM_PEER_ALL, resolve_dm_peer_mode

        text = "留言反馈模块（与管理员沟通）。管理员可与用户沟通。"
        caps = merge_dm_capabilities(
            list(DOMAIN_CAPABILITIES["DOM-SHOP"]), text, domain="DOM-SHOP"
        )
        self.assertIn(DM_CAP, caps)
        self.assertEqual(resolve_dm_peer_mode(text, domain="DOM-SHOP"), DM_PEER_ALL)

    def test_single_shop_kefu_hangs_platform_cs(self) -> None:
        """单店只写客服模块 → 挂 dm，文案为平台客服，不收窄商家选人。"""
        from app.bake.features.dm import (
            DM_PEER_ALL,
            resolve_dm_peer_mode,
            scan_trade_customer_service,
        )

        text = "日用百货商城：商品浏览、购物车下单、客服模块、订单售后。"
        self.assertTrue(scan_trade_customer_service(text))
        self.assertFalse(scan_trade_customer_service("接入 DeepSeek 智能客服问答"))
        self.assertTrue(
            scan_trade_customer_service("智能客服与客服模块并存，用户可人工咨询")
        )
        caps = merge_dm_capabilities(
            ["archive", "order_lines", "content", "org_users"],
            text,
            domain="DOM-SHOP",
        )
        self.assertIn(DM_CAP, caps)
        self.assertEqual(resolve_dm_peer_mode(text, domain="DOM-SHOP"), DM_PEER_ALL)

        spec = attach_accept(
            {
                "title": "日用百货商城",
                "domain": "DOM-SHOP",
                "archetype": "ARCH-TRADE",
                "archetypes": ["ARCH-TRADE"],
                "capabilities": list(DOMAIN_CAPABILITIES["DOM-SHOP"]),
            },
            text,
        )
        self.assertIn(DM_CAP, spec["capabilities"])
        self.assertEqual(spec.get("accept"), "full", spec.get("accept_reason"))
        self.assertFalse(spec["schema"].get("dmShopCs"))
        self.assertEqual(spec["schema"]["labels"].get("dmPageTitle"), "客服")
        self.assertEqual(spec["schema"]["labels"].get("dmNewTitle"), "联系客服")
        gaps = scan_opening_delivery_gaps(spec, text)
        self.assertFalse(any("客服" in g for g in gaps), gaps)

    def test_food_kefu_also_hangs_dm(self) -> None:
        caps = merge_dm_capabilities(
            ["archive", "order_lines", "content"],
            "外卖点餐，用户可联系客服模块咨询出餐进度。",
            domain="DOM-FOOD",
        )
        self.assertIn(DM_CAP, caps)

    def test_dating_default_dm_forum_opt_in(self) -> None:
        dating = merge_dm_capabilities(
            ["archive", "ticket_flow", "content", "org_users"],
            "",
            domain="DOM-DATING",
        )
        self.assertIn(DM_CAP, dating)
        forum = merge_dm_capabilities(
            ["archive", "ticket_flow", "content", "org_users"],
            "发帖回帖与版主审核",
            domain="DOM-FORUM",
        )
        self.assertNotIn(DM_CAP, forum)
        forum_on = merge_dm_capabilities(
            ["archive", "ticket_flow", "content", "org_users"],
            "支持用户实时私信与回帖审核",
            domain="DOM-FORUM",
        )
        self.assertIn(DM_CAP, forum_on)

    def test_library_without_keyword_no_dm(self) -> None:
        caps = merge_dm_capabilities(
            ["archive", "ticket_flow", "content"],
            "图书借阅与逾期提醒",
            domain="DOM-LIBRARY",
        )
        self.assertNotIn(DM_CAP, caps)

    def test_proposal_adds_dm_on_library(self) -> None:
        caps = merge_dm_capabilities(
            ["archive", "ticket_flow", "content"],
            "读者可与馆员一对一私信咨询",
            domain="DOM-LIBRARY",
        )
        self.assertIn(DM_CAP, caps)

    def test_realtime_dm_no_longer_overreach(self) -> None:
        hits = scan_out_of_scope("三、主要功能\n\n1. 实时私信\n2. 发帖回帖\n")
        self.assertNotIn("实时私信", hits)

    def test_websocket_im_still_overreach(self) -> None:
        hits = scan_out_of_scope("三、主要功能\n\n1. 接入环信即时通讯 SDK\n")
        self.assertTrue(any("IM" in h or "云服务" in h for h in hits))

    def test_apply_spec_menus_and_strip_oos(self) -> None:
        spec = apply_dm_to_spec(
            {
                "domain": "DOM-FORUM",
                "capabilities": ["archive", "ticket_flow", "content", "org_users"],
                "entities": ["Post", "Category", "Reply", "Notice"],
                "features": [{"name": "实时私信", "status": "out_of_mvp"}],
                "out_of_mvp": ["实时私信", "无限深度树形嵌套引擎"],
                "schema": {"menus": {"admin": [], "user": []}, "labels": {}},
                "gate": {},
            },
            "支持用户实时私信与回帖",
        )
        self.assertIn(DM_CAP, spec["capabilities"])
        self.assertIn("Dm", spec["entities"])
        self.assertNotIn("实时私信", spec["out_of_mvp"])
        user_keys = [m["key"] for m in spec["schema"]["menus"]["user"]]
        self.assertIn("dm", user_keys)
        names = {f.get("name") for f in spec["features"] if isinstance(f, dict)}
        self.assertIn("一对一私信", names)
        self.assertNotIn("实时私信", names)

    def test_attach_accept_forum_full(self) -> None:
        text = (
            "本科毕业设计开题报告\n\n"
            "题目：校园论坛系统设计与实现\n\n"
            "三、主要功能\n\n"
            "1. 发帖回帖审核\n"
            "2. 用户实时私信\n"
            "3. 公告管理\n"
        )
        spec = attach_accept(
            {
                "title": "校园论坛系统",
                "domain": "DOM-FORUM",
                "archetype": "ARCH-FLOW",
                "archetypes": ["ARCH-FLOW"],
                "capabilities": [
                    "archive",
                    "ticket_flow",
                    "content",
                    "org_users",
                ],
                "entities": ["Post", "Category", "Reply", "Notice"],
                "features": [],
                "schema": {"version": 1, "title": "t", "capabilities": []},
            },
            text,
        )
        self.assertIn(DM_CAP, spec["capabilities"])
        self.assertEqual(spec.get("accept"), "full")
        self.assertNotIn("实时私信", spec.get("out_of_mvp") or [])

    def test_forum_sql_injects_dm_when_scanned(self) -> None:
        sql = domain_sql(
            "DOM-FORUM",
            "thesis_test",
            proposal_text="校园论坛发帖回帖，并支持用户实时私信。",
        )
        self.assertIn("sys_dm_message", sql)
        self.assertIn("user2", sql)
        n = count_create_tables(sql)
        # 论坛+私信叠通识/横切后表数常超旧硬顶 15；仍须低于出包计费打回线（见 invariants）
        self.assertLessEqual(n, 24)
        self.assertGreaterEqual(n, 6)

    def test_forum_sql_no_dm_by_default(self) -> None:
        sql = normalize_sql(domain_sql("DOM-FORUM", "thesis_test"))
        self.assertNotIn("sys_dm_message", sql)

    def test_library_sql_no_dm_table(self) -> None:
        sql = normalize_sql(domain_sql("DOM-LIBRARY", "thesis_test"))
        self.assertNotIn("sys_dm_message", sql)

    def test_resolve_accept_with_dm_cap(self) -> None:
        d = resolve_accept(
            ["archive", "ticket_flow", "content", "org_users", "dm"],
            "主要功能含一对一私信",
            has_domain_overlay=True,
            has_baseline_runtime=True,
            archetypes=["ARCH-FLOW"],
            domain="DOM-FORUM",
            primary_archetype="ARCH-FLOW",
        )
        self.assertEqual(d["accept"], "full")

    def test_skeleton_dm_has_delete_conversation(self) -> None:
        """合理补齐：三套 Store + Controller + 页面都能删会话。"""
        from pathlib import Path

        root = Path(__file__).resolve().parents[2]
        baseline_store = (
            root
            / "skeletons/baseline/backend/src/main/java/com/thesis/service/DmStore.java"
        ).read_text(encoding="utf-8")
        mybatis_store = (
            root
            / "skeletons/overlays/persistence-mybatis/backend/src/main/java/com/thesis/service/DmStore.java"
        ).read_text(encoding="utf-8")
        jpa_store = (
            root
            / "skeletons/overlays/persistence-jpa/backend/src/main/java/com/thesis/service/DmStore.java"
        ).read_text(encoding="utf-8")
        ctrl = (
            root
            / "skeletons/baseline/backend/src/main/java/com/thesis/controller/DmController.java"
        ).read_text(encoding="utf-8")
        vue = (
            root / "skeletons/baseline/frontend/src/views/user/Dm.vue"
        ).read_text(encoding="utf-8")
        mapper = (
            root
            / "skeletons/overlays/persistence-mybatis/backend/src/main/java/com/thesis/mapper/DmMapper.java"
        ).read_text(encoding="utf-8")
        for text, tag in (
            (baseline_store, "jdbc"),
            (mybatis_store, "mybatis"),
            (jpa_store, "jpa"),
        ):
            self.assertIn("deleteConversation", text, tag)
        self.assertIn('DeleteMapping("/conversations")', ctrl)
        self.assertIn("deleteConversation", mapper)
        self.assertIn("删除会话", vue)
        self.assertIn("/api/dm/conversations", vue)

    def test_shop_cs_peers_exclude_buyers_on_user_desk(self) -> None:
        """店铺客服：用户端只联商家；总管平台台只联买家（禁混入驻商家）。"""
        from pathlib import Path

        root = Path(__file__).resolve().parents[2]
        # 用户端选商家
        buyer_pick_merchant = "IFNULL(staff_post,'')='shop_merchant'"
        # 总管选人：只要非 admin（买家）
        admin_buyers_only = "AND role<>'admin'"
        for rel in (
            "skeletons/baseline/backend/src/main/java/com/thesis/service/DmStore.java",
            "skeletons/overlays/persistence-jpa/backend/src/main/java/com/thesis/service/DmStore.java",
        ):
            text = (root / rel).read_text(encoding="utf-8")
            self.assertIn("shop_merchant", text, rel)
            self.assertIn(buyer_pick_merchant, text, rel)
            self.assertIn(admin_buyers_only, text, rel)
            self.assertNotIn(
                "role<>'admin' OR (role='admin' AND IFNULL(staff_post,'')='shop_merchant')",
                text,
                rel,
            )
        mybatis_store = (
            root
            / "skeletons/overlays/persistence-mybatis/backend/src/main/java/com/thesis/service/DmStore.java"
        ).read_text(encoding="utf-8")
        self.assertIn("selectShopCsAdminPeers", mybatis_store)
        mybatis_xml = (
            root
            / "skeletons/overlays/persistence-mybatis/backend/src/main/resources/mapper/DmMapper.xml"
        ).read_text(encoding="utf-8")
        self.assertIn("selectShopCsAdminPeers", mybatis_xml)
        xml = mybatis_xml.replace("&lt;", "<").replace("&gt;", ">")
        self.assertIn("AND role<>'admin'", xml)
        self.assertNotIn(
            "role<>'admin' OR (role='admin' AND IFNULL(staff_post,'')='shop_merchant')",
            xml,
        )
        vue = (
            root / "skeletons/baseline/frontend/src/views/user/Dm.vue"
        ).read_text(encoding="utf-8")
        self.assertIn("isShopMerchantPeer", vue)
        self.assertIn("shopCs.value", vue)
        self.assertIn("post === 'shop_merchant'", vue)
        # 平台台与商家台都 filter 买家；用户台 filter 商家；禁「双方并集」伪造
        self.assertNotIn("isBuyerPeer(p) || isShopMerchantPeer(p)", vue)
        self.assertIn("list = list.filter(isBuyerPeer)", vue)
        self.assertIn("list.filter(isShopMerchantPeer)", vue)
        self.assertIn("platformDesk.value) list = list.filter(isBuyerPeer)", vue)
        layout = (
            root / "skeletons/baseline/frontend/src/layouts/AdminLayout.vue"
        ).read_text(encoding="utf-8")
        self.assertIn("isClerkOnlyMenu", layout)
        self.assertIn("!m.clerkOnly", layout)
        staff = (
            root / "skeletons/baseline/frontend/src/utils/staffPosts.js"
        ).read_text(encoding="utf-8")
        self.assertIn("clerkOnlyAdminPaths", staff)
        schema_js = (
            root / "skeletons/baseline/frontend/src/utils/domainSchema.js"
        ).read_text(encoding="utf-8")
        self.assertIn("clerkOnly: !!shopCs", schema_js)


if __name__ == "__main__":
    unittest.main()
