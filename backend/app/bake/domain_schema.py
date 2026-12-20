"""Domain Schema 组装：accept / merge / 校验；模板见 schema.templates，档案见 profile_fields。"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

from app.bake.capabilities import CAPABILITIES, compose_out_of_mvp, implemented_capability_ids, resolve_accept
from app.bake.domains import DOMAIN_CAPABILITIES
from app.bake.schema.templates import (  # re-export
    SCHEMA_BUILDERS,
    product_name_from_title,
    generic_schema,
)
from app.bake.profile_fields import attach_profile_fields

# 哪些 domain 仍有 skeletons/domains 厚叠加（空 = 全部走 baseline 薄壳）
DOMAINS_WITH_OVERLAY = frozenset()

# 基线通用壳已覆盖的能力 = CAPABILITIES 中 status=implemented（单一真源）
BASELINE_RUNTIME_CAPS = frozenset(implemented_capability_ids())


def baseline_runtime_covers(
    domain: str,
    archetype: str | None = None,
    archetypes: list[str] | None = None,
) -> bool:
    """所需能力均落在基线已实现积木内（无需厚 overlay）。"""
    req = set(required_capabilities(domain, archetype, archetypes=archetypes))
    if not req:
        return True
    return req <= BASELINE_RUNTIME_CAPS


def proposal_scan_text(spec: dict[str, Any] | None, *, limit: int = 12000) -> str:
    """开题扫词正文：proposal_text 优先，否则拼 proposal 的摘要/功能行/摘录。

    只取 excerpt 会漏掉 feature_lines，导致能力岛（如 digital_goods）误粘旧 cap。
    """
    if not isinstance(spec, dict):
        return ""
    raw = spec.get("proposal_text")
    if isinstance(raw, str) and raw.strip():
        return raw.strip()[:limit]
    prop = spec.get("proposal")
    if isinstance(prop, str) and prop.strip():
        return prop.strip()[:limit]
    if not isinstance(prop, dict):
        return str(spec.get("title") or "").strip()[:limit]
    parts: list[str] = []
    for key in ("title", "background", "summary", "text", "excerpt"):
        v = prop.get(key)
        if v:
            parts.append(str(v).strip())
    for line in prop.get("feature_lines") or []:
        s = str(line).strip()
        if s:
            parts.append(s)
    blob = "\n".join(parts).strip()
    if not blob:
        blob = str(spec.get("title") or "").strip()
    return blob[:limit]


# 主数据菜单 key（领域实体管理，总管专属）
MASTER_MENU_KEYS = frozenset({"archive", "category", "lookup_site", "lookup_type"})
REQUIRED_SUPER_MENU_KEYS = frozenset({"users", "content"})
# 多商家商城：商品/活动对商家开放（builders_slot 显式 superOnly=false），不强制超管
MARKETPLACE_MERCHANT_MENU_KEYS = frozenset({"archive", "content"})
# 办理岗显式授予的主数据菜单：staff_posts 的岗位 pack 会把它从 superOnly 放开
# （现状仅 DOM-EVAL 评教员维护评教课程；见 staff_posts content_ops）
CLERK_OPEN_MASTER_MENU_KEYS = frozenset({"archive"})
CLERK_OPEN_MASTER_DOMAINS = frozenset({"DOM-EVAL"})


def _clerk_pack_opens_master_menu(schema: dict[str, Any], key: str) -> bool:
    """岗位 packs 是否显式授予该主数据菜单（与 staff_posts 放行口径一致）。"""
    roles = schema.get("roles") if isinstance(schema.get("roles"), dict) else {}
    posts = roles.get("staff_posts")
    if not isinstance(posts, list) or not posts:
        return False
    from app.bake.staff_posts import PACK_ADMIN_MENUS

    pack_menus = schema.get("staffPackMenus") if isinstance(schema.get("staffPackMenus"), dict) else {}
    for p in posts:
        if not isinstance(p, dict):
            continue
        for pk in p.get("packs") or []:
            menus = pack_menus.get(pk)
            if not isinstance(menus, list):
                menus = list(PACK_ADMIN_MENUS.get(str(pk)) or ())
            if key in menus:
                return True
    return False


def sync_cap_surfaces(schema: dict[str, Any]) -> None:
    """出包收束：通用菜单/硬拦旗标 + 各能力岛自己补表面（互不塞皮文案）。"""
    if not isinstance(schema, dict):
        return
    from app.bake.features.dm import sync_dm_surface_from_caps
    from app.bake.features.lostfound import sync_lostfound_surface_from_caps
    from app.bake.features.ticket_flow_opts import sync_material_check_surface_from_caps
    from app.bake.schema.hard_assert_ui import (
        assert_hard_assert_ui_aligned,
        sync_hard_assert_ui_from_caps,
    )
    from app.bake.schema.menu_utils import sync_user_menus_from_caps

    sync_user_menus_from_caps(schema)
    sync_hard_assert_ui_from_caps(schema)
    sync_dm_surface_from_caps(schema)
    sync_material_check_surface_from_caps(schema)
    sync_lostfound_surface_from_caps(schema)
    # 收束末自检：漏登记 / sync 被旁路时工厂当场红灯，不把病包留给启动
    assert_hard_assert_ui_aligned(schema)


def build_domain_schema(
    title: str,
    domain: str,
    archetype: str | None = None,
    archetypes: list[str] | None = None,
    *,
    proposal_text: str = "",
) -> dict[str, Any]:
    from app.bake.staff_posts import attach_staff_posts

    if domain == "DOM-GENERIC":
        from app.bake.archetype_shells import finalize_generic_schema

        return finalize_generic_schema(
            title, archetype, archetypes, proposal_text=proposal_text
        )
    builder = SCHEMA_BUILDERS.get(domain, lambda t: generic_schema(t, domain))
    if domain in SCHEMA_BUILDERS:
        # 全域双扫：题名+正文一律传入；旧 builder 无该参则回退
        try:
            schema = builder(title, proposal_text=proposal_text)
        except TypeError:
            schema = builder(title)
    else:
        schema = generic_schema(title, domain)
    schema = attach_profile_fields(
        schema, domain, title=title, proposal_text=proposal_text
    )
    schema = attach_staff_posts(
        schema,
        domain,
        archetype,
        archetypes,
        proposal_text=proposal_text,
        title=title,
    )
    from app.bake.features.temporal_field import apply_soft_calendar_types

    apply_soft_calendar_types(schema, proposal_text)
    from app.bake.features.apply_role_leads import ensure_apply_role_leads
    from app.bake.features.approve_role_leads import ensure_approve_role_leads
    from app.bake.features.borrow_role_leads import ensure_borrow_role_leads
    from app.bake.features.content_role_leads import ensure_content_role_leads
    from app.bake.features.follow_role_leads import ensure_follow_role_leads
    from app.bake.features.interact_role_leads import ensure_interact_role_leads
    from app.bake.features.repair_role_leads import ensure_repair_role_leads

    ensure_borrow_role_leads(schema, domain=domain)
    ensure_repair_role_leads(schema, domain=domain)
    ensure_follow_role_leads(schema, domain=domain)
    ensure_approve_role_leads(schema, domain=domain)
    ensure_apply_role_leads(schema, domain=domain)
    ensure_content_role_leads(schema, domain=domain)
    ensure_interact_role_leads(schema, domain=domain)
    from app.services.status_copy import apply_status_copy_to_schema
    from app.services.dict_values import apply_dict_values_to_schema
    from app.services.demo_scripts import apply_demo_script_to_schema
    from app.services.error_copy import apply_error_copy_to_schema
    from app.services.widget_hints import apply_widget_hints_to_schema
    from app.services.rule_params import apply_rule_params_to_schema
    from app.services.er_edge_copy import apply_er_edge_copy_to_schema
    from app.services.demo_accounts import apply_demo_accounts_to_schema
    from app.services.diagram_titles import apply_diagram_titles_to_schema

    schema = apply_status_copy_to_schema(schema, domain)
    skin = ""
    if domain == "DOM-SHOP":
        from app.bake.scene_scan import shop_retail_niche

        skin = shop_retail_niche(title, proposal_text) or ""
    schema = apply_dict_values_to_schema(schema, domain, skin_id=skin)
    schema = apply_demo_script_to_schema(schema, domain, skin_id=skin)
    schema = apply_error_copy_to_schema(schema)
    schema = apply_widget_hints_to_schema(schema)
    schema = apply_rule_params_to_schema(schema, domain)
    schema = apply_er_edge_copy_to_schema(schema)
    schema = apply_demo_accounts_to_schema(schema, domain)
    schema = apply_diagram_titles_to_schema(schema, domain)
    return schema


def required_capabilities(
    domain: str,
    archetype: str | None = None,
    archetypes: list[str] | None = None,
) -> list[str]:
    if domain == "DOM-GENERIC" and (archetype or archetypes):
        from app.bake.archetype_shells import shell_capabilities

        return shell_capabilities(archetype, archetypes=archetypes)
    return list(DOMAIN_CAPABILITIES.get(domain, DOMAIN_CAPABILITIES["DOM-GENERIC"]))


def _merge_baseline_tags(spec: dict[str, Any]) -> None:
    from app.bake.catalog import BASELINE_TAGS

    baseline = list(spec.get("baseline") or [])
    for tag in BASELINE_TAGS:
        if tag not in baseline:
            baseline.append(tag)
    spec["baseline"] = baseline


def _sync_named_domain_from_catalog(spec: dict[str, Any], dom: dict[str, Any]) -> None:
    """结构性字段以 catalog 为准；保留题面 out_of_mvp 附加项。"""
    catalog_gate = dom.get("gate")
    if catalog_gate:
        spec["gate"] = copy.deepcopy(catalog_gate)
    if "runtime" in dom:
        spec["runtime"] = copy.deepcopy(dom.get("runtime") or {})
    if dom.get("flows"):
        spec["flows"] = list(dom["flows"])
    if dom.get("roles"):
        spec["roles"] = list(dom["roles"])
    if dom.get("entities"):
        spec["entities"] = list(dom["entities"])

    cat_feats = copy.deepcopy(dom.get("features") or [])
    if not cat_feats:
        return
    cat_names = {f.get("name") for f in cat_feats if isinstance(f, dict)}
    extras = [
        f
        for f in (spec.get("features") or [])
        if isinstance(f, dict)
        and f.get("status") == "out_of_mvp"
        and f.get("name") not in cat_names
    ]
    spec["features"] = cat_feats + extras


def ensure_spec_schema(spec: dict[str, Any] | None) -> dict[str, Any]:
    """旧项目补齐；gate/features/runtime 等结构性字段以 catalog 为准，避免契约漂移误杀。"""
    from app.bake.catalog import DOMAINS

    spec = dict(spec or {})
    domain = spec.get("domain") or "DOM-GENERIC"
    archetype = spec.get("archetype") or "ARCH-CRUD"
    title = spec.get("title") or "毕设系统"
    _merge_baseline_tags(spec)
    # GENERIC：按 ARCH-* 重绑壳（runtime/gate/features/capabilities/schema/岗位）
    if domain == "DOM-GENERIC":
        from app.bake.archetype_shells import apply_generic_shell

        prop_body = proposal_scan_text(spec)
        spec = apply_generic_shell(spec, proposal_text=prop_body)
        _merge_baseline_tags(spec)
    else:
        dom = DOMAINS.get(domain) or DOMAINS["DOM-GENERIC"]
        _sync_named_domain_from_catalog(spec, dom)
        arches = list(spec.get("archetypes") or [archetype])
        prop_body = proposal_scan_text(spec)
        from app.bake.match_path_axes import match_path_override_scope

        # 具名域一律按开题重编壳（题名+正文双扫）；通用壳仍走 stale 分支
        # 须带 match_path 覆盖：否则生成前重编会丢掉运营台手改的身份/入口
        path = spec.get("match_path") if isinstance(spec.get("match_path"), dict) else {}
        stale_or_missing = (
            not isinstance(spec.get("schema"), dict) or not spec["schema"].get("labels")
        )
        with match_path_override_scope(
            domain, path.get("scene"), path.get("entry")
        ):
            if stale_or_missing or domain in SCHEMA_BUILDERS:
                spec["schema"] = build_domain_schema(
                    title,
                    domain,
                    archetype=archetype,
                    archetypes=arches,
                    proposal_text=prop_body,
                )
            else:
                # 资料页身份随开题场景；有 profile 时也重绑，避免旧壳校园身份残留
                spec["schema"] = attach_profile_fields(
                    spec["schema"],
                    domain,
                    title=title,
                    proposal_text=prop_body,
                )
                # 始终重绑岗位表 + allowAppointFromUsers（仅有 staff_posts 的旧壳会漏关任命）
                from app.bake.staff_posts import attach_staff_posts

                spec["schema"] = attach_staff_posts(
                    dict(spec["schema"]),
                    domain,
                    archetype,
                    arches,
                    proposal_text=prop_body,
                    title=title,
                )
    prop_body = proposal_scan_text(spec) or title

    from app.bake.match_path_axes import match_path_override_scope

    path = spec.get("match_path") if isinstance(spec.get("match_path"), dict) else {}
    if not spec.get("accept"):
        with match_path_override_scope(
            domain, path.get("scene"), path.get("entry")
        ):
            spec = attach_accept(spec, prop_body)
    else:
        # accept / 能力已定稿不重判；但 SCHEMA_BUILDERS 会重编壳，必须再过加厚/横切
        # （否则 tradeThicken / T-04 售后原因字典等会在「复制骨架」前被洗掉）
        locked = {
            "accept": spec.get("accept"),
            "accept_reason": spec.get("accept_reason"),
            "missing_capabilities": spec.get("missing_capabilities"),
            "out_of_mvp_signals": spec.get("out_of_mvp_signals"),
            "out_of_mvp": spec.get("out_of_mvp"),
            "capabilities": list(spec.get("capabilities") or []),
        }
        with match_path_override_scope(
            domain, path.get("scene"), path.get("entry")
        ):
            spec = attach_accept(spec, prop_body)
        for key, val in locked.items():
            if key == "capabilities":
                # 并集：锁定能力保留；加厚派生（如 browse_history）不得被冲掉，否则菜单有、路由无
                locked_caps = [str(c) for c in (val or [])]
                attach_caps = [str(c) for c in (spec.get("capabilities") or [])]
                merged: list[str] = []
                seen: set[str] = set()
                for c in locked_caps + attach_caps:
                    if c and c not in seen:
                        seen.add(c)
                        merged.append(c)
                if merged:
                    spec["capabilities"] = merged
                    sch = spec.get("schema")
                    if isinstance(sch, dict):
                        sch["capabilities"] = list(merged)
                continue
            if val is not None:
                spec[key] = val
        sch = spec.get("schema")
        if isinstance(sch, dict) and locked.get("accept") is not None:
            sch["accept"] = locked["accept"]
        # 扫词否决的误开 cap（如 digital_goods）不得被 locked 并集救回
        from app.bake.features.digital_goods import apply_digital_goods_to_spec

        spec = apply_digital_goods_to_spec(spec, prop_body)
    # 学生可见文案：builders 可含工厂注记，出评测/交付前必须洗净，避免 ensure 重编壳又灌脏
    if isinstance(spec.get("schema"), dict):
        spec["schema"] = scrub_schema_student_copy(dict(spec["schema"]))
    return spec


def apply_reservation_options_from_proposal(schema: dict[str, Any], proposal_text: str) -> None:
    """开题若写明人工确认预约，打开 reservation.requireConfirm（默认占坑即确认）。"""
    caps = schema.get("capabilities") or []
    if "slot_reserve" not in caps:
        return
    text = proposal_text or ""
    if not re.search(
        r"人工确认|管理员确认|人工审核|"
        r"预约须?(?:经)?审核|审核通过后(?:再)?(?:预约|挂号|生效)|"
        r"确认后(?:再)?(?:生效|预约|挂号)|待确认后",
        text,
    ):
        return
    entities = schema.setdefault("entities", {})
    resv = entities.get("reservation")
    if isinstance(resv, dict):
        resv["requireConfirm"] = True


def attach_accept(spec: dict[str, Any], proposal_text: str = "") -> dict[str, Any]:
    domain = spec.get("domain", "DOM-GENERIC")
    archetype = spec.get("archetype")
    arches = list(spec.get("archetypes") or ([archetype] if archetype else []))
    req = list(
        spec.get("capabilities")
        or required_capabilities(domain, archetype, archetypes=arches)
    )
    from app.bake.features.archive_log import apply_archive_log_to_spec
    from app.bake.features.audit_log import apply_audit_log_to_spec
    from app.bake.features.message_template import apply_message_template_to_spec
    from app.bake.features.code_qr import apply_code_qr_to_spec
    from app.bake.features.staff_roster import apply_staff_roster_to_spec
    from app.bake.features.room_equipment import apply_room_equipment_to_spec
    from app.bake.features.book_hold import apply_book_hold_to_spec
    from app.bake.features.book_lost import apply_book_lost_to_spec
    from app.bake.features.post_mute import apply_post_mute_to_spec
    from app.bake.features.book_suggest import apply_book_suggest_to_spec
    from app.bake.features.parcel_shelf import apply_parcel_shelf_to_spec
    from app.bake.features.parcel_ship import apply_parcel_ship_to_spec
    from app.bake.features.product_spec import apply_product_spec_to_spec
    from app.bake.features.multi_category import apply_multi_category_to_spec
    from app.bake.features.product_tags import apply_product_tags_to_spec
    from app.bake.features.detail_attrs import apply_detail_attrs_to_spec
    from app.bake.features.favorites import apply_favorites_to_spec
    from app.bake.features.dm import apply_dm_to_spec
    from app.bake.features.exam import apply_exam_to_spec
    from app.bake.features.survey import apply_survey_to_spec
    from app.bake.features.vote import apply_vote_to_spec
    from app.bake.features.doclib import apply_doclib_to_spec
    from app.bake.features.timebank import apply_timebank_to_spec
    from app.bake.features.seat_select import apply_seat_select_to_spec
    from app.bake.features.stock_io import apply_stock_io_to_spec
    from app.bake.features.stock_scrap import apply_stock_scrap_to_spec
    from app.bake.features.e_sign import apply_e_sign_to_spec
    from app.bake.features.core_cap_scan import apply_occupy_span_to_spec
    from app.bake.features.timebank import apply_balance_ledger_to_spec
    from app.bake.features.ticket_flow_opts import apply_material_check_to_spec
    from app.bake.features.lostfound import apply_lostfound_to_spec
    from app.bake.features.guestbook import apply_guestbook_to_spec
    from app.bake.features.item_comment import apply_item_comment_to_spec
    from app.bake.features.ai_assistant import apply_ai_assistant_to_spec
    from app.bake.features.loyalty import apply_loyalty_to_spec
    from app.bake.features.order_extras import apply_order_extras_to_spec
    from app.bake.features.proposal_caps import merge_proposal_capabilities
    from app.bake.features.ux_scan import apply_ux_to_spec
    from app.bake.match_path_axes import match_path_override_scope
    from app.services.proposal import strip_non_dev_sections

    body = strip_non_dev_sections(proposal_text or "")
    req = merge_proposal_capabilities(
        req,
        body,
        domain=domain,
        archetype=archetype,
        archetypes=arches,
        title=str(spec.get("title") or ""),
    )
    decision = resolve_accept(
        req,
        body,
        has_domain_overlay=domain in DOMAINS_WITH_OVERLAY,
        has_baseline_runtime=baseline_runtime_covers(
            domain, archetype, archetypes=arches
        )
        and not (set(req) - BASELINE_RUNTIME_CAPS),
        archetypes=arches,
        domain=domain,
        primary_archetype=archetype,
    )
    # 须吃 match_path：否则 ensure_spec_schema / 二次 attach 会丢掉运营台手改入口
    path = spec.get("match_path") if isinstance(spec.get("match_path"), dict) else {}
    with match_path_override_scope(domain, path.get("scene"), path.get("entry")):
        schema = build_domain_schema(
            spec.get("title") or "毕设系统",
            domain,
            archetype=archetype,
            archetypes=arches,
            proposal_text=body,
        )
    schema = copy.deepcopy(schema)
    schema["capabilities"] = req
    schema["accept"] = decision["accept"]
    schema["missing_capabilities"] = decision["missing_capabilities"]
    schema["out_of_mvp_signals"] = decision["out_of_mvp_signals"]

    apply_reservation_options_from_proposal(schema, body)
    from app.bake.features.ticket_flow_opts import apply_ticket_flow_opts_to_schema

    apply_ticket_flow_opts_to_schema(schema, body)

    # 「本期不做」随域目录 + 开题扫描合成；不把 catalog 列表当写死交付契约
    composed_oos = compose_out_of_mvp(
        domain,
        body,
        scanned_signals=decision["out_of_mvp_signals"],
    )
    signal_set = {str(s) for s in (decision["out_of_mvp_signals"] or [])}
    keep_features = [
        f
        for f in (spec.get("features") or [])
        if not (isinstance(f, dict) and f.get("status") == "out_of_mvp")
    ]
    for item in composed_oos:
        name = f"{item}（开题提及）" if item in signal_set else item
        keep_features.append({"name": name, "status": "out_of_mvp"})

    out = {
        **spec,
        "capabilities": req,
        "accept": decision["accept"],
        "accept_reason": decision["reason"],
        "missing_capabilities": decision["missing_capabilities"],
        "out_of_mvp_signals": decision["out_of_mvp_signals"],
        "out_of_mvp": composed_oos,
        "schema": schema,
        "features": keep_features,
        # bake 扫词/岗位文案用；与 proposal 摘要并存
        "proposal_text": body,
    }
    out = apply_loyalty_to_spec(out, body)
    out = apply_exam_to_spec(out, body)
    out = apply_survey_to_spec(out, body)
    out = apply_vote_to_spec(out, body)
    out = apply_doclib_to_spec(out, body)
    out = apply_timebank_to_spec(out, body)
    out = apply_seat_select_to_spec(out, body)
    out = apply_stock_io_to_spec(out, body)
    out = apply_stock_scrap_to_spec(out, body)
    out = apply_e_sign_to_spec(out, body)
    out = apply_balance_ledger_to_spec(out, body)
    out = apply_occupy_span_to_spec(out, body)
    out = apply_material_check_to_spec(out, body)
    out = apply_lostfound_to_spec(out, body)
    out = apply_guestbook_to_spec(out, body)
    out = apply_item_comment_to_spec(out, body)
    from app.bake.features.user_publish import apply_user_publish_gate_to_spec

    out = apply_user_publish_gate_to_spec(out)
    out = apply_ai_assistant_to_spec(out, body)
    out = apply_dm_to_spec(out, body)
    out = apply_favorites_to_spec(out, body)
    out = apply_ux_to_spec(out, body)
    out = apply_archive_log_to_spec(out, body)
    out = apply_audit_log_to_spec(out, body)
    out = apply_message_template_to_spec(out, body)
    out = apply_code_qr_to_spec(out, body)
    out = apply_staff_roster_to_spec(out, body)
    out = apply_room_equipment_to_spec(out, body)
    out = apply_book_hold_to_spec(out, body)
    out = apply_book_lost_to_spec(out, body)
    out = apply_parcel_shelf_to_spec(out, body)
    out = apply_parcel_ship_to_spec(out, body)
    out = apply_post_mute_to_spec(out, body)
    out = apply_book_suggest_to_spec(out, body)
    out = apply_product_spec_to_spec(out, body)
    out = apply_multi_category_to_spec(out, body)
    out = apply_product_tags_to_spec(out, body)
    out = apply_detail_attrs_to_spec(out, body)
    out = apply_order_extras_to_spec(out, body)
    from app.bake.features.line_custom import apply_line_custom_to_spec

    out = apply_line_custom_to_spec(out, body)
    from app.bake.features.delivery_window import apply_delivery_window_to_spec

    out = apply_delivery_window_to_spec(out, body)
    from app.bake.features.purchase_gate import apply_purchase_gate_to_spec

    out = apply_purchase_gate_to_spec(out, body)
    from app.bake.features.group_buy import apply_group_buy_to_spec

    out = apply_group_buy_to_spec(out, body)
    from app.bake.features.blind_box import apply_blind_box_to_spec

    out = apply_blind_box_to_spec(out, body)
    from app.bake.features.consign import apply_consign_to_spec

    out = apply_consign_to_spec(out, body)
    from app.bake.features.weigh_sale import apply_weigh_sale_to_spec

    out = apply_weigh_sale_to_spec(out, body)
    from app.bake.features.shoot import apply_shoot_to_spec

    out = apply_shoot_to_spec(out, body)
    from app.bake.features.boarding import apply_boarding_to_spec

    out = apply_boarding_to_spec(out, body)
    from app.bake.features.room_board import apply_room_board_to_spec

    out = apply_room_board_to_spec(out, body)
    from app.bake.features.front_desk import apply_front_desk_to_spec

    out = apply_front_desk_to_spec(out, body)
    from app.bake.features.housekeeping_cap import apply_housekeeping_to_spec

    out = apply_housekeeping_to_spec(out, body)
    from app.bake.features.venue_clean import apply_venue_clean_to_spec

    out = apply_venue_clean_to_spec(out, body)
    from app.bake.features.buyback import apply_buyback_to_spec

    out = apply_buyback_to_spec(out, body)
    from app.bake.features.lesson_pack import apply_lesson_pack_to_spec

    out = apply_lesson_pack_to_spec(out, body)
    from app.bake.features.rental_bond import apply_rental_bond_to_spec

    out = apply_rental_bond_to_spec(out, body)
    from app.bake.features.digital_goods import apply_digital_goods_to_spec

    out = apply_digital_goods_to_spec(out, body)
    from app.bake.features.core_cap_scan import apply_core_caps_to_spec
    from app.bake.features.ticket_flow_opts import apply_ticket_flow_opts_to_spec

    out = apply_core_caps_to_spec(out, body)
    out = apply_ticket_flow_opts_to_spec(out, body)
    from app.bake.features.borrow_thicken import apply_borrow_thicken_to_spec

    out = apply_borrow_thicken_to_spec(out, body)
    from app.bake.features.follow_thicken import apply_follow_thicken_to_spec

    out = apply_follow_thicken_to_spec(out, body)
    from app.bake.features.repair_thicken import apply_repair_thicken_to_spec

    out = apply_repair_thicken_to_spec(out, body)
    from app.bake.features.apply_thicken import apply_apply_thicken_to_spec

    out = apply_apply_thicken_to_spec(out, body)
    from app.bake.features.approve_thicken import apply_approve_thicken_to_spec

    out = apply_approve_thicken_to_spec(out, body)
    from app.bake.features.trade_thicken import apply_trade_thicken_to_spec

    out = apply_trade_thicken_to_spec(out, body)
    from app.bake.features.reserve_thicken import apply_reserve_thicken_to_spec

    out = apply_reserve_thicken_to_spec(out, body)
    from app.bake.features.content_thicken import apply_content_thicken_to_spec

    out = apply_content_thicken_to_spec(out, body)
    from app.bake.features.interact_thicken import apply_interact_thicken_to_spec

    out = apply_interact_thicken_to_spec(out, body)
    from app.bake.features.auth_crosscut import apply_auth_crosscut_to_spec
    from app.bake.features.msg_crosscut import apply_msg_crosscut_to_spec
    from app.bake.features.workbench_crosscut import apply_workbench_crosscut_to_spec
    from app.bake.features.org_crosscut import apply_org_crosscut_to_spec
    from app.bake.features.list_crosscut import apply_list_crosscut_to_spec
    from app.bake.features.ux_crosscut import apply_ux_crosscut_to_spec

    out = apply_auth_crosscut_to_spec(out, body)
    out = apply_msg_crosscut_to_spec(out, body)
    out = apply_workbench_crosscut_to_spec(out, body)
    out = apply_org_crosscut_to_spec(out, body)
    out = apply_list_crosscut_to_spec(out, body)
    from app.bake.shell_face import apply_shell_face_to_spec

    out = apply_shell_face_to_spec(out, body)
    out = apply_ux_crosscut_to_spec(out, body)

    # 岗位随开题补挂（如 FOOD 骑手）；复用 attach_staff_posts，刷新 spec.roles
    from app.bake.domains import DOMAINS
    from app.bake.staff_posts import attach_staff_posts, roles_for_spec

    sch = out.get("schema") if isinstance(out.get("schema"), dict) else {}
    # 岗包按能力并菜单：须带上最终 capabilities
    sch = dict(sch)
    sch["capabilities"] = list(out.get("capabilities") or sch.get("capabilities") or [])
    with match_path_override_scope(domain, path.get("scene"), path.get("entry")):
        out["schema"] = attach_staff_posts(
            sch,
            domain,
            archetype,
            arches,
            proposal_text=body,
            title=str(spec.get("title") or ""),
        )
    dom_roles = list((DOMAINS.get(domain) or {}).get("roles") or [])
    out["roles"] = roles_for_spec(dom_roles, out["schema"])
    # 收束：通用菜单/硬拦旗标 + 各 feature 自己补表面（dm / 材料 / 失物）
    sch_final = out.get("schema") if isinstance(out.get("schema"), dict) else {}
    sync_cap_surfaces(sch_final)
    out["schema"] = sch_final
    from app.bake.features.opening_align import apply_opening_align_to_spec

    out = apply_opening_align_to_spec(out, body)
    # 提案 out_scope 不得与已挂主路径打架（时段冲突/名额占用等）；通用消毒
    prop = out.get("proposal")
    if isinstance(prop, dict) and isinstance(prop.get("out_scope_lines"), list):
        from app.bake.proposal_lexicon import normalize_out_scope_lines

        prop = dict(prop)
        prop["out_scope_lines"] = normalize_out_scope_lines(
            prop.get("feature_lines"),
            prop.get("out_scope_lines"),
            out.get("capabilities") or [],
            limit=5,
        )
        out["proposal"] = prop
    from app.services.status_copy import apply_status_copy_to_spec
    from app.services.dict_values import apply_dict_values_to_spec
    from app.services.menu_matrix import apply_menu_matrix_to_spec
    from app.services.rule_params import apply_rule_params_to_spec
    from app.services.er_edge_copy import apply_er_edge_copy_to_spec
    from app.services.demo_accounts import apply_demo_accounts_to_spec
    from app.services.diagram_titles import apply_diagram_titles_to_spec

    out = apply_status_copy_to_spec(out)
    out = apply_dict_values_to_spec(out)
    out = apply_menu_matrix_to_spec(out)
    out = apply_rule_params_to_spec(out)
    out = apply_er_edge_copy_to_spec(out)
    out = apply_demo_accounts_to_spec(out)
    out = apply_diagram_titles_to_spec(out)
    return out


def validate_schema(schema: dict[str, Any] | None) -> tuple[bool, list[str]]:
    errors: list[str] = []
    if not isinstance(schema, dict):
        return False, ["schema 缺失或非对象"]
    if schema.get("version") != 1:
        errors.append("schema.version 必须为 1")
    if not schema.get("title"):
        errors.append("schema.title 必填")
    caps = schema.get("capabilities") or []
    if not isinstance(caps, list):
        errors.append("schema.capabilities 必须为列表")
    else:
        for c in caps:
            if c not in CAPABILITIES:
                errors.append(f"未知 capability: {c}")
    labels = schema.get("labels") or {}
    if not isinstance(labels, dict) or not labels.get("appName"):
        errors.append("schema.labels.appName 必填")

    # 全厂不变式：admin 菜单须含用户 + 公告 + ≥1 领域主数据（默认 superOnly；
    # shopMarketplace 下 archive/content 对商家开放，见 MARKETPLACE_MERCHANT_MENU_KEYS）
    admin_menus = (schema.get("menus") or {}).get("admin") or []
    if isinstance(admin_menus, list) and admin_menus:
        keys = {
            m.get("key")
            for m in admin_menus
            if isinstance(m, dict) and m.get("key")
        }
        for req in REQUIRED_SUPER_MENU_KEYS:
            if req not in keys:
                errors.append(f"admin 菜单缺少必要项: {req}")
        if not (keys & MASTER_MENU_KEYS):
            errors.append(
                "admin 菜单缺少领域主数据"
                f"（需含其一: {', '.join(sorted(MASTER_MENU_KEYS))}）"
            )
        # 有 ticket 业务流时禁止假 archive（无 archive 能力却挂 archive 菜单）
        if "ticket_flow" in caps and "archive" not in caps and "archive" in keys:
            errors.append("ticket 域禁止未实现的 archive 菜单")
        marketplace = bool(schema.get("shopMarketplace"))
        for m in admin_menus:
            if not isinstance(m, dict):
                continue
            k = m.get("key")
            if k in MASTER_MENU_KEYS or k in REQUIRED_SUPER_MENU_KEYS:
                if marketplace and k in MARKETPLACE_MERCHANT_MENU_KEYS:
                    continue
                if (
                    k in CLERK_OPEN_MASTER_MENU_KEYS
                    and str(schema.get("domain") or "").strip().upper()
                    in CLERK_OPEN_MASTER_DOMAINS
                    and m.get("superOnly") is False
                    and _clerk_pack_opens_master_menu(schema, str(k))
                ):
                    # 岗位 pack 显式授予（EVAL 评教员维护评教课程）：允许对一线开放
                    continue
                if m.get("superOnly") is not True:
                    errors.append(f"admin 菜单 {k} 必须 superOnly=true")

    pfs = schema.get("profileFields")
    if pfs is not None:
        if not isinstance(pfs, list):
            errors.append("schema.profileFields 必须为列表")
        else:
            seen: set[str] = set()
            for i, f in enumerate(pfs):
                if not isinstance(f, dict):
                    errors.append(f"profileFields[{i}] 必须为对象")
                    continue
                if not f.get("key") or not f.get("label"):
                    errors.append(f"profileFields[{i}] 缺少 key/label")
                k = str(f.get("key") or "")
                if k in seen:
                    errors.append(f"profileFields 重复 key: {k}")
                seen.add(k)
                if f.get("type") == "select" and not isinstance(f.get("options"), list):
                    errors.append(f"profileFields.{k} select 需 options 列表")

    roles = schema.get("roles") or {}
    if isinstance(roles, dict):
        posts = roles.get("staff_posts")
        if posts is not None:
            from app.bake.staff_posts import validate_staff_posts

            for e in validate_staff_posts(posts if isinstance(posts, list) else []):
                errors.append(e)
        # 有岗位表时任命开关必须是显式 bool（避免 FE schema 缺省 false、yml 回落 true 分叉）
        if isinstance(posts, list) and posts:
            ap = roles.get("allowAppointFromUsers")
            if not isinstance(ap, bool):
                errors.append("roles.allowAppointFromUsers 须为 bool（有 staff_posts 时）")

    return len(errors) == 0, errors


def merge_schema(base: dict[str, Any], patch: dict[str, Any] | None) -> dict[str, Any]:
    """浅合并 labels/seeds/menus；entities 按 key 深合并；禁止改 capabilities 集合外的随意结构由校验兜底。"""
    out = copy.deepcopy(base)
    if not patch:
        return out
    for key in ("title",):
        if patch.get(key):
            out[key] = patch[key]
    for key in ("labels", "seeds"):
        if isinstance(patch.get(key), dict):
            out.setdefault(key, {})
            out[key] = {**out.get(key, {}), **patch[key]}
    # roles：user/admin/subadmin 按槽深合并（只改 label 时保留 id）；staff_posts 整表替换
    if isinstance(patch.get("roles"), dict):
        out.setdefault("roles", {})
        for rk, rv in patch["roles"].items():
            if rk == "staff_posts" and isinstance(rv, list):
                out["roles"]["staff_posts"] = rv
            elif isinstance(rv, dict) and isinstance(out["roles"].get(rk), dict):
                out["roles"][rk] = {**out["roles"][rk], **rv}
            else:
                out["roles"][rk] = rv
    if isinstance(patch.get("profileFields"), list):
        out["profileFields"] = patch["profileFields"]
    if isinstance(patch.get("menus"), dict):
        out.setdefault("menus", {})
        for side, items in patch["menus"].items():
            if not isinstance(items, list):
                continue
            # 按 key 合并：禁止填岛整表替换把 favorites/dm/order_reviews 冲掉
            base_list = list(out["menus"].get(side) or [])
            by_key: dict[str, dict] = {}
            order: list[str] = []
            for m in base_list:
                if not isinstance(m, dict) or not m.get("key"):
                    continue
                k = str(m["key"])
                by_key[k] = dict(m)
                order.append(k)
            for m in items:
                if not isinstance(m, dict) or not m.get("key"):
                    continue
                k = str(m["key"])
                if k in by_key:
                    by_key[k] = {**by_key[k], **m}
                else:
                    by_key[k] = dict(m)
                    order.append(k)
            out["menus"][side] = [by_key[k] for k in order if k in by_key]
    if isinstance(patch.get("entities"), dict):
        out.setdefault("entities", {})
        for ek, ev in patch["entities"].items():
            if isinstance(ev, dict):
                cur = out["entities"].get(ek) or {}
                merged = {**cur, **ev}
                if isinstance(ev.get("verbs"), dict):
                    merged["verbs"] = {**(cur.get("verbs") or {}), **ev["verbs"]}
                if isinstance(ev.get("states"), dict):
                    merged["states"] = {**(cur.get("states") or {}), **ev["states"]}
                # 动作实体 label 须为短名词；LLM 常把管理端「XX记录」写进 label
                if ek in ("reservation", "ticket") and isinstance(merged.get("label"), str):
                    lab = merged["label"].strip()
                    if lab.endswith("记录") and len(lab) > 2:
                        merged["label"] = lab.removesuffix("记录").strip() or cur.get("label") or lab
                out["entities"][ek] = merged
    return out


_MATERIAL_HEADER_RE = re.compile(r"【材料[：:][^】]*】\s*")
_THESIS_BOILER_RE = re.compile(
    r"(?:本科)?毕业设计[（(]?论文[）)]?开题报告\s*(?:题目[：:]\s*)?"
)
_AUTH_LEAD_FALLBACK = "验证码登录，开放注册；登录后可使用系统主流程。"
# 开题合并正文 / 样例文件名不得上登录页与轮播
_UI_COPY_DOM_ID_RE = re.compile(r"(?:^|[^\w-])DOM-[A-Z]{2,}(?:-|[^A-Z]|$)")
_UI_COPY_SAMPLE_FILE_RE = re.compile(r"\d{1,2}-DOM-[A-Z]+")

# 学生可见面禁止的工厂说明书腔（出包前全量扫）
FACTORY_UI_FORBIDDEN: tuple[str, ...] = (
    "双通道",
    "分通道",
    "双轨沟通",
    "双轨",
    "非即时通讯",
    "非即时",
    "短轮询",
    "非 WebSocket",
    "非WebSocket",
    "非站内信",
    "商家走商家端",
    "商家端「留言",
    "走商家端",
    "由 bake",
    "不含工厂",
    "开题写明",
    "开题写到",
    "开题可",
    "本开题",
    "开题含",
    "开题提及",
    "材料命中",
    "填岛",
    "能力岛",
    "本期不做",
    "不在本期",
    "本期不对接",
    "本期不含",
    "扫词开",
    "不对接",
    "不对接银行",
    "不对接闸机",
    "不对接学信网",
    "不对接微信",
    "不对接支付宝",
    "第三方支付",
    "商户平台",
    "本系统内支付",
    "本系统内支付流程",
    "模拟支付",  # 学生端写「在线支付」
    "无真支付",
    "无真对象",
    "占位 URL",
    "占位URL",
    "非真支付",
    "非真机考",
    "非真对象",
    "非真锁座",
    "非真门禁",
    "非 CA",
    "非CA",
    "非法大大",
    "非智能排课",
    "弱约束",
    "真门禁硬件",
    "人脸/GPS",
    "见 e_sign",
    "本地签章见",
    # 与 p3s 同源：学生可见「演示*」口吻（清洗按钮应能盖住，不只靠重 bake）
    "演示密码",
    "演示支付",
    "演示数据",
    "演示账号",
    "演示余额",
    "演示通行",
    "本期演示",
    "演示库",
    "本地签章演示",
    "演示物流",
    # 壳/导航实现注记不得进学生可见句（曾漏出账户中心导语）
    "旁路",
    "分栏设置",
    "分栏",
    "顶栏业务",
)

# schema/种子字符串里演示口吻 → 产品表述（与 p3s 对齐）
_DEMO_UI_REPLACEMENTS: tuple[tuple[str, str], ...] = (
    ("演示密码", "支付密码"),
    ("演示支付", "在线支付"),
    ("演示数据", "业务数据"),
    ("演示账号", "登录账号"),
    ("演示余额", "账户余额"),
    ("演示通行", "通行码"),
    ("本期演示", "本期"),
    ("演示库", "业务库"),
    ("本地签章演示", "本地签章"),
    ("演示物流", "物流信息"),
    # 脚本字面量常见；须先于短词替换，否则 scrub 失败会 lit=body 原样留脏
    ("支付为系统内模拟支付", "可在线完成支付"),
    ("系统内模拟支付", "在线支付"),
    ("模拟支付", "在线支付"),
    ("订单与资产旁路入口，以及上方外观设置。", "收藏、地址和订单相关入口都在这里。"),
    ("旁路入口", "相关入口"),
    ("资产旁路", "资产相关"),
    ("不对接税局", "非税控通道"),
    ("不对接税控", "非税控"),
)

# 含禁词的括注整段去掉（保留主句）
_FACTORY_PAREN_RE = re.compile(
    r"[（(][^）)]*(?:"
    + "|".join(re.escape(x) for x in (
        "双通道",
        "分通道",
        "双轨",
        "非即时",
        "短轮询",
        "WebSocket",
        "非站内信",
        "占位",
        "无真",
        "商户平台",
        "第三方支付",
        "本系统内",
        "不对接",
        "bake",
        "开题",
        "工厂",
        "扫词",
        "非真",
        "非 CA",
        "非CA",
        "非法大大",
        "非智能",
        "弱约束",
        "不在本期",
        "本期不",
        "真门禁",
        "旁路",
        "分栏",
        "顶栏业务",
        "≠",
        "e_sign",
    ))
    + r")[^）)]*[）)]"
)

_LABEL_FALLBACKS: dict[str, str] = {
    "guestbookPageLead": "有问题可向平台留言，我们会尽快回复。",
    "guestbookStaffPageLead": "向平台反馈店铺问题，管理员会尽快回复。",
    "guestbookAdminPageLead": "查看并回复买家与商家留言。",
    "dmPageLead": "与其他用户一对一沟通，打开会话后自动刷新新消息。",
    "dmNewTitle": "新建私信",
    "dmPeerPlaceholder": "选择对方账号",
    "dmEmptyPeers": "暂无会话，点「新建」选人开聊。",
    "dmEmptyChat": "选择左侧会话，或新建私信。",
    "dmMerchantPageLead": "回复买家咨询，打开会话后自动刷新新消息。",
    "dmMerchantNewTitle": "联系买家",
    "dmMerchantPeerPlaceholder": "选择买家账号",
    "dmMerchantEmptyPeers": "暂无会话，买家发起咨询后会出现在这里；也可点「新建」选买家。",
    "dmMerchantEmptyChat": "选择左侧会话，或新建联系买家。",
    # 清洗回退句必须干净：勿写支付宝/微信当真渠道（wallet 只扣余额；QA 会追问）
    "demoPayHint": "请选择支付方式并输入支付密码，费用从账户余额扣除。",
    "authLead": _AUTH_LEAD_FALLBACK,
    "noticePageLead": "通知与须知，点击条目阅读全文。",
    "messagesPageLead": "审核结果与系统通知。",
    "orderReviewPageLead": "对已完成订单进行星级与文字评价。",
    "eSignLead": "上传签章图并勾选同意后完成签署。",
    "codeQrHint": "扫码可识别下方码文，用于现场出示核对。",
    "docBrowseLead": "浏览开放资料，按权限下载；下载将记入台账。",
    "staffRosterPageLead": "按员工与日期维护班次；预约页可查看当日当班人员。",
}


def factory_ui_polluted(text: str) -> bool:
    """产品 UI / 种子文案是否混进工厂说明书口吻或演示口吻。"""
    s = str(text or "")
    if not s.strip():
        return False
    if ui_copy_polluted(s):
        return True
    for bad in FACTORY_UI_FORBIDDEN:
        if bad in s:
            return True
    # DOM-* 域编号不得进学生可见句
    if _UI_COPY_DOM_ID_RE.search(s) or "DOM-" in s:
        return True
    try:
        from app.bake.gates.semantic import DEMO_VISIBLE_RE

        if DEMO_VISIBLE_RE.search(s):
            return True
    except Exception:  # noqa: BLE001
        pass
    return False


def scrub_factory_ui_text(text: str, *, fallback: str = "") -> str:
    """去掉工厂括注与演示口吻；仍污染则回退到调用方给出的产品文案（勿拆分句硬凑）。"""
    raw = str(text or "").strip()
    if not raw:
        return fallback
    cleaned = _FACTORY_PAREN_RE.sub("", raw)
    for old, new in _DEMO_UI_REPLACEMENTS:
        cleaned = cleaned.replace(old, new)
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned).strip(" ，,。.;；")
    if cleaned != raw.strip():
        # 只在剥掉括注后补句号，避免把短标题改成「客服。」
        if cleaned and not cleaned.endswith(("。", "！", "？", ".", "!", "?")):
            if any("\u4e00" <= c <= "\u9fff" for c in cleaned):
                cleaned += "。"
    if factory_ui_polluted(cleaned):
        return fallback
    return cleaned or fallback


def find_factory_ui_hits(obj: Any, path: str = "") -> list[tuple[str, str, str]]:
    """递归找出学生可见字符串中的工厂禁词命中：(path, bad, snippet)。"""
    hits: list[tuple[str, str, str]] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            # 内部键不扫（能力码 / 表名等）
            if k in (
                "capabilities",
                "runtime",
                "gate",
                "proposal_text",
                "proposal",
                "out_of_mvp",
                "accept_reason",
                "domain",
                "archetype",
                "archetypes",
            ):
                continue
            hits.extend(find_factory_ui_hits(v, f"{path}.{k}" if path else str(k)))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            hits.extend(find_factory_ui_hits(v, f"{path}[{i}]"))
    elif isinstance(obj, str):
        s = obj.strip()
        if not s:
            return hits
        for bad in FACTORY_UI_FORBIDDEN:
            if bad in s:
                hits.append((path or "(root)", bad, s[:120]))
                break
        else:
            if _UI_COPY_DOM_ID_RE.search(s) or (
                "DOM-" in s and not s.startswith("http")
            ):
                hits.append((path or "(root)", "DOM-*", s[:120]))
    return hits


_DOM_ID_RE = re.compile(r"^DOM-[A-Z0-9-]+$")


def strip_student_domain_ids(schema: dict[str, Any]) -> dict[str, Any]:
    """学生能打开的配置不留 DOM-*。工厂自己的 domain.schema.json 仍保留该编号。"""
    if not isinstance(schema, dict):
        return schema
    out = dict(schema)
    for key in ("domain", "keyword_domain"):
        val = out.get(key)
        if isinstance(val, str) and _DOM_ID_RE.match(val.strip()):
            out.pop(key, None)
    return out


def scrub_schema_student_copy(schema: dict[str, Any]) -> dict[str, Any]:
    """出包前清洗 labels / seeds / 菜单文案等学生可见面。"""
    if not isinstance(schema, dict):
        return schema
    out = dict(schema)
    # 工厂键不进学生 schema 面
    out.pop("dmPeerMode", None)
    # 适用表留基线 FE（按 shopCatalogKind 查）；禁止规则块进学生 schema
    out.pop("detailAttrWhen", None)

    labels = dict(out.get("labels") or {})
    shop_cs = bool(out.get("dmShopCs"))
    for key, val in list(labels.items()):
        fb = _LABEL_FALLBACKS.get(key, "")
        if key == "dmPageLead" and shop_cs:
            fb = "与店铺商家一对一沟通，打开会话后自动刷新新消息。"
        if key == "dmNewTitle" and shop_cs:
            fb = "联系商家客服"
        if key == "dmPeerPlaceholder" and shop_cs:
            fb = "选择店铺商家"
        if key == "dmEmptyPeers" and shop_cs:
            fb = "暂无会话，点「新建」选店铺商家。"
        if key == "dmEmptyChat" and shop_cs:
            fb = "选择左侧会话，或新建联系商家。"
        if key == "dmMerchantPageLead" and shop_cs:
            fb = "回复买家咨询，打开会话后自动刷新新消息。"
        if key == "dmMerchantNewTitle" and shop_cs:
            fb = "联系买家"
        if key == "dmMerchantPeerPlaceholder" and shop_cs:
            fb = "选择买家账号"
        if key == "dmMerchantEmptyPeers" and shop_cs:
            fb = "暂无会话，买家发起咨询后会出现在这里；也可点「新建」选买家。"
        if key == "dmMerchantEmptyChat" and shop_cs:
            fb = "选择左侧会话，或新建联系买家。"
        if key == "guestbookPageLead" and shop_cs:
            fb = "有问题可向平台留言，我们会尽快回复。"
        if key == "guestbookStaffPageLead" and shop_cs:
            fb = "向平台反馈店铺问题，管理员会尽快回复。"
        if key == "guestbookAdminPageLead" and shop_cs:
            fb = "查看并回复买家与商家留言。"
        if isinstance(val, str):
            # 旧 bake 把支付宝/微信写成「本期支付能力」→ QA 红；无余额口径则整句回退
            if key == "demoPayHint" and re.search(r"支付宝|微信支付", val) and "余额" not in val:
                labels[key] = fb or _LABEL_FALLBACKS["demoPayHint"]
            elif factory_ui_polluted(val) or _FACTORY_PAREN_RE.search(val):
                labels[key] = scrub_factory_ui_text(val, fallback=fb or "欢迎使用。")
        elif isinstance(val, list):
            new_list = []
            changed = False
            for item in val:
                if isinstance(item, str) and factory_ui_polluted(item):
                    new_list.append(scrub_factory_ui_text(item, fallback=""))
                    changed = True
                else:
                    new_list.append(item)
            if changed:
                labels[key] = [x for x in new_list if x != ""]
    # 多店商家留言：scrub 补齐 Staff/Admin 导语，避免旧包只靠重试门禁仍缺键
    if out.get("shopMarketplace"):
        labels.setdefault("guestbookStaffPageTitle", "留言反馈")
        labels.setdefault(
            "guestbookStaffPageLead",
            _LABEL_FALLBACKS["guestbookStaffPageLead"],
        )
        labels.setdefault("guestbookAdminPageTitle", "留言管理")
        labels.setdefault(
            "guestbookAdminPageLead",
            _LABEL_FALLBACKS["guestbookAdminPageLead"],
        )
    out["labels"] = labels

    seeds = dict(out.get("seeds") or {})
    for key, val in list(seeds.items()):
        if not isinstance(val, str):
            continue
        fb = "系统已就绪，欢迎使用。" if key == "noticeBody" else ""
        if factory_ui_polluted(val):
            seeds[key] = scrub_factory_ui_text(val, fallback=fb)
    out["seeds"] = seeds

    for surface_key in ("registerHint",):
        raw = out.get(surface_key)
        if isinstance(raw, str) and factory_ui_polluted(raw):
            out[surface_key] = scrub_factory_ui_text(
                raw, fallback="开放注册；管理员账号由系统维护。"
            )

    # auth / notice / homeCards 等嵌套文案
    for surface_key in ("auth", "notice", "homeCards", "portal"):
        raw = out.get(surface_key)
        if isinstance(raw, str) and factory_ui_polluted(raw):
            out[surface_key] = scrub_factory_ui_text(raw, fallback="")
        elif isinstance(raw, dict):
            nested = dict(raw)
            changed = False
            for nk, nv in list(nested.items()):
                if isinstance(nv, str) and factory_ui_polluted(nv):
                    nested[nk] = scrub_factory_ui_text(nv, fallback="")
                    changed = True
                elif isinstance(nv, list):
                    nl = []
                    lc = False
                    for item in nv:
                        if isinstance(item, str) and factory_ui_polluted(item):
                            nl.append(scrub_factory_ui_text(item, fallback=""))
                            lc = True
                        elif isinstance(item, dict):
                            im = dict(item)
                            for ik in ("title", "lead", "label", "desc", "body", "text"):
                                iv = im.get(ik)
                                if isinstance(iv, str) and factory_ui_polluted(iv):
                                    im[ik] = scrub_factory_ui_text(iv, fallback="")
                                    lc = True
                            nl.append(im)
                        else:
                            nl.append(item)
                    if lc:
                        nested[nk] = [x for x in nl if x != ""]
                        changed = True
            if changed:
                out[surface_key] = nested
        elif isinstance(raw, list):
            nl = []
            changed = False
            for item in raw:
                if isinstance(item, str) and factory_ui_polluted(item):
                    nl.append(scrub_factory_ui_text(item, fallback=""))
                    changed = True
                elif isinstance(item, dict):
                    im = dict(item)
                    for ik in ("title", "lead", "label", "desc", "body", "text"):
                        iv = im.get(ik)
                        if isinstance(iv, str) and factory_ui_polluted(iv):
                            im[ik] = scrub_factory_ui_text(iv, fallback="")
                            changed = True
                    nl.append(im)
                else:
                    nl.append(item)
            if changed:
                out[surface_key] = nl

    ents = out.get("entities")
    if isinstance(ents, dict):
        ents_out: dict[str, Any] = {}
        for ek, ev in ents.items():
            if not isinstance(ev, dict):
                ents_out[ek] = ev
                continue
            em = dict(ev)
            for ik in ("label", "labelPlural", "lead", "hint"):
                iv = em.get(ik)
                if isinstance(iv, str) and factory_ui_polluted(iv):
                    em[ik] = scrub_factory_ui_text(iv, fallback=str(em.get("key") or ek))
            ents_out[ek] = em
        out["entities"] = ents_out

    menus = out.get("menus")
    if isinstance(menus, dict):
        menus_out: dict[str, Any] = {}
        for role, items in menus.items():
            if not isinstance(items, list):
                menus_out[role] = items
                continue
            new_items = []
            for m in items:
                if not isinstance(m, dict):
                    new_items.append(m)
                    continue
                mm = dict(m)
                lab = mm.get("label")
                if isinstance(lab, str) and factory_ui_polluted(lab):
                    mm["label"] = scrub_factory_ui_text(lab, fallback=str(mm.get("key") or "菜单"))
                new_items.append(mm)
            menus_out[role] = new_items
        out["menus"] = menus_out

    return out


def ui_copy_polluted(text: str) -> bool:
    """界面导语是否粘进开题材料头、样例文件名或开题报告套话。"""
    s = str(text or "")
    if not s.strip():
        return False
    if "【材料：" in s or "【材料:" in s:
        return True
    if "开题报告" in s:
        return True
    if ".txt】" in s or ".txt]" in s:
        return True
    if _UI_COPY_SAMPLE_FILE_RE.search(s) or _UI_COPY_DOM_ID_RE.search(s):
        return True
    if "题目：" in s or "题目:" in s:
        return True
    if "毕业设计" in s and ("论文" in s or "Spring" in s or "Vue" in s):
        return True
    return False


def scrub_ui_copy(text: str, *, fallback: str = "") -> str:
    """污染则回退；否则原样（已截断的开题句不硬修）。"""
    raw = str(text or "").strip()
    if not raw:
        return fallback
    if ui_copy_polluted(raw):
        return fallback
    return raw


def _ui_safe_excerpt(text: str, limit: int = 80) -> str:
    """开题合并正文 → 可上界面的短句；去掉材料文件名头与开题报告套话。"""
    s = (text or "").strip().replace("\n", " ")
    s = _MATERIAL_HEADER_RE.sub("", s)
    s = _THESIS_BOILER_RE.sub("", s)
    s = re.sub(r"\s+", " ", s).strip(" ：:，,。.")
    if ui_copy_polluted(s):
        return ""
    return s[:limit]


def deterministic_llm_patch(spec: dict[str, Any], enabled: bool) -> dict[str, Any]:
    """
    白名单 patch。尚未接真实模型时：用开题/标题润色 labels 与 seeds。
    enabled=True 时标记 mode=llm_deterministic（可替换为真 LLM）。
    """
    title = spec.get("title") or "毕设系统"
    proposal = ""
    prop = spec.get("proposal")
    if isinstance(prop, dict):
        proposal = str(
            prop.get("excerpt") or prop.get("text") or prop.get("summary") or prop.get("background") or ""
        )
    elif isinstance(prop, str):
        proposal = prop
    # 开题合并正文常带【材料：文件名】与开题报告套话，不可直接上登录页/轮播
    excerpt = _ui_safe_excerpt(proposal or title, limit=80)

    labels = dict((spec.get("schema") or {}).get("labels") or {})
    # 污染的导语槽清空，后面按缺省补中性句（与 _welcome_lead 同一套材料头判断）
    for key in ("authLead", "portalBannerWelcomeLead", "portalBannerLead"):
        raw = str(labels.get(key) or "")
        if ui_copy_polluted(raw):
            labels[key] = ""
    # 保留领域已给的短产品名；勿用开题长标题盖掉
    if not labels.get("appName") or labels.get("appName") == title:
        labels["appName"] = product_name_from_title(title)
    # 领域壳已写 authLead 时绝不覆盖；缺省才给中性登录导语（禁止粘贴开题原文）
    if not str(labels.get("authLead") or "").strip():
        labels["authLead"] = _AUTH_LEAD_FALLBACK
    seeds = dict((spec.get("schema") or {}).get("seeds") or {})
    if not seeds.get("noticeTitle"):
        seeds["noticeTitle"] = f"{title}上线通知"
    # 公告页标题/导语：领域 schema 已给默认；仅缺省时补齐（真 LLM 可改写白名单槽，勿覆盖已有领域文案）
    if not labels.get("noticePageTitle"):
        labels["noticePageTitle"] = "公告"
    if not labels.get("noticePageLead"):
        if enabled and excerpt and excerpt != title:
            labels["noticePageLead"] = "与本系统相关的通知与须知，点击条目阅读全文。"
        else:
            labels["noticePageLead"] = "通知与须知，点击条目阅读全文。"
    if not labels.get("messagesPageLead"):
        ticket = ((spec.get("schema") or {}).get("entities") or {}).get("ticket") or {}
        remind = (ticket.get("verbs") or {}).get("remind")
        if remind and remind != "提醒":
            labels["messagesPageLead"] = f"审核结果、{remind}提醒与系统通知。"
        elif ticket.get("allowCheckin"):
            labels["messagesPageLead"] = "审核结果、活动提醒与系统通知。"
        else:
            labels["messagesPageLead"] = "审核结果与系统通知。"
    caps = (spec.get("schema") or {}).get("capabilities") or spec.get("capabilities") or []
    if "recommend" in caps and not labels.get("recommendLatestHint"):
        labels["recommendLatestHint"] = "最新发布"
    if enabled and excerpt and excerpt != title and not seeds.get("noticeBody"):
        seeds["noticeBody"] = f"系统已就绪。{excerpt}"[:200]
    # 开题摘录 / 既有种子不得把说明书腔带上公告
    for sk, sv in list(seeds.items()):
        if isinstance(sv, str) and factory_ui_polluted(sv):
            fb = "系统已就绪，欢迎使用。" if sk == "noticeBody" else ""
            seeds[sk] = scrub_factory_ui_text(sv, fallback=fb)
    for lk, lv in list(labels.items()):
        if isinstance(lv, str) and factory_ui_polluted(lv):
            labels[lk] = scrub_factory_ui_text(
                lv, fallback=_LABEL_FALLBACKS.get(lk, "欢迎使用。")
            )
    return {
        "mode": "llm" if enabled else "deterministic",
        "labels": labels,
        "seeds": seeds,
        "title": title,
    }


def write_schema_artifacts(workspace: Path, schema: dict[str, Any]) -> list[str]:
    """写入 domain.schema.json 与 islands 摘要，供 gate / 前端对照。"""
    if isinstance(schema, dict):
        sync_cap_surfaces(schema)
    schema = scrub_schema_student_copy(schema)
    blob = json.dumps(schema, ensure_ascii=False, indent=2)
    written: list[str] = []
    schema_path = workspace / "domain.schema.json"
    schema_path.write_text(blob, encoding="utf-8")
    written.append("domain.schema.json")

    # 门禁 p3copy 会扫 public 副本；emit/洗文案必须同步，否则根已净、public 仍脏
    public_dir = workspace / "frontend" / "public"
    public_schema = public_dir / "domain.schema.json"
    if public_schema.is_file() or public_dir.is_dir():
        public_dir.mkdir(parents=True, exist_ok=True)
        public_schema.write_text(
            json.dumps(strip_student_domain_ids(schema), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        written.append("frontend/public/domain.schema.json")

    islands = workspace / "islands"
    islands.mkdir(exist_ok=True)
    for name, payload in (
        ("island_entity_labels.json", schema.get("entities") or {}),
        ("island_flow_copy.json", {
            "ticket": (schema.get("entities") or {}).get("ticket") or {},
            "menus": schema.get("menus") or {},
        }),
        ("island_notice_seed.json", schema.get("seeds") or {}),
        ("island_ui_hints.json", schema.get("labels") or {}),
    ):
        path = islands / name
        path.write_text(
            json.dumps({"island": name, "data": payload}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        written.append(f"islands/{name}")
    return written


def text_has_factory_ui_forbidden(text: str) -> bool:
    """原文是否含工厂禁词 / 演示口吻（门禁 / 覆写判定共用）。"""
    if not text:
        return False
    for bad in FACTORY_UI_FORBIDDEN:
        if bad in text:
            return True
    try:
        from app.bake.gates.semantic import DEMO_VISIBLE_RE

        if DEMO_VISIBLE_RE.search(text):
            return True
    except Exception:  # noqa: BLE001
        pass
    return factory_ui_polluted(text)


def _split_vue_sfc(text: str) -> tuple[str, str, str]:
    """粗分 template / script / 其余，避免 scrub 误伤脚本逻辑。"""
    m = re.search(
        r"(<script\b[^>]*>)(.*?)(</script>)",
        text,
        flags=re.I | re.S,
    )
    if not m:
        return text, "", ""
    head = text[: m.start()]
    script = m.group(1) + m.group(2) + m.group(3)
    tail = text[m.end() :]
    return head, script, tail


def _scrub_vue_template_chunk(chunk: str) -> str:
    """只洗模板可见文案：括注 + 演示口吻；不做全文删禁词。"""
    cleaned = _FACTORY_PAREN_RE.sub("", chunk)
    for old, new in _DEMO_UI_REPLACEMENTS:
        cleaned = cleaned.replace(old, new)
    return cleaned


def _scrub_vue_script_strings(script: str) -> str:
    """脚本里只洗引号字符串，禁止用 ASCII () 括注规则吞掉 if ( /开题|DOM-/ ) 这类逻辑。

    禁止「洗空后 lit=body」把禁词原样写回——那是 p3copy 洗不掉的根因之一。
    """

    def _scrub_lit(m: re.Match[str]) -> str:
        quote, body = m.group(1), m.group(2)
        if not text_has_factory_ui_forbidden(body) and not _FACTORY_PAREN_RE.search(body):
            return m.group(0)
        lit = scrub_factory_ui_text(body, fallback="")
        if not lit or text_has_factory_ui_forbidden(lit):
            lit = _FACTORY_PAREN_RE.sub("", body)
            for old, new in _DEMO_UI_REPLACEMENTS:
                lit = lit.replace(old, new)
            lit = re.sub(r"[ \t]{2,}", " ", lit).strip(" ，,;；")
        if not lit or text_has_factory_ui_forbidden(lit):
            # 仍脏：抠掉禁词，勿还原 body
            lit = body
            for bad in sorted(FACTORY_UI_FORBIDDEN, key=len, reverse=True):
                lit = lit.replace(bad, "")
            lit = re.sub(r"[ \t]{2,}", " ", lit).strip(" ，,;；。.")
        if not lit or text_has_factory_ui_forbidden(lit):
            lit = "相关说明"
        return f"{quote}{lit}{quote}"

    return re.sub(r"(['\"])([^'\"\\]*(?:\\.[^'\"\\]*)*)\1", _scrub_lit, script)


def scrub_js_source_student_copy(text: str) -> str:
    """清洗 .js 展示字面量（portalShellNav / invoice 等）；注释留给注记抹除。"""
    return _scrub_vue_script_strings(str(text or ""))


def scrub_vue_source_student_copy(text: str) -> str:
    """就地清洗 Vue：模板可见面 + 脚本字符串；不改脚本结构。

    骨架允许保留说明书腔；点「工厂洗文案」须洗净学生可见句，且不得弄崩 Login 等逻辑。
    """
    raw = str(text or "")
    if not raw:
        return raw
    head, script, tail = _split_vue_sfc(raw)
    # 无 script 时整文件当模板洗
    if not script:
        if not text_has_factory_ui_forbidden(raw):
            return raw
        return _scrub_vue_template_chunk(raw)

    new_head = _scrub_vue_template_chunk(head) if text_has_factory_ui_forbidden(head) else head
    new_script = _scrub_vue_script_strings(script)
    new_tail = _scrub_vue_template_chunk(tail) if text_has_factory_ui_forbidden(tail) else tail
    return new_head + new_script + new_tail


def _vue_template_polluted(text: str) -> bool:
    head, _script, tail = _split_vue_sfc(text)
    return text_has_factory_ui_forbidden(head + tail)


def _js_body_polluted(text: str) -> bool:
    """与门禁同口径：去掉注释后再判禁词（避免注释里的开题/旁路误伤）。"""
    from app.bake.gates.evaluate import _strip_js_comments

    return text_has_factory_ui_forbidden(_strip_js_comments(text or ""))


# bake 写入的交付配置：绝对禁止用骨架空壳覆写（否则全域菜单/文案/能力被抹成 generic）
_BAKE_OWNED_FE_JS: frozenset[str] = frozenset(
    {
        "appDelivered.js",
    }
)


def refresh_polluted_js_from_baseline(workspace: Path) -> list[str]:
    """清洗前端 .js 展示字面量：骨架已净则覆写，否则就地 scrub 字符串 + 抹注记。

    p3copy 会扫 utils/*.js；只 scrub Vue 会漏掉 portalShellNav「旁路」等导语。
    **绝不**动 ``appDelivered.js``：那是 emit/bake 产物，骨架版是空 generic，
    一覆写所有选题会变成无菜单/无皮的壳。
    """
    from app.bake.pack_prune import scrub_factory_notes_from_source
    from app.core.config import get_settings

    sk_root = get_settings().skeletons_dir / "baseline" / "frontend" / "src"
    fe = workspace / "frontend" / "src"
    if not fe.is_dir():
        return []
    written: list[str] = []
    for path in fe.rglob("*.js"):
        if "node_modules" in path.parts:
            continue
        rel = path.relative_to(fe).as_posix()
        if path.name in _BAKE_OWNED_FE_JS or rel in _BAKE_OWNED_FE_JS:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if not _js_body_polluted(text):
            continue
        candidate = text
        src = sk_root / rel if sk_root.is_dir() else None
        if src is not None and src.is_file():
            try:
                clean = src.read_text(encoding="utf-8")
            except OSError:
                clean = ""
            if clean and not _js_body_polluted(clean):
                candidate = clean
        final = scrub_factory_notes_from_source(scrub_js_source_student_copy(candidate))
        if final != text:
            path.write_text(final, encoding="utf-8")
            written.append(("frontend/src/" + rel).replace("\\", "/"))
    return written


def refresh_polluted_vue_from_baseline(workspace: Path) -> list[str]:
    """模板脏且 baseline 模板已净 → 先覆写；无论是否覆写，一律再 scrub 脚本字面量 + 抹注记。

    只认「模板净」就整文件回拷，会把骨架脚本里的「模拟支付」等脏句带回学生包。
    """
    from app.bake.pack_prune import scrub_factory_notes_from_source
    from app.core.config import get_settings

    sk_root = get_settings().skeletons_dir / "baseline" / "frontend" / "src"
    fe = workspace / "frontend" / "src"
    if not fe.is_dir():
        return []
    written: list[str] = []

    def _finalize(src_text: str) -> str:
        return scrub_factory_notes_from_source(scrub_vue_source_student_copy(src_text))

    for path in fe.rglob("*.vue"):
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        rel = path.relative_to(fe)
        candidate = text
        src = sk_root / rel if sk_root.is_dir() else None
        if src is not None and src.is_file():
            try:
                clean = src.read_text(encoding="utf-8")
            except OSError:
                clean = ""
            # 仅模板脏时用骨架覆写；脚本禁词靠下面 finalize，不跳过
            if clean and not _vue_template_polluted(clean) and _vue_template_polluted(text):
                candidate = clean
        final = _finalize(candidate)
        if final != text:
            path.write_text(final, encoding="utf-8")
            written.append(
                ("frontend/src/" + rel.as_posix()).replace("\\", "/")
            )
    return written
