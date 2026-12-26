"""功能模块图：默认按身份（材料功能清单）；按业务保留；细节可展开。"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from app.bake.schema.modules import (
    _ALIGNED_LEAF_NOTE,
    _MATERIAL_WEAK_NOTE,
    _SCHEMA_LEAF_NOTE,
    apply_proposal_hints,
    attach_module_label_gate,
    audit_module_model,
    module_figures,
    module_model,
    parse_identity_modules,
    render_module_svg,
    sanitize_module_label_patch,
)


_SHOP_ENUM = """
用户功能模块划分为：登录注册模块、个人中心模块【个人信息（头像、昵
称、联系方式、修改密码等）、收藏、收货地址】、商品模块【浏览搜索农
产品、查看农产品详情（产地、采摘时间、商品规格、价格、简介、图
片）、收藏、加入购物车、查看评价】、活动模块【查看促销信息、节日优
惠等公告信息】、留言反馈模块（与管理员沟通)、客服模块（与商家在线
沟通)、评价模块【查看其他用户对此商品的评价、确认收货后可发表评
价】、购物车【商品数量增减、删除商品、价格计算、在线支付】、支付模
块（可做到在线支付，选择支付宝、微信输入密码支付，假的就行）、订单
模块【查看订单状态(待发货、已发货、已完成、已取消)】、申请售后
【退货申请】。
商家功能模块划分为：登录注册模块、个人中心模块【店铺信息编辑（店铺
名称、简介、联系方式、修改密码)】、农产品管理模块（农产品商品新
增、上下架、信息编辑、查看库存以及库存预警等)、评价管理模块（查看
或回复用户评价)、订单管理模块(修改或查看订单状态(待付款、待发
货、已发货、运输中、已签收、已完成、已取消)、发货操作等)、售后管
理【退货审核】、客服模块（与用户在线沟通)、留言反馈模块（与管理员
沟通)、活动管理模块（添加促销信息、添加新品公告）、数据分析（查看
店铺销售总额、每日/每月销量、商品销量排行、库存数据统计、订单数据
统计、热销商品分析)。
管理员功能模块划分为：登录、用户管理模块、商家管理模块、评价管理模
块【查看全部用户评价，删除】、售后管理模块【查看全平台售后工单，拥
有最高权限】、订单管理模块【查看全平台所有订单状态，拥有最高权
限】、农产品商品管理模块【全局商品信息增删改查、最高权限审核商品内
容与图片，违规商品强制下架】、留言反馈模块【分别与用户和商家沟
通】、农产品分类模块、活动管理模块（审核商家添加的促销、新品公告等
信息)。
"""


class ModuleDiagramTests(unittest.TestCase):
    def _schema(self, stem: str) -> dict:
        path = Path(__file__).resolve().parents[0] / "golden" / "schema" / f"{stem}.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def _shop_schema(self) -> dict:
        return self._schema("DOM-SHOP")

    def _walk_labels(self, model: dict) -> list[str]:
        labels: list[str] = []

        def walk(n: dict) -> None:
            labels.append(str(n.get("label") or ""))
            for c in n.get("children") or []:
                if isinstance(c, dict):
                    walk(c)

        walk(model["root"])
        return labels

    def test_parse_division_without_wei_and_chapter_glue(self) -> None:
        """样例腔「功能模块划分：」+ 章头粘连不得抽空或把「（二）主要功能」当身份。"""
        text = (
            "（二）主要功能\n"
            "读者功能模块划分：\n"
            "登录注册与个人中心模块【注册登录】、馆藏检索模块【书名检索】、"
            "借阅模块【提交申请】。\n"
            "图书馆管理人员功能模块划分：\n"
            "登录模块、图书管理模块、借阅审核模块。"
        )
        secs = parse_identity_modules(text)
        labs = [s["label"] for s in secs]
        self.assertEqual(labs, ["读者", "图书馆管理人员"])
        self.assertTrue(all("主要功能" not in x for x in labs))
        reader = [m["label"] for m in secs[0]["modules"]]
        self.assertIn("登录注册与个人中心模块", reader)
        self.assertIn("馆藏检索模块", reader)

    def test_parse_fenwei_and_include_variants(self) -> None:
        """分为 / 主要包括 等常见段头须能抽身份。"""
        text = (
            "买家功能模块分为：浏览模块、下单模块。"
            "店长主要包含：商品管理模块以及订单管理模块。"
        )
        secs = parse_identity_modules(text)
        labs = [s["label"] for s in secs]
        self.assertIn("买家", labs)
        self.assertIn("店长", labs)

    def test_material_weak_warning_when_enum_unparsed(self) -> None:
        """无身份的「系统功能模块划分为」抽空，不拿菜单顶上。"""
        schema = self._shop_schema()
        text = "系统功能模块划分为：登录注册模块、商品模块、订单模块。"
        model = module_model(schema, proposal_text=text, layout="identity")
        self.assertEqual(model.get("leaf_source"), "materials")
        self.assertFalse((model.get("root") or {}).get("children"))
        warns = model.get("parse_warnings") or []
        self.assertTrue(warns)
        self.assertIn("不画功能结构图", (model.get("leaf_source_note") or ""))

    def test_parse_shop_identity_enum(self) -> None:
        secs = parse_identity_modules(_SHOP_ENUM)
        labs = [s["label"] for s in secs]
        self.assertEqual(labs, ["用户", "商家", "管理员"])
        user_mods = [m["label"] for m in secs[0]["modules"]]
        self.assertIn("登录注册模块", user_mods)
        self.assertIn("商品模块", user_mods)
        self.assertIn("购物车", user_mods)
        self.assertIn("申请售后", user_mods)
        # 【】细节进 details，不进一级名
        goods = next(m for m in secs[0]["modules"] if m["label"] == "商品模块")
        self.assertTrue(goods["details"])
        self.assertTrue(any("浏览" in d or "详情" in d for d in goods["details"]))

    def test_parse_stops_before_methodology(self) -> None:
        text = (
            _SHOP_ENUM
            + "2.1.2文献研究法在前期准备阶段，主要通过文献研究法通过阅读大量关于农产品销售"
            "SpringBoot框架、Vue框架以及MySQL数据库相关的Android技术的文献资料。"
        )
        secs = parse_identity_modules(text)
        self.assertEqual([s["label"] for s in secs], ["用户", "商家", "管理员"])
        admin_labs = [m["label"] for m in secs[2]["modules"]]
        self.assertLessEqual(len(admin_labs), 12)
        self.assertNotIn("SpringBoot框架", admin_labs)
        blob = " ".join(admin_labs)
        self.assertNotIn("文献研究", blob)
        self.assertIn("活动管理模块", admin_labs)

    def test_parse_taskbook_no_colon_and_conjunction(self) -> None:
        """任务书常无「：」、末项用「以及/及」；不得把管理员段灌进商家叶子。"""
        text = (
            "用户的功能模块划分为用户登录注册模块、个人中心模块、商品信息模块、"
            "活动模块、购物车与在线支付模块、订单管理模块、售后模块、"
            "在线客服模块及留言反馈模块；"
            "商家的功能模块划分为：登录注册模块、店铺个人中心模块、"
            "健身用品管理模块、订单管理模块、售后管理模块、评价管理模块、"
            "活动管理模块、在线客服模块、留言反馈模块以及数据分析模块；"
            "管理员的功能模块划分为管理员登录模块、用户与商家账号管理模块、"
            "健身用品分类管理模块、全局健身用品管理模块、活动管理模块、"
            "全平台订单监控模块、全平台售后仲裁处理模块、"
            "评价监管模块以及留言反馈沟通模块。"
        )
        secs = parse_identity_modules(text)
        self.assertEqual([s["label"] for s in secs], ["用户", "商家", "管理员"])
        user_labs = [m["label"] for m in secs[0]["modules"]]
        merch_labs = [m["label"] for m in secs[1]["modules"]]
        admin_labs = [m["label"] for m in secs[2]["modules"]]
        self.assertIn("留言反馈模块", user_labs)
        self.assertIn("在线客服模块", user_labs)
        # 单元内部「与」保留：购物车与在线支付模块
        self.assertIn("购物车与在线支付模块", user_labs)
        self.assertIn("留言反馈模块", merch_labs)
        self.assertIn("数据分析模块", merch_labs)
        self.assertNotIn("留言反馈模块以及数据分析模块", merch_labs)
        self.assertTrue(all("划分为" not in x for x in merch_labs))
        self.assertNotIn("管理员登录模块", merch_labs)
        self.assertNotIn("全平台订单监控模块", merch_labs)
        self.assertIn("管理员登录模块", admin_labs)
        self.assertIn("全平台订单监控模块", admin_labs)
        self.assertIn("评价监管模块", admin_labs)
        self.assertIn("留言反馈沟通模块", admin_labs)
        self.assertNotIn("评价监管模块以及留言反馈沟通模块", admin_labs)

    def test_parse_module_unit_soft_joins_variants(self) -> None:
        """认「××模块」收束；中间换以及/和/与/还有/逗号都能切，括号内叙述不切。"""
        text = (
            "用户功能模块划分为："
            "登录注册模块，个人中心模块【头像、昵称和联系方式】、"
            "商品模块（浏览以及收藏)、订单模块和售后模块与客服模块还有留言模块。"
        )
        secs = parse_identity_modules(text)
        self.assertEqual([s["label"] for s in secs], ["用户"])
        labs = [m["label"] for m in secs[0]["modules"]]
        self.assertEqual(
            labs,
            [
                "登录注册模块",
                "个人中心模块",
                "商品模块",
                "订单模块",
                "售后模块",
                "客服模块",
                "留言模块",
            ],
        )
        center = next(m for m in secs[0]["modules"] if m["label"] == "个人中心模块")
        self.assertTrue(any("和" in d for d in center["details"]))
        goods = next(m for m in secs[0]["modules"] if m["label"] == "商品模块")
        self.assertTrue(any("以及" in d for d in goods["details"]))

    def test_fangmu_identity_human_short_labels(self) -> None:
        """进图短签：去角色前缀、去「模块」；禁止粘句；不发明未交付叶子。"""
        from app.bake.domain_schema import build_domain_schema

        text = (
            "用户的功能模块划分为用户登录注册模块、个人中心模块、商品信息模块、"
            "活动模块、购物车与在线支付模块、订单管理模块、售后模块、"
            "在线客服模块及留言反馈模块；"
            "商家的功能模块划分为：登录注册模块、店铺个人中心模块、"
            "健身用品管理模块、订单管理模块、售后管理模块、评价管理模块、"
            "活动管理模块、在线客服模块、留言反馈模块以及数据分析模块；"
            "管理员的功能模块划分为管理员登录模块、用户与商家账号管理模块、"
            "健身用品分类管理模块、全局健身用品管理模块、活动管理模块、"
            "全平台订单监控模块、全平台售后仲裁处理模块、"
            "评价监管模块以及留言反馈沟通模块。"
            "\n本平台支持多商家入驻，商家端可上架健身用品并处理订单。"
        )
        schema = build_domain_schema(
            "方木健身用品电商平台的设计与实现",
            "DOM-SHOP",
            proposal_text=text,
        )
        model = module_model(schema, proposal_text=text, layout="identity")
        blob = " ".join(self._walk_labels(model))
        self.assertNotIn("模块", blob)
        self.assertNotIn("划分为", blob)
        self.assertNotIn("以及", blob)
        branches = {c["label"]: c for c in model["root"]["children"]}
        self.assertIn("商家", branches)
        self.assertNotIn("商城主管", branches)
        admin_key = next(k for k in branches if "管理" in k)
        admin_labs = [c["label"] for c in branches[admin_key]["children"]]
        self.assertIn("管理员登录", admin_labs)
        self.assertIn("评价监管", admin_labs)
        self.assertIn("留言反馈沟通", admin_labs)
        # 未切开粘句不得进图
        self.assertFalse(any("评价监管" in x and "留言" in x for x in admin_labs))
        merch_labs = [c["label"] for c in branches["商家"]["children"]]
        self.assertNotIn("超级管理员端功能涉及系统后台登录", merch_labs)
        self.assertTrue(all("涉及" not in x for x in merch_labs))

    def test_detail_covers_menu_no_pad_twin(self) -> None:
        """开题细节已写「广告位」时，不得再 menu_pad 出并列「广告位」叶。"""
        from app.bake.schema.modules import _align_material_modules_to_menus

        aligned = _align_material_modules_to_menus(
            [
                {"label": "登录模块", "details": []},
                {"label": "农产品管理模块", "details": ["广告位"]},
            ],
            side="admin",
            menus=[
                {"key": "archive", "label": "农产品管理"},
                {"key": "banners", "label": "广告位"},
            ],
            role_lab="管理员",
        )
        labs = [m["label"] for m in aligned]
        self.assertEqual(labs.count("广告位"), 0, labs)
        farm = next(m for m in aligned if "农产品" in m["label"])
        self.assertIn("广告位", farm.get("details") or [])

    def test_detail_near_menu_label_no_pad_twin(self) -> None:
        """开题细节与菜单名共享词干时，不得再 pad 出第二支（不维护异名词表）。"""
        from app.bake.schema.modules import _align_material_modules_to_menus

        aligned = _align_material_modules_to_menus(
            [
                {"label": "登录模块", "details": []},
                {"label": "农产品管理模块", "details": ["广告槽"]},
            ],
            side="admin",
            menus=[
                {"key": "archive", "label": "农产品管理"},
                {"key": "banners", "label": "广告位"},
            ],
            role_lab="管理员",
        )
        labs = [m["label"] for m in aligned]
        self.assertNotIn("广告位", labs, labs)
        self.assertTrue(any("农产品" in x for x in labs), labs)

    def test_prose_with_login_not_auth_leaf(self) -> None:
        """含「登录」的散文不得因认证旁路进图。"""
        from app.bake.schema.modules import (
            _is_auth_module_label,
            _is_prose_module_label,
            _align_material_modules_to_menus,
        )

        junk = "超级管理员端功能涉及系统后台登录"
        self.assertTrue(_is_prose_module_label(junk))
        self.assertFalse(_is_auth_module_label(junk))
        aligned = _align_material_modules_to_menus(
            [
                {"label": junk, "details": []},
                {"label": "促销活动审批等", "details": []},
                {"label": "登录注册模块", "details": []},
                {"label": "订单管理模块", "details": []},
            ],
            side="admin",
            menus=[
                {"key": "orders", "label": "订单管理"},
                {"key": "archive", "label": "商品管理"},
                {"key": "content", "label": "活动管理"},
            ],
            role_lab="管理员",
        )
        labs = [m["label"] for m in aligned]
        self.assertNotIn(junk, labs)
        self.assertTrue(all("涉及" not in x and not x.endswith("等") for x in labs))
        self.assertIn("登录注册", labs)
        self.assertIn("订单管理", labs)
        # 「促销活动审批等」应收成活动管理，不得原样进图
        self.assertTrue(all("审批" not in x for x in labs), labs)
        self.assertTrue(any("活动" in x for x in labs), labs)

    def test_layout_wraps_when_many_children(self) -> None:
        """子节点 >8：多行排布，总宽不超过单行 8 叶的量级。"""
        from app.bake.schema.modules import _MAX_KIDS_PER_ROW, _subtree_width

        kids = [
            {"id": f"m{i}", "label": "短", "orient": "v", "source": "t"}
            for i in range(_MAX_KIDS_PER_ROW + 3)
        ]
        node = {"id": "b", "label": "管理员", "source": "identity", "children": kids}
        one_row = {
            "id": "b1",
            "label": "管理员",
            "source": "identity",
            "children": kids[:_MAX_KIDS_PER_ROW],
        }
        w_many = _subtree_width(node)
        w_one = _subtree_width(one_row)
        self.assertLessEqual(w_many, w_one + 1.0)
        svg = render_module_svg(
            {
                "title": "t",
                "layout": "identity",
                "root": {
                    "id": "root",
                    "label": "t",
                    "source": "system",
                    "children": [node],
                },
            }
        )
        self.assertIn("mod-node", svg)

    def test_biz_svg_root_groups_single_band_no_stack_illusion(self) -> None:
        """按业务：根下业务组单行；组框 y 带须整段高于叶子，禁止第二排组落在第一排叶子下。"""
        import re

        from app.bake.schema.modules import _MAX_KIDS_PER_ROW

        # 人为造 >8 个业务组，旧算法会折行串枝
        n_groups = _MAX_KIDS_PER_ROW + 3
        groups = []
        for i in range(n_groups):
            groups.append(
                {
                    "id": f"biz:g{i}",
                    "label": f"业务{i}",
                    "source": "biz",
                    "children": [
                        {
                            "id": f"leaf:{i}a",
                            "label": f"叶{i}甲",
                            "source": "menu:user",
                        },
                        {
                            "id": f"leaf:{i}b",
                            "label": f"叶{i}乙",
                            "source": "menu:admin",
                        },
                    ],
                }
            )
        model = {
            "title": "多业务系统",
            "layout": "biz",
            "root": {
                "id": "root",
                "label": "多业务系统",
                "source": "system",
                "children": groups,
            },
        }
        svg = render_module_svg(model)
        self.assertIn('data-gf-layout="biz"', svg)
        pos = {}
        for m in re.finditer(
            r'data-id="([^"]+)"[\s\S]*?<rect x="([0-9.]+)" y="([0-9.]+)" '
            r'width="([0-9.]+)" height="([0-9.]+)"',
            svg,
        ):
            pos[m.group(1)] = {
                "x": float(m.group(2)),
                "y": float(m.group(3)),
                "w": float(m.group(4)),
                "h": float(m.group(5)),
            }
        group_ys = [pos[f"biz:g{i}"]["y"] for i in range(n_groups)]
        leaf_ys = [
            pos[f"leaf:{i}a"]["y"] for i in range(n_groups)
        ] + [pos[f"leaf:{i}b"]["y"] for i in range(n_groups)]
        self.assertTrue(group_ys, "缺业务组坐标")
        self.assertAlmostEqual(max(group_ys), min(group_ys), delta=1.0)
        self.assertGreater(min(leaf_ys), max(group_ys) + 20.0)

    def test_parse_nested_and_mixed_brackets(self) -> None:
        text = (
            "用户功能模块划分为：个人中心模块【个人信息（头像、昵称）、收藏】、"
            "留言反馈模块（与管理员沟通)、订单模块【状态(待发货、已完成)】。"
        )
        secs = parse_identity_modules(text)
        self.assertEqual(secs[0]["label"], "用户")
        labs = [m["label"] for m in secs[0]["modules"]]
        self.assertEqual(labs, ["个人中心模块", "留言反馈模块", "订单模块"])
        center = secs[0]["modules"][0]
        self.assertIn("收藏", center["details"])
        self.assertTrue(any("个人信息" in d for d in center["details"]))

    def test_parse_alt_phrasing(self) -> None:
        text = (
            "学生端功能主要包括：登录注册、选题申请、文档上传。"
            "教师功能模块包括：课题发布、选题审核、成绩录入。"
            "管理员主要功能如下：用户管理、公告管理。"
        )
        secs = parse_identity_modules(text)
        labs = [s["label"] for s in secs]
        self.assertEqual(labs, ["学生", "教师", "管理员"])
        self.assertIn("选题申请", [m["label"] for m in secs[0]["modules"]])

    def test_remap_front_back_jargon(self) -> None:
        schema = self._shop_schema()
        text = "前台功能模块划分为：浏览商品、下单。后台功能模块划分为：用户管理、订单管理。"
        secs = parse_identity_modules(text, schema=schema)
        labs = [s["label"] for s in secs]
        self.assertNotIn("前台", labs)
        self.assertNotIn("后台", labs)
        # 框上用交付 roles 短名（买家 / 商城主管），不写前台后台
        self.assertTrue(any(x in labs for x in ("买家", "用户")))
        self.assertTrue(any("管" in x or x == "管理员" for x in labs))

    def test_parse_merchant_admin_both_end_with_houtai(self) -> None:
        """「主办方商家后台」与「平台管理员后台」不得并成一段（潮汐/多商家票务腔）。"""
        text = (
            "用户功能模块划分为：登录注册模块、购物车模块、可视化选座购票模块、"
            "互动评价模块、个人中心汇总功能；"
            "主办方商家后台功能模块划分为：演出场次管理模块、场馆座位管理模块、"
            "订单核销管理模块、店铺订单统计模块、售后退票处理模块；"
            "平台管理员后台功能模块划分为：轮播图管理模块、用户管理模块、"
            "主办方商家管理模块、演出审核管理模块、全局订单管理模块、"
            "评价内容管理模块、公告管理模块。"
        )
        schema = {
            "roles": {
                "user": {"label": "观众"},
                "admin": {"label": "平台管理员"},
                "subadmin": {"label": "主办方商家"},
                "staff_posts": [
                    {"id": "shop_merchant", "label": "主办方商家", "packs": ["merchant_ops"]}
                ],
            }
        }
        secs = parse_identity_modules(text, schema=schema)
        labs = [s["label"] for s in secs]
        self.assertEqual(len(secs), 3, msg=f"labs={labs}")
        self.assertEqual(labs[0], "用户")
        self.assertIn("商家", labs[1])  # 主办方商家（剥「后台」）
        self.assertIn("管理员", labs[2])
        merch = [m["label"] for m in secs[1]["modules"]]
        admin = [m["label"] for m in secs[2]["modules"]]
        self.assertIn("演出场次管理模块", merch)
        self.assertIn("订单核销管理模块", merch)
        self.assertNotIn("演出场次管理模块", admin)
        self.assertIn("轮播图管理模块", admin)
        self.assertIn("演出审核管理模块", admin)
        self.assertIn("全局订单管理模块", admin)

    def test_cinema_marketplace_modules_keep_merchant_enum_off_admin(self) -> None:
        """演艺多主办方：模块图平台管理员枝不得挂主办方场次/核销枚举。"""
        from app.bake.domain_schema import build_domain_schema

        title = "潮汐演艺票务销售网站"
        text = (
            f"{title}的设计与实现。"
            "用户功能模块划分为：登录注册模块、购物车模块、可视化选座购票模块、"
            "互动评价模块、个人中心汇总功能；"
            "主办方商家后台功能模块划分为：演出场次管理模块、场馆座位管理模块、"
            "订单核销管理模块、店铺订单统计模块、售后退票处理模块；"
            "平台管理员后台功能模块划分为：轮播图管理模块、用户管理模块、"
            "主办方商家管理模块、演出审核管理模块、全局订单管理模块、"
            "评价内容管理模块、公告管理模块。"
            "用户选座购票，主办方维护场次。"
        )
        schema = build_domain_schema(title, "DOM-CINEMA", proposal_text=text)
        posts = (schema.get("roles") or {}).get("staff_posts") or []
        self.assertTrue(
            any(str(p.get("id")) == "shop_merchant" for p in posts if isinstance(p, dict)),
            msg="演艺多主办方须交付商家岗",
        )
        model = module_model(schema, proposal_text=text, layout="identity")
        branches = {c["label"]: c for c in model["root"]["children"]}
        self.assertIn("平台管理员", branches)
        # 主办方枝须在
        merch_key = next((k for k in branches if "主办" in k or "商家" in k), None)
        self.assertIsNotNone(merch_key, msg=f"branches={list(branches)}")
        admin_labs = [c["label"] for c in branches["平台管理员"]["children"]]
        merch_labs = [c["label"] for c in branches[merch_key]["children"]]
        admin_blob = " ".join(admin_labs)
        self.assertNotIn("核销", admin_blob)
        self.assertNotIn("店铺订单统计", admin_blob)
        # 商家材料名可对齐进主办方枝，或回落菜单「场次管理」——不得进管理员枝当「演出场次管理」
        self.assertNotIn("演出场次管理", admin_labs)
        self.assertTrue(
            any("场次" in x or "订单" in x for x in merch_labs),
            msg=f"merch_labs={merch_labs}",
        )

    def test_model_by_identity_from_materials(self) -> None:
        schema = self._shop_schema()
        model = module_model(
            schema,
            proposal_text=_SHOP_ENUM,
            layout="identity",
        )
        self.assertEqual(model["layout"], "identity")
        self.assertEqual(model["leaf_source"], "materials")
        # 对齐注必在；开题多项未交付时可能附加「解析偏弱」warning 注
        self.assertIn(_ALIGNED_LEAF_NOTE, model.get("leaf_source_note") or "")
        branches = {c["label"]: c for c in model["root"]["children"]}
        self.assertIn("用户", branches)
        self.assertIn("管理员", branches)
        # 材料写了商家，就画商家，不因为单店没有商家岗就丢掉
        self.assertIn("商家", branches)
        user_labs = [c["label"] for c in branches["用户"]["children"]]
        self.assertIn("商品", user_labs)
        self.assertIn("购物车", user_labs)
        self.assertIn("订单", user_labs)
        self.assertTrue(all("模块" not in x for x in user_labs))
        self.assertIn("支付", user_labs)
        self.assertIn("申请售后", user_labs)
        blob = " ".join(self._walk_labels(model))
        self.assertNotIn("区块链", blob)
        # 论文默认展开操作（材料括号或流程台）
        goods = next(c for c in branches["用户"]["children"] if c["label"] == "商品")
        self.assertTrue(goods.get("children"))
        svg = render_module_svg(model)
        self.assertNotIn(_ALIGNED_LEAF_NOTE, svg)

    def test_marketplace_materials_draw_merchant_branch(self) -> None:
        """多店已交付商家岗 + 开题有商家段 → 模块图画第三枝。"""
        from app.bake.domain_schema import build_domain_schema

        schema = build_domain_schema(
            "农产品电商系统",
            "DOM-SHOP",
            proposal_text=_SHOP_ENUM,
        )
        self.assertTrue(schema.get("shopMarketplace"))
        model = module_model(schema, proposal_text=_SHOP_ENUM, layout="identity")
        branch_order = [c["label"] for c in model["root"]["children"]]
        self.assertIn("商家", branch_order)
        # 用户 → 岗位 → 管理员（与用例图/架构图同序）
        self.assertLess(branch_order.index("用户"), branch_order.index("商家"))
        self.assertLess(branch_order.index("商家"), branch_order.index("管理员"))
        branches = {c["label"]: c for c in model["root"]["children"]}
        merch_labs = [c["label"] for c in branches["商家"]["children"]]
        self.assertTrue(merch_labs)
        self.assertTrue(
            any("管理" in x or "订单" in x or "农产品" in x or "商品" in x for x in merch_labs)
        )

    def test_marketplace_schema_fallback_draws_merchant_branch(self) -> None:
        """开题只有叙述、没有功能清单 → 不画功能结构图，也不用商家岗菜单顶上。"""
        from app.bake.domain_schema import build_domain_schema

        narrative = (
            "本系统全面涵盖用户端、商家端与超级管理员端三大核心角色；"
            "商家端支持店铺信息维护、健身用品上架与订单发货；"
            "管理员端负责商家入驻审核与平台监管。"
        )
        schema = build_domain_schema(
            "方木健身用品电商平台",
            "DOM-SHOP",
            proposal_text=narrative,
        )
        self.assertTrue(schema.get("shopMarketplace"))
        self.assertTrue(
            any(
                str(p.get("id")) == "shop_merchant"
                for p in ((schema.get("roles") or {}).get("staff_posts") or [])
            )
        )
        # 叙述腔扫不出身份枚举段
        self.assertEqual(parse_identity_modules(narrative, schema=schema), [])
        model = module_model(schema, proposal_text=narrative, layout="identity")
        self.assertEqual(model["leaf_source"], "materials")
        self.assertEqual(model["root"].get("children") or [], [])

    def test_expand_details(self) -> None:
        schema = self._shop_schema()
        model = module_model(
            schema,
            proposal_text=_SHOP_ENUM,
            layout="identity",
            expand_details=True,
        )
        user = next(c for c in model["root"]["children"] if c["label"] == "用户")
        goods = next(c for c in user["children"] if c["label"] == "商品")
        self.assertTrue(goods.get("children"))
        svg = next(f["svg"] for f in module_figures(model) if f["label"] == "用户")
        heights = []
        for kid in goods["children"]:
            mark = f'data-id="{kid["id"]}"'
            chunk = svg.split(mark, 1)[1][:240]
            heights.append(chunk.split('height="', 1)[1].split('"', 1)[0])
        self.assertGreaterEqual(len(heights), 2)
        self.assertEqual(len(set(heights)), 1)
        self.assertIn(">查<", svg)

    def test_identity_page_keeps_modules_on_one_row(self) -> None:
        from app.bake.schema.modules import _subtree_width

        kids = []
        for i in range(11):
            kids.append(
                {
                    "id": f"m{i}",
                    "label": "商品",
                    "orient": "h",
                    "children": [
                        {"id": f"m{i}a", "label": "查看", "orient": "v"},
                        {"id": f"m{i}b", "label": "下单", "orient": "v"},
                    ],
                }
            )
        node = {"id": "u", "label": "用户", "source": "identity", "children": kids}
        one = _subtree_width(node, layout="identity_page")
        wrapped = _subtree_width(node, layout="")
        self.assertGreater(one, wrapped)

    def test_module_without_menu_still_has_operation(self) -> None:
        from app.bake.schema.modules import _with_figure_operations

        drawn = _with_figure_operations(
            [
                {
                    "label": "用户",
                    "modules": [
                        {"label": "支付", "details": []},
                        {"label": "申请售后", "details": []},
                    ],
                }
            ],
            {"menus": {"user": [{"key": "cart", "label": "购物车"}]}},
        )
        mods = {m["label"]: m["details"] for m in drawn[0]["modules"]}
        self.assertEqual(mods["支付"], ["进行支付"])
        self.assertTrue(mods["申请售后"])
        self.assertNotIn("办理", mods["支付"])

    def test_identity_schema_fallback_note(self) -> None:
        schema = self._shop_schema()
        model = module_model(schema, proposal_text="", layout="identity")
        self.assertEqual(model["leaf_source"], "materials")
        self.assertEqual(model["leaf_source_note"], _MATERIAL_WEAK_NOTE)
        self.assertEqual(model["root"].get("children") or [], [])
        svg = render_module_svg(model)
        self.assertNotIn(_SCHEMA_LEAF_NOTE, svg)
        self.assertNotIn("仅供参考", svg)

    def test_side_alias_is_identity(self) -> None:
        schema = self._shop_schema()
        model = module_model(schema, layout="side")
        self.assertEqual(model["layout"], "identity")

    def test_model_by_biz(self) -> None:
        schema = self._shop_schema()
        model = module_model(schema, layout="biz")
        self.assertEqual(model["layout"], "biz")
        branches = {c["id"]: c for c in model["root"]["children"]}
        self.assertIn("biz:user", branches)
        self.assertIn("biz:archive", branches)
        self.assertIn("biz:cart", branches)
        self.assertIn("biz:order", branches)
        self.assertIn("biz:admin", branches)
        self.assertEqual(branches["biz:archive"]["label"], "商品")
        archive_labs = {c["label"] for c in branches["biz:archive"]["children"]}
        self.assertIn("商品浏览", archive_labs)
        self.assertIn("商品管理", archive_labs)
        self.assertNotIn("分类管理", archive_labs)
        admin_labs = {c["label"] for c in branches["biz:admin"]["children"]}
        self.assertIn("分类管理", admin_labs)
        self.assertIn("用户管理", admin_labs)
        self.assertNotIn("children", branches["biz:cart"])
        self.assertEqual(branches["biz:cart"]["label"], "购物车")
        user_labs = {c["label"] for c in branches["biz:user"]["children"]}
        self.assertIn("注册", user_labs)
        self.assertIn("登录", user_labs)
        self.assertIn("个人资料", user_labs)

    def test_default_layout_is_identity(self) -> None:
        schema = self._shop_schema()
        model = module_model(schema)
        self.assertEqual(model["layout"], "identity")

    def test_no_phantom_from_proposal(self) -> None:
        schema = self._shop_schema()
        model = module_model(
            schema,
            proposal_text="需要大数据分析与区块链溯源模块",
            layout="biz",
        )
        blob = " ".join(self._walk_labels(model))
        self.assertNotIn("区块链", blob)
        self.assertNotIn("大数据", blob)

    def test_hospital_identity_and_biz(self) -> None:
        schema = {
            "title": "校医院门诊挂号预约系统",
            "labels": {"appName": "校医院门诊挂号预约系统"},
            "roles": {
                "user": {"label": "患者"},
                "admin": {"label": "管理员"},
            },
            "entities": {"archive": {"label": "医生"}},
            "menus": {
                "user": [
                    {"key": "archive", "label": "选医生"},
                    {"key": "my_reservations", "label": "我的挂号"},
                    {"key": "content", "label": "公告"},
                    {"key": "profile", "label": "个人资料"},
                ],
                "admin": [
                    {"key": "dashboard", "label": "工作台"},
                    {"key": "archive", "label": "医生管理"},
                    {"key": "category", "label": "分类管理"},
                    {"key": "users", "label": "患者管理"},
                    {"key": "reservations", "label": "挂号记录"},
                    {"key": "content", "label": "公告管理"},
                ],
            },
            "capabilities": ["org_users", "archive", "slot_reserve", "content"],
        }
        ident = module_model(schema, layout="identity")
        self.assertEqual(ident["root"].get("children") or [], [])

        biz = module_model(schema, layout="biz")
        branches = {c["id"]: c for c in biz["root"]["children"]}
        self.assertNotIn("其它功能", self._walk_labels(biz))
        self.assertNotIn("工作台", self._walk_labels(biz))
        self.assertIn("分类管理", {c["label"] for c in branches["biz:admin"]["children"]})
        self.assertNotIn(
            "分类管理",
            {c["label"] for c in branches["biz:archive"]["children"]},
        )

    def test_ai_menus_not_under_other_bucket(self) -> None:
        """AI 菜单按业务归组，不掉进「其它功能」。叶子仍用菜单台短名。"""
        from app.bake.features.ai_assistant import attach_ai_assistant_menus
        from app.bake.domain_schema import build_domain_schema

        schema = build_domain_schema("农产品电商系统", "DOM-SHOP")
        attach_ai_assistant_menus(schema, "智能导购")
        biz = module_model(schema, layout="biz")
        labels = self._walk_labels(biz)
        self.assertIn("AI助手", labels)
        self.assertIn("AI知识库", labels)
        self.assertNotIn("其它功能", labels)
        self.assertIn("AI", labels)

    def test_hotel_merges_slot_and_order(self) -> None:
        schema = self._schema("DOM-HOTEL")
        model = module_model(schema, layout="biz")
        branches = {c["id"]: c for c in model["root"]["children"]}
        self.assertIn("biz:slot", branches)
        self.assertNotIn("biz:order", branches)
        labs = {c["label"] for c in branches["biz:slot"]["children"]}
        self.assertTrue(labs & {"我的预订", "预订记录", "我的订单", "预订订单"})
        self.assertIn("预订", branches["biz:slot"]["label"])

    def test_hotel_order_stay_fulfill_not_logistics(self) -> None:
        schema = self._schema("DOM-HOTEL")
        order = (schema.get("entities") or {}).get("order") or {}
        self.assertEqual(order.get("fulfillMode"), "stay")
        self.assertEqual((order.get("verbs") or {}).get("ship"), "办理入住")
        self.assertEqual((order.get("verbs") or {}).get("complete"), "办理离店")
        self.assertEqual((order.get("states") or {}).get("shipped"), "已入住")
        self.assertEqual((order.get("states") or {}).get("completed"), "已离店")
        self.assertEqual(
            ((schema.get("entities") or {}).get("archive") or {})
            .get("fields", [{}])[1]
            .get("format"),
            "money",
        )

    def test_carrent_merges_slot_and_order(self) -> None:
        schema = self._schema("DOM-CARRENT")
        model = module_model(schema, layout="biz")
        branches = {c["id"]: c for c in model["root"]["children"]}
        self.assertIn("biz:slot", branches)
        self.assertNotIn("biz:order", branches)
        labs = {c["label"] for c in branches["biz:slot"]["children"]}
        self.assertTrue(labs & {"我的租约", "租约记录", "我的订单", "租车订单"})

    def test_carrent_order_rental_fulfill_not_logistics(self) -> None:
        schema = self._schema("DOM-CARRENT")
        order = (schema.get("entities") or {}).get("order") or {}
        self.assertEqual(order.get("fulfillMode"), "rental")
        self.assertEqual((order.get("verbs") or {}).get("ship"), "办理取车")
        self.assertEqual((order.get("verbs") or {}).get("complete"), "办理还车")
        self.assertEqual((order.get("states") or {}).get("shipped"), "租赁中")
        self.assertEqual((order.get("states") or {}).get("completed"), "已还车")
        self.assertEqual(
            ((schema.get("entities") or {}).get("archive") or {})
            .get("fields", [{}])[1]
            .get("format"),
            "money",
        )

    def test_blog_favorite_instant_not_ticket_audit(self) -> None:
        schema = self._schema("DOM-BLOG")
        model = module_model(schema, layout="biz")
        labels = self._walk_labels(model)
        self.assertNotIn("收藏确认", labels)
        self.assertNotIn("收藏审核", labels)
        self.assertIn("我的收藏", labels)
        branches = {c["id"]: c for c in model["root"]["children"]}
        self.assertIn("biz:favorite", branches)
        self.assertEqual(branches["biz:favorite"]["label"], "收藏")
        self.assertNotIn("biz:ticket", branches)

    def test_svg_renders(self) -> None:
        schema = self._shop_schema()
        for layout in ("biz", "identity"):
            model = module_model(schema, proposal_text=_SHOP_ENUM, layout=layout)
            svg = render_module_svg(model)
            self.assertIn("<svg", svg)
            self.assertIn("mod-node", svg)
            if layout == "identity":
                from app.bake.schema.modules import module_figures

                figs = module_figures(model)
                roles = [c["label"] for c in model["root"]["children"]]
                self.assertEqual([f["label"] for f in figs], roles)
                self.assertIn(roles[0], svg)
            else:
                self.assertIn("测试课题", svg)
            self.assertIn('stroke="#000"', svg)
            self.assertIn('fill="#fff"', svg)
            self.assertNotIn("#eef2ff", svg)
            self.assertNotIn("#334155", svg)

    def test_patch_sanitize(self) -> None:
        clean = sanitize_module_label_patch(
            {"nodes": {"identity:0": "用户门户", "x": "Hack"}},
            [{"id": "identity:0", "label": "用户"}],
        )
        self.assertEqual(clean["nodes"].get("identity:0"), "用户门户")
        self.assertNotIn("x", clean["nodes"])

    def test_proposal_hints_skip_identity(self) -> None:
        model = {
            "title": "系统",
            "layout": "identity",
            "root": {
                "id": "root",
                "label": "系统",
                "children": [
                    {"id": "identity:0", "label": "用户", "children": []},
                ],
            },
        }
        out = apply_proposal_hints(model, "前台功能说明")
        self.assertEqual(out["root"]["children"][0]["label"], "用户")

    def test_label_gate_flags_prose_and_suffix(self) -> None:
        """机器闸：人不用盯图也能红。"""
        raw = {
            "title": "t",
            "layout": "identity",
            "leaf_source_note": "",
            "root": {
                "id": "root",
                "label": "t",
                "children": [
                    {
                        "id": "identity:0",
                        "label": "管理员",
                        "children": [
                            {
                                "id": "a1",
                                "label": "超级管理员端功能涉及系统后台登录",
                                "source": "materials",
                            },
                            {
                                "id": "a2",
                                "label": "管理员登录模块",
                                "source": "schema",
                            },
                            {
                                "id": "a3",
                                "label": "促销活动审批等",
                                "source": "materials",
                            },
                            {"id": "a4", "label": "登录", "source": "materials"},
                        ],
                    }
                ],
            },
        }
        findings = audit_module_model(raw)
        kinds = {f["kind"] for f in findings}
        self.assertIn("prose", kinds)
        self.assertIn("suffix", kinds)
        self.assertIn("etc", kinds)
        self.assertIn("role_prefix", kinds)
        gated = attach_module_label_gate(dict(raw))
        self.assertFalse(gated["label_gate"]["ok"])
        self.assertIn("检查红", gated["leaf_source_note"])

    def test_label_gate_source_override_vs_machine(self) -> None:
        """手调叠上后 findings 带 source，不另起闸。"""
        raw = {
            "title": "t",
            "layout": "identity",
            "root": {
                "id": "root",
                "label": "t",
                "children": [
                    {
                        "id": "identity:0",
                        "label": "买家",
                        "children": [
                            {
                                "id": "ov1",
                                "label": "这是一段超过八字的散文短签",
                                "source": "schema",
                            },
                            {
                                "id": "mc1",
                                "label": "管理员登录模块",
                                "source": "materials",
                            },
                        ],
                    }
                ],
            },
        }
        gated = attach_module_label_gate(dict(raw), override_ids={"ov1"})
        by_id = {}
        for f in gated["label_gate"]["findings"]:
            # 按 label 粗分：散文=手调叶，suffix=机器叶
            if f.get("kind") == "too_long":
                self.assertEqual(f.get("source"), "override")
                self.assertEqual(f.get("override_key"), "module_labels.ov1")
            if f.get("kind") == "suffix":
                self.assertEqual(f.get("source"), "machine")
            by_id[f.get("kind")] = f
        self.assertIn("too_long", by_id)
        self.assertIn("suffix", by_id)

    def test_label_gate_green_on_canaries(self) -> None:
        """多域出图后 label_gate 必须绿——全选题同一闸，不靠人盯。"""
        from app.bake.domain_schema import build_domain_schema

        for stem in ("DOM-SHOP", "DOM-HOTEL", "DOM-BLOG", "DOM-CARRENT"):
            schema = self._schema(stem)
            for layout in ("identity", "biz"):
                model = module_model(schema, layout=layout)
                self.assertTrue(
                    model.get("label_gate", {}).get("ok"),
                    msg=f"{stem}/{layout}: {model.get('label_gate')}",
                )

        fangmu = (
            "用户的功能模块划分为用户登录注册模块、个人中心模块、商品信息模块、"
            "活动模块、购物车与在线支付模块、订单管理模块、售后模块、"
            "在线客服模块及留言反馈模块；"
            "商家的功能模块划分为：登录注册模块、店铺个人中心模块、"
            "健身用品管理模块、订单管理模块、售后管理模块、评价管理模块、"
            "活动管理模块、在线客服模块、留言反馈模块以及数据分析模块；"
            "管理员的功能模块划分为管理员登录模块、用户与商家账号管理模块、"
            "健身用品分类管理模块、全局健身用品管理模块、活动管理模块、"
            "全平台订单监控模块、全平台售后仲裁处理模块、"
            "评价监管模块以及留言反馈沟通模块。"
            "\n本平台支持多商家入驻，商家端可上架健身用品并处理订单。"
        )
        schema = build_domain_schema(
            "方木健身用品电商平台的设计与实现",
            "DOM-SHOP",
            proposal_text=fangmu,
        )
        model = module_model(schema, proposal_text=fangmu, layout="identity")
        self.assertTrue(
            model["label_gate"]["ok"],
            msg=model["label_gate"],
        )

    def test_thesis_shell_menus_hidden_unless_opening_names_them(self) -> None:
        """广告位/定时任务/在线用户：开题未点名则不进论文模块图；点名才留。"""
        schema = {
            "title": "测壳菜单",
            "capabilities": ["archive", "org_users"],
            "roles": {
                "user": {"id": "user", "label": "买家"},
                "admin": {"id": "admin", "label": "管理员"},
            },
            "menus": {
                "user": [{"key": "archive", "label": "商品浏览"}],
                "admin": [
                    {"key": "archive", "label": "商品管理"},
                    {"key": "banners", "label": "广告位"},
                    {"key": "schedule_jobs", "label": "定时任务"},
                    {"key": "online_sessions", "label": "在线用户"},
                ],
            },
        }
        quiet = module_model(schema, proposal_text="买家浏览商品下单", layout="identity")
        quiet_labs: list[str] = []
        for br in (quiet.get("root") or {}).get("children") or []:
            for leaf in br.get("children") or []:
                quiet_labs.append(str(leaf.get("label") or ""))
        self.assertNotIn("广告位", quiet_labs, quiet_labs)
        self.assertNotIn("定时任务", quiet_labs, quiet_labs)
        self.assertNotIn("在线用户", quiet_labs, quiet_labs)

        named = module_model(
            schema,
            proposal_text="管理员功能模块划分为：商品管理、广告位、定时任务、在线用户。",
            layout="identity",
        )
        named_labs: list[str] = []
        for br in (named.get("root") or {}).get("children") or []:
            for leaf in br.get("children") or []:
                named_labs.append(str(leaf.get("label") or ""))
        self.assertIn("广告位", named_labs, named_labs)
        self.assertIn("定时任务", named_labs, named_labs)
        self.assertIn("在线用户", named_labs, named_labs)

    def test_delivery_gap_lists_dropped_opening_modules(self) -> None:
        """开题有、菜单对不上的业务功能仍留在图上，不再出开题差账。"""
        from app.bake.schema.modules import _align_material_modules_to_menus_with_stats

        aligned, stats = _align_material_modules_to_menus_with_stats(
            [
                {"label": "登录注册模块", "details": []},
                {"label": "购物车模块", "details": []},
                {"label": "演出审核管理模块", "details": []},
                {"label": "星际传送模块", "details": []},
            ],
            side="admin",
            menus=[
                {"key": "orders", "label": "订单管理"},
                {"key": "users", "label": "用户管理"},
            ],
            role_lab="平台管理员",
        )
        labs = [m["label"] for m in aligned]
        self.assertNotIn("星际传送", "".join(labs))
        self.assertTrue(
            any("演出审核" in x or "审核" in x for x in (stats.get("dropped") or [])),
            stats,
        )
        self.assertTrue(
            any("星际传送" in x for x in (stats.get("dropped") or [])),
            stats,
        )
        # 菜单有、开题未点名 → padded
        self.assertTrue(stats.get("padded"), stats)

        opening = (
            "用户功能模块划分为：登录注册模块、购物车模块、星际传送模块；"
            "平台管理员后台功能模块划分为：登录、用户管理模块、演出审核管理模块、"
            "星际传送管理模块。"
        )
        schema = {
            "title": "潮汐探针",
            "domainId": "DOM-CINEMA",
            "roles": {
                "user": {"label": "用户"},
                "admin": {"label": "平台管理员"},
            },
            "menus": {
                "user": [
                    {"key": "cart", "label": "购物车"},
                    {"key": "orders", "label": "我的订单"},
                ],
                "admin": [
                    {"key": "users", "label": "用户管理"},
                    {"key": "orders", "label": "订单管理"},
                ],
            },
            "capabilities": ["order_lines", "cart"],
        }
        model = module_model(schema, proposal_text=opening, layout="identity")
        self.assertNotIn("delivery_gap", model)
        # 业务功能对不上菜单也留在图上，不补材料没写的订单管理
        leaf_blob = " ".join(self._walk_labels(model))
        self.assertIn("星际传送", leaf_blob)
        branches = {c["label"]: c for c in model["root"]["children"]}
        user_labs = [c["label"] for c in branches["用户"]["children"]]
        self.assertNotIn("我的订单", user_labs)
        self.assertNotIn("订单", user_labs)

    def test_material_function_list_acceptance(self) -> None:
        """docs/material-function-diagram.md §8。"""
        from app.bake.schema.modules import (
            chapter_sentences_for_sections,
            function_figure_sequence_picks,
            resolve_material_function_sections,
        )
        from app.bake.schema.sequence import sequence_model

        wang = (
            "用户的功能模块划分为：登录注册、首页、用户、商品、购物车、订单、留言反馈。"
            "管理员的功能模块划分为：用户管理、商品管理、订单管理、公告管理、"
            "轮播图管理、评价管理、留言管理、系统管理。"
        )
        wsec, womit = resolve_material_function_sections(wang)
        self.assertEqual(
            [m["label"] for m in wsec[0]["modules"]],
            ["登录注册", "首页", "用户", "商品", "购物车", "订单", "留言反馈"],
        )
        self.assertEqual(len(wsec[1]["modules"]), 8)
        self.assertEqual(womit, [])
        schema = {
            "title": "甜品",
            "labels": {"appName": "甜品销售网站"},
            "roles": {
                "user": {"label": "用户"},
                "admin": {"label": "管理员"},
                "staff_posts": [{"id": "lead", "label": "商城主管", "packs": ["archive"]}],
            },
            "menus": {
                "user": [
                    {"key": "archive", "label": "商品"},
                    {"key": "cart", "label": "购物车"},
                    {"key": "addresses", "label": "收货地址"},
                ],
                "admin": [{"key": "archive", "label": "商品管理"}],
            },
            "capabilities": [],
        }
        model = module_model(schema, proposal_text=wang, layout="identity")
        branches = {c["label"]: c for c in model["root"]["children"]}
        self.assertEqual(list(branches), ["用户", "管理员"])
        self.assertNotIn("收货地址", self._walk_labels(model))
        sent = " ".join(model.get("chapter_sentences") or [])
        self.assertIn("登录注册、首页、用户、商品、购物车、订单、留言反馈", sent)
        self.assertNotIn("其中包含", sent)
        ch5 = model.get("chapter5_plain") or ""
        self.assertIn("第5章  网站实现", ch5)
        self.assertIn("5.1  用户功能实现", ch5)
        self.assertIn("购物车页面如图5.", ch5)
        self.assertNotIn("心仪商品", ch5)

        zheng = (
            "【材料：开题报告】\n"
            "患者：登录注册、查看健康数据、查看个人中心、查看健康知识、查看运动推荐、预约护理员。\n"
            "【材料：任务书】\n"
            "患者：登录注册、查看公告、个人中心（个人信息、患病档案）、健康数据记录、"
            "饮食推荐、留言交流区、系统投诉等。\n"
        )
        zsec, zomit = resolve_material_function_sections(zheng)
        self.assertEqual(
            [m["label"] for m in zsec[0]["modules"]],
            [
                "登录注册",
                "查看健康数据",
                "查看个人中心",
                "查看健康知识",
                "查看运动推荐",
                "预约护理员",
                "查看公告",
                "饮食推荐",
                "留言交流区",
                "系统投诉",
            ],
        )
        self.assertEqual([r["label"] for r in zomit if r.get("kind") == "task_only"], [])

        guan = (
            "用户功能模块划分用户认证模块、首页、商品信息、促销活动、购物车、订单、个人中心、客户支持。"
            "管理员功能模块划分首页、个人中心、用户管理、店家管理、商品分类管理、"
            "商品信息管理、公告管理、订单管理、轮播图管理、客服管理。"
        )
        gsec, _ = resolve_material_function_sections(guan)
        user_labs = [m["label"] for m in gsec[0]["modules"]]
        admin_labs = [m["label"] for m in gsec[1]["modules"]]
        self.assertEqual(len(user_labs), 8)
        self.assertIn("客户支持", user_labs)
        self.assertIn("用户认证", user_labs)
        self.assertEqual(len(admin_labs), 10)
        self.assertIn("店家管理", admin_labs)
        self.assertIn("客服管理", admin_labs)
        self.assertEqual([s["label"] for s in gsec], ["用户", "管理员"])
        picks = function_figure_sequence_picks(gsec)
        self.assertEqual([p["label"] for p in picks], ["购物车", "订单管理", "订单"])
        seq = sequence_model(schema, proposal_text=guan)
        titles = [d.get("figure_title") for d in seq["diagrams"]]
        sections = [d.get("section_title") for d in seq["diagrams"]]
        self.assertEqual(titles, ["购物车", "订单管理", "订单"])
        self.assertEqual(sections, titles)
        carts = [
            c
            for c in seq["candidates"]
            if c.get("menu_key") == "cart" or "购物车" in str(c.get("name") or "")
        ]
        self.assertEqual(len(carts), 1)
        from app.bake.schema.activity import activity_model

        act = activity_model(schema, proposal_text=guan)
        self.assertEqual(
            [d.get("figure_title") for d in act["diagrams"]],
            titles,
        )
        self.assertEqual(chapter_sentences_for_sections(gsec)[0].count("客户支持"), 1)

        self.assertEqual(parse_identity_modules("系统功能模块划分为：登录、商品。"), [])
        self.assertEqual(parse_identity_modules("本平台支持多商家入驻，从而提升销量。"), [])
        self.assertEqual(parse_identity_modules("Literature review of shopping systems."), [])
        self.assertEqual(
            parse_identity_modules("文献综述功能模块划分为：国内外现状、发展趋势。"),
            [],
        )
        soft = parse_identity_modules(
            "用户功能模块划分为：评价监管模块以及留言反馈沟通模块。"
        )
        self.assertEqual(
            [m["label"] for m in soft[0]["modules"]],
            ["评价监管模块", "留言反馈沟通模块"],
        )
        bracket = parse_identity_modules(
            "用户功能模块划分为：收藏模块（浏览以及收藏）、商品模块。"
        )
        fav = bracket[0]["modules"][0]
        self.assertEqual(fav["label"], "收藏模块")
        self.assertEqual(fav["details"], ["浏览以及收藏"])

        self.assertEqual(
            parse_identity_modules(
                "操作可行性：系统基于B/S架构开发，用户与管理者均无需安装额外软件，"
                "通过浏览器即可直接访问。分类导航明确，功能入口易寻。"
            ),
            [],
        )
        self.assertEqual(
            parse_identity_modules(
                "指导教师意见：该生选题符合专业培养要求，同意开题，后续细化功能模块。"
            ),
            [],
        )

        chaoxin = (
            "【材料：开题报告】\n"
            "用户端模块划分为：登录注册模块、个人中心模块、商品模块、活动模块、反馈模块、"
            "客服模块、评价模块、购物车模块、支付模块、订单模块、申请售后模块。\n"
            "商家端模块划分为：登录注册模块、个人中心模块、农产品管理模块、评价管理模块、"
            "订单管理模块、售后管理模块、客服模块、留言反馈模块、活动管理模块、数据分析模块。\n"
            "管理员功能模块划分为：登录模块、用户管理模块、商家管理模块、评价管理模块、"
            "售后管理模块、订单管理模块、农产品商品管理模块、留言反馈模块、农产品分类模块、活动管理模块。\n"
            "操作可行性：系统基于B/S架构开发，用户与管理者均无需安装额外软件，通过浏览器即可直接访问。\n"
            "【材料：任务书】\n"
            "用户端功能模块划分为：登录注册模块、个人中心模块、商品模块、活动模块、留言反馈模块、"
            "客服模块、评价模块、购物车、支付模块、订单模块、申请售后；"
            "商家端功能模块划分为：登录注册模块、个人中心模块、农产品管理模块、评价管理模块、"
            "订单管理模块、售后管理、客服模块、留言反馈模块、活动管理模块、数据分析。"
            "管理员端功能模块划分为：登录、用户管理模块、商家管理模块、评价管理模块、"
            "售后管理模块、订单管理模块、农产品商品管理模块、留言反馈模块、农产品分类模块、活动管理模块。\n"
        )
        csec, comit = resolve_material_function_sections(chaoxin)
        self.assertEqual([s["label"] for s in csec], ["用户", "商家", "管理员"])
        self.assertEqual(len(csec[0]["modules"]), 11)
        self.assertIn("反馈", [m["label"] for m in csec[0]["modules"]])
        self.assertNotIn("留言反馈", [r["label"] for r in comit if r["branch"] == "用户"])

        fangmu = (
            "【材料：开题报告】\n"
            "系统的总体功能划分为三大核心门户：用户端功能涵盖用户注册登录、个人信息维护、"
            "商品多条件检索、训练目标标签筛选、营销活动浏览、商品详情查看（含材质、阻力、承重等参数）、"
            "在线留言反馈、实时客服咨询、商品评价互动、购物车管理、模拟结算支付、订单全生命周期跟踪、"
            "售后退换货申请等；商家端功能包含商户账号鉴权、店铺基本信息维护、健身用品上架与动态库存预警、"
            "客户评价回复、订单发货处理、售后工单审核、在线客服接待、买家留言处理、促销活动提报、"
            "多维销售数据统计图表等；超级管理员端功能涉及系统后台登录、用户账户管控、商户资质审核、"
            "商品违规强制下架、全平台订单仲裁、售后工单最高监督、双向留言审核处理、商品双维度分类维护、"
            "促销活动审批等。\n"
            "操作可行性：系统针对用户端、商家端与超级管理员端分别设计了符合各自角色习惯的操作界面："
            "分类导航明确，功能入口易寻。\n"
            "【材料：任务书】\n"
            "用户的功能模块划分为用户登录注册模块、个人中心模块、商品信息模块、活动模块、"
            "购物车与在线支付模块、订单管理模块、售后模块、在线客服模块及留言反馈模块；"
            "商家的功能模块划分为：登录注册模块、店铺个人中心模块、健身用品管理模块、订单管理模块、"
            "售后管理模块、评价管理模块、活动管理模块、在线客服模块、留言反馈模块以及数据分析模块；"
            "管理员的功能模块划分为管理员登录模块、用户与商家账号管理模块、健身用品分类管理模块、"
            "全局健身用品管理模块、活动管理模块、全平台订单监控模块、全平台售后仲裁处理模块、"
            "评价监管模块以及留言反馈沟通模块。\n"
        )
        fsec, _fomit = resolve_material_function_sections(fangmu)
        self.assertEqual([s["label"] for s in fsec], ["用户", "商家", "超级管理员"])
        self.assertEqual(
            [m["label"] for m in fsec[0]["modules"]][:13],
            [
                "用户注册登录",
                "个人信息维护",
                "商品多条件检索",
                "训练目标标签筛选",
                "营销活动浏览",
                "商品详情查看",
                "在线留言反馈",
                "实时客服咨询",
                "商品评价互动",
                "购物车管理",
                "模拟结算支付",
                "订单全生命周期跟踪",
                "售后退换货申请",
            ],
        )
        detail = next(m for m in fsec[0]["modules"] if m["label"] == "商品详情查看")
        gloss = " ".join(str(d) for d in (detail.get("details") or []))
        self.assertNotIn("材质", gloss)
        self.assertNotIn("阻力", gloss)
        self.assertIn("个人中心", [m["label"] for m in fsec[0]["modules"]])
        self.assertIn("个人信息维护", [m["label"] for m in fsec[0]["modules"]])
        self.assertIn("用户注册登录", [m["label"] for m in fsec[0]["modules"]])
        self.assertIn("商户账号鉴权", [m["label"] for m in fsec[1]["modules"]])
        self.assertIn("系统后台登录", [m["label"] for m in fsec[2]["modules"]])
        self.assertNotIn("操作可行性", [s["label"] for s in fsec])
        self.assertNotIn("用户登录注册", [r["label"] for r in _fomit])
        self.assertNotIn("留言反馈", [r["label"] for r in _fomit if r["branch"] == "用户"])

        chaoxi = (
            "【材料：开题报告】\n"
            "用户的功能模块划分为：登录注册模块，首页模块，个人中心模块、剧目商品模块、"
            "订单模块、留言反馈模块；管理员功能模块划分为：用户管理、演艺类别管理、剧目信息管理、"
            "场次座位管理、订单管理、评价管理、留言反馈管理、轮播图管理、公告管理。\n"
            "操作可行性：潮汐演艺票务销售网站的设计主要考虑到用户对操作的体验感，"
            "具有简洁明了、操作便捷的特性，确保网站在使用中能够稳定操作。\n"
            "【材料：任务书】\n"
            "用户功能模块划分为：登录注册模块、首页展示模块、用户模块、演出项目模块、购物车模块、"
            "支付与电子票模块、订单与售后退票模块、可视化选座购票模块、互动评价模块、个人中心汇总功能；"
            "主办方商家后台功能模块划分为：演出场次管理模块、场馆座位管理模块、订单核销管理模块、"
            "店铺订单统计模块、售后退票处理模块；平台管理员后台功能模块划分为：轮播图管理模块、"
            "用户管理模块、主办方商家管理模块、演出审核管理模块、全局订单管理模块、评价内容管理模块、"
            "公告管理模块。\n"
        )
        xsec, xomit = resolve_material_function_sections(chaoxi)
        self.assertEqual([s["label"] for s in xsec], ["用户", "管理员", "主办方商家"])
        self.assertEqual(
            [m["label"] for m in xsec[0]["modules"]][:6],
            ["登录注册", "首页", "个人中心", "剧目商品", "订单", "留言反馈"],
        )
        self.assertIn("可视化选座购票", [m["label"] for m in xsec[0]["modules"]])
        self.assertIn("购物车", [m["label"] for m in xsec[0]["modules"]])
        self.assertIn("场次座位管理", [m["label"] for m in xsec[1]["modules"]])
        self.assertIn("演出场次管理", [m["label"] for m in xsec[2]["modules"]])
        self.assertEqual([r["label"] for r in xomit if r.get("kind") == "task_only"], [])
        self.assertNotIn("操作可行性", [s["label"] for s in xsec])


class FunctionListAlignTests(unittest.TestCase):
    TEXT = (
        "【材料：开题报告】\n"
        "用户的功能模块划分为：登录注册模块、个人信息维护模块、购物车管理模块、"
        "模拟结算支付模块、订单模块。\n"
        "【材料：任务书】\n"
        "用户的功能模块划分为：登录注册模块、个人中心模块、购物车与在线支付模块、"
        "订单与售后退票模块。\n"
    )

    def _labels(self, sections):
        return [m["label"] for m in sections[0]["modules"]]

    def test_without_links_keeps_both_names(self):
        from app.bake.schema.modules import resolve_material_function_sections

        sections, _ = resolve_material_function_sections(self.TEXT)
        labs = self._labels(sections)
        self.assertIn("个人信息维护", labs)
        self.assertIn("个人中心", labs)
        self.assertIn("购物车与在线支付", labs)
        self.assertIn("订单与售后退票", labs)

    def test_link_folds_same_page(self):
        from app.bake.schema.modules import resolve_material_function_sections

        sections, _ = resolve_material_function_sections(
            self.TEXT, links={"用户": {"个人中心": ["个人信息维护"]}}
        )
        labs = self._labels(sections)
        self.assertIn("个人信息维护", labs)
        self.assertNotIn("个人中心", labs)

    def test_separate_puts_the_name_back(self):
        from app.bake.schema.modules import resolve_material_function_sections

        sections, _ = resolve_material_function_sections(
            self.TEXT,
            links={"用户": {"个人中心": ["个人信息维护"]}},
            separate=[{"identity": "用户", "task": "个人中心"}],
        )
        self.assertIn("个人中心", self._labels(sections))

    def test_compound_one_box_stays_separate(self):
        from app.bake.schema.modules import resolve_material_function_sections

        sections, _ = resolve_material_function_sections(
            self.TEXT,
            links={"用户": {"购物车与在线支付": ["购物车管理"]}},
        )
        self.assertIn("购物车与在线支付", self._labels(sections))

    def test_compound_two_boxes_folds(self):
        from app.bake.schema.modules import resolve_material_function_sections

        sections, _ = resolve_material_function_sections(
            self.TEXT,
            links={
                "用户": {
                    "购物车与在线支付": ["购物车管理", "模拟结算支付"],
                }
            },
        )
        labs = self._labels(sections)
        self.assertNotIn("购物车与在线支付", labs)
        self.assertIn("购物车管理", labs)
        self.assertIn("模拟结算支付", labs)

    def test_accept_links_drops_partial_compound(self):
        from app.llm.function_list_align import accept_links

        payload = {
            "identities": [
                {
                    "name": "用户",
                    "opening": ["购物车管理", "模拟结算支付", "订单"],
                    "task_unmatched": ["购物车与在线支付", "订单与售后退票"],
                }
            ]
        }
        kept = accept_links(
            payload,
            {
                "links": [
                    {
                        "identity": "用户",
                        "task": "购物车与在线支付",
                        "opening": ["购物车管理"],
                    },
                    {
                        "identity": "用户",
                        "task": "订单与售后退票",
                        "opening": ["订单"],
                    },
                ]
            },
        )
        self.assertEqual(kept, [])

    def test_complaint_is_not_message(self):
        from app.llm.function_list_align import accept_links

        payload = {
            "identities": [
                {
                    "name": "管理员",
                    "opening": ["留言"],
                    "task_unmatched": ["投诉反馈"],
                }
            ]
        }
        kept = accept_links(
            payload,
            {"links": [{"identity": "管理员", "task": "投诉反馈", "opening": ["留言"]}]},
        )
        self.assertEqual(kept, [])

    def test_separate_file_keeps_the_mark(self):
        import tempfile

        from app.bake.schema.modules import (
            function_list_links_for_merge,
            separate_function_link,
            write_function_list_align,
        )

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            write_function_list_align(
                ws,
                sha="abc",
                ok=True,
                links=[
                    {
                        "identity": "用户",
                        "task": "个人中心",
                        "opening": ["个人信息维护"],
                    }
                ],
            )
            separate_function_link(ws, "用户", "个人中心")
            links, separate, shown = function_list_links_for_merge(ws)
            self.assertEqual(links, {})
            self.assertEqual(shown, [])
            self.assertEqual(separate[0]["task"], "个人中心")
            raw = json.loads((ws / "islands" / "function_list_align.json").read_text(encoding="utf-8"))
            self.assertEqual(raw["sha"], "abc")

    def test_fold_keeps_the_task_inside_the_opening_box(self):
        import tempfile

        from app.bake.schema.modules import (
            fold_function_link,
            function_list_links_for_merge,
            resolve_material_function_sections,
            write_function_list_align,
        )

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            write_function_list_align(ws, sha="abc", ok=True, links=[])
            fold_function_link(ws, "用户", "演出项目", ["剧目商品"])
            links, _separate, shown = function_list_links_for_merge(ws)
            self.assertEqual(links["用户"]["演出项目"], ["剧目商品"])
            self.assertEqual(shown[0]["task"], "演出项目")
            raw = json.loads((ws / "islands" / "function_list_align.json").read_text(encoding="utf-8"))
            self.assertEqual(raw["sha"], "abc")
            write_function_list_align(
                ws,
                sha="abc",
                ok=True,
                links=[],
            )
            again, _, _ = function_list_links_for_merge(ws)
            self.assertEqual(again["用户"]["演出项目"], ["剧目商品"])

        sections, _ = resolve_material_function_sections(
            "【材料：开题报告】\n用户的功能模块划分为：剧目商品模块、订单模块。\n"
            "【材料：任务书】\n用户的功能模块划分为：演出项目模块、订单模块。\n",
            links={"用户": {"演出项目": ["剧目商品"]}},
        )
        labs = [m["label"] for m in sections[0]["modules"]]
        self.assertIn("剧目商品", labs)
        self.assertNotIn("演出项目", labs)

    def test_operator_fold_of_compound_removes_the_box(self):
        import tempfile

        from app.bake.schema.modules import (
            fold_function_link,
            function_list_links_for_merge,
            resolve_material_function_sections,
            write_function_list_align,
        )

        text = (
            "【材料：开题报告】\n用户的功能模块划分为：订单模块。\n"
            "【材料：任务书】\n用户的功能模块划分为：支付与电子票模块、订单模块。\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            write_function_list_align(ws, sha="abc", ok=True, links=[])
            fold_function_link(ws, "用户", "支付与电子票", ["订单"])
            links, separate, _shown = function_list_links_for_merge(ws)
        kept, _ = resolve_material_function_sections(
            text, links=links, separate=separate, honor_operator_fold=True
        )
        labs = [m["label"] for m in kept[0]["modules"]]
        self.assertIn("订单", labs)
        self.assertNotIn("支付与电子票", labs)
        still, _ = resolve_material_function_sections(text, links=links, separate=separate)
        self.assertIn("支付与电子票", [m["label"] for m in still[0]["modules"]])

    def test_compound_beside_same_menu_uses_the_other_half(self):
        from app.bake.schema.modules import _with_figure_operations

        schema = {
            "roles": {"user": {"label": "用户"}, "admin": {"label": "管理员"}},
            "menus": {
                "user": [
                    {"key": "my_orders", "label": "我的订单"},
                    {"key": "ticket_mine", "label": "售后"},
                ]
            },
        }
        drawn = _with_figure_operations(
            [
                {
                    "label": "用户",
                    "modules": [
                        {"label": "订单", "details": []},
                        {"label": "订单与售后退票", "details": []},
                    ],
                }
            ],
            schema,
        )
        mods = {m["label"]: m["details"] for m in drawn[0]["modules"]}
        self.assertNotEqual(mods["订单"], mods["订单与售后退票"])
        self.assertTrue(mods["订单与售后退票"])
        self.assertFalse(any("订单列表" in op for op in mods["订单与售后退票"]))

    def test_stat_module_does_not_copy_order_ops(self):
        from app.bake.schema.modules import _with_figure_operations

        schema = {
            "roles": {
                "user": {"label": "用户"},
                "admin": {"label": "主办方商家"},
            },
            "menus": {
                "admin": [
                    {"key": "orders", "label": "订单管理"},
                ]
            },
        }
        drawn = _with_figure_operations(
            [
                {
                    "label": "主办方商家",
                    "modules": [
                        {"label": "订单核销管理", "details": []},
                        {"label": "店铺订单统计", "details": []},
                    ],
                }
            ],
            schema,
        )
        mods = {m["label"]: m["details"] for m in drawn[0]["modules"]}
        self.assertNotEqual(mods["订单核销管理"], mods["店铺订单统计"])
        self.assertEqual(mods["店铺订单统计"], ["查看数据分析"])
        self.assertTrue(mods["订单核销管理"])
        self.assertFalse(any("数据" in op for op in mods["订单核销管理"]))

    def test_show_goods_is_not_bare_goods(self):
        from app.bake.schema.modules import _with_figure_operations

        schema = {
            "roles": {"user": {"label": "用户"}},
            "menus": {"user": [{"key": "seat_shows", "label": "场次选座"}]},
        }
        drawn = _with_figure_operations(
            [{"label": "用户", "modules": [{"label": "剧目商品", "details": []}]}],
            schema,
        )
        details = drawn[0]["modules"][0]["details"]
        self.assertEqual(details, ["查看剧目详情"])
        self.assertNotIn("浏览商品", details)
        self.assertNotIn("浏览剧目商品", details)

    def test_user_module_drops_when_profile_is_already_there(self):
        from app.bake.schema.modules import _with_figure_operations

        schema = {
            "roles": {"user": {"label": "用户"}},
            "menus": {"user": [{"key": "profile", "label": "个人中心"}]},
        }
        drawn = _with_figure_operations(
            [
                {
                    "label": "用户",
                    "modules": [
                        {"label": "个人中心", "details": []},
                        {"label": "用户", "details": []},
                    ],
                }
            ],
            schema,
        )
        labs = [m["label"] for m in drawn[0]["modules"]]
        self.assertIn("个人中心", labs)
        self.assertNotIn("用户", labs)

    def test_user_module_stays_when_materials_have_no_profile(self):
        from app.bake.schema.modules import _with_figure_operations

        schema = {
            "roles": {"user": {"label": "用户"}},
            "menus": {"user": [{"key": "archive", "label": "商品"}]},
        }
        drawn = _with_figure_operations(
            [
                {
                    "label": "用户",
                    "modules": [
                        {"label": "用户", "details": []},
                        {"label": "商品", "details": []},
                    ],
                }
            ],
            schema,
        )
        labs = [m["label"] for m in drawn[0]["modules"]]
        self.assertEqual(labs, ["用户", "商品"])

    def test_bare_manage_only_skips_named_leaf(self):
        from app.bake.schema.module_figure_tree import _bare_manage_only

        self.assertFalse(_bare_manage_only(["管理评价"]))
        self.assertTrue(_bare_manage_only(["管理订单"]))

    def test_bare_manage_splits_when_menu_has_flow(self):
        """光杆「管理某某」对上菜单后按流程台拆；没页面的保持一条；管理评价不拆。"""
        from app.bake.schema.modules import _with_figure_operations

        schema = {
            "shopMarketplace": True,
            "roles": {
                "user": {"label": "用户"},
                "admin": {"label": "平台管理员"},
            },
            "menus": {
                "admin": [
                    {"key": "category", "label": "场馆类型管理"},
                    {"key": "users", "label": "用户管理"},
                    {"key": "archive", "label": "场次管理"},
                    {"key": "order_reviews", "label": "评价管理"},
                    {"key": "banners", "label": "轮播图管理"},
                ]
            },
        }
        drawn = _with_figure_operations(
            [
                {
                    "label": "平台管理员",
                    "modules": [
                        {"label": "演艺类别管理", "details": ["管理演艺类别"]},
                        {"label": "主办方商家管理", "details": ["管理主办方商家"]},
                        {"label": "用户管理", "details": ["管理用户"]},
                        {"label": "场馆座位管理", "details": ["管理场馆座位"]},
                        {"label": "演出审核管理", "details": ["管理演出审核"]},
                        {
                            "label": "轮播图管理",
                            "details": ["查看轮播图管理"],
                        },
                        {
                            "label": "评价管理",
                            "details": ["查看评价列表", "管理评价"],
                        },
                    ],
                }
            ],
            schema,
        )
        mods = {m["label"]: m["details"] for m in drawn[0]["modules"]}
        self.assertNotEqual(mods["演艺类别管理"], ["管理演艺类别"])
        self.assertGreaterEqual(len(mods["演艺类别管理"]), 2)
        self.assertNotEqual(mods["主办方商家管理"], ["管理主办方商家"])
        self.assertGreaterEqual(len(mods["主办方商家管理"]), 2)
        self.assertNotEqual(mods["主办方商家管理"], mods["用户管理"])
        self.assertFalse(any("用户" in op for op in mods["主办方商家管理"]))
        self.assertTrue(any("用户" in op for op in mods["用户管理"]))
        self.assertEqual(
            mods["场馆座位管理"],
            ["查看座位", "添加座位", "修改座位", "删除座位"],
        )
        self.assertEqual(mods["演出审核管理"], ["管理演出审核"])
        self.assertEqual(
            mods["轮播图管理"],
            ["查看轮播图", "添加轮播图", "修改轮播图", "删除轮播图"],
        )
        self.assertEqual(
            mods["演艺类别管理"],
            ["查看类别", "添加类别", "修改类别", "删除类别"],
        )
        self.assertEqual(mods["评价管理"], ["查看评价列表", "管理评价"])

    def test_shared_menu_leaves_follow_module_name(self):
        """分类/售后/下架/座位/促销不得抄旁边商品、订单、公告的同一套叶子。"""
        from app.bake.schema.modules import _with_figure_operations

        shop = {
            "shopMarketplace": True,
            "roles": {"admin": {"label": "平台管理员"}},
            "menus": {
                "admin": [
                    {"key": "archive", "label": "商品管理"},
                    {"key": "category", "label": "分类管理"},
                    {"key": "orders", "label": "订单管理"},
                    {"key": "content", "label": "公告管理"},
                ]
            },
        }
        drawn = _with_figure_operations(
            [
                {
                    "label": "平台管理员",
                    "modules": [
                        {"label": "农产品商品管理", "details": []},
                        {"label": "农产品分类", "details": []},
                        {"label": "订单管理", "details": []},
                        {"label": "售后管理", "details": []},
                        {"label": "商品违规强制下架", "details": []},
                        {"label": "促销活动审批", "details": []},
                        {"label": "公告管理", "details": []},
                    ],
                }
            ],
            shop,
        )
        mods = {m["label"]: m["details"] for m in drawn[0]["modules"]}
        self.assertNotEqual(mods["农产品商品管理"], mods["农产品分类"])
        self.assertTrue(any("分类" in op for op in mods["农产品分类"]))
        self.assertFalse(any("农产品" in op and "分类" not in op for op in mods["农产品分类"]))
        self.assertNotEqual(mods["订单管理"], mods["售后管理"])
        self.assertFalse(any("办理订单" in op for op in mods["售后管理"]))
        self.assertNotEqual(mods["商品违规强制下架"], mods["农产品商品管理"])
        self.assertFalse(any(op.startswith("添加") for op in mods["商品违规强制下架"]))
        self.assertNotEqual(mods["促销活动审批"], mods["公告管理"])
        self.assertFalse(any("公告" in op for op in mods["促销活动审批"]))

        cinema = {
            "roles": {"admin": {"label": "主办方商家"}},
            "menus": {"admin": [{"key": "archive", "label": "场次管理"}]},
            "entities": {"archive": {"label": "场次"}},
        }
        drawn2 = _with_figure_operations(
            [
                {
                    "label": "主办方商家",
                    "modules": [
                        {"label": "演出场次管理", "details": []},
                        {"label": "场馆座位管理", "details": []},
                    ],
                }
            ],
            cinema,
        )
        mods2 = {m["label"]: m["details"] for m in drawn2[0]["modules"]}
        self.assertNotEqual(mods2["演出场次管理"], mods2["场馆座位管理"])
        self.assertTrue(any("座位" in op for op in mods2["场馆座位管理"]))
        self.assertFalse(any("场次" in op for op in mods2["场馆座位管理"]))


def test_three_identities_do_not_share_one_sequence_label():
    from app.bake.schema.module_figure_tree import function_figure_sequence_picks

    sections = [
        {"label": "买家", "modules": [{"label": "购物车"}, {"label": "订单"}]},
        {"label": "管理员", "modules": [{"label": "订单管理"}, {"label": "售后管理"}]},
        {"label": "商家", "modules": [{"label": "订单管理"}, {"label": "售后管理"}]},
    ]
    picks = function_figure_sequence_picks(sections)
    assert [p["label"] for p in picks] == ["购物车", "订单管理", "售后管理"]


def test_usecase_title_drops_stacked_manage():
    from app.bake.schema.usecase_desc_cases import _unstick_stacked_manage

    assert (
        _unstick_stacked_manage("平台管理员维护场馆类型管理", "场馆类型管理")
        == "平台管理员维护场馆类型"
    )


def test_module_name_states_ship_and_reply():
    from app.bake.schema.module_figure_tree import _with_figure_operations

    shop = {
        "shopMarketplace": True,
        "roles": {"merchant": {"label": "商家"}},
        "menus": {"admin": [{"key": "orders", "label": "订单管理"}]},
    }
    drawn = _with_figure_operations(
        [
            {
                "label": "商家",
                "modules": [
                    {"label": "订单发货处理", "details": []},
                    {"label": "客户评价回复", "details": []},
                ],
            }
        ],
        shop,
    )
    mods = {m["label"]: m["details"] for m in drawn[0]["modules"]}
    assert mods["订单发货处理"] == ["查看待发货订单", "确认发货"]
    assert mods["客户评价回复"] == ["回复评价"]


def test_sequence_message_is_one_write():
    from app.bake.schema.sequence_phase import _one_write_action

    assert _one_write_action("新增或编辑场次") == "填写场次"
    assert _one_write_action("分页查询订单") == "分页查询订单"
    assert _one_write_action("打开订单发货处理", menu_label="订单发货处理") == ""


if __name__ == "__main__":
    unittest.main()
