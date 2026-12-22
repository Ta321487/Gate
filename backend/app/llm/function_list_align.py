"""任务书和开题对不上的功能名，问一次模型是不是同一个页面。

对不上的仍然留在图上。没 Key、答坏了，就保持并集，不把条目丢掉。
同一份材料的答案存在工作区，以后出图只读这份，不再问。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.bake.schema.modules import (
    compound_task_needs_two_boxes,
    function_align_payload,
    not_same_page,
    read_function_list_align,
    write_function_list_align,
)
from app.llm.client import chat, record_call
from app.llm.runtime import LlmRuntime
from app.llm.temperature import temperature_for

_SYS = (
    "你在核对同一身份下，任务书的功能说法是不是开题里已经有的页面。"
    "只返回 JSON。只把确定是同一件事的放进 links，opening 必须是该身份 opening 里的原字，可以多个。"
    "用词不一样但管的是同一件事，也要收进 links，不要因为字面不同就留成两个框。"
    "一条任务书说法对应开题里两个页面时，opening 里两个都要写，不要只写其中一个。"
    "投诉和留言不是同一个。公告和饮食、公告和健康知识不是同一个。"
    "开题没有的功能不要写进 links，它们会单独留在图上，不要挂到一个只是比较像的框上。"
    "一句话里用「与」或「和」连着两件事时，必须把两件事各自对上的开题框都写进 opening；"
    "只对上其中一个就不要写这条 link。"
    "不要新造框名，不要改身份名。"
    "输出 {\"links\":[{\"identity\":\"\",\"task\":\"\",\"opening\":[\"\"]}]}"
)


def accept_links(payload: dict[str, Any], data: dict[str, Any]) -> list[dict[str, Any]]:
    """丢掉对不上原字的对照。一句话两件事却只指了一个框的，整条丢掉。"""
    opening: dict[str, set[str]] = {}
    tasks: dict[str, set[str]] = {}
    for ident in payload.get("identities") or []:
        if not isinstance(ident, dict):
            continue
        name = str(ident.get("name") or "")
        opening[name] = {str(x) for x in (ident.get("opening") or [])}
        tasks[name] = {str(x) for x in (ident.get("task_unmatched") or [])}
    kept: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for row in data.get("links") or []:
        if not isinstance(row, dict):
            continue
        ident = str(row.get("identity") or "")
        task = str(row.get("task") or "")
        boxes = row.get("opening")
        if isinstance(boxes, str):
            boxes = [boxes]
        if ident not in tasks or task not in tasks[ident]:
            continue
        if (ident, task) in seen:
            continue
        names = [
            str(b)
            for b in (boxes or [])
            if str(b) in opening.get(ident, set()) and not not_same_page(task, str(b))
        ]
        if not names:
            continue
        if compound_task_needs_two_boxes(task) and len(names) < 2:
            continue
        seen.add((ident, task))
        kept.append({"identity": ident, "task": task, "opening": names})
    return kept


def align_cache_fresh(workspace: Path, proposal_text: str) -> bool:
    """对照缓存是否已覆盖当前材料（命中则出图路径可跳过 LLM）。"""
    payload = function_align_payload(proposal_text or "")
    if not payload.get("identities"):
        return True
    old = read_function_list_align(workspace)
    return str(old.get("sha") or "") == _sha(payload)


async def ensure_function_list_align(
    db: AsyncSession,
    rt: LlmRuntime,
    *,
    project_id: str,
    workspace: Path,
    proposal_text: str,
) -> None:
    """同一份材料只问一次。已有答案就直接返回，不再问。"""
    old = read_function_list_align(workspace)
    payload = function_align_payload(proposal_text)
    if not payload.get("identities"):
        return
    digest = _sha(payload)
    if str(old.get("sha") or "") == digest:
        return
    if not rt.configured or not rt.endpoint_chain():
        return
    from app.llm.client import budget_ok

    if not await budget_ok(db, project_id, rt):
        return
    messages = [
        {"role": "system", "content": _SYS},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
    ]
    res = await chat(
        rt,
        messages,
        json_mode=True,
        temperature=temperature_for("function_list_align"),
        timeout=120.0,
    )
    if not (res.ok and isinstance(res.data, dict)):
        return
    links = accept_links(payload, res.data or {})
    write_function_list_align(workspace, sha=digest, ok=True, links=links)
    await record_call(
        db,
        project_id=project_id,
        stage="function_list_align",
        tokens=res.tokens,
        ok=True,
        detail=f"功能清单对照 {len(links)} 条",
    )


def _sha(payload: dict[str, Any]) -> str:
    import hashlib

    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
