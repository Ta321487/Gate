"""论文「数据库概念设计 / 逻辑设计 / 物理设计」正文导出。

真源：交付包 ``sql/schema.sql`` 经 ``load_schema_model`` 的表、列与外键联系；
禁止编造表名、列名、属性或联系。角色拆分逻辑实体（``role_of`` / ``sys_user:…``）不进物理清单。

行文对齐样例论文的章节骨架（用语另写，不照抄例句）：
- 4.6.1 概念：点名实体 → 逐实体列自身属性 → 按外键写联系与基数
- 4.6.2 逻辑：``表名(属性、…)`` 一行一表；引言说明横线=主键、波浪线=外键
- 4.6.3 物理：**复制**走 HTML ``<table>``（固定列宽+nowrap）；**下载**走 python-docx 真表
- 废弃以制表符/Markdown 作为贴 Word 主路径（仍保留纯文本/md 仅供预览对照）
"""

from __future__ import annotations

import re
from typing import Any

from app.bake.schema.er_model import (
    _ER_SAMPLE_SHELL_TABLES,
    _is_sample_shell_table,
    apply_er_display_mode,
)
from app.bake.schema.thesis_phys_table import (
    PHYS_HEADER as _PHYS_HEADER,
    build_physical_docx_bytes,
    clean_cell as _clean_phys_cell,
    phys_col_rows as _phys_col_rows_impl,
    render_phys_html_table,
)
from app.bake.schema.thesis_table_html import (
    WORD_P as _WORD_P,
    html_body_inner,
    html_esc as _html_esc,
    wrap_word_html as _wrap_word_html,
)

_CREATE_RE = re.compile(
    r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?`?(\w+)`?",
    re.IGNORECASE,
)


def physical_tables(model: dict[str, Any] | None) -> list[dict[str, Any]]:
    """物理表：仅 schema 真表，排除角色拆分框。"""
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for t in (model or {}).get("tables") or []:
        if not isinstance(t, dict):
            continue
        name = str(t.get("name") or "").strip()
        if not name or name in seen:
            continue
        if t.get("role_of") or ":" in name:
            continue
        seen.add(name)
        out.append(t)
    return out


def parse_mysql_type(raw: str) -> tuple[str, str, str]:
    """返回 (base, len, full)。"""
    s = str(raw or "").strip()
    m = re.match(r"^(\w+)\s*(?:\(([^)]*)\))?", s, re.I)
    if not m:
        return s.lower(), "", s.lower()
    base = m.group(1).lower()
    length = (m.group(2) or "").replace(" ", "").strip()
    full = f"{base}({length})" if length else base
    return base, length, full


def _zh_table_name(table: dict[str, Any]) -> str:
    name = str(table.get("name") or "").strip()
    label = str(table.get("label") or name).strip() or name
    if label.endswith("表"):
        return label
    return f"{label}表"


def _logical_attr_plain(col: dict[str, Any]) -> str:
    name = str(col.get("name") or "").strip()
    return str(col.get("label") or name).strip() or name


def _logical_attr_marked(col: dict[str, Any], *, kind: str) -> str:
    """主键横线、外键波浪线。

    - ``md``：内嵌 HTML（``<u>`` / ``.thesis-fk``），下载 .md + markdown-it 预览
    - ``html``：内联 style，复制可贴 Word
    - ``plain``：无标记（text/plain 后备）
    不用 Unicode 组合字符（中文字体易变 □）。
    """
    label = _html_esc(_logical_attr_plain(col))
    plain = _logical_attr_plain(col)
    if kind == "plain":
        return plain
    if col.get("pk"):
        if kind == "html":
            return (
                f'<span style="text-decoration:underline;color:#000;'
                f'background:#fff">{label}</span>'
            )
        return f'<u class="thesis-pk">{label}</u>'
    if col.get("fk"):
        if kind == "html":
            return (
                f'<span style="text-decoration:underline wavy;color:#000;'
                f'background:#fff">{label}</span>'
            )
        return f'<span class="thesis-fk">{label}</span>'
    return label if kind != "plain" else plain


def _logical_tables(model: dict[str, Any] | None) -> list[dict[str, Any]]:
    """逻辑设计表序：论文概念实体对应物理表；藏壳表与纯中间表。"""
    raw = model if isinstance(model, dict) else {}
    phys = {str(t.get("name") or ""): t for t in physical_tables(raw)}
    sample = apply_er_display_mode(raw, "sample")
    names = [
        str(x).strip()
        for x in (sample.get("conceptual_entities") or [])
        if str(x).strip() and str(x).strip() in phys
    ]
    if not names:
        for t in physical_tables(sample):
            name = str(t.get("name") or "")
            if t.get("assoc_link") or _is_sample_shell_table(name):
                continue
            names.append(name)
    return [phys[n] for n in names if n in phys]


def _entity_noun(table: dict[str, Any] | None) -> str:
    """概念设计里的实体名：去掉「表」后缀，与样例「用户、商品」同类。"""
    if not isinstance(table, dict):
        return ""
    label = str(table.get("label") or table.get("name") or "").strip()
    if label.endswith("表") and len(label) > 1:
        label = label[:-1]
    return label


def _own_attr_phrase(table: dict[str, Any]) -> str:
    """实体自身属性（不含外键）。重名时带上列名，避免两列合成一个词。"""
    cols = [
        c
        for c in (table.get("columns") or [])
        if isinstance(c, dict) and str(c.get("name") or "").strip() and not c.get("fk")
    ]
    plains = [_logical_attr_plain(c) for c in cols]
    counts: dict[str, int] = {}
    for plain in plains:
        counts[plain] = counts.get(plain, 0) + 1
    parts: list[str] = []
    for col, plain in zip(cols, plains):
        if counts.get(plain, 0) > 1:
            parts.append(f"{plain}（{str(col.get('name') or '').strip()}）")
        else:
            parts.append(plain)
    return "、".join(parts) if parts else "（无自身属性）"


def _concept_bundle(
    model: dict[str, Any] | None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """概念实体与样例 E-R 同一批；联系取精简模式（壳表、角色拆分不进本节）。"""
    entities = _logical_tables(model)
    sample = apply_er_display_mode(model if isinstance(model, dict) else {}, "sample")
    rels = [r for r in (sample.get("relations") or []) if isinstance(r, dict)]
    by_name = {str(t.get("name") or ""): t for t in physical_tables(model)}
    return entities, rels, by_name


def _card_phrase(left: str, right: str, card_left: str, card_right: str) -> str:
    cl = (card_left or "1").strip().lower()
    cr = (card_right or "n").strip().lower()
    many = {"n", "m"}
    if cl in many and cr in many:
        return f"{left}与{right}为多对多"
    if cl == "1" and cr == "1":
        return f"一个{left}对应一个{right}"
    if cl == "1" and cr in many:
        return f"一个{left}对应多个{right}"
    if cl in many and cr == "1":
        return f"多个{left}对应一个{right}"
    return f"{left}与{right}相关联"


def _via_column_label(table: dict[str, Any] | None, via: str) -> str:
    if not table or not via:
        return ""
    for col in table.get("columns") or []:
        if isinstance(col, dict) and str(col.get("name") or "") == via:
            return _logical_attr_plain(col)
    return ""


def _usable_rel_label(label: str, left: str, right: str) -> str:
    """菱形上的泛称、以及为避免与实体撞名而加的「提交」前缀，不写进论文句。"""
    lab = (label or "").strip()
    if not lab or lab in {"关联", "联系", "归属"}:
        return ""
    if lab in {f"提交{left}", f"提交{right}"}:
        return ""
    return lab


def _relation_tail(
    rel: dict[str, Any],
    by_name: dict[str, dict[str, Any]],
    card_left: str,
    card_right: str,
    left: str,
    right: str,
) -> str:
    """联系怎么连：外键列或中间表必须来自模型。"""
    via = str(rel.get("via") or "").strip()
    many = {"n", "m"}
    cl = (card_left or "").strip().lower()
    cr = (card_right or "").strip().lower()
    connector = ""
    if cl in many and cr in many and via:
        noun = _entity_noun(by_name.get(via)) or via
        connector = f"经{noun}相连"
    elif via:
        col_label = _via_column_label(by_name.get(str(rel.get("right") or "")), via)
        if col_label:
            connector = f"通过{col_label}相连"
    specific = _usable_rel_label(str(rel.get("label") or ""), left, right)
    if connector and specific:
        return f"{connector}，联系为{specific}"
    if specific:
        return f"联系为{specific}"
    return connector


def _concept_intro(n: int, nouns: list[str]) -> list[str]:
    listed = "、".join(nouns) if nouns else "（无）"
    return [
        "4.6.1  数据库概念设计",
        (
            "概念设计用来划定本系统要长期保存的业务对象，以及这些对象之间如何对应。"
            "本节只写实体、属性和联系基数，不写字段类型，也不写存储方式。"
            "实体、属性和联系都按当前数据库表结构整理，与 E-R 图以及后文的逻辑设计、物理设计是同一批对象，"
            "不另增表中没有的实体或属性。"
        ),
        (
            f"本系统概念模型包含{n}个实体，分别是：{listed}。"
            "各实体的属性图和总体 E-R 图见本论文的 E-R 图。"
            "下面列出的是实体自身字段；指向其他实体的外键不重复写入属性，改在联系中说明。"
        ),
    ]


def _relation_lines(
    rels: list[dict[str, Any]],
    by_name: dict[str, dict[str, Any]],
) -> list[str]:
    lines = [
        "实体之间的联系按表间参照关系确定，括号中的基数与 E-R 图一致。",
    ]
    written = 0
    for rel in rels:
        left = _entity_noun(by_name.get(str(rel.get("left") or "")))
        right = _entity_noun(by_name.get(str(rel.get("right") or "")))
        if not left or not right:
            continue
        cl = str(rel.get("card_left") or "1")
        cr = str(rel.get("card_right") or "n")
        tail = _relation_tail(rel, by_name, cl, cr, left, right)
        written += 1
        sentence = f"（{written}）{_card_phrase(left, right, cl, cr)}（{cl}:{cr}）"
        sentence += f"，{tail}。" if tail else "。"
        lines.append(sentence)
    if written == 0:
        lines.append("上述实体之间在当前表结构中没有外键联系。")
    return lines


def _render_concept_lines(model: dict[str, Any] | None) -> list[str]:
    entities, rels, by_name = _concept_bundle(model)
    nouns = [_entity_noun(t) for t in entities]
    nouns = [n for n in nouns if n]
    lines = _concept_intro(len(nouns), nouns)
    for i, table in enumerate(entities, start=1):
        noun = _entity_noun(table) or str(table.get("name") or "")
        lines.append(f"（{i}）{noun}实体的属性包括：{_own_attr_phrase(table)}。")
    if not entities:
        lines.append("当前表结构中没有可单独列出的业务实体。")
    lines.extend(_relation_lines(rels, by_name))
    return lines


def render_conceptual_design(model: dict[str, Any] | None) -> str:
    """4.6.1 概念设计纯文本。"""
    return "\n".join(_render_concept_lines(model)).rstrip() + "\n"


def render_conceptual_design_html(model: dict[str, Any] | None) -> str:
    lines = _render_concept_lines(model)
    if not lines:
        return ""
    parts = [f'<p style="{_WORD_P}"><b>{_html_esc(lines[0])}</b></p>']
    for ln in lines[1:]:
        parts.append(f'<p style="{_WORD_P}">{_html_esc(ln)}</p>')
    return _wrap_word_html("\n".join(parts))


def render_conceptual_design_md(model: dict[str, Any] | None) -> str:
    lines = _render_concept_lines(model)
    if not lines:
        return ""
    parts = [f"## {lines[0]}", ""]
    for ln in lines[1:]:
        parts.append(ln)
        parts.append("")
    return "\n".join(parts).rstrip() + "\n"


def _logical_intro() -> str:
    return (
        "数据库中对逻辑结构进行设计，先需要进行E-R图的绘制，通过绘制E-R图将E-R图转化为"
        "DBMS所接受的数据模型的逻辑结构，E-R图中逻辑结构如下所示，"
        "带有波浪线为外键，带有横线为主键。"
    )


def _render_logical_lines(model: dict[str, Any] | None, *, kind: str) -> list[str]:
    tables = _logical_tables(model)
    lines: list[str] = [
        "4.6.2  数据库逻辑设计",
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
    label = str(table.get("label") or table.get("name") or "本").strip()
    if label.endswith("表"):
        label = label[:-1]
    return f"{label}的信息存储在该表中"


def _phys_caption(i: int, zh: str, en: str) -> str:
    """样例题注：表4.1 用户表sys_user（普通空格，中英紧贴无括号）。"""
    return f"表4.{i} {zh}{en}"


def _phys_lead(i: int, zh: str, en: str, purpose: str, shell: str = "") -> str:
    """样例导引：（1）用户表sys_user，…，具体内容如表4.1所示。"""
    return f"（{i}）{zh}{en}，{purpose}，具体内容如表4.{i}所示。{shell}"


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
    return (
        f"考虑到{db}的数据存储需求，最终选定 MySQL 作为数据库系统。"
        "MySQL 具备传输速度快、性能优越等特点，能够很好地满足系统运行需要。"
        f"围绕不同功能模块，共设计 {n} 张数据表"
        f"（业务表{len(biz)}张"
        + (f"，辅助表{len(shells)}张" if shells else "")
        + f"），主要包括：{main_names}。"
        "以下表结构均来自交付包 sql/schema.sql，未增删表或字段。表格的结构如下"
    )


def render_physical_design(
    model: dict[str, Any] | None,
    *,
    db_name: str = "",
    type_paren: bool = True,
) -> str:
    """4.6.3 物理设计纯文本（制表符）；预览/粘贴 Word 优先用 HTML 版。"""
    del type_paren
    ordered, biz, shells = _ordered_physical_tables(model)
    lines: list[str] = [
        "4.6.3  数据库物理设计",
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
    ordered, biz, shells = _ordered_physical_tables(model)
    parts: list[str] = [
        f'<p style="{_WORD_P}"><b>4.6.3  数据库物理设计</b></p>',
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
    ordered, biz, shells = _ordered_physical_tables(model)
    parts: list[str] = [
        "## 4.6.3  数据库物理设计",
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
