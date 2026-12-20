"""论文类图·摆框（栅格 / ELK / 森林 / 入口 attach_layout）。"""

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

from app.bake.schema.class_layout_geom import (
    _ATTACH_BUDGET_SEC,
    _BOX_GAP,
    _CHANNEL,
    _CLASS_CELL_GAP_X,
    _CLASS_CELL_GAP_Y,
    _CLASS_CH_CLEAR,
    _COL_GUTTER,
    _FOREST_GAP,
    _LANE_GAP,
    _NUDGE_BUDGET_SEC,
    _RECOVER_LANE_HARD,
    _RECOVER_LANE_SOFT,
    _SELECT_BUDGET_SEC,
    _TREE_H_GAP,
    _TREE_V_GAP,
    _best_ring_order,
    _box_border_point,
    _box_hits,
    _cells_from_pos,
    _circular_crossings,
    _clamp_mid,
    _class_boxes,
    _conflict_pairs,
    _dedupe_path_pts,
    _frame_bounds,
    _hv_proper_cross,
    _iter_hv_segments,
    _lane_offset,
    _lane_t,
    _pad_positions,
    _path_cuts_box_interior,
    _path_d,
    _path_len,
    _path_obstacle_hits,
    _path_ok,
    _path_respects_endpoint_ports,
    _paths_conflict,
    _paths_conflicts,
    _paths_proper_cross,
    _port_leaves_outward,
    _pos_from_cells,
    _rects_overlap,
    _seg_free,
    _seg_hits_box,
    _seg_overlap_1d,
    _seg_proper_cross,
    _separate_boxes,
    _simple_ortho_path,
    class_channels,
    ortho_path,
)

def _commit_elk_layout(
    model: dict[str, Any],
    *,
    pos: dict[str, tuple[float, float, float, float]],
    associations: list[dict[str, Any]],
    paths: list[list[tuple[float, float]]],
    layout_algo: str,
    elapsed_ms: float = 0.0,
) -> None:
    use_pos = _pad_positions(pos)
    model["associations"] = list(associations)
    model["associations_omitted"] = []
    model["_assoc_paths"] = paths
    model["tree_parents"] = {}
    model["layout_algo"] = layout_algo
    model["zero_crossing"] = False
    model["assoc_mode"] = "elk"
    model["layout"] = {
        k: {"x": round(x, 1), "y": round(y, 1), "w": round(w, 1), "h": round(h, 1)}
        for k, (x, y, w, h) in use_pos.items()
    }
    ev = model.setdefault("evidence", {})
    if isinstance(ev, dict):
        ev["assoc_drawn"] = len(associations)
        ev["assoc_omitted"] = 0
        ev["assoc_total"] = len(model.get("associations_all") or associations)
        ev["layout_algo"] = layout_algo
        ev["zero_crossing"] = False
        ev["layout_ms"] = round(elapsed_ms, 1)


def _grid_layout_classes(
    names: list[str],
    sizes: dict[str, tuple[float, float]],
    edges: list[tuple[str, str]],
    *,
    order: list[str] | None = None,
) -> dict[str, tuple[float, float, float, float]]:
    """栅格初局：等宽类框 + 蛇形行序，行列间留空档走线（样例类图的观感）。

    order 给定时按该顺序铺（人工拖动只表达换序/换行，几何仍由这里算）。
    """
    if not names:
        return {}
    deg: dict[str, int] = {nm: 0 for nm in names}
    adj: dict[str, list[str]] = {nm: [] for nm in names}
    for a, b in edges:
        if a in deg and b in deg and a != b:
            deg[a] += 1
            deg[b] += 1
            if b not in adj[a]:
                adj[a].append(b)
            if a not in adj[b]:
                adj[b].append(a)
    if order:
        seq = [nm for nm in order if nm in deg]
        seq += [nm for nm in sorted(names, key=lambda nm: (-deg[nm], nm)) if nm not in seq]
    else:
        start = max(names, key=lambda nm: (deg[nm], nm))
        seq = [start]
        seen = {start}
        queue = [start]
        while queue:
            cur = queue.pop(0)
            for nxt in sorted(adj[cur], key=lambda nm: (-deg[nm], nm)):
                if nxt not in seen:
                    seen.add(nxt)
                    seq.append(nxt)
                    queue.append(nxt)
        seq += [nm for nm in sorted(names, key=lambda nm: (-deg[nm], nm)) if nm not in seen]
    order = seq

    n = len(order)
    box_w = max((sizes[nm][0] for nm in order), default=148.0)
    cell_w = box_w + _CLASS_CELL_GAP_X

    def rows_for(cols: int) -> list[list[str]]:
        """把类均匀铺成 rows 行：末行不落单（13 个 → 4/3/3/3 而不是 4/4/4/1）。"""
        rows = int(math.ceil(n / cols))
        base, extra = divmod(n, rows)
        out: list[list[str]] = []
        idx = 0
        for r in range(rows):
            k = base + (1 if r < extra else 0)
            out.append(order[idx:idx + k])
            idx += k
        return out

    def plan(cols: int) -> tuple[float, float, list[list[str]], list[float]]:
        grid = rows_for(cols)
        rh = [max((sizes[nm][1] for nm in row), default=0.0) for row in grid]
        total_h = _PAD * 2 + sum(rh) + (len(grid) - 1) * _CLASS_CELL_GAP_Y
        total_w = _PAD * 2 + cols * cell_w - _CLASS_CELL_GAP_X
        return total_w, total_h, grid, rh

    # 列数：选长宽比最接近「一页论文横排」的方案
    best_cols = max(2, int(math.ceil(math.sqrt(n)))) if n > 3 else n
    best_cost = None
    for cols in range(2, n + 1):
        tw, th, _grid, _rh = plan(cols)
        if tw > 3000.0:
            continue
        cost = abs(math.log((tw / max(th, 1.0)) / 1.35))
        if best_cost is None or cost < best_cost:
            best_cost = cost
            best_cols = cols
    ncols = best_cols
    grid = rows_for(ncols)
    row_h = [max((sizes[nm][1] for nm in row), default=0.0) for row in grid]
    row_y: list[float] = []
    acc = _PAD
    for r in range(len(grid)):
        row_y.append(acc)
        acc += row_h[r] + _CLASS_CELL_GAP_Y

    total_w = ncols * cell_w - _CLASS_CELL_GAP_X
    pos: dict[str, tuple[float, float, float, float]] = {}
    for r, row in enumerate(grid):
        k = len(row)
        off = (ncols - k) / 2.0  # 行内居中，末行不偏右
        for c0, nm in enumerate(row):
            slot = (k - 1 - c0) if r % 2 else c0  # 蛇形行序
            x = _PAD + (slot + off) * cell_w
            pos[nm] = (x, row_y[r], box_w, sizes[nm][1])
    _ = total_w
    return pos


def grid_route(
    frm: str,
    to: str,
    pos: dict[str, tuple[float, float, float, float]],
    boxes: list[tuple[str, float, float, float, float]],
    vchans: list[float],
    hchans: list[float],
    *,
    fan1: float = 0.0,
    fan2: float = 0.0,
    placed: list[list[tuple[float, float]]] | None = None,
) -> list[tuple[float, float]]:
    """类间连线：候选链打分（直连 / 竖空档 / 横空档 / 五段绕行），优先不压框。

    fan1/fan2 给同一类上多条连线的出/入点做平行错位，避免几条线叠成一条。
    """
    if frm not in pos or to not in pos:
        return []
    ax, ay, aw, ah = pos[frm]
    bx, by, bw, bh = pos[to]
    skip = {frm, to}
    cx1, cy1 = ax + aw / 2.0 + fan1, ay + ah / 2.0 + fan1 * 0.3
    cx2, cy2 = bx + bw / 2.0 + fan2, by + bh / 2.0 + fan2 * 0.3
    tx1, ty1 = ax + aw / 2.0 + fan1, ay + ah / 2.0 + fan1
    tx2, ty2 = bx + bw / 2.0 + fan2, by + bh / 2.0 + fan2

    def border(box: tuple[float, float, float, float], tx: float, ty: float) -> tuple[float, float]:
        x, y, w, h = box
        cx, cy = x + w / 2.0, y + h / 2.0
        dx, dy = tx - cx, ty - cy
        if abs(dx) < 1e-6 and abs(dy) < 1e-6:
            return (cx, cy)
        sx = (w / 2.0) / abs(dx) if abs(dx) > 1e-6 else float("inf")
        sy = (h / 2.0) / abs(dy) if abs(dy) > 1e-6 else float("inf")
        s = min(sx, sy)
        return (cx + dx * s, cy + dy * s)

    def chain_hits(chain: list[tuple[float, float]]) -> int:
        return sum(
            1 for i in range(len(chain) - 1) if not _seg_free(chain[i], chain[i + 1], boxes, skip)
        )

    def chain_len(chain: list[tuple[float, float]]) -> float:
        return sum(
            math.hypot(chain[i + 1][0] - chain[i][0], chain[i + 1][1] - chain[i][1])
            for i in range(len(chain) - 1)
        )

    cands: list[tuple[float, int, list[tuple[float, float]]]] = []
    placed = placed or []

    def add(chain: list[tuple[float, float]]) -> None:
        if len(chain) < 2:
            return
        hits = chain_hits(chain)
        cross = sum(1 for p in placed if _paths_conflict(chain, p))
        cands.append((hits * 20.0 + cross * 12.0 + chain_len(chain) * 0.02, hits, chain))


    # A. 直连（可斜；短且不压框时最像样例的对角连线）
    add([border((ax, ay, aw, ah), cx2, cy2), border((bx, by, bw, bh), cx1, cy1)])

    # B. 竖空档折线：出边 → 通道 → 入边
    for c in vchans:
        s1 = (ax + aw, min(ay + ah - 12.0, max(ay + 12.0, ty1))) if c > cx1 else (
            ax,
            min(ay + ah - 12.0, max(ay + 12.0, ty1)),
        )
        s2 = (bx, min(by + bh - 12.0, max(by + 12.0, ty2))) if c < cx2 else (
            bx + bw,
            min(by + bh - 12.0, max(by + 12.0, ty2)),
        )
        add([s1, (c, s1[1]), (c, s2[1]), s2])

    # C. 横空档折线
    for y in hchans:
        px1 = min(ax + aw - 12.0, max(ax + 12.0, tx1))
        px2 = min(bx + bw - 12.0, max(bx + 12.0, tx2))
        s1 = (px1, ay + ah) if y > cy1 else (px1, ay)
        s2 = (px2, by) if y < cy2 else (px2, by + bh)
        add([s1, (s1[0], y), (s2[0], y), s2])

    # D. 五段绕行：横空档 → 竖空档 → 横空档
    if vchans and hchans:
        above = [y for y in hchans if y < cy1]
        below = [y for y in hchans if y > cy1]
        h1 = max(above) if above else (min(below) if below else None)
        above_b = [y for y in hchans if y < cy2]
        below_b = [y for y in hchans if y > cy2]
        h2 = max(above_b) if above_b else (min(below_b) if below_b else None)
        if h1 is not None and h2 is not None:
            for c in (min(vchans, key=lambda v: abs(v - (cx1 + cx2) / 2.0)),):
                px1 = min(ax + aw - 12.0, max(ax + 12.0, tx1))
                px2 = min(bx + bw - 12.0, max(bx + 12.0, tx2))
                s1 = (px1, ay) if h1 < cy1 else (px1, ay + ah)
                s2 = (px2, by) if h2 < cy2 else (px2, by + bh)
                add([s1, (px1, h1), (c, h1), (c, h2), (px2, h2), s2])
                add([s1, (px1, h1), (px2, h1), (px2, h2), s2])

    if not cands:
        return []
    cands.sort(key=lambda t: t[0])
    for _score, hits, chain in cands:
        if hits == 0:
            return chain
    return cands[0][2]


def attach_layout(model: dict[str, Any], *, assoc_mode: str | None = None) -> dict[str, Any]:
    """初局：pyelk layered 摆框并尽量画全关联；不保证零交叉。

    assoc_mode 保留兼容，忽略。
    """
    from app.bake.schema.class_layout_route import (
        _lock_drawn_zero_crossing,
        _merge_parallel_assocs,
        _refresh_assoc_note,
    )
    del assoc_mode
    t0 = time.perf_counter()
    all_a = [a for a in (model.get("associations") or []) if isinstance(a, dict)]
    model["associations_all"] = all_a
    model["associations"] = list(all_a)
    model["associations_omitted"] = []
    model["tree_parents"] = {}
    model["zero_crossing"] = False
    model["assoc_mode"] = "elk"
    ev = model.setdefault("evidence", {})
    if isinstance(ev, dict):
        ev["assoc_mode"] = "elk"
        ev["assoc_total"] = len(all_a)
        ev["zero_crossing"] = False

    classes = [c for c in (model.get("classes") or []) if isinstance(c, dict)]
    if not classes:
        model["layout"] = {}
        _refresh_assoc_note(model)
        return model

    sizes = {str(c["id"]): _box_size(c) for c in classes}
    names = [str(c["id"]) for c in classes if c.get("id")]
    if len(names) == 1:
        w, h = sizes[names[0]]
        pos = {names[0]: (_PAD, _PAD, w, h)}
        _commit_elk_layout(
            model,
            pos=pos,
            associations=list(all_a),
            paths=[],
            layout_algo="elk",
            elapsed_ms=(time.perf_counter() - t0) * 1000.0,
        )
        model["zero_crossing"] = True
        ev = model.setdefault("evidence", {})
        if isinstance(ev, dict):
            ev["zero_crossing"] = True
        _refresh_assoc_note(model)
        return model

    edge_pairs: list[tuple[str, str]] = []
    for a in all_a:
        frm, to = str(a.get("from") or ""), str(a.get("to") or "")
        if frm and to and frm != to and frm in sizes and to in sizes:
            edge_pairs.append((frm, to))
    kept, merged = _merge_parallel_assocs(all_a)
    if isinstance(ev, dict):
        ev["assoc_merged"] = merged

    # 栅格初局（样例类图：等宽紧凑成排）+ 空档正交路由
    pos, paths, drawn = _grid_variant(kept, names, sizes, edge_pairs)
    alt = None
    if len(kept) >= 20 and _paths_conflicts(paths):
        # 稠密关系（≥20 条）栅格走线会互穿：退回 ELK 分层 + ELK 折线（原零交叉路径）
        alt = _elk_variant(kept, sizes)
    if alt is not None and _paths_conflicts(alt[1]) < _paths_conflicts(paths):
        pos, paths, drawn = alt
        model["layout_algo_mode"] = "elk-dense"
    _commit_elk_layout(
        model,
        pos=pos,
        associations=drawn,
        paths=paths,
        layout_algo="elk" if model.get("layout_algo_mode") == "elk-dense" else "grid",
        elapsed_ms=(time.perf_counter() - t0) * 1000.0,
    )
    model["associations_all"] = kept
    _lock_drawn_zero_crossing(model)
    _refresh_assoc_note(model)
    return model


def _route_all(
    kept: list[dict[str, Any]],
    pos: dict[str, tuple[float, float, float, float]],
) -> tuple[list[list[tuple[float, float]]], list[dict[str, Any]]]:
    from app.bake.schema.class_layout_route import (
        _edge_fans,
    )
    boxes = _class_boxes(pos)
    vchans = class_channels(pos, axis="x")
    hchans = class_channels(pos, axis="y")
    fans = _edge_fans(kept)
    deg: dict[str, int] = {}
    for a in kept:
        for k in (str(a.get("from")), str(a.get("to"))):
            deg[k] = deg.get(k, 0) + 1
    order = sorted(
        range(len(kept)),
        key=lambda i: (-max(deg.get(str(kept[i].get("from")), 0), deg.get(str(kept[i].get("to")), 0)), i),
    )
    paths: list[list[tuple[float, float]]] = []
    drawn: list[dict[str, Any]] = []
    for idx in order:
        a = kept[idx]
        frm, to = str(a.get("from")), str(a.get("to"))
        f1, f2 = fans[idx]
        pts = grid_route(frm, to, pos, boxes, vchans, hchans, fan1=f1, fan2=f2, placed=paths)
        if not pts or len(pts) < 2:
            pts = _simple_ortho_path(frm, to, pos)
        if not pts:
            continue
        drawn.append(a)
        paths.append(pts)
    paths, _drawn = _reroute_until_clean(kept, pos, paths, drawn)
    return paths, _drawn


def _reroute_until_clean(
    kept: list[dict[str, Any]],
    pos: dict[str, tuple[float, float, float, float]],
    paths: list[list[tuple[float, float]]],
    drawn: list[dict[str, Any]],
    *,
    max_rounds: int = 12,
) -> tuple[list[list[tuple[float, float]]], list[dict[str, Any]]]:
    """布完再逐条重选折线：只接受总交叉数下降的重选（顺序无关的局部修复）。"""
    from app.bake.schema.class_layout_route import (
        _edge_fans,
    )
    boxes = _class_boxes(pos)
    vchans = class_channels(pos, axis="x")
    hchans = class_channels(pos, axis="y")
    fans = _edge_fans(kept)
    by_pair = {(str(a.get("from")), str(a.get("to"))): idx for idx, a in enumerate(kept)}
    best = _paths_conflicts(paths)
    for _round in range(max_rounds):
        if best == 0:
            break
        improved = False
        for i, a in enumerate(drawn):
            frm, to = str(a.get("from")), str(a.get("to"))
            fan_i = by_pair.get((frm, to), i)
            f1, f2 = fans[fan_i] if fan_i < len(fans) else (0.0, 0.0)
            placed = [p for k, p in enumerate(paths) if k != i]
            pts = grid_route(
                frm, to, pos, boxes, vchans, hchans, fan1=f1, fan2=f2, placed=placed
            )
            if not pts or len(pts) < 2:
                continue
            if pts == paths[i]:
                continue
            trial = list(paths)
            trial[i] = pts
            got = _paths_conflicts(trial)
            if got < best:
                paths, best, improved = trial, got, True
        if not improved:
            break
    return paths, drawn


def _pos_from_rows(
    rows: list[list[str | None]],
    sizes: dict[str, tuple[float, float]],
) -> dict[str, tuple[float, float, float, float]]:
    """行槽位 → 规整坐标（列对齐、行内左起）。

    行/列间距刻意大于 `_cells_from_pos` 的聚类阈值，保证「吸附→再吸附」稳定，
    刷新后框不会再飘一次（幂等）。
    """
    names = [t for row in rows for t in row if t]
    if not names:
        return {}
    ncols = max((len(r) for r in rows), default=1)
    col_w = [0.0] * ncols
    for row in rows:
        for c, tid in enumerate(row):
            if tid:
                col_w[c] = max(col_w[c], sizes.get(tid, (200.0, 120.0))[0])
    mean_w = sum(col_w) / max(1, sum(1 for w in col_w if w)) or 200.0
    gap_x = max(_CLASS_CELL_GAP_X, mean_w * 0.55)
    col_x: list[float] = []
    x = _PAD
    for c in range(ncols):
        col_x.append(x)
        x += (col_w[c] or mean_w) + gap_x

    row_h = [max((sizes.get(t, (200.0, 120.0))[1] for t in row if t), default=0.0) for row in rows]
    mean_h = sum(h for h in row_h if h) / max(1, sum(1 for h in row_h if h)) or 120.0
    gap_y = max(_CLASS_CELL_GAP_Y, mean_h * 0.55)
    y = _PAD
    out: dict[str, tuple[float, float, float, float]] = {}
    for r, row in enumerate(rows):
        for c, tid in enumerate(row):
            if not tid:
                continue
            w, h = sizes.get(tid, (200.0, 120.0))
            out[tid] = (col_x[c] + ((col_w[c] or mean_w) - w) / 2.0, y + (row_h[r] - h) / 2.0, w, h)
        y += row_h[r] + gap_y
    return out


def _grid_variant(
    kept: list[dict[str, Any]],
    names: list[str],
    sizes: dict[str, tuple[float, float]],
    edge_pairs: list[tuple[str, str]],
) -> tuple[
    dict[str, tuple[float, float, float, float]],
    list[list[tuple[float, float]]],
    list[dict[str, Any]],
]:
    pos = _grid_layout_classes(names, sizes, edge_pairs)
    paths, drawn = _route_all(kept, pos)
    return pos, paths, drawn


def _elk_variant(
    kept: list[dict[str, Any]],
    sizes: dict[str, tuple[float, float]],
) -> tuple[
    dict[str, tuple[float, float, float, float]],
    list[list[tuple[float, float]]],
    list[dict[str, Any]],
] | None:
    """稠密图兜底：ELK 分层摆框 + ELK 自带折线（原零交叉路径）。"""
    nodes = [{"id": nm, "width": w, "height": h} for nm, (w, h) in sizes.items()]
    idxs: list[int] = []
    edges = []
    for i, a in enumerate(kept):
        frm, to = str(a.get("from")), str(a.get("to"))
        if frm in sizes and to in sizes and frm != to:
            idxs.append(i)
            edges.append({"id": f"e{i}", "sources": [frm], "targets": [to]})
    try:
        res = layout_graph(nodes, edges)
    except ElkLayoutError:
        return None
    raw = res.get("positions") or {}
    pos = {
        str(k): (float(v[0]), float(v[1]), float(v[2]), float(v[3]))
        for k, v in raw.items()
        if k in sizes
    }
    if not pos:
        return None
    edge_paths = res.get("edge_paths") or {}
    paths: list[list[tuple[float, float]]] = []
    drawn: list[dict[str, Any]] = []
    for i in idxs:
        a = kept[i]
        frm, to = str(a.get("from")), str(a.get("to"))
        pts = edge_paths.get(f"e{i}")
        if not pts or len(pts) < 2:
            pts = _simple_ortho_path(frm, to, pos)
        if not pts or len(pts) < 2:
            continue
        drawn.append(a)
        paths.append([(float(x), float(y)) for x, y in pts])
    return pos, paths, drawn


def _sized_layout_stub(model: dict[str, Any]) -> None:
    """只算框尺寸占位，不做自动排版（人工坐标会覆盖 x/y）。"""
    classes = [c for c in (model.get("classes") or []) if isinstance(c, dict)]
    all_a = [a for a in (model.get("associations") or []) if isinstance(a, dict)]
    model["associations_all"] = all_a
    model["associations"] = list(all_a)
    model["associations_omitted"] = []
    model["tree_parents"] = {}
    model["zero_crossing"] = False
    model["assoc_mode"] = "manual"
    layout: dict[str, dict[str, float]] = {}
    x = _PAD
    for c in classes:
        tid = str(c.get("id") or "")
        if not tid:
            continue
        w, h = _box_size(c)
        layout[tid] = {"x": x, "y": _PAD, "w": float(w), "h": float(h)}
        x += float(w) + 40.0
    model["layout"] = layout
    ev = model.setdefault("evidence", {})
    if isinstance(ev, dict):
        ev["assoc_mode"] = "manual"
        ev["assoc_total"] = len(all_a)
        ev["zero_crossing"] = False
        ev["layout_algo"] = "manual"


def _repack_layout_preserving_order(
    pos: dict[str, tuple[float, float, float, float]],
) -> dict[str, tuple[float, float, float, float]]:
    """按原相对列/行关系重排，间距跟当前框尺寸走（切 sample/full 不留大空）。"""
    if len(pos) <= 1:
        return pos
    items = [(tid, x, y, w, h) for tid, (x, y, w, h) in pos.items()]
    items.sort(key=lambda t: (t[1] + t[3] / 2.0, t[2], t[0]))
    cols: list[list[tuple[str, float, float, float, float]]] = []
    col_cx: list[float] = []
    # 列宽聚类：中心距超过阈值视为新列（保留手动左右顺序）
    thresh = max(96.0, _COL_GUTTER * 0.5)
    for tid, x, y, w, h in items:
        cx = x + w / 2.0
        if not cols or abs(cx - col_cx[-1]) > thresh:
            cols.append([(tid, x, y, w, h)])
            col_cx.append(cx)
        else:
            cols[-1].append((tid, x, y, w, h))
            n = len(cols[-1])
            col_cx[-1] = (col_cx[-1] * (n - 1) + cx) / n

    for col in cols:
        col.sort(key=lambda t: (t[2], t[0]))

    out: dict[str, tuple[float, float, float, float]] = {}
    x_cursor = _PAD
    for col in cols:
        col_w = max(t[3] for t in col)
        y_cursor = _PAD
        for tid, _x, _y, w, h in col:
            out[tid] = (x_cursor + (col_w - w) / 2.0, y_cursor, w, h)
            y_cursor += h + _BOX_GAP
        x_cursor += col_w + _COL_GUTTER
    return out


def _graph_deg_nbrs(
    names: list[str],
    edges: list[tuple[str, str]],
) -> tuple[dict[str, int], dict[str, list[str]]]:
    deg: dict[str, int] = {n: 0 for n in names}
    nbrs: dict[str, list[str]] = {n: [] for n in names}
    seen: set[tuple[str, str]] = set()
    for a, b in edges:
        if a not in deg or b not in deg or a == b:
            continue
        key = (a, b) if a < b else (b, a)
        if key in seen:
            continue
        seen.add(key)
        deg[a] += 1
        deg[b] += 1
        nbrs[a].append(b)
        nbrs[b].append(a)
    return deg, nbrs


def _bfs_dist(hub: str, nbrs: dict[str, list[str]], names: list[str]) -> dict[str, int]:
    dist: dict[str, int] = {hub: 0}
    q = [hub]
    i = 0
    while i < len(q):
        u = q[i]
        i += 1
        for v in nbrs.get(u) or []:
            if v not in dist:
                dist[v] = dist[u] + 1
                q.append(v)
    for n in names:
        dist.setdefault(n, 10_000)
    return dist


def _hub_column_layout(
    names: list[str],
    sizes: dict[str, tuple[float, float]],
    edges: list[tuple[str, str]],
) -> dict[str, tuple[float, float, float, float]]:
    """枢纽分栏：高度数靠左上，邻居环绕，列间宽槽 — 贴近示例「摆得好」。"""
    if not names:
        return {}
    if len(names) == 1:
        w, h = sizes[names[0]]
        return {names[0]: (_PAD, _PAD, w, h)}

    deg, nbrs = _graph_deg_nbrs(names, edges)
    hub = max(names, key=lambda n: (deg[n], n))
    dist = _bfs_dist(hub, nbrs, names)

    n = len(names)
    n_cols = 3 if n >= 6 else (2 if n >= 3 else 1)
    cols: list[list[str]] = [[] for _ in range(n_cols)]
    placed: set[str] = set()

    cols[0].append(hub)
    placed.add(hub)

    layer1 = sorted(
        [x for x in names if dist[x] == 1],
        key=lambda x: (-deg[x], x),
    )
    rest = sorted(
        [x for x in names if x not in placed and dist[x] != 1],
        key=lambda x: (dist[x], -deg[x], x),
    )

    if n_cols >= 3:
        for i, tid in enumerate(layer1):
            if deg[tid] >= 3 and len(cols[1]) < max(2, n // 4):
                cols[1].append(tid)
            else:
                cols[1 + (i % 2)].append(tid)
            placed.add(tid)
        for i, tid in enumerate(rest):
            if tid in placed:
                continue
            if deg[tid] >= 2:
                cols[1].append(tid)
            else:
                cols[2 if i % 2 else 0].append(tid)
            placed.add(tid)
    elif n_cols == 2:
        for i, tid in enumerate(layer1 + rest):
            if tid in placed:
                continue
            cols[1 if i % 2 == 0 else 0].append(tid)
            placed.add(tid)

    for tid in names:
        if tid not in placed:
            cols[-1].append(tid)

    def place(cols_in: list[list[str]]) -> dict[str, tuple[float, float, float, float]]:
        widths = [
            max((sizes[t][0] for t in col), default=120.0) if col else 120.0 for col in cols_in
        ]
        out: dict[str, tuple[float, float, float, float]] = {}
        x = _PAD
        for ci, col in enumerate(cols_in):
            y = _PAD
            cw = widths[ci]
            for tid in col:
                w, h = sizes[tid]
                out[tid] = (x + (cw - w) / 2, y, w, h)
                y += h + _BOX_GAP
            x += cw + _COL_GUTTER
        return out

    for _ in range(16):
        pos = place(cols)
        cy = {k: y + h / 2 for k, (x, y, w, h) in pos.items()}
        new_cols: list[list[str]] = []
        for col in cols:
            col_set = set(col)

            def bary(tid: str, _cs: set[str] = col_set) -> float:
                ys = [cy[nb] for nb in nbrs[tid] if nb in cy and nb not in _cs]
                if not ys:
                    return cy.get(tid, 0.0)
                return sum(ys) / len(ys)

            if hub in col:
                others = [t for t in col if t != hub]
                others.sort(key=lambda t: (bary(t), t))
                new_cols.append([hub] + others)
            else:
                new_cols.append(sorted(col, key=lambda t: (bary(t), t)))
        if new_cols == cols:
            break
        cols = new_cols

    return _separate_boxes(place(cols), gap=_BOX_GAP * 0.85)


def _column_pack_layout(
    names: list[str],
    sizes: dict[str, tuple[float, float]],
    edges: list[tuple[str, str]],
) -> dict[str, tuple[float, float, float, float]]:
    """分栏兜底：与枢纽分栏同一实现。"""
    return _hub_column_layout(names, sizes, edges)


def _uf_find(parent: dict[str, str], x: str) -> str:
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def _uf_union(parent: dict[str, str], a: str, b: str) -> bool:
    ra, rb = _uf_find(parent, a), _uf_find(parent, b)
    if ra == rb:
        return False
    parent[rb] = ra
    return True


def _max_spanning_forest(
    nodes: list[str],
    edges: list[tuple[str, str]],
) -> list[tuple[str, str]]:
    """按端点度数和优先保留枢纽边，得到连通生成森林（必平面）。"""
    node_set = set(nodes)
    deg: dict[str, int] = {n: 0 for n in nodes}
    uniq: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for a, b in edges:
        if a not in node_set or b not in node_set or a == b:
            continue
        key = (a, b) if a < b else (b, a)
        if key in seen:
            continue
        seen.add(key)
        uniq.append((a, b))
        deg[a] += 1
        deg[b] += 1
    ranked = sorted(uniq, key=lambda e: (-(deg[e[0]] + deg[e[1]]), e[0], e[1]))
    parent = {n: n for n in nodes}
    forest: list[tuple[str, str]] = []
    for a, b in ranked:
        if _uf_union(parent, a, b):
            forest.append((a, b))
    return forest


def _orient_forest(
    nodes: list[str],
    forest: list[tuple[str, str]],
    *,
    prefer_root: str | None = None,
) -> tuple[list[str], dict[str, list[str]], dict[str, str]]:
    """选各连通分量根节点，得到 children / parent。prefer_root 可强制某分量的根。"""
    adj: dict[str, list[str]] = {n: [] for n in nodes}
    for a, b in forest:
        adj[a].append(b)
        adj[b].append(a)
    deg = {n: len(adj[n]) for n in nodes}
    visited: set[str] = set()
    roots: list[str] = []
    children: dict[str, list[str]] = {n: [] for n in nodes}
    parent: dict[str, str] = {}

    def orient(u: str, p: str | None) -> None:
        visited.add(u)
        for v in sorted(adj[u]):
            if v == p:
                continue
            parent[v] = u
            children[u].append(v)
            orient(v, u)

    for start in sorted(nodes, key=lambda n: (-deg[n], n)):
        if start in visited:
            continue
        stack = [start]
        comp: list[str] = []
        seen_c: set[str] = set()
        while stack:
            u = stack.pop()
            if u in seen_c:
                continue
            seen_c.add(u)
            comp.append(u)
            stack.extend(adj[u])
        if prefer_root and prefer_root in seen_c:
            root = prefer_root
        else:
            root = max(comp, key=lambda n: (deg[n], n))
        roots.append(root)
        orient(root, None)
    return roots, children, parent


def _tree_forest_layout(
    names: list[str],
    sizes: dict[str, tuple[float, float]],
    edges: list[tuple[str, str]],
    *,
    prefer_root: str | None = None,
) -> tuple[dict[str, tuple[float, float, float, float]], dict[str, str]]:
    """分层树布局：父子边可用无交叉直角折线。"""
    if not names:
        return {}, {}
    if len(names) == 1:
        w, h = sizes[names[0]]
        return {names[0]: (_PAD, _PAD, w, h)}, {}

    forest = _max_spanning_forest(names, edges)
    roots, children, parent = _orient_forest(names, forest, prefer_root=prefer_root)
    # 孤立点也要画
    placed_roots = set(roots)
    for n in names:
        if n not in parent and n not in placed_roots:
            roots.append(n)
            placed_roots.add(n)

    def subtree_width(u: str) -> float:
        w, _ = sizes[u]
        kids = children.get(u) or []
        if not kids:
            return w
        return max(
            w,
            sum(subtree_width(c) for c in kids) + _TREE_H_GAP * (len(kids) - 1),
        )

    pos: dict[str, tuple[float, float, float, float]] = {}

    def place(u: str, x_left: float, y: float) -> None:
        w, h = sizes[u]
        sw = subtree_width(u)
        pos[u] = (x_left + (sw - w) / 2.0, y, w, h)
        kids = children.get(u) or []
        if not kids:
            return
        cy = y + h + _TREE_V_GAP
        cx = x_left
        for c in kids:
            cw = subtree_width(c)
            place(c, cx, cy)
            cx += cw + _TREE_H_GAP

    x = _PAD
    for r in roots:
        sw = subtree_width(r)
        place(r, x, _PAD)
        x += sw + _FOREST_GAP

    for n in names:
        if n not in pos:
            w, h = sizes[n]
            pos[n] = (x, _PAD, w, h)
            x += w + _FOREST_GAP

    # 不跑 _separate_boxes：避免打乱「父在上、子在下」导致树边交叉
    return pos, parent


def _layout_classes(model: dict[str, Any]) -> dict[str, tuple[float, float, float, float]]:
    classes = [c for c in (model.get("classes") or []) if isinstance(c, dict)]
    if not classes:
        return {}
    sizes = {str(c["id"]): _box_size(c) for c in classes}
    names = [str(c["id"]) for c in classes]
    all_a = model.get("associations_all") or model.get("associations") or []
    edges = [
        (str(a.get("from")), str(a.get("to")))
        for a in all_a
        if isinstance(a, dict)
    ]
    if len(names) == 1:
        w, h = sizes[names[0]]
        return {names[0]: (_PAD, _PAD, w, h)}
    # 默认枢纽分栏（摆得好）；不再用树形竖排
    model["tree_parents"] = {}
    return _hub_column_layout(names, sizes, edges)

