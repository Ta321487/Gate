"""商城多店（shop marketplace）扫描 / schema / SQL 门禁。"""

from __future__ import annotations

from tests._vue_src import vue_src

import re
import unittest
from pathlib import Path

from app.bake.domain_schema import validate_schema
from app.bake.engine_sql import domain_sql
from app.bake.scene_scan import scan_shop_marketplace
from app.bake.schema.builders_slot import _shop_schema

_SHOP_SQL = Path(__file__).resolve().parents[1] / "app" / "bake" / "sql" / "templates" / "DOM-SHOP.sql"


def _product_create_body(sql: str) -> str:
    m = re.search(
        r"CREATE TABLE IF NOT EXISTS\s+product\s*\((.*?)\n\s*created_at\b",
        sql,
        re.I | re.S,
    )
    assert m is not None, "product CREATE missing"
    return m.group(1)


def _notice_create_body(sql: str) -> str:
    m = re.search(
        r"CREATE TABLE IF NOT EXISTS\s+sys_notice\s*\((.*?)\n\s*created_at\b",
        sql,
        re.I | re.S,
    )
    assert m is not None, "sys_notice CREATE missing"
    return m.group(1)


class ShopMarketplaceScanTests(unittest.TestCase):
    def test_scan_on(self) -> None:
        self.assertTrue(scan_shop_marketplace("多商家入驻电商", "支持商家入驻与店铺审核"))
        self.assertTrue(scan_shop_marketplace("", "平台商家注册与入驻审核"))
        # 近年开题口语
        self.assertTrue(scan_shop_marketplace("农产品电商", "用户端、商家端、管理员端三端"))
        self.assertTrue(scan_shop_marketplace("", "卖家中心维护商品与订单发货"))
        self.assertTrue(scan_shop_marketplace("校园二手平台", "支持店铺管理与入驻平台审核"))
        self.assertTrue(scan_shop_marketplace("", "B2B2C 多店商城，第三方商家开店入驻"))

    def test_scan_off(self) -> None:
        self.assertFalse(scan_shop_marketplace("农产品电商", "助农生鲜果蔬粮油选购"))
        self.assertFalse(scan_shop_marketplace("日用百货商城", "购物车下单配送"))
        # 单店常见说法不误伤
        self.assertFalse(scan_shop_marketplace("网上商城", "用户端与管理员端双端，购物车下单"))
        self.assertFalse(scan_shop_marketplace("B2C 零售商城", "商品浏览购物车支付订单"))
        self.assertFalse(scan_shop_marketplace("水果店铺", "本店上架与库存管理"))


class ShopMarketplaceSchemaTests(unittest.TestCase):
    def test_marketplace_schema_flag(self) -> None:
        schema = _shop_schema("多商家电商平台", "商家入驻与店铺管理")
        self.assertTrue(schema.get("shopMarketplace"))
        labels = schema.get("labels") or {}
        self.assertEqual(labels.get("messagesPageLead"), "新订单、售后与系统通知。")
        self.assertNotIn("预约", str(labels.get("messagesPageLead") or ""))
        self.assertEqual(labels.get("guestbookGuestCta"), "登录后发表留言")
        self.assertEqual(labels.get("noticeGuestCta"), "登录后查看更多活动")
        # 管理员=全平台监督；发货/物流归商家（ordersStaffLead）
        admin_lead = str(labels.get("ordersAdminLead") or "")
        self.assertIn("全平台", admin_lead)
        self.assertNotRegex(admin_lead, r"发货|物流")
        staff_lead = str(labels.get("ordersStaffLead") or "")
        self.assertRegex(staff_lead, r"发货|物流")
        # R-TRADE-04：多店 notice 不得残留单店「管理员确认发货」
        notice_body = str((schema.get("seeds") or {}).get("noticeBody") or "")
        self.assertNotRegex(notice_body, r"管理员确认发货|由管理员确认发货")
        self.assertIn("多店", notice_body)
        content = next(
            (
                m
                for m in (schema.get("menus") or {}).get("admin") or []
                if isinstance(m, dict) and m.get("key") == "content"
            ),
            None,
        )
        self.assertIsNotNone(content)
        self.assertFalse(content.get("superOnly"))
        archive = next(
            (
                m
                for m in (schema.get("menus") or {}).get("admin") or []
                if isinstance(m, dict) and m.get("key") == "archive"
            ),
            None,
        )
        self.assertIsNotNone(archive)
        self.assertFalse(archive.get("superOnly"))
        users = next(
            (
                m
                for m in (schema.get("menus") or {}).get("admin") or []
                if isinstance(m, dict) and m.get("key") == "users"
            ),
            None,
        )
        self.assertTrue(users.get("superOnly"))
        self.assertEqual(users.get("label"), "用户管理")
        ok, errs = validate_schema(schema)
        self.assertTrue(ok, errs)
        dash = next(
            (
                m
                for m in (schema.get("menus") or {}).get("admin") or []
                if isinstance(m, dict) and m.get("key") == "dashboard"
            ),
            None,
        )
        self.assertEqual(dash.get("label"), "数据分析")
        hint = (schema.get("labels") or {}).get("registerRoleHint") or ""
        self.assertIn("管理员不开放自助注册", hint)
        posts = __import__("app.bake.staff_posts", fromlist=["staff_posts_for_domain"]).staff_posts_for_domain(
            "DOM-SHOP", title="多商家电商平台", proposal_text="商家入驻与店铺管理"
        )
        self.assertTrue(any(p.get("id") == "shop_merchant" and p.get("label") == "商家" for p in posts))
        from app.bake.profile_fields import profile_fields_for

        fields = profile_fields_for(
            "DOM-SHOP", title="多商家电商平台", proposal_text="商家入驻与店铺管理"
        )
        shop_name = next((f for f in fields if isinstance(f, dict) and f.get("key") == "shopName"), None)
        self.assertIsNotNone(shop_name)
        self.assertEqual(shop_name.get("forRoles"), ["staff"])
        self.assertTrue(shop_name.get("onRegister"))
        self.assertTrue(schema.get("demoPay"))
        states = ((schema.get("entities") or {}).get("order") or {}).get("states") or {}
        self.assertEqual(states.get("pending"), "待付款")
        self.assertEqual(states.get("confirmed"), "待发货")
        self.assertIn("in_transit", states)
        self.assertIn("signed", states)
        self.assertEqual(schema.get("stockWarnBelow"), 10)
        arch = (schema.get("entities") or {}).get("archive") or {}
        self.assertTrue(arch.get("softDelete"), "多店商品须默认开上下架软删")
        labs = schema.get("labels") or {}
        self.assertEqual(
            labs.get("guestbookPageLead"),
            "有问题可向平台留言，我们会尽快回复。",
        )
        self.assertEqual(
            labs.get("guestbookStaffPageLead"),
            "向平台反馈店铺问题，管理员会尽快回复。",
        )
        self.assertEqual(
            labs.get("guestbookAdminPageLead"),
            "查看并回复买家与商家留言。",
        )
        lead = labs.get("guestbookPageLead") or ""
        for bad in ("双通道", "分通道", "商家端「留言反馈」", "非即时通讯", "开题", "bake"):
            self.assertNotIn(bad, lead)
        for key, val in (schema.get("labels") or {}).items():
            if not isinstance(val, str):
                continue
            for bad in ("双通道", "分通道", "非即时通讯", "由 bake", "不含工厂", "DOM-"):
                self.assertNotIn(bad, val, msg=f"labels.{key}")
        # dm 文案由 apply_dm 按材料写入，不在 _shop_schema 里写死

    def test_single_farm_no_marketplace(self) -> None:
        schema = _shop_schema("农产品电商", "助农生鲜果蔬粮油")
        self.assertFalse(bool(schema.get("shopMarketplace")))

    def test_shop_default_remark_on_profile_and_cart_prefill(self) -> None:
        """下单备注偏好：资料有字段；结算须从 extras.defaultRemark 预填，禁管理端独挂。"""
        from pathlib import Path

        from app.bake.profile_fields import profile_fields_for

        fields = profile_fields_for(
            "DOM-SHOP", title="农产品电商", proposal_text="助农生鲜果蔬粮油选购下单"
        )
        keys = {f.get("key") for f in fields if isinstance(f, dict)}
        self.assertIn("defaultRemark", keys)
        cart = (
            Path(__file__).resolve().parents[2]
            / "skeletons/baseline/frontend/src/views/user/Cart.setup.js"
        ).read_text(encoding="utf-8")
        self.assertIn("defaultRemark", cart)
        self.assertRegex(cart, r"extras\.defaultRemark")
        self.assertIn("form.remark", cart)


class ShopMarketplaceSqlTests(unittest.TestCase):
    def test_single_shop_no_marketplace_columns(self) -> None:
        sql = domain_sql(
            "DOM-SHOP",
            "t_shop_single",
            title="农产品电商",
            proposal_text="助农生鲜果蔬粮油选购下单",
        )
        product = _product_create_body(sql)
        self.assertNotIn("owner_username", product)
        notice = _notice_create_body(sql)
        self.assertNotIn("audit_status", notice)
        self.assertNotIn("submitter_username", notice)
        self.assertNotIn("merchant_b", sql)
        self.assertNotIn("shop_merchant", sql)
        self.assertNotRegex(
            sql,
            r"CREATE TABLE IF NOT EXISTS\s+sys_guestbook\s*\([^;]*\bchannel\b",
        )

    def test_marketplace_sql_has_owner_and_audit(self) -> None:
        sql = domain_sql(
            "DOM-SHOP",
            "t_shop_mp",
            title="多商家入驻电商平台",
            proposal_text="支持商家入驻、店铺审核与多商户商品上架",
        )
        product = _product_create_body(sql)
        self.assertIn("owner_username", product)
        notice = _notice_create_body(sql)
        self.assertIn("audit_status", notice)
        self.assertIn("submitter_username", notice)
        self.assertIn("merchant_b", sql)
        self.assertIn("shop_merchant", sql)
        self.assertIn("owner_username", sql)
        self.assertRegex(
            sql,
            r"CREATE TABLE IF NOT EXISTS\s+sys_guestbook\s*\([^;]*\bchannel\b",
        )
        self.assertIn("(username, nickname, body, channel)", sql)
        self.assertRegex(
            sql,
            r"INSERT INTO sys_guestbook[\s\S]*?'user'[\s\S]*?FROM DUAL WHERE NOT EXISTS \(SELECT 1 FROM sys_guestbook",
        )
        self.assertRegex(
            sql,
            r"INSERT INTO sys_guestbook[\s\S]*?'merchant'[\s\S]*?FROM DUAL WHERE NOT EXISTS \(SELECT 1 FROM sys_guestbook",
        )


class ShopMarketplaceMatchTests(unittest.TestCase):
    def test_agri_marketplace_keeps_shop_not_generic(self) -> None:
        """多店农产开题：审核/库存预警旁路勿逼降通用壳。"""
        from app.bake.catalog import match_text

        text = """
系统分为用户端、商家端和管理员端。用户：商品浏览、购物车、在线支付、订单、售后退货、留言、客服。
商家：商家入驻注册、店铺信息、农产品上下架、库存预警、订单发货、售后审核、活动公告。
管理员：用户管理、商家管理、商品审核与强制下架、售后最高权限、活动审核、留言分别与用户和商家沟通。
九、主要参考文献
[1] 基于微信小程序的某电商系统设计
"""
        got = match_text(text, "XX农产品销售网站的设计与实现")
        self.assertEqual(got.domain, "DOM-SHOP", f"arch={got.archetypes} hits={got.hits[:12]}")
        self.assertEqual(got.archetype, "ARCH-TRADE")
        self.assertNotIn("ARCH-FLOW", got.archetypes or [])
        self.assertNotIn("ARCH-STOCK", got.archetypes or [])

    def test_wechat_mini_only_in_refs_not_stack_warning(self) -> None:
        from app.bake.stack_scan import scan_stack

        text = """
实现农产品商城购物车下单与订单履约。
九、主要参考文献
[1] 基于微信小程序的农产品销售研究
"""
        stack = scan_stack("农产品销售网站", text)
        warnings = " ".join(stack.get("warnings") or [])
        self.assertNotIn("微信小程序", warnings)


_FARM_OPENING = """
用户功能模块划分为：登录注册模块、个人中心模块【个人信息（头像、昵称、联系方式、修改密码等）、收藏、收货地址】、商品模块【浏览搜索农产品、查看农产品详情（产地、采摘时间、商品规格、价格、简介、图片）、收藏、加入购物车、查看评价】、活动模块【查看促销信息、节日优惠等公告信息】、留言反馈模块（与管理员沟通)、客服模块（与商家在线沟通)、评价模块【查看其他用户对此商品的评价、确认收货后可发表评价】、购物车【商品数量增减、删除商品、价格计算、在线支付】、支付模块（可做到在线支付，选择支付宝、微信输入密码支付，假的就行）、订单模块【查看订单状态(待发货、已发货、已完成、已取消)】、申请售后【退货申请】。
商家功能模块划分为：登录注册模块、个人中心模块【店铺信息编辑（店铺名称、简介、联系方式、修改密码)】、农产品管理模块、评价管理模块、订单管理模块(修改或查看订单状态(待付款、待发货、已发货、运输中、已签收、已完成、已取消)、发货操作等)、售后管理、客服模块（与用户在线沟通)、留言反馈模块、活动管理模块、数据分析。
管理员功能模块划分为：登录、用户管理模块、商家管理模块、评价管理模块、售后管理模块、订单管理模块、农产品商品管理模块、留言反馈模块、农产品分类模块、活动管理模块。
"""


class ShopMarketplaceContractTests(unittest.TestCase):
    """多店轴洞型合同：下一题同类开题应仍过，不靠人工再抠。"""

    def test_farm_opening_dm_shop_cs_and_review(self) -> None:
        from app.bake.capabilities import scan_out_of_scope
        from app.bake.domain_schema import attach_accept, build_domain_schema
        from app.bake.features.order_extras import ORDER_REVIEW_CAP, scan_order_review

        self.assertTrue(scan_order_review(_FARM_OPENING))
        self.assertTrue(scan_order_review("评价模块"))
        # 「支付宝/微信…假的就行」= 口语假支付，不得当成真清算超壳拒收
        self.assertNotIn("真实第三方支付", scan_out_of_scope(_FARM_OPENING))
        schema = build_domain_schema(
            "农产品电商系统", "DOM-SHOP", proposal_text=_FARM_OPENING
        )
        self.assertTrue(schema.get("shopMarketplace"))
        # 公告=活动；购买须知=商品字段（市面语义，勿跟公告同槽）
        self.assertEqual(schema.get("seeds", {}).get("noticeTitle"), "农产活动")
        keys = {
            f.get("key")
            for f in (schema.get("entities") or {}).get("archive", {}).get("fields") or []
            if isinstance(f, dict)
        }
        self.assertIn("buyNotice", keys)
        self.assertEqual(
            (schema.get("labels") or {}).get("shopBuyNoticeTab"),
            "购买须知",
        )
        spec = attach_accept(
            {
                "title": "农产品电商系统",
                "domain": "DOM-SHOP",
                "archetype": "ARCH-TRADE",
                "archetypes": ["ARCH-TRADE"],
                "capabilities": list(schema.get("capabilities") or []),
                "entities": [],
                "features": [],
                "schema": schema,
            },
            _FARM_OPENING,
        )
        self.assertEqual(spec.get("accept"), "full", spec.get("accept_reason"))
        self.assertTrue((spec.get("schema") or {}).get("demoPay"))
        caps = spec.get("capabilities") or []
        self.assertIn("dm", caps)
        self.assertIn(ORDER_REVIEW_CAP, caps)
        self.assertTrue((spec.get("schema") or {}).get("dmShopCs"))
        self.assertEqual(
            (spec.get("schema") or {}).get("labels", {}).get("dmNewTitle"),
            "联系商家客服",
        )
        from app.bake.runtime_policy import collect

        self.assertTrue(
            collect("DOM-SHOP", spec).get("DM_SHOP_CS"),
            "schema 店铺客服文案开启时 AppPolicy.DM_SHOP_CS 必须为 true",
        )

    def test_write_policy_updates_remapped_app_policy(self) -> None:
        """remap 后填岛同步必须改到 campus 包下的 AppPolicy，不能静默写死 thesis。"""
        import tempfile
        from pathlib import Path

        from app.bake.java_package import resolve_student_config_java
        from app.bake.runtime_policy import write_policy as write_app_policy

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            cfg = (
                ws
                / "backend"
                / "src"
                / "main"
                / "java"
                / "com"
                / "campus"
                / "agri_mall"
                / "config"
            )
            cfg.mkdir(parents=True)
            # 模拟 remap 后：无 com.thesis，仅有 campus 包
            (cfg / "AppPolicy.java").write_text(
                'package com.campus.agri_mall.config;\n'
                "public final class AppPolicy {\n"
                "    public static final boolean DM_SHOP_CS = false;\n"
                "}\n",
                encoding="utf-8",
            )
            (cfg.parent / "controller").mkdir()
            spec = {
                "domain": "DOM-SHOP",
                "capabilities": ["archive", "order_lines", "dm"],
                "schema": {
                    "shopMarketplace": True,
                    "dmShopCs": True,
                    "labels": {"dmNewTitle": "联系商家客服"},
                },
                "runtime": {
                    "archive_category_table": "category",
                    "archive_item_table": "product",
                },
            }
            path = write_app_policy(ws, "DOM-SHOP", spec)
            self.assertIsNotNone(path)
            self.assertEqual(
                path,
                resolve_student_config_java(ws, "AppPolicy"),
            )
            text = path.read_text(encoding="utf-8")
            self.assertIn("package com.campus.agri_mall.config;", text)
            self.assertIn("DM_SHOP_CS = true", text)
            self.assertFalse(
                (ws / "backend/src/main/java/com/thesis/config").exists(),
                "不得回写已消失的 thesis 目录",
            )

    def test_marketplace_seed_has_shippable_and_optional_pending(self) -> None:
        sql = domain_sql(
            "DOM-SHOP",
            "t_shop_mp_farm",
            title="农产品电商系统",
            proposal_text=_FARM_OPENING,
        )
        self.assertIn("'confirmed'", sql)
        self.assertRegex(sql, r"biz_order[\s\S]*?'confirmed'")
        self.assertRegex(sql, r"biz_order[\s\S]*?'shipped'")
        # 可发货演示单存在；待付款仅作兜底
        self.assertIn("待付款（可去付款）", sql)
        self.assertNotIn("演示待付款", sql)

    def test_student_pack_exposes_shop_name_and_pay(self) -> None:
        root = Path(__file__).resolve().parents[2] / "skeletons" / "baseline"
        archive = (
            root
            / "backend/src/main/java/com/thesis/capability/ArchiveStore.java"
        ).read_text(encoding="utf-8")
        self.assertIn("resolveShopName", archive)
        self.assertIn("shopName", archive)
        orders = vue_src((
            root / "frontend/src/views/user/MyOrders.vue"
        ))
        self.assertIn("去付款", orders)
        self.assertIn("/pay", orders)
        admin_orders = (
            root / "frontend/src/views/admin/OrdersAdmin.vue"
        ).read_text(encoding="utf-8")
        self.assertIn("ops-empty", admin_orders)
        self.assertIn("hasOrderOps", admin_orders)
        profile = vue_src((root / "frontend/src/views/Profile.vue"))
        self.assertIn("bizSectionTitle", profile)
        self.assertIn("店铺资料", profile)
        self.assertIn("showBuyerLoyalty", profile)
        self.assertNotIn("模拟充值", profile)
        loyalty_ctrl = (
            root
            / "backend/src/main/java/com/thesis/controller/LoyaltyController.java"
        ).read_text(encoding="utf-8")
        self.assertIn("商家与管理账号不可充值", loyalty_ctrl)
        browse = (
            root / "frontend/src/views/user/ArchiveBrowse.vue"
        ).read_text(encoding="utf-8")
        self.assertIn("onCategoryChange", browse)
        self.assertIn("showDetailBtn", browse)
        archive_admin = vue_src((
            root / "frontend/src/views/admin/ArchiveAdmin.vue"
        ))
        self.assertIn("shopName", archive_admin)
        reviews_ctrl = (
            root
            / "backend/src/main/java/com/thesis/controller/OrderReviewController.java"
        ).read_text(encoding="utf-8")
        self.assertIn("pageForMerchant", reviews_ctrl)
        self.assertIn("merchantOwnsReview", reviews_ctrl)
        reviews_store = (
            root
            / "backend/src/main/java/com/thesis/capability/OrderReviewStore.java"
        ).read_text(encoding="utf-8")
        self.assertIn("pageForMerchant", reviews_store)
        self.assertIn("确认收货后方可评价", reviews_store)
        favorites = (
            root / "frontend/src/views/user/MyFavorites.vue"
        ).read_text(encoding="utf-8")
        self.assertIn("shopLabel", favorites)
        strip = (
            root / "frontend/src/components/RecommendStrip.vue"
        ).read_text(encoding="utf-8")
        self.assertIn("shopLabel", strip)
        self.assertIn("待买家付款", admin_orders)

    def test_pending_content_blocks_display_actions(self) -> None:
        """待审不得置顶/用上下架冒充审核；后端须硬闸。"""
        root = Path(__file__).resolve().parents[2] / "skeletons" / "baseline"
        notice = (
            root / "backend/src/main/java/com/thesis/service/NoticeStore.java"
        ).read_text(encoding="utf-8")
        self.assertIn("assertCanPinForDisplay", notice)
        self.assertIn("待审核通过后才能置顶", notice)
        notices_admin = (
            root / "frontend/src/views/admin/NoticesAdmin.vue"
        ).read_text(encoding="utf-8")
        self.assertIn("canPinRow", notices_admin)
        self.assertIn("待审核通过后才能置顶", notices_admin)
        archive = (
            root
            / "backend/src/main/java/com/thesis/capability/ArchiveStore.java"
        ).read_text(encoding="utf-8")
        self.assertIn("仅待审核条目可通过审核上架", archive)
        self.assertIn('禁止 update 改写为 available', archive)
        self.assertIn('pending_review".equals(audit)', archive)
        archive_admin = vue_src((
            root / "frontend/src/views/admin/ArchiveAdmin.vue"
        ))
        self.assertIn("!isPendingReview(form)", archive_admin)
        ctrl = (
            root
            / "backend/src/main/java/com/thesis/controller/ArchiveController.java"
        ).read_text(encoding="utf-8")
        self.assertIn('payload.remove("status")', ctrl)
        for overlay in ("persistence-jpa", "persistence-mybatis"):
            o_notice = (
                Path(__file__).resolve().parents[2]
                / "skeletons"
                / "overlays"
                / overlay
                / "backend/src/main/java/com/thesis/service/NoticeStore.java"
            ).read_text(encoding="utf-8")
            self.assertIn("assertCanPinForDisplay", o_notice, msg=overlay)
            o_arch = (
                Path(__file__).resolve().parents[2]
                / "skeletons"
                / "overlays"
                / overlay
                / "backend/src/main/java/com/thesis/capability/ArchiveStore.java"
            ).read_text(encoding="utf-8")
            self.assertIn("仅待审核条目可通过审核上架", o_arch, msg=overlay)
            self.assertIn("pending_review\".equals(audit)", o_arch, msg=overlay)


class ShopMarketplaceUxGuardTests(unittest.TestCase):
    """多店答辩面：轨迹文案、库存按店、入驻审核态、明细可读、上架列不双真相。"""

    @property
    def root(self) -> Path:
        return Path(__file__).resolve().parents[2] / "skeletons" / "baseline"

    def test_logistics_trace_pickup_not_food_wording(self) -> None:
        order = (
            self.root
            / "backend/src/main/java/com/thesis/capability/OrderStore.java"
        ).read_text(encoding="utf-8")
        self.assertIn("confirmTraceAt", order)
        self.assertIn("pickupFoodStyle", order)
        self.assertIn("已备货", order)
        self.assertIn("待自提", order)
        self.assertIn("取货码", order)
        # 餐饮词仍保留给堂食分支，但不得在无条件自提里写死
        self.assertIn('nodes.add(traceNode(shipAt, "已出餐", tip))', order)
        for overlay in ("persistence-jpa", "persistence-mybatis"):
            o = (
                Path(__file__).resolve().parents[2]
                / "skeletons"
                / "overlays"
                / overlay
                / "backend/src/main/java/com/thesis/capability/OrderStore.java"
            ).read_text(encoding="utf-8")
            self.assertIn("confirmTraceAt", o, msg=overlay)
            self.assertIn("已备货", o, msg=overlay)

    def test_stock_by_category_owner_filter(self) -> None:
        archive = (
            self.root
            / "backend/src/main/java/com/thesis/capability/ArchiveStore.java"
        ).read_text(encoding="utf-8")
        self.assertIn("stockByCategory(int limit, String ownerUsername)", archive)
        self.assertIn("AND i.owner_username=?", archive)
        dash = (
            self.root
            / "backend/src/main/java/com/thesis/controller/TicketDashboardController.java"
        ).read_text(encoding="utf-8")
        self.assertIn("stockByCategory(8, stockOwner)", dash)
        self.assertIn("stockOwner", dash)

    def test_users_admin_pending_merchant_audit_mode(self) -> None:
        users = (
            self.root / "frontend/src/views/admin/UsersAdmin.vue"
        ).read_text(encoding="utf-8")
        self.assertIn("审核商家入驻", users)
        self.assertIn("isPendingMerchant", users)
        self.assertIn("auditMode", users)
        self.assertIn("approveFromDialog", users)
        self.assertIn("审核通过", users)

    def test_orders_admin_line_spacing(self) -> None:
        orders = (
            self.root / "frontend/src/views/admin/OrdersAdmin.vue"
        ).read_text(encoding="utf-8")
        self.assertIn("formatOrderLine", orders)
        self.assertIn("（¥${yuan}）", orders)
        self.assertNotIn("${x.title}×${x.qty}¥", orders)

    def test_orders_admin_role_leads_by_super(self) -> None:
        """R-TRADE-02：多店订单页按超管/商家挂 Admin vs Staff lead。"""
        orders = (
            self.root / "frontend/src/views/admin/OrdersAdmin.vue"
        ).read_text(encoding="utf-8")
        self.assertIn("ordersAdminLead", orders)
        self.assertIn("ordersStaffLead", orders)
        self.assertIn("page-lead", orders)
        self.assertIn("pageLead", orders)
        self.assertIn("superAdmin", orders)
        self.assertIn("labels.ordersAdminLead", orders)
        self.assertIn("labels.ordersStaffLead", orders)
        self.assertRegex(
            orders,
            r"if\s*\(\s*isSuper\.value\s*\)\s*return\s+adminLead",
        )
        self.assertRegex(
            orders,
            r"return\s+staffLead\s*\|\|\s*adminLead",
        )

    def test_archive_admin_shelf_status_not_duplicated(self) -> None:
        archive_admin = vue_src((
            self.root / "frontend/src/views/admin/ArchiveAdmin.vue"
        ))
        self.assertIn("showShelfCol", archive_admin)
        self.assertIn("softDelete && !publishReview && !showShelfCol", archive_admin)
        self.assertIn("是否在售", archive_admin)
        self.assertIn("shelfSwitchOn", archive_admin)


class ShopMarketplaceCommitmentScopeTests(unittest.TestCase):
    """单店/多店只看「承诺段」：研究现状里的对比句不算本课题承诺。"""

    _RESEARCH_STATUS_LINE = (
        "国内电商平台发展成熟。但综合平台面向全品类，健身用品仅作为其中一个子类；"
        "同时，综合平台面向多商家入驻，系统复杂度高，不适合作为单店经营者的轻量级解决方案。"
    )

    def _opening(self, feature_block: str) -> str:
        return (
            "一、课题名称\n"
            "基于 Spring Boot 与 Vue 的健身用品电商平台的设计与实现\n"
            "二、选题背景与意义\n"
            "健身用品消费需求持续增长，线上购买成为主要渠道之一。\n"
            "三、国内外研究现状\n"
            f"{self._RESEARCH_STATUS_LINE}\n"
            "四、研究内容与主要功能\n"
            "本系统采用前后端分离架构，分为用户端和管理员端两个角色。\n"
            f"{feature_block}\n"
        )

    def test_research_status_contrast_not_commitment(self) -> None:
        """单店承诺 + 现状里的「多商家入驻」对比句 → 仍按单店。"""
        text = self._opening(
            "4.1 用户功能模块\n（1）登录注册模块 用户注册、登录、退出。\n"
            "（2）商品模块 浏览搜索健身用品、加入购物车、查看评价。\n"
            "4.2 管理员功能模块\n（1）登录模块 管理员登录。\n"
            "（2）健身用品商品管理模块 全局商品信息增删改查。"
        )
        self.assertFalse(
            scan_shop_marketplace("健身用品电商平台", text),
            "研究现状里的对比句不得当成本课题承诺",
        )

    def test_commit_section_merchant_module_opens_marketplace(self) -> None:
        """功能段真的点名商家功能模块 → 开多店。"""
        text = self._opening(
            "4.1 用户功能模块\n（1）登录注册模块。\n"
            "4.2 商家功能模块划分为：登录注册模块、个人中心模块（店铺信息编辑）、健身用品管理模块。\n"
            "4.3 管理员功能模块\n（1）商家管理模块 审核商家入驻。"
        )
        self.assertTrue(scan_shop_marketplace("健身用品电商平台", text))

    def test_negated_commitment_is_not_marketplace(self) -> None:
        """功能段写「不做商家入驻」不算承诺。"""
        self.assertFalse(
            scan_shop_marketplace(
                "", "主要功能：商品浏览、购物车下单；本系统不做商家入驻与店铺管理。"
            )
        )

    def test_opening_align_ignores_research_status_mention(self) -> None:
        """开题缺口闸同样不看现状综述：单店材料不得被判缺「多商家入驻」。"""
        from app.bake.domain_schema import build_domain_schema
        from app.bake.features.opening_align import scan_opening_delivery_gaps

        single = self._opening(
            "4.1 用户功能模块\n（1）登录注册模块 用户注册、登录、退出。\n"
            "（2）商品模块 浏览搜索健身用品、加入购物车、查看评价。\n"
            "4.2 管理员功能模块\n（1）登录模块 管理员登录。"
        )
        schema = build_domain_schema("健身用品电商平台", "DOM-SHOP", proposal_text=single)
        gaps = scan_opening_delivery_gaps(
            {
                "domain": "DOM-SHOP",
                "title": "健身用品电商平台",
                "capabilities": list(schema.get("capabilities") or []),
                "schema": schema,
            },
            single,
        )
        self.assertNotIn("开题写了「多商家入驻」但实包未挂", gaps)

    def test_opening_align_still_sees_commit_section_merchant(self) -> None:
        """功能段真点名商家模块 → 缺口闸不再报缺，且实包确实开了多店。"""
        from app.bake.domain_schema import build_domain_schema
        from app.bake.features.opening_align import scan_opening_delivery_gaps

        multi = self._opening(
            "4.1 用户功能模块\n（1）登录注册模块。\n"
            "4.2 商家功能模块划分为：登录注册模块、个人中心模块（店铺信息编辑）、健身用品管理模块。\n"
            "4.3 管理员功能模块\n（1）商家管理模块 审核商家入驻。"
        )
        schema = build_domain_schema("健身用品电商平台", "DOM-SHOP", proposal_text=multi)
        self.assertTrue(schema.get("shopMarketplace"))
        gaps = scan_opening_delivery_gaps(
            {
                "domain": "DOM-SHOP",
                "title": "健身用品电商平台",
                "capabilities": list(schema.get("capabilities") or []),
                "schema": schema,
            },
            multi,
        )
        self.assertNotIn("开题写了「多商家入驻」但实包未挂", gaps)


if __name__ == "__main__":
    unittest.main()
