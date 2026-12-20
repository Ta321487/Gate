"""活动图 → 论文一段说明。

步骤只取本图用户泳道上的动作，再补图上最后一句成功结果。
不抄某年范文里的「首页挑选心仪商品 / 直接购买 / 如图4.9」。
明年学校改口吻，只改 thesis_frames.ACTIVITY_PROSE_FRAME。
"""

from __future__ import annotations

from typing import Any

from app.bake.schema.thesis_frames import ACTIVITY_PROSE_FRAME


def _topic(diagram: dict[str, Any]) -> str:
    actor = str(diagram.get("actor_label") or "").strip()
    raw = str(diagram.get("figure_title") or diagram.get("section_title") or "").strip()
    for suf in ("活动图", "序列图"):
        if raw.endswith(suf):
            raw = raw[: -len(suf)].rstrip()
    if actor and raw.startswith(actor):
        return raw or actor
    if actor and raw:
        return f"{actor}{raw}"
    return raw or actor or "本功能"


def _user_steps(diagram: dict[str, Any]) -> list[str]:
    out: list[str] = []
    for node in diagram.get("nodes") or []:
        if not isinstance(node, dict):
            continue
        if str(node.get("kind") or "") != "action":
            continue
        if str(node.get("lane") or "") != "user":
            continue
        text = str(node.get("text") or "").strip()
        if text and text not in out:
            out.append(text)
    return out


def _last_success(diagram: dict[str, Any]) -> str:
    last = ""
    for node in diagram.get("nodes") or []:
        if not isinstance(node, dict):
            continue
        if str(node.get("kind") or "") != "action":
            continue
        if str(node.get("lane") or "") == "user":
            continue
        text = str(node.get("text") or "").strip()
        if "成功" in text:
            last = text
    if last.startswith("返回"):
        last = last[len("返回") :].lstrip()
    return last


def activity_prose_from_diagram(
    diagram: dict[str, Any] | None,
    *,
    frame: dict[str, str] | None = None,
    figure: str = "",
) -> dict[str, Any]:
    diagram = diagram if isinstance(diagram, dict) else {}
    frame = dict(ACTIVITY_PROSE_FRAME if frame is None else frame)
    topic = _topic(diagram)
    steps = _user_steps(diagram)
    bits: list[str] = []
    for i, text in enumerate(steps):
        if i == 0 and "登录" in text and not text.endswith("后"):
            text = f"{text}{frame.get('after_login') or '后'}"
        bits.append(text)
    outcome = _last_success(diagram)
    if outcome and outcome not in "".join(bits):
        bits.append(outcome)
    body = str(frame.get("between") or "，").join(bits)
    lead = str(frame.get("lead") or "{topic}活动流程：").format(topic=topic, figure=figure)
    close = str(frame.get("close") or "{topic}活动图如下。").format(topic=topic, figure=figure)
    plain = f"{lead}{body}。{close}" if body else f"{lead}{close}"
    from app.bake.schema.zh_copy import squeeze_cjk_alnum_spaces

    return {
        "title": squeeze_cjk_alnum_spaces(lead),
        "topic": squeeze_cjk_alnum_spaces(topic),
        "steps": [squeeze_cjk_alnum_spaces(s) for s in bits],
        "plain": squeeze_cjk_alnum_spaces(plain),
        "source_note": "步骤来自本张活动图；句式在 thesis_frames，换年只改句式。",
    }


def attach_activity_prose(model: dict[str, Any] | None) -> dict[str, Any]:
    model = model if isinstance(model, dict) else {}
    diagrams = model.get("diagrams")
    if not isinstance(diagrams, list):
        return model
    for diagram in diagrams:
        if isinstance(diagram, dict):
            diagram["prose"] = activity_prose_from_diagram(diagram)
    return model
