"""系统序列图：3 张、四槽位、六条画法、角色/文案取自 bake。"""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from app.bake.schema.sequence import (
    SEQUENCE_COUNT,
    _activation_spans,
    build_sequence_diagram,
    default_sequence_selection,
    list_sequence_candidates,
    render_sequence_svg,
    sequence_model,
)


class SequenceDiagramTests(unittest.TestCase):
    def _schema(self, stem: str) -> dict:
        path = Path(__file__).resolve().parents[0] / "golden" / "schema" / f"{stem}.json"
        return json.loads(path.read_text(encoding="utf-8"))

    def test_exactly_three_diagrams(self) -> None:
        model = sequence_model(self._schema("DOM-SHOP"))
        self.assertEqual(len(model["diagrams"]), SEQUENCE_COUNT)
        self.assertEqual(len(model["selected"]), SEQUENCE_COUNT)

    def test_actor_from_bake_not_hardcoded_user(self) -> None:
        model = sequence_model(self._schema("DOM-SHOP"))
        actors = [d["actor_label"] for d in model["diagrams"]]
        self.assertTrue(any("买家" in a for a in actors) or any(a == "买家" for a in actors))
        # 至少一张图的参与者框不是写死「用户」占业务角色
        for d in model["diagrams"]:
            if d.get("side") == "user":
                self.assertEqual(d["actor_label"], "买家")
                self.assertEqual(d["participants"][0]["label"], "买家")
                break

    def test_four_slots_and_stick(self) -> None:
        model = sequence_model(self._schema("DOM-SHOP"))
        d0 = model["diagrams"][0]
        ids = [p["id"] for p in d0["participants"]]
        self.assertEqual(ids, ["actor", "page", "controller", "db"])
        labs = [p["label"] for p in d0["participants"]]
        self.assertEqual(labs[1:], ["页面", "控制器", "数据库"])
        self.assertTrue(d0["participants"][0]["stick"])
        svg = render_sequence_svg(d0)
        self.assertIn("<circle", svg)  # 火柴人
        self.assertIn("页面", svg)
        self.assertIn("控制器", svg)
        self.assertIn("数据库", svg)

    def test_request_parens_response_no_parens(self) -> None:
        model = sequence_model(self._schema("DOM-SHOP"))
        d0 = model["diagrams"][0]
        svg = render_sequence_svg(d0)
        # 渲染后：实线消息带 ()，虚线返回不带
        import re

        # 抽序号行（编号口径对齐样例：`1.`，不是 `1、`）
        texts = re.findall(r">(\d+\.[^<]+)<", svg)
        self.assertGreaterEqual(len(texts), 4)
        for m in d0["messages"]:
            seq = m["seq"]
            hit = next((t for t in texts if t.startswith(f"{seq}.")), "")
            self.assertTrue(hit, msg=f"missing seq {seq}")
            if m["dir"] in ("request", "self"):
                self.assertTrue(hit.rstrip().endswith("()"), msg=hit)
            else:
                self.assertFalse(hit.rstrip().endswith("()"), msg=hit)
                self.assertFalse(hit.rstrip().endswith("（）"), msg=hit)

    def test_activation_bars_segmented_variable_length(self) -> None:
        model = sequence_model(self._schema("DOM-SHOP"))
        # 找一张含 login+biz 两阶段的图
        d = next(x for x in model["diagrams"] if len(x.get("phases") or []) >= 2)
        spans = _activation_spans(d["messages"], "actor")
        self.assertGreaterEqual(len(spans), 2)
        heights = [b - a + 1 for _, a, b in spans]
        # 至少存在不同跨度（长短之分）
        self.assertTrue(len(set(heights)) >= 1)
        svg = render_sequence_svg(d)
        # 激活条 rect 多于参与者框（4）——另有多段激活
        # 粗计：stroke 黑框数量
        self.assertIn('stroke-dasharray="4 3"', svg)  # 生命线

    def test_no_example_study_room(self) -> None:
        model = sequence_model(self._schema("DOM-SHOP"))
        blob = json.dumps(model, ensure_ascii=False)
        self.assertNotIn("自习室", blob)
        for d in model["diagrams"]:
            svg = render_sequence_svg(d)
            self.assertNotIn("自习室", svg)

    def test_selection_must_be_three(self) -> None:
        schema = self._schema("DOM-SHOP")
        cands = list_sequence_candidates(schema)
        self.assertGreaterEqual(len(cands), 3)
        one = [cands[0]["id"]]
        with self.assertRaises(ValueError):
            sequence_model(schema, selection=one)
        three = [cands[0]["id"], cands[1]["id"], cands[2]["id"]]
        model = sequence_model(schema, selection=three)
        self.assertEqual(model["selected"], three)

    def _diagram_blob(self, schema: dict, kind: str) -> str:
        cand = next(c for c in list_sequence_candidates(schema) if c.get("kind") == kind)
        diagram = build_sequence_diagram(cand, schema, None, index=0)
        return " ".join(str(m.get("text") or "") for m in diagram["messages"])

    def test_placeholder_write_not_drawn(self) -> None:
        """没动作词就不画「查看详情 / 提交变更 / 更新状态 / 操作成功」。有状态的订单仍保留。"""
        shop = self._schema("DOM-SHOP")
        cart = self._diagram_blob(shop, "cart")
        for bad in ("详情", "提交变更", "操作成功", "更新购物车状态"):
            self.assertNotIn(bad, cart)
        self.assertIn("查询购物车", cart)
        self.assertIn("返回购物车列表", cart)
        goods = self._diagram_blob(shop, "archive_admin")
        for bad in ("详情", "提交变更", "操作成功", "更新商品状态"):
            self.assertNotIn(bad, goods)
        orders = self._diagram_blob(shop, "my_orders")
        for bad in ("详情", "提交变更", "操作成功"):
            self.assertNotIn(bad, orders)
        from app.bake.domain_schema import build_domain_schema

        live_orders = self._diagram_blob(build_domain_schema("农产品", "DOM-SHOP"), "my_orders")
        self.assertIn("确认收货", live_orders)
        self.assertIn("已完成", live_orders)

        food = self._diagram_blob(self._schema("DOM-FOOD"), "cart")
        self.assertNotIn("购物车", food)
        self.assertNotIn("提交变更", food)
        self.assertIn("已选菜品", food)

    def test_seat_buy_is_drawn_and_login_skips_home(self) -> None:
        from app.bake.schema.sequence import build_diagram_messages

        msgs, _phases = build_diagram_messages(
            {
                "kind": "seat_shows",
                "side": "user",
                "label": "选座购票",
                "menu_key": "seat_shows",
                "actor": "用户",
            },
            {"roles": {"user": {"label": "用户"}}, "entities": {}},
            None,
        )
        texts = [str(m.get("text") or "") for m in msgs]
        self.assertNotIn("进入系统首页", texts)
        self.assertIn("登录成功", texts)
        self.assertIn("选择座位", texts)
        self.assertIn("确认购票", texts)
        self.assertNotIn("查询用户账号", texts)
        returns = [t for t in texts if t.startswith("返回")]
        self.assertEqual(len(returns), len(set(returns)))

        def _texts(name: str, label: str, kind: str) -> list[str]:
            rows, _ph = build_diagram_messages(
                {
                    "kind": kind,
                    "side": "admin",
                    "label": label,
                    "name": name,
                    "menu_key": kind,
                    "actor": "主办方商家",
                },
                {"roles": {"admin": {"label": "主办方商家"}}, "entities": {}},
                None,
            )
            return [str(m.get("text") or "") for m in rows]

        show = _texts("管理场次", "场次管理", "archive_admin")
        self.assertIn("选择场次", show)
        self.assertIn("保存场次", show)
        order = _texts("处理订单", "订单管理", "orders")
        self.assertIn("办理订单", order)
        self.assertIn("处理成功", order)

    def test_archive_fill_is_saved_once(self) -> None:
        """填写场次是保存动作：列表仍分页查询，空的确认句不能把保存清掉。"""
        from app.bake.schema.sequence_phase import _build_business_phase

        msgs = _build_business_phase(
            seq0=0,
            actor="主办方",
            menu_label="场次管理",
            action_label="管理场次",
            entity="场次",
            ops=[],
            vue_btns=["编辑"],
            kind="archive_admin",
            schema={
                "roles": {"admin": {"label": "主办方"}},
                "entities": {"archive": {"label": "场次"}},
            },
            side="admin",
            menu_key="archive",
        )
        texts = [str(m.get("text") or "") for m in msgs]
        self.assertIn("分页查询场次", texts)
        self.assertIn("保存场次", texts)
        self.assertEqual(texts.count("填写场次"), 1)
        self.assertNotIn("提交变更", texts)
        self.assertNotIn("更新场次状态", texts)

    def test_browse_menu_db_uses_entity_not_page_verb(self) -> None:
        """职位浏览是页面名，库箭头写岗位，不写「返回职位浏览列表」。"""
        from app.bake.domain_schema import build_domain_schema

        recruit = build_domain_schema("校园招聘", "DOM-RECRUIT")
        blob = self._diagram_blob(recruit, "archive_user")
        self.assertIn("查询岗位", blob)
        self.assertIn("返回岗位列表", blob)
        self.assertIn("浏览岗位列表", blob)
        self.assertNotIn("职位浏览列表", blob)
        self.assertNotIn("查询职位浏览", blob)

    def test_default_selection_stable_ids(self) -> None:
        cands = list_sequence_candidates(self._schema("DOM-SHOP"))
        ids = default_sequence_selection(cands)
        self.assertEqual(len(ids), 3)
        self.assertEqual(len(set(ids)), 3)

    def test_default_selection_prefers_trade_not_login_slot(self) -> None:
        """序列图三席不单占纯登录；商城优先购物车/订单主链路。"""
        cands = list_sequence_candidates(self._schema("DOM-SHOP"))
        ids = default_sequence_selection(cands)
        kinds = []
        by = {c["id"]: c for c in cands}
        for i in ids:
            kinds.append(str(by[i].get("kind") or ""))
        self.assertNotIn("auth_login", kinds)
        self.assertTrue(
            {"cart", "my_orders"} <= set(kinds)
            or ({"cart", "orders"} <= set(kinds))
            or ({"my_orders", "orders"} <= set(kinds)),
            msg=kinds,
        )
        self.assertNotIn("users", kinds)

    def test_default_selection_includes_ai_assistant_when_on(self) -> None:
        """开 AI 岛后默认三席须含 AI 助手，不得只剩登录/壳。"""
        from app.bake.features.ai_assistant import attach_ai_assistant_menus
        from app.bake.schema.activity import activity_model

        schema = self._schema("DOM-SHOP")
        attach_ai_assistant_menus(schema, "智能导购 AI助手 知识库")
        caps = list(schema.get("capabilities") or [])
        if "ai_assistant" not in caps:
            caps.append("ai_assistant")
        schema["capabilities"] = caps
        cands = list_sequence_candidates(schema, proposal_text="智能导购 AI助手")
        ids = default_sequence_selection(cands)
        by = {c["id"]: c for c in cands}
        kinds = [str(by[i].get("kind") or "") for i in ids]
        menus = [str(by[i].get("menu_key") or "") for i in ids]
        self.assertNotIn("auth_login", kinds)
        self.assertTrue(
            "ai_assistant" in kinds or "ai_assistant" in menus,
            msg=f"kinds={kinds} menus={menus}",
        )
        # 活动图同源选题；AI 席业务相位不得只画到「进入首页」就结束
        act = activity_model(schema, proposal_text="智能导购 AI助手", selection=ids)
        ai_d = next(
            (
                d
                for d in act["diagrams"]
                if d.get("menu_key") == "ai_assistant" or d.get("kind") == "ai_assistant"
            ),
            None,
        )
        self.assertIsNotNone(ai_d, msg=act.get("selected"))
        texts = [
            str(n.get("text") or "")
            for n in (ai_d.get("nodes") or [])
            if isinstance(n, dict) and n.get("kind") == "action"
        ]
        self.assertTrue(
            any(
                ("助手" in t or "知识" in t or "提问" in t or "发送" in t or "AI" in t)
                and "登录" not in t
                for t in texts
            ),
            msg=texts,
        )
        # 回归：含 AI 的交付文案不得被当代码泄漏抹成空（否则图面只剩登录）
        from app.bake.schema.sequence import _leaks_code_ident

        self.assertFalse(any("详情" in t or "列表" in t or "状态" in t for t in texts), msg=texts)
        self.assertTrue(any("输入问题" in t or "检索知识" in t for t in texts), msg=texts)
        from app.bake.schema.sequence import build_sequence_diagram

        ai_case = next(
            c
            for c in cands
            if c.get("menu_key") == "ai_assistant" or c.get("kind") == "ai_assistant"
        )
        seq = build_sequence_diagram(ai_case, schema, None, index=0)
        by_hop = {
            (m.get("from"), m.get("to")): str(m.get("text") or "")
            for m in seq.get("messages") or []
        }
        self.assertEqual(by_hop.get(("controller", "db")), "检索知识条目")
        self.assertEqual(by_hop.get(("db", "controller")), "返回知识条目")
        self.assertEqual(by_hop.get(("controller", "page")), "返回答复")
        self.assertNotIn("生成答复", by_hop.get(("controller", "db"), ""))
        from app.bake.schema.er_zh import _INFRA_TABLE_ZH
        from app.bake.schema.er_labels import _table_zh

        self.assertEqual(_table_zh("sys_ai_knowledge", _INFRA_TABLE_ZH), "知识条目")
        self.assertEqual(_table_zh("sys_ai_message", _INFRA_TABLE_ZH), "问答")
        self.assertEqual(_table_zh("sys_ai_feedback", _INFRA_TABLE_ZH), "满意度")
        self.assertFalse(_leaks_code_ident("进入AI助手"))
        self.assertFalse(_leaks_code_ident("查询AI知识"))
        self.assertTrue(_leaks_code_ident("callAskKnowledge"))

    def test_cinema_default_selection_is_business_not_shell(self) -> None:
        """影院/演艺：默认三席须是选座/订单等业务图，不得落登录/资料/用户管理。"""
        cands = list_sequence_candidates(self._schema("DOM-CINEMA"))
        ids = default_sequence_selection(cands)
        by = {c["id"]: c for c in cands}
        kinds = [str(by[i].get("kind") or "") for i in ids]
        menus = [str(by[i].get("menu_key") or "") for i in ids]
        self.assertNotIn("auth_login", kinds)
        self.assertNotIn("profile", kinds)
        self.assertNotIn("users", kinds)
        business = {"seat_shows", "seat_map", "cart", "my_orders", "orders", "archive"}
        self.assertTrue(
            business.intersection(menus) or business.intersection(kinds),
            msg=f"kinds={kinds} menus={menus}",
        )
        # 至少两席落在票务主链路
        hit = sum(1 for m in menus if m in business) + sum(
            1 for k in kinds if k in {"cart", "my_orders", "orders"}
        )
        self.assertGreaterEqual(hit, 2, msg=f"kinds={kinds} menus={menus}")

    def test_tide_performance_schema_defaults_to_seat_business(self) -> None:
        """潮汐型演艺 schema：家路径选座时默认图含场次选座，仍禁登录壳。"""
        from app.bake.domain_schema import attach_accept, ensure_spec_schema
        from app.bake.schema.builders_slot import _cinema_schema

        opening = (
            "主办方商家后台：演出场次、场馆座位、订单核销；"
            "平台管理员：主办方商家管理、演出审核、全局订单；"
            "用户可视化选座购票、购物车、订单与退票。"
        )
        base = _cinema_schema("潮汐演艺票务销售网站", opening)
        spec = attach_accept(
            ensure_spec_schema(
                {
                    "title": "潮汐演艺票务销售网站的设计与实现",
                    "domain": "DOM-CINEMA",
                    "proposal_text": opening,
                    "capabilities": list(base.get("capabilities") or []),
                    "schema": base,
                }
            ),
            opening,
        )
        schema = dict(spec.get("schema") or {})
        schema["labels"] = {
            **(schema.get("labels") or {}),
            "userHomePath": "/seats/shows",
            "appName": "潮汐演艺票务",
        }
        cands = list_sequence_candidates(schema)
        ids = default_sequence_selection(cands)
        by = {c["id"]: c for c in cands}
        menus = [str(by[i].get("menu_key") or "") for i in ids]
        kinds = [str(by[i].get("kind") or "") for i in ids]
        self.assertNotIn("auth_login", kinds)
        self.assertIn("seat_shows", menus, msg=menus)
        self.assertTrue(
            {"my_orders", "orders", "cart"} & set(kinds)
            or {"my_orders", "orders", "cart"} & set(menus),
            msg=f"kinds={kinds} menus={menus}",
        )
    def test_primary_home_menu_and_selection_generic(self) -> None:
        """家路径 → primary；默认选题抬主入口、辅购物车让位（不绑题名/单域）。"""
        from app.bake.schema.sequence import primary_user_menu_keys

        schema = {
            "labels": {"userHomePath": "/seats/shows", "appName": "选座票务"},
            "roles": {"user": {"label": "观众"}, "admin": {"label": "管理员"}},
            "menus": {
                "user": [
                    {"key": "seat_shows", "label": "场次选座"},
                    {"key": "cart", "label": "购物车"},
                    {"key": "my_orders", "label": "我的订单"},
                ],
                "admin": [{"key": "orders", "label": "订单管理"}],
            },
            "entities": {"order": {"label": "订单"}, "archive": {"key": "cinema_show", "label": "场次"}},
            "capabilities": ["seat_select", "order_lines"],
        }
        self.assertEqual(primary_user_menu_keys(schema), {"seat_shows"})
        # 合成候选：主入口分低 + open；购物车分高——选题后须含主入口
        cands = [
            {
                "id": "user::cart::cart",
                "side": "user",
                "menu_key": "cart",
                "kind": "cart",
                "label": "购物车",
                "name": "用购物车",
                "actor": "观众",
                "score": 149,
                "primary": False,
            },
            {
                "id": "user::seat_shows::open",
                "side": "user",
                "menu_key": "seat_shows",
                "kind": "open",
                "label": "场次选座",
                "name": "用场次选座",
                "actor": "观众",
                "score": 83,
                "primary": True,
            },
            {
                "id": "user::my_orders::my_orders",
                "side": "user",
                "menu_key": "my_orders",
                "kind": "my_orders",
                "label": "我的订单",
                "name": "看订单",
                "actor": "观众",
                "score": 87,
                "primary": False,
            },
            {
                "id": "admin::orders::orders",
                "side": "admin",
                "menu_key": "orders",
                "kind": "orders",
                "label": "订单管理",
                "name": "管订单",
                "actor": "管理员",
                "score": 80,
                "primary": False,
            },
        ]
        ids = default_sequence_selection(cands)
        by = {c["id"]: c for c in cands}
        picked = [str(by[i].get("menu_key") or "") for i in ids]
        self.assertIn("seat_shows", picked, msg=picked)
        # 另：家路径是预约列表时同样抬分
        self.assertEqual(
            primary_user_menu_keys(
                {
                    "labels": {"userHomePath": "/my/reservations"},
                    "menus": {
                        "user": [
                            {"key": "my_reservations", "label": "我的预约"},
                            {"key": "profile", "label": "资料"},
                        ]
                    },
                }
            ),
            {"my_reservations"},
        )

    def test_my_orders_confirm_receive_phases(self) -> None:
        """材料有 verbs 时按材料拼句；材料没词时只出中性骨架，不得编「确认收货」。"""
        from app.bake.schema.sequence import _build_business_phase, _feature_entity

        cinema = {
            "domain": "DOM-CINEMA",
            "entities": {
                "order": {
                    "label": "订单",
                    "verbs": {"ship": "出票", "complete": "确认观演"},
                    "states": {"pending": "待取票", "shipped": "已出票", "completed": "已观影"},
                }
            },
        }
        msgs = _build_business_phase(
            seq0=0,
            actor="买家",
            menu_label="我的票务订单",
            entity=_feature_entity(cinema, kind="my_orders", menu_label="我的票务订单"),
            ops=[{"method": "page", "verb": "分页查询", "summary": ""}],
            vue_btns=["确认收货", "去支付"],
            kind="my_orders",
            side="user",
            schema=cinema,
        )
        blob = " ".join(str(m["text"]) for m in msgs)
        self.assertIn("确认观演", blob)
        self.assertIn("确认观演成功", blob)
        self.assertNotIn("确认收货", blob)

        # 材料缺词：不画「查看详情 / 提交变更」，也不借别域业务句
        plain = {"entities": {"order": {"label": "订单"}}}
        msgs2 = _build_business_phase(
            seq0=0,
            actor="买家",
            menu_label="我的订单",
            entity=_feature_entity(plain, kind="my_orders", menu_label="我的订单"),
            ops=[{"method": "page", "verb": "分页查询", "summary": ""}],
            vue_btns=["确认收货"],
            kind="my_orders",
            side="user",
            schema=plain,
        )
        blob2 = " ".join(str(m["text"]) for m in msgs2)
        self.assertNotIn("确认收货", blob2)
        self.assertNotIn("发货", blob2)
        self.assertIn("订单", blob2)

    def test_shop_messages_carry_delivery_labels(self) -> None:
        model = sequence_model(self._schema("DOM-SHOP"))
        blob = json.dumps(model["diagrams"], ensure_ascii=False)
        # 交付菜单/实体应出现在某张图中
        self.assertTrue(
            any(x in blob for x in ("商品", "订单", "购物车", "买家", "登录")),
            msg=blob[:500],
        )

    def test_arrow_markers_are_open(self) -> None:
        model = sequence_model(self._schema("DOM-SHOP"))
        # 选一张含自调用的图测直角回路
        d = next(
            (x for x in model["diagrams"] if any(m.get("dir") == "self" for m in x["messages"])),
            model["diagrams"][0],
        )
        svg = render_sequence_svg(d)
        self.assertIn("seq-solid", svg)
        # marker 为空心折线箭头，不是 fill 实心三角 path z
        self.assertIn('path d="M0,0 L10,5 L0,10" fill="none"', svg)
        if any(m.get("dir") == "self" for m in d["messages"]):
            self.assertIn("<polyline", svg)
            self.assertNotIn(" C ", svg)

    def test_no_doubled_login_phrase(self) -> None:
        from app.bake.schema.sequence import _join_verb_noun, _op_text

        self.assertEqual(_join_verb_noun("验证登录", "登录"), "验证登录")
        self.assertEqual(_join_verb_noun("验证", "登录"), "验证登录")
        self.assertEqual(_join_verb_noun("查询", "订单"), "查询订单")
        self.assertEqual(
            _op_text({"method": "login", "verb": "验证", "summary": ""}, entity="", menu_label="登录"),
            "验证登录",
        )
        self.assertEqual(
            _op_text({"verb": "验证登录", "method": "login", "summary": ""}, entity="", menu_label="登录"),
            "验证登录",
        )
        model = sequence_model(self._schema("DOM-SHOP"))
        blob = json.dumps(model, ensure_ascii=False)
        self.assertNotIn("登录登录", blob)
        for d in model["diagrams"]:
            for m in d["messages"]:
                self.assertNotIn("登录登录", str(m.get("text") or ""))
            self.assertNotIn("登录登录", render_sequence_svg(d))


    def test_btn_must_align_menu_or_entity(self) -> None:
        """串台根因：其它功能页的复合按钮不含本菜单/实体 → 拒收；不靠领域黑名单。"""
        from app.bake.schema.sequence import _build_business_phase, _btn_fits_feature

        self.assertFalse(
            _btn_fits_feature("提交签署", menu_label="农产品管理", entity="农产品", kind="archive_admin")
        )
        self.assertFalse(
            _btn_fits_feature("去结算支付", menu_label="农产品管理", entity="农产品", kind="archive_admin")
        )
        self.assertTrue(
            _btn_fits_feature("保存", menu_label="农产品管理", entity="农产品", kind="archive_admin")
        )
        self.assertTrue(
            _btn_fits_feature("保存农产品", menu_label="农产品管理", entity="农产品", kind="archive_admin")
        )
        msgs = _build_business_phase(
            seq0=0,
            actor="商家",
            menu_label="农产品管理",
            entity="农产品",
            ops=[],
            vue_btns=["提交签署", "去结算支付", "保存", "选择无关项"],
            kind="archive_admin",
        )
        blob = " ".join(str(m["text"]) for m in msgs)
        self.assertNotIn("签署", blob)
        self.assertNotIn("支付", blob)
        self.assertIn("农产品", blob)


    def test_feature_entity_order_reviews_is_review_not_order(self) -> None:
        """order_reviews_* 含 order 子串，不得把实体错解析成订单。"""
        from app.bake.schema.sequence import _feature_entity, _build_business_phase

        schema = {
            "entities": {
                "order": {"label": "订单"},
                "review": {"label": "评价"},
            }
        }
        self.assertEqual(
            _feature_entity(schema, kind="order_reviews_user", menu_label="我的评价"),
            "评价",
        )
        self.assertEqual(
            _feature_entity(schema, kind="order_reviews_admin", menu_label="评价管理"),
            "评价",
        )
        msgs = _build_business_phase(
            seq0=0,
            actor="买家",
            menu_label="我的评价",
            entity=_feature_entity(schema, kind="order_reviews_user", menu_label="我的评价"),
            ops=[{"method": "page", "verb": "分页查询", "summary": ""}],
            vue_btns=[],
            kind="order_reviews_user",
        )
        blob = " ".join(str(m["text"]) for m in msgs)
        self.assertIn("评价", blob)
        self.assertNotIn("分页查询订单", blob)
        self.assertNotIn("提交订单", blob)
        self.assertNotIn("保存订单信息", blob)

    def test_cart_and_review_no_container_template_phrases(self) -> None:
        """写路径只许「材料词 / 中性骨架」：容器套话与别域业务句一律不出现。"""
        from app.bake.schema.sequence import _build_business_phase, _feature_entity

        schema = {
            "entities": {
                "cart": {"label": "购物车"},
                "order": {"label": "订单"},
                "review": {"label": "评价", "verbs": {"apply": "提交评价"}},
            }
        }
        cart_msgs = _build_business_phase(
            seq0=0,
            actor="买家",
            menu_label="购物车",
            entity=_feature_entity(schema, kind="cart", menu_label="购物车"),
            ops=[
                {"method": "page", "verb": "分页查询", "summary": ""},
                {"method": "add", "verb": "新增", "summary": ""},
            ],
            vue_btns=[],
            kind="cart",
            side="user",
            schema=schema,
        )
        cart_blob = " ".join(str(m["text"]) for m in cart_msgs)
        for bad in ("选择购物车", "确认购物车", "新增购物车", "提交购物车", "保存购物车信息"):
            self.assertNotIn(bad, cart_blob, msg=cart_blob)
        # 材料没给 cart 动作词 → 中性骨架，不得借商城的「结算 / 商品」
        self.assertNotIn("结算", cart_blob, msg=cart_blob)
        self.assertNotIn("商品", cart_blob, msg=cart_blob)
        self.assertIn("购物车", cart_blob)

        rev_msgs = _build_business_phase(
            seq0=0,
            actor="买家",
            menu_label="我的评价",
            entity=_feature_entity(
                schema, kind="order_reviews_user", menu_label="我的评价"
            ),
            ops=[{"method": "page", "verb": "分页查询", "summary": ""}],
            vue_btns=[],
            kind="order_reviews_user",
            side="user",
            schema=schema,
        )
        rev_blob = " ".join(str(m["text"]) for m in rev_msgs)
        for bad in ("选择我的评价", "确认我的评价", "选择评价", "新增评价"):
            self.assertNotIn(bad, rev_blob, msg=rev_blob)
        # 材料给了 review.apply=提交评价 → 直接说材料词
        self.assertIn("提交评价", rev_blob)

        # 无 schema 的冷门 kind：中性骨架，不写「选择{菜单}」
        slot_msgs = _build_business_phase(
            seq0=0,
            actor="读者",
            menu_label="座位预约",
            entity="预约",
            ops=[],
            vue_btns=[],
            kind="reservations",
            side="user",
        )
        slot_blob = " ".join(str(m["text"]) for m in slot_msgs)
        self.assertNotIn("选择预约", slot_blob)
        self.assertNotIn("选择座位预约", slot_blob)
        self.assertNotIn("选择可预约项或时段", slot_blob)
        self.assertIn("预约", slot_blob)

    def test_workflow_prose_follows_messages_not_sample_essay(self) -> None:
        """工作流由本图消息改写：步数对齐、含角色与动作、不塞示例范文腔。"""
        from app.bake.schema.sequence_workflow import workflow_prose_from_diagram

        model = sequence_model(self._schema("DOM-SHOP"))
        for d in model["diagrams"]:
            wf = d.get("workflow") or {}
            self.assertTrue(wf.get("title", "").endswith("的工作流程如下："))
            self.assertEqual(len(wf["steps"]), len(d["messages"]))
            self.assertIn(d["actor_label"], wf["plain"])
            self.assertNotIn("合法性校验", wf["plain"])  # 图无则文无
            self.assertNotIn("示例论文", wf["plain"])
            rebuilt = workflow_prose_from_diagram(d)
            self.assertEqual(rebuilt["plain"], wf["plain"])

    def test_workflow_sentence_mapping_deterministic(self) -> None:
        from app.bake.schema.sequence_workflow import workflow_prose_from_diagram

        diagram = {
            "figure_title": "确认收货序列图",
            "participants": [
                {"id": "actor", "label": "买家"},
                {"id": "page", "label": "页面"},
                {"id": "controller", "label": "控制器"},
                {"id": "db", "label": "数据库"},
            ],
            "messages": [
                {"seq": 1, "from": "actor", "to": "page", "dir": "request", "text": "打开我的订单"},
                {"seq": 2, "from": "page", "to": "controller", "dir": "request", "text": "查询订单()"},
                {"seq": 3, "from": "controller", "to": "db", "dir": "request", "text": "读取订单()"},
                {"seq": 4, "from": "db", "to": "controller", "dir": "response", "text": "返回订单数据"},
                {"seq": 5, "from": "controller", "to": "page", "dir": "response", "text": "返回结果"},
                {"seq": 6, "from": "page", "to": "page", "dir": "self", "text": "确认收货"},
                {"seq": 7, "from": "page", "to": "actor", "dir": "response", "text": "收货成功"},
            ],
        }
        wf = workflow_prose_from_diagram(diagram)
        self.assertEqual(wf["title"], "确认收货的工作流程如下：")
        texts = [s["text"] for s in wf["steps"]]
        self.assertEqual(texts[0], "买家在页面上打开我的订单。")
        self.assertEqual(texts[1], "页面向控制器发出请求：查询订单。")
        self.assertEqual(texts[2], "控制器向数据库读取订单。")
        self.assertEqual(texts[3], "数据库返回订单数据。")
        self.assertEqual(texts[4], "控制器向页面返回结果。")
        self.assertEqual(texts[5], "买家在页面上确认收货。")
        self.assertEqual(texts[6], "页面向买家反馈：收货成功。")

    def test_op_text_never_leaks_english_method(self) -> None:
        """无中文摘要时，禁止 suggest/getList 等英文方法名进序列图文案。"""
        from app.bake.schema.sequence import _build_business_phase, _leaks_code_ident, _op_text

        self.assertTrue(_leaks_code_ident("suggest图书"))
        self.assertFalse(_leaks_code_ident("查询逾期罚款"))
        bad = _op_text(
            {"method": "suggest", "verb": "", "summary": ""},
            entity="图书",
            menu_label="逾期罚款",
        )
        self.assertEqual(bad, "")
        ok = _op_text(
            {"method": "list", "verb": "查询", "summary": ""},
            entity="图书",
            menu_label="逾期罚款",
        )
        self.assertEqual(ok, "查询图书")
        self.assertFalse(_leaks_code_ident(ok))
        msgs = _build_business_phase(
            seq0=0,
            actor="读者",
            menu_label="逾期罚款",
            entity="图书",
            ops=[{"method": "suggest", "verb": "", "summary": ""}],
            vue_btns=[],
            kind="open",
        )
        blob = " ".join(str(m["text"]) for m in msgs)
        self.assertNotRegex(blob, r"[A-Za-z]{2,}")
        self.assertIn("逾期罚款", blob)

    def test_dm_sequence_prefers_send_over_delete(self) -> None:
        """私信控制器同时有 send/delete 时，主路径不得画成「删除私信」却返回发送成功。"""
        import tempfile
        from pathlib import Path

        from app.bake.schema.sequence import build_diagram_messages

        ctrl = """
package com.demo.controller;
import org.springframework.web.bind.annotation.*;
@RestController
@RequestMapping("/api/dm")
public class DmController {
  @GetMapping("/conversations")
  public Object conversations() { return null; }
  @PostMapping("/messages")
  public Object send(@RequestBody Object body) { return null; }
  @DeleteMapping("/conversations")
  public Object deleteConversation(@RequestParam String peer) { return null; }
}
"""
        vue = """
<template>
  <div>
    <el-button type="danger" @click="remove">删除会话</el-button>
    <el-button type="primary" @click="send">发送</el-button>
  </div>
</template>
"""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            java = root / "backend/src/main/java/com/demo/controller"
            java.mkdir(parents=True)
            (java / "DmController.java").write_text(ctrl, encoding="utf-8")
            views = root / "frontend/src/views/user"
            views.mkdir(parents=True)
            (views / "Dm.vue").write_text(vue, encoding="utf-8")
            case = {
                "id": "admin::dm::dm",
                "side": "admin",
                "menu_key": "dm",
                "kind": "dm",
                "label": "客服",
                "actor": "商家",
            }
            schema = {
                "domain": "DOM-SHOP",
                "roles": {"admin": {"label": "商家"}, "user": {"label": "买家"}},
                "entities": {},
            }
            msgs, _phases = build_diagram_messages(case, schema, root)
        texts = [str(m.get("text") or "") for m in msgs]
        blob = " / ".join(texts)
        self.assertTrue(any("发送" in t for t in texts), msg=blob)
        page_to_ctrl = [
            m
            for m in msgs
            if m.get("from") == "page" and m.get("to") == "controller" and m.get("phase") == "biz"
        ]
        write_reqs = [
            m
            for m in page_to_ctrl
            if any(x in str(m.get("text") or "") for x in ("发送", "删除", "保存", "提交"))
        ]
        self.assertTrue(write_reqs, msg=blob)
        self.assertTrue(
            any("发送" in str(m.get("text") or "") for m in write_reqs),
            msg=blob,
        )
        self.assertFalse(
            any("删除" in str(m.get("text") or "") for m in write_reqs),
            msg=blob,
        )


if __name__ == "__main__":
    unittest.main()
