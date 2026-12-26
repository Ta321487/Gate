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


def _login_has_db(messages: list[dict[str, Any]]) -> bool:
    for m in messages:
        if not isinstance(m, dict):
            continue
        if str(m.get("phase") or "") != "login":
            continue
        if str(m.get("from") or "") == "controller" and str(m.get("to") or "") == "db":
            return True
    return False


def _is_user_gesture(text: str) -> bool:
    """只判「页面 → 控制器」这一句。词在表 factory_activity_lane_word。

    角色点进页面的句子不经过这里，一律在用户泳道。
    """
    t = str(text or "").strip()
    if not t:
        return False
    from app.services.activity_lane_words import grouped

    words = grouped()
    if t.startswith(words["system"]):
        return False
    if any(k in t for k in words["user"]):
        return True
    return t.startswith("确认") and any(x in t for x in words["confirm"])


# 动作 → 判断句。每张活动图的写库菱形都走这里，不按菜单名各写一句。
_WRITE_QUESTIONS = (
    ("添加", "判断是否添加成功"),
    ("新增", "判断是否添加成功"),
    ("更新", "判断是否更新成功"),
    ("修改", "判断是否修改成功"),
    ("删除", "判断是否删除成功"),
    ("保存", "判断是否保存成功"),
    ("写入", "判断是否保存成功"),
)


def _write_verb_question(user: str, write: str) -> str:
    """加入购物车后写库常写成「保存购物车」，样例仍是「判断是否添加成功」。"""
    if "加入" in user and not any(v in write for v in ("更新", "修改", "删除")):
        return "判断是否添加成功"
    src = write or user
    for verb, question in _WRITE_QUESTIONS:
        if verb in src:
            return question
    return ""


def _success_question(user_text: str, write_text: str) -> str:
    """写库前的判断只带动作：判断是否更新成功。不把菜单名拼进去。"""
    user = str(user_text or "").strip()
    write = str(write_text or "").strip()
    return _write_verb_question(user, write) or "判断是否成功"


def _success_reply(text: str) -> str:
    """成功回执只留动作：返回更新成功。不把菜单名接在「返回」后面。"""
    raw = str(text or "").strip()
    if raw.startswith("返回") and "是否" not in raw and len(raw) <= 8:
        return raw
    question = _write_verb_question(raw, raw)
    if question.startswith("判断是否") and question.endswith("成功"):
        return "返回" + question[len("判断是否") :]
    if "成功" in raw:
        return "返回成功"
    return raw


def _is_db_write(text: str) -> bool:
    return any(x in (text or "") for x in ("保存", "添加", "新增", "更新", "修改", "删除", "写入"))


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
    saw_write_db = False
    pending_yes_from: str | None = None
    user_biz_ids: list[str] = []
    user_biz_text = ""
    write_reply = ""
    brief_login = not _login_has_db(messages)

    def emit_action(lane: str, text: str, phase: str) -> str | None:
        nonlocal prev, pending_yes_from, login_user_id, biz_entry_id, user_biz_text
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
        if phase == "biz" and lane == "user":
            user_biz_ids.append(nid)
            user_biz_text = t
            if biz_entry_id is None:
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
            lane = "user" if _is_user_gesture(text) else "system"
        elif frm == "controller" and to == "db" and direction == "request":
            lane = "db"
        elif frm == "controller" and to == "page" and direction == "response":
            if "成功" in text:
                lane = "system"
                out_text = write_reply or _success_reply(text)
            else:
                continue
        elif frm == "page" and to == "actor" and direction == "response":
            if phase == "login" and ("成功" in text or "登录" in text):
                # 业务图的登录只有「登录成功」。活动图补成样例：验证、查库、是否存在。
                if brief_login and login_user_id and not login_db_seen:
                    emit_action("system", "验证登录信息", "login")
                    emit_action("db", "查询用户信息", "login")
                    emit_action("system", "返回用户信息", "login")
                    emit_decision("用户是否存在", no_to=login_user_id, phase="login")
                    login_db_seen = True
                continue
            elif "成功" in text or "展示" in text:
                lane = "system"
                if "成功" in text:
                    out_text = write_reply or _success_reply(text)
                else:
                    out_text = text if "展示" in text else "返回结果"
            else:
                continue
        elif frm == "db":
            continue
        else:
            continue

        # 写库前先判断成不成功。否回到刚做的那一步重试，不把前面的查询再走一遍。是才进数据库。
        if (
            phase == "biz"
            and lane == "db"
            and _is_db_write(out_text)
            and not saw_write_db
            and kind not in BROWSE_SEQUENCE_KINDS
        ):
            saw_write_db = True
            if user_biz_ids:
                back = user_biz_ids[-1]
            else:
                back = biz_entry_id or login_user_id or start_id
            question = _success_question(user_biz_text, out_text)
            if question.startswith("判断是否"):
                write_reply = "返回" + question[len("判断是否") :]
            emit_decision(
                question,
                no_to=back,
                phase="biz",
            )

        nid = emit_action(lane, out_text, phase)
        if not nid:
            continue

        # 登录图自己带了查库时，查完再判断用户是否存在。
        if (
            phase == "login"
            and lane == "db"
            and not login_db_seen
            and login_user_id
        ):
            login_db_seen = True
            emit_decision("用户是否存在", no_to=login_user_id, phase=phase)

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


