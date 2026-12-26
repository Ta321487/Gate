"""论文图几何健康摘要：交叉 / 重叠一眼知（parked m · 做图健康条后端）。

只从已渲染 SVG 抽指标，不改排版；禁止第二套布局引擎。
"""

from __future__ import annotations

import re
from typing import Any


def _boxes(svg: str, kind: str) -> list[tuple[float, float, float, float]]:
    out: list[tuple[float, float, float, float]] = []
    for m in re.finditer(
        rf'data-kind="{re.escape(kind)}"[^>]*data-cx="([0-9.\-]+)" data-cy="([0-9.\-]+)" '
        r'data-hw="([0-9.\-]+)" data-hh="([0-9.\-]+)"',
        svg,
    ):
        cx, cy, hw, hh = (float(x) for x in m.groups())
        out.append((cx - hw, cy - hh, cx + hw, cy + hh))
    return out


def _overlap_count(
    boxes: list[tuple[float, float, float, float]], *, pad: float = 1.0
) -> int:
    n = 0
    for i, a in enumerate(boxes):
        for b in boxes[i + 1 :]:
            if (
                a[0] < b[2] - pad
                and b[0] < a[2] - pad
                and a[1] < b[3] - pad
                and b[1] < a[3] - pad
            ):
                n += 1
    return n


def _orient(o: tuple[float, float], u: tuple[float, float], v: tuple[float, float]) -> float:
    return (u[1] - o[1]) * (v[0] - u[0]) - (u[0] - o[0]) * (v[1] - u[1])


def _seg_cross(
    a: tuple[float, float, float, float], b: tuple[float, float, float, float]
) -> bool:
    p, q, r, s = (a[0], a[1]), (a[2], a[3]), (b[0], b[1]), (b[2], b[3])
    if p in (r, s) or q in (r, s):
        return False
    return _orient(p, q, r) * _orient(p, q, s) < 0 and _orient(r, s, p) * _orient(
        r, s, q
    ) < 0


def _out_code(x: float, y: float, xmin: float, ymin: float, xmax: float, ymax: float) -> int:
    code = 0
    if x < xmin:
        code |= 1
    elif x > xmax:
        code |= 2
    if y < ymin:
        code |= 4
    elif y > ymax:
        code |= 8
    return code


def _seg_cuts_box(
    seg: tuple[float, float, float, float],
    box: tuple[float, float, float, float],
    *,
    eps: float = 1.0,
) -> bool:
    """线段是否进入框的内部。贴边、从端口向外走，不算穿框。"""
    x0, y0, x1, y1 = seg
    xmin, ymin, xmax, ymax = box[0] + eps, box[1] + eps, box[2] - eps, box[3] - eps
    if xmax <= xmin or ymax <= ymin:
        return False
    c0 = _out_code(x0, y0, xmin, ymin, xmax, ymax)
    c1 = _out_code(x1, y1, xmin, ymin, xmax, ymax)
    for _ in range(8):
        if c0 == 0 and c1 == 0:
            return True
        if c0 & c1:
            return False
        code = c0 or c1
        if code & 8:
            x = x0 + (x1 - x0) * (ymax - y0) / (y1 - y0 or 1.0)
            y = ymax
        elif code & 4:
            x = x0 + (x1 - x0) * (ymin - y0) / (y1 - y0 or 1.0)
            y = ymin
        elif code & 2:
            y = y0 + (y1 - y0) * (xmax - x0) / (x1 - x0 or 1.0)
            x = xmax
        else:
            y = y0 + (y1 - y0) * (xmin - x0) / (x1 - x0 or 1.0)
            x = xmin
        if code == c0:
            x0, y0, c0 = x, y, _out_code(x, y, xmin, ymin, xmax, ymax)
        else:
            x1, y1, c1 = x, y, _out_code(x, y, xmin, ymin, xmax, ymax)
    return False


def _cross_count(segs: list[tuple[float, float, float, float]]) -> int:
    n = 0
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            if _seg_cross(segs[i], segs[j]):
                n += 1
    return n


def _through_count(
    connectors: list[list[tuple[float, float, float, float]]],
    boxes: list[tuple[float, float, float, float]],
) -> int:
    """有几条连线穿过了图形。一条线穿过几个框只算一条。"""
    n = 0
    for segs in connectors:
        if any(_seg_cuts_box(seg, box) for seg in segs for box in boxes):
            n += 1
    return n


def _diag_note(ok: bool, parts: list[str]) -> str:
    if ok:
        return "没有交叉或重叠"
    return "有交叉或重叠 · " + " · ".join(parts)


def audit_er_svg_geom(svg: str) -> dict[str, Any]:
    """总图/属性图 SVG → geom_health。"""
    svg = svg or ""
    ents = _boxes(svg, "entity")
    rels = _boxes(svg, "rel")
    segs = [
        (float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)))
        for m in re.finditer(
            r'class="er-edge"[^>]*x1="([0-9.\-]+)" y1="([0-9.\-]+)" '
            r'x2="([0-9.\-]+)" y2="([0-9.\-]+)"',
            svg,
        )
    ]
    cross = _cross_count(segs)
    through = _through_count([[seg] for seg in segs], ents + rels)
    ent_ov = _overlap_count(ents)
    diam_ov = _overlap_count(rels, pad=2.0)
    ok = ent_ov == 0 and diam_ov == 0 and cross == 0 and through == 0
    parts: list[str] = []
    if ent_ov:
        parts.append(f"实体叠 {ent_ov}")
    if diam_ov:
        parts.append(f"菱形叠 {diam_ov}")
    if through:
        parts.append(f"线穿框 {through}")
    if cross:
        parts.append(f"线交叉 {cross}")
    return {
        "ok": ok,
        "entity_count": len(ents),
        "relation_count": len(rels),
        "edge_segments": len(segs),
        "entity_overlap": ent_ov,
        "diamond_overlap": diam_ov,
        "edge_crossings": cross,
        "shape_crossings": through,
        "note": _diag_note(ok, parts),
    }


def audit_class_svg_geom(svg: str) -> dict[str, Any]:
    """类图 SVG → 框重叠、连线穿框、线与线交叉。贴边向外走不算穿框。"""
    svg = svg or ""
    boxes = _boxes(svg, "class")
    connectors: list[list[tuple[float, float, float, float]]] = []
    segs: list[tuple[float, float, float, float]] = []
    for m in re.finditer(r'<path class="uml-assoc"[^>]*\sd="([^"]+)"', svg):
        pts = [
            (float(x), float(y))
            for x, y in re.findall(r"[ML]\s*([-\d.]+)\s+([-\d.]+)", m.group(1), flags=re.I)
        ]
        one: list[tuple[float, float, float, float]] = []
        for i in range(len(pts) - 1):
            seg = (pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
            one.append(seg)
            segs.append(seg)
        if one:
            connectors.append(one)
    cross = _cross_count(segs)
    through = _through_count(connectors, boxes)
    overlap = _overlap_count(boxes)
    ok = overlap == 0 and cross == 0 and through == 0
    parts: list[str] = []
    if through:
        parts.append(f"线穿框 {through}")
    if cross:
        parts.append(f"线交叉 {cross}")
    if overlap:
        parts.append(f"类框重叠 {overlap}")
    return {
        "ok": ok,
        "class_count": len(boxes),
        "edge_segments": len(segs),
        "class_overlap": overlap,
        "edge_crossings": cross,
        "shape_crossings": through,
        "note": _diag_note(ok, parts),
    }


def attach_er_geom_health(model: dict[str, Any] | None) -> dict[str, Any] | None:
    if not isinstance(model, dict):
        return model
    svg = str(model.get("svg") or "")
    if not svg.strip():
        return model
    model = dict(model)
    model["geom_health"] = audit_er_svg_geom(svg)
    return model
