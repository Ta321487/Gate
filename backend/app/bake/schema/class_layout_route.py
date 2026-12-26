"""论文类图·走线与零交叉（关联折线 / 人工钉框）。"""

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
from app.bake.schema.class_layout_place import (
    _elk_variant,
    _graph_deg_nbrs,
    _grid_layout_classes,
    _max_spanning_forest,
    _pos_from_rows,
    _route_all,
)

def _trial_zero_crossing(
    all_a: list[dict[str, Any]],
    pos: dict[str, tuple[float, float, float, float]],
    parents: dict[str, str],
    *,
    deadline: float | None = None,
) -> tuple[int, float, dict[str, Any]]:
    """在给定摆框下跑零交叉选边，返回 (已画条数, 总路径长, 局部 model 字段)。"""
    trial: dict[str, Any] = {
        "associations_all": all_a,
        "associations": list(all_a),
        "associations_omitted": [],
        "tree_parents": dict(parents),
        "zero_crossing": True,
        "evidence": {},
    }
    pos_p = _pad_positions(pos)
    if pos_p:
        _select_crossing_free_assocs(trial, pos_p, deadline=deadline)
    drawn = trial.get("associations") or []
    paths = trial.get("_assoc_paths") or []
    n = len(drawn)
    plen = sum(_path_len(p) for p in paths if isinstance(p, list) and len(p) >= 2)
    trial["_pos"] = pos_p
    return n, plen, trial


def _nudge_layout_for_zero_cross(
    pos: dict[str, tuple[float, float, float, float]],
    all_a: list[dict[str, Any]],
    parents: dict[str, str] | None = None,
    *,
    pinned: set[str] | None = None,
    max_rounds: int = 8,
    deadline: float | None = None,
) -> tuple[dict[str, tuple[float, float, float, float]], dict[str, Any]]:
    """为零交叉主动挪框：在固定拓扑下微调/拉开类框，尽量画满全部关联。

    人类零交叉靠的是挪框开槽，不是硬画交叉线。此处对「当前画不上的边」做
    端点推开、垂直让槽、整体膨胀；每步后 _separate_boxes 防叠。
    候选故意收紧：每轮全量试路径很贵，优先短位移 + 早停 + 墙钟预算。
    """
    parents = {str(k): str(v) for k, v in (parents or {}).items()}
    pinned = {str(x) for x in (pinned or set())}
    n_total = len(all_a)
    nudge_deadline = deadline
    if nudge_deadline is None:
        nudge_deadline = time.monotonic() + _NUDGE_BUDGET_SEC
    if not pos or n_total == 0:
        n, plen, trial = _trial_zero_crossing(
            all_a, pos, parents, deadline=nudge_deadline
        )
        return trial.get("_pos") or pos, trial

    cur = dict(pos)
    best_n, best_plen, best_trial = _trial_zero_crossing(
        all_a, cur, parents, deadline=nudge_deadline
    )
    best_pos = best_trial.get("_pos") or _pad_positions(cur)
    if best_n >= n_total:
        return best_pos, best_trial

    dirs = (
        (1.0, 0.0),
        (-1.0, 0.0),
        (0.0, 1.0),
        (0.0, -1.0),
        (0.7, 0.7),
        (-0.7, -0.7),
    )
    steps = (_BOX_GAP * 0.7, _BOX_GAP * 1.4)

    def _movable(tid: str) -> bool:
        return tid in cur and tid not in pinned

    def _apply_delta(
        base: dict[str, tuple[float, float, float, float]],
        deltas: dict[str, tuple[float, float]],
    ) -> dict[str, tuple[float, float, float, float]]:
        out: dict[str, list[float]] = {
            k: [float(x), float(y), float(w), float(h)] for k, (x, y, w, h) in base.items()
        }
        for tid, (dx, dy) in deltas.items():
            if tid not in out or not _movable(tid):
                continue
            out[tid][0] += dx
            out[tid][1] += dy
        separated = _separate_boxes(
            {k: (v[0], v[1], v[2], v[3]) for k, v in out.items()},
            gap=_BOX_GAP * 0.85,
        )
        return _pad_positions(separated)

    def _score(
        trial_pos: dict[str, tuple[float, float, float, float]],
    ) -> tuple[int, float, dict[str, Any]]:
        return _trial_zero_crossing(
            all_a, trial_pos, parents, deadline=nudge_deadline
        )

    for _round in range(max_rounds):
        if best_n >= n_total or time.monotonic() >= nudge_deadline:
            break
        omitted = [
            a
            for a in (best_trial.get("associations_omitted") or [])
            if isinstance(a, dict)
        ]
        if not omitted:
            break

        candidates: list[dict[str, tuple[float, float]]] = []

        # 1) 整体相对质心轻微膨胀（开槽）
        if len(best_pos) >= 2:
            cx = sum(x + w / 2 for x, y, w, h in best_pos.values()) / len(best_pos)
            cy = sum(y + h / 2 for x, y, w, h in best_pos.values()) / len(best_pos)
            for factor in (1.15, 1.3):
                deltas: dict[str, tuple[float, float]] = {}
                for tid, (x, y, w, h) in best_pos.items():
                    if not _movable(tid):
                        continue
                    mx, my = x + w / 2, y + h / 2
                    deltas[tid] = ((mx - cx) * (factor - 1.0), (my - cy) * (factor - 1.0))
                if deltas:
                    candidates.append(deltas)

        # 2) 针对漏边：端点互推 / 定向挪 / 垂直让槽（漏边与位移候选都收紧）
        for a in omitted[:2]:
            u, v = str(a.get("from")), str(a.get("to"))
            if u not in best_pos or v not in best_pos:
                continue
            ux, uy, uw, uh = best_pos[u]
            vx, vy, vw, vh = best_pos[v]
            ucx, ucy = ux + uw / 2, uy + uh / 2
            vcx, vcy = vx + vw / 2, vy + vh / 2
            dx, dy = vcx - ucx, vcy - ucy
            dist = math.hypot(dx, dy) or 1.0
            ux_n, uy_n = dx / dist, dy / dist
            px_n, py_n = -uy_n, ux_n
            for step in steps:
                if _movable(u) and _movable(v):
                    candidates.append(
                        {
                            u: (-ux_n * step * 0.5, -uy_n * step * 0.5),
                            v: (ux_n * step * 0.5, uy_n * step * 0.5),
                        }
                    )
                    candidates.append(
                        {
                            u: (px_n * step * 0.5, py_n * step * 0.5),
                            v: (-px_n * step * 0.5, -py_n * step * 0.5),
                        }
                    )
                for tid in (u, v):
                    if not _movable(tid):
                        continue
                    for ddx, ddy in dirs[:4]:
                        candidates.append({tid: (ddx * step, ddy * step)})

            lo_x, hi_x = sorted((ucx, vcx))
            lo_y, hi_y = sorted((ucy, vcy))
            for tid, (x, y, w, h) in best_pos.items():
                if tid in (u, v) or not _movable(tid):
                    continue
                mx, my = x + w / 2, y + h / 2
                on_seg = (lo_x - w <= mx <= hi_x + w) and (lo_y - h <= my <= hi_y + h)
                if not on_seg:
                    continue
                for step in steps:
                    candidates.append({tid: (px_n * step, py_n * step)})
                    candidates.append({tid: (-px_n * step, -py_n * step)})

        improved = False
        # 每候选都要跑一遍选边，上限压紧以免拖死接口
        for deltas in candidates[:16]:
            if time.monotonic() >= nudge_deadline:
                break
            trial_pos = _apply_delta(best_pos, deltas)
            n, plen, trial = _score(trial_pos)
            key = (n, -plen)
            best_key = (best_n, -best_plen)
            if key > best_key:
                best_n, best_plen, best_trial = n, plen, trial
                best_pos = trial.get("_pos") or trial_pos
                improved = True
                if best_n >= n_total:
                    break
        if not improved:
            break

    return best_pos, best_trial


def _commit_zero_cross_layout(
    model: dict[str, Any],
    *,
    pos: dict[str, tuple[float, float, float, float]],
    trial: dict[str, Any],
    parents: dict[str, str],
    layout_algo: str,
) -> None:
    model["associations"] = trial.get("associations") or []
    model["associations_omitted"] = trial.get("associations_omitted") or []
    model["_assoc_paths"] = trial.get("_assoc_paths") or []
    model["tree_parents"] = dict(parents)
    model["layout_algo"] = layout_algo
    use_pos = trial.get("_pos") or pos
    model["layout"] = {
        k: {"x": round(x, 1), "y": round(y, 1), "w": round(w, 1), "h": round(h, 1)}
        for k, (x, y, w, h) in use_pos.items()
    }
    ev = model.setdefault("evidence", {})
    if isinstance(ev, dict):
        ev["assoc_drawn"] = len(model["associations"])
        ev["assoc_omitted"] = len(model["associations_omitted"])
        ev["layout_algo"] = layout_algo
        ev["zero_crossing"] = True


def _lock_drawn_zero_crossing(model: dict[str, Any]) -> None:
    """论文类图：画上去的线不得交叉。画不上的边进 omitted，不画过桥。"""
    layout = model.get("layout") or {}
    pos = {
        str(k): (float(v["x"]), float(v["y"]), float(v["w"]), float(v["h"]))
        for k, v in layout.items()
        if isinstance(v, dict) and all(x in v for x in ("x", "y", "w", "h"))
    }
    if not pos:
        model["zero_crossing"] = True
        return
    if not model.get("associations_all"):
        model["associations_all"] = list(model.get("associations") or [])
    _select_crossing_free_assocs(model, pos)
    model["zero_crossing"] = True
    ev = model.setdefault("evidence", {})
    if isinstance(ev, dict):
        ev["zero_crossing"] = True
        ev["assoc_drawn"] = len(model.get("associations") or [])
        ev["assoc_omitted"] = len(model.get("associations_omitted") or [])


def snap_layout_to_slots(
    pos: dict[str, tuple[float, float, float, float]],
    kept: list[dict[str, Any]],
    *,
    max_rounds: int = 40,
) -> tuple[dict[str, tuple[float, float, float, float]], list[list[tuple[float, float]]], list[dict[str, Any]], int]:
    """手拖 → 换序吸附 → 零交叉。返回 (新坐标, 折线, 画出的联系, 剩余交叉数)。

    拖动只表达「换行/换列/换序」：把拖出来的行列关系读成一个顺序，几何仍由
    栅格算法算（等宽框、标准槽距、蛇形行序），因此观感与自动排版一致。
    仍有交叉时按顺序做局部交换，只接受交叉数下降的交换。
    """
    sizes = {tid: (w, h) for tid, (_x, _y, w, h) in pos.items()}
    names = list(pos)
    cells, _col_w, _row_h = _cells_from_pos(pos)
    flat = [tid for tid in sorted(cells, key=lambda t: (cells[t][0], cells[t][1]))]
    edge_pairs = [
        (str(a.get("from")), str(a.get("to"))) for a in kept if isinstance(a, dict)
    ]

    def rows_of(seq: list[str], ncols: int) -> list[list[str | None]]:
        n = len(seq)
        nrows = int(math.ceil(n / float(ncols)))
        base, extra = divmod(n, nrows)
        out: list[list[str | None]] = []
        idx = 0
        for r in range(nrows):
            k = base + (1 if r < extra else 0)
            out.append(list(seq[idx:idx + k]))
            idx += k
        return out

    def pick_cols(seq: list[str]) -> int:
        best, best_cost = max(2, int(math.ceil(math.sqrt(len(seq))))), None
        for c in range(2, len(seq) + 1):
            p = _pos_from_rows(rows_of(seq, c), sizes)
            if not p:
                continue
            w = max(x + ww for x, _y, ww, _hh in p.values())
            h = max(y + hh for _x, y, _ww, hh in p.values())
            cost = abs(math.log((w / max(h, 1.0)) / 1.35))
            if best_cost is None or cost < best_cost:
                best, best_cost = c, cost
        return best

    ncols = pick_cols(flat)

    def evaluate(seq: list[str], ncols_: int):
        p = _pos_from_rows(rows_of(seq, ncols_), sizes)
        pt, drawn2 = _route_all(kept, p)
        return p, pt, drawn2, _paths_conflicts(pt)

    best_pos, paths, drawn, best_x = evaluate(flat, ncols)
    if best_x == 0:
        return best_pos, paths, drawn, best_x
    rounds = 0
    while best_x > 0 and rounds < max_rounds:
        rounds += 1
        improved = False
        for a, b in _conflict_pairs(paths, drawn):
            fa, ta = str(a.get("from")), str(a.get("to"))
            fb, tb = str(b.get("from")), str(b.get("to"))
            for t1, t2 in ((fa, fb), (fa, tb), (ta, fb), (ta, tb)):
                if t1 == t2 or t1 not in flat or t2 not in flat:
                    continue
                trial = list(flat)
                i1, i2 = trial.index(t1), trial.index(t2)
                trial[i1], trial[i2] = trial[i2], trial[i1]
                cand_pos, cand_paths, cand_drawn, cand_x = evaluate(trial, ncols)
                if cand_x < best_x:
                    flat, best_pos, paths, drawn, best_x = trial, cand_pos, cand_paths, cand_drawn, cand_x
                    improved = True
                    break
            if improved:
                break
    if best_x > 0:
        # 拖出来的顺序画不干净：退回自动顺序（实测各域自动排布均可零交叉）
        auto_pos = _grid_layout_classes(names, sizes, edge_pairs)
        auto_paths, auto_drawn = _route_all(kept, auto_pos)
        auto_x = _paths_conflicts(auto_paths)
        if auto_x < best_x:
            best_pos, paths, drawn, best_x = auto_pos, auto_paths, auto_drawn, auto_x
    if best_x > 0:
        try:
            elk = _elk_variant(kept, sizes)
        except Exception:
            elk = None
        if elk:
            e_pos, e_paths, e_drawn = elk
            e_x = _paths_conflicts(e_paths)
            if e_x < best_x:
                best_pos, paths, drawn, best_x = e_pos, e_paths, e_drawn, e_x
    return best_pos, paths, drawn, best_x


def _merge_parallel_assocs(
    all_a: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], int]:
    """同一对类、同一种关系的多条外键只画一根线（样例类图不画重合线）。"""
    seen: set[tuple[str, str, str]] = set()
    kept: list[dict[str, Any]] = []
    merged = 0
    for a in all_a:
        frm, to = str(a.get("from") or ""), str(a.get("to") or "")
        kind = str(a.get("kind") or "association")
        key = (frm, to, kind)
        if key in seen:
            merged += 1
            continue
        seen.add(key)
        kept.append(a)
    return kept, merged


def _edge_fans(assocs: list[dict[str, Any]]) -> list[tuple[float, float]]:
    """同一类上的多条连线在出/入点做平行错位，避免几条线叠成一条。"""
    ends: dict[str, list[tuple[int, int]]] = {}  # class -> [(edge_idx, end 0/1)]
    for idx, a in enumerate(assocs):
        frm, to = str(a.get("from") or ""), str(a.get("to") or "")
        if frm:
            ends.setdefault(frm, []).append((idx, 0))
        if to:
            ends.setdefault(to, []).append((idx, 1))
    fans: list[list[float]] = [[0.0, 0.0] for _ in assocs]
    for _nm, items in ends.items():
        n = len(items)
        if n < 2:
            continue
        for k, (idx, end) in enumerate(items):
            fans[idx][end] = (k - (n - 1) / 2.0) * 18.0
    return [(f[0], f[1]) for f in fans]


def _apply_saved_routes(model: dict[str, Any], routes: list[dict[str, Any]]) -> bool:
    """手拖留下的折线原样重放。框位已钉死，不再为零交叉重选线。"""
    by_key: dict[tuple[str, str], list[list[float]]] = {}
    for item in routes or []:
        if not isinstance(item, dict):
            continue
        frm = str(item.get("from") or "").strip()
        to = str(item.get("to") or "").strip()
        pts = item.get("points")
        if not frm or not to or not isinstance(pts, list) or len(pts) < 2:
            continue
        by_key[(frm, to)] = pts
    if not by_key:
        return False
    pool = [
        a
        for a in (model.get("associations_all") or model.get("associations") or [])
        if isinstance(a, dict)
    ]
    drawn: list[dict[str, Any]] = []
    paths: list[list[list[float]]] = []
    for a in pool:
        key = (str(a.get("from") or ""), str(a.get("to") or ""))
        pts = by_key.get(key)
        if not pts:
            continue
        drawn.append(a)
        paths.append(pts)
    if not drawn:
        return False
    model["associations"] = drawn
    model["associations_all"] = pool
    model["_assoc_paths"] = paths
    model["routes_locked"] = True
    model["zero_crossing"] = False
    model["assoc_mode"] = "manual"
    model["layout_manual"] = True
    model["layout_algo"] = "manual"
    model["layout_zero_cross_left"] = None
    return True


def _apply_manual_zero_cross(model: dict[str, Any], *, max_rounds: int = 0) -> None:
    """人工坐标：框位钉死，只重算折线；禁止槽位吸附 / ELK / 挪框。

    松手落盘的 x/y 必须原样保留（用户为避交叉手摆的布局）。
    ``snap_layout_to_slots`` 只服务自动换序实验，不得进本路径——否则像「存不上」。
    """
    del max_rounds
    layout = model.get("layout") or {}
    pos = {
        str(k): (
            float(v["x"]),
            float(v["y"]),
            float(v["w"]),
            float(v["h"]),
        )
        for k, v in layout.items()
        if isinstance(v, dict) and all(x in v for x in ("x", "y", "w", "h"))
    }
    if not pos:
        return
    all_a = [
        a
        for a in (model.get("associations_all") or model.get("associations") or [])
        if isinstance(a, dict)
    ]
    if not all_a:
        model["associations_all"] = []
        model["associations"] = []
        model["associations_omitted"] = []
        model["_assoc_paths"] = []
        return
    model["associations_all"] = all_a
    use_pos = dict(pos)  # 钉死：不 pad、不吸附、不 ELK
    all_a, _merged = _merge_parallel_assocs(all_a)
    paths, drawn = _route_all(all_a, use_pos)
    left = _paths_conflicts(paths)
    model["associations_all"] = all_a
    model["associations"] = drawn
    model["associations_omitted"] = []
    model["_assoc_paths"] = paths
    model["zero_crossing"] = left == 0
    model["assoc_mode"] = "manual"
    model["layout_zero_cross_left"] = left
    model["tree_parents"] = {
        str(k): str(v) for k, v in (model.get("tree_parents") or {}).items()
    }
    model["layout"] = {
        tid: {
            "x": round(x, 1),
            "y": round(y, 1),
            "w": round(w, 1),
            "h": round(h, 1),
        }
        for tid, (x, y, w, h) in use_pos.items()
    }
    model["layout_manual"] = True
    model["layout_algo"] = "manual"
    ev = model.setdefault("evidence", {})
    if isinstance(ev, dict):
        ev["assoc_drawn"] = len(drawn)
        ev["assoc_omitted"] = 0
        ev["assoc_total"] = len(all_a)
        ev["zero_crossing"] = left == 0
        ev["layout_algo"] = "manual"
        ev["layout_zero_cross_left"] = left
        ev.pop("layout_nudged", None)
    _refresh_assoc_note(model)


def _refresh_assoc_note(model: dict[str, Any]) -> None:
    omitted = model.get("associations_omitted") or []
    n_omit = len(omitted) if isinstance(omitted, list) else 0
    n_draw = len(model.get("associations") or [])
    n_total = len(model.get("associations_all") or []) or n_draw
    algo = str(model.get("layout_algo") or "hub")
    base = (
        "关联/聚合/组合来自 sql/schema.sql 外键；继承/实现来自 Java extends/implements；"
        "依赖来自方法/属性类型引用；属性/方法优先取自 Java（可见性 +/#/-）；"
        "无行映射时属性回退 SQL 列类型；与 domain.schema.json 开题实体对照。"
    )
    skin = str(model.get("_display_mode_note") or "")
    extra = (
        f" 连线规则：初局 ELK layered（不保证零交叉）；"
        f"人工拖拽钉框只重算折线、不重跑布局；"
        f"布局={algo}；已画 {n_draw}/{n_total} 条"
        + (
            f"；未画 {n_omit} 条外键仍保留在类属性中（可在控制台拖开后重算）。"
            if n_omit
            else "。"
        )
    )
    model["source_note"] = base + (" " + skin if skin else "") + extra
    model.pop("assoc_modes", None)


def _route_tree_edge(
    x1: float,
    y1: float,
    w1: float,
    h1: float,
    x2: float,
    y2: float,
    w2: float,
    h2: float,
    *,
    lane: int = 0,
    n_lanes: int = 1,
) -> list[tuple[float, float]]:
    """父子树边：上方框底边 → 下方框顶边；多边时锚点+中槽错开，避免叠线。"""
    c1x, c1y = x1 + w1 / 2, y1 + h1 / 2
    c2x, c2y = x2 + w2 / 2, y2 + h2 / 2
    t = _lane_t(lane, n_lanes)
    off = _lane_offset(lane, n_lanes)

    def down_path(
        ux: float, uy: float, uw: float, uh: float,
        lx: float, ly: float, lw: float, lh: float,
    ) -> list[tuple[float, float]]:
        # 出/入锚点沿边错开；中槽 y 再按车道偏移
        sx = ux + uw * t
        ex = lx + lw * t
        sy = uy + uh
        ey = ly
        midy = _clamp_mid(sy, ey, (sy + ey) / 2 + off)
        if abs(sx - ex) < 1:
            return [(sx, sy), (ex, ey)]
        return [(sx, sy), (sx, midy), (ex, midy), (ex, ey)]

    # 明显上下关系
    if y1 + h1 <= y2 + 2:
        return down_path(x1, y1, w1, h1, x2, y2, w2, h2)
    if y2 + h2 <= y1 + 2:
        return list(reversed(down_path(x2, y2, w2, h2, x1, y1, w1, h1)))

    # 同层：左右中线槽（兄弟边）— 竖槽 x 按车道错开
    if c1x <= c2x:
        sx, sy = x1 + w1, y1 + h1 * t
        ex, ey = x2, y2 + h2 * t
        midx = _clamp_mid(sx, ex, (sx + ex) / 2 + off)
        if abs(sy - ey) < 1:
            return [(sx, sy), (ex, ey)]
        return [(sx, sy), (midx, sy), (midx, ey), (ex, ey)]
    sx, sy = x1, y1 + h1 * t
    ex, ey = x2 + w2, y2 + h2 * t
    midx = _clamp_mid(sx, ex, (sx + ex) / 2 + off)
    if abs(sy - ey) < 1:
        return [(sx, sy), (ex, ey)]
    return [(sx, sy), (midx, sy), (midx, ey), (ex, ey)]


def _assoc_route(
    frm: str,
    to: str,
    pos: dict[str, tuple[float, float, float, float]],
    parents: dict[str, str],
    obstacles: list[tuple[str, float, float, float, float]],
    *,
    lane: int = 0,
    n_lanes: int = 1,
) -> list[tuple[float, float]]:
    x1, y1, w1, h1 = pos[frm]
    x2, y2, w2, h2 = pos[to]
    # 树边路由仅作窄场景兜底；主路径用外绕正交（绕得开）
    if parents.get(frm) == to or parents.get(to) == frm:
        return _route_tree_edge(
            x1, y1, w1, h1, x2, y2, w2, h2, lane=lane, n_lanes=n_lanes
        )
    return ortho_path(
        x1, y1, w1, h1, x2, y2, w2, h2,
        obstacles=obstacles,
        from_id=frm,
        to_id=to,
        lane=lane,
        n_lanes=n_lanes,
        prefer_outer=True,
    )


def _local_obstacles_for_edge(
    frm: str,
    to: str,
    pos: dict[str, tuple[float, float, float, float]],
    obstacles: list[tuple[str, float, float, float, float]],
) -> list[tuple[str, float, float, float, float]]:
    """两端类框 AABB 扩一圈内的障碍；避免小关联却绕全图外框。"""
    if frm not in pos or to not in pos:
        return list(obstacles)
    ax, ay, aw, ah = pos[frm]
    bx, by, bw, bh = pos[to]
    pad = _CHANNEL * 1.25
    x0 = min(ax, bx) - pad
    x1 = max(ax + aw, bx + bw) + pad
    y0 = min(ay, by) - pad
    y1 = max(ay + ah, by + bh) + pad
    local = [
        o
        for o in obstacles
        if not (o[1] + o[3] < x0 or o[1] > x1 or o[2] + o[4] < y0 or o[2] > y1)
    ]
    # 至少含两端；过稀则退回全图
    ids = {o[0] for o in local}
    if frm not in ids or to not in ids or len(local) < 2:
        return list(obstacles)
    return local


def _exclusive_outer_paths(
    frm: str,
    to: str,
    pos: dict[str, tuple[float, float, float, float]],
    obstacles: list[tuple[str, float, float, float, float]],
    lane: int,
) -> list[list[tuple[float, float]]]:
    """独占外框车道（先局部外框、再全图；同侧端口 + 四向总线）。"""
    ax, ay, aw, ah = pos[frm]
    bx, by, bw, bh = pos[to]
    t = _lane_t(lane % 7, 7)
    gap = _CHANNEL + lane * (_LANE_GAP + 2.0)
    # 每端只取中点四向端口
    ar, al = (ax + aw, ay + ah * t), (ax, ay + ah * t)
    at, ab = (ax + aw * t, ay), (ax + aw * t, ay + ah)
    br, bl = (bx + bw, by + bh * t), (bx, by + bh * t)
    bt, bb = (bx + bw * t, by), (bx + bw * t, by + bh)

    def paths_for_frame(
        L0: float, R0: float, T0: float, B0: float
    ) -> list[list[tuple[float, float]]]:
        L, R, T, B = L0 - gap, R0 + gap, T0 - gap, B0 + gap
        return [
            [ar, (R, ar[1]), (R, br[1]), br],
            [al, (L, al[1]), (L, bl[1]), bl],
            [at, (at[0], T), (bt[0], T), bt],
            [ab, (ab[0], B), (bb[0], B), bb],
            [ar, (R, ar[1]), (R, B), (bb[0], B), bb],
            [al, (L, al[1]), (L, B), (bb[0], B), bb],
            [ar, (R, ar[1]), (R, T), (bt[0], T), bt],
            [al, (L, al[1]), (L, T), (bt[0], T), bt],
            [ab, (ab[0], B), (L, B), (L, bl[1]), bl],
            [ab, (ab[0], B), (R, B), (R, br[1]), br],
            [at, (at[0], T), (L, T), (L, bl[1]), bl],
            [at, (at[0], T), (R, T), (R, br[1]), br],
        ]

    out: list[list[tuple[float, float]]] = []
    local = _local_obstacles_for_edge(frm, to, pos, obstacles)
    seen_frame: set[tuple[float, float, float, float]] = set()
    for obs in (local, obstacles):
        fr = _frame_bounds(obs)
        key = tuple(round(v, 1) for v in fr)
        if key in seen_frame:
            continue
        seen_frame.add(key)
        out.extend(paths_for_frame(*fr))
    # 短路径优先，减少「绕全图一圈贴边」
    out.sort(key=_path_len)
    return out


def _route_nocross_candidate(
    frm: str,
    to: str,
    pos: dict[str, tuple[float, float, float, float]],
    obstacles: list[tuple[str, float, float, float, float]],
    existing: list[list[tuple[float, float]]],
    *,
    lane: int,
    n_lanes: int,
    parents: dict[str, str] | None = None,
    strict_lane: bool = False,
) -> list[tuple[float, float]] | None:
    """树边 / 外绕 / 独占外框；找到第一条合法路径即返回（避免海量候选扫描）。

    strict_lane=True：调用方已在扫车道时只试本车道（±0），避免 recover 二次笛卡尔积。
    """
    parents = parents or {}
    ignore = {frm, to}
    box_from = pos.get(frm)
    box_to = pos.get(to)

    def ok(pts: list[tuple[float, float]]) -> bool:
        return _path_ok(
            pts,
            obstacles,
            ignore,
            existing,
            box_from=box_from,
            box_to=box_to,
        )

    if parents.get(frm) == to or parents.get(to) == frm:
        pts = _route_tree_edge(*pos[frm], *pos[to], lane=lane, n_lanes=n_lanes)
        if ok(pts):
            return _dedupe_path_pts(pts)

    if strict_lane:
        lane_try = [lane]
        outer_lanes = [lane]
    else:
        # 首轮选边：本车道及邻近 + 少量低车道兜底（不再扫到 n_lanes 全宽）
        lane_try = list(range(lane, lane + min(3, max(2, n_lanes))))
        for low in range(0, min(4, max(lane, 1))):
            if low not in lane_try:
                lane_try.append(low)
        outer_lanes = list(range(lane, lane + min(4, max(3, n_lanes))))
        for low in range(0, min(3, max(lane, 1))):
            if low not in outer_lanes:
                outer_lanes.append(low)

    for use_lane in lane_try:
        pts = ortho_path(
            *pos[frm],
            *pos[to],
            obstacles=obstacles,
            from_id=frm,
            to_id=to,
            lane=use_lane,
            n_lanes=max(n_lanes, use_lane + 1),
            prefer_outer=True,
            fast=True,
        )
        if ok(pts):
            return _dedupe_path_pts(pts)

    # 独占外框（较贵）：每车道只试最短若干条
    for use_lane in outer_lanes:
        for pts in _exclusive_outer_paths(frm, to, pos, obstacles, use_lane)[:8]:
            if ok(pts):
                return _dedupe_path_pts(pts)
    return None


def _finalize_canvas_extent(
    pos: dict[str, tuple[float, float, float, float]],
    edge_paths: list[tuple[str, str, list[tuple[float, float]], str]],
    *,
    margin: float = _EDGE_MARGIN,
) -> tuple[
    dict[str, tuple[float, float, float, float]],
    list[tuple[str, str, list[tuple[float, float]], str]],
    float,
    float,
]:
    """框+折线整体入边距，避免默认视口裁掉外绕线头。"""
    xs: list[float] = []
    ys: list[float] = []
    for x, y, w, h in pos.values():
        xs.extend((x, x + w))
        ys.extend((y, y + h))
    for _f, _t, pts, _k in edge_paths:
        for px, py in pts:
            xs.append(float(px))
            ys.append(float(py))
    if not xs:
        return pos, edge_paths, 400.0, 300.0
    min_x, max_x0 = min(xs), max(xs)
    min_y, max_y0 = min(ys), max(ys)
    sx = margin - min_x if min_x < margin else 0.0
    sy = margin - min_y if min_y < margin else 0.0
    if sx or sy:
        pos = {k: (x + sx, y + sy, w, h) for k, (x, y, w, h) in pos.items()}
        edge_paths = [
            (f, t, [(x + sx, y + sy) for x, y in pts], kind)
            for f, t, pts, kind in edge_paths
        ]
        max_x0 += sx
        max_y0 += sy
    return pos, edge_paths, max_x0 + margin, max_y0 + margin


def _purge_crossing_paths(
    drawn: list[dict[str, Any]],
    paths: list[list[tuple[float, float]]],
) -> tuple[list[dict[str, Any]], list[list[tuple[float, float]]]]:
    """最终保险丝：仍冲突则丢掉后加入的边。"""
    keep_a: list[dict[str, Any]] = []
    keep_p: list[list[tuple[float, float]]] = []
    for a, pts in zip(drawn, paths):
        if any(_paths_conflict(pts, p) for p in keep_p):
            continue
        keep_a.append(a)
        keep_p.append(pts)
    return keep_a, keep_p


def _select_crossing_free_assocs(
    model: dict[str, Any],
    pos: dict[str, tuple[float, float, float, float]],
    *,
    deadline: float | None = None,
) -> None:
    """摆好框后：先连通生成树，再尽量外绕补边；画不上的进 omitted。"""
    all_a = [a for a in (model.get("associations_all") or []) if isinstance(a, dict)]
    if not all_a:
        model["associations"] = []
        model["associations_omitted"] = []
        model["_assoc_paths"] = []
        return
    select_deadline = deadline
    if select_deadline is None:
        select_deadline = time.monotonic() + _SELECT_BUDGET_SEC
    nodes = list(pos.keys())
    deg, _ = _graph_deg_nbrs(
        nodes,
        [(str(a.get("from")), str(a.get("to"))) for a in all_a],
    )
    ranked = sorted(
        all_a,
        key=lambda a: (
            _KIND_DRAW_PRIORITY.get(
                _normalize_rel_kind(str(a.get("kind") or "association")), 4
            ),
            -(deg.get(str(a.get("from")), 0) + deg.get(str(a.get("to")), 0)),
            str(a.get("from")),
            str(a.get("to")),
        ),
    )
    edge_pairs = [(str(a.get("from")), str(a.get("to"))) for a in ranked]
    forest = _max_spanning_forest(nodes, edge_pairs)
    forest_set = {(a, b) if a < b else (b, a) for a, b in forest}

    obstacles = [(tid, x, y, w, h) for tid, (x, y, w, h) in pos.items()]
    n_lanes = max(1, min(len(ranked), _RECOVER_LANE_HARD))
    drawn: list[dict[str, Any]] = []
    paths: list[list[tuple[float, float]]] = []
    drawn_undir: set[tuple[str, str]] = set()
    parents = {str(k): str(v) for k, v in (model.get("tree_parents") or {}).items()}

    def try_add(
        a: dict[str, Any], force_lane: int, *, strict_lane: bool = False
    ) -> bool:
        frm, to = str(a.get("from")), str(a.get("to"))
        if frm not in pos or to not in pos or frm == to:
            return False
        key = (frm, to) if frm < to else (to, frm)
        if key in drawn_undir:
            return False
        pts = _route_nocross_candidate(
            frm,
            to,
            pos,
            obstacles,
            paths,
            lane=force_lane,
            n_lanes=max(n_lanes, force_lane + 1),
            parents=parents,
            strict_lane=strict_lane,
        )
        if pts is None:
            return False
        drawn.append(a)
        paths.append(pts)
        drawn_undir.add(key)
        return True

    def _undir_key(a: dict[str, Any]) -> tuple[str, str]:
        u, v = str(a.get("from")), str(a.get("to"))
        return (u, v) if u < v else (v, u)

    def _recover_pending(start_lanes: list[int]) -> None:
        """漏边补画：按车道扫；strict_lane 避免与路由内部再笛卡尔积。"""
        pending = [a for a in ranked if _undir_key(a) not in drawn_undir]
        for lane0 in start_lanes:
            if not pending or time.monotonic() >= select_deadline:
                break
            still: list[dict[str, Any]] = []
            for idx, a in enumerate(pending):
                if time.monotonic() >= select_deadline:
                    still.extend(pending[idx:])
                    break
                if try_add(a, lane0, strict_lane=True):
                    continue
                still.append(a)
            pending = [x for x in still if _undir_key(x) not in drawn_undir]

    lane_i = 0
    for a in ranked:
        if time.monotonic() >= select_deadline:
            break
        key = _undir_key(a)
        if key not in forest_set:
            continue
        if try_add(a, lane_i, strict_lane=False):
            lane_i += 1

    for a in ranked:
        if time.monotonic() >= select_deadline:
            break
        if _undir_key(a) in drawn_undir:
            continue
        if try_add(a, lane_i, strict_lane=False):
            lane_i += 1

    soft = min(_RECOVER_LANE_SOFT, max(6, n_lanes))
    hard = min(_RECOVER_LANE_HARD, max(soft + 4, n_lanes))
    _recover_pending(list(range(0, soft)))
    if time.monotonic() < select_deadline:
        _recover_pending(list(range(soft, hard)))

    drawn, paths = _purge_crossing_paths(drawn, paths)
    drawn_undir = {
        (str(a.get("from")), str(a.get("to")))
        if str(a.get("from")) < str(a.get("to"))
        else (str(a.get("to")), str(a.get("from")))
        for a in drawn
    }
    if time.monotonic() < select_deadline:
        _recover_pending(list(range(0, soft)))
    drawn, paths = _purge_crossing_paths(drawn, paths)

    drawn_ids = {id(a) for a in drawn}
    omitted = [a for a in all_a if id(a) not in drawn_ids]
    model["associations"] = drawn
    model["associations_omitted"] = omitted
    model["_assoc_paths"] = paths
    ev = model.setdefault("evidence", {})
    if isinstance(ev, dict):
        ev["assoc_drawn"] = len(drawn)
        ev["assoc_omitted"] = len(omitted)
        ev["zero_crossing"] = True
        if time.monotonic() >= select_deadline - 0.05:
            ev["select_budget_hit"] = True

