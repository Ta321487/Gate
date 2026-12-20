"""用例描述·写成表。"""

from __future__ import annotations

from app.bake.schema.usecase_desc_cases import (
    DEFAULT_DESC_COUNT,
    DEFAULT_TABLE_START,
    _app_title,
    _next_table_no,
    _read_json,
    build_usecase_description_candidates,
    normalize_desc_count,
    normalize_table_start,
    select_usecase_descriptions,
)

def render_usecase_description_markdown(
    *,
    title: str,
    cases: list[dict[str, Any]],
    table_start: str = DEFAULT_TABLE_START,
) -> str:
    names = [str(c.get("name") or "") for c in cases]
    from app.bake.schema.thesis_frames import (
        usecase_desc_heading,
        usecase_desc_lead,
        usecase_desc_scope_line,
        usecase_desc_table_title,
    )

    lines = [
        usecase_desc_heading(title),
        "",
        usecase_desc_scope_line(names),
        "",
    ]
    for i, c in enumerate(cases):
        tno = _next_table_no(table_start, i)
        name = str(c.get("name") or "")
        actor = str(c.get("actor") or "")
        summary = str(c.get("summary") or "")
        flow = c.get("flow") or []
        # Markdown 表格内多行仍用 <br>（GFM）；贴 Word 走前端 htmlForWord 段落换行，禁止软回车
        from app.bake.schema.zh_copy import squeeze_cjk_alnum_spaces

        flow_text = "<br>\n".join(
            f"{idx}. {step}" for idx, step in enumerate(flow, 1)
        )
        cap = squeeze_cjk_alnum_spaces(usecase_desc_lead(i + 1, name, tno))
        title = squeeze_cjk_alnum_spaces(usecase_desc_table_title(tno, name))
        lines.extend(
            [
                cap,
                "",
                title,
                "",
                "| 项目 | 内容 |",
                "| --- | --- |",
                f"| 用例名称 | {name.replace('|', '\\|')} |",
                f"| 执行者 | {actor.replace('|', '\\|')} |",
                f"| 简要说明 | {summary.replace('|', '\\|')} |",
                f"| 基本事件流 | {flow_text.replace('|', '\\|')} |",
                "",
            ]
        )
    return "\n".join(lines)


def _candidate_stable_id(c: dict[str, Any]) -> str:
    from app.bake.schema.sequence import candidate_id

    return candidate_id(c)


def _pick_usecase_desc_by_ids(
    candidates: list[dict[str, Any]], ids: list[str], *, count: int
) -> list[dict[str, Any]] | None:
    """按稳定 id 勾选；非法/不足则 None（回落默认挑选）。"""
    by_id = {_candidate_stable_id(c): c for c in candidates if isinstance(c, dict)}
    picked: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw in ids:
        sid = str(raw or "").strip()
        if not sid or sid in seen:
            continue
        if sid not in by_id:
            return None
        seen.add(sid)
        picked.append(by_id[sid])
        if len(picked) >= count:
            break
    return picked if picked else None


def _cases_from_figure(
    schema: dict[str, Any],
    proposal_text: str,
    candidates: list[dict[str, Any]],
    count: int,
) -> list[dict[str, Any]] | None:
    """有功能清单时，默认席按功能图模块名和顺序，不按菜单分。"""
    if not (proposal_text or "").strip():
        return None
    from app.bake.schema.module_figure import module_model
    from app.bake.schema.module_figure_tree import (
        _sequence_shell_label,
        is_login_module_label,
    )

    model = module_model(schema, proposal_text=proposal_text, expand_details=False)
    rows = model.get("figure_modules") or []
    if not rows:
        return None
    by_name = {
        str(c.get("name") or ""): c
        for c in candidates
        if isinstance(c, dict) and str(c.get("name") or "")
    }
    picked: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        name = str(row.get("name") or "").strip()
        if not name or name in seen:
            continue
        if is_login_module_label(name) or _sequence_shell_label(name):
            continue
        seen.add(name)
        ident = str(row.get("identity") or "").strip()
        hit = by_name.get(name)
        if hit:
            case = dict(hit)
            case["name"] = name
            case["source"] = "function_figure"
        else:
            case = {
                "name": name,
                "actor": ident or "用户",
                "summary": f"{ident or '用户'}完成{name}。",
                "flow": [f"打开{name}。", f"完成{name}后提示成功。"],
                "menu_key": f"figure:{name}",
                "side": "user",
                "kind": "figure",
                "source": "function_figure",
                "label": name,
                "score": 0,
            }
        picked.append(case)
        if len(picked) >= count:
            break
    return picked or None


def usecase_description_model(
    schema: dict[str, Any] | None,
    *,
    proposal_text: str = "",
    count: int = DEFAULT_DESC_COUNT,
    table_start: str = DEFAULT_TABLE_START,
    title_fallback: str = "管理系统",
    selection: list[str] | None = None,
) -> dict[str, Any]:
    schema = schema if isinstance(schema, dict) else {}
    title = _app_title(schema, title_fallback)
    n = normalize_desc_count(count)
    tstart = normalize_table_start(table_start)
    candidates = build_usecase_description_candidates(
        schema, proposal_text=proposal_text
    )
    selected: list[dict[str, Any]] | None = None
    if selection:
        selected = _pick_usecase_desc_by_ids(candidates, selection, count=n)
    if not selected:
        selected = _cases_from_figure(schema, proposal_text, candidates, n)
    if not selected:
        selected = select_usecase_descriptions(candidates, count=n)
    from app.bake.schema.zh_copy import squeeze_cjk_alnum_spaces

    cases_out: list[dict[str, Any]] = []
    for i, c in enumerate(selected):
        cases_out.append(
            {
                "id": f"UCD-{i + 1:03d}",
                "stable_id": _candidate_stable_id(c),
                "table_no": _next_table_no(tstart, i),
                "name": squeeze_cjk_alnum_spaces(str(c["name"] or "")),
                "actor": squeeze_cjk_alnum_spaces(str(c["actor"] or "")),
                "summary": squeeze_cjk_alnum_spaces(str(c["summary"] or "")),
                "flow": [
                    squeeze_cjk_alnum_spaces(str(s))
                    for s in (c.get("flow") or [])
                ],
                "menu_key": c.get("menu_key"),
                "side": c.get("side"),
                "kind": c.get("kind"),
                "source": c.get("source"),
                "score": c.get("score"),
            }
        )
    names = [c["name"] for c in cases_out]
    from app.bake.schema.thesis_frames import usecase_desc_intro

    intro = squeeze_cjk_alnum_spaces(usecase_desc_intro(names))
    from_figure = any(str(c.get("source") or "") == "function_figure" for c in selected)
    source_note = (
        "默认四席按功能结构图的模块名和顺序，不另按菜单挑"
        if from_figure
        else (
            "由交付 menus/roles/entities 推导事件流；开题正文仅影响选用与加分，不发明未交付功能"
            if (proposal_text or "").strip()
            else "由交付 menus/roles/entities 推导；未提供开题正文时按主路径优先级选用"
        )
    )
    cand_out: list[dict[str, Any]] = []
    for c in candidates:
        if not isinstance(c, dict):
            continue
        cand_out.append(
            {
                "stable_id": _candidate_stable_id(c),
                "name": c.get("name"),
                "actor": c.get("actor"),
                "menu_key": c.get("menu_key"),
                "side": c.get("side"),
                "kind": c.get("kind"),
                "score": c.get("score"),
            }
        )
    return {
        "title": title,
        "intro": intro,
        "source_note": source_note,
        "count": len(cases_out),
        "requested_count": n,
        "table_start": tstart,
        "cases": cases_out,
        "selected_ids": [str(c.get("stable_id") or "") for c in cases_out],
        "candidates": cand_out,
        "candidate_count": len(candidates),
        "markdown": render_usecase_description_markdown(
            title=title, cases=cases_out, table_start=tstart
        ),
    }


def load_usecase_description_model(
    workspace: Path,
    *,
    proposal_text: str = "",
    count: int = DEFAULT_DESC_COUNT,
    table_start: str = DEFAULT_TABLE_START,
    selection: list[str] | None = None,
) -> dict[str, Any] | None:
    schema = _read_json(workspace / "domain.schema.json")
    if not schema:
        return None
    spec = _read_json(workspace / "spec.json")
    title_fb = str(spec.get("title") or "管理系统")
    sel = selection
    if sel is None:
        try:
            from app.bake.overrides import resolve_override_selection

            sel = resolve_override_selection(workspace, "usecase_desc")
        except Exception:  # noqa: BLE001
            sel = None
    model = usecase_description_model(
        schema,
        proposal_text=proposal_text,
        count=count,
        table_start=table_start,
        title_fallback=title_fb,
        selection=sel,
    )
    try:
        from app.bake.overrides import (
            apply_usecase_desc_cell_overrides,
            load_overrides_mirror,
        )

        mirror = load_overrides_mirror(workspace)
        block = (mirror or {}).get("usecase_desc") if isinstance(mirror, dict) else None
        cells = (block or {}).get("cell_overrides") if isinstance(block, dict) else None
        if cells:
            model = apply_usecase_desc_cell_overrides(model, cells)
    except Exception:  # noqa: BLE001
        pass
    return model
