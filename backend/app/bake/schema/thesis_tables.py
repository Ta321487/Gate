"""数据库逻辑设计与物理设计正文。"""

from __future__ import annotations

from app.bake.schema.thesis_concept import (
    _CREATE_RE,
    _ER_SAMPLE_SHELL_TABLES,
    _WORD_P,
    _clean_phys_cell,
    _html_esc,
    _is_sample_shell_table,
    _logical_attr_marked,
    _logical_tables,
    _phys_col_rows_impl,
    _wrap_word_html,
    _zh_table_name,
    build_physical_docx_bytes,
    html_body_inner,
    parse_mysql_type,
    physical_tables,
    render_conceptual_design,
    render_conceptual_design_html,
    render_conceptual_design_md,
    render_phys_html_table,
)

def _logical_intro() -> str:
    from app.bake.schema.thesis_frames import logical_intro

    return logical_intro()


def _render_logical_lines(model: dict[str, Any] | None, *, kind: str) -> list[str]:
    from app.bake.schema.thesis_frames import logical_heading

    tables = _logical_tables(model)
    lines: list[str] = [
        logical_heading(),
        _logical_intro(),
    ]
    for t in tables:
        cols = [c for c in (t.get("columns") or []) if isinstance(c, dict) and c.get("name")]
        attrs = (
            "、".join(_logical_attr_marked(c, kind=kind) for c in cols) if cols else "（无列）"
        )
        # 表名在 md/html 里也 escape
        zh = _zh_table_name(t)
        if kind != "plain":
            zh = _html_esc(zh)
        lines.append(f"{zh}({attrs})")
    return lines


def render_logical_design(model: dict[str, Any] | None) -> str:
    """4.6.2 逻辑设计纯文本（无下划线标记，作 text/plain）。"""
    return "\n".join(_render_logical_lines(model, kind="plain")).rstrip() + "\n"


def _mark_yn(ok: bool) -> str:
    return "√" if ok else "×"


def _pk_fk_cell(col: dict[str, Any]) -> str:
    if col.get("pk"):
        return "主键"
    if col.get("fk"):
        return "外键"
    return "×"


def _phys_col_rows(table: dict[str, Any]) -> list[list[str]]:
    return _phys_col_rows_impl(
        table,
        mark_yn=_mark_yn,
        pk_fk_cell=_pk_fk_cell,
        parse_mysql_type=parse_mysql_type,
    )


def _table_purpose(table: dict[str, Any]) -> str:
    """样例导引：…的信息存储在该表中。"""
    from app.bake.schema.thesis_frames import table_stored_purpose

    label = str(table.get("label") or table.get("name") or "本").strip()
    return table_stored_purpose(label)


def _phys_caption(i: int, zh: str, en: str) -> str:
    """样例题注：表4.1 用户表sys_user（普通空格，中英紧贴无括号）。"""
    from app.bake.schema.thesis_frames import physical_table_caption

    return physical_table_caption(i, zh, en)


def _phys_lead(i: int, zh: str, en: str, purpose: str, shell: str = "") -> str:
    """样例导引：（1）用户表sys_user，…，具体内容如表4.1所示。"""
    from app.bake.schema.thesis_frames import physical_table_lead

    return physical_table_lead(i, zh, en, purpose, shell)


def _ordered_physical_tables(
    model: dict[str, Any] | None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    tables = physical_tables(model)
    biz = [t for t in tables if not _is_sample_shell_table(str(t.get("name") or ""))]
    shells = [t for t in tables if _is_sample_shell_table(str(t.get("name") or ""))]
    return biz + shells, biz, shells


def _physical_intro(
    *,
    db_name: str,
    ordered: list[dict[str, Any]],
    biz: list[dict[str, Any]],
    shells: list[dict[str, Any]],
) -> str:
    n = len(ordered)
    db = (db_name or "").strip() or "本系统"
    main_names = "、".join(_zh_table_name(t) for t in biz[:8])
    if len(biz) > 8:
        main_names += "等"
    elif not main_names:
        main_names = "业务数据表"
    from app.bake.schema.thesis_frames import physical_intro

    return physical_intro(
        db_name=db,
        table_count=n,
        biz_count=len(biz),
        shell_count=len(shells),
        main_names=main_names,
    )


def render_physical_design(
    model: dict[str, Any] | None,
    *,
    db_name: str = "",
    type_paren: bool = True,
) -> str:
    """4.6.3 物理设计纯文本（制表符）；预览/粘贴 Word 优先用 HTML 版。"""
    del type_paren
    from app.bake.schema.thesis_frames import physical_heading

    ordered, biz, shells = _ordered_physical_tables(model)
    lines: list[str] = [
        physical_heading(),
        _physical_intro(db_name=db_name, ordered=ordered, biz=biz, shells=shells),
        "",
    ]
    for i, t in enumerate(ordered, start=1):
        zh = _zh_table_name(t)
        en = str(t.get("name") or "")
        shell = "（辅助表）" if _is_sample_shell_table(en) else ""
        lines.append(_phys_lead(i, zh, en, _table_purpose(t), shell))
        lines.append(_phys_caption(i, zh, en))
        rows = _phys_col_rows(t)
        lines.append("\n".join("\t".join(r) for r in rows))
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_physical_design_html(
    model: dict[str, Any] | None,
    *,
    db_name: str = "",
) -> str:
    """4.6.3 物理设计 HTML：标准 <table>，固定列宽 + nowrap，复制主路径。"""
    from app.bake.schema.thesis_frames import physical_heading

    ordered, biz, shells = _ordered_physical_tables(model)
    parts: list[str] = [
        f'<p style="{_WORD_P}"><b>{physical_heading()}</b></p>',
        f'<p style="{_WORD_P}">{_html_esc(_physical_intro(db_name=db_name, ordered=ordered, biz=biz, shells=shells))}</p>',
    ]
    for i, t in enumerate(ordered, start=1):
        zh = _zh_table_name(t)
        en = str(t.get("name") or "")
        shell = "（辅助表）" if _is_sample_shell_table(en) else ""
        lead = _phys_lead(i, zh, en, _table_purpose(t), shell)
        caption = _phys_caption(i, zh, en)
        parts.append(f'<p style="{_WORD_P}">{_html_esc(lead)}</p>')
        parts.append(
            f'<p style="{_WORD_P};text-align:center"><b>{_html_esc(caption)}</b></p>'
        )
        parts.append(render_phys_html_table(_phys_col_rows(t)))
    return _wrap_word_html("\n".join(parts))


def render_physical_design_docx(
    model: dict[str, Any] | None,
    *,
    db_name: str = "",
) -> bytes:
    """4.6.3 物理设计 .docx：python-docx 真表（下载主路径）。"""
    ordered, biz, shells = _ordered_physical_tables(model)
    intro = _physical_intro(db_name=db_name, ordered=ordered, biz=biz, shells=shells)
    sections: list[tuple[str, str, list[list[str]]]] = []
    for i, t in enumerate(ordered, start=1):
        zh = _zh_table_name(t)
        en = str(t.get("name") or "")
        shell = "（辅助表）" if _is_sample_shell_table(en) else ""
        lead = _phys_lead(i, zh, en, _table_purpose(t), shell)
        caption = _phys_caption(i, zh, en)
        sections.append((_clean_phys_cell(lead), _clean_phys_cell(caption), _phys_col_rows(t)))
    return build_physical_docx_bytes(intro=intro, sections=sections)


def render_logical_design_html(model: dict[str, Any] | None) -> str:
    """逻辑设计 HTML：主键下划线、外键波浪线；白底黑字可贴 Word。"""
    lines = _render_logical_lines(model, kind="html")
    if not lines:
        return ""
    parts = [f'<p style="{_WORD_P}"><b>{_html_esc(lines[0])}</b></p>']
    # 引言纯文本；其后行已含标记 span，不可再整体 escape
    parts.append(f'<p style="{_WORD_P}">{_html_esc(lines[1])}</p>')
    for ln in lines[2:]:
        parts.append(f'<p style="{_WORD_P}">{ln}</p>')
    return _wrap_word_html("\n".join(parts))


def _md_cell(s: str) -> str:
    return str(s or "").replace("|", "\\|").replace("\n", " ").strip()


def _rows_to_md_table(rows: list[list[str]]) -> str:
    if not rows:
        return ""
    head, *body = rows
    line = "| " + " | ".join(_md_cell(c) for c in head) + " |"
    sep = "| " + " | ".join("---" for _ in head) + " |"
    out = [line, sep]
    for r in body:
        cells = list(r) + [""] * max(0, len(head) - len(r))
        out.append("| " + " | ".join(_md_cell(c) for c in cells[: len(head)]) + " |")
    return "\n".join(out)


def render_logical_design_md(model: dict[str, Any] | None) -> str:
    """逻辑设计 Markdown：内嵌 <u>/<span class=thesis-fk>，下载与预览同源。"""
    lines = _render_logical_lines(model, kind="md")
    if not lines:
        return ""
    parts = [f"## {lines[0]}", "", lines[1], ""]
    for ln in lines[2:]:
        parts.append(ln)
        parts.append("")
    return "\n".join(parts).rstrip() + "\n"


def render_physical_design_md(
    model: dict[str, Any] | None,
    *,
    db_name: str = "",
) -> str:
    """物理设计 Markdown 表（下载用；复制 Word 仍走 HTML）。"""
    from app.bake.schema.thesis_frames import physical_heading

    ordered, biz, shells = _ordered_physical_tables(model)
    parts: list[str] = [
        f"## {physical_heading()}",
        "",
        _physical_intro(db_name=db_name, ordered=ordered, biz=biz, shells=shells),
        "",
    ]
    for i, t in enumerate(ordered, start=1):
        zh = _zh_table_name(t)
        en = str(t.get("name") or "")
        shell = "（辅助表）" if _is_sample_shell_table(en) else ""
        parts.append(_phys_lead(i, zh, en, _table_purpose(t), shell))
        parts.append("")
        parts.append(f"**{_phys_caption(i, zh, en)}**")
        parts.append("")
        parts.append(_rows_to_md_table(_phys_col_rows(t)))
        parts.append("")
    return "\n".join(parts).rstrip() + "\n"


def schema_table_summary(model: dict[str, Any] | None) -> dict[str, Any]:
    """物理全量 vs 业务/辅助 vs 概念实体：供产物页分开展示，禁止混用 6～15。"""
    tables = physical_tables(model)
    shells = [
        str(t.get("name") or "")
        for t in tables
        if _is_sample_shell_table(str(t.get("name") or ""))
    ]
    biz_n = len(tables) - len(shells)
    conceptual = [
        str(x)
        for x in ((model or {}).get("conceptual_entities") or [])
        if str(x).strip()
    ]
    comfort_n = len(conceptual) if conceptual else biz_n
    comfort_min, comfort_max = 6, 15
    return {
        "physical": len(tables),
        "business": biz_n,
        "shell": len(shells),
        "shell_tables": shells,
        "conceptual": len(conceptual),
        "comfort_n": comfort_n,
        "comfort_min": comfort_min,
        "comfort_max": comfort_max,
        "comfort_ok": comfort_min <= comfort_n <= comfort_max,
        "comfort_basis": "conceptual" if conceptual else "business",
    }


def render_thesis_db_export(
    model: dict[str, Any] | None,
    *,
    db_name: str = "",
    type_paren: bool = True,
) -> dict[str, Any]:
    from app.bake.schema.zh_copy import squeeze_cjk_alnum_spaces

    tables = physical_tables(model)
    summary = schema_table_summary(model)
    shells = list(summary.get("shell_tables") or [])
    conceptual = squeeze_cjk_alnum_spaces(render_conceptual_design(model))
    logical = squeeze_cjk_alnum_spaces(render_logical_design(model))
    physical = squeeze_cjk_alnum_spaces(
        render_physical_design(model, db_name=db_name, type_paren=type_paren)
    )
    conceptual_html = squeeze_cjk_alnum_spaces(render_conceptual_design_html(model))
    logical_html = squeeze_cjk_alnum_spaces(render_logical_design_html(model))
    physical_html = squeeze_cjk_alnum_spaces(
        render_physical_design_html(model, db_name=db_name)
    )
    conceptual_md = squeeze_cjk_alnum_spaces(render_conceptual_design_md(model))
    logical_md = squeeze_cjk_alnum_spaces(render_logical_design_md(model))
    physical_md = squeeze_cjk_alnum_spaces(
        render_physical_design_md(model, db_name=db_name)
    )
    combined = conceptual.rstrip() + "\n\n" + logical.rstrip() + "\n\n" + physical
    combined_html = _wrap_word_html(
        html_body_inner(conceptual_html)
        + "\n"
        + html_body_inner(logical_html)
        + "\n"
        + html_body_inner(physical_html)
    )
    combined_md = (
        conceptual_md.rstrip() + "\n\n" + logical_md.rstrip() + "\n\n" + physical_md
    )
    return {
        "conceptual": conceptual,
        "logical": logical,
        "physical": physical,
        "combined": combined,
        "conceptual_html": conceptual_html,
        "logical_html": logical_html,
        "physical_html": physical_html,
        "combined_html": squeeze_cjk_alnum_spaces(combined_html),
        "conceptual_md": conceptual_md,
        "logical_md": logical_md,
        "physical_md": physical_md,
        "combined_md": combined_md,
        "table_count": len(tables),
        "shell_tables": shells,
        "table_names": [str(t.get("name") or "") for t in tables],
        "shell_table_names": list(_ER_SAMPLE_SHELL_TABLES),
        "table_summary": summary,
    }


def sql_table_names(sql: str) -> set[str]:
    return {m.group(1) for m in _CREATE_RE.finditer(sql or "")}


def assert_export_homology(
    export: dict[str, Any],
    *,
    sql: str,
) -> None:
    """导出表名必须 ⊆ schema.sql；禁止出现 role 逻辑名。"""
    sql_names = sql_table_names(sql)
    names = [str(x) for x in (export.get("table_names") or [])]
    if not names:
        raise AssertionError("thesis db export has no tables")
    extra = [n for n in names if n not in sql_names]
    if extra:
        raise AssertionError(f"export invents tables not in sql: {extra[:20]}")
    for n in names:
        if ":" in n:
            raise AssertionError(f"export must not include role entity: {n}")
