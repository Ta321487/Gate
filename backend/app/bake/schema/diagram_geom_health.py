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
    cross = 0
    for i in range(len(segs)):
        for j in range(i + 1, len(segs)):
            if _seg_cross(segs[i], segs[j]):
                cross += 1
    ent_ov = _overlap_count(ents)
    diam_ov = _overlap_count(rels, pad=2.0)
    ok = ent_ov == 0 and diam_ov == 0 and cross == 0
    parts: list[str] = []
    if ent_ov:
        parts.append(f"实体叠 {ent_ov}")
    if diam_ov:
        parts.append(f"菱形叠 {diam_ov}")
    if cross:
        parts.append(f"线交叉 {cross}")
    if ok:
        note = f"几何干净 · 实体 {len(ents)} · 联系 {len(rels)} · 线段 {len(segs)}"
    else:
        note = "几何需手调 · " + " · ".join(parts)
    return {
        "ok": ok,
        "entity_count": len(ents),
        "relation_count": len(rels),
        "edge_segments": len(segs),
        "entity_overlap": ent_ov,
        "diamond_overlap": diam_ov,
        "edge_crossings": cross,
        "note": note,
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
