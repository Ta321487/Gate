"""用例图契约：数量、动词、include/extend 方向、菜单溯源、SVG/mdj、全域 builder。"""

from __future__ import annotations

import json
import re
import unittest

from app.bake.domain_schema import build_domain_schema
from app.bake.schema.templates import SCHEMA_BUILDERS
from app.bake.schema.usecases import (
    assert_usecase_invariants,
    export_staruml_mdj,
    layout_usecase,
    list_usecase_actors,
    render_usecase_svg,
    usecase_model,
)
from app.bake.schema.usecase_style import l1_count_bounds, resolve_usecase_style


def _has_extend(model: dict) -> bool:
    for uc in model.get("level1") or []:
        for k in uc.get("includes") or []:
            if isinstance(k, dict) and k.get("relation") == "extend":
                return True
    return False


class UsecaseContractTests(unittest.TestCase):
    def test_expand_manage_operation_golden(self) -> None:
        from app.bake.schema.usecase_build import expand_manage_operation

        expected = {
            "管理评价": ["管理评价"],
            "管理评价列表": ["管理评价列表"],
            "管理轮播图": ["管理轮播图"],
            "新增或编辑轮播图": ["添加轮播图", "修改轮播图"],
            "新增或编辑知识条目": ["添加知识条目", "修改知识条目"],
            "通过或驳回": ["通过或驳回"],
            "编辑或下架": ["编辑或下架"],
            "确认或拒绝": ["确认或拒绝"],
            "新增或编辑": ["添加", "修改"],
            "管理查看": ["查看"],
            "管理发送消息": ["发送消息"],
            "管理订单": ["管理订单"],
        }
        for label, want in expected.items():
            self.assertEqual(expand_manage_operation(label), want, label)

    def test_shop_user_five_l1_and_extend(self) -> None:
        schema = build_domain_schema("农产品电商系统", "DOM-SHOP")
        model = usecase_model(schema, actor="user", title_fallback="农产品电商")
        mn, mx, _ = l1_count_bounds()
        n = len(model["level1"])
        self.assertTrue(mn <= n <= mx, n)
        desc = model["description"]
        for i in range(1, n + 1):
            self.assertIn(f"（{i}）", desc)
        self.assertNotIn(f"（{n + 1}）", desc)
        self.assertTrue(_has_extend(model), "电商域用户侧应有 extend（如支付）")
        lay = layout_usecase(model)
        # 单列时一级/二级各 1 条竖线；双列（样例画法）允许左右各 1 条
        cols = 2 if lay.get("two_col") else 1
        self.assertLessEqual(len({round(n["cx"], 1) for n in lay["l1"]}), cols)
        self.assertLessEqual(len({round(n["cx"], 1) for n in lay["l2"]}), cols)
        if cols == 2:
            self.assertEqual(len({round(n["cx"], 1) for n in lay["l1"]}), 2)
            self.assertEqual(len({round(n["cx"], 1) for n in lay["l2"]}), 2)
        for e in lay["edges"]:
            if e["kind"] == "extend":
                self.assertEqual(e["label"], "<<extend>>")
                self.assertTrue(any(n["id"] == e["from"] for n in lay["l2"]))
            elif e["kind"] == "include":
                self.assertEqual(e["label"], "<<include>>")
                self.assertTrue(any(n["id"] == e["from"] for n in lay["l1"]))
        svg = render_usecase_svg(model)
        # SVG 文本节点会转义尖括号
        self.assertTrue(
            "<<include>>" in svg or "&lt;&lt;include&gt;&gt;" in svg,
            "SVG 缺 include 标注",
        )
        self.assertTrue(
            "<<extend>>" in svg or "&lt;&lt;extend&gt;&gt;" in svg,
            "SVG 缺 extend 标注",
        )
        self.assertIn("stroke-dasharray", svg)
        mdj = json.loads(export_staruml_mdj(model))
        blob = json.dumps(mdj, ensure_ascii=False)
        self.assertIn("UMLUseCase", blob)
        self.assertIn("UMLInclude", blob)
        self.assertIn("UMLExtend", blob)
        # 同宽椭圆视图
        views = []

        def walk(o):
            if isinstance(o, dict):
                if o.get("_type") == "UMLUseCaseView":
                    views.append(o)
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for x in o:
                    walk(x)

        walk(mdj)
        self.assertGreaterEqual(len(views), 5)
        widths = {int(v.get("width") or 0) for v in views}
        # 对齐样例画法：一级一档、二级明显小一号，只允许两档宽度
        self.assertLessEqual(len(widths), 2, widths)

    def test_verb_prefix_on_l2(self) -> None:
        from app.bake.schema.usecases import _VERB_PREFIX_RE

        schema = build_domain_schema("图书馆管理系统", "DOM-LIBRARY")
        for side in ("user", "admin"):
            model = usecase_model(schema, actor=side, title_fallback="图书馆")
            for uc in model["level1"]:
                for kid in uc["includes"]:
                    self.assertRegex(kid["label"], _VERB_PREFIX_RE)

    def test_no_invented_menu_keys(self) -> None:
        schema = build_domain_schema("酒店预订系统", "DOM-HOTEL")
        menus = schema.get("menus") or {}
        for side in ("user", "admin"):
            allowed = {
                str(m.get("key") or "")
                for m in (menus.get(side) or [])
                if isinstance(m, dict)
            }
            if side == "admin":
                allowed.add("dashboard")
            model = usecase_model(schema, actor=side, title_fallback="酒店")
            for uc in model["level1"]:
                for k in uc.get("menu_keys") or []:
                    self.assertIn(k, allowed, f"{side} L1 invented {k}")
                for kid in uc["includes"]:
                    for k in kid.get("menu_keys") or []:
                        self.assertIn(k, allowed, f"{side} L2 invented {k}")

    def test_staff_posts_listed_as_actors(self) -> None:
        schema = build_domain_schema("图书馆管理系统", "DOM-LIBRARY")
        actors = list_usecase_actors(schema)
        ids = [a["id"] for a in actors]
        self.assertIn("user", ids)
        self.assertIn("admin", ids)
        self.assertTrue(any(i.startswith("staff:") for i in ids), ids)
        # 馆员岗位可出图
        staff_id = next(i for i in ids if i.startswith("staff:"))
        model = usecase_model(schema, actor=staff_id, title_fallback="图书馆")
        mn, mx, _ = l1_count_bounds()
        self.assertTrue(mn <= len(model["level1"]) <= mx)
        self.assertEqual(model["actor"]["id"], staff_id)

    def test_no_pay_extend_on_admin_or_staff(self) -> None:
        """管理端/商家/馆员不得挂「进行支付」；标签不得叠字。"""
        for domain, title in (
            ("DOM-SHOP", "农产品电商"),
            ("DOM-FOOD", "餐饮"),
            ("DOM-HOTEL", "酒店"),
            ("DOM-LIBRARY", "图书馆"),
        ):
            schema = build_domain_schema(title, domain)
            for a in list_usecase_actors(schema):
                if a["id"] == "user":
                    continue
                model = usecase_model(schema, actor=a["id"], title_fallback=title)
                for uc in model["level1"]:
                    self.assertFalse(
                        re.match(r"^管理.+管理$", str(uc.get("label") or "")),
                        f"{domain}/{a['id']} L1 {uc.get('label')}",
                    )
                    for kid in uc.get("includes") or []:
                        self.assertNotEqual(
                            kid.get("label"),
                            "进行支付",
                            f"{domain}/{a['id']} 误挂支付 under {uc.get('label')}",
                        )
                        self.assertFalse(
                            re.match(r"^管理.+管理$", str(kid.get("label") or "")),
                            f"{domain}/{a['id']} L2 {kid.get('label')}",
                        )

    def test_user_pay_only_under_orderish_l1(self) -> None:
        schema = build_domain_schema("农产品电商系统", "DOM-SHOP")
        model = usecase_model(schema, actor="user", title_fallback="电商")
        pay_parents = []
        for uc in model["level1"]:
            for kid in uc.get("includes") or []:
                if kid.get("label") == "进行支付":
                    pay_parents.append(str(uc.get("label") or ""))
                    self.assertEqual(kid.get("relation"), "extend")
        # 若有支付扩展，父级不得是留言类
        for lab in pay_parents:
            self.assertNotIn("留言", lab)
            self.assertFalse(lab.startswith("提交留言"))

    def test_materials_first_shop_opening(self) -> None:
        """开题身份模块枚举应驱动一级用例，且非用户不得支付。"""
        opening = """
用户功能模块划分为：登录注册模块、个人中心模块【个人信息、收藏、收货地址】、商品模块【浏览搜索农产品、加入购物车】、活动模块【查看促销信息】、留言反馈模块、客服模块、评价模块、购物车【在线支付】、支付模块、订单模块、申请售后。
商家功能模块划分为：登录注册模块、个人中心模块、农产品管理模块、评价管理模块、订单管理模块、售后管理、客服模块、留言反馈模块、活动管理模块、数据分析。
管理员功能模块划分为：登录、用户管理模块、商家管理模块、评价管理模块、售后管理模块、订单管理模块、农产品商品管理模块、留言反馈模块、农产品分类模块、活动管理模块。
"""
        schema = build_domain_schema("农产品电商系统", "DOM-SHOP", proposal_text=opening)
        # 买家
        user = usecase_model(schema, actor="user", proposal_text=opening, title_fallback="电商")
        self.assertIn("功能结构图", user.get("source_note", ""))
        blobs = json.dumps(user, ensure_ascii=False)
        self.assertTrue(any(x in blobs for x in ("浏览商品", "商品", "购物车", "订单")))
        # 平台管理员
        admin = usecase_model(schema, actor="admin", proposal_text=opening, title_fallback="电商")
        for uc in admin["level1"]:
            for kid in uc["includes"]:
                self.assertNotEqual(kid.get("label"), "进行支付")
                self.assertFalse(re.match(r"^管理.+管理$", str(kid.get("label") or "")))
                from app.bake.schema.usecases import _VERB_PREFIX_RE

                self.assertRegex(str(kid.get("label") or ""), _VERB_PREFIX_RE)
        # 商家
        actors = list_usecase_actors(schema)
        merchant = next((a for a in actors if a["id"].startswith("staff:")), None)
        self.assertIsNotNone(merchant)
        m = usecase_model(schema, actor=merchant["id"], proposal_text=opening, title_fallback="电商")
        self.assertIn("功能结构图", m.get("source_note", ""))
        for uc in m["level1"]:
            for kid in uc["includes"]:
                self.assertNotEqual(kid.get("label"), "进行支付")

    def test_ai_assistant_not_archive_list_detail(self) -> None:
        """AI 问答不是档案：用例圈不写浏览列表 / 查看详情。"""
        from app.bake.features.ai_assistant import (
            attach_ai_assistant_menus,
            merge_ai_assistant_capabilities,
        )

        schema = build_domain_schema("农产品电商系统", "DOM-SHOP")
        attach_ai_assistant_menus(schema, "智能导购")
        user = usecase_model(schema, actor="user", title_fallback="电商")
        blob = json.dumps(user, ensure_ascii=False)
        self.assertNotIn("浏览AI助手列表", blob)
        self.assertNotIn("查看AI助手详情", blob)
        self.assertNotIn("查看AI助手列表", blob)
        self.assertIn("使用AI助手问答", blob)
        self.assertIn("输入问题并发送", blob)
        self.assertIn("检索知识条目并生成答复", blob)
        admin = usecase_model(schema, actor="admin", title_fallback="电商")
        ablob = json.dumps(admin, ensure_ascii=False)
        self.assertNotIn("AI知识库详情", ablob)
        self.assertNotIn("查看AI知识库详情", ablob)
        self.assertIn("维护AI知识库", ablob)
        self.assertIn("保存知识条目", ablob)

        opening = (
            "用户功能模块划分为：登录注册模块、个人中心模块、商品模块、"
            "AI助手模块、订单模块。"
            "管理员功能模块划分为：登录、用户管理模块、AI知识库模块、订单管理模块、商品管理模块。"
        )
        schema2 = build_domain_schema("农产品电商系统", "DOM-SHOP", proposal_text=opening)
        attach_ai_assistant_menus(schema2, opening)
        mused = usecase_model(
            schema2, actor="user", proposal_text=opening, title_fallback="电商"
        )
        mblob = json.dumps(mused, ensure_ascii=False)
        self.assertNotIn("浏览AI助手列表", mblob)
        self.assertNotIn("查看AI助手详情", mblob)
        self.assertIn("AI助手", mblob)
        self.assertIn("输入问题并发送", mblob)
        opening_silent = (
            "用户功能模块划分为：登录注册模块、个人中心模块、商品模块、订单模块。"
            "商家功能模块划分为：登录注册模块、个人中心模块、农产品管理模块、订单管理模块。"
            "管理员功能模块划分为：登录、用户管理模块、订单管理模块、商品管理模块。"
        )
        schema3 = build_domain_schema(
            "农产品电商系统", "DOM-SHOP", proposal_text=opening_silent
        )
        schema3["capabilities"] = merge_ai_assistant_capabilities(
            list(schema3.get("capabilities") or []), "智能导购", force=True
        )
        attach_ai_assistant_menus(schema3, "智能导购")
        admin_silent = usecase_model(
            schema3, actor="admin", proposal_text=opening_silent, title_fallback="电商"
        )
        self.assertIn("AI知识库", json.dumps(admin_silent, ensure_ascii=False))
        user_silent = usecase_model(
            schema3, actor="user", proposal_text=opening_silent, title_fallback="电商"
        )
        self.assertIn("AI助手", json.dumps(user_silent, ensure_ascii=False))
        shop = next(a for a in list_usecase_actors(schema3) if a["id"].startswith("staff:"))
        merch_silent = usecase_model(
            schema3, actor=shop["id"], proposal_text=opening_silent, title_fallback="电商"
        )
        self.assertNotIn("AI知识库", json.dumps(merch_silent, ensure_ascii=False))

    def test_scrub_hollow_and_decor_nouns(self) -> None:
        """开题虚尾/营销前缀：剥净后才进圈名（跨域通用，禁题名专线）。"""
        from app.bake.schema.usecases import _noun_stem, _polish_usecase_label, _scrub_usecase_noun

        self.assertEqual(_scrub_usecase_noun("个人中心汇总功能"), "个人中心")
        self.assertEqual(_scrub_usecase_noun("可视化选座购票"), "选座购票")
        self.assertEqual(_scrub_usecase_noun("互动评价"), "评价")
        self.assertEqual(_noun_stem("查看个人中心汇总功能"), "个人")
        self.assertNotIn("可视化", _polish_usecase_label("查看可视化选座购票详情"))
        self.assertNotIn("汇总", _polish_usecase_label("查看个人中心汇总功能"))

    def test_skin_noun_not_farm_or_cinema_on_other_faces(self) -> None:
        """健身用品不叫农产品；演艺完成态不叫已观影；票务不挂收货地址；购物车不铸详情。"""
        from app.bake.schema.sequence import build_sequence_diagram, list_sequence_candidates

        fang_opening = """
用户功能模块划分为：登录注册模块、商品模块、活动模块、购物车模块、订单模块。
商家功能模块划分为：登录注册模块、商品管理模块、订单管理模块、活动管理模块。
管理员功能模块划分为：登录模块、用户管理模块、商品管理模块、订单管理模块。
"""
        fang = build_domain_schema(
            "方木健身用品电商平台", "DOM-SHOP", proposal_text=fang_opening
        )
        for actor in list_usecase_actors(fang):
            blob = json.dumps(
                usecase_model(fang, actor=actor["id"], proposal_text=fang_opening, title_fallback="方木"),
                ensure_ascii=False,
            )
            self.assertNotIn("农产品", blob, actor["id"])
            self.assertNotIn("查看购物车详情", blob, actor["id"])
        user_blob = json.dumps(
            usecase_model(fang, actor="user", proposal_text=fang_opening, title_fallback="方木"),
            ensure_ascii=False,
        )
        self.assertIn("健身用品", user_blob)
        self.assertIn("结算下单", user_blob)
        cart_uc = next(
            uc
            for uc in usecase_model(
                fang, actor="user", proposal_text=fang_opening, title_fallback="方木"
            )["level1"]
            if "购物车" in str(uc.get("label") or "")
        )
        cart_labels = [str(k.get("label") or "") for k in cart_uc.get("includes") or []]
        self.assertNotIn("进行支付", cart_labels)

        tide_opening = (
            "用户功能模块划分为：登录注册模块、购物车模块、可视化选座购票模块、个人中心模块；"
            "主办方商家后台功能模块划分为：演出场次管理模块、订单核销管理模块；"
            "平台管理员后台功能模块划分为：用户管理模块、演出审核管理模块、全局订单管理模块。"
        )
        tide = build_domain_schema(
            "潮汐演艺票务销售网站", "DOM-CINEMA", proposal_text=tide_opening
        )
        user_keys = [str(m.get("key") or "") for m in (tide.get("menus") or {}).get("user") or []]
        self.assertNotIn("addresses", user_keys)
        states = ((tide.get("entities") or {}).get("order") or {}).get("states") or {}
        self.assertEqual(states.get("completed"), "已观演")
        cand = next(c for c in list_sequence_candidates(tide) if c.get("kind") == "my_orders")
        diagram = build_sequence_diagram(cand, tide, None, index=0)
        seq = " ".join(str(m.get("text") or "") for m in diagram["messages"])
        self.assertIn("已观演", seq)
        self.assertNotIn("已观影", seq)
        self.assertNotIn("收货地址", json.dumps(
            usecase_model(tide, actor="user", proposal_text=tide_opening, title_fallback="潮汐"),
            ensure_ascii=False,
        ))

    def test_shop_promo_approval_not_on_usecase(self) -> None:
        """商城开题写促销提报/审批时，用例图不得冒未交付审批流（收成活动价/活动内容）。"""
        from app.bake.schema.modules import honest_shop_promo_material_text
        from app.bake.schema.usecases import _polish_usecase_label, _scrub_material_seed

        self.assertEqual(honest_shop_promo_material_text("促销活动审批等"), "活动管理模块")
        self.assertEqual(_scrub_material_seed("促销活动提报"), "活动价窗口")
        self.assertEqual(_scrub_material_seed("促销活动审批"), "活动内容")
        self.assertNotIn("审批", _polish_usecase_label("管理促销活动审批"))
        self.assertNotIn("提报", _polish_usecase_label("管理促销活动提报"))

        opening = """
用户功能模块划分为：登录注册模块、商品模块、活动模块、购物车模块、订单模块。
商家功能模块划分为：登录注册模块、商品管理模块、订单管理模块、活动管理模块【促销活动提报、促销活动发布】。
管理员功能模块划分为：登录模块、用户管理模块、商品管理模块、活动管理模块【促销活动审批】、订单管理模块。
"""
        schema = build_domain_schema(
            "方木健身用品电商平台", "DOM-SHOP", proposal_text=opening
        )
        actors = list_usecase_actors(schema)
        merchant = next((a for a in actors if a["id"].startswith("staff:")), None)
        self.assertIsNotNone(merchant)
        for actor in ("admin", merchant["id"]):
            model = usecase_model(
                schema, actor=actor, proposal_text=opening, title_fallback="方木"
            )
            blob = json.dumps(model, ensure_ascii=False)
            for bad in ("促销活动提报", "促销活动审批", "管理促销活动审批", "管理促销活动提报"):
                self.assertNotIn(bad, blob, f"{actor}: {bad}")
            self.assertNotRegex(blob, r"促销.{0,6}审批")
            self.assertNotRegex(blob, r"促销.{0,6}提报")

    def test_fitness_shop_usecase_uses_archive_noun_not_farm(self) -> None:
        """商品模块跟档案名。健身用品不得写成农产品；购物车不挂详情和支付。"""
        opening = """
用户功能模块划分为：登录注册模块、商品模块、活动模块、购物车模块、订单模块。
商家功能模块划分为：登录注册模块、商品管理模块、订单管理模块、活动管理模块。
管理员功能模块划分为：登录模块、用户管理模块、商品管理模块、订单管理模块。
"""
        schema = build_domain_schema(
            "方木健身用品电商平台", "DOM-SHOP", proposal_text=opening
        )
        self.assertEqual(
            ((schema.get("entities") or {}).get("archive") or {}).get("label"),
            "健身用品",
        )
        for actor in ("admin", next(a["id"] for a in list_usecase_actors(schema) if a["id"].startswith("staff:"))):
            blob = json.dumps(
                usecase_model(schema, actor=actor, proposal_text=opening, title_fallback="方木"),
                ensure_ascii=False,
            )
            self.assertNotIn("农产品", blob)
            self.assertIn("健身用品", blob)
        user = usecase_model(schema, actor="user", proposal_text=opening, title_fallback="方木")
        ub = json.dumps(user, ensure_ascii=False)
        self.assertNotIn("农产品", ub)
        self.assertNotIn("查看购物车详情", ub)
        cart = next(uc for uc in user["level1"] if "购物车" in str(uc.get("label") or ""))
        labels = [str(k.get("label") or "") for k in cart.get("includes") or []]
        self.assertIn("结算下单", labels)
        self.assertNotIn("进行支付", labels)

    def test_performance_usecase_has_no_shipping_address(self) -> None:
        opening = (
            "用户功能模块划分为：登录注册模块、购物车模块、可视化选座购票模块、个人中心。"
            "主办方商家后台功能模块划分为：演出场次管理模块、订单核销管理模块。"
            "平台管理员后台功能模块划分为：用户管理模块、演出审核管理模块、全局订单管理模块。"
        )
        schema = build_domain_schema(
            "潮汐演艺票务销售网站", "DOM-CINEMA", proposal_text=opening
        )
        user_keys = [
            str(m.get("key") or "")
            for m in (schema.get("menus") or {}).get("user") or []
            if isinstance(m, dict)
        ]
        self.assertNotIn("addresses", user_keys)
        states = ((schema.get("entities") or {}).get("order") or {}).get("states") or {}
        self.assertEqual(states.get("completed"), "已观演")
        blob = json.dumps(
            usecase_model(schema, actor="user", proposal_text=opening, title_fallback="潮汐"),
            ensure_ascii=False,
        )
        self.assertNotIn("收货地址", blob)
        self.assertNotIn("已观影", blob)

    def test_cinema_user_l2_no_hollow_fluff(self) -> None:
        """演艺开题「可视化/汇总功能/互动评价」不得原样上用户用例二级。"""
        opening = (
            "用户功能模块划分为：登录注册模块、购物车模块、可视化选座购票模块、"
            "互动评价模块、个人中心汇总功能；"
            "主办方商家后台功能模块划分为：演出场次管理模块、场馆座位管理模块、"
            "订单核销管理模块、店铺订单统计模块、售后退票处理模块；"
            "平台管理员后台功能模块划分为：轮播图管理模块、用户管理模块、"
            "主办方商家管理模块、演出审核管理模块、全局订单管理模块、"
            "评价内容管理模块、公告管理模块。"
        )
        schema = build_domain_schema(
            "潮汐演艺票务销售网站", "DOM-CINEMA", proposal_text=opening
        )
        model = usecase_model(
            schema, actor="user", proposal_text=opening, title_fallback="潮汐演艺"
        )
        l2 = [
            str(k.get("label") or "")
            for uc in model["level1"]
            for k in uc.get("includes") or []
        ]
        for bad in ("汇总详情", "互动评价详情"):
            self.assertFalse(any(bad in x for x in l2), l2)
        self.assertTrue(any(uc["label"] == "可视化选座购票" for uc in model["level1"]))
        self.assertIn("查看个人资料", l2)
        # 一级跟功能结构图，不看菜单有没有这一项
        user_keys = {
            str(m.get("key") or "")
            for m in (schema.get("menus") or {}).get("user") or []
            if isinstance(m, dict)
        }
        if "order_reviews" in user_keys:
            self.assertTrue(any("评价" in uc["label"] for uc in model["level1"]))
        if "seat_shows" in user_keys or "cart" in user_keys:
            self.assertTrue(
                any(
                    any(t in uc["label"] for t in ("选座", "购票", "购物车"))
                    for uc in model["level1"]
                )
            )
        review_detail = [
            str(k.get("label") or "")
            for uc in model["level1"]
            for k in uc.get("includes") or []
            if "评价" in str(k.get("label") or "") and str(k.get("label") or "").endswith("详情")
        ]
        self.assertLessEqual(len(review_detail), 1, review_detail)
        assert_usecase_invariants(model, schema=schema, actor="user")

    def test_cinema_admin_bare_manage_splits_from_flow(self) -> None:
        """有菜单的光杆「管理」按流程台拆；演出审核无页面保持一条。"""
        opening = (
            "用户功能模块划分为：登录注册模块、购物车模块；"
            "平台管理员后台功能模块划分为：演艺类别管理模块、主办方商家管理模块、"
            "演出审核管理模块、评价内容管理模块。"
        )
        schema = build_domain_schema(
            "潮汐演艺票务销售网站", "DOM-CINEMA", proposal_text=opening
        )
        admin = usecase_model(
            schema, actor="admin", proposal_text=opening, title_fallback="潮汐演艺"
        )
        kids = {
            str(uc.get("label") or ""): [
                str(k.get("label") or "") for k in uc.get("includes") or []
            ]
            for uc in admin["level1"]
        }
        cat = next((v for k, v in kids.items() if "类别" in k), None)
        self.assertIsNotNone(cat, kids)
        self.assertNotEqual(cat, ["管理演艺类别"])
        self.assertGreaterEqual(len(cat or []), 2)
        audit = next((v for k, v in kids.items() if "审核" in k), None)
        self.assertEqual(audit, ["管理演出审核"])

    def test_cinema_houtai_enum_admin_not_merchant_body(self) -> None:
        """「主办方商家后台 / 平台管理员后台」并存时，管理员用例不得吃进主办方场次核销枚举。"""
        opening = (
            "用户功能模块划分为：登录注册模块、购物车模块、可视化选座购票模块、"
            "互动评价模块、个人中心汇总功能；"
            "主办方商家后台功能模块划分为：演出场次管理模块、场馆座位管理模块、"
            "订单核销管理模块、店铺订单统计模块、售后退票处理模块；"
            "平台管理员后台功能模块划分为：轮播图管理模块、用户管理模块、"
            "主办方商家管理模块、演出审核管理模块、全局订单管理模块、"
            "评价内容管理模块、公告管理模块。"
        )
        schema = build_domain_schema(
            "潮汐演艺票务销售网站", "DOM-CINEMA", proposal_text=opening
        )
        self.assertEqual(
            (schema.get("labels") or {}).get("guestbookAdminPageLead"),
            "查看并回复观众与主办方留言。",
        )
        admin = usecase_model(
            schema, actor="admin", proposal_text=opening, title_fallback="潮汐演艺"
        )
        self.assertIn("功能结构图", admin.get("source_note", ""))
        self.assertIn("平台管理员", admin.get("source_note", ""))
        blob = json.dumps(admin, ensure_ascii=False)
        self.assertNotIn("订单核销", blob)
        self.assertNotIn("店铺订单统计", blob)
        self.assertNotIn("场馆座位", blob)
        admin_labs = [uc["label"] for uc in admin["level1"]]
        self.assertIn("公告管理", admin_labs)
        self.assertNotIn("管理活动", admin_labs)
        # 管理员段应能露出审核/用户/公告等材料名（经润色后仍含词干）
        self.assertTrue(
            any(
                t in blob
                for t in ("审核", "用户", "公告", "轮播", "广告", "评价", "订单")
            ),
            msg=blob[:800],
        )
        actors = list_usecase_actors(schema)
        merchant = next((a for a in actors if a["id"].startswith("staff:")), None)
        self.assertIsNotNone(merchant)
        merch = usecase_model(
            schema,
            actor=merchant["id"],
            proposal_text=opening,
            title_fallback="潮汐演艺",
        )
        # 商家侧应吃到主办方材料段，而非管理员轮播段
        self.assertIn("功能结构图", merch.get("source_note", ""))
        mnote = merch.get("source_note", "")
        self.assertTrue(
            any(t in mnote for t in ("主办", "商家")),
            msg=mnote,
        )

    def test_cinema_admin_banner_not_hollow_merchant_not_user(self) -> None:
        """轮播图不画「查看轮播图管理」；主办方叶子不跟用户管理抄同一套。"""
        opening = (
            "用户功能模块划分为：登录注册模块、购物车模块；"
            "平台管理员后台功能模块划分为：轮播图管理模块、用户管理模块、"
            "主办方商家管理模块、演出审核管理模块。"
        )
        schema = build_domain_schema(
            "潮汐演艺票务销售网站", "DOM-CINEMA", proposal_text=opening
        )
        from app.bake.features.msg_crosscut import apply_msg_crosscut_to_spec

        schema = apply_msg_crosscut_to_spec({"schema": schema}, opening)["schema"]
        admin = usecase_model(
            schema, actor="admin", proposal_text=opening, title_fallback="潮汐演艺"
        )
        kids = {
            str(uc.get("label") or ""): [
                str(k.get("label") or "") for k in uc.get("includes") or []
            ]
            for uc in admin["level1"]
        }
        banner = next((v for k, v in kids.items() if "轮播" in k), None)
        self.assertIsNotNone(banner, kids)
        self.assertGreaterEqual(len(banner or []), 2)
        self.assertNotIn("查看轮播图管理", banner)
        user = next((v for k, v in kids.items() if k == "用户管理" or k.startswith("用户")), None)
        host = next((v for k, v in kids.items() if "主办" in k or "商家" in k), None)
        self.assertIsNotNone(user, kids)
        self.assertIsNotNone(host, kids)
        self.assertNotEqual(user, host)
        self.assertFalse(any("用户" in op for op in (host or [])))

    def test_materials_l1_matches_function_figure(self) -> None:
        """用例图一级与功能结构图模块名相同，不按菜单删补。"""
        opening = (
            "用户功能模块划分为：登录注册模块、首页展示模块、用户模块、演出项目模块、"
            "购物车模块、支付与电子票模块、订单与售后退票模块、可视化选座购票模块、"
            "互动评价模块、个人中心汇总功能；"
            "主办方商家后台功能模块划分为：演出场次管理模块、场馆座位管理模块、"
            "订单核销管理模块、店铺订单统计模块、售后退票处理模块；"
            "平台管理员后台功能模块划分为：轮播图管理模块、用户管理模块、"
            "主办方商家管理模块、演出审核管理模块、全局订单管理模块、"
            "评价内容管理模块、公告管理模块。"
        )
        schema = build_domain_schema(
            "潮汐演艺票务销售网站", "DOM-CINEMA", proposal_text=opening
        )
        from app.bake.schema.modules import module_model

        user = usecase_model(
            schema, actor="user", proposal_text=opening, title_fallback="潮汐演艺"
        )
        fig = module_model(schema, proposal_text=opening, layout="identity")
        boxes = {
            c["label"]: [k["label"] for k in c.get("children") or []]
            for c in fig["root"]["children"]
        }
        labs = [uc["label"] for uc in user["level1"]]
        self.assertEqual(labs, boxes["用户"])
        self.assertIn("首页展示", labs)
        self.assertIn("演出项目", labs)
        self.assertIn("功能结构图", user.get("source_note") or "")
        from app.bake.schema.diagram_rubric import audit_usecase_rubric

        self.assertEqual(audit_usecase_rubric(user), [])

    def test_materials_dedupe_pay_into_cart_and_user_module_as_profile(self) -> None:
        """潮汐型清单：支付与电子票单独成圈；裸「用户」不画成「查看用户」。"""
        opening = (
            "用户功能模块划分为：登录注册模块、首页展示模块、用户模块、演出项目模块、"
            "购物车模块、支付与电子票模块、订单与售后退票模块、可视化选座购票模块、"
            "互动评价模块、个人中心汇总功能；"
            "主办方商家后台功能模块划分为：演出场次管理模块、场馆座位管理模块、"
            "订单核销管理模块、店铺订单统计模块、售后退票处理模块；"
            "平台管理员后台功能模块划分为：轮播图管理模块、用户管理模块、"
            "主办方商家管理模块、演出审核管理模块、全局订单管理模块、"
            "评价内容管理模块、公告管理模块。"
        )
        schema = build_domain_schema(
            "潮汐演艺票务销售网站", "DOM-CINEMA", proposal_text=opening
        )
        user = usecase_model(
            schema, actor="user", proposal_text=opening, title_fallback="潮汐演艺"
        )
        from app.bake.schema.modules import module_model

        labs = [uc["label"] for uc in user["level1"]]
        fig = module_model(schema, proposal_text=opening, layout="identity")
        boxes = {
            c["label"]: [k["label"] for k in c.get("children") or []]
            for c in fig["root"]["children"]
        }
        self.assertEqual(labs, boxes["用户"])
        self.assertIn("购物车", labs)
        self.assertIn("支付与电子票", labs)
        self.assertNotIn("查看用户", labs)
        self.assertNotIn("用户", labs)
        self.assertEqual(len(labs), len(set(labs)), labs)
        assert_usecase_invariants(user, schema=schema, actor="user")

        actors = list_usecase_actors(schema)
        merchant = next((a for a in actors if a["id"].startswith("staff:")), None)
        self.assertIsNotNone(merchant)
        merch = usecase_model(
            schema,
            actor=merchant["id"],
            proposal_text=opening,
            title_fallback="潮汐演艺",
        )
        mlabs = [uc["label"] for uc in merch["level1"]]
        self.assertEqual(mlabs, boxes["主办方商家"])
        self.assertIn("订单核销管理", mlabs)
        self.assertIn("店铺订单统计", mlabs)
        self.assertEqual(len(mlabs), len(set(mlabs)), mlabs)
        assert_usecase_invariants(merch, schema=schema, actor=merchant["id"])

    def test_l2_drops_proposal_etc(self) -> None:
        """开题「节日优惠等公告信息」不得原样进二级，否则质检当开题语气词并挡住下载。"""
        from app.bake.schema.usecases import _label_from_material_seed

        lab = _label_from_material_seed("节日优惠等公告信息", side="user", parent="活动模块")
        self.assertNotIn("等", lab)
        self.assertTrue(lab.startswith("查看"))
        self.assertIn("公告", lab)
        opening = (
            "用户功能模块划分为：登录注册模块、个人中心模块【个人信息、收藏、收货地址】、"
            "商品模块【浏览搜索农产品、加入购物车】、活动模块【查看促销信息、节日优惠等公告信息】、"
            "留言反馈模块、客服模块、评价模块、购物车【在线支付】、支付模块、订单模块、申请售后。"
        )
        schema = build_domain_schema("农产品电商系统", "DOM-SHOP", proposal_text=opening)
        model = usecase_model(schema, actor="user", proposal_text=opening, title_fallback="电商")
        for uc in model["level1"]:
            for kid in uc.get("includes") or []:
                self.assertNotIn("等", str(kid.get("label") or ""), kid)
        assert_usecase_invariants(model, schema=schema, actor="user")

    def test_customer_hard_constraints(self) -> None:
        """客户硬约束：同尺寸竖线、include、图文序号一一对应、段落、二级动词。"""
        style = resolve_usecase_style()
        mn, mx, _ = l1_count_bounds(style)
        schema = build_domain_schema("图书馆管理系统", "DOM-LIBRARY")
        model = usecase_model(schema, actor="user", title_fallback="图书馆")
        n_l1 = len(model["level1"])
        self.assertTrue(mn <= n_l1 <= mx)
        desc = model["description"]
        self.assertNotIn("\n", desc.strip())
        # 序号与图上一级一一对应（样例论文到（5）则 5 圈；不是写死永远 5）
        for i in range(1, n_l1 + 1):
            self.assertEqual(desc.count(f"（{i}）"), 1)
        self.assertNotIn(f"（{n_l1 + 1}）", desc)
        lay = layout_usecase(model)
        # 单列时一级/二级各 1 条竖线；双列（样例画法）允许左右各 1 条
        cols = 2 if lay.get("two_col") else 1
        self.assertLessEqual(len({round(n["cx"], 1) for n in lay["l1"]}), cols)
        self.assertLessEqual(len({round(n["cx"], 1) for n in lay["l2"]}), cols)
        if cols == 2:
            self.assertEqual(len({round(n["cx"], 1) for n in lay["l1"]}), 2)
            self.assertEqual(len({round(n["cx"], 1) for n in lay["l2"]}), 2)
        self.assertTrue(len({round(n["w"], 1) for n in lay["l1"]}) == 1)
        self.assertTrue(len({round(n["w"], 1) for n in lay["l2"]}) == 1)
        self.assertLessEqual(max(n["w"] for n in lay["l2"]), max(n["w"] for n in lay["l1"]))
        self.assertTrue(any(e["kind"] == "include" and e["label"] == "<<include>>" for e in lay["edges"]))
        for uc in model["level1"]:
            self.assertNotIn("综合功能", uc["label"])
            self.assertNotIn("综合业务", uc["label"])
            self.assertTrue(any(k.get("relation") == "include" for k in uc["includes"]))
            for kid in uc["includes"]:
                from app.bake.schema.usecases import _VERB_PREFIX_RE

                self.assertRegex(kid["label"], _VERB_PREFIX_RE)
        self.assertEqual(model.get("style", {}).get("id"), style["id"])

    def test_no_shell_composite_l1_labels(self) -> None:
        """合并凑满一级时禁止「使用综合功能/办理综合业务」空壳名。"""
        opening = """
用户功能模块划分为：登录注册模块、个人中心模块【个人信息、收藏、收货地址】、商品模块【浏览搜索农产品、加入购物车】、活动模块【查看促销信息】、留言反馈模块、客服模块、评价模块、购物车【在线支付】、支付模块、订单模块、申请售后。
商家功能模块划分为：登录注册模块、个人中心模块、农产品管理模块、评价管理模块、订单管理模块、售后管理、客服模块、留言反馈模块、活动管理模块、数据分析。
管理员功能模块划分为：登录、用户管理模块、商家管理模块、评价管理模块、售后管理模块、订单管理模块、农产品商品管理模块、留言反馈模块、农产品分类模块、活动管理模块。
"""
        schema = build_domain_schema("农产品电商系统", "DOM-SHOP", proposal_text=opening)
        for a in list_usecase_actors(schema):
            m = usecase_model(schema, actor=a["id"], proposal_text=opening, title_fallback="电商")
            blob = json.dumps(m, ensure_ascii=False)
            self.assertNotIn("综合功能", blob, a["id"])
            self.assertNotIn("综合业务", blob, a["id"])
            mn, mx, _ = l1_count_bounds()
            n = len(m["level1"])
            self.assertTrue(mn <= n <= mx, f"{a['id']} n={n}")
            self.assertEqual(m["description"].count("（"), n)

    def test_all_schema_builders(self) -> None:
        fails: list[str] = []
        for domain in sorted(SCHEMA_BUILDERS.keys()):
            try:
                schema = build_domain_schema(domain.replace("DOM-", "") + "系统", domain)
                actors = list_usecase_actors(schema)
                self.assertTrue(actors, domain)
                for a in actors:
                    model = usecase_model(schema, actor=a["id"], title_fallback=domain)
                    assert_usecase_invariants(model, schema=schema, actor=a["id"])
                    svg = render_usecase_svg(model)
                    self.assertIn("ellipse", svg)
                    json.loads(export_staruml_mdj(model))
            except Exception as e:
                fails.append(f"{domain}: {e}")
        self.assertFalse(fails, "\n".join(fails[:20]))


if __name__ == "__main__":
    unittest.main()
