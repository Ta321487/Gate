"""序列图·画出来。"""

from __future__ import annotations

from app.bake.schema.sequence_scan import (
    FONT_CN,
    _PARTICIPANTS,
    _PARTICIPANT_LABELS,
    _ensure_request_parens_display,
    _esc,
    _f,
)

# —— SVG ——
_PAD_X = 36.0
_PAD_Y = 28.0
_BOX_W = 88.0
_BOX_H = 36.0
_COL_GAP = 190.0  # 中文消息不挤在生命线之间（parked m · 序列初局疏）
_ROW_H = 40.0
_ACT_W = 10.0
_FONT = FONT_CN
_STROKE = 1.2


def _stick_figure(cx: float, top: float) -> str:
    """火柴人：头 + 躯干 + 四肢，画在角色框左侧。"""
    head_r = 5.0
    hy = top + 8
    return (
        f'<circle cx="{_f(cx)}" cy="{_f(hy)}" r="{_f(head_r)}" fill="none" stroke="#000" stroke-width="1.2"/>'
        f'<line x1="{_f(cx)}" y1="{_f(hy + head_r)}" x2="{_f(cx)}" y2="{_f(hy + 22)}" stroke="#000" stroke-width="1.2"/>'
        f'<line x1="{_f(cx - 8)}" y1="{_f(hy + 14)}" x2="{_f(cx + 8)}" y2="{_f(hy + 14)}" stroke="#000" stroke-width="1.2"/>'
        f'<line x1="{_f(cx)}" y1="{_f(hy + 22)}" x2="{_f(cx - 7)}" y2="{_f(hy + 32)}" stroke="#000" stroke-width="1.2"/>'
        f'<line x1="{_f(cx)}" y1="{_f(hy + 22)}" x2="{_f(cx + 7)}" y2="{_f(hy + 32)}" stroke="#000" stroke-width="1.2"/>'
    )


def _marker_defs() -> str:
    # 对齐示例图：空心箭头（>），非实心三角
    return (
        "<defs>"
        '<marker id="seq-solid" viewBox="0 0 12 10" refX="11" refY="5" '
        'markerWidth="9" markerHeight="8" orient="auto" markerUnits="strokeWidth">'
        '<path d="M0,0 L10,5 L0,10" fill="none" stroke="#000" stroke-width="1.2"/>'
        "</marker>"
        '<marker id="seq-dash" viewBox="0 0 12 10" refX="11" refY="5" '
        'markerWidth="9" markerHeight="8" orient="auto" markerUnits="strokeWidth">'
        '<path d="M0,0 L10,5 L0,10" fill="none" stroke="#000" stroke-width="1.2"/>'
        "</marker>"
        "</defs>"
    )


def _activation_spans(
    messages: list[dict[str, Any]],
    participant: str,
) -> list[tuple[str, int, int]]:
    """按 phase 收集该参与者涉及消息的起止下标（含），用于变长激活条。"""
    spans: list[tuple[str, int, int]] = []
    cur_phase = ""
    start = -1
    end = -1
    for i, m in enumerate(messages):
        involved = m.get("from") == participant or m.get("to") == participant
        phase = str(m.get("phase") or "")
        if involved:
            if start < 0 or phase != cur_phase:
                if start >= 0:
                    spans.append((cur_phase, start, end))
                cur_phase = phase
                start = i
                end = i
            else:
                end = i
        else:
            if start >= 0 and phase != cur_phase:
                spans.append((cur_phase, start, end))
                start = -1
                end = -1
                cur_phase = ""
    if start >= 0:
        spans.append((cur_phase, start, end))
    return spans


def render_sequence_svg(diagram: dict[str, Any] | None) -> str:
    if not diagram or not isinstance(diagram.get("messages"), list):
        body = f'<text x="24" y="40" font-family="{_FONT}">暂无序列图</text>'
        return (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f'<svg xmlns="http://www.w3.org/2000/svg" width="320" height="80" viewBox="0 0 320 80">{body}</svg>'
        )

    participants = diagram.get("participants") or []
    labels = []
    for p in _PARTICIPANTS:
        found = next((x for x in participants if isinstance(x, dict) and x.get("id") == p), None)
        if p == "actor":
            labels.append(str((found or {}).get("label") or diagram.get("actor_label") or "角色"))
        else:
            labels.append(_PARTICIPANT_LABELS[p])

    messages = [m for m in diagram["messages"] if isinstance(m, dict)]
    n = max(1, len(messages))
    stick_w = 0.0  # 火柴人画在角色框正上方，不占左右边距
    origin_x = _PAD_X + stick_w
    xs = [origin_x + i * (_BOX_W + _COL_GAP) + _BOX_W / 2 for i in range(4)]
    box_x = [origin_x + i * (_BOX_W + _COL_GAP) for i in range(4)]

    # 图内不画标题：图注写 Word（与 E-R/类图/模块图/活动图同一口径）
    y_box = _PAD_Y + 38.0  # 顶部留出火柴人的位置（样例：角色小人立在「用户」框上方）
    life_top = y_box + _BOX_H
    msg_y0 = life_top + 28.0
    life_bot = msg_y0 + n * _ROW_H + 24.0

    total_w = origin_x + 4 * _BOX_W + 3 * _COL_GAP + _PAD_X
    total_h = life_bot + _PAD_Y

    parts: list[str] = [_marker_defs()]
    # 火柴人（角色框正上方，与样例一致）
    parts.append(_stick_figure(xs[0], y_box - 38.0))

    for i, lab in enumerate(labels):
        parts.append(
            f'<rect x="{_f(box_x[i])}" y="{_f(y_box)}" width="{_f(_BOX_W)}" height="{_f(_BOX_H)}" '
            f'fill="#fff" stroke="#000" stroke-width="{_STROKE}"/>'
            f'<text x="{_f(xs[i])}" y="{_f(y_box + _BOX_H / 2 + 5)}" text-anchor="middle" '
            f'font-size="13" font-family="{_FONT}" fill="#000">{_esc(lab)}</text>'
        )
        parts.append(
            f'<line x1="{_f(xs[i])}" y1="{_f(life_top)}" x2="{_f(xs[i])}" y2="{_f(life_bot)}" '
            f'stroke="#000" stroke-width="1" stroke-dasharray="4 3"/>'
        )

    idx = {p: i for i, p in enumerate(_PARTICIPANTS)}

    # 变长激活条
    for pi, pid in enumerate(_PARTICIPANTS):
        for _phase, a, b in _activation_spans(messages, pid):
            y1 = msg_y0 + a * _ROW_H - 8
            y2 = msg_y0 + b * _ROW_H + 8
            h = max(14.0, y2 - y1)
            parts.append(
                f'<rect x="{_f(xs[pi] - _ACT_W / 2)}" y="{_f(y1)}" width="{_f(_ACT_W)}" height="{_f(h)}" '
                f'fill="#fff" stroke="#000" stroke-width="1"/>'
            )

    for m in messages:
        seq = int(m.get("seq") or 0)
        frm = str(m.get("from") or "")
        to = str(m.get("to") or "")
        direction = str(m.get("dir") or "request")
        is_req = direction in ("request", "self")
        raw_text = str(m.get("text") or "")
        body = _ensure_request_parens_display(raw_text, is_request=is_req)
        label = f"{seq}.{body}"
        yi = max(0, seq - 1)
        y = msg_y0 + yi * _ROW_H
        fi = idx.get(frm, 0)
        ti = idx.get(to, 0)

        if direction == "self" or frm == to:
            # 自调用：直角回路（右→下→左回激活条），空心箭头；对齐示例非贝塞尔
            x0 = xs[fi] + _ACT_W / 2
            x1 = x0 + 28.0
            y0 = y - 8.0
            y1 = y + 10.0
            parts.append(
                f'<polyline points="{_f(x0)},{_f(y0)} {_f(x1)},{_f(y0)} {_f(x1)},{_f(y1)} {_f(x0)},{_f(y1)}" '
                f'fill="none" stroke="#000" stroke-width="1.2" marker-end="url(#seq-solid)"/>'
            )
            parts.append(
                f'<text x="{_f(x1 + 6)}" y="{_f((y0 + y1) / 2 + 4)}" text-anchor="start" '
                f'font-size="11" font-family="{_FONT}" fill="#000">{_esc(label)}</text>'
            )
            continue

        x1, x2 = xs[fi], xs[ti]
        # 箭头避开激活条边缘
        if x2 > x1:
            x1a, x2a = x1 + _ACT_W / 2 + 1, x2 - _ACT_W / 2 - 1
        else:
            x1a, x2a = x1 - _ACT_W / 2 - 1, x2 + _ACT_W / 2 + 1
        if is_req:
            parts.append(
                f'<line x1="{_f(x1a)}" y1="{_f(y)}" x2="{_f(x2a)}" y2="{_f(y)}" '
                f'stroke="#000" stroke-width="1.2" marker-end="url(#seq-solid)"/>'
            )
        else:
            parts.append(
                f'<line x1="{_f(x1a)}" y1="{_f(y)}" x2="{_f(x2a)}" y2="{_f(y)}" '
                f'stroke="#000" stroke-width="1.2" stroke-dasharray="5 3" marker-end="url(#seq-dash)"/>'
            )
        mid = (x1a + x2a) / 2
        parts.append(
            f'<text x="{_f(mid)}" y="{_f(y - 5)}" text-anchor="middle" '
            f'font-size="11" font-family="{_FONT}" fill="#000">{_esc(label)}</text>'
        )

    inner = "".join(parts)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(total_w)}" height="{int(total_h)}" '
        f'viewBox="0 0 {_f(total_w)} {_f(total_h)}" data-figure="sequence">'
        f"{inner}</svg>"
    )
