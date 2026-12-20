"""论文图 → Draw.io（.drawio / mxGraph），只读 pack_* 叠补丁后的 model。

几何优先跟厂内预览/手调：E-R 读 model.svg 框心；类图读 model.layout。
无手调坐标时回退栅格。结构 id 与 model 对齐，供同源测试。
实体属性分图与预览同构：陈氏矩形实体 + 椭圆属性 + 无箭头连线（禁止糊成单框换行列表）。
"""

from __future__ import annotations

import math
from typing import Any

from app.bake.schema.diagram_export import (
    build_mxfile,
    build_mxfile_pages,
    er_own_column_names,
    mx_edge,
    mx_vertex,
    stable_cell_id,
)

_ENT_STYLE = (
    "rounded=0;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;"
    "fontColor=#000000;align=center;verticalAlign=middle;fontStyle=1;fontSize=13;"
)
_DIAMOND_STYLE = (
    "rhombus;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;"
    "fontColor=#000000;"
)
_CLASS_STYLE = (
    "swimlane;fontStyle=1;align=center;verticalAlign=top;childLayout=stackLayout;"
    "horizontal=1;startSize=26;horizontalStack=0;resizeParent=1;resizeParentMax=0;"
    "resizeLast=0;collapsible=0;marginBottom=0;fillColor=#ffffff;strokeColor=#000000;"
)
_ATTR_STYLE = (
    "text;strokeColor=none;fillColor=none;align=left;verticalAlign=middle;"
    "spacingLeft=4;spacingRight=4;overflow=hidden;rotatable=0;points=[[0,0.5],[1,0.5]];"
    "portConstraint=eastwest;fontSize=11;"
)
_ATTR_ELLIPSE_STYLE = (
    "ellipse;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;"
    "fontColor=#000000;align=center;verticalAlign=middle;fontSize=11;"
)
_ATTR_EDGE = (
    "endArrow=none;startArrow=none;html=1;rounded=0;strokeColor=#000000;"
)
_MODULE_STYLE = _ENT_STYLE
_ACTOR_STYLE = (
    "shape=umlActor;verticalLabelPosition=bottom;verticalAlign=top;html=1;"
    "outlineConnect=0;fillColor=#ffffff;strokeColor=#000000;"
)
_UC_STYLE = (
    "ellipse;whiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=#000000;"
    "fontColor=#000000;"
)
_EDGE = "endArrow=block;html=1;rounded=0;strokeColor=#000000;fontSize=10;"
_EDGE_CARD = (
    "endArrow=none;html=1;rounded=0;strokeColor=#000000;fontSize=10;"
    "startArrow=none;"
)


def er_model_to_drawio(
    model: dict[str, Any] | None,
    *,
    mode: str = "total",
    entity: str | None = None,
) -> str:
    """E-R 总图或实体属性分图。"""
    model = model if isinstance(model, dict) else {}
    mode_n = (mode or "total").strip().lower()
    if mode_n == "part":
        return _er_part_drawio(model, entity=entity)
    return _er_total_drawio(model)


def _pick_svg_rel(
    pool: list[dict[str, Any]],
    *,
    left: str,
    right: str,
    label: str,
) -> dict[str, Any] | None:
    """按左右实体 + 联系名从 SVG 菱形池取一条（同对多联按标签优先）。"""
    cands = [
        r
        for r in pool
        if str(r.get("left") or "") == left and str(r.get("right") or "") == right
    ]
    if not cands:
        cands = [
            r
            for r in pool
            if str(r.get("left") or "") == right and str(r.get("right") or "") == left
        ]
    if not cands:
        return None
    lab = (label or "").strip()
    if lab:
        for r in cands:
            if str(r.get("label") or "").strip() == lab:
                pool.remove(r)
                return r
    hit = cands[0]
    pool.remove(hit)
    return hit


def _er_total_drawio(model: dict[str, Any]) -> str:
    from app.bake.schema.er_view import layout_boxes_from_er_svg

    tables = [
        t
        for t in (model.get("tables") or [])
        if isinstance(t, dict)
        and t.get("name")
        and not t.get("assoc_link")
        and not t.get("role_of")
    ]
    # full 才把角色拆分实体拼回总图；sample（论文概念）已收回单一用户
    if str(model.get("er_display") or "sample").strip().lower() == "full":
        role_tables = [
            t
            for t in (model.get("tables") or [])
            if isinstance(t, dict) and t.get("name") and t.get("role_of")
        ]
        tables = tables + role_tables
    rels = [r for r in (model.get("relations") or []) if isinstance(r, dict)]
    geo = layout_boxes_from_er_svg(model.get("svg") if isinstance(model.get("svg"), str) else None)
    ent_geo = geo.get("entities") if isinstance(geo.get("entities"), dict) else {}
    rel_pool = list(geo.get("rels") or []) if isinstance(geo.get("rels"), list) else []
    use_geo = bool(ent_geo)

    cells: list[str] = []
    id_by_name: dict[str, str] = {}
    cols = max(1, int(len(tables) ** 0.5 + 0.99))
    max_r = 0.0
    max_b = 0.0
    for i, t in enumerate(tables):
        name = str(t.get("name") or "")
        lab = str(t.get("label") or name)
        cid = stable_cell_id("er", name)
        id_by_name[name] = cid
        box = ent_geo.get(name) if use_geo else None
        if isinstance(box, dict) and "cx" in box and "cy" in box:
            hw = float(box.get("hw") or 40)
            hh = float(box.get("hh") or 22)
            w = max(80.0, hw * 2)
            h = max(36.0, hh * 2)
            x = float(box["cx"]) - w / 2
            y = float(box["cy"]) - h / 2
        else:
            x = (i % cols) * 200 + 40
            y = (i // cols) * 120 + 40
            w, h = 140.0, 48.0
        cells.append(mx_vertex(cid, lab, x=x, y=y, w=w, h=h, style=_ENT_STYLE))
        max_r = max(max_r, x + w)
        max_b = max(max_b, y + h)

    for j, r in enumerate(rels):
        left = str(r.get("left") or "")
        right = str(r.get("right") or "")
        if left not in id_by_name or right not in id_by_name:
            continue
        rid = stable_cell_id("err", str(r.get("name") or f"r{j}"))
        lab = str(r.get("label") or r.get("via") or "关联")
        hit = _pick_svg_rel(rel_pool, left=left, right=right, label=lab) if use_geo else None
        if isinstance(hit, dict) and "cx" in hit and "cy" in hit:
            dw = max(72.0, float(hit.get("hw") or 36) * 2)
            dh = max(40.0, float(hit.get("hh") or 22) * 2)
            dx = float(hit["cx"]) - dw / 2
            dy = float(hit["cy"]) - dh / 2
        else:
            dx = 80 + (j % cols) * 200
            dy = 80 + (j // cols) * 120 + 60
            dw, dh = 100.0, 56.0
        cells.append(
            mx_vertex(rid, lab, x=dx, y=dy, w=dw, h=dh, style=_DIAMOND_STYLE)
        )
        max_r = max(max_r, dx + dw)
        max_b = max(max_b, dy + dh)
        cl = str(r.get("card_left") or "1")
        cr = str(r.get("card_right") or "n")
        cells.append(
            mx_edge(
                f"{rid}_l",
                source=id_by_name[left],
                target=rid,
                value=cl,
                style=_EDGE_CARD,
            )
        )
        cells.append(
            mx_edge(
                f"{rid}_r",
                source=rid,
                target=id_by_name[right],
                value=cr,
                style=_EDGE_CARD,
            )
        )

    title = str(model.get("title") or "E-R图")
    rows = max(1, (len(tables) + cols - 1) // cols)
    page_w = int(max(1200, max_r + 80 if use_geo else cols * 220))
    page_h = int(max(900, max_b + 80 if use_geo else rows * 160 + 200))
    return build_mxfile(
        cells,
        diagram_name=title,
        page_w=page_w,
        page_h=page_h,
    )


def _er_part_attr_cols(table: dict[str, Any]) -> list[dict[str, Any]]:
    """自身属性列（与预览 / er_own_column_names 同源，保留 pk 等标记）。"""
    own = table.get("own_columns")
    if isinstance(own, list) and own:
        return [
            c
            for c in own
            if isinstance(c, dict) and str(c.get("name") or "").strip()
        ]
    out: list[dict[str, Any]] = []
    for c in table.get("columns") or []:
        if not isinstance(c, dict) or c.get("fk"):
            continue
        if str(c.get("name") or "").strip():
            out.append(c)
    return out


def _er_text_w(s: str, px: float = 12.0) -> float:
    w = 0.0
    for ch in str(s or ""):
        w += px if ord(ch) > 127 else px * 0.55
    return w


def _er_part_page(model: dict[str, Any], *, entity: str | None) -> dict[str, Any]:
    """单张实体属性图页（陈氏：矩形实体 + 椭圆属性 + 连线；供单文件或多页 bundle）。"""
    ent = (entity or str(model.get("er_entity") or "")).strip()
    table = None
    for t in model.get("tables") or []:
        if isinstance(t, dict) and str(t.get("name") or "") == ent:
            table = t
            break
    if not table:
        return {
            "id": stable_cell_id("page", ent or "empty"),
            "name": ent or "实体属性",
            "cells": [],
            "page_w": 600,
            "page_h": 400,
        }

    from app.bake.schema.er_svg import attr_row_center
    from app.bake.schema.er_view import layout_boxes_from_er_svg

    title = str(table.get("label") or ent)
    attrs = _er_part_attr_cols(table)
    m = len(attrs)
    geo = layout_boxes_from_er_svg(model.get("svg") if isinstance(model.get("svg"), str) else None)
    ent_geo = (geo.get("entities") or {}).get(ent) if isinstance(geo.get("entities"), dict) else None
    attr_geo = geo.get("attrs") if isinstance(geo.get("attrs"), dict) else {}
    use_geo = isinstance(ent_geo, dict) and "cx" in ent_geo and "cy" in ent_geo

    ent_w = max(100.0, _er_text_w(title, 13) + 28)
    ent_h = 44.0
    max_rx = 28.0
    for c in attrs:
        lab = str(c.get("label") or c.get("name") or "")
        max_rx = max(max_rx, max(28.0, _er_text_w(lab, 11) / 2 + 12))
    # 实体在上，属性椭圆排在底边之下
    pitch = max_rx * 2 + 18.0
    row_w = max(0, m - 1) * pitch + max_rx * 2
    page_w = int(max(640, row_w + 120))
    page_h = int(max(420, 36 + ent_h + max_rx * 2 + 90))
    cx = page_w / 2.0
    cy = 24.0 + ent_h / 2.0
    if use_geo:
        hw = float(ent_geo.get("hw") or ent_w / 2)
        hh = float(ent_geo.get("hh") or ent_h / 2)
        ent_w = max(ent_w, hw * 2)
        ent_h = max(ent_h, hh * 2)
        cx = float(ent_geo["cx"])
        cy = float(ent_geo["cy"])

    cells: list[str] = []
    box_id = stable_cell_id("erp", ent)
    cells.append(
        mx_vertex(
            box_id,
            title,
            x=cx - ent_w / 2,
            y=cy - ent_h / 2,
            w=ent_w,
            h=ent_h,
            style=_ENT_STYLE,
        )
    )
    max_r = cx + ent_w / 2
    max_b = cy + ent_h / 2
    for ai, col in enumerate(attrs):
        cname = str(col.get("name") or "").strip()
        if not cname:
            continue
        lab = str(col.get("label") or cname).strip() or cname
        gbox = attr_geo.get(f"{ent}.{cname}") if use_geo else None
        if isinstance(gbox, dict) and "cx" in gbox and "cy" in gbox:
            ax, ay = float(gbox["cx"]), float(gbox["cy"])
            rx = float(gbox.get("rx") or max_rx)
            aw = max(56.0, rx * 2, _er_text_w(lab, 11) + 24)
            ah = max(36.0, float(gbox.get("ry") or 14) * 2)
        else:
            ax, ay = attr_row_center(
                ai, m, cx, cy, max_rx, below=ent_h / 2.0, pitch=pitch
            )
            aw = max(56.0, _er_text_w(lab, 11) + 24)
            ah = 36.0
        attr_id = stable_cell_id("era", f"{ent}.{cname}")
        style = _ATTR_ELLIPSE_STYLE
        if col.get("pk"):
            style = f"{style}fontStyle=4;"
        cells.append(
            mx_vertex(
                attr_id,
                lab,
                x=ax - aw / 2,
                y=ay - ah / 2,
                w=aw,
                h=ah,
                style=style,
            )
        )
        max_r = max(max_r, ax + aw / 2)
        max_b = max(max_b, ay + ah / 2)
        cells.append(
            mx_edge(
                stable_cell_id("ere", f"{ent}.{cname}"),
                source=box_id,
                target=attr_id,
                value="",
                style=_ATTR_EDGE,
            )
        )

    if use_geo:
        page_w = int(max(640, max_r + 64))
        page_h = int(max(420, max_b + 64))

    return {
        "id": stable_cell_id("page", ent),
        "name": f"{title}-实体属性",
        "cells": cells,
        "page_w": page_w,
        "page_h": page_h,
    }


def _er_part_drawio(model: dict[str, Any], *, entity: str | None) -> str:
    page = _er_part_page(model, entity=entity)
    return build_mxfile(
        page["cells"],
        diagram_name=page["name"],
        page_w=page["page_w"],
        page_h=page["page_h"],
        diagram_id=page["id"],
    )


def er_parts_bundle_to_drawio(
    models: list[dict[str, Any]] | None,
) -> str:
    """多张实体属性图 → 一个多页 .drawio（diagrams.net 左侧可切页）。"""
    pages: list[dict[str, Any]] = []
    for model in models or []:
        if not isinstance(model, dict):
            continue
        ent = str(model.get("er_entity") or "").strip()
        pages.append(_er_part_page(model, entity=ent or None))
    return build_mxfile_pages(pages)


def class_model_to_drawio(model: dict[str, Any] | None) -> str:
    from app.bake.schema.class_model import class_box_title

    model = model if isinstance(model, dict) else {}
    classes = [c for c in (model.get("classes") or []) if isinstance(c, dict) and c.get("id")]
    assocs = [a for a in (model.get("associations") or []) if isinstance(a, dict)]

    cells: list[str] = []
    id_map: dict[str, str] = {}
    cols = max(1, int(len(classes) ** 0.5 + 0.99))
    layout = model.get("layout") if isinstance(model.get("layout"), dict) else {}
    max_r = 0.0
    max_b = 0.0
    for i, cls in enumerate(classes):
        tid = str(cls.get("id") or "")
        cid = stable_cell_id("cls", tid)
        id_map[tid] = cid
        name = class_box_title(cls) or str(cls.get("name") or cls.get("label") or tid)
        attrs = [
            str(a.get("display") or a.get("name") or "")
            for a in (cls.get("attributes") or [])
            if isinstance(a, dict)
        ][:12]
        methods = [
            str(m.get("display") or m.get("name") or "")
            for m in (cls.get("methods") or [])
            if isinstance(m, dict)
        ][:8]
        lines = [name] + [x for x in attrs if x] + [x for x in methods if x]
        value = "\n".join(lines)
        box = layout.get(tid) if isinstance(layout.get(tid), dict) else None
        if box and "x" in box and "y" in box:
            x = float(box["x"])
            y = float(box["y"])
            w = float(box["w"]) if box.get("w") is not None else 180.0
            h = float(box["h"]) if box.get("h") is not None else max(72, 28 + len(lines) * 16)
        else:
            x = (i % cols) * 220 + 40
            y = (i // cols) * 200 + 40
            w = 180.0
            h = max(72, 28 + len(lines) * 16)
        cells.append(
            mx_vertex(cid, value, x=x, y=y, w=w, h=h, style=_CLASS_STYLE)
        )
        max_r = max(max_r, x + w)
        max_b = max(max_b, y + h)

    for j, a in enumerate(assocs):
        frm = str(a.get("from") or a.get("from_class") or "")
        to = str(a.get("to") or a.get("to_class") or "")
        # associations 里 from/to 是表 id
        src = id_map.get(frm) or id_map.get(str(a.get("from_class") or ""))
        tgt = id_map.get(to) or id_map.get(str(a.get("to_class") or ""))
        if not src or not tgt:
            # from_class 可能是类名不是表 id
            for tid, cid in id_map.items():
                c = next((x for x in classes if str(x.get("id")) == tid), None)
                if c and str(c.get("name") or "") == frm:
                    src = cid
                if c and str(c.get("name") or "") == to:
                    tgt = cid
        if not src or not tgt:
            continue
        kind = str(a.get("kind") or "association")
        style = _EDGE
        if kind == "inheritance":
            style = "endArrow=block;endFill=0;html=1;strokeColor=#000000;"
        elif kind == "implementation":
            style = "endArrow=block;endFill=0;dashed=1;html=1;strokeColor=#000000;"
        elif kind == "composition":
            style = "startArrow=diamondThin;startFill=1;endArrow=none;html=1;strokeColor=#000000;"
        elif kind == "aggregation":
            style = "startArrow=diamondThin;startFill=0;endArrow=none;html=1;strokeColor=#000000;"
        elif kind == "dependency":
            style = "endArrow=open;dashed=1;html=1;strokeColor=#000000;"
        eid = stable_cell_id("clse", f"{frm}_{to}_{j}")
        cells.append(
            mx_edge(
                eid,
                source=src,
                target=tgt,
                value=str(a.get("label") or ""),
                style=style,
            )
        )

    title = str(model.get("figure_title") or model.get("title") or "系统类图")
    rows = max(1, (len(classes) + cols - 1) // cols)
    use_layout = bool(layout)
    page_w = int(max(1200, max_r + 80 if use_layout else cols * 240))
    page_h = int(max(900, max_b + 80 if use_layout else rows * 220))
    return build_mxfile(
        cells,
        diagram_name=title,
        page_w=page_w,
        page_h=page_h,
    )


def _module_tree_page(node: dict[str, Any], layout_tag: str, *, name: str) -> dict[str, Any]:
    """一棵功能结构树 → 一页 draw.io，坐标与 SVG 同一套排布。"""
    from app.bake.schema.modules import (
        _PAD,
        _edges,
        _layout,
        _prepare_module_tree,
        _subtree_width,
    )

    tree = _prepare_module_tree(node, layout_tag)
    positions: dict[str, dict] = {}
    tree_w = _subtree_width(tree, layout=layout_tag)
    _layout(tree, tree_w / 2 + _PAD, _PAD, positions, layout=layout_tag)
    cells: list[str] = []
    id_map: dict[str, str] = {}
    max_r = 0.0
    max_b = 0.0
    for nid, p in positions.items():
        cid = stable_cell_id("mod", nid)
        id_map[nid] = cid
        style = _MODULE_STYLE
        if str(p.get("orient") or "") == "v":
            style = style + "horizontal=0;"
        cells.append(
            mx_vertex(
                cid,
                str(p.get("label") or nid),
                x=float(p["x"]),
                y=float(p["y"]),
                w=float(p["w"]),
                h=float(p["h"]),
                style=style,
            )
        )
        max_r = max(max_r, float(p["x"]) + float(p["w"]))
        max_b = max(max_b, float(p["y"]) + float(p["h"]))
    for a, b in _edges(tree):
        if a not in id_map or b not in id_map:
            continue
        cells.append(
            mx_edge(
                stable_cell_id("mode", f"{a}_{b}"),
                source=id_map[a],
                target=id_map[b],
                style=_EDGE_CARD,
            )
        )
    return {
        "id": stable_cell_id("page", str(node.get("id") or name)),
        "name": name,
        "cells": cells,
        "page_w": int(max(640, max_r + 48)),
        "page_h": int(max(480, max_b + 48)),
    }


def module_model_to_drawio(model: dict[str, Any] | None) -> str:
    from app.bake.schema.modules import iter_nodes

    model = model if isinstance(model, dict) else {}
    if str(model.get("layout") or "") == "identity":
        root = model.get("root") if isinstance(model.get("root"), dict) else {}
        pages = []
        for child in root.get("children") or []:
            if not isinstance(child, dict):
                continue
            lab = str(child.get("label") or "功能结构").strip() or "功能结构"
            pages.append(_module_tree_page(child, "identity_page", name=f"{lab}功能结构图"))
        if pages:
            return build_mxfile_pages(pages)
    nodes = [n for n in iter_nodes(model) if isinstance(n, dict) and n.get("id")]
    # 隐藏节点跳过
    nodes = [n for n in nodes if not n.get("hidden")]

    cells: list[str] = []
    id_map: dict[str, str] = {}
    # 按深度粗排
    by_depth: dict[int, list[dict[str, Any]]] = {}
    for n in nodes:
        d = int(n.get("depth") or 0)
        by_depth.setdefault(d, []).append(n)

    for depth in sorted(by_depth.keys()):
        row = by_depth[depth]
        for i, n in enumerate(row):
            nid = str(n.get("id") or "")
            cid = stable_cell_id("mod", nid)
            id_map[nid] = cid
            lab = str(n.get("label") or nid)
            x = i * 180 + 40
            y = depth * 100 + 40
            cells.append(
                mx_vertex(cid, lab, x=x, y=y, w=150, h=44, style=_MODULE_STYLE)
            )

    # 父子边
    for n in nodes:
        nid = str(n.get("id") or "")
        pid = str(n.get("parent") or "")
        if not pid or pid not in id_map or nid not in id_map:
            # 从 children 反推
            continue
        cells.append(
            mx_edge(
                stable_cell_id("mode", f"{pid}_{nid}"),
                source=id_map[pid],
                target=id_map[nid],
                style=_EDGE_CARD,
            )
        )
    # children 边（若无 parent 字段）
    for n in nodes:
        nid = str(n.get("id") or "")
        if nid not in id_map:
            continue
        for ch in n.get("children") or []:
            if not isinstance(ch, dict):
                continue
            cid = str(ch.get("id") or "")
            if cid not in id_map:
                continue
            cells.append(
                mx_edge(
                    stable_cell_id("mode", f"{nid}_{cid}"),
                    source=id_map[nid],
                    target=id_map[cid],
                    style=_EDGE_CARD,
                )
            )

    title = str(model.get("title") or "功能模块图")
    return build_mxfile(cells, diagram_name=title)


def usecase_model_to_drawio(model: dict[str, Any] | None) -> str:
    model = model if isinstance(model, dict) else {}
    actor = model.get("actor") if isinstance(model.get("actor"), dict) else {}
    actor_id = str(actor.get("id") or "actor")
    actor_lab = str(actor.get("label") or actor_id)
    level1 = [u for u in (model.get("level1") or []) if isinstance(u, dict)]

    cells: list[str] = []
    aid = stable_cell_id("uca", actor_id)
    cells.append(
        mx_vertex(aid, actor_lab, x=40, y=200, w=60, h=100, style=_ACTOR_STYLE)
    )

    for i, uc in enumerate(level1):
        uid = str(uc.get("id") or f"uc{i}")
        ulab = str(uc.get("label") or uid)
        cid = stable_cell_id("ucu", uid)
        x = 220
        y = 40 + i * 110
        cells.append(mx_vertex(cid, ulab, x=x, y=y, w=160, h=70, style=_UC_STYLE))
        cells.append(
            mx_edge(
                stable_cell_id("uce", f"{actor_id}_{uid}"),
                source=aid,
                target=cid,
                style=_EDGE_CARD,
            )
        )
        kids = [k for k in (uc.get("includes") or []) if isinstance(k, dict)]
        for j, kid in enumerate(kids):
            if kid.get("hidden"):
                continue
            kid_id = str(kid.get("id") or f"{uid}_k{j}")
            kid_lab = str(kid.get("label") or kid_id)
            kid_cid = stable_cell_id("ucu", kid_id)
            cells.append(
                mx_vertex(
                    kid_cid,
                    kid_lab,
                    x=440,
                    y=y + j * 50,
                    w=150,
                    h=50,
                    style=_UC_STYLE,
                )
            )
            rel = str(kid.get("relation") or "include")
            # UML：include 一级→二级；extend 扩展用例→基用例（二级→一级）
            if rel == "extend":
                src, tgt, lab = kid_cid, cid, "<<extend>>"
            else:
                src, tgt, lab = cid, kid_cid, "<<include>>"
            cells.append(
                mx_edge(
                    stable_cell_id("uce", f"{uid}_{kid_id}"),
                    source=src,
                    target=tgt,
                    value=lab,
                    style="endArrow=open;dashed=1;html=1;strokeColor=#000000;",
                )
            )

    title = str(model.get("title") or "用例图")
    return build_mxfile(
        cells,
        diagram_name=title,
        page_w=900,
        page_h=max(700, 80 + len(level1) * 120),
    )


def architecture_model_to_drawio(model: dict[str, Any] | None) -> str:
    """逻辑架构图：角色 → 页面 → Vue → SpringBoot → MySQL，可拖。"""
    model = model if isinstance(model, dict) else {}
    roles = [r for r in (model.get("roles") or []) if isinstance(r, dict) and r.get("id")]
    if not roles:
        roles = [{"id": "user", "label": "用户"}]
    cells: list[str] = []
    layer_ids = [
        ("ui", "页面"),
        ("vue", "Vue"),
        ("spring", "SpringBoot"),
        ("mysql", "MySQL"),
    ]
    n = max(1, len(roles))
    role_w = 120.0
    gap = 24.0
    total_w = n * role_w + (n - 1) * gap
    start_x = 80.0
    for i, r in enumerate(roles):
        rid = str(r.get("id") or f"r{i}")
        cid = stable_cell_id("arch", rid)
        x = start_x + i * (role_w + gap)
        cells.append(
            mx_vertex(
                cid,
                str(r.get("label") or rid),
                x=x,
                y=40,
                w=role_w,
                h=44,
                style=_ENT_STYLE,
            )
        )
    layer_cids: list[str] = []
    layer_y0 = 140.0
    layer_h = 48.0
    layer_gap = 70.0
    layer_w = max(220.0, total_w)
    layer_x = start_x + (total_w - layer_w) / 2.0
    for j, (lid, lab) in enumerate(layer_ids):
        cid = stable_cell_id("arch", lid)
        layer_cids.append(cid)
        y = layer_y0 + j * (layer_h + layer_gap)
        cells.append(
            mx_vertex(cid, lab, x=layer_x, y=y, w=layer_w, h=layer_h, style=_ENT_STYLE)
        )
        if j > 0:
            edge_lab = "HTTPS / 发送请求" if j == 1 else ""
            cells.append(
                mx_edge(
                    stable_cell_id("arche", f"{layer_ids[j - 1][0]}_{lid}"),
                    source=layer_cids[j - 1],
                    target=cid,
                    value=edge_lab,
                    style=_EDGE,
                )
            )
    ui_cid = layer_cids[0]
    for r in roles:
        rid = str(r.get("id") or "")
        cells.append(
            mx_edge(
                stable_cell_id("arche", f"{rid}_ui"),
                source=stable_cell_id("arch", rid),
                target=ui_cid,
                style=_EDGE,
            )
        )
    title = str(model.get("figure_title") or model.get("title") or "系统逻辑架构图")
    return build_mxfile(
        cells,
        diagram_name=title,
        page_w=int(max(900, start_x * 2 + total_w + 80)),
        page_h=int(layer_y0 + len(layer_ids) * (layer_h + layer_gap) + 80),
    )


def expected_architecture_vertex_ids(model: dict[str, Any]) -> set[str]:
    out: set[str] = {
        stable_cell_id("arch", lid) for lid in ("ui", "vue", "spring", "mysql")
    }
    roles = [r for r in (model.get("roles") or []) if isinstance(r, dict) and r.get("id")]
    if not roles:
        out.add(stable_cell_id("arch", "user"))
    else:
        for r in roles:
            out.add(stable_cell_id("arch", str(r.get("id"))))
    return out


def expected_er_vertex_ids(model: dict[str, Any], *, mode: str = "total", entity: str | None = None) -> set[str]:
    mode_n = (mode or "total").strip().lower()
    if mode_n == "part":
        ent = (entity or str(model.get("er_entity") or "")).strip()
        if not ent:
            return set()
        out = {stable_cell_id("erp", ent)}
        table = next(
            (
                t
                for t in (model.get("tables") or [])
                if isinstance(t, dict) and str(t.get("name") or "") == ent
            ),
            None,
        )
        if isinstance(table, dict):
            for cname in er_own_column_names(table):
                out.add(stable_cell_id("era", f"{ent}.{cname}"))
        return out
    out: set[str] = set()
    for t in model.get("tables") or []:
        if not isinstance(t, dict) or not t.get("name"):
            continue
        if t.get("assoc_link"):
            continue
        out.add(stable_cell_id("er", str(t.get("name"))))
    return out


def expected_class_vertex_ids(model: dict[str, Any]) -> set[str]:
    return {
        stable_cell_id("cls", str(c.get("id")))
        for c in (model.get("classes") or [])
        if isinstance(c, dict) and c.get("id")
    }


def expected_usecase_vertex_ids(model: dict[str, Any]) -> set[str]:
    out: set[str] = set()
    actor = model.get("actor") if isinstance(model.get("actor"), dict) else {}
    if actor.get("id"):
        out.add(stable_cell_id("uca", str(actor.get("id"))))
    for uc in model.get("level1") or []:
        if not isinstance(uc, dict) or not uc.get("id"):
            continue
        out.add(stable_cell_id("ucu", str(uc.get("id"))))
        for kid in uc.get("includes") or []:
            if isinstance(kid, dict) and kid.get("id") and not kid.get("hidden"):
                out.add(stable_cell_id("ucu", str(kid.get("id"))))
    return out
