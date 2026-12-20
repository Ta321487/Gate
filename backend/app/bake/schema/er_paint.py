"""E-R·画出来。"""

from __future__ import annotations

from app.bake.schema.er_layout import (
    ATTR_RH,
    ENTITY_HH,
    FONT_CN,
    FONT_TECH,
    _ELK_PAD,
    _attr_cloud_radius,
    _attr_rx,
    _diamond_edge,
    _diamond_free,
    _ellipse_edge,
    _entity_hw,
    _esc,
    _free_channels,
    _layout_hull,
    _pair_offset,
    _pick_layout,
    _rect_edge,
    _route_ortho,
    _seg_cross_xy,
    _text_w,
    attr_row_center,
    defaultdict,
    math,
)

def render_er_svg(
    model: dict,
    title: str = "E-R",
    *,
    mode: str = "total",
    entity: str | None = None,
    fixed_entity_pos: dict[str, tuple[float, float]] | None = None,
) -> str:
    """陈氏 E-R 线框图。

    mode=total：概念 E-R（实体 + 联系 + 基数，不含属性；中间表已塌成 N:M）。
    mode=part：实体属性图（单个概念实体 + 自身属性，无外键、无联系）。
    图内不放标题/图例（图注写 Word）。

    fixed_entity_pos：总图手调后「整理连线」——实体框心冻结，只重选正交折线
   （对齐类图 _apply_manual_zero_cross；不缩放、不互换实体）。
    """
    _ = title
    mode = (mode or "total").strip().lower()
    if mode not in ("total", "part"):
        mode = "total"

    tables = list(model.get("tables") or [])
    relations = list(model.get("relations") or [])
    if not tables:
        return _svg_wrap(480, 200, '<text x="24" y="100" font-size="14">无表结构</text>')

    show_attrs = mode == "part"
    if mode == "part":
        # 分图默认落到第一个概念实体（跳过中间表与角色拆分逻辑实体）
        conceptual = [
            str(t.get("name") or "")
            for t in tables
            if isinstance(t, dict)
            and not t.get("assoc_link")
            and not t.get("role_of")
            and t.get("name")
        ]
        if not conceptual:
            conceptual = [
                str(t.get("name") or "")
                for t in tables
                if isinstance(t, dict) and t.get("name") and not t.get("assoc_link")
            ]
        ent_name = (entity or "").strip() or (conceptual[0] if conceptual else "")
        tables = [t for t in tables if t.get("name") == ent_name]
        if not tables:
            return _svg_wrap(480, 200, '<text x="24" y="100" font-size="14">未找到该实体</text>')
        if tables[0].get("assoc_link"):
            return _svg_wrap(
                480,
                200,
                '<text x="24" y="100" font-size="14">中间表不绘制实体属性图</text>',
            )
        relations = []
    else:
        # 总图：排除 M:N 中间表矩形；无外键的概念实体仍保留（如知识条目）
        tables = [t for t in tables if isinstance(t, dict) and not t.get("assoc_link")]
        kept = {
            str(t.get("name") or "")
            for t in tables
            if str(t.get("name") or "").strip()
        }
        relations = [
            r
            for r in relations
            if isinstance(r, dict)
            and r.get("left") in kept
            and r.get("right") in kept
        ]

    names = [t["name"] for t in tables]
    edges = [(r["left"], r["right"]) for r in relations]
    by_name = {t["name"]: t for t in tables}

    entity_hw: dict[str, float] = {
        t["name"]: _entity_hw(t.get("label") or t["name"]) for t in tables
    }

    def _attrs_for(t: dict) -> list:
        if not show_attrs:
            return []
        # 实体属性图：自身属性（去外键）；优先 own_columns
        own = t.get("own_columns")
        if isinstance(own, list) and own:
            return list(own)
        return [c for c in (t.get("columns") or []) if isinstance(c, dict) and not c.get("fk")]

    clouds = {
        t["name"]: (
            _attr_cloud_radius(_attrs_for(t), entity_hw[t["name"]])
            if show_attrs
            else max(48.0, entity_hw[t["name"]] + 24)
        )
        for t in tables
    }
    max_cloud = max(clouds.values()) if clouds else 80
    n = len(names)
    pad = 72.0 if show_attrs else _ELK_PAD

    # 总图：ELK 分层 + 几何外页；分图把实体放在上沿，属性扇形在下
    # fixed_entity_pos：手调后整理连线——坐标已是 SVG 空间，不再 pad/缩放/互换
    use_fixed = (
        not show_attrs
        and isinstance(fixed_entity_pos, dict)
        and sum(1 for nm in names if nm in fixed_entity_pos) >= 2
    )
    outer_pairs: set[tuple[str, str]] = set()
    freeze_entity_pos = False
    part_canvas = False
    if show_attrs and names:
        part_attrs = _attrs_for(tables[0]) if tables else []
        part_rx = [
            _attr_rx(c.get("label") or c.get("name") or "")
            for c in part_attrs
            if isinstance(c, dict)
        ] or [28.0]
        pitch0 = max(part_rx) * 2 + 18.0
        row_w = max(0, len(part_rx) - 1) * pitch0 + max(part_rx) * 2
        half = row_w / 2.0 + 40.0
        shift_x = pad + half
        shift_y = pad + ENTITY_HH + 8.0
        entity_pos = {names[0]: (shift_x, shift_y)}
        order = list(names)
        cx, cy = shift_x, shift_y
        w = int(shift_x + half + pad)
        h = int(shift_y + ENTITY_HH + max(part_rx) * 2 + 80.0 + pad)
        w, h = max(w, 360), max(h, 280)
        part_canvas = True
    elif show_attrs or n <= 1:
        order = list(names)
        entity_pos = {names[0]: (0.0, 0.0)} if names else {}
    elif use_fixed:
        order = list(names)
        entity_pos = {}
        for nm in names:
            raw = fixed_entity_pos.get(nm)  # type: ignore[union-attr]
            if raw is None:
                continue
            try:
                entity_pos[nm] = (float(raw[0]), float(raw[1]))
            except (TypeError, ValueError, IndexError):
                continue
        if len(entity_pos) < len(names):
            _order, auto_pos, _fr = _pick_layout(names, edges, entity_hw)
            for nm in names:
                if nm not in entity_pos and nm in auto_pos:
                    entity_pos[nm] = auto_pos[nm]
            order = list(_order) if _order else order
        freeze_entity_pos = True
        outer_pairs = set()
    else:
        # 总图：枢纽簇（论文可交）或蛇形栅格
        order, entity_pos, freeze_entity_pos = _pick_layout(names, edges, entity_hw)
        outer_pairs = set()

    hull_cx, hull_cy, hull_r = _layout_hull(entity_pos)

    # 画布：实体包围盒 + 属性云（总图走正交折线，不再为外页弧预留大片空白）
    if part_canvas:
        ring_r = 0.0
    elif entity_pos:
        xs = [p[0] for p in entity_pos.values()]
        ys = [p[1] for p in entity_pos.values()]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
    else:
        min_x = max_x = min_y = max_y = 0.0
    if use_fixed and not part_canvas:
        # 手调坐标已含画布空间；只估宽高，留给末尾 viewBox 兜底
        margin = max_cloud + 48.0
        cx, cy = hull_cx, hull_cy
        ring_r = hull_r + 28.0
        w = int(max_x - min_x + 2 * (pad + margin))
        h = int(max_y - min_y + 2 * (pad + margin))
        w, h = max(w, 360), max(h, 280)
    elif not part_canvas:
        margin = max_cloud + 48.0
        shift_x = pad + margin - min_x
        shift_y = pad + margin - min_y
        entity_pos = {k: (x + shift_x, y + shift_y) for k, (x, y) in entity_pos.items()}
        cx = hull_cx + shift_x
        cy = hull_cy + shift_y
        ring_r = hull_r + 28.0
        w = int(max_x - min_x + 2 * (pad + margin))
        h = int(max_y - min_y + 2 * (pad + margin))
        w, h = max(w, 360), max(h, 280)
    ordered_tables = [by_name[nm] for nm in order if nm in by_name]

    # 同对联系计数，便于垂线错开
    pair_keys: list[tuple[str, str]] = []
    for r in relations:
        a, b = r["left"], r["right"]
        pair_keys.append((a, b) if a <= b else (b, a))
    pair_totals: dict[tuple[str, str], int] = {}
    for pk in pair_keys:
        pair_totals[pk] = pair_totals.get(pk, 0) + 1
    pair_seen: dict[tuple[str, str], int] = {}

    def _span_of(pk: tuple[str, str]) -> int:
        if pk[0] not in entity_pos or pk[1] not in entity_pos:
            return 0
        # 外页嵌套：按弦长粗排，短的靠内层
        p0, p1 = entity_pos[pk[0]], entity_pos[pk[1]]
        return int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]))

    outer_sorted = sorted(outer_pairs, key=lambda e: (_span_of(e), e))
    outer_nest: dict[tuple[str, str], int] = {e: i for i, e in enumerate(outer_sorted)}
    outer_fan: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for e in outer_sorted:
        if e not in outer_fan[e[0]]:
            outer_fan[e[0]].append(e)
        if e not in outer_fan[e[1]]:
            outer_fan[e[1]].append(e)

    def _need_inset(ent: str, pk: tuple[str, str]) -> bool:
        group = outer_fan.get(ent) or []
        if len(group) <= 1:
            return False
        my_nest = outer_nest.get(pk, 0)
        return any(outer_nest.get(o, 0) > my_nest for o in group if o != pk)

    edge_parts: list[str] = []
    node_parts: list[str] = []
    card_parts: list[str] = []
    records: list[dict[str, object]] = []
    # 正交路由避让用：全部实体框（含净距）+ 布局空档通道
    boxes: list[tuple[str, float, float, float, float]] = []
    vchans: list[float] = []
    hchans: list[float] = []
    placed_diamonds: list[tuple[float, float, float]] = []
    placed_segs: list[tuple[float, float, float, float]] = []
    card_boxes: list[tuple[float, float, float, float]] = []

    def _rec_segs(rec: dict[str, object]) -> list[tuple[float, float, float, float]]:
        if rec["kind"] != "ortho":
            return [
                (rec["e1"][0], rec["e1"][1], rec["d1"][0], rec["d1"][1]),  # type: ignore[index]
                (rec["d2"][0], rec["d2"][1], rec["e2"][0], rec["e2"][1]),  # type: ignore[index]
            ]
        out: list[tuple[float, float, float, float]] = []
        for key in ("chain_l", "chain_r"):
            chn = rec[key]  # type: ignore[index]
            for k in range(len(chn) - 1):
                out.append((chn[k][0], chn[k][1], chn[k + 1][0], chn[k + 1][1]))
        return out

    def _xcount(recs: list[dict[str, object]]) -> int:
        segs = [(i, s) for i, rec in enumerate(recs) for s in _rec_segs(rec)]
        n = 0
        for i in range(len(segs)):
            for j in range(i + 1, len(segs)):
                if segs[i][0] == segs[j][0]:
                    continue
                if _seg_cross_xy(segs[i][1], segs[j][1]):
                    n += 1
        return n

    def _card_pos(
        a: tuple[float, float],
        b: tuple[float, float],
        t: float = 0.35,
        side: float = 1.0,
        dist: float = 12.0,
    ) -> tuple[float, float]:
        px = a[0] * (1 - t) + b[0] * t
        py = a[1] * (1 - t) + b[1] * t
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy) or 1.0
        return px - dy / L * dist * side, py + dx / L * dist * side

    def _card_clear(
        p: tuple[float, float],
        boxes_: list[tuple[str, float, float, float, float]],
        diamonds_: list[tuple[float, float, float]],
        cards_: list[tuple[float, float]],
    ) -> float:
        """1/n 标签的净距（px）：<0 表示已压住别的东西；标签之间留足行距。"""
        hw, hh = 6.5, 7.5
        worst = 1e9
        for nm, ex, ey, ehw, ehh in boxes_:
            gx = abs(p[0] - ex) - (ehw + hw + 4)
            gy = abs(p[1] - ey) - (ehh + hh + 4)
            worst = min(worst, max(gx, gy))
        for dx_, dy_, dhw in diamonds_:
            gx = abs(p[0] - dx_) - (dhw + hw + 4)
            gy = abs(p[1] - dy_) - (22 + hh + 4)
            worst = min(worst, max(gx, gy))
        for bx in cards_:
            gx = abs(p[0] - bx[0]) - (hw + 11.0)
            gy = abs(p[1] - bx[1]) - (hh + 13.0)
            worst = min(worst, max(gx, gy))
        return worst

    def _poly_card_pos(
        pts: list[tuple[float, float]],
        f_from_end: float,
        side: float,
        dist: float,
    ) -> tuple[float, float]:
        """沿整条折线找点：f_from_end=1 在菱形端、0 在实体端，再按垂线偏移 dist。"""
        if len(pts) < 2:
            return pts[-1]
        segs = [(pts[i], pts[i + 1], math.dist(pts[i], pts[i + 1])) for i in range(len(pts) - 1)]
        total = sum(s[2] for s in segs) or 1.0
        target = total * (1.0 - f_from_end)
        acc = 0.0
        for a, b, L in segs:
            if acc + L >= target or (a, b, L) is segs[-1]:
                r = ((target - acc) / L) if L else 0.0
                px, py = a[0] + (b[0] - a[0]) * r, a[1] + (b[1] - a[1]) * r
                dx, dy = b[0] - a[0], b[1] - a[1]
                L2 = math.hypot(dx, dy) or 1.0
                return px - dy / L2 * dist * side, py + dx / L2 * dist * side
            acc += L
        return pts[-1]

    def _place_card(
        pts: list[tuple[float, float]],
        boxes_: list[tuple[str, float, float, float, float]],
        diamonds_: list[tuple[float, float, float]],
        cards_: list[tuple[float, float]],
    ) -> tuple[float, float]:
        """沿整条折线挑净距最大的位置；优先靠菱形端，其次往中间挪开挤堆。"""
        best_p = _poly_card_pos(pts, 0.35, 1.0, 12.0)
        best_c = _card_clear(best_p, boxes_, diamonds_, cards_)
        for f in (0.95, 0.9, 0.85, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3):
            for dist in (9.0, 13.0, 18.0, 23.0, 28.0):
                for side in (1.0, -1.0):
                    p = _poly_card_pos(pts, f, side, dist)
                    c = _card_clear(p, boxes_, diamonds_, cards_)
                    if c >= 2.0:
                        cards_.append(p)
                        return p
                    if c > best_c:
                        best_c, best_p = c, p
        if best_c < 2.0:
            # 兜底：净距不足时放宽到更长偏移，只求不压
            for f in (0.95, 0.8, 0.65, 0.5, 0.35, 0.2):
                for dist in (34.0, 44.0, 56.0):
                    for side in (1.0, -1.0):
                        p = _poly_card_pos(pts, f, side, dist)
                        c = _card_clear(p, boxes_, diamonds_, cards_)
                        if c >= 2.0:
                            cards_.append(p)
                            return p
                        if c > best_c:
                            best_c, best_p = c, p
        cards_.append(best_p)
        return best_p

    def build(pos_map: dict[str, tuple[float, float]]) -> tuple[list[dict[str, object]], int]:
        """按给定实体坐标布一遍线，返回 (关系记录, 交叉数)。"""
        nonlocal boxes, vchans, hchans, placed_diamonds, placed_segs, card_boxes, records
        boxes = [(nm, x, y, entity_hw[nm], ENTITY_HH) for nm, (x, y) in pos_map.items()]
        vchans = _free_channels(pos_map, entity_hw, axis="x")
        hchans = _free_channels(pos_map, entity_hw, axis="y")
        placed_diamonds = []
        placed_segs = []
        card_boxes = []
        records = []

        # 联系：内页直线；外页绕布局包围弧（实体不落环）
        deg: dict[str, int] = {}
        for r0 in relations:
            deg[r0["left"]] = deg.get(r0["left"], 0) + 1
            deg[r0["right"]] = deg.get(r0["right"], 0) + 1
        # 先给枢纽（度数高）布线：枢纽腿占住空档后，低度联系的绕法自然避开
        order = sorted(
            range(len(relations)),
            key=lambda i: (-max(deg.get(relations[i]["left"], 0), deg.get(relations[i]["right"], 0)), i),
        )
        for ri in order:
            r = relations[ri]
            lp = pos_map.get(r["left"])
            rp = pos_map.get(r["right"])
            if not lp or not rp:
                continue
            left_id = f"entity:{r['left']}"
            right_id = f"entity:{r['right']}"
            rel_id = f"rel:{ri}"
            pk = pair_keys[ri]
            pi = pair_seen.get(pk, 0)
            pair_seen[pk] = pi + 1
            use_outer = pk in outer_pairs

            hw1 = entity_hw.get(r["left"], 40)
            hw2 = entity_hw.get(r["right"], 40)
            rel_label = r.get("label") or r["name"]
            dw = max(36.0, _text_w(rel_label, 12) / 2 + 16)
            dh = 22.0

            fan = pi - (pair_totals[pk] - 1) / 2.0
            route = _route_ortho(
                lp,
                rp,
                hw1,
                hw2,
                boxes,
                vchans,
                hchans,
                left_name=r["left"],
                right_name=r["right"],
                dw=dw,
                dh=dh,
                fan=fan,
                placed=placed_diamonds,
                placed_segs=placed_segs,
            )
            if route:
                chain_l = [(float(p[0]), float(p[1])) for p in route["left"]]  # type: ignore[index]
                chain_r = [(float(p[0]), float(p[1])) for p in route["right"]]  # type: ignore[index]
                for chn in (chain_l, chain_r):
                    for k in range(len(chn) - 1):
                        placed_segs.append((chn[k][0], chn[k][1], chn[k + 1][0], chn[k + 1][1]))
                mx, my = float(route["diamond"][0]), float(route["diamond"][1])  # type: ignore[index]
                placed_diamonds.append((mx, my, dw))
                records.append(
                    {
                        "kind": "ortho",
                        "ri": ri, "lp": lp, "rp": rp, "hw1": hw1, "hw2": hw2,
                        "dw": dw, "dh": dh, "fan": fan, "label": rel_label,
                        "left_id": left_id, "right_id": right_id, "rel_id": rel_id,
                        "card_left": r["card_left"], "card_right": r["card_right"],
                        "chain_l": chain_l, "chain_r": chain_r, "mx": mx, "my": my,
                        "anchor_l": (chain_l[0], chain_l[1]),
                        "anchor_r": (chain_r[-1], chain_r[-2]),
                    }
                )
            else:
                ox, oy = _pair_offset(lp, rp, pi, pair_totals[pk])
                mx = (lp[0] + rp[0]) / 2 + ox
                my = (lp[1] + rp[1]) / 2 + oy
                # 兜底直线也要避开已放菱形：沿弦换位，取第一个不压的
                if not _diamond_free(mx, my, dw, dh, placed_diamonds, boxes):
                    for _t in (0.36, 0.64, 0.24, 0.76, 0.15, 0.85):
                        cand_x = lp[0] * (1 - _t) + rp[0] * _t + ox
                        cand_y = lp[1] * (1 - _t) + rp[1] * _t + oy
                        if _diamond_free(cand_x, cand_y, dw, dh, placed_diamonds, boxes):
                            mx, my = cand_x, cand_y
                            break
                placed_diamonds.append((mx, my, dw))
                e1 = _rect_edge(lp[0], lp[1], mx, my, hw1, ENTITY_HH)
                d1 = _diamond_edge(mx, my, dw, dh, lp[0], lp[1])
                d2 = _diamond_edge(mx, my, dw, dh, rp[0], rp[1])
                e2 = _rect_edge(rp[0], rp[1], mx, my, hw2, ENTITY_HH)
                records.append(
                    {
                        "kind": "straight",
                        "ri": ri, "lp": lp, "rp": rp, "hw1": hw1, "hw2": hw2,
                        "dw": dw, "dh": dh, "fan": fan, "label": rel_label,
                        "left_id": left_id, "right_id": right_id, "rel_id": rel_id,
                        "card_left": r["card_left"], "card_right": r["card_right"],
                        "e1": e1, "d1": d1, "d2": d2, "e2": e2, "mx": mx, "my": my,
                        "anchor_l": (e1, d1), "anchor_r": (e2, d2),
                    }
                )

        # 全局复检：逐条重选折线，只接受交叉数下降的重选（顺序无关）
        best_x = _xcount(records)
        # 初局再压一档：多轮只接受交叉下降的重选（parked m · 开几何债-E-R）
        for _round in range(14):
            if best_x == 0:
                break
            improved = False
            for idx, rec in enumerate(records):
                if rec["kind"] != "ortho":
                    continue
                others_d = [
                    (r2["mx"], r2["my"], r2["dw"])  # type: ignore[index]
                    for j, r2 in enumerate(records)
                    if j != idx
                ]
                others_s = [s for j, r2 in enumerate(records) if j != idx for s in _rec_segs(r2)]
                new_route = _route_ortho(
                    rec["lp"],  # type: ignore[arg-type]
                    rec["rp"],  # type: ignore[arg-type]
                    rec["hw1"],  # type: ignore[arg-type]
                    rec["hw2"],  # type: ignore[arg-type]
                    boxes,
                    vchans,
                    hchans,
                    left_name=str(rec["left_id"])[7:],
                    right_name=str(rec["right_id"])[7:],
                    dw=rec["dw"],  # type: ignore[arg-type]
                    dh=rec["dh"],  # type: ignore[arg-type]
                    fan=rec["fan"],  # type: ignore[arg-type]
                    placed=others_d,
                    placed_segs=others_s,
                )
                if not new_route:
                    continue
                cand_l = [(float(p[0]), float(p[1])) for p in new_route["left"]]  # type: ignore[index]
                cand_r = [(float(p[0]), float(p[1])) for p in new_route["right"]]  # type: ignore[index]
                if cand_l == rec["chain_l"] and cand_r == rec["chain_r"]:
                    continue
                trial = [dict(r) for r in records]
                trial[idx]["chain_l"] = cand_l
                trial[idx]["chain_r"] = cand_r
                trial[idx]["mx"] = float(new_route["diamond"][0])  # type: ignore[index]
                trial[idx]["my"] = float(new_route["diamond"][1])  # type: ignore[index]
                got = _xcount(trial)
                if got < best_x:
                    records, best_x, improved = trial, got, True
            if not improved:
                break

        return records, best_x

    # 间距自适应：同样排布按不同留白缩放。
    # 先比交叉；交叉相同取更疏（parked m · 总 E-R 疏排），避免全 0 交叉时卡在最密档。
    # 整理连线（use_fixed）：框心冻结，禁止缩放挪框。
    if use_fixed:
        records, best_x = build(entity_pos)
    else:
        cx0 = sum(x for x, _y in entity_pos.values()) / max(1, len(entity_pos))
        cy0 = sum(y for _x, y in entity_pos.values()) / max(1, len(entity_pos))
        _scale_cands: list[tuple[int, float, dict[str, tuple[float, float]]]] = []
        for sx, sy in (
            (1.0, 1.0),
            (1.18, 1.0),
            (1.0, 1.18),
            (1.18, 1.18),
            (1.35, 1.24),
            (1.5, 1.0),
            (1.5, 1.35),
            (1.65, 1.45),
            (1.8, 1.55),
            (1.9, 1.7),
            (2.05, 1.55),
        ):
            cand_pos = {
                nm: (cx0 + (x - cx0) * sx, cy0 + (y - cy0) * sy)
                for nm, (x, y) in entity_pos.items()
            }
            _scale_cands.append((build(cand_pos)[1], -(sx * sy), cand_pos))
        entity_pos = min(_scale_cands, key=lambda t: (t[0], t[1]))[2]
        records, best_x = build(entity_pos)

    # 枢纽簇布局冻结坐标：交叉靠折线消解，不互换实体（否则业务分簇被打散）
    if not freeze_entity_pos:
        for _round in range(80):
            if best_x == 0:
                break
            segs = [(i, s) for i, rec in enumerate(records) for s in _rec_segs(rec)]
            hot: list[tuple[str, str]] = []
            for i in range(len(segs)):
                for j in range(i + 1, len(segs)):
                    if segs[i][0] == segs[j][0]:
                        continue
                    if not _seg_cross_xy(segs[i][1], segs[j][1]):
                        continue
                    for ra, rb in ((records[segs[i][0]], records[segs[j][0]]),):
                        for ka in ("left_id", "right_id"):
                            for kb in ("left_id", "right_id"):
                                a, b = str(ra[ka])[7:], str(rb[kb])[7:]
                                if a != b and (a, b) not in hot and (b, a) not in hot:
                                    hot.append((a, b))
            improved = False
            for a, b in hot[:40]:
                if a not in entity_pos or b not in entity_pos:
                    continue
                cand = dict(entity_pos)
                cand[a], cand[b] = entity_pos[b], entity_pos[a]
                base_records = records
                new_records, got = build(cand)
                if got < best_x:
                    entity_pos[a], entity_pos[b] = entity_pos[b], entity_pos[a]
                    best_x = got
                    improved = True
                else:
                    records = base_records
            if not improved:
                break

    records, best_x = build(entity_pos)

    # 1/n 标签最后统一落位：此时全部菱形已就位，避开菱形、实体框与其他标签
    card_boxes = []
    for rec in records:
        if rec["kind"] == "ortho":
            poly_l = [(float(p[0]), float(p[1])) for p in rec["chain_l"]]  # type: ignore[index]
            poly_r = [(float(p[0]), float(p[1])) for p in reversed(rec["chain_r"])]  # type: ignore[arg-type]
        else:
            poly_l = [(float(rec["e1"][0]), float(rec["e1"][1])), (float(rec["d1"][0]), float(rec["d1"][1]))]  # type: ignore[index]
            poly_r = [(float(rec["e2"][0]), float(rec["e2"][1])), (float(rec["d2"][0]), float(rec["d2"][1]))]  # type: ignore[index]
        rec["c1"] = _place_card(poly_l, boxes, placed_diamonds, card_boxes)
        rec["c2"] = _place_card(poly_r, boxes, placed_diamonds, card_boxes)

    for rec in records:
        mx, my = float(rec["mx"]), float(rec["my"])
        dw, dh = float(rec["dw"]), float(rec["dh"])
        if rec["kind"] == "ortho":
            for chain, fid, tid in (
                (rec["chain_l"], rec["left_id"], rec["rel_id"]),
                (rec["chain_r"], rec["rel_id"], rec["right_id"]),
            ):
                for i in range(len(chain) - 1):
                    x1, y1 = chain[i]
                    x2, y2 = chain[i + 1]
                    edge_parts.append(
                        f'<line class="er-edge" data-from="{_esc(fid)}" data-to="{_esc(tid)}" '
                        f'data-route="ortho" '
                        f'x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                        f'stroke="#000" stroke-width="1" fill="none"/>'
                    )
        else:
            e1, d1, d2, e2 = rec["e1"], rec["d1"], rec["d2"], rec["e2"]
            edge_parts.append(
                f'<line class="er-edge" data-from="{_esc(rec["left_id"])}" data-to="{_esc(rec["rel_id"])}" '
                f'data-route="straight" '
                f'x1="{e1[0]:.1f}" y1="{e1[1]:.1f}" x2="{d1[0]:.1f}" y2="{d1[1]:.1f}" '
                f'stroke="#000" stroke-width="1" fill="none"/>'
            )
            edge_parts.append(
                f'<line class="er-edge" data-from="{_esc(rec["rel_id"])}" data-to="{_esc(rec["right_id"])}" '
                f'data-route="straight" '
                f'x1="{d2[0]:.1f}" y1="{d2[1]:.1f}" x2="{e2[0]:.1f}" y2="{e2[1]:.1f}" '
                f'stroke="#000" stroke-width="1" fill="none"/>'
            )

        diamond = (
            f"{mx:.1f},{my - dh:.1f} {mx + dw:.1f},{my:.1f} "
            f"{mx:.1f},{my + dh:.1f} {mx - dw:.1f},{my:.1f}"
        )
        node_parts.append(
            f'<g class="er-node" data-kind="rel" data-id="{_esc(rec["rel_id"])}" data-shape="diamond" '
            f'data-left="{_esc(rec["left_id"])}" data-right="{_esc(rec["right_id"])}" '
            f'data-cx="{mx:.1f}" data-cy="{my:.1f}" data-hw="{dw:.1f}" data-hh="{dh:.1f}">'
            f'<polygon points="{diamond}" fill="#fff" stroke="#000" stroke-width="1.2"/>'
            f'<text x="{mx:.1f}" y="{my + 4:.1f}" text-anchor="middle" '
            f'font-family="{FONT_CN}" font-size="12">{_esc(str(rec["label"]))}</text>'
            f"</g>"
        )
        c1, c2 = rec["c1"], rec["c2"]
        card_parts.append(
            f'<text class="er-card" data-from="{_esc(rec["left_id"])}" data-to="{_esc(rec["rel_id"])}" '
            f'x="{c1[0]:.1f}" y="{c1[1]:.1f}" text-anchor="middle" '
            f'font-family="{FONT_TECH}" font-size="12">{_esc(str(rec["card_left"]))}</text>'
        )
        card_parts.append(
            f'<text class="er-card" data-from="{_esc(rec["right_id"])}" data-to="{_esc(rec["rel_id"])}" '
            f'x="{c2[0]:.1f}" y="{c2[1]:.1f}" text-anchor="middle" '
            f'font-family="{FONT_TECH}" font-size="12">{_esc(str(rec["card_right"]))}</text>'
        )

    # 实体 +（分图）属性
    for t in ordered_tables:
        name = t["name"]
        label = t.get("label") or name
        x, y = entity_pos[name]
        hw = entity_hw[name]
        ent_id = f"entity:{name}"
        node_parts.append(
            f'<g class="er-node" data-kind="entity" data-id="{_esc(ent_id)}" data-shape="rect" '
            f'data-cx="{x:.1f}" data-cy="{y:.1f}" data-hw="{hw:.1f}" data-hh="{ENTITY_HH:.1f}">'
            f'<rect x="{x - hw:.1f}" y="{y - ENTITY_HH:.1f}" '
            f'width="{hw * 2:.1f}" height="{ENTITY_HH * 2:.1f}" '
            f'fill="#fff" stroke="#000" stroke-width="1.5"/>'
            f'<text x="{x:.1f}" y="{y + 5:.1f}" text-anchor="middle" '
            f'font-family="{FONT_CN}" font-size="13" font-weight="600">'
            f"{_esc(label)}</text>"
            f"</g>"
        )

        attrs = _attrs_for(t)
        m = len(attrs)
        if m == 0:
            continue
        radii = [_attr_rx(c.get("label") or c["name"]) for c in attrs]
        pitch = (max(radii) * 2 + 18.0) if radii else 80.0
        for ai, col in enumerate(attrs):
            alabel = col.get("label") or col["name"]
            rx = radii[ai]
            ax, ay = attr_row_center(
                ai, m, x, y, rx, below=ENTITY_HH, pitch=pitch
            )
            attr_id = f"attr:{name}.{col['name']}"
            p0 = _rect_edge(x, y, ax, ay, hw, ENTITY_HH)
            p1 = _ellipse_edge(ax, ay, rx, ATTR_RH, x, y)
            edge_parts.append(
                f'<line class="er-edge" data-from="{_esc(ent_id)}" data-to="{_esc(attr_id)}" '
                f'x1="{p0[0]:.1f}" y1="{p0[1]:.1f}" x2="{p1[0]:.1f}" y2="{p1[1]:.1f}" '
                f'stroke="#000" stroke-width="0.8" fill="none"/>'
            )
            tw = min(rx * 1.7, _text_w(alabel, 10))
            deco = ""
            if col.get("pk"):
                deco = (
                    f'<line x1="{ax - tw / 2:.1f}" y1="{ay + 8:.1f}" '
                    f'x2="{ax + tw / 2:.1f}" y2="{ay + 8:.1f}" stroke="#000" stroke-width="1"/>'
                )
            # 实体属性图不含外键，不再画 FK 波浪线
            node_parts.append(
                f'<g class="er-node" data-kind="attr" data-id="{_esc(attr_id)}" '
                f'data-parent="{_esc(ent_id)}" data-shape="ellipse" '
                f'data-cx="{ax:.1f}" data-cy="{ay:.1f}" data-rx="{rx:.1f}" data-ry="{ATTR_RH:.1f}">'
                f'<ellipse cx="{ax:.1f}" cy="{ay:.1f}" rx="{rx:.1f}" ry="{ATTR_RH:.1f}" '
                f'fill="#fff" stroke="#000" stroke-width="1"/>'
                f'<text x="{ax:.1f}" y="{ay + 4:.1f}" text-anchor="middle" '
                f'font-family="{FONT_CN}" font-size="10">{_esc(alabel)}</text>'
                f"{deco}</g>"
            )

    # 画布兜底：把连线/菱形/基数标签也算进边界，外侧母线不能跑出画布
    bx_lo: list[float] = []
    bx_hi: list[float] = []
    by_lo: list[float] = []
    by_hi: list[float] = []
    for nm, (x, y) in entity_pos.items():
        hw = entity_hw.get(nm, 40.0)
        bx_lo.append(x - hw)
        bx_hi.append(x + hw)
        by_lo.append(y - ENTITY_HH)
        by_hi.append(y + ENTITY_HH)
    for rec in records:
        for key in ("chain_l", "chain_r"):
            chn = rec.get(key) or []
            for p in chn:  # type: ignore[union-attr]
                bx_lo.append(float(p[0]))
                bx_hi.append(float(p[0]))
                by_lo.append(float(p[1]))
                by_hi.append(float(p[1]))
        if rec.get("e1") is not None:
            for pt in (rec["e1"], rec["d1"], rec["d2"], rec["e2"]):  # type: ignore[union-attr]
                bx_lo.append(float(pt[0]))
                bx_hi.append(float(pt[0]))
                by_lo.append(float(pt[1]))
                by_hi.append(float(pt[1]))
        mx_, my_ = float(rec["mx"]), float(rec["my"])  # type: ignore[arg-type]
        dw_, dh_ = float(rec["dw"]), float(rec["dh"])  # type: ignore[arg-type]
        bx_lo.append(mx_ - dw_)
        bx_hi.append(mx_ + dw_)
        by_lo.append(my_ - dh_)
        by_hi.append(my_ + dh_)
        for ck in ("c1", "c2"):
            cp = rec[ck]  # type: ignore[index]
            bx_lo.append(float(cp[0]) - 9.0)
            bx_hi.append(float(cp[0]) + 9.0)
            by_lo.append(float(cp[1]) - 9.0)
            by_hi.append(float(cp[1]) + 9.0)
    if bx_lo:
        vx = min(0.0, min(bx_lo) - 10.0)
        vy = min(0.0, min(by_lo) - 10.0)
        vw = int(max(float(w), max(bx_hi) + 10.0) - vx)
        vh = int(max(float(h), max(by_hi) + 10.0) - vy)
    else:
        vx, vy, vw, vh = 0.0, 0.0, w, h

    parts = (
        ['<g class="er-edges">']
        + edge_parts
        + card_parts
        + ["</g>"]
        + ['<g class="er-nodes">']
        + node_parts
        + ["</g>"]
    )
    return _svg_wrap(vw, vh, "\n".join(parts), vx=vx, vy=vy)


def _svg_wrap(w: int, h: int, inner: str, *, vx: float = 0.0, vy: float = 0.0) -> str:
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="{vx:.1f} {vy:.1f} {w} {h}">\n'
        f'<rect class="er-paper" x="{vx:.1f}" y="{vy:.1f}" width="{w}" height="{h}" fill="#fff"/>\n'
        f"{inner}\n</svg>\n"
    )





