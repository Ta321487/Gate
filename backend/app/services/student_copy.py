"""出包后清洗学生可见工厂腔：emit schema scrub + Vue + 工厂注记注释。"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from app.bake.domain_schema import (
    refresh_polluted_js_from_baseline,
    refresh_polluted_vue_from_baseline,
)
from app.bake.engine_islands import emit_schema_to_workspace
from app.bake.gates.evaluate import evaluate_domain_gates
from app.bake.pack_prune import close_student_pack_before_gates
from app.models import Project
from app.services import projects as project_svc


def prepare_student_copy_scrub(ws: Path, spec: dict[str, Any]) -> dict[str, Any]:
    """洗盘并重算门禁。不碰 ORM，可放进子进程。"""
    from pathlib import Path as _Path

    ws = _Path(ws)
    spec = dict(spec or {})
    # 壳件裁剪认 shell_nav_style；工作区 spec.json 常比 ORM 更全
    disk_spec = ws / "spec.json"
    if disk_spec.is_file():
        try:
            loaded_spec = json.loads(disk_spec.read_text(encoding="utf-8"))
            if isinstance(loaded_spec, dict) and loaded_spec:
                for key in ("shell_nav_style", "domain", "title", "card_voice", "domain_group"):
                    if not spec.get(key) and loaded_spec.get(key):
                        spec[key] = loaded_spec[key]
        except Exception:  # noqa: BLE001
            pass
    disk = ws / "domain.schema.json"
    if disk.is_file():
        try:
            loaded = json.loads(disk.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and loaded:
                spec = {**spec, "schema": loaded}
        except Exception:  # noqa: BLE001
            pass

    written = emit_schema_to_workspace(ws, spec)
    written.extend(refresh_polluted_vue_from_baseline(ws))
    # utils/*.js 展示字面量（旁路/不对接…）——只 scrub Vue 会漏 p3copy
    written.extend(refresh_polluted_js_from_baseline(ws))
    # 回拷后可能带回未挂岛源码 / 工厂注记 / 壳件——唯一收口（prune + 伴文件后再 scrub）
    prune_stats = close_student_pack_before_gates(ws, spec)
    notes = list(prune_stats.get("notes_scrubbed") or [])
    chrome = [
        d
        for d in (prune_stats.get("deleted") or [])
        if "PortalSideRail" in str(d)
    ]
    written.extend(notes)
    written.extend(chrome)
    cleaned = json.loads(disk.read_text(encoding="utf-8")) if disk.is_file() else dict(
        spec.get("schema") or {}
    )
    new_spec = {**spec, "schema": copy.deepcopy(cleaned)}
    # 以洗后实盘为准重算；不要沿用旧 gates 详情
    fresh = evaluate_domain_gates(ws, new_spec)
    gates = {k: copy.deepcopy(v) for k, v in fresh.items() if k != "checklist"}
    copy_gate = gates.get("p3copy") or {}
    sem_gate = gates.get("p3s") or {}
    lean_gate = gates.get("p3lean") or {}
    return {
        "spec": new_spec,
        "checklist": list(fresh.get("checklist") or []),
        "gates": gates,
        "written": written[:40],
        "copy_ok": bool(copy_gate.get("ok")),
        "copy_desc": str(copy_gate.get("desc") or ""),
        "hits": list((copy_gate.get("detail") or {}).get("hits") or [])[:12],
        "semantic_ok": bool(sem_gate.get("ok", True)),
        "semantic_desc": str(sem_gate.get("desc") or ""),
        "demo_hits": list((sem_gate.get("detail") or {}).get("demo_hits") or [])[:8],
        "lean_ok": bool(lean_gate.get("ok", True)),
        "lean_desc": str(lean_gate.get("desc") or ""),
        "notes_scrubbed": notes[:20],
        "chrome_pruned": chrome[:10],
    }


def apply_student_copy_scrub(project: Project, prepared: dict[str, Any]) -> dict[str, Any]:
    """把子进程洗完的 spec/门禁写回项目行。"""
    project.spec = prepared.get("spec") if isinstance(prepared.get("spec"), dict) else {}
    project_svc.touch_json_fields(project, "spec")
    project.checklist = list(prepared.get("checklist") or [])
    project.gates = prepared.get("gates") if isinstance(prepared.get("gates"), dict) else {}
    project_svc.touch_json_fields(project, "checklist", "gates")
    if project.zip_path:
        project.zip_ready = False
    downloadable = project_svc.gates_allow_delivery(project.gates)
    out = {k: v for k, v in prepared.items() if k not in ("spec", "checklist", "gates")}
    out["zip_ready"] = bool(project.zip_ready and downloadable)
    out["download_blocked_reason"] = project_svc.delivery_block_reason(project)
    return out


def scrub_project_student_copy(project: Project) -> dict[str, Any]:
    """emit（schema scrub）+ Vue 清洗 + 抹工厂注记 + 补裁壳件；重算门禁。

    点按钮后须能过 p3copy / p3lean（注记与 PortalSideRail 壳件），不必为此重 bake。
    """
    ws, reason = project_svc.workspace_or_reason(project)
    if reason or ws is None:
        raise ValueError(reason or "无工作区")
    prepared = prepare_student_copy_scrub(ws, dict(project.spec or {}))
    return apply_student_copy_scrub(project, prepared)
