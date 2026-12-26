"""功能图·收成身份、模块和操作。
"""

from __future__ import annotations

from app.bake.schema.module_figure_match import (
    _LEAF_GATE_MAX_LEN,
    _ALIGNED_LEAF_NOTE,
    _COMPOUND_SPLIT,
    _MATERIAL_WEAK_NOTE,
    _SCHEMA_LEAF_NOTE,
    _align_material_modules_to_menus_with_stats,
    _attach_material_parse_warnings,
    _auth_nodes,
    _biz_id_for_item,
    _clean_module_leaf_label,
    _clip_operation_label,
    _delivered_staff_posts,
    _display_module_name,
    _empty_align_stats,
    _format_menu_module_label,
    _identity_label_from_slot,
    _index_menu_items,
    _infer_biz_label,
    _is_auth_module_label,
    _is_leaked_section_module_label,
    _is_prose_module_label,
    _menu_keys_for_module_text,
    _menu_keys_in_order,
    _match_staff_post,
    resolve_impl_capture_binding,
    _menu_nodes,
    _menus_for_thesis_modules,
    _merge_slot_order_buckets,
    _module_leaf_nodes,
    _module_stem,
    _node,
    _polish_identity_modules,
    _reorder_biz_ids,
    _role_prefix_candidates,
    _same_function_name,
    _score_identity_section,
    _admin_menu_items,
    _side_menu_items,
    _staff_menu_items,
    compound_task_needs_two_boxes,
    resolve_material_function_sections,
)

def _model_by_side(schema: dict[str, Any], *, title: str) -> dict[str, Any]:
    """兼容旧调用：等价于按身份的 schema 回落。"""
    return _model_by_identity_from_schema(schema, title=title)


def _model_from_parsed_identities(
    sections: list[dict[str, Any]],
    *,
    title: str,
    expand_details: bool,
    leaf_source: str,
) -> dict[str, Any]:
    roots: list[dict] = []
    for i, sec in enumerate(sections):
        lab = str(sec.get("label") or "").strip()
        if not lab:
            continue
        bid = f"identity:{i}"
        kids = _module_leaf_nodes(
            list(sec.get("modules") or []),
            branch_id=bid,
            source=leaf_source,
            expand_details=expand_details,
        )
        if not kids:
            continue
        roots.append(_node(bid, lab, source="identity", children=kids))
    if leaf_source == "schema":
        note = _SCHEMA_LEAF_NOTE
    elif leaf_source == "materials":
        note = _ALIGNED_LEAF_NOTE
    else:
        note = ""
    try:
        from app.services.diagram_titles import resolve_figure_title

        fig_title = resolve_figure_title("modules", name=title or "系统")
    except Exception:  # noqa: BLE001
        fig_title = f"{title}功能模块图" if title else "功能模块图"
    return {
        "title": title,
        "figure_title": fig_title,
        "layout": "identity",
        "leaf_source": leaf_source,
        "leaf_source_note": note,
        "expand_details": bool(expand_details),
        "root": _node("root", title, source="system", children=roots),
    }


def _menu_as_identity_modules(
    menus: list[Any],
    *,
    side: str,
    role_lab: str = "",
    schema: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """menus → 一级模块；登录注册合成一项以贴近论文口径；出列表前短签化。

    带上 menu_key（从菜单节点 id ``side:key``），避免后文只靠短签重猜丢 path。
    """
    nodes = _menu_nodes(menus, side=side)
    menu_items = _side_menu_items(menus)
    mods: list[dict[str, Any]] = []
    if side == "user" and nodes:
        mods.append({"label": "登录注册模块", "details": [], "menu_key": ""})
    elif side == "admin" and nodes:
        mods.append({"label": "登录模块", "details": [], "menu_key": ""})
    for n in nodes:
        lab = str(n.get("label") or "").strip()
        if not lab:
            continue
        nid = str(n.get("id") or "")
        mkey = ""
        if ":" in nid:
            # id 形如 admin:orders / user:cart
            mkey = nid.split(":", 1)[1].strip()
        mods.append(
            {
                "label": _format_menu_module_label(lab),
                "details": [],
                "menu_key": mkey,
            }
        )
    return _polish_identity_modules(
        mods, role_lab=role_lab, menu_items=menu_items, side=side, schema=schema
    )


def _staff_identity_section(
    schema: dict[str, Any],
    post: dict[str, Any],
    *,
    material_sec: dict[str, Any] | None = None,
    proposal_text: str = "",
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """已交付岗位 → 身份枝；有材料段则用开题命名并对齐 menus，否则回落岗位 menus。

    返回 ``(section|None, align_stats)``；无材料对齐时 stats 为空。
    """
    empty = _empty_align_stats()
    post_lab = str(post.get("label") or post.get("id") or "").strip()
    if not post_lab:
        return None, empty
    staff_menus = _menus_for_thesis_modules(
        _staff_menu_items(schema, post), proposal_text=proposal_text
    )
    if not staff_menus:
        return None, empty
    branch_lab = (
        str(material_sec.get("label") or post_lab).strip() or post_lab
        if material_sec
        else post_lab
    )
    if material_sec:
        mods, stats = _align_material_modules_to_menus_with_stats(
            list(material_sec.get("modules") or []),
            side="admin",
            menus=staff_menus,
            role_lab=branch_lab,
            schema=schema,
        )
        return {"label": branch_lab, "modules": mods}, stats
    return (
        {
            "label": post_lab,
            "modules": _menu_as_identity_modules(
                staff_menus, side="admin", role_lab=post_lab, schema=schema
            ),
        },
        empty,
    )


def _model_by_identity_from_schema(
    schema: dict[str, Any],
    *,
    title: str,
    expand_details: bool = True,
    proposal_text: str = "",
) -> dict[str, Any]:
    roles = schema.get("roles") if isinstance(schema.get("roles"), dict) else {}
    menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
    caps = {str(c) for c in (schema.get("capabilities") or [])}
    user_menus = _menus_for_thesis_modules(
        menus.get("user") or [], proposal_text=proposal_text
    )
    admin_menus = _menus_for_thesis_modules(
        _admin_menu_items(schema), proposal_text=proposal_text
    )
    has_user = bool(user_menus) or "org_users" in caps

    # 顺序对齐用例图/架构图：用户 → 岗位（商家等）→ 管理员
    sections: list[dict[str, Any]] = []
    if has_user:
        user_lab = _identity_label_from_slot(roles, "user")
        sections.append(
            {
                "label": user_lab,
                "modules": _menu_as_identity_modules(
                    user_menus, side="user", role_lab=user_lab, schema=schema
                ),
            }
        )
    for post in _delivered_staff_posts(schema):
        sec, _stats = _staff_identity_section(
            schema, post, proposal_text=proposal_text
        )
        if sec:
            sections.append(sec)
    if admin_menus:
        admin_lab = _identity_label_from_slot(roles, "admin")
        sections.append(
            {
                "label": admin_lab,
                "modules": _menu_as_identity_modules(
                    admin_menus, side="admin", role_lab=admin_lab, schema=schema
                ),
            }
        )

    model = _model_from_parsed_identities(
        sections,
        title=title,
        expand_details=expand_details,
        leaf_source="schema",
    )
    model["capabilities"] = list(schema.get("capabilities") or [])
    return model


def is_login_module_label(lab: str) -> bool:
    """登录 / 注册 / 登录注册 / 用户认证不单独占序列图席。"""
    if _is_auth_module_label(lab):
        return True
    stem = _module_stem(lab)
    if stem in {"登录", "注册", "登录注册", "注册登录", "认证"}:
        return True
    return bool(stem.endswith("认证") and len(stem) <= 6)


def _side_for_identity(label: str, schema: dict[str, Any]) -> str:
    """身份 → user|admin（岗位菜单仍挂 admin 表 /admin/*）。打分家：`_score_identity_section`。"""
    roles = schema.get("roles") if isinstance(schema.get("roles"), dict) else {}
    user_lab = _identity_label_from_slot(roles, "user")
    admin_lab = _identity_label_from_slot(roles, "admin")
    su = _score_identity_section(label, slot="user", role_lab=user_lab)
    sa = _score_identity_section(label, slot="admin", role_lab=admin_lab)
    # 岗位身份不是买家：侧栏操作用 admin 口径，菜单清单另走 _match_staff_post
    if _match_staff_post(label, schema):
        return "admin"
    return "admin" if sa > su else "user"


def _echo_module_leaf(details: list[str], lab: str) -> bool:
    """材料只写了「查看＋本模块名」这种空叶子。判定与用例图同一句。"""
    if len(details) != 1:
        return False
    from app.bake.schema.usecase_build import leaf_echoes_parent

    return leaf_echoes_parent(str(details[0] or ""), lab)


def _retarget_users_ops_for_merchant(lab: str, key: str, ops: list[str]) -> list[str]:
    """用户页兼管商家时，叶子跟模块名走，不跟「用户管理」抄同一套。"""
    if str(key or "").strip() != "users":
        return ops
    if not any(t in lab for t in ("主办方", "商家", "商户")):
        return ops
    noun = "主办方" if "主办方" in lab else "商家"
    return [str(p).replace("用户", noun) for p in ops]


def _bare_manage_only(details: list[str]) -> bool:
    """材料只留了一条「管理＋名词」。以「管理」开头且流程台已定名的圈名除外。"""
    if len(details) != 1:
        return False
    lab = str(details[0] or "").strip()
    from app.services.usecase_flows import flow_named_leaves

    if lab.startswith("管理") and lab in flow_named_leaves():
        return False
    try:
        from app.bake.schema.usecase_build import expand_manage_operation
    except Exception:  # noqa: BLE001
        return lab.startswith("管理")
    pieces = expand_manage_operation(lab)
    return len(pieces) == 1 and pieces[0].startswith("管理")


def _archive_noun_unless_shared(lab: str, schema: dict[str, Any]) -> str:
    """框名是另一件档案（剧目对场次）时用框上的名词，避免两框抄成同一套场次。"""
    try:
        from app.bake.schema.modules import _archive_biz_label
        from app.bake.schema.usecase_build import _business_object
    except Exception:  # noqa: BLE001
        return ""
    obj = str(_business_object(lab) or "").strip()
    arch = str(_archive_biz_label(schema) or "").strip() if schema else ""
    if not obj or not arch or obj == arch or arch in obj or obj in arch:
        return ""
    return obj


def _record_crud(lab: str) -> list[str]:
    """光杆「管理＋名词」对不上页面时，档案类仍展开查看、添加、修改、删除。"""
    blocked = ("审核", "评价", "订单", "售后", "退票", "退货", "统计", "留言", "用户")
    if any(t in str(lab or "") for t in blocked):
        return []
    try:
        from app.bake.schema.usecase_build import _business_object
    except Exception:  # noqa: BLE001
        return []
    obj = str(_business_object(lab) or "").strip()
    if not obj or obj.startswith("管理"):
        return []
    quad = [f"查看{obj}", f"添加{obj}", f"修改{obj}", f"删除{obj}"]
    if any(len(x) > 8 for x in quad):
        return []
    return quad


def _flow_operations(
    lab: str,
    *,
    side: str,
    schema: dict[str, Any],
    menu_items: list[dict[str, Any]],
) -> list[str]:
    """括号没写时，只用这个模块对得上的流程台操作。不补「查看 / 办理 / 维护」。"""
    if is_login_module_label(lab):
        return ["登录", "注册"] if "注册" in lab else ["登录"]
    keys = _menu_keys_for_module_text(lab, menu_items) if menu_items else []
    key = keys[0] if keys else ""
    if not key:
        bind = resolve_impl_capture_binding(name=lab, side=side, schema=schema)
        key = str((bind or {}).get("menu_key") or "").strip()
    if not key:
        return _fallback_figure_operation(lab, side=side)
    try:
        from app.bake.schema.usecase_descriptions import _case_kind
        from app.services.usecase_flows import diagram_phrases
    except Exception:  # noqa: BLE001
        return _fallback_figure_operation(lab, side=side)
    side_n = "user" if side == "user" else "admin"
    kind = _case_kind(key, side_n)
    kind, entity = _specialize_flow_for_label(lab, key, kind, side=side_n)
    if str(kind or "").startswith("archive") and not str(entity or "").strip():
        entity = _archive_noun_unless_shared(lab, schema) or entity
    if not kind:
        return _fallback_figure_operation(lab, side=side)
    ph = diagram_phrases(kind or "open", label=lab, entity=entity, schema=schema)
    if not ph:
        return _fallback_figure_operation(lab, side=side)
    try:
        from app.bake.schema.usecase_build import settle_operation_leaves
    except Exception:  # noqa: BLE001
        settle_operation_leaves = None  # type: ignore[assignment]
    out: list[str] = []
    parts = (
        settle_operation_leaves(list(ph.get("includes") or []))
        if settle_operation_leaves
        else [str(raw) for raw in (ph.get("includes") or [])]
    )
    try:
        from app.bake.schema.usecase_build import bind_leaf_to_parent
    except Exception:  # noqa: BLE001
        bind_leaf_to_parent = None  # type: ignore[assignment]
    taken: set[str] = {lab}
    for part in parts:
        s = _clip_operation_label(str(part), lab)
        if bind_leaf_to_parent:
            s = bind_leaf_to_parent(s, lab, taken)
        if s and s not in out and s != lab:
            out.append(s)
            taken.add(s)
    out = _retarget_users_ops_for_merchant(lab, key, out)
    return out or _fallback_figure_operation(lab, side=side)


def _fallback_figure_operation(lab: str, *, side: str) -> list[str]:
    """流程台对不上时，仍留一个竖框。动词跟用例图同一套，不另写「查看 / 办理」。"""
    try:
        from app.bake.schema.usecases import _l1_label_from_material
    except Exception:  # noqa: BLE001
        return [lab] if lab else []
    op = _clip_operation_label(_l1_label_from_material(lab, side=side), lab)
    op = (op or lab).strip()
    try:
        from app.bake.schema.usecase_build import bind_leaf_to_parent

        op = bind_leaf_to_parent(op, lab, {lab}) or op
    except Exception:  # noqa: BLE001
        pass
    return [op] if op else []


def _specialize_flow_for_label(
    lab: str, key: str, kind: str, *, side: str
) -> tuple[str, str]:
    """菜单被旁边模块共用时，按本框名字改流程台 kind / 实体，不另起菜单。"""
    name = str(lab or "")
    if any(t in name for t in ("分类", "类别")):
        noun = "类别" if ("类别" in name and "分类" not in name) else "分类"
        return "category", noun
    if side == "user" and any(t in name for t in ("售后", "退货", "退票")):
        return "", ""
    if any(t in name for t in ("售后", "退货", "退票")):
        return "ticket_pending", "售后"
    if (
        any(t in name for t in ("审批", "审核", "提报"))
        and "评价" not in name
        and "公告" not in name
    ):
        return "ticket_pending", ""
    if any(t in name for t in ("下架", "违规")):
        return "ticket_pending", ""
    entity = "座位" if ("座位" in name and "场次" not in name) else ""
    return str(kind or ""), entity


def _peel_ops_matching_label(lab: str, details: list[str]) -> list[str]:
    """同一套流程台叶子被两框抄走时，按框名留下对得上的那几条。"""
    themes: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = (
        (("详情",), ("详情",)),
        (("检索", "搜索"), ("浏览", "检索", "搜索")),
        (("监控",), ("查看",)),
        (("仲裁", "监督"), ("办理", "仲裁")),
        (("核销",), ("核销", "确认")),
        (("下架", "违规"), ("下架", "违规", "待办")),
        (("座位",), ("座位",)),
        (("分类", "类别"), ("分类", "类别")),
        (("售后", "退货", "退票"), ("售后", "退", "待办")),
        (("审批", "审核", "提报"), ("待办", "审批", "审核")),
    )
    for lab_toks, op_toks in themes:
        if any(t in lab for t in lab_toks):
            hit = [d for d in details if any(t in d for t in op_toks)]
            if hit:
                return hit
    return []


def _operations_unlike_sibling(
    lab: str,
    details: list[str],
    siblings: list[dict[str, Any]],
    *,
    side: str,
    schema: dict[str, Any],
    menu_items: list[dict[str, Any]],
) -> list[str]:
    """复合框若抄了旁边已经有的那一半（订单 vs 订单与售后退票），改画另一半。"""
    if not details:
        return details
    if compound_task_needs_two_boxes(lab):
        parts = [p for p in _COMPOUND_SPLIT.split(_display_module_name(lab)) if len(p) >= 2]
        for sib in siblings:
            slab = str(sib.get("label") or "").strip()
            sdet = [str(d) for d in (sib.get("details") or []) if str(d)]
            if not slab or slab == lab or sdet != details:
                continue
            if not any(
                _same_function_name(slab, part) or part in slab or slab in part
                for part in parts
            ):
                continue
            rest = [
                part
                for part in parts
                if not (
                    _same_function_name(slab, part) or part in slab or slab in part
                )
            ]
            alt: list[str] = []
            for part in rest:
                for op in _flow_operations(part, side=side, schema=schema, menu_items=menu_items):
                    if op and op not in alt:
                        alt.append(op)
            if alt and alt != details:
                return alt
            fb = _fallback_figure_operation("".join(rest) or lab, side=side)
            if fb and fb != details:
                return fb
    copied = False
    for sib in siblings:
        slab = str(sib.get("label") or "").strip()
        sdet = [str(d) for d in (sib.get("details") or []) if str(d)]
        if slab and slab != lab and sdet == details:
            copied = True
            break
    if not copied:
        return details
    peeled = _peel_ops_matching_label(lab, details)
    if peeled:
        return peeled
    alt = _flow_operations(lab, side=side, schema=schema, menu_items=menu_items)
    if alt and alt != details:
        return alt
    fb = _fallback_figure_operation(lab, side=side)
    if fb and fb != details:
        return fb
    return details


def _operations_for_stat_module(lab: str, details: list[str], *, side: str) -> list[str]:
    """统计/汇总不要照抄旁边订单、核销的操作。已是数据分析的留下。"""
    name = _display_module_name(lab)
    if not any(t in name for t in ("统计", "汇总", "数据分析")):
        return details
    if any(any(k in op for k in ("数据", "统计", "汇总")) for op in details):
        return details
    fb = _fallback_figure_operation(lab, side=side)
    return fb if fb and fb != details else details


def _staff_ops_when_copied(lab: str, schema: dict[str, Any] | None = None) -> list[str]:
    """岗位和总管框名、叶子都一样时，岗位改成自己的动作。"""
    name = str(lab or "")
    if "订单" in name:
        try:
            from app.bake.schema.usecase_desc_cases import _cinema_skin

            face = _cinema_skin(schema)
        except Exception:  # noqa: BLE001
            face = None
        if face == "performance":
            return ["查看待核销订单", "确认观演"]
        if face == "cinema":
            return ["查看待核销订单", "确认观影"]
        return ["查看待发货订单", "确认发货"]
    if "售后" in name or "退货" in name:
        return ["审核售后", "查看售后详情"]
    if "评价" in name:
        return ["回复评价"]
    if "活动" in name:
        return ["查看活动详情", "提交活动"]
    return []


def _retarget_staff_copies(sections: list[dict[str, Any]], schema: dict[str, Any]) -> None:
    """岗位写在总管前面时也要改岗位，不能只改后出现的那一栏。"""
    groups: dict[tuple[str, tuple[str, ...]], list[tuple[str, dict[str, Any]]]] = {}
    for sec in sections:
        ident = str(sec.get("label") or "")
        for mod in sec.get("modules") or []:
            if not isinstance(mod, dict):
                continue
            lab = str(mod.get("label") or "").strip()
            det = tuple(str(d) for d in (mod.get("details") or []) if str(d))
            groups.setdefault((lab, det), []).append((ident, mod))
    for (lab, det), rows in groups.items():
        if len({ident for ident, _mod in rows}) < 2:
            continue
        if not any(not _match_staff_post(ident, schema) for ident, _mod in rows):
            continue
        alt = _staff_ops_when_copied(lab, schema)
        if not alt or tuple(alt) == det:
            continue
        for ident, mod in rows:
            if _match_staff_post(ident, schema):
                mod["details"] = list(alt)


def _ops_stated_by_module_name(
    lab: str, schema: dict[str, Any] | None = None
) -> list[str]:
    """框名已经写了发货或回复评价时，叶子跟框名，不留「办理订单 / 管理评价」。"""
    name = str(lab or "")
    if "回复" in name and "评价" in name:
        return ["回复评价"]
    if "发货" not in name:
        return []
    try:
        from app.bake.schema.usecase_desc_cases import _cinema_skin

        face = _cinema_skin(schema)
    except Exception:  # noqa: BLE001
        face = None
    if face in ("performance", "cinema"):
        return []
    return ["查看待发货订单", "确认发货"]


def _apply_named_module_ops(
    sections: list[dict[str, Any]], schema: dict[str, Any]
) -> None:
    for sec in sections:
        for mod in sec.get("modules") or []:
            if not isinstance(mod, dict):
                continue
            alt = _ops_stated_by_module_name(str(mod.get("label") or ""), schema)
            if alt:
                mod["details"] = list(alt)


def _menu_items_for_identity(
    identity: str,
    side: str,
    schema: dict[str, Any],
    menus: dict[str, Any],
) -> list[dict[str, Any]]:
    """身份段菜单：命中岗位 → `_staff_menu_items`；总管 → `_admin_menu_items`。"""
    post = _match_staff_post(identity, schema)
    if post:
        return _side_menu_items(_staff_menu_items(schema, post))
    if side == "admin":
        return _side_menu_items(_admin_menu_items(schema) or list(menus.get("admin") or []))
    return _side_menu_items(list(menus.get(side) or []))


def _with_figure_operations(
    sections: list[dict[str, Any]],
    schema: dict[str, Any],
) -> list[dict[str, Any]]:
    menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
    out: list[dict[str, Any]] = []
    for sec in sections:
        ident = str(sec.get("label") or "")
        side = _side_for_identity(ident, schema)
        items = _menu_items_for_identity(ident, side, schema, menus)
        mods: list[dict[str, Any]] = []
        for mod in sec.get("modules") or []:
            lab = str(mod.get("label") or "").strip()
            details = [str(d).strip() for d in (mod.get("details") or []) if str(d).strip()]
            if details:
                try:
                    from app.bake.schema.usecase_build import settle_operation_leaves
                except Exception:  # noqa: BLE001
                    settle_operation_leaves = None  # type: ignore[assignment]
                parts = settle_operation_leaves(details) if settle_operation_leaves else details
                expanded: list[str] = []
                for part in parts:
                    bit = _clip_operation_label(str(part), lab) or str(part)
                    if bit and bit not in expanded:
                        expanded.append(bit)
                details = expanded
                # 光杆「管理某某」或「查看＋模块名」仍对流程台；对不上菜单的保持一条。
                if _bare_manage_only(details) or _echo_module_leaf(details, lab):
                    flowed = _flow_operations(
                        lab, side=side, schema=schema, menu_items=items
                    )
                    if flowed and flowed != details:
                        details = flowed
            else:
                details = _flow_operations(lab, side=side, schema=schema, menu_items=items)
            if _bare_manage_only(details):
                quad = _record_crud(lab)
                if quad:
                    details = quad
            kept_key = str(mod.get("menu_key") or "").strip()
            mods.append(
                {
                    "label": lab,
                    "details": [d for d in details if d],
                    "menu_key": kept_key,
                }
            )
        for mod in mods:
            lab = str(mod.get("label") or "")
            details = _operations_unlike_sibling(
                lab,
                list(mod.get("details") or []),
                mods,
                side=side,
                schema=schema,
                menu_items=items,
            )
            mod["details"] = _operations_for_stat_module(lab, details, side=side)
            existing = str(mod.get("menu_key") or "").strip()
            keys = _menu_keys_for_module_text(lab, items) if items else []
            mod["side"] = side
            # 已有 key 不覆盖；否则才短签重猜 / 宿主补绑
            if existing:
                mod["menu_key"] = existing
            else:
                bind = resolve_impl_capture_binding(
                    name=lab, side=side, menu_key="", schema=schema
                )
                mod["menu_key"] = str(bind.get("menu_key") or "").strip() or (
                    str(keys[0]) if keys else ""
                )
        out.append(
            {
                "label": ident,
                "modules": _drop_identity_echo_modules(ident, mods),
            }
        )
    _retarget_staff_copies(out, schema)
    _apply_named_module_ops(out, schema)
    return out


def _ensure_delivered_addon_modules(
    sections: list[dict[str, Any]],
    schema: dict[str, Any],
) -> list[dict[str, Any]]:
    """开则必交：材料未点名、但能力已开且菜单已挂的岛，补进对应身份框。

    当前：``ai_assistant`` → 用户「AI助手」、管理端「AI知识库」（有菜单才补）。
    """
    caps = {str(c) for c in (schema.get("capabilities") or [])}
    if "ai_assistant" not in caps:
        return sections
    menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
    want: list[tuple[str, str, str]] = []
    # (side_filter, menu_key, prefer identity slot)
    user_items = _side_menu_items(list(menus.get("user") or []))
    admin_items = _side_menu_items(list(menus.get("admin") or []))
    for it in user_items:
        if str(it.get("key") or "") == "ai_assistant":
            want.append(
                (
                    "user",
                    "ai_assistant",
                    str(it.get("label") or "AI助手").strip() or "AI助手",
                )
            )
    for it in admin_items:
        if str(it.get("key") or "") == "ai_knowledge":
            want.append(
                (
                    "admin",
                    "ai_knowledge",
                    str(it.get("label") or "AI知识库").strip() or "AI知识库",
                )
            )
    if not want:
        return sections

    out = [dict(sec) for sec in sections]
    for side_need, mkey, lab in want:
        placed = False
        for sec in out:
            ident = str(sec.get("label") or "")
            side = _side_for_identity(ident, schema)
            if side_need == "user" and side != "user":
                continue
            if side_need == "admin" and side == "user":
                continue
            # 知识库挂总管，不挂商家岗
            if mkey == "ai_knowledge" and _match_staff_post(ident, schema):
                continue
            mods = list(sec.get("modules") or [])
            if any(str(m.get("menu_key") or "") == mkey for m in mods if isinstance(m, dict)):
                placed = True
                break
            if any(
                mkey in _menu_keys_for_module_text(str(m.get("label") or ""), [{"key": mkey, "label": lab}])
                for m in mods
                if isinstance(m, dict)
            ):
                placed = True
                break
            mods.append({"label": lab, "details": [], "menu_key": mkey, "side": side})
            sec["modules"] = mods
            placed = True
            break
        if placed:
            continue
    return out


def _partition_capturable_modules(
    sections: list[dict[str, Any]],
    schema: dict[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """写进第5章/采图的必须有 path；材料有、交付无页 → omitted，禁止「有字无图」。"""
    kept_secs: list[dict[str, Any]] = []
    omitted: list[dict[str, str]] = []
    for sec in sections:
        ident = str(sec.get("label") or "").strip()
        side = _side_for_identity(ident, schema)
        kept_mods: list[dict[str, Any]] = []
        for mod in sec.get("modules") or []:
            if not isinstance(mod, dict):
                continue
            lab = str(mod.get("label") or "").strip()
            if not lab:
                continue
            mkey = str(mod.get("menu_key") or "").strip()
            if is_login_module_label(lab):
                kept_mods.append({**mod, "side": side, "menu_key": mkey})
                continue
            bind = resolve_impl_capture_binding(
                name=lab, side=side, menu_key=mkey, schema=schema
            )
            path = str(bind.get("path") or "").strip()
            if path:
                kept_mods.append(
                    {
                        **mod,
                        "side": side,
                        "menu_key": str(bind.get("menu_key") or mkey).strip(),
                    }
                )
                continue
            omitted.append(
                {
                    "kind": "undelivered_page",
                    "branch": ident,
                    "side": side,
                    "label": lab,
                    "note": f"{ident}「{lab}」材料有、本包无对应页面，不进系统实现插图",
                }
            )
        if kept_mods:
            kept_secs.append({"label": ident, "modules": kept_mods})
    return kept_secs, omitted


def _drop_identity_echo_modules(
    identity: str, modules: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """模块名和身份名是同一个词，旁边又已有个人资料，就不再画第二遍。

    任务书常写「用户模块」。身份已经叫用户时，这一格就是个人资料。
    旁边有个人中心 / 个人资料时，两格是同一个功能。没有旁边那一格时，材料里的这个名字仍留下。
    """
    ident = _display_module_name(identity)
    if not ident:
        return modules
    others = [
        m
        for m in modules
        if _display_module_name(str(m.get("label") or "")) != ident
    ]

    def covered(details: list[str]) -> bool:
        for sib in others:
            slab = str(sib.get("label") or "")
            sdet = [str(d) for d in (sib.get("details") or []) if str(d)]
            if details and details == sdet:
                return True
            blob = slab + "".join(sdet)
            if any(t in blob for t in ("个人中心", "个人资料", "个人信息")) and (
                not details or all(("个人" in d or "资料" in d) for d in details)
            ):
                return True
        return False

    kept: list[dict[str, Any]] = []
    for mod in modules:
        lab = _display_module_name(str(mod.get("label") or ""))
        details = [str(d) for d in (mod.get("details") or []) if str(d)]
        if lab == ident and covered(details):
            continue
        kept.append(mod)
    return kept


def figure_modules_for_sections(sections: list[dict[str, Any]]) -> list[dict[str, str]]:
    """功能图上的模块，顺序与第 4 章句子相同。

    带 side/menu_key（有则），供用例描述按键选题、不硬拷叶子当用例名。
    """
    rows: list[dict[str, str]] = []
    for sec in sections:
        ident = str(sec.get("label") or "").strip()
        for mod in sec.get("modules") or []:
            name = str(mod.get("label") or "").strip()
            if not (ident and name):
                continue
            row: dict[str, str] = {"identity": ident, "name": name}
            side = str(mod.get("side") or "").strip()
            mkey = str(mod.get("menu_key") or "").strip()
            if side:
                row["side"] = side
            if mkey:
                row["menu_key"] = mkey
            rows.append(row)
    return rows


def chapter_sentences_for_sections(sections: list[dict[str, Any]]) -> list[str]:
    """第 4 章只复述功能图的模块排，不写第三层。"""
    from app.bake.schema.thesis_frames import chapter_module_sentence
    lines: list[str] = []
    for sec in sections:
        branch = str(sec.get("label") or "").strip()
        names = [
            str(m.get("label") or "").strip()
            for m in (sec.get("modules") or [])
            if str(m.get("label") or "").strip()
        ]
        if branch and names:
            lines.append(chapter_module_sentence(branch, names))
    return lines


def _impl_capture_role(
    *,
    side: str,
    identity: str,
    schema: dict[str, Any] | None = None,
) -> str:
    """采图登录角色：命中 `staff_posts` → staff，否则 user/admin。"""
    side_n = str(side or "").strip().lower() or "user"
    if side_n == "user":
        return "user"
    if side_n == "staff" or _match_staff_post(identity, schema):
        return "staff"
    return "admin"


def _impl_figure_row(
    *,
    fig: int,
    identity: str,
    name: str,
    side: str,
    menu_key: str,
    schema: dict[str, Any] | None = None,
) -> dict[str, Any]:
    side_n = str(side or "").strip() or "user"
    name_n = str(name or "").strip()
    if is_login_module_label(name_n):
        path = "/admin/login" if side_n in ("admin", "staff", "special") else "/login"
        mkey = str(menu_key or "").strip()
        host_label = ""
        bind_kind = "login"
    else:
        bind = resolve_impl_capture_binding(
            name=name_n,
            side=side_n,
            menu_key=str(menu_key or "").strip(),
            schema=schema,
        )
        mkey = str(bind.get("menu_key") or "").strip()
        path = str(bind.get("path") or "").strip()
        host_label = str(bind.get("host_label") or "").strip()
        bind_kind = str(bind.get("bind_kind") or "").strip()
    role = _impl_capture_role(side=side_n, identity=identity, schema=schema)
    row: dict[str, Any] = {
        "figure_no": fig,
        "figure_id": f"5.{fig}",
        "identity": identity,
        "name": name_n,
        "side": side_n,
        "role": role,
        "menu_key": mkey,
        "path": path,
    }
    if host_label:
        row["host_label"] = host_label
    if bind_kind:
        row["bind_kind"] = bind_kind
    return row


def enrich_impl_figures_for_capture(
    figures: list[dict[str, Any]] | None,
    *,
    schema: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """读旧缓存图位时补 path：已有可用 path 保留；空 path 再走绑定。

    避免「逻辑已能绑宿主/chrome，齐度仍显示无页面」的假红。
    """
    out: list[dict[str, Any]] = []
    for raw in figures or []:
        if not isinstance(raw, dict):
            continue
        row = dict(raw)
        name = str(row.get("name") or "").strip()
        side = str(row.get("side") or "").strip() or "user"
        path = str(row.get("path") or "").strip()
        mkey = str(row.get("menu_key") or "").strip()
        if is_login_module_label(name):
            if not path:
                path = (
                    "/admin/login"
                    if side in ("admin", "staff", "special")
                    else "/login"
                )
                row["path"] = path
                row["bind_kind"] = "login"
            out.append(row)
            continue
        if path:
            out.append(row)
            continue
        bind = resolve_impl_capture_binding(
            name=name, side=side, menu_key=mkey, schema=schema
        )
        new_key = str(bind.get("menu_key") or "").strip()
        new_path = str(bind.get("path") or "").strip()
        if new_path:
            row["menu_key"] = new_key
            row["path"] = new_path
            host = str(bind.get("host_label") or "").strip()
            kind = str(bind.get("bind_kind") or "").strip()
            if host:
                row["host_label"] = host
            if kind:
                row["bind_kind"] = kind
        out.append(row)
    return out


def impl_figures_for_sections(
    sections: list[dict[str, Any]],
    *,
    schema: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """系统实现图位：与 chapter5 图号同源（5.1 起），带 side/menu_key/path 供静默采图。"""
    rows: list[dict[str, Any]] = []
    fig = 1
    for sec in sections:
        ident = str(sec.get("label") or "").strip()
        mods = [
            m
            for m in (sec.get("modules") or [])
            if isinstance(m, dict) and str(m.get("label") or "").strip()
        ]
        if not ident or not mods:
            continue
        for mod in mods:
            name = str(mod.get("label") or "").strip()
            rows.append(
                _impl_figure_row(
                    fig=fig,
                    identity=ident,
                    name=name,
                    side=str(mod.get("side") or ""),
                    menu_key=str(mod.get("menu_key") or ""),
                    schema=schema,
                )
            )
            fig += 1
    return rows


def impl_figures_from_figure_modules(
    figure_modules: list[dict[str, Any]] | None,
    *,
    schema: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """旧图缓存无 impl_figures 时，按 figure_modules 顺序回填图位（图号仍从 5.1）。"""
    rows: list[dict[str, Any]] = []
    fig = 1
    for raw in figure_modules or []:
        if not isinstance(raw, dict):
            continue
        ident = str(raw.get("identity") or "").strip()
        name = str(raw.get("name") or "").strip()
        if not (ident and name):
            continue
        rows.append(
            _impl_figure_row(
                fig=fig,
                identity=ident,
                name=name,
                side=str(raw.get("side") or ""),
                menu_key=str(raw.get("menu_key") or ""),
                schema=schema,
            )
        )
        fig += 1
    return rows


def chapter5_plain_for_sections(
    sections: list[dict[str, Any]],
    *,
    noun: str,
    schema: dict[str, Any] | None = None,
) -> str:
    """第 5 章系统实现。只写功能图上的模块，图号从 5.1 起，明年改 thesis_frames。"""
    from app.bake.schema.thesis_frames import (
        chapter5_heading,
        chapter5_intro,
        chapter5_module_line,
        chapter5_module_line_on_host,
        chapter5_section_heading,
        chapter5_section_lead,
    )

    chunks = [chapter5_heading(noun), "", chapter5_intro(noun), ""]
    figs = impl_figures_for_sections(sections, schema=schema)
    if not figs:
        return ""
    by_ident: dict[str, list[dict[str, Any]]] = {}
    for row in figs:
        if not str(row.get("path") or "").strip():
            continue
        by_ident.setdefault(str(row.get("identity") or ""), []).append(row)
    for i, (ident, rows) in enumerate(by_ident.items(), start=1):
        names = [str(r.get("name") or "") for r in rows]
        chunks.append(chapter5_section_heading(i, ident))
        chunks.append(chapter5_section_lead(ident, "、".join(names)))
        for j, row in enumerate(rows, start=1):
            name = str(row.get("name") or "")
            fig_no = int(row.get("figure_no") or j)
            host = str(row.get("host_label") or "").strip()
            if host:
                chunks.append(chapter5_module_line_on_host(j, name, host, fig_no))
            else:
                chunks.append(chapter5_module_line(j, name, fig_no))
        chunks.append("")
    return "\n".join(chunks).rstrip() + "\n"


_SEQ_PREFER = ("选座", "购票", "下单", "购物车", "支付", "订单", "预约", "核销", "库存", "售后")


def _sequence_shell_label(lab: str) -> bool:
    """首页、个人资料、登录不占默认序列图。身份下面还有业务模块时再跳过。"""
    raw = str(lab or "").strip()
    if not raw or is_login_module_label(raw):
        return True
    if any(k in raw for k in ("首页", "个人中心", "个人信息", "个人资料", "轮播", "公告")):
        return True
    if "鉴权" in raw or "后台登录" in raw:
        return True
    stem = _module_stem(raw)
    return stem in {"用户管理", "用户", "账号"}


def _sequence_rank(lab: str) -> int:
    for i, tok in enumerate(_SEQ_PREFER):
        if tok in lab:
            return i
    return len(_SEQ_PREFER)


def function_figure_sequence_picks(
    sections: list[dict[str, Any]],
) -> list[dict[str, str]]:
    """序列图从功能图取：每身份优先购物/订单一类；不够 3 张再从第一张向右补。"""

    def ranked(sec: dict[str, Any]) -> list[dict[str, Any]]:
        mods = [
            m
            for m in (sec.get("modules") or [])
            if str(m.get("label") or "").strip()
            and not is_login_module_label(str(m.get("label") or ""))
        ]
        business = [m for m in mods if not _sequence_shell_label(str(m.get("label") or ""))]
        pool = business or mods
        return sorted(
            pool,
            key=lambda m: (_sequence_rank(str(m.get("label") or "")), pool.index(m)),
        )

    def biz(sec: dict[str, Any]) -> list[dict[str, Any]]:
        return ranked(sec)

    usable = [s for s in sections if biz(s)]
    picks: list[tuple[dict[str, Any], dict[str, Any]]] = []
    if len(usable) >= 3:
        seen_labs: set[str] = set()
        for sec in usable[:3]:
            chosen = None
            for mod in biz(sec):
                lab = str(mod.get("label") or "")
                if lab and lab not in seen_labs:
                    chosen = mod
                    break
            if chosen is None:
                chosen = biz(sec)[0]
            seen_labs.add(str(chosen.get("label") or ""))
            picks.append((sec, chosen))
    else:
        for sec in usable:
            picks.append((sec, biz(sec)[0]))
            if len(picks) >= 3:
                break
        if usable and len(picks) < 3:
            first_mods = biz(usable[0])
            used = {
                str(m.get("label") or "")
                for sec, m in picks
                if sec is usable[0]
            }
            for mod in first_mods:
                lab = str(mod.get("label") or "")
                if lab in used:
                    continue
                picks.append((usable[0], mod))
                used.add(lab)
                if len(picks) >= 3:
                    break
    out: list[dict[str, str]] = []
    for sec, mod in picks[:3]:
        lab = str(mod.get("label") or "").strip()
        out.append({"identity": str(sec.get("label") or ""), "label": lab})
    return out


def _model_by_identity(
    schema: dict[str, Any],
    *,
    title: str,
    proposal_text: str = "",
    expand_details: bool = True,
    links: dict[str, dict[str, list[str]]] | None = None,
    separate: list[dict[str, str]] | None = None,
    function_links: list[dict[str, Any]] | None = None,
    honor_operator_fold: bool = False,
) -> dict[str, Any]:
    """按身份：材料功能清单是框的真源。没有清单就不画，不拿菜单顶上。"""
    pending: list[dict[str, Any]] = []
    sections, omitted = resolve_material_function_sections(
        proposal_text,
        schema=schema,
        links=links,
        separate=separate,
        pending=pending,
        honor_operator_fold=honor_operator_fold,
    )
    if not sections:
        blank = _model_from_parsed_identities(
            [],
            title=title,
            expand_details=expand_details,
            leaf_source="materials",
        )
        blank["leaf_source_note"] = _MATERIAL_WEAK_NOTE
        blank["chapter_sentences"] = []
        blank["chapter5_plain"] = ""
        blank["impl_figures"] = []
        blank["figure_modules"] = []
        blank["chapter_align_note"] = ""
        blank["capabilities"] = list(schema.get("capabilities") or [])
        warnings: list[dict[str, str]] = []
        if (proposal_text or "").strip():
            warnings.append(
                {
                    "kind": "parse_empty",
                    "detail": "材料没有抽出功能清单，不画功能结构图",
                }
            )
        blank = _attach_material_parse_warnings(blank, warnings)
        blank["function_pending"] = []
        return blank

    drawn = _with_figure_operations(sections, schema)
    drawn = _ensure_delivered_addon_modules(drawn, schema)
    # 功能图按材料画全。采图和第 5 章只留有页面的模块，不造一页没有的截图。
    capturable, undelivered = _partition_capturable_modules(drawn, schema)
    omitted = list(omitted) + list(undelivered)
    # 第 4 章读图上的模块排。和身份重名、已被旁边个人资料盖住的那一格不写第二遍。
    sentences = chapter_sentences_for_sections(drawn)
    from app.bake.schema.thesis_frames import chapter_align_note
    from app.bake.schema.zh_copy import delivery_system_noun

    figure_rows = figure_modules_for_sections(drawn)
    impl_figs = impl_figures_for_sections(capturable, schema=schema)
    chapter5 = chapter5_plain_for_sections(
        capturable, noun=delivery_system_noun(title), schema=schema
    )
    model = _model_from_parsed_identities(
        drawn,
        title=title,
        expand_details=expand_details,
        leaf_source="materials",
    )
    model["capabilities"] = list(schema.get("capabilities") or [])
    model["chapter_sentences"] = sentences
    model["figure_modules"] = figure_rows
    model["impl_figures"] = impl_figs
    model["chapter5_plain"] = chapter5
    model["chapter_align_note"] = ""
    notes = []
    for row in omitted:
        note = str(row.get("note") or "").strip()
        if note and note not in notes:
            notes.append(note)
    if notes:
        prev = str(model.get("leaf_source_note") or "").strip()
        extra = "；".join(notes)
        model["leaf_source_note"] = f"{prev}；{extra}" if prev else extra
    model["function_links"] = list(function_links or [])
    model["function_pending"] = [
        {
            "identity": str(row.get("identity") or ""),
            "task": str(row.get("task") or ""),
            "opening": [str(x) for x in (row.get("opening") or []) if str(x)],
        }
        for row in pending
        if str(row.get("task") or "") and row.get("opening")
    ]
    model["chapter_align_note"] = chapter_align_note(model["function_pending"])
    return model



def _model_by_biz(schema: dict[str, Any], *, title: str) -> dict[str, Any]:
    menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
    caps = {str(c) for c in (schema.get("capabilities") or [])}
    indexed = _index_menu_items(menus)
    has_user_surface = bool(menus.get("user")) or "org_users" in caps

    buckets: dict[str, list[dict]] = {}
    biz_order: list[str] = []

    def _ensure(biz_id: str) -> list[dict]:
        if biz_id not in buckets:
            buckets[biz_id] = []
            biz_order.append(biz_id)
        return buckets[biz_id]

    if has_user_surface:
        _ensure("user").extend(_auth_nodes())

    for key in _menu_keys_in_order(menus):
        for item in indexed.get(key) or []:
            lab = str(item.get("label") or "")
            short_item = dict(item)
            short_item["label"] = _clean_module_leaf_label(lab)
            _ensure(_biz_id_for_item(key, lab)).append(short_item)

    _merge_slot_order_buckets(buckets, biz_order)

    roots: list[dict] = []
    for biz_id in _reorder_biz_ids(biz_order):
        kids = buckets.get(biz_id) or []
        if not kids:
            continue
        group_lab = _clean_module_leaf_label(_infer_biz_label(biz_id, kids, schema))
        if len(kids) == 1 and str(kids[0].get("label") or "") == group_lab:
            leaf = dict(kids[0])
            leaf["id"] = f"biz:{biz_id}"
            leaf["source"] = "biz"
            roots.append(leaf)
        else:
            roots.append(_node(f"biz:{biz_id}", group_lab, source="biz", children=kids))

    try:
        from app.services.diagram_titles import figure_title_from_schema

        fig_title = figure_title_from_schema(
            schema, "modules", name=title or "系统"
        )
    except Exception:  # noqa: BLE001
        fig_title = f"{title}功能模块图" if title else "功能模块图"
    return {
        "title": title,
        "figure_title": fig_title,
        "layout": "biz",
        "leaf_source": "schema",
        "leaf_source_note": "",
        "expand_details": False,
        "root": _node("root", title, source="system", children=roots),
        "capabilities": list(schema.get("capabilities") or []),
    }


# 图面叶子硬闸：超过则记 findings（全选题同一标准，禁止靠人盯 SVG）

def _branch_is_identity_role(lab: str) -> bool:
    """身份枝才查「复读角色前缀」；业务枝「商品→商品浏览」是正常菜单名。"""
    s = (lab or "").strip()
    if not s:
        return False
    return any(
        t in s
        for t in (
            "用户",
            "买家",
            "顾客",
            "会员",
            "患者",
            "学生",
            "管理员",
            "平台",
            "商家",
            "商户",
            "店家",
            "馆员",
            "骑手",
            "店员",
        )
    )


def audit_module_model(
    model: dict[str, Any] | None,
    *,
    override_ids: set[str] | frozenset[str] | None = None,
) -> list[dict[str, str]]:
    """机器闸：身份/业务枝下的一级叶子不得散文、不得带「模块」、不得复读角色前缀。

    ``override_ids``：生效字来自手调/补丁的 node id；findings 增 ``source`` /
    ``override_key``（pack-overrides §6.6），不另起闸。
    """
    if not isinstance(model, dict):
        return []
    root = model.get("root") if isinstance(model.get("root"), dict) else {}
    findings: list[dict[str, str]] = []
    ov = override_ids if override_ids is not None else None

    def add(kind: str, branch: str, label: str, detail: str, nid: str = "") -> None:
        row: dict[str, str] = {
            "kind": kind,
            "branch": branch,
            "label": label,
            "detail": detail,
        }
        if ov is not None:
            if nid and nid in ov:
                row["source"] = "override"
                row["override_key"] = f"module_labels.{nid}"
            else:
                row["source"] = "machine"
        findings.append(row)

    def audit_leaf(lab: str, role_lab: str, nid: str = "", source: str = "") -> None:
        if not lab:
            add("empty", role_lab, lab, "空叶子", nid)
            return
        if _is_leaked_section_module_label(lab) or _is_prose_module_label(lab):
            add("prose", role_lab, lab, "散文/泄漏段头进图", nid)
        if "模块" in lab or lab.endswith("子模块") or lab.endswith("功能"):
            add("suffix", role_lab, lab, "叶子仍带「模块/功能」尾", nid)
        if lab.endswith("等"):
            add("etc", role_lab, lab, "叶子以「等」收尾", nid)
        if "以及" in lab or "划分为" in lab or "功能模块划分" in lab:
            add("glue", role_lab, lab, "并列/段头未切开", nid)
        # 材料清单上的原话可以长，也可以带身份词（用户认证、管理员登录）。
        # 菜单回落的叶子仍查前缀和字数。
        from_list = source == "materials" or source.startswith("materials:")
        if not from_list and role_lab and _branch_is_identity_role(role_lab):
            for pref in _role_prefix_candidates(role_lab):
                if pref and lab.startswith(pref) and lab != pref:
                    add("role_prefix", role_lab, lab, f"复读角色前缀「{pref}」", nid)
                    break
        if not from_list and len(lab) > _LEAF_GATE_MAX_LEN:
            add("too_long", role_lab, lab, f"超过 {_LEAF_GATE_MAX_LEN} 字", nid)

    for branch in root.get("children") or []:
        if not isinstance(branch, dict):
            continue
        role_lab = str(branch.get("label") or "").strip()
        branch_id = str(branch.get("id") or "").strip()
        kids = [c for c in (branch.get("children") or []) if isinstance(c, dict)]
        if not kids:
            # 按业务单叶提升到根下：自身即叶子
            audit_leaf(role_lab, "", branch_id)
            continue
        for leaf in kids:
            src = str(leaf.get("source") or "")
            if src.endswith(":detail"):
                continue
            audit_leaf(
                str(leaf.get("label") or "").strip(),
                role_lab,
                str(leaf.get("id") or "").strip(),
                src,
            )
    return findings


def attach_module_label_gate(
    model: dict[str, Any],
    *,
    override_ids: set[str] | frozenset[str] | None = None,
) -> dict[str, Any]:
    """给模型挂 label_gate；红则写入 leaf_source_note，导出卡可直接红。"""
    findings = audit_module_model(model, override_ids=override_ids)
    ok = not findings
    note = "" if ok else f"模块图叶子文案检查红 {len(findings)} 处（散文/超长/带模块尾/角色前缀等）"
    model["label_gate"] = {
        "ok": ok,
        "findings": findings[:30],
        "note": note,
    }
    if note:
        prev = str(model.get("leaf_source_note") or "").strip()
        model["leaf_source_note"] = f"{prev}；{note}" if prev else note
    return model


