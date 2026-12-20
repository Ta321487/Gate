"""用例图·排版并画出。"""

from __future__ import annotations

from app.bake.schema.usecase_build import (
    FONT_CN,
    PACK_WORK_PAGES,
    _UC_H,
    _UC_W,
    _VERB_PREFIX_RE,
    _esc,
    _find_staff_post,
    _label_has_hollow_fluff,
    _new_id,
    _normalize_actor_id,
    _noun_stem,
    _read_json,
    _resolve_actor_items,
    json,
    l1_count_bounds,
    looks_latin,
    re,
    resolve_usecase_style,
)
from app.bake.schema.usecase_from_list import (
    _ACTOR_X,
    _COL_CENTER_GAP,
    _COL_L1L2_GAP,
    _L1_CX,
    _L2_CX,
    _PAD_X,
    _PAD_Y,
    _ROW_GAP,
    _ROW_GAP_L2,
    _UC_L2_H,
    _UC_L2_W,
    list_usecase_actors,
    usecase_model,
)

def layout_usecase(model: dict[str, Any]) -> dict[str, Any]:
    """计算布局；椭圆同尺寸。

    行数多时按样例走双列（Actor 居中在底，一级用例分左右两列、二级朝外侧展开），
    行数少时保持左起单列，避免窄图被拉太宽。
    """
    level1 = [uc for uc in (model.get("level1") or []) if isinstance(uc, dict)]
    blocks = []
    for uc in level1:
        kids = [k for k in (uc.get("includes") or []) if isinstance(k, dict)]
        blocks.append((uc, kids, max(1, len(kids))))

    total_rows = sum(b[2] for b in blocks)
    two_col = len(blocks) >= 4 and total_rows > 9

    l1_nodes: list[dict[str, Any]] = []
    l2_nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []

    def put(uc: dict, kids: list[dict], l1_cx: float, l2_cx: float, top: float) -> float:
        n = max(1, len(kids))
        block_h = (n - 1) * _ROW_GAP_L2
        l1_nodes.append(
            {
                "id": uc["id"],
                "label": uc["label"],
                "cx": l1_cx,
                "cy": top + block_h / 2,
                "w": _UC_W,
                "h": _UC_H,
                "kind": "l1",
            }
        )
        for j, kid in enumerate(kids):
            l2_nodes.append(
                {
                    "id": kid["id"],
                    "label": kid["label"],
                    "cx": l2_cx,
                    "cy": top + j * _ROW_GAP_L2,
                    "w": _UC_L2_W,
                    "h": _UC_L2_H,
                    "kind": "l2",
                    "relation": kid.get("relation") or "include",
                    "parent": uc["id"],
                }
            )
            rel = kid.get("relation") or "include"
            if rel == "extend":
                edges.append(
                    {
                        "kind": "extend",
                        "from": kid["id"],
                        "to": uc["id"],
                        "label": "<<extend>>",
                    }
                )
            else:
                edges.append(
                    {
                        "kind": "include",
                        "from": uc["id"],
                        "to": kid["id"],
                        "label": "<<include>>",
                    }
                )
        return top + block_h + _ROW_GAP

    if two_col:
        gap_l1l2 = _UC_W / 2 + _COL_L1L2_GAP + _UC_L2_W / 2  # 圆心距：边到边留 _COL_L1L2_GAP 放 «include»
        x_l2_l = _PAD_X + _UC_L2_W / 2
        x_l1_l = x_l2_l + gap_l1l2
        x_l1_r = x_l1_l + _UC_W + _COL_CENTER_GAP
        x_l2_r = x_l1_r + gap_l1l2
        y_left = _PAD_Y + _UC_H / 2
        y_right = y_left
        for uc, kids, rows in blocks:
            if y_left <= y_right:
                y_left = put(uc, kids, x_l1_l, x_l2_l, y_left)
            else:
                y_right = put(uc, kids, x_l1_r, x_l2_r, y_right)
        bottom = max(y_left - _ROW_GAP + _UC_H, y_right - _ROW_GAP + _UC_H)
        actor_cx = (x_l1_l + x_l1_r) / 2.0
        actor_cy = bottom + 86.0
        width = x_l2_r + _UC_L2_W / 2 + _PAD_X + 20
        height = actor_cy + 74.0
    else:
        y = _PAD_Y + _UC_H / 2
        for uc, kids, _rows in blocks:
            y = put(uc, kids, _L1_CX, _L2_CX, y)
        actor_cx = _ACTOR_X
        ys = [float(n["cy"]) for n in l1_nodes]
        actor_cy = sum(ys) / len(ys) if ys else 100.0
        if ys:
            span = max(ys) - min(ys) if len(ys) > 1 else 0.0
            actor_cy = sum(ys) / len(ys) + span * 0.18
        width = _L2_CX + _UC_L2_W / 2 + _PAD_X + 40
        height = max(y + _PAD_Y, actor_cy + 80, 320)

    assoc = [{"kind": "assoc", "from": "actor", "to": n["id"]} for n in l1_nodes]

    return {
        "width": width,
        "height": height,
        "uc_w": _UC_W,
        "uc_h": _UC_H,
        "two_col": two_col,
        "actor": {
            "id": "actor",
            "label": (model.get("actor") or {}).get("label") or "用户",
            "cx": actor_cx,
            "cy": actor_cy,
        },
        "l1": l1_nodes,
        "l2": l2_nodes,
        "edges": edges,
        "assoc": assoc,
    }


def _label_units(label: str) -> float:
    """按显示宽度折算：汉字/全角记 1，ASCII 记 0.55。"""
    total = 0.0
    for ch in label:
        total += 0.55 if ord(ch) < 0x2E80 else 1.0
    return max(1.0, total)


def _ellipse_svg(cx: float, cy: float, w: float, h: float, label: str) -> str:
    rx, ry = w / 2, h / 2
    fs = 12.0
    avail = w * 0.82
    need = _label_units(label) * fs
    if need > avail:
        fs = max(8.5, fs * avail / need)
    return (
        f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
        f'fill="#fff" stroke="#000" stroke-width="1.2"/>'
        f'<text x="{cx:.1f}" y="{cy:.1f}" text-anchor="middle" dominant-baseline="middle" '
        f'font-size="{fs:.1f}" font-family="{FONT_CN}">{_esc(label)}</text>'
    )


def _actor_svg(cx: float, cy: float, label: str) -> str:
    # 简易火柴人
    head_r = 10
    return (
        f'<circle cx="{cx:.1f}" cy="{cy-28:.1f}" r="{head_r}" fill="none" stroke="#000" stroke-width="1.2"/>'
        f'<line x1="{cx:.1f}" y1="{cy-18:.1f}" x2="{cx:.1f}" y2="{cy+4:.1f}" stroke="#000" stroke-width="1.2"/>'
        f'<line x1="{cx-16:.1f}" y1="{cy-8:.1f}" x2="{cx+16:.1f}" y2="{cy-8:.1f}" stroke="#000" stroke-width="1.2"/>'
        f'<line x1="{cx:.1f}" y1="{cy+4:.1f}" x2="{cx-14:.1f}" y2="{cy+28:.1f}" stroke="#000" stroke-width="1.2"/>'
        f'<line x1="{cx:.1f}" y1="{cy+4:.1f}" x2="{cx+14:.1f}" y2="{cy+28:.1f}" stroke="#000" stroke-width="1.2"/>'
        f'<text x="{cx:.1f}" y="{cy+46:.1f}" text-anchor="middle" font-size="12" '
        f'font-family="{FONT_CN}">{_esc(label)}</text>'
    )


def _edge_points(layout: dict[str, Any], fid: str, tid: str) -> tuple[float, float, float, float]:
    """按圆心左右关系取椭圆/Actor 近侧端点，保证 extend（右→左）箭头不绕远。"""
    nodes = {n["id"]: n for n in layout["l1"] + layout["l2"]}
    if fid == "actor":
        a = layout["actor"]
        ax, ay, aw = float(a["cx"]), float(a["cy"]), 40.0
    else:
        a = nodes[fid]
        ax, ay, aw = float(a["cx"]), float(a["cy"]), float(a["w"])
    b = nodes[tid]
    bx, by, bw = float(b["cx"]), float(b["cy"]), float(b["w"])
    if ax <= bx:
        x1, x2 = ax + aw / 2, bx - bw / 2
    else:
        x1, x2 = ax - aw / 2, bx + bw / 2
    return x1, ay, x2, by


def render_usecase_svg(model: dict[str, Any]) -> str:
    lay = layout_usecase(model)
    parts: list[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{lay["width"]:.0f}" height="{lay["height"]:.0f}" '
        f'viewBox="0 0 {lay["width"]:.1f} {lay["height"]:.1f}">',
        "<defs>"
        '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
        '<path d="M 0 0 L 10 5 L 0 10 z" fill="#000"/></marker>'
        "</defs>",
        '<rect width="100%" height="100%" fill="#fff"/>',
    ]
    parts.append(_actor_svg(lay["actor"]["cx"], lay["actor"]["cy"], lay["actor"]["label"]))

    for e in lay["assoc"]:
        x1, y1, x2, y2 = _edge_points(lay, e["from"], e["to"])
        parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="#000" stroke-width="1" marker-end="url(#arrow)"/>'
        )

    for e in lay["edges"]:
        x1, y1, x2, y2 = _edge_points(lay, e["from"], e["to"])
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 - 7
        parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="#000" stroke-width="1" stroke-dasharray="6 4" marker-end="url(#arrow)"/>'
        )
        parts.append(
            f'<text x="{mx:.1f}" y="{my:.1f}" text-anchor="middle" font-size="10.5" '
            f'font-family="{FONT_CN}">{_esc(e["label"])}</text>'
        )

    for n in lay["l1"] + lay["l2"]:
        parts.append(_ellipse_svg(n["cx"], n["cy"], n["w"], n["h"], n["label"]))

    parts.append("</svg>")
    return "".join(parts)


def export_staruml_mdj(model: dict[str, Any]) -> str:
    """生成 StarUML 可打开的 .mdj（UMLUseCaseDiagram + Include/Extend）。"""
    lay = layout_usecase(model)
    actor_lab = lay["actor"]["label"]
    title = str(model.get("title") or "用例图")

    def oid() -> str:
        return _new_id("AAAAA")

    project_id = oid()
    model_id = oid()
    diagram_id = oid()
    actor_id = oid()

    owned: list[dict[str, Any]] = []
    views: list[dict[str, Any]] = []

    # Actor
    owned.append({"_type": "UMLActor", "_id": actor_id, "_parent": {"$ref": model_id}, "name": actor_lab})
    views.append(
        {
            "_type": "UMLActorView",
            "_id": oid(),
            "_parent": {"$ref": diagram_id},
            "model": {"$ref": actor_id},
            "left": int(lay["actor"]["cx"] - 30),
            "top": int(lay["actor"]["cy"] - 40),
            "width": 60,
            "height": 70,
        }
    )

    uc_ids: dict[str, str] = {}
    for n in lay["l1"] + lay["l2"]:
        uid = oid()
        uc_ids[n["id"]] = uid
        owned.append(
            {
                "_type": "UMLUseCase",
                "_id": uid,
                "_parent": {"$ref": model_id},
                "name": n["label"],
            }
        )
        views.append(
            {
                "_type": "UMLUseCaseView",
                "_id": oid(),
                "_parent": {"$ref": diagram_id},
                "model": {"$ref": uid},
                "left": int(n["cx"] - n["w"] / 2),
                "top": int(n["cy"] - n["h"] / 2),
                "width": int(n["w"]),
                "height": int(n["h"]),
            }
        )

    # associations actor-l1
    for n in lay["l1"]:
        assoc_id = oid()
        end1 = oid()
        end2 = oid()
        owned.append(
            {
                "_type": "UMLAssociation",
                "_id": assoc_id,
                "_parent": {"$ref": model_id},
                "end1": {
                    "_type": "UMLAssociationEnd",
                    "_id": end1,
                    "_parent": {"$ref": assoc_id},
                    "reference": {"$ref": actor_id},
                },
                "end2": {
                    "_type": "UMLAssociationEnd",
                    "_id": end2,
                    "_parent": {"$ref": assoc_id},
                    "reference": {"$ref": uc_ids[n["id"]]},
                },
            }
        )
        views.append(
            {
                "_type": "UMLAssociationView",
                "_id": oid(),
                "_parent": {"$ref": diagram_id},
                "model": {"$ref": assoc_id},
                "tail": {"$ref": actor_id},
                "head": {"$ref": uc_ids[n["id"]]},
            }
        )

    for e in lay["edges"]:
        rel_id = oid()
        src = uc_ids[e["from"]]
        dst = uc_ids[e["to"]]
        if e["kind"] == "extend":
            owned.append(
                {
                    "_type": "UMLExtend",
                    "_id": rel_id,
                    "_parent": {"$ref": model_id},
                    "source": {"$ref": src},
                    "target": {"$ref": dst},
                }
            )
            vtype = "UMLExtendView"
        else:
            owned.append(
                {
                    "_type": "UMLInclude",
                    "_id": rel_id,
                    "_parent": {"$ref": model_id},
                    "source": {"$ref": src},
                    "target": {"$ref": dst},
                }
            )
            vtype = "UMLIncludeView"
        views.append(
            {
                "_type": vtype,
                "_id": oid(),
                "_parent": {"$ref": diagram_id},
                "model": {"$ref": rel_id},
                "tail": {"$ref": src},
                "head": {"$ref": dst},
            }
        )

    uml_model = {
        "_type": "UMLModel",
        "_id": model_id,
        "_parent": {"$ref": project_id},
        "name": "UseCaseModel",
        "ownedElements": owned
        + [
            {
                "_type": "UMLUseCaseDiagram",
                "_id": diagram_id,
                "_parent": {"$ref": model_id},
                "name": f"{actor_lab}用例图",
                "ownedViews": views,
            }
        ],
    }
    doc = {
        "_type": "Project",
        "_id": project_id,
        "name": title,
        "ownedElements": [uml_model],
    }
    return json.dumps(doc, ensure_ascii=False, indent=2)


# ----- 不变量（客户硬约束，按 usecase_style 卡死）-----

def assert_usecase_invariants(
    model: dict[str, Any] | None,
    *,
    schema: dict[str, Any] | None = None,
    actor: str | None = None,
    style: dict[str, Any] | None = None,
) -> None:
    """强制校验客户画法；不满足直接抛错，禁止出残图。"""
    st = style or resolve_usecase_style()
    mn, mx, _pref = l1_count_bounds(st)
    if not isinstance(model, dict):
        raise ValueError("usecase: 模型为空")
    side = actor or str((model.get("actor") or {}).get("id") or "")
    level1 = model.get("level1")
    if not isinstance(level1, list) or not level1:
        raise ValueError("usecase: 缺少一级用例")
    n_l1 = len(level1)
    # 功能结构图有多少模块，用例图就画多少。上限只约束菜单回落，避免材料清单一长就整图失败。
    over = n_l1 > mx and model.get("l1_source") != "function_figure"
    if n_l1 < mn or over:
        raise ValueError(f"usecase: 一级用例个数须在 {mn}–{mx}，实际 {n_l1}")

    # 约束3+4：段落描述 + 序号与图中一级用例一一对应（几个一级就几个序号）
    desc = str(model.get("description") or "")
    if not desc.strip():
        raise ValueError("usecase: 缺少文字描述")
    if st.get("description_form") == "paragraph" and "\n" in desc.strip():
        raise ValueError("usecase: 描述须为段落形式（不得换行拆条）")
    if st.get("description_numbers_match_l1"):
        # 与图上一级个数严格对上：不多不少、各恰好一次
        for i in range(1, n_l1 + 1):
            if desc.count(f"（{i}）") != 1:
                raise ValueError(
                    f"usecase: 描述序号（{i}）须恰好出现一次，并与一级用例个数 {n_l1} 一一对应"
                )
        if f"（{n_l1 + 1}）" in desc:
            raise ValueError(
                f"usecase: 描述序号超出图中一级用例个数（图有 {n_l1} 个一级，不得出现（{n_l1 + 1}））"
            )
        if "完成相关操作" in desc:
            raise ValueError("usecase: 描述禁止空壳「完成相关操作」")
        for uc in level1:
            if not isinstance(uc, dict):
                continue
            ulab = str(uc.get("label") or "")
            if ulab and f"「{ulab}」" not in desc:
                raise ValueError(f"usecase: 描述未引用一级用例「{ulab}」")
            for kid in uc.get("includes") or []:
                if not isinstance(kid, dict):
                    continue
                klab = str(kid.get("label") or "")
                if klab and f"「{klab}」" not in desc:
                    raise ValueError(f"usecase: 描述未引用二级用例「{klab}」")

    allowed_keys: set[str] = set()
    if isinstance(schema, dict):
        aid = _normalize_actor_id(side)
        if aid in ("user", "admin"):
            menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
            for raw in menus.get(aid) or []:
                if isinstance(raw, dict):
                    k = str(raw.get("key") or "").strip()
                    if k:
                        allowed_keys.add(k)
            if aid == "admin":
                allowed_keys.add("dashboard")
        elif aid == "subadmin" or aid.startswith("staff:"):
            try:
                _, _, items = _resolve_actor_items(schema, aid)
            except ValueError:
                items = []
            for it in items:
                k = str(it.get("key") or "").strip()
                if k:
                    allowed_keys.add(k)
            allowed_keys.add("dashboard")
            post = _find_staff_post(schema, aid) if aid.startswith("staff:") else None
            if post:
                for pk in post.get("packs") or []:
                    if isinstance(pk, str) and pk in PACK_WORK_PAGES:
                        allowed_keys |= set(PACK_WORK_PAGES[pk])
            pages = schema.get("staffPackPages") if isinstance(schema.get("staffPackPages"), dict) else {}
            for _pack, plist in pages.items():
                if isinstance(plist, list):
                    allowed_keys |= {str(x) for x in plist if x}

    seen_l1_labels: set[str] = set()
    for uc in level1:
        if not isinstance(uc, dict):
            raise ValueError("usecase: 一级用例结构错误")
        lab = str(uc.get("label") or "")
        if looks_latin(lab):
            raise ValueError(f"usecase: 一级用例拉丁文标签 {lab}")
        if any(t in lab for t in ("综合功能", "综合业务")):
            raise ValueError(f"usecase: 一级禁止空壳名 {lab}（合并须保留主业务名）")
        if lab and lab in seen_l1_labels:
            raise ValueError(f"usecase: 一级用例重名 {lab}（须合并 include）")
        if lab:
            seen_l1_labels.add(lab)
        # 用户角色禁止「查看/管理用户」一级（开题裸「用户模块」应收成个人资料）
        aid_chk = _normalize_actor_id(side)
        if aid_chk == "user" and lab in ("查看用户", "浏览用户", "管理用户"):
            raise ValueError(f"usecase: 用户侧禁止一级名 {lab}（应为个人资料语义）")
        kids = uc.get("includes") or []
        if not isinstance(kids, list) or not kids:
            raise ValueError(f"usecase: {lab} 缺少二级用例")
        has_include = False
        for k in uc.get("menu_keys") or []:
            if allowed_keys and k and k not in allowed_keys:
                raise ValueError(f"usecase: 发明菜单 key {k}")
        for kid in kids:
            if not isinstance(kid, dict):
                raise ValueError("usecase: 二级用例结构错误")
            klab = str(kid.get("label") or "")
            if looks_latin(klab):
                raise ValueError(f"usecase: 二级用例拉丁文标签 {klab}")
            # 约束5：二级动词开头
            if st.get("l2_verb_required") and not _VERB_PREFIX_RE.match(klab):
                raise ValueError(f"usecase: 二级用例须动词开头: {klab}")
            if re.match(r"^管理.+管理$", klab) or re.match(r"^查看.+查看$", klab):
                raise ValueError(f"usecase: 标签叠字 {klab}")
            if "等" in klab:
                raise ValueError(f"usecase: 二级禁止残留开题语气词 {klab}")
            if any(t in klab for t in ("增删改查", "最高权限", "拥有最高权限")):
                raise ValueError(f"usecase: 二级禁止权限腔/CRUD 堆砌 {klab}")
            if re.match(r"^管理(新增|添加|编辑|修改|删除|审核|查看|回复|办理)", klab):
                raise ValueError(f"usecase: 二级禁止叠动词 {klab}")
            if re.search(r"编辑.+编辑", klab) or re.search(r"查看.+编辑列表", klab):
                raise ValueError(f"usecase: 二级名词干未清洗 {klab}")
            if klab in ("查看管理列表", "编辑管理信息"):
                raise ValueError(f"usecase: 二级名词干退化 {klab}")
            if _label_has_hollow_fluff(klab):
                raise ValueError(f"usecase: 禁止开题虚词/营销腔圈名 {klab}")
            # 一级与功能结构图同名。功能图上的「可视化选座购票」不能在用例图被洗掉，否则两张对不上。
            if model.get("l1_source") != "function_figure" and _label_has_hollow_fluff(lab):
                raise ValueError(f"usecase: 禁止开题虚词/营销腔圈名 {lab}")
            if klab == lab:
                raise ValueError(f"usecase: 二级不得与一级同名 {klab}")
            if klab.startswith("确认") and any(
                isinstance(x, dict)
                and str(x.get("label") or "").startswith("查看")
                and _noun_stem(str(x.get("label") or "")) == _noun_stem(klab)
                for x in kids
            ):
                raise ValueError(f"usecase: 禁止凑数二级 {klab}")
            rel = kid.get("relation")
            if rel not in ("include", "extend"):
                raise ValueError(f"usecase: 非法 relation {rel}")
            if rel == "include":
                has_include = True
            if rel == "extend" and not st.get("allow_extend"):
                raise ValueError("usecase: 当前客户样式不允许 <<extend>>")
            aid = _normalize_actor_id(side)
            if aid != "user" and klab == "进行支付":
                raise ValueError("usecase: 非用户角色不得挂进行支付")
            for mk in kid.get("menu_keys") or []:
                if allowed_keys and mk and mk not in allowed_keys:
                    raise ValueError(f"usecase: 发明菜单 key {mk}")
        # 约束2：每个一级至少一条 include
        if st.get("require_include_dashed") and not has_include:
            raise ValueError(f"usecase: {lab} 至少须有一条 <<include>>")
        if re.match(r"^管理.+管理$", lab):
            raise ValueError(f"usecase: 一级标签叠字 {lab}")

    # 约束1：同尺寸 + 两列竖线对齐
    lay = layout_usecase(model)
    ew, eh = float(st.get("ellipse_w") or _UC_W), float(st.get("ellipse_h") or _UC_H)
    if st.get("same_size_ellipses"):
        if abs(lay["uc_w"] - ew) > 0.1 or abs(lay["uc_h"] - eh) > 0.1:
            raise ValueError("usecase: 椭圆尺寸与客户样式不一致")
        # 同层同尺寸：一级按样式，二级按样例小一号（tier 内必须完全一致）
        for n in lay["l1"]:
            if abs(float(n["w"]) - ew) > 0.1 or abs(float(n["h"]) - eh) > 0.1:
                raise ValueError("usecase: 一级用例椭圆尺寸不一致")
        for n in lay["l2"]:
            if abs(float(n["w"]) - _UC_L2_W) > 0.1 or abs(float(n["h"]) - _UC_L2_H) > 0.1:
                raise ValueError("usecase: 二级用例椭圆尺寸不一致")
    # 双列（样例画法）时允许左右各一条竖线；单列仍须严格对齐
    cols_allowed = 2 if lay.get("two_col") else 1
    if st.get("l1_column_align"):
        l1xs = {round(n["cx"], 1) for n in lay["l1"]}
        if len(l1xs) > cols_allowed:
            raise ValueError(f"usecase: 一级圆心未对齐竖线 {l1xs}")
    if st.get("l2_column_align") and lay["l2"]:
        l2xs = {round(n["cx"], 1) for n in lay["l2"]}
        if len(l2xs) > cols_allowed:
            raise ValueError(f"usecase: 二级圆心未对齐竖线 {l2xs}")
    for e in lay["edges"]:
        if e["kind"] == "include":
            if not any(n["id"] == e["from"] for n in lay["l1"]):
                raise ValueError("usecase: include 箭头方向错误（须一级→二级）")
            if e["label"] != "<<include>>":
                raise ValueError("usecase: include 标注错误")
        elif e["kind"] == "extend":
            if not any(n["id"] == e["from"] for n in lay["l2"]):
                raise ValueError("usecase: extend 箭头方向错误（须扩展→一级）")
            if e["label"] != "<<extend>>":
                raise ValueError("usecase: extend 标注错误")


def load_usecase_model(
    workspace: Path,
    *,
    actor: str = "user",
    proposal_text: str = "",
) -> dict[str, Any] | None:
    schema = _read_json(workspace / "domain.schema.json")
    if not schema:
        return None
    spec = _read_json(workspace / "spec.json")
    title_fb = str(spec.get("title") or "管理系统")
    st = resolve_usecase_style(spec=spec if isinstance(spec, dict) else None)
    model = usecase_model(
        schema,
        actor=actor,
        proposal_text=proposal_text,
        title_fallback=title_fb,
        style=st,
        spec=spec if isinstance(spec, dict) else None,
        workspace=workspace,
    )
    try:
        from app.bake.overrides import (
            apply_usecase_diagram_overrides,
            load_overrides_mirror,
        )

        mirror = load_overrides_mirror(workspace)
        block = (mirror or {}).get("usecase") if isinstance(mirror, dict) else None
        if isinstance(block, dict) and (block.get("labels") or block.get("hide")):
            model = apply_usecase_diagram_overrides(
                model,
                labels=block.get("labels") if isinstance(block.get("labels"), dict) else {},
                hide=block.get("hide") if isinstance(block.get("hide"), list) else [],
            )
    except Exception:  # noqa: BLE001
        pass
    return model


def assert_workspace_usecases(workspace: Path, *, proposal_text: str = "") -> None:
    """bake/校验：每个有门户的角色都必须能出合法用例图。"""
    schema = _read_json(workspace / "domain.schema.json")
    if not schema:
        raise ValueError("usecase: 缺少 domain.schema.json")
    actors = list_usecase_actors(schema)
    if not actors:
        raise ValueError("usecase: 无角色门户")
    for a in actors:
        model = load_usecase_model(workspace, actor=a["id"], proposal_text=proposal_text)
        if not model:
            raise ValueError(f"usecase: {a['id']} 生成失败")
        svg = render_usecase_svg(model)
        has_inc = "<<include>>" in svg or "&lt;&lt;include&gt;&gt;" in svg
        has_ext = "<<extend>>" in svg or "&lt;&lt;extend&gt;&gt;" in svg
        if not has_inc and not has_ext:
            raise ValueError("usecase: SVG 缺少关系标注")
        mdj = export_staruml_mdj(model)
        json.loads(mdj)
