"""论文类图·几何与碰撞（路径/矩形/正交折线）。"""

from __future__ import annotations

import math
import time
from typing import Any

from app.bake.schema.class_model import (
    _EDGE_MARGIN,
    _KIND_DRAW_PRIORITY,
    _PAD,
    _box_size,
    _f,
    _normalize_rel_kind,
)
from app.bake.schema.layout_elk import ElkLayoutError, layout_graph

_CLASS_CELL_GAP_X = 130.0  # 列间空档（放折线通道）

_CLASS_CELL_GAP_Y = 96.0  # 行间空档（放折线通道）

_ATTACH_BUDGET_SEC = 5.0

_SELECT_BUDGET_SEC = 2.0

_NUDGE_BUDGET_SEC = 2.0

_RECOVER_LANE_SOFT = 8

_RECOVER_LANE_HARD = 12

_CLASS_CH_CLEAR = 12.0  # 通道离类框的最小净距

_BOX_GAP = 72.0  # 框间距（示例图槽道较宽）

_COL_GUTTER = 160.0  # 列间走线槽（加宽，减少跨列折线打架）

_CHANNEL = 56.0  # 外绕槽宽

_LANE_GAP = 12.0  # 并行关联线车道间距

_TREE_V_GAP = 72.0

_TREE_H_GAP = 48.0

_FOREST_GAP = 80.0


def _pad_positions(
    pos: dict[str, tuple[float, float, float, float]],
) -> dict[str, tuple[float, float, float, float]]:
    if not pos:
        return pos
    min_x = min(x for x, y, w, h in pos.values())
    min_y = min(y for x, y, w, h in pos.values())
    shift_x = _PAD - min_x if min_x < _PAD else 0.0
    shift_y = _PAD - min_y if min_y < _PAD else 0.0
    if not shift_x and not shift_y:
        return pos
    return {
        k: (x + shift_x, y + shift_y, w, h) for k, (x, y, w, h) in pos.items()
    }


def _box_border_point(
    box: tuple[float, float, float, float], tx: float, ty: float
) -> tuple[float, float]:
    x, y, w, h = box
    cx, cy = x + w / 2.0, y + h / 2.0
    dx, dy = tx - cx, ty - cy
    if abs(dx) < 1e-9 and abs(dy) < 1e-9:
        return cx, y
    sx = (w / 2.0) / abs(dx) if abs(dx) > 1e-9 else float("inf")
    sy = (h / 2.0) / abs(dy) if abs(dy) > 1e-9 else float("inf")
    t = min(sx, sy)
    return cx + dx * t, cy + dy * t


def _simple_ortho_path(
    frm: str,
    to: str,
    pos: dict[str, tuple[float, float, float, float]],
) -> list[tuple[float, float]] | None:
    """钉框后的轻量折线：始终可画（可交叉），不跑 ELK。"""
    if frm not in pos or to not in pos or frm == to:
        return None
    ax, ay, aw, ah = pos[frm]
    bx, by, bw, bh = pos[to]
    acx, acy = ax + aw / 2.0, ay + ah / 2.0
    bcx, bcy = bx + bw / 2.0, by + bh / 2.0
    mid_x = (acx + bcx) / 2.0
    p0 = _box_border_point(pos[frm], mid_x, acy)
    p1 = (mid_x, acy)
    p2 = (mid_x, bcy)
    p3 = _box_border_point(pos[to], mid_x, bcy)
    pts = [p0, p1, p2, p3]
    cleaned: list[tuple[float, float]] = []
    for p in pts:
        if not cleaned or abs(cleaned[-1][0] - p[0]) > 0.5 or abs(cleaned[-1][1] - p[1]) > 0.5:
            cleaned.append(p)
    return cleaned if len(cleaned) >= 2 else [p0, p3]


def _class_boxes(
    pos: dict[str, tuple[float, float, float, float]],
) -> list[tuple[str, float, float, float, float]]:
    out = []
    for nm, (x, y, w, h) in pos.items():
        out.append((nm, x + w / 2.0, y + h / 2.0, w / 2.0, h / 2.0))
    return out


def _seg_free(
    p: tuple[float, float],
    q: tuple[float, float],
    boxes: list[tuple[str, float, float, float, float]],
    skip: set[str],
) -> bool:
    from app.bake.schema.er_svg import _seg_hits_boxes

    return not _seg_hits_boxes(p, q, boxes, skip)


def class_channels(
    pos: dict[str, tuple[float, float, float, float]], *, axis: str
) -> list[float]:
    """类图空档中线：按真实框宽高合并占位，取每段空隙中点（通道上无类框）。"""
    if not pos:
        return []
    if axis == "x":
        ivs = sorted((x - _CLASS_CH_CLEAR, x + w + _CLASS_CH_CLEAR) for x, _y, w, _h in pos.values())
    else:
        ivs = sorted((y - _CLASS_CH_CLEAR, y + h + _CLASS_CH_CLEAR) for _x, y, _w, h in pos.values())
    merged: list[list[float]] = []
    for lo, hi in ivs:
        if merged and lo <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], hi)
        else:
            merged.append([lo, hi])
    chans: list[float] = [max(8.0, merged[0][0] - 20.0), merged[-1][1] + 20.0]
    for i in range(len(merged) - 1):
        lo, hi = merged[i][1], merged[i + 1][0]
        if hi - lo >= 20.0:
            chans.append((lo + hi) / 2.0)
    return chans


def _box_hits(
    paths: list[list[tuple[float, float]]],
    assocs: list[dict[str, Any]],
    pos: dict[str, tuple[float, float, float, float]],
) -> int:
    """折线压框计数（每条线最多记 1，避免长线刷分）。"""
    boxes = _class_boxes(pos)
    hits = 0
    for pts, a in zip(paths, assocs):
        skip = {str(a.get("from") or ""), str(a.get("to") or "")}
        if any(
            not _seg_free(pts[i], pts[i + 1], boxes, skip)
            for i in range(len(pts) - 1)
        ):
            hits += 1
    return hits


def _paths_conflicts(paths: list[list[tuple[float, float]]]) -> int:
    n = 0
    for i in range(len(paths)):
        for j in range(i + 1, len(paths)):
            if _paths_conflict(paths[i], paths[j]):
                n += 1
    return n


def _cells_from_pos(
    pos: dict[str, tuple[float, float, float, float]],
) -> tuple[dict[str, tuple[int, int]], dict[int, float], dict[int, float]]:
    """按当前排布把每个类归到 (行, 列) 槽位；保留用户拖出来的换行/换列意图。"""
    if not pos:
        return {}, {}, {}
    items = sorted(
        pos.items(), key=lambda kv: (kv[1][0] + kv[1][2] / 2.0, kv[1][1], kv[0])
    )
    xs = [x + w / 2.0 for _t, (x, y, w, h) in items]
    mean_w = sum(w for _t, (x, y, w, h) in items) / max(1, len(items))
    x_thresh = max(70.0, mean_w * 0.45)
    col_of: dict[str, int] = {}
    col_cx: list[float] = []
    for tid, (x, y, w, h) in items:
        cx = x + w / 2.0
        if col_cx and cx - col_cx[-1] <= x_thresh:
            col_of[tid] = len(col_cx) - 1
            col_cx[-1] = (col_cx[-1] + cx) / 2.0
        else:
            col_cx.append(cx)
            col_of[tid] = len(col_cx) - 1
    ys = sorted(y + h / 2.0 for _t, (x, y, w, h) in pos.items())
    mean_h = sum(h for _t, (x, y, w, h) in pos.items()) / max(1, len(pos))
    y_thresh = max(48.0, mean_h * 0.35)
    row_of: dict[str, int] = {}
    row_cy: list[float] = []
    for tid, (x, y, w, h) in sorted(pos.items(), key=lambda kv: (kv[1][1] + kv[1][3] / 2.0, kv[0])):
        cy = y + h / 2.0
        if row_cy and cy - row_cy[-1] <= y_thresh:
            row_of[tid] = len(row_cy) - 1
            row_cy[-1] = (row_cy[-1] + cy) / 2.0
        else:
            row_cy.append(cy)
            row_of[tid] = len(row_cy) - 1
    del xs, ys
    col_w: dict[int, float] = {}
    row_h: dict[int, float] = {}
    for tid, (_x, _y, w, h) in pos.items():
        col_w[col_of[tid]] = max(col_w.get(col_of[tid], 0.0), w)
        row_h[row_of[tid]] = max(row_h.get(row_of[tid], 0.0), h)
    cells = {tid: (row_of[tid], col_of[tid]) for tid in pos}
    return cells, col_w, row_h


def _pos_from_cells(    cells: dict[str, tuple[int, int]],
    sizes: dict[str, tuple[float, float]],
    col_w: dict[int, float],
    row_h: dict[int, float],
) -> dict[str, tuple[float, float, float, float]]:
    """槽位 → 规整坐标：列宽取该列最宽框、行高取该行最高框，框在槽内居中。"""
    col_x: dict[int, float] = {}
    x = _PAD
    for c in sorted(col_w):
        col_x[c] = x
        x += col_w[c] + _COL_GUTTER
    row_y: dict[int, float] = {}
    y = _PAD
    for r in sorted(row_h):
        row_y[r] = y
        y += row_h[r] + _BOX_GAP
    out: dict[str, tuple[float, float, float, float]] = {}
    for tid, (r, c) in cells.items():
        w, h = sizes.get(tid, (200.0, 120.0))
        out[tid] = (
            col_x[c] + (col_w[c] - w) / 2.0,
            row_y[r] + (row_h[r] - h) / 2.0,
            w,
            h,
        )
    return out


def _conflict_pairs(
    paths: list[list[tuple[float, float]]], drawn: list[dict[str, Any]]
) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    out: list[tuple[dict[str, Any], dict[str, Any]]] = []
    for i in range(len(paths)):
        for j in range(i + 1, len(paths)):
            if _paths_conflict(paths[i], paths[j]):
                out.append((drawn[i], drawn[j]))
    return out


def _circular_crossings(order: list[str], edges: list[tuple[str, str]]) -> int:
    idx = {n: i for i, n in enumerate(order)}
    pairs: list[tuple[int, int]] = []
    for a, b in edges:
        if a not in idx or b not in idx or a == b:
            continue
        i, j = idx[a], idx[b]
        if i > j:
            i, j = j, i
        pairs.append((i, j))
    cross = 0
    for i, (a, b) in enumerate(pairs):
        for c, d in pairs[i + 1 :]:
            if len({a, b, c, d}) < 4:
                continue
            if a < c < b < d or c < a < d < b:
                cross += 1
    return cross


def _best_ring_order(names: list[str], edges: list[tuple[str, str]]) -> list[str]:
    if len(names) <= 1:
        return list(names)
    deg: dict[str, int] = {n: 0 for n in names}
    for a, b in edges:
        if a in deg and b in deg:
            deg[a] += 1
            deg[b] += 1
    seed = sorted(names, key=lambda x: (-deg[x], x))
    best = list(seed)
    best_c = _circular_crossings(best, edges)
    improved = True
    guard = 0
    while improved and guard < 200:
        improved = False
        guard += 1
        for i in range(len(best)):
            j = (i + 1) % len(best)
            trial = list(best)
            trial[i], trial[j] = trial[j], trial[i]
            c = _circular_crossings(trial, edges)
            if c < best_c:
                best, best_c = trial, c
                improved = True
                break
    return best


def _lane_t(lane: int, n_lanes: int) -> float:
    """边上锚点比例 ∈ (0.2, 0.8)，多条线错开出框。"""
    if n_lanes <= 1:
        return 0.5
    return 0.2 + 0.6 * lane / (n_lanes - 1)


def _lane_offset(lane: int, n_lanes: int) -> float:
    """相对中心的车道偏移（可正可负）。"""
    if n_lanes <= 1:
        return 0.0
    return (lane - (n_lanes - 1) / 2.0) * _LANE_GAP


def _clamp_mid(lo: float, hi: float, mid: float, margin: float = 6.0) -> float:
    a, b = (lo, hi) if lo <= hi else (hi, lo)
    if b - a < margin * 2 + 1:
        return (a + b) / 2
    return max(a + margin, min(b - margin, mid))


def _rects_overlap(
    a: tuple[float, float, float, float],
    b: tuple[float, float, float, float],
    gap: float = _BOX_GAP,
) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return not (
        ax + aw + gap <= bx
        or bx + bw + gap <= ax
        or ay + ah + gap <= by
        or by + bh + gap <= ay
    )


def _separate_boxes(
    pos: dict[str, tuple[float, float, float, float]],
    *,
    gap: float = _BOX_GAP,
    rounds: int = 100,
) -> dict[str, tuple[float, float, float, float]]:
    """推开重叠框，直到间距 ≥ gap。"""
    ids = list(pos.keys())
    cur = {k: list(v) for k, v in pos.items()}
    for _ in range(rounds):
        moved = False
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                a, b = ids[i], ids[j]
                ax, ay, aw, ah = cur[a]
                bx, by, bw, bh = cur[b]
                if not _rects_overlap((ax, ay, aw, ah), (bx, by, bw, bh), gap):
                    continue
                acx, acy = ax + aw / 2, ay + ah / 2
                bcx, bcy = bx + bw / 2, by + bh / 2
                dx, dy = bcx - acx, bcy - acy
                if abs(dx) < 1e-6 and abs(dy) < 1e-6:
                    dx, dy = 1.0, 0.0
                need_x = (aw + bw) / 2 + gap
                need_y = (ah + bh) / 2 + gap
                ox = need_x - abs(dx)
                oy = need_y - abs(dy)
                if ox <= 0 and oy <= 0:
                    continue
                if ox * abs(dx) >= oy * abs(dy) and ox > 0:
                    push = (ox / 2 + 1.0) * (1 if dx >= 0 else -1)
                    cur[a][0] -= push
                    cur[b][0] += push
                else:
                    push = (oy / 2 + 1.0) * (1 if dy >= 0 else -1)
                    cur[a][1] -= push
                    cur[b][1] += push
                moved = True
        if not moved:
            break
    min_x = min(v[0] for v in cur.values())
    min_y = min(v[1] for v in cur.values())
    sx = _PAD - min_x if min_x < _PAD else 0.0
    sy = _PAD - min_y if min_y < _PAD else 0.0
    return {
        k: (v[0] + sx, v[1] + sy, v[2], v[3]) for k, v in cur.items()
    }


def _hv_proper_cross(
    ha: tuple[float, float, float],
    va: tuple[float, float, float],
) -> bool:
    """水平段 (x0,x1,y) 与竖直段 (x,y0,y1) 是否开交叉（含贴边近交叉）。"""
    x0, x1, y = ha
    x, y0, y1 = va
    eps = 0.25
    return x0 + eps < x < x1 - eps and y0 + eps < y < y1 - eps


def _seg_overlap_1d(a0: float, a1: float, b0: float, b1: float, eps: float = 0.5) -> bool:
    lo_a, hi_a = sorted((a0, a1))
    lo_b, hi_b = sorted((b0, b1))
    return hi_a - eps > lo_b and hi_b - eps > lo_a


def _seg_proper_cross(
    p: tuple[float, float],
    q: tuple[float, float],
    r: tuple[float, float],
    s: tuple[float, float],
) -> bool:
    """任意两线段真相交（端点相接、共线重叠都不算）。"""
    def o(a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]) -> float:
        return (b[1] - a[1]) * (c[0] - b[0]) - (b[0] - a[0]) * (c[1] - b[1])

    d1 = o(p, q, r)
    d2 = o(p, q, s)
    d3 = o(r, s, p)
    d4 = o(r, s, q)
    if d1 == 0 or d2 == 0 or d3 == 0 or d4 == 0:
        return False
    return (d1 > 0) != (d2 > 0) and (d3 > 0) != (d4 > 0)


def _paths_conflict(
    a: list[tuple[float, float]],
    b: list[tuple[float, float]],
) -> bool:
    """两折线是否开交叉（水平×竖直，以及斜线段）。

    同槽共线重叠允许（共用外框总线 / T 接），否则稠密星型图会系统性少画边。
    """
    sa, sb = _iter_hv_segments(a), _iter_hv_segments(b)
    for si in sa:
        for sj in sb:
            if si[0] == "H" and sj[0] == "V":
                if _hv_proper_cross((si[1], si[2], si[3]), (sj[1], sj[3], sj[4])):
                    return True
            elif si[0] == "V" and sj[0] == "H":
                if _hv_proper_cross((sj[1], sj[2], sj[3]), (si[1], si[3], si[4])):
                    return True
    # 只要有一段是斜线（直连候选），就要按任意两条线段真相交判定：
    # 否则"斜线穿过去"会被判成没交叉，拖完照样看得见交叉。
    for i in range(len(a) - 1):
        p, q = a[i], a[i + 1]
        diag_i = abs(p[0] - q[0]) >= 0.5 and abs(p[1] - q[1]) >= 0.5
        for j in range(len(b) - 1):
            r, s = b[j], b[j + 1]
            diag_j = abs(r[0] - s[0]) >= 0.5 and abs(r[1] - s[1]) >= 0.5
            if not (diag_i or diag_j):
                continue
            if _seg_proper_cross(p, q, r, s):
                return True
    return False


def _paths_proper_cross(
    a: list[tuple[float, float]],
    b: list[tuple[float, float]],
) -> bool:
    """兼容旧名：现含共线重叠检测。"""
    return _paths_conflict(a, b)


def _frame_bounds(
    obstacles: list[tuple[str, float, float, float, float]],
) -> tuple[float, float, float, float]:
    xs = [o[1] for o in obstacles] + [o[1] + o[3] for o in obstacles]
    ys = [o[2] for o in obstacles] + [o[2] + o[4] for o in obstacles]
    return min(xs), max(xs), min(ys), max(ys)


def _dedupe_path_pts(
    pts: list[tuple[float, float]], *, eps: float = 0.5
) -> list[tuple[float, float]]:
    """去掉零长度段（外绕候选偶发重复点，箭头顶在半空像断线）。"""
    if not pts:
        return []
    out: list[tuple[float, float]] = [pts[0]]
    for p in pts[1:]:
        q = out[-1]
        if abs(p[0] - q[0]) > eps or abs(p[1] - q[1]) > eps:
            out.append(p)
    return out


def _port_leaves_outward(
    p0: tuple[float, float],
    p1: tuple[float, float],
    box: tuple[float, float, float, float],
) -> bool:
    """端口出发的第一段必须朝框外，禁止穿回自身框内（否则线被白底盖住只剩框外断头）。"""
    x0, y0 = p0
    x1, y1 = p1
    bx, by, bw, bh = box
    tol = 2.5
    on_r = abs(x0 - (bx + bw)) <= tol and by - tol <= y0 <= by + bh + tol
    on_l = abs(x0 - bx) <= tol and by - tol <= y0 <= by + bh + tol
    on_t = abs(y0 - by) <= tol and bx - tol <= x0 <= bx + bw + tol
    on_b = abs(y0 - (by + bh)) <= tol and bx - tol <= x0 <= bx + bw + tol
    if on_r and x1 < x0 - 1.0:
        return False
    if on_l and x1 > x0 + 1.0:
        return False
    if on_t and y1 > y0 + 1.0:
        return False
    if on_b and y1 < y0 - 1.0:
        return False
    return True


def _path_cuts_box_interior(
    pts: list[tuple[float, float]],
    box: tuple[float, float, float, float],
    *,
    eps: float = 1.0,
) -> bool:
    """折线是否穿过框的严格内部（贴边/端口不算）。"""
    bx, by, bw, bh = box
    ix0, iy0 = bx + eps, by + eps
    ix1, iy1 = bx + bw - eps, by + bh - eps
    if ix1 <= ix0 or iy1 <= iy0:
        return False
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if abs(y0 - y1) < 0.5:
            y = y0
            if iy0 < y < iy1:
                lo, hi = sorted((x0, x1))
                if lo < ix1 - 0.1 and hi > ix0 + 0.1:
                    return True
        elif abs(x0 - x1) < 0.5:
            x = x0
            if ix0 < x < ix1:
                lo, hi = sorted((y0, y1))
                if lo < iy1 - 0.1 and hi > iy0 + 0.1:
                    return True
    return False


def _path_respects_endpoint_ports(
    pts: list[tuple[float, float]],
    box_from: tuple[float, float, float, float] | None,
    box_to: tuple[float, float, float, float] | None,
) -> bool:
    if len(pts) < 2:
        return False
    if box_from:
        if not _port_leaves_outward(pts[0], pts[1], box_from):
            return False
        if _path_cuts_box_interior(pts, box_from):
            return False
    if box_to:
        # 到达端：末段反向应是「离开 to」，即从框外走进端口
        if not _port_leaves_outward(pts[-1], pts[-2], box_to):
            return False
        if _path_cuts_box_interior(pts, box_to):
            return False
    return True


def _path_ok(
    pts: list[tuple[float, float]],
    obstacles: list[tuple[str, float, float, float, float]],
    ignore: set[str],
    existing: list[list[tuple[float, float]]],
    *,
    box_from: tuple[float, float, float, float] | None = None,
    box_to: tuple[float, float, float, float] | None = None,
) -> bool:
    pts = _dedupe_path_pts(pts)
    if len(pts) < 2:
        return False
    if not _path_respects_endpoint_ports(pts, box_from, box_to):
        return False
    if _path_obstacle_hits(pts, obstacles, ignore) > 0:
        return False
    return not any(_paths_conflict(pts, p) for p in existing)


def _seg_hits_box(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    bx: float,
    by: float,
    bw: float,
    bh: float,
    pad: float = 6.0,
) -> bool:
    """轴对齐线段是否穿过（膨胀后的）矩形内部。端点贴边不算穿心。"""
    left, right = bx - pad, bx + bw + pad
    top, bottom = by - pad, by + bh + pad
    # 水平
    if abs(y0 - y1) < 1e-6:
        y = y0
        if y <= top or y >= bottom:
            return False
        lo, hi = sorted((x0, x1))
        # 线段穿过矩形左右之间且有重叠区间
        return lo < right - 1 and hi > left + 1
    # 竖直
    if abs(x0 - x1) < 1e-6:
        x = x0
        if x <= left or x >= right:
            return False
        lo, hi = sorted((y0, y1))
        return lo < bottom - 1 and hi > top + 1
    return False


def _path_obstacle_hits(
    pts: list[tuple[float, float]],
    obstacles: list[tuple[str, float, float, float, float]],
    ignore: set[str],
) -> int:
    hits = 0
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        for oid, bx, by, bw, bh in obstacles:
            if oid in ignore:
                continue
            if _seg_hits_box(x0, y0, x1, y1, bx, by, bw, bh):
                hits += 1
    return hits


def _path_len(pts: list[tuple[float, float]]) -> float:
    s = 0.0
    for i in range(len(pts) - 1):
        s += abs(pts[i + 1][0] - pts[i][0]) + abs(pts[i + 1][1] - pts[i][1])
    return s


def ortho_path(
    x1: float,
    y1: float,
    w1: float,
    h1: float,
    x2: float,
    y2: float,
    w2: float,
    h2: float,
    *,
    obstacles: list[tuple[str, float, float, float, float]] | None = None,
    from_id: str = "",
    to_id: str = "",
    lane: int = 0,
    n_lanes: int = 1,
    prefer_outer: bool = False,
    fast: bool = False,
) -> list[tuple[float, float]]:
    """直角折线；prefer_outer 时优先外圈槽（示例：绕得开、不过桥）。

    fast=True：少候选（零交叉选边热路径），跳过列间槽笛卡尔积。
    """
    c1x, c1y = x1 + w1 / 2, y1 + h1 / 2
    c2x, c2y = x2 + w2 / 2, y2 + h2 / 2
    t = _lane_t(lane, n_lanes)
    off = _lane_offset(lane, n_lanes)

    def side_ports() -> list[tuple[float, float, float, float]]:
        ports = [
            (x1 + w1, y1 + h1 * t, x2, y2 + h2 * t),
            (x1, y1 + h1 * t, x2 + w2, y2 + h2 * t),
            (x1 + w1 * t, y1 + h1, x2 + w2 * t, y2),
            (x1 + w1 * t, y1, x2 + w2 * t, y2 + h2),
        ]
        if fast:
            return ports
        return ports + [
            (x1 + w1, y1 + h1 * t, x2 + w2, y2 + h2 * t),
            (x1, y1 + h1 * t, x2, y2 + h2 * t),
            (x1 + w1 * t, y1 + h1, x2 + w2 * t, y2 + h2),
            (x1 + w1 * t, y1, x2 + w2 * t, y2),
        ]

    def z_via_mid(sx: float, sy: float, ex: float, ey: float) -> list[tuple[float, float]]:
        if abs(sy - ey) < 1.0:
            return [(sx, sy), (ex, ey)]
        if abs(sx - ex) < 1.0:
            return [(sx, sy), (ex, ey)]
        return [(sx, sy), (ex, sy), (ex, ey)]

    def z_via_mid_v(sx: float, sy: float, ex: float, ey: float) -> list[tuple[float, float]]:
        if abs(sx - ex) < 1.0 or abs(sy - ey) < 1.0:
            return [(sx, sy), (ex, ey)]
        return [(sx, sy), (sx, ey), (ex, ey)]

    candidates: list[tuple[list[tuple[float, float]], bool]] = []

    def add(pts: list[tuple[float, float]], outer: bool = False) -> None:
        if pts and len(pts) >= 2:
            candidates.append((pts, outer))

    for sx, sy, ex, ey in side_ports():
        add(z_via_mid(sx, sy, ex, ey))
        add(z_via_mid_v(sx, sy, ex, ey))
        mid = _clamp_mid(sx, ex, (sx + ex) / 2 + off)
        if abs(sy - ey) >= 1.0:
            add([(sx, sy), (mid, sy), (mid, ey), (ex, ey)])
        midy = _clamp_mid(sy, ey, (sy + ey) / 2 + off)
        if abs(sx - ex) >= 1.0:
            add([(sx, sy), (sx, midy), (ex, midy), (ex, ey)])

    obs = obstacles or []
    if obs:
        xs = [o[1] for o in obs] + [o[1] + o[3] for o in obs]
        ys = [o[2] for o in obs] + [o[2] + o[4] for o in obs]
        L = min(xs) - _CHANNEL - lane * _LANE_GAP
        R = max(xs) + _CHANNEL + lane * _LANE_GAP
        T = min(ys) - _CHANNEL - lane * _LANE_GAP
        B = max(ys) + _CHANNEL + lane * _LANE_GAP
        for sx, sy, ex, ey in side_ports()[:4]:
            add([(sx, sy), (L, sy), (L, ey), (ex, ey)], True)
            add([(sx, sy), (R, sy), (R, ey), (ex, ey)], True)
            add([(sx, sy), (sx, T), (ex, T), (ex, ey)], True)
            add([(sx, sy), (sx, B), (ex, B), (ex, ey)], True)
            if not fast:
                add([(sx, sy), (L, sy), (L, B), (ex, B), (ex, ey)], True)
                add([(sx, sy), (R, sy), (R, B), (ex, B), (ex, ey)], True)
                add([(sx, sy), (L, sy), (L, T), (ex, T), (ex, ey)], True)
                add([(sx, sy), (R, sy), (R, T), (ex, T), (ex, ey)], True)
        if not fast:
            rights = sorted({o[1] + o[3] for o in obs})
            lefts = sorted({o[1] for o in obs})
            bottoms = sorted({o[2] + o[4] for o in obs})
            tops = sorted({o[2] for o in obs})
            gutters_x: list[float] = []
            for r in rights:
                for Lft in lefts:
                    if Lft - r >= _BOX_GAP * 0.6:
                        gutters_x.append((r + Lft) / 2 + off)
                        break
            gutters_y: list[float] = []
            for bt in bottoms:
                for tp in tops:
                    if tp - bt >= _BOX_GAP * 0.6:
                        gutters_y.append((bt + tp) / 2 + off)
                        break
            for gx in gutters_x[:8]:
                for sx, sy, ex, ey in side_ports()[:4]:
                    add([(sx, sy), (gx, sy), (gx, ey), (ex, ey)])
            for gy in gutters_y[:8]:
                for sx, sy, ex, ey in side_ports()[:4]:
                    add([(sx, sy), (sx, gy), (ex, gy), (ex, ey)])

    ignore = {from_id, to_id}
    box_from = (x1, y1, w1, h1)
    box_to = (x2, y2, w2, h2)
    best: list[tuple[float, float]] | None = None
    best_key: tuple[int, int, int, int, float] | None = None
    for pts, outer in candidates:
        pts_n = _dedupe_path_pts(pts)
        if len(pts_n) < 2:
            continue
        # 穿回自身框 → 重罚（等同不可用）；勿当 hits=0 赢家
        port_bad = 0 if _path_respects_endpoint_ports(pts_n, box_from, box_to) else 1
        hits = _path_obstacle_hits(pts_n, obs, ignore) if obs else 0
        bends = max(0, len(pts_n) - 2)
        length = _path_len(pts_n)
        outer_pen = 0 if (outer or not prefer_outer) else 1
        key = (port_bad, hits, outer_pen, bends, length)
        if best_key is None or key < best_key:
            best_key = key
            best = pts_n
    if best and best_key and best_key[0] == 0:
        return best
    # 全部穿框则退回直连侧端口（保证朝外）
    dx, dy = c2x - c1x, c2y - c1y
    if abs(dx) >= abs(dy):
        if dx >= 0:
            sx, sy, ex, ey = x1 + w1, y1 + h1 * t, x2, y2 + h2 * t
        else:
            sx, sy, ex, ey = x1, y1 + h1 * t, x2 + w2, y2 + h2 * t
        mid = _clamp_mid(sx, ex, (sx + ex) / 2 + off)
        if abs(sy - ey) < 1.0:
            return [(sx, sy), (ex, ey)]
        return [(sx, sy), (mid, sy), (mid, ey), (ex, ey)]
    if dy >= 0:
        sx, sy, ex, ey = x1 + w1 * t, y1 + h1, x2 + w2 * t, y2
    else:
        sx, sy, ex, ey = x1 + w1 * t, y1, x2 + w2 * t, y2 + h2
    mid = _clamp_mid(sy, ey, (sy + ey) / 2 + off)
    if abs(sx - ex) < 1.0:
        return [(sx, sy), (ex, ey)]
    return [(sx, sy), (sx, mid), (ex, mid), (ex, ey)]


def _path_d(pts: list[tuple[float, float]]) -> str:
    pts = _dedupe_path_pts(pts)
    if not pts:
        return ""
    parts = [f"M {_f(pts[0][0])} {_f(pts[0][1])}"]
    for x, y in pts[1:]:
        parts.append(f"L {_f(x)} {_f(y)}")
    return " ".join(parts)


def _iter_hv_segments(
    pts: list[tuple[float, float]],
) -> list[tuple[str, float, float, float, float]]:
    """返回 [('H', x0, x1, y, y) | ('V', x, x, y0, y1), ...]。"""
    out: list[tuple[str, float, float, float, float]] = []
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        if abs(y0 - y1) < 0.5 and abs(x0 - x1) >= 0.5:
            out.append(("H", min(x0, x1), max(x0, x1), y0, y0))
        elif abs(x0 - x1) < 0.5 and abs(y0 - y1) >= 0.5:
            out.append(("V", x0, x0, min(y0, y1), max(y0, y1)))
    return out

