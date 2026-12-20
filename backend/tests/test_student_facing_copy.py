"""学生可见文案禁工厂说明书口吻（双通道/开题/bake/DOM-* 等）。"""

from __future__ import annotations

import unittest
from pathlib import Path

from app.bake.domain_schema import (
    FACTORY_UI_FORBIDDEN,
    attach_accept,
    factory_ui_polluted,
    find_factory_ui_hits,
    scrub_factory_ui_text,
    scrub_schema_student_copy,
)

_REPO = Path(__file__).resolve().parents[2]


def _walk_strings(obj, path: str = "") -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.extend(_walk_strings(v, f"{path}.{k}" if path else str(k)))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out.extend(_walk_strings(v, f"{path}[{i}]"))
    elif isinstance(obj, str):
        out.append((path, obj))
    return out


class StudentFacingCopyTests(unittest.TestCase):
    def test_shop_marketplace_schema_has_no_factory_meta(self) -> None:
        spec = attach_accept(
            {
                "domain": "DOM-SHOP",
                "title": "多商家电商平台",
                "archetype": "ARCH-TRADE",
                "capabilities": [],
            },
            "多商家入驻与店铺管理；客服模块（与商家在线沟通）；留言反馈",
        )
        schema = scrub_schema_student_copy(spec.get("schema") or {})
        surfaces = {
            "labels": schema.get("labels"),
            "menus": schema.get("menus"),
            "auth": schema.get("auth"),
            "registerHint": schema.get("registerHint"),
            "homeCards": schema.get("homeCards"),
            "notice": schema.get("notice"),
            "seeds": schema.get("seeds"),
        }
        for path, text in _walk_strings(surfaces):
            for bad in FACTORY_UI_FORBIDDEN:
                self.assertNotIn(bad, text, msg=f"{path}: {text!r}")
            self.assertFalse(factory_ui_polluted(text), msg=f"{path}: {text!r}")
        self.assertEqual(find_factory_ui_hits(surfaces), [])

    def test_guestbook_lead_is_product_copy(self) -> None:
        from app.bake.schema.builders_slot import _shop_schema

        schema = _shop_schema("多商家电商平台", "商家入驻与店铺管理")
        lead = (schema.get("labels") or {}).get("guestbookPageLead") or ""
        self.assertTrue(lead)
        self.assertNotIn("商家端", lead)
        self.assertNotIn("双通道", lead)
        self.assertNotIn("分通道", lead)

    def test_ensure_spec_schema_scrubs_shop_demo_pay_hint(self) -> None:
        """场景皮域重编壳不得把 builders 脏句带进评测用 schema。"""
        from app.bake.domain_schema import ensure_spec_schema

        spec = ensure_spec_schema(
            {
                "domain": "DOM-SHOP",
                "title": "多商家电商平台",
                "archetype": "ARCH-TRADE",
                "accept": "full",
                "proposal_text": "多商家入驻与在线支付",
                "schema": {"labels": {"appName": "店"}, "capabilities": []},
            }
        )
        hint = ((spec.get("schema") or {}).get("labels") or {}).get("demoPayHint") or ""
        self.assertNotIn("不对接", hint)
        self.assertNotIn("支付宝", hint)
        self.assertNotIn("微信", hint)
        self.assertIn("余额", hint)
        self.assertFalse(factory_ui_polluted(hint))

    def test_scrub_rewrites_legacy_alipay_wechat_pay_hint(self) -> None:
        """旧「请选支付宝或微信…」无余额口径 → 洗成账户余额扣款说明。"""
        from app.bake.domain_schema import scrub_schema_student_copy

        clean = scrub_schema_student_copy(
            {"labels": {"demoPayHint": "请选择支付宝或微信支付完成下单。"}}
        )
        hint = (clean.get("labels") or {}).get("demoPayHint") or ""
        self.assertNotIn("支付宝", hint)
        self.assertNotIn("微信", hint)
        self.assertIn("余额", hint)

    def test_scrub_strips_legacy_factory_leads(self) -> None:
        dirty = {
            "dmShopCs": True,
            "dmPeerMode": "merchant",
            "labels": {
                "guestbookPageLead": "买家向平台留言；商家走商家端「留言反馈」与平台沟通（双通道，非即时通讯）。",
                "dmPageLead": "与店铺客服一对一沟通（短轮询私信，非即时通讯）。",
                "demoPayHint": "在线支付完成本单（本系统内支付流程，不对接银行）。",
                "dmPageTitle": "客服",
                "eSignLead": "上传签章图完成签署；非 CA、非法大大等第三方电子签平台。",
            },
            "seeds": {
                "noticeBody": "提供留言反馈双轨沟通机制；支持模拟支付。",
            },
        }
        clean = scrub_schema_student_copy(dirty)
        self.assertNotIn("dmPeerMode", clean)
        labs = clean["labels"]
        # 脏句不拆分硬凑，整句回退到各键产品 fallback
        self.assertEqual(labs["guestbookPageLead"], "有问题可向平台留言，我们会尽快回复。")
        self.assertFalse(factory_ui_polluted(labs["dmPageLead"]))
        self.assertNotIn("非即时", labs["dmPageLead"])
        self.assertNotIn("短轮询", labs["dmPageLead"])
        self.assertNotIn("本系统内", labs["demoPayHint"])
        self.assertNotIn("非 CA", labs["eSignLead"])
        self.assertNotIn("双轨", clean["seeds"]["noticeBody"])
        self.assertNotIn("模拟支付", clean["seeds"]["noticeBody"])

    def test_scrub_full_dirty_guestbook_falls_back(self) -> None:
        dirty = {
            "labels": {
                "guestbookPageLead": "商家走商家端「留言反馈」与平台沟通（双通道，非即时通讯）。",
            }
        }
        clean = scrub_schema_student_copy(dirty)
        self.assertEqual(
            clean["labels"]["guestbookPageLead"],
            "有问题可向平台留言，我们会尽快回复。",
        )

    def test_scrub_keeps_clean_short_titles(self) -> None:
        self.assertEqual(scrub_factory_ui_text("客服", fallback="私信"), "客服")
        self.assertEqual(
            scrub_factory_ui_text(
                "与店铺客服一对一沟通（短轮询私信，非即时通讯）。",
                fallback="与其他用户一对一沟通。",
            ),
            "与店铺客服一对一沟通。",
        )

    def test_skeleton_vue_may_keep_factory_notes(self) -> None:
        """骨架可脏（学生看不见源仓）；清洗必须能把同文案洗净。"""
        from app.bake.domain_schema import scrub_vue_source_student_copy, text_has_factory_ui_forbidden

        dirty = (
            '<div v-if="demoPay" class="loy-line muted">'
            "支付宝 / 微信在线支付（不对接商户 SDK，仍扣账户余额）</div>\n"
            "|| '选择支付宝或微信并输入支付密码完成本单（不对接商户 SDK，仍扣账户余额）。',\n"
        )
        self.assertTrue(text_has_factory_ui_forbidden(dirty))
        clean = scrub_vue_source_student_copy(dirty)
        self.assertFalse(text_has_factory_ui_forbidden(clean), msg=clean)
        self.assertNotIn("不对接", clean)
        self.assertIn("支付宝 / 微信在线支付", clean)

    def test_login_source_has_no_proposal_words(self) -> None:
        """毕设交源码：登录页不得出现开题报告、DOM 编号。"""
        from app.bake.domain_schema import scrub_vue_source_student_copy

        src = (_REPO / "skeletons" / "baseline" / "frontend" / "src" / "views" / "Login.vue").read_text(
            encoding="utf-8"
        )
        out = scrub_vue_source_student_copy(src)
        self.assertNotIn("开题报告", out)
        self.assertNotIn("DOM-", out)
        self.assertIn("labels.authLead", out)

    def test_student_schema_drops_dom_id(self) -> None:
        from app.bake.domain_schema import strip_student_domain_ids

        out = strip_student_domain_ids(
            {"domain": "DOM-CINEMA", "title": "潮汐演艺票务", "keyword_domain": "DOM-SHOP"}
        )
        self.assertNotIn("domain", out)
        self.assertNotIn("keyword_domain", out)
        self.assertEqual(out["title"], "潮汐演艺票务")

    def test_refresh_vue_scrubs_when_baseline_also_dirty(self) -> None:
        """骨架与工作区同脏时，点清洗须就地 scrub，不能 skip。"""
        import tempfile
        from unittest.mock import patch

        from app.bake.domain_schema import (
            refresh_polluted_vue_from_baseline,
            text_has_factory_ui_forbidden,
        )

        dirty = (
            '<div v-if="demoPay">支付宝 / 微信在线支付（不对接商户 SDK，仍扣账户余额）</div>\n'
            "const x = '选择支付宝或微信并输入支付密码完成本单（不对接商户 SDK，仍扣账户余额）。'\n"
        )
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            ws = Path(td)
            vue = ws / "frontend" / "src" / "views" / "user" / "Cart.vue"
            vue.parent.mkdir(parents=True)
            vue.write_text(dirty, encoding="utf-8")
            base = Path(td) / "sk_root" / "baseline" / "frontend" / "src" / "views" / "user"
            base.mkdir(parents=True)
            (base / "Cart.vue").write_text(dirty, encoding="utf-8")
            with patch(
                "app.core.config.get_settings",
                return_value=type("S", (), {"skeletons_dir": Path(td) / "sk_root"})(),
            ):
                written = refresh_polluted_vue_from_baseline(ws)
            self.assertEqual(written, ["frontend/src/views/user/Cart.vue"])
            out = vue.read_text(encoding="utf-8")
            self.assertFalse(text_has_factory_ui_forbidden(out), msg=out)
            self.assertNotIn("不对接", out)

    def test_refresh_polluted_vue_from_baseline(self) -> None:
        """旧工作区 Vue 脏、现网骨架干净 → 覆写，不必重 bake。"""
        import tempfile
        from unittest.mock import patch

        from app.bake.domain_schema import refresh_polluted_vue_from_baseline

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            ws = Path(td)
            dirty = ws / "frontend" / "src" / "views" / "ESignMine.vue"
            dirty.parent.mkdir(parents=True)
            dirty.write_text(
                '<p class="lead">上传签章图；非 CA、非法大大等第三方电子签平台。</p>\n',
                encoding="utf-8",
            )
            base = Path(td) / "sk_root" / "baseline" / "frontend" / "src" / "views"
            base.mkdir(parents=True)
            (base / "ESignMine.vue").write_text(
                '<p class="lead">{{ eSignLead }}</p>\n'
                "/** §3：开题挂了才出；软皮注记 */\n",
                encoding="utf-8",
            )
            with patch(
                "app.core.config.get_settings",
                return_value=type("S", (), {"skeletons_dir": Path(td) / "sk_root"})(),
            ):
                written = refresh_polluted_vue_from_baseline(ws)
            self.assertEqual(written, ["frontend/src/views/ESignMine.vue"])
            out = dirty.read_text(encoding="utf-8")
            self.assertNotIn("非 CA", out)
            # 回拷基线不得把工厂注记注释带进学生包
            self.assertNotIn("§3", out)
            self.assertNotIn("开题", out)
            self.assertNotIn("软皮", out)

    def test_refresh_polluted_vue_replaces_demo_wording(self) -> None:
        """工作区「演示密码」脏、骨架已净 → 清洗覆写，不必重 bake。"""
        import tempfile
        from unittest.mock import patch

        from app.bake.domain_schema import refresh_polluted_vue_from_baseline

        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            ws = Path(td)
            dirty = ws / "frontend" / "src" / "views" / "user" / "MyOrders.vue"
            dirty.parent.mkdir(parents=True)
            dirty.write_text(
                '<el-input placeholder="演示密码，至少 4 位" />\n',
                encoding="utf-8",
            )
            base = Path(td) / "sk_root" / "baseline" / "frontend" / "src" / "views" / "user"
            base.mkdir(parents=True)
            (base / "MyOrders.vue").write_text(
                '<el-input placeholder="请输入支付密码（至少 4 位）" />\n',
                encoding="utf-8",
            )
            with patch(
                "app.core.config.get_settings",
                return_value=type("S", (), {"skeletons_dir": Path(td) / "sk_root"})(),
            ):
                written = refresh_polluted_vue_from_baseline(ws)
            self.assertEqual(written, ["frontend/src/views/user/MyOrders.vue"])
            self.assertNotIn("演示密码", dirty.read_text(encoding="utf-8"))

    def test_scrub_demo_password_phrase(self) -> None:
        from app.bake.domain_schema import scrub_factory_ui_text

        self.assertEqual(
            scrub_factory_ui_text("演示密码，至少 4 位", fallback="支付密码"),
            "支付密码，至少 4 位。",
        )

    def test_scrub_vue_script_clears_mock_pay_literal(self) -> None:
        """脚本字面量「模拟支付」须洗掉，不能 lit=body 原样留下。"""
        from app.bake.domain_schema import scrub_vue_source_student_copy, text_has_factory_ui_forbidden

        src = (
            "<template><div/></template>\n"
            "<script setup>\n"
            "const noticeText = '下单后可在「我的订单」查看进度。支付为系统内模拟支付。'\n"
            "</script>\n"
        )
        out = scrub_vue_source_student_copy(src)
        self.assertNotIn("模拟支付", out)
        self.assertFalse(text_has_factory_ui_forbidden(out), msg=out)
        self.assertIn("我的订单", out)

    def test_refresh_js_never_overwrites_app_delivered(self) -> None:
        """appDelivered 是 bake 产物；禁词误判时也不得用骨架空壳盖掉。"""
        import tempfile
        from unittest.mock import patch

        from app.bake.domain_schema import refresh_polluted_js_from_baseline

        baked = (
            "export const APP_DELIVERED = {\n"
            "  title: '方木健身用品电商平台',\n"
            "  domain: 'DOM-SHOP',\n"
            "  flavor: 'fitness',\n"
            "  schema: { labels: { appName: '方木健身', stallLead: '订单与资产旁路入口' } },\n"
            "}\n"
        )
        empty_skel = (
            "export const APP_DELIVERED = {\n"
            "  title: '',\n"
            "  domain: '',\n"
            "  flavor: 'generic',\n"
            "  schema: { labels: { appName: '' } },\n"
            "}\n"
        )
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            ws = Path(td)
            fe = ws / "frontend" / "src"
            fe.mkdir(parents=True)
            ad = fe / "appDelivered.js"
            ad.write_text(baked, encoding="utf-8")
            base = Path(td) / "sk_root" / "baseline" / "frontend" / "src"
            base.mkdir(parents=True)
            (base / "appDelivered.js").write_text(empty_skel, encoding="utf-8")
            with patch(
                "app.core.config.get_settings",
                return_value=type("S", (), {"skeletons_dir": Path(td) / "sk_root"})(),
            ):
                written = refresh_polluted_js_from_baseline(ws)
            self.assertNotIn("frontend/src/appDelivered.js", written)
            out = ad.read_text(encoding="utf-8")
            self.assertIn("方木健身用品电商平台", out)
            self.assertIn("DOM-SHOP", out)
            self.assertNotEqual(out, empty_skel)

    def test_refresh_js_clears_bypass_lead_in_portal_shell_nav(self) -> None:
        """p3copy 扫 utils JS：旁路导语必须被清洗（不能只 scrub Vue）。"""
        import tempfile
        from unittest.mock import patch

        from app.bake.domain_schema import refresh_polluted_js_from_baseline
        from app.bake.gates.evaluate import _student_copy_hits

        dirty = (
            "export function accountFaceCopy(face) {\n"
            "  const table = {\n"
            "    stall: { title: '我的账户', lead: '订单与资产旁路入口，以及上方外观设置。' },\n"
            "  }\n"
            "  return table[face]\n"
            "}\n"
        )
        clean = (
            "export function accountFaceCopy(face) {\n"
            "  const table = {\n"
            "    stall: { title: '我的账户', lead: '收藏、地址和优惠相关入口都在这里。' },\n"
            "  }\n"
            "  return table[face]\n"
            "}\n"
        )
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            ws = Path(td)
            js = ws / "frontend" / "src" / "utils" / "portalShellNav.js"
            js.parent.mkdir(parents=True)
            js.write_text(dirty, encoding="utf-8")
            base = Path(td) / "sk_root" / "baseline" / "frontend" / "src" / "utils"
            base.mkdir(parents=True)
            (base / "portalShellNav.js").write_text(clean, encoding="utf-8")
            self.assertTrue(
                _student_copy_hits(ws, {"schema": {}}),
                "precondition: dirty js must hit p3copy",
            )
            with patch(
                "app.core.config.get_settings",
                return_value=type("S", (), {"skeletons_dir": Path(td) / "sk_root"})(),
            ):
                written = refresh_polluted_js_from_baseline(ws)
            self.assertEqual(written, ["frontend/src/utils/portalShellNav.js"])
            self.assertEqual(_student_copy_hits(ws, {"schema": {}}), [])
            self.assertNotIn("旁路", js.read_text(encoding="utf-8"))

    def test_write_schema_artifacts_syncs_public_copy(self) -> None:
        """根 schema 洗净时必须同步 public 副本，否则 p3copy 仍红。"""
        import json
        import tempfile

        from app.bake.domain_schema import write_schema_artifacts
        from app.bake.gates.evaluate import _student_copy_hits

        dirty = "选择支付宝或微信并输入支付密码完成本单（不对接商户 SDK，仍扣账户余额）。"
        schema = {
            "version": 1,
            "title": "测试店",
            "labels": {"demoPayHint": dirty, "appName": "测试店"},
            "menus": {"admin": [], "portal": [], "user": []},
            "capabilities": [],
            "entities": {},
            "seeds": {},
        }
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            ws = Path(td)
            pub = ws / "frontend" / "public" / "domain.schema.json"
            pub.parent.mkdir(parents=True)
            pub.write_text(json.dumps(schema, ensure_ascii=False), encoding="utf-8")
            written = write_schema_artifacts(ws, schema)
            self.assertIn("frontend/public/domain.schema.json", written)
            pub_text = pub.read_text(encoding="utf-8")
            self.assertNotIn("不对接", pub_text)
            root = json.loads((ws / "domain.schema.json").read_text(encoding="utf-8"))
            hits = _student_copy_hits(ws, {"schema": root})
            self.assertEqual(hits, [], msg=str(hits))

    def test_scrub_project_student_copy_rewrites_disk(self) -> None:
        """出包后一键清洗：只编排 emit（内含 scrub），不另写清洗规则。"""
        import json
        import tempfile
        from types import SimpleNamespace
        from unittest.mock import patch

        from app.services.student_copy import scrub_project_student_copy

        dirty_lead = "买家向平台留言；商家走商家端「留言反馈」与平台沟通（双通道，非即时通讯）。"
        schema = {
            "version": 1,
            "title": "测试店",
            "capabilities": [],
            "labels": {
                "appName": "测试店",
                "guestbookPageLead": dirty_lead,
            },
            "menus": {"admin": [], "portal": []},
        }
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            ws = Path(td)
            (ws / "domain.schema.json").write_text(
                json.dumps(schema, ensure_ascii=False), encoding="utf-8"
            )
            proj = SimpleNamespace(
                spec={"title": "测试店", "domain": "DOM-GENERIC", "schema": schema},
                gates={},
                checklist=[],
                zip_path=str(ws / "out.zip"),
                zip_ready=True,
                workspace_path=str(ws),
                status="generated",
                delivery_mark="none",
            )

            def _fake_emit(workspace, spec):
                # 与真实 emit 一致：调用同源 scrub 再落盘
                cleaned = scrub_schema_student_copy(dict(spec.get("schema") or {}))
                (workspace / "domain.schema.json").write_text(
                    json.dumps(cleaned, ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )
                return ["domain.schema.json"]

            with (
                patch(
                    "app.services.student_copy.project_svc.workspace_or_reason",
                    return_value=(ws, None),
                ),
                patch(
                    "app.services.student_copy.emit_schema_to_workspace",
                    side_effect=_fake_emit,
                ),
                patch(
                    "app.services.student_copy.refresh_polluted_vue_from_baseline",
                    return_value=[],
                ),
                patch(
                    "app.services.student_copy.refresh_polluted_js_from_baseline",
                    return_value=[],
                ),
                patch(
                    "app.services.student_copy.close_student_pack_before_gates",
                    return_value={
                        "notes_scrubbed": ["fe:utils/portalShellNav.js"],
                        "deleted": [],
                    },
                ) as heal_mock,
                patch(
                    "app.services.student_copy.project_svc.touch_json_fields",
                    return_value=None,
                ),
                patch(
                    "app.services.student_copy.project_svc.gates_allow_delivery",
                    return_value=True,
                ),
                patch(
                    "app.services.student_copy.project_svc.delivery_block_reason",
                    return_value=None,
                ),
                patch(
                    "app.services.student_copy.evaluate_domain_gates",
                    return_value={
                        "p3copy": {
                            "ok": True,
                            "label": "学生可见文案无工厂腔",
                            "desc": "ok",
                            "detail": {"hits": []},
                        },
                        "p3s": {"ok": True, "label": "语义", "desc": "ok", "detail": {}},
                        "p3lean": {
                            "ok": True,
                            "label": "交付包洁净检查",
                            "desc": "ok",
                            "detail": {},
                        },
                        "overall": True,
                        "zip_allowed": True,
                        "checklist": [],
                    },
                ),
            ):
                out = scrub_project_student_copy(proj)

            disk = json.loads((ws / "domain.schema.json").read_text(encoding="utf-8"))
            self.assertNotIn("双通道", disk["labels"]["guestbookPageLead"])
            self.assertTrue(out["copy_ok"])
            self.assertTrue(out["lean_ok"])
            heal_mock.assert_called_once()
            self.assertIn("fe:utils/portalShellNav.js", out["notes_scrubbed"])
            self.assertFalse(proj.zip_ready)

    def test_scrub_project_prunes_side_rail_when_not_marketplace(self) -> None:
        """非市集包清洗须裁掉 PortalSideRail，否则 p3lean 壳件红。"""
        import json
        import tempfile
        from types import SimpleNamespace
        from unittest.mock import patch

        from app.bake.pack_prune import scan_shell_chrome_leaks
        from app.services.student_copy import scrub_project_student_copy

        schema = {
            "version": 1,
            "title": "校医院挂号",
            "capabilities": [],
            "labels": {"appName": "校医院"},
            "menus": {"admin": [], "portal": []},
        }
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            ws = Path(td)
            (ws / "domain.schema.json").write_text(
                json.dumps(schema, ensure_ascii=False), encoding="utf-8"
            )
            (ws / "spec.json").write_text(
                json.dumps(
                    {
                        "domain": "DOM-HOSPITAL",
                        "title": "校医院挂号",
                        "shell_nav_style": "storefront",
                        "schema": schema,
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            fe = ws / "frontend" / "src"
            (fe / "components").mkdir(parents=True)
            (fe / "layouts").mkdir(parents=True)
            (fe / "components" / "PortalSideRail.vue").write_text(
                "<template><aside/></template>\n", encoding="utf-8"
            )
            (fe / "layouts" / "PortalLayout.vue").write_text(
                "<template><PortalSideRail /></template>\n"
                "<script setup>\n"
                "import PortalSideRail from '../components/PortalSideRail.vue'\n"
                "</script>\n",
                encoding="utf-8",
            )
            self.assertTrue(
                scan_shell_chrome_leaks(
                    ws, {"shell_nav_style": "storefront", "domain": "DOM-HOSPITAL"}
                )
            )

            proj = SimpleNamespace(
                spec={
                    "title": "校医院挂号",
                    "domain": "DOM-HOSPITAL",
                    "shell_nav_style": "storefront",
                    "schema": schema,
                },
                gates={},
                checklist=[],
                zip_path=None,
                zip_ready=False,
                workspace_path=str(ws),
                status="generated",
                delivery_mark="none",
            )

            with (
                patch(
                    "app.services.student_copy.project_svc.workspace_or_reason",
                    return_value=(ws, None),
                ),
                patch(
                    "app.services.student_copy.emit_schema_to_workspace",
                    return_value=["domain.schema.json"],
                ),
                patch(
                    "app.services.student_copy.refresh_polluted_vue_from_baseline",
                    return_value=[],
                ),
                patch(
                    "app.services.student_copy.project_svc.touch_json_fields",
                    return_value=None,
                ),
                patch(
                    "app.services.student_copy.project_svc.gates_allow_delivery",
                    return_value=True,
                ),
                patch(
                    "app.services.student_copy.project_svc.delivery_block_reason",
                    return_value=None,
                ),
                patch(
                    "app.services.student_copy.evaluate_domain_gates",
                    side_effect=lambda _ws, _spec: {
                        "p3copy": {"ok": True, "desc": "ok", "detail": {"hits": []}},
                        "p3s": {"ok": True, "desc": "ok", "detail": {}},
                        "p3lean": {
                            "ok": not scan_shell_chrome_leaks(
                                _ws, {"shell_nav_style": "storefront"}
                            ),
                            "desc": "lean",
                            "detail": {
                                "chrome": scan_shell_chrome_leaks(
                                    _ws, {"shell_nav_style": "storefront"}
                                )
                            },
                        },
                        "overall": True,
                        "zip_allowed": True,
                        "checklist": [],
                    },
                ),
            ):
                out = scrub_project_student_copy(proj)

            self.assertFalse(
                (fe / "components" / "PortalSideRail.vue").is_file()
            )
            self.assertTrue(out["lean_ok"])
            self.assertTrue(out.get("chrome_pruned"))
            layout = (fe / "layouts" / "PortalLayout.vue").read_text(encoding="utf-8")
            self.assertNotIn("PortalSideRail", layout)

    def test_scrub_project_clears_factory_notes_in_js_css(self) -> None:
        """清洗文案必须抹 js/css 工厂注记，不能只动 Vue。"""
        import json
        import tempfile
        from types import SimpleNamespace
        from unittest.mock import patch

        from app.bake.pack_prune import scan_factory_notes_leaks
        from app.services.student_copy import scrub_project_student_copy

        schema = {
            "version": 1,
            "title": "测试店",
            "capabilities": [],
            "labels": {"appName": "测试店"},
            "menus": {"admin": [], "portal": []},
        }
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as td:
            ws = Path(td)
            (ws / "domain.schema.json").write_text(
                json.dumps(schema, ensure_ascii=False), encoding="utf-8"
            )
            fe = ws / "frontend" / "src"
            (fe / "utils").mkdir(parents=True)
            (fe / "styles").mkdir(parents=True)
            (fe / "utils" / "portalShellNav.js").write_text(
                "/** 开题 schemaMenus；§3 摆法 */\nexport const X = 1\n",
                encoding="utf-8",
            )
            (fe / "styles" / "layout.css").write_text(
                "/* 顶栏只放 §3 主路径；软皮 */\n.a{}\n",
                encoding="utf-8",
            )
            (fe / "utils" / "notify.js").write_text(
                "/** 学生可见，无工厂腔。 */\nexport function n(){}\n",
                encoding="utf-8",
            )
            self.assertTrue(scan_factory_notes_leaks(ws))

            proj = SimpleNamespace(
                spec={"title": "测试店", "domain": "DOM-GENERIC", "schema": schema},
                gates={},
                checklist=[],
                zip_path=None,
                zip_ready=False,
                workspace_path=str(ws),
                status="generated",
                delivery_mark="none",
            )

            with (
                patch(
                    "app.services.student_copy.project_svc.workspace_or_reason",
                    return_value=(ws, None),
                ),
                patch(
                    "app.services.student_copy.emit_schema_to_workspace",
                    return_value=["domain.schema.json"],
                ),
                patch(
                    "app.services.student_copy.refresh_polluted_vue_from_baseline",
                    return_value=[],
                ),
                patch(
                    "app.services.student_copy.project_svc.touch_json_fields",
                    return_value=None,
                ),
                patch(
                    "app.services.student_copy.project_svc.gates_allow_delivery",
                    return_value=True,
                ),
                patch(
                    "app.services.student_copy.project_svc.delivery_block_reason",
                    return_value=None,
                ),
                patch(
                    "app.services.student_copy.evaluate_domain_gates",
                    side_effect=lambda _ws, _spec: {
                        "p3copy": {"ok": True, "desc": "ok", "detail": {"hits": []}},
                        "p3s": {"ok": True, "desc": "ok", "detail": {}},
                        "p3lean": {
                            "ok": not scan_factory_notes_leaks(_ws),
                            "desc": "lean",
                            "detail": {"factory_notes": scan_factory_notes_leaks(_ws)},
                        },
                        "overall": True,
                        "zip_allowed": True,
                        "checklist": [],
                    },
                ),
            ):
                out = scrub_project_student_copy(proj)

            self.assertEqual(scan_factory_notes_leaks(ws), [])
            self.assertTrue(out["lean_ok"])
            nav = (fe / "utils" / "portalShellNav.js").read_text(encoding="utf-8")
            self.assertNotIn("开题", nav)
            self.assertIn("export const X = 1", nav)


if __name__ == "__main__":
    unittest.main()
