"""论文「系统活动图」：固定 3 张，三泳道（用户 / 控制器 / 数据库）。

真源与候选与序列图同源：domain.schema.json + bake 包 Controller/Vue。
流程操作与同 ids 序列图一致（复用 build_diagram_messages），仅改画法。
禁止：kind 中文句库、示例「自习室」题材、菱形框内写判断条件、序列图生命线/激活条。
"""

from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any, Iterable

from app.bake.schema.diagram_style import FONT_CN
from app.bake.schema.diagram_svg_util import fmt1, svg_esc
from app.bake.schema.sequence import (
    BROWSE_SEQUENCE_KINDS,
    SEQUENCE_COUNT,
    _collapse_dup_zh,
    _leaks_code_ident,
    _read_json,
    _short_role,
    _validate_selection,
    build_diagram_messages,
    candidate_id,
    default_sequence_selection,
    list_sequence_candidates,
    parse_selection_ids,
)

_esc = svg_esc
_f = fmt1

ACTIVITY_COUNT = SEQUENCE_COUNT

_SWIMLANES = (
    {"id": "user", "label": "用户"},
    {"id": "system", "label": "控制器"},
    {"id": "db", "label": "数据库"},
)

_FONT = FONT_CN
_STROKE = 1.2




def _clean_text(text: str) -> str:
    t = _collapse_dup_zh(str(text or "").strip().rstrip("()（）"))
    if _leaks_code_ident(t):
        return ""
    return t


def _node(
    *,
    nid: str,
    kind: str,
    lane: str,
    text: str = "",
    phase: str = "",
) -> dict[str, Any]:
    return {
        "id": nid,
        "kind": kind,  # start | end | action | decision
        "lane": lane,  # user | system | db
        "text": text,
        "phase": phase,
    }


def _edge(
    *,
    frm: str,
    to: str,
    guard: str = "",
) -> dict[str, Any]:
    return {"from": frm, "to": to, "guard": guard}


def _messages_to_activity(
    messages: list[dict[str, Any]],
    *,
    phases: list[str],
    kind: str = "",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """序列消息 → 活动节点/边；插入判断菱形，条件只挂在边上。"""
    del phases  # 相位从各 message.phase 读取
    kind = str(kind or "")
    nodes: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    nseq = 0

    def next_id(prefix: str) -> str:
        nonlocal nseq
        nseq += 1
        return f"{prefix}{nseq}"

    def link(frm: str, to: str, guard: str = "") -> None:
        edges.append(_edge(frm=frm, to=to, guard=guard))

    start_id = next_id("n")
    nodes.append(_node(nid=start_id, kind="start", lane="user", phase=""))
    prev = start_id
    login_user_id: str | None = None
    biz_entry_id: str | None = None
    login_db_seen = False
    biz_db_read_seen = False
    saw_write_db = False
    pending_yes_from: str | None = None

    def emit_action(lane: str, text: str, phase: str) -> str | None:
        nonlocal prev, pending_yes_from, login_user_id, biz_entry_id
        t = _clean_text(text)
        if not t:
            return None
        # 同一句回执在相邻两次「返回」上会重复（控制器→页面→角色），样例只画一步：
        # 与上一个动作同文案同泳道则合并，边不再新增。
        if not pending_yes_from and prev:
            last = nodes[-1] if nodes else {}
            if (
                str(last.get("kind") or "") == "action"
                and _clean_text(str(last.get("text") or "")) == t
                and str(last.get("lane") or "") == lane
            ):
                return str(last["id"])
        nid = next_id("n")
        nodes.append(_node(nid=nid, kind="action", lane=lane, text=t, phase=phase))
        if pending_yes_from:
            link(pending_yes_from, nid, guard="是")
            pending_yes_from = None
        else:
            link(prev, nid)
        prev = nid
        if phase == "login" and lane == "user" and login_user_id is None:
            login_user_id = nid
        if phase == "biz" and lane == "user" and biz_entry_id is None:
            biz_entry_id = nid
        return nid

    def emit_decision(question: str, *, no_to: str | None, phase: str) -> None:
        nonlocal prev, pending_yes_from
        nid = next_id("n")
        nodes.append(
            {
                "id": nid,
                "kind": "decision",
                "lane": "system",
                "text": "",
                "phase": phase,
                "decision_of": question,
            }
        )
        link(prev, nid)
        if no_to:
            link(nid, no_to, guard="否")
        pending_yes_from = nid
        prev = nid

    for m in messages:
        if not isinstance(m, dict):
            continue
        frm = str(m.get("from") or "")
        to = str(m.get("to") or "")
        direction = str(m.get("dir") or "")
        phase = str(m.get("phase") or "")
        text = str(m.get("text") or "")

        lane: str | None = None
        out_text = text

        if direction == "self" and frm == "page":
            lane = "user"
        elif frm == "actor" and to == "page" and direction == "request":
            lane = "user"
        elif frm == "page" and to == "controller" and direction == "request":
            lane = "system"
        elif frm == "controller" and to == "db" and direction == "request":
            lane = "db"
        elif frm == "controller" and to == "page" and direction == "response":
            if "成功" in text:
                lane = "system"
                if not text.startswith("返回"):
                    out_text = f"返回{text}" if text else "返回成功"
            else:
                continue
        elif frm == "page" and to == "actor" and direction == "response":
            if phase == "login" and ("成功" in text or "登录" in text):
                lane = "user"
                out_text = text or "登录成功"
            elif "成功" in text or "展示" in text:
                lane = "system"
                out_text = text if "成功" in text or "展示" in text else "返回结果"
                if "成功" in out_text and not out_text.startswith("返回"):
                    out_text = "返回数据保存成功" if "保存" in text or "数据" in text else f"返回{out_text}"
            else:
                continue
        elif frm == "db":
            continue
        else:
            continue

        nid = emit_action(lane, out_text, phase)
        if not nid:
            continue

        # 登录：查库后判断用户是否存在
        if (
            phase == "login"
            and lane == "db"
            and not login_db_seen
            and login_user_id
        ):
            login_db_seen = True
            emit_decision("用户是否存在", no_to=login_user_id, phase=phase)

        # 写路径读库后才判断「信息是否存在」；纯浏览（收藏/档案列表等）不插回环
        if (
            phase == "biz"
            and lane == "db"
            and not biz_db_read_seen
            and not saw_write_db
            and kind not in BROWSE_SEQUENCE_KINDS
            and ("查询" in (out_text or "") or "获取" in (out_text or ""))
        ):
            biz_db_read_seen = True
            back = biz_entry_id or login_user_id or start_id
            emit_decision("信息是否存在", no_to=back, phase=phase)

        if phase == "biz" and lane == "db" and any(
            x in (out_text or "") for x in ("保存", "添加", "新增", "更新", "删除", "写入")
        ):
            saw_write_db = True

    end_id = next_id("n")
    nodes.append(_node(nid=end_id, kind="end", lane="user", phase=""))
    if pending_yes_from:
        link(pending_yes_from, end_id, guard="是")
    else:
        link(prev, end_id)

    return nodes, edges


def build_activity_diagram(
    case: dict[str, Any],
    schema: dict[str, Any],
    workspace: Path | None,
    *,
    index: int,
) -> dict[str, Any]:
    side = str(case.get("side") or "user")
    actor = _short_role(str(case.get("actor") or ""), side=side)
    name = str(case.get("name") or case.get("label") or "功能").strip()
    kind = str(case.get("kind") or "")
    messages, phases = build_diagram_messages(case, schema, workspace)
    nodes, edges = _messages_to_activity(messages, phases=phases, kind=kind)
    try:
        from app.services.diagram_titles import resolve_figure_title

        fig_title = resolve_figure_title(
            "activity",
            domain=str(schema.get("domain") or ""),
            name=name,
        )
    except Exception:  # noqa: BLE001
        fig_title = f"{name}活动图"
    return {
        "id": candidate_id(case),
        "index": index,
        "figure_title": fig_title,
        "kind": kind,
        "menu_key": str(case.get("menu_key") or ""),
        "side": side,
        "actor_label": actor,
        "swimlanes": [dict(x) for x in _SWIMLANES],
        "nodes": nodes,
        "edges": edges,
        "phases": phases,
    }


def activity_model(
    schema: dict[str, Any],
    workspace: Path | None = None,
    *,
    proposal_text: str = "",
    selection: list[str] | None = None,
    title_fallback: str = "管理系统",
) -> dict[str, Any]:
    from app.bake.schema.testcases import _app_title

    from app.bake.schema.sequence import selection_from_function_figure

    candidates = list_sequence_candidates(schema, proposal_text=proposal_text)
    figure_titles: dict[str, str] = {}
    if selection is None:
        bound = selection_from_function_figure(
            schema, proposal_text, candidates, workspace
        )
        if bound is not None:
            selected, candidates, figure_titles = bound
        else:
            selected = default_sequence_selection(candidates)
    else:
        try:
            selected = _validate_selection(selection, candidates)
        except ValueError as e:
            raise ValueError(str(e).replace("序列图", "活动图")) from e

    by_id = {c["id"]: c for c in candidates}
    diagrams: list[dict[str, Any]] = []
    for i, sid in enumerate(selected):
        diagram = build_activity_diagram(by_id[sid], schema, workspace, index=i)
        exact = figure_titles.get(sid)
        if exact:
            diagram["figure_title"] = exact
            diagram["section_title"] = exact
        diagrams.append(diagram)

    title = _app_title(schema, title_fallback)
    from app.bake.schema.activity_prose import attach_activity_prose
    from app.bake.schema.zh_copy import delivery_system_noun

    model = {
        "title": title,
        "figure_title": f"{delivery_system_noun(title)}活动图",
        "candidates": candidates,
        "selected": selected,
        "diagrams": diagrams,
        "source_note": (
            "功能与勾选 id 与系统序列图同源（交付 menus）；"
            "步骤文案取自 bake 包 Controller/页面/交付中文名；"
            "三泳道：用户 / 控制器 / 数据库；判断条件写在菱形外侧箭头上。"
        ),
        "rules_zh": [
            "恰好 3 张核心功能活动图，可与序列图勾选同一组交付功能",
            "三泳道：用户（操作）、控制器（处理/判断）、数据库（存取），与序列图四槽位同名",
            "开始实心点；圆角矩形为动词任务；菱形为判断（框内无字，条件写在菱形外侧；是/否标在出边旁）；结束为实心点外套圆",
            "连线一律直角折线",
            "判断「是/否」标在出边旁，不写进菱形",
            "图内不画标题（图注写 Word，与 E-R/类图/模块图同口径）",
        ],
    }
    return attach_activity_prose(model)


def load_activity_model(
    workspace: Path,
    *,
    proposal_text: str = "",
    selection: list[str] | None = None,
    title_fallback: str = "管理系统",
) -> dict[str, Any] | None:
    schema = _read_json(workspace / "domain.schema.json")
    if not schema:
        return None
    spec = _read_json(workspace / "spec.json") or {}
    fb = str(spec.get("title") or "").strip() or title_fallback
    sel = selection
    if sel is None:
        try:
            from app.bake.overrides import resolve_diagram_selection

            sel = resolve_diagram_selection(workspace, "activity")
        except Exception:  # noqa: BLE001
            sel = None
    try:
        model = activity_model(
            schema,
            workspace,
            proposal_text=proposal_text,
            selection=sel,
            title_fallback=fb,
        )
    except ValueError:
        model = activity_model(
            schema,
            workspace,
            proposal_text=proposal_text,
            selection=None,
            title_fallback=fb,
        )
    try:
        from app.bake.overrides import (
            apply_activity_label_overrides,
            override_labels_map,
        )

        model = apply_activity_label_overrides(
            model, override_labels_map(workspace, "activity")
        )
    except Exception:  # noqa: BLE001
        pass
    from app.bake.schema.activity_prose import attach_activity_prose

    return attach_activity_prose(model)


