"""功能图·画图：把已经定好的框排成 SVG。

不读开题，不改框上的字。
"""

from __future__ import annotations

import math
from typing import Any

from app.bake.schema.diagram_style import FONT_CN
from app.bake.schema.diagram_svg_util import fmt1, svg_esc, text_w_cjk

_esc = svg_esc
_f = fmt1
_text_w = text_w_cjk



# —— SVG 树形功能模块图 ——

_BOX_H = 34.0
_VBOX_W = 46.0
_V_STEP = 16.0
_GAP_X = 18.0  # 模块框横向疏一点（parked m）
_GAP_Y = 60.0
_PAD = 28.0
# 身份枝下叶子超过该数则多行排布（语义不变，只控横向宽度）
_MAX_KIDS_PER_ROW = 8
# 按业务：根下业务组禁止折行——折行后第二排组框会落在第一排叶子正下方，连线像串枝
_BIZ_ROOT_MAX_KIDS_PER_ROW = 32


def _box_w(label: str, *, orient: str = "h") -> float:
    if orient == "v":
        return _VBOX_W
    return max(72.0, _text_w(label, 12) + 28)


def _box_h(label: str, *, orient: str = "h") -> float:
    if orient == "v":
        n = max(1, len(label or ""))
        return max(56.0, n * _V_STEP + 16.0)
    return _BOX_H


def _node_box_h(node: dict) -> float:
    forced = node.get("box_h")
    if forced:
        return float(forced)
    return _box_h(str(node.get("label") or ""), orient=_node_orient(node))


def _node_orient(node: dict) -> str:
    return "v" if str(node.get("orient") or "") == "v" else "h"


def _child_rows(kids: list[dict], *, per: int | None = None) -> list[list[dict]]:
    if not kids:
        return []
    limit = int(per) if per is not None else _MAX_KIDS_PER_ROW
    if limit < 1:
        limit = _MAX_KIDS_PER_ROW
    if len(kids) <= limit:
        return [kids]
    # 多行均分，末行不落单（9 个 → 5+4，而不是 8+1 掉下一行）
    rows = int(math.ceil(len(kids) / limit))
    base, extra = divmod(len(kids), rows)
    out: list[list[dict]] = []
    idx = 0
    for r in range(rows):
        k = base + (1 if r < extra else 0)
        out.append(kids[idx : idx + k])
        idx += k
    return out


def _row_per_for_node(node: dict, *, layout: str) -> int:
    nid = str(node.get("id") or "")
    # 论文功能结构图跟样例：模块一行，操作也一行，不把第二排挂到第一排竖框下面
    if layout == "identity_page":
        return 32
    if layout == "biz" and nid == "root":
        return _BIZ_ROOT_MAX_KIDS_PER_ROW
    return _MAX_KIDS_PER_ROW


def _subtree_width(node: dict, *, layout: str = "") -> float:
    kids = [c for c in (node.get("children") or []) if isinstance(c, dict)]
    self_w = _box_w(str(node.get("label") or ""), orient=_node_orient(node))
    if not kids:
        return self_w
    row_ws: list[float] = []
    for row in _child_rows(kids, per=_row_per_for_node(node, layout=layout)):
        row_ws.append(
            sum(_subtree_width(c, layout=layout) for c in row)
            + _GAP_X * max(0, len(row) - 1)
        )
    return max(self_w, max(row_ws) if row_ws else self_w)


def _subtree_height(node: dict, *, layout: str = "") -> float:
    """含多行子节点的子树高度（用于折行后的下一行起点）。"""
    h = _node_box_h(node)
    kids = [c for c in (node.get("children") or []) if isinstance(c, dict)]
    if not kids:
        return h
    total = h
    rows = _child_rows(kids, per=_row_per_for_node(node, layout=layout))
    for i, row in enumerate(rows):
        total += _GAP_Y + max(_subtree_height(c, layout=layout) for c in row)
    return total


def _layout(
    node: dict,
    cx: float,
    top: float,
    positions: dict[str, dict],
    *,
    layout: str = "",
) -> None:
    label = str(node.get("label") or "")
    nid = str(node.get("id") or "")
    orient = _node_orient(node)
    w = _box_w(label, orient=orient)
    h = _node_box_h(node)
    positions[nid] = {
        "id": nid,
        "label": label,
        "orient": orient,
        "x": cx - w / 2,
        "y": top,
        "w": w,
        "h": h,
        "cx": cx,
        "cy": top + h / 2,
        "source": str(node.get("source") or ""),
    }
    kids = [c for c in (node.get("children") or []) if isinstance(c, dict)]
    if not kids:
        return
    child_top = top + h + _GAP_Y
    for row in _child_rows(kids, per=_row_per_for_node(node, layout=layout)):
        widths = [_subtree_width(c, layout=layout) for c in row]
        total = sum(widths) + _GAP_X * max(0, len(row) - 1)
        x = cx - total / 2
        row_h = 0.0
        for c, cw in zip(row, widths):
            child_cx = x + cw / 2
            _layout(c, child_cx, child_top, positions, layout=layout)
            row_h = max(row_h, _subtree_height(c, layout=layout))
            x += cw + _GAP_X
        child_top += row_h + _GAP_Y


def _edges(node: dict) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    nid = str(node.get("id") or "")
    for c in node.get("children") or []:
        if not isinstance(c, dict):
            continue
        cid = str(c.get("id") or "")
        if nid and cid:
            out.append((nid, cid))
        out.extend(_edges(c))
    return out


def _vtext(label: str, cx: float, y0: float, h: float) -> str:
    """竖排：字距固定，整段在框内居中。短词不拉开填满高框。"""
    chars = list(label or "")
    if not chars:
        return ""
    step = _V_STEP
    block = step * len(chars)
    start = y0 + max(8.0, (h - block) / 2) + step * 0.72
    parts = []
    for i, ch in enumerate(chars):
        parts.append(
            f'<text x="{_f(cx)}" y="{_f(start + i * step)}" text-anchor="middle" '
            f'font-size="12" font-family="{FONT_CN}" '
            f'fill="#000">{_esc(ch)}</text>'
        )
    return "".join(parts)


def _presentation_tree(
    node: dict, depth: int = 0, *, layout: str = ""
) -> dict[str, Any]:
    """出图姿态。

    - 按身份：根横、身份枝/叶子竖（样例模块图）
    - 按业务：业务组横条、叶子竖；根下业务组单行排布（见 ``_BIZ_ROOT_MAX_KIDS_PER_ROW``）
    """
    out = dict(node)
    if layout == "biz":
        if depth >= 2:
            out["orient"] = "v"
        elif depth == 1:
            out["orient"] = "h"
    elif layout == "identity_page":
        # 论文功能结构图（样例）：身份横、模块横、操作竖
        out["orient"] = "v" if depth >= 2 else "h"
    elif depth >= 1:
        out["orient"] = "v"
    kids = [c for c in (node.get("children") or []) if isinstance(c, dict)]
    out["children"] = [
        _presentation_tree(c, depth + 1, layout=layout) for c in kids
    ]
    return out


def _equalize_v_boxes(root: dict[str, Any]) -> None:
    """同一张功能结构图里，竖框取最高那一格的高度，短词不再矮一截。"""
    heights: list[float] = []

    def walk(node: dict) -> None:
        if _node_orient(node) == "v":
            heights.append(_box_h(str(node.get("label") or ""), orient="v"))
        for child in node.get("children") or []:
            if isinstance(child, dict):
                walk(child)

    walk(root)
    if not heights:
        return
    tall = max(heights)

    def apply(node: dict) -> None:
        if _node_orient(node) == "v":
            node["box_h"] = tall
        for child in node.get("children") or []:
            if isinstance(child, dict):
                apply(child)

    apply(root)


def _prepare_module_tree(node: dict[str, Any], layout_tag: str) -> dict[str, Any]:
    tree = _presentation_tree(node, layout=layout_tag)
    if layout_tag == "identity_page":
        _equalize_v_boxes(tree)
    return tree


def _render_tree_svg(root: dict[str, Any], layout_tag: str) -> str:
    """把一棵模块树画成一张图。identity_page 时 root 就是该身份。"""
    root = _prepare_module_tree(root, layout_tag)
    positions: dict[str, dict] = {}
    tree_w = _subtree_width(root, layout=layout_tag)
    _layout(root, tree_w / 2 + _PAD, _PAD, positions, layout=layout_tag)

    max_r = 0.0
    max_b = 0.0
    for p in positions.values():
        max_r = max(max_r, p["x"] + p["w"])
        max_b = max(max_b, p["y"] + p["h"])
    W = int(max_r + _PAD)
    H = int(max_b + _PAD)

    edge_parts: list[str] = []
    for a, b in _edges(root):
        pa, pb = positions.get(a), positions.get(b)
        if not pa or not pb:
            continue
        x1, y1 = pa["cx"], pa["y"] + pa["h"]
        x2, y2 = pb["cx"], pb["y"]
        # 分线紧贴父框下方 16px：横段落在「父框底 → 子框顶」的空档里，
        # 不会穿过任何同级子框（原先取中点，长文案竖框会把中点吃进框内）
        mid_y = y1 + 16
        if mid_y > y2 - 1:
            mid_y = (y1 + y2) / 2
        edge_parts.append(
            f'<path class="mod-edge" d="M {_f(x1)} {_f(y1)} V {_f(mid_y)} H {_f(x2)} V {_f(y2)}" '
            f'fill="none" stroke="#000" stroke-width="1"/>'
        )

    node_parts: list[str] = []
    for p in positions.values():
        is_root = p["id"] == "root" or str(p.get("source") or "") == "identity"
        sw = "1.5" if is_root else "1"
        if p.get("orient") == "v":
            text = _vtext(str(p["label"]), p["cx"], p["y"], p["h"])
        else:
            text = (
                f'<text x="{_f(p["cx"])}" y="{_f(p["cy"] + 4)}" text-anchor="middle" '
                f'font-size="12" font-family="{FONT_CN}" '
                f'fill="#000">{_esc(p["label"])}</text>'
            )
        node_parts.append(
            f'<g class="mod-node er-node" data-id="{_esc(p["id"])}" data-kind="module" '
            f'transform="translate(0,0)">'
            f'<rect x="{_f(p["x"])}" y="{_f(p["y"])}" width="{_f(p["w"])}" height="{_f(p["h"])}" '
            f'rx="0" ry="0" fill="#fff" stroke="#000" stroke-width="{sw}"/>'
            f"{text}</g>"
        )

    inner = (
        '<g class="mod-edges er-edges">'
        + "".join(edge_parts)
        + "</g>"
        + '<g class="mod-nodes er-nodes">'
        + "".join(node_parts)
        + "</g>"
    )
    return _svg_wrap(W, H, inner, layout=layout_tag)


def module_figures(model: dict[str, Any] | None) -> list[dict[str, Any]]:
    """论文功能结构图：按身份一张。其它布局仍一张。"""
    layout_tag = str((model or {}).get("layout") or "")
    root = (model or {}).get("root") if isinstance((model or {}).get("root"), dict) else None
    if not root:
        return [
            {
                "id": "empty",
                "label": "",
                "figure_title": "功能结构图",
                "svg": _svg_wrap(
                    320,
                    120,
                    '<text x="24" y="64" fill="#000">暂无模块数据</text>',
                    layout=layout_tag,
                ),
            }
        ]
    if layout_tag == "identity":
        kids = [c for c in (root.get("children") or []) if isinstance(c, dict)]
        pages: list[dict[str, Any]] = []
        for i, child in enumerate(kids):
            lab = str(child.get("label") or f"身份{i + 1}").strip() or f"身份{i + 1}"
            pages.append(
                {
                    "id": str(child.get("id") or f"identity:{i}"),
                    "label": lab,
                    "figure_title": f"{lab}功能结构图",
                    "svg": _render_tree_svg(child, "identity_page"),
                }
            )
        if pages:
            return pages
    title = str((model or {}).get("figure_title") or (model or {}).get("title") or "功能结构图")
    return [
        {
            "id": "root",
            "label": str(root.get("label") or ""),
            "figure_title": title,
            "svg": _render_tree_svg(root, layout_tag),
        }
    ]


def render_module_overview_svg(model: dict[str, Any] | None) -> str:
    """对照：全部身份仍画在同一棵树上，不作为论文插图。"""
    layout_tag = str((model or {}).get("layout") or "")
    root = (model or {}).get("root") if isinstance((model or {}).get("root"), dict) else None
    if not root:
        return module_figures(model)[0]["svg"]
    return _render_tree_svg(root, layout_tag if layout_tag != "identity_page" else "identity")


def render_module_svg(model: dict[str, Any] | None) -> str:
    figs = module_figures(model)
    return str(figs[0]["svg"]) if figs else ""


def _svg_wrap(w: int, h: int, inner: str, *, layout: str = "") -> str:
    layout_attr = f' data-gf-layout="{_esc(layout)}"' if layout else ""
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" class="module-diagram"{layout_attr}>'
        f'<rect class="er-paper" width="100%" height="100%" fill="#fff"/>'
        f"{inner}</svg>\n"
    )
