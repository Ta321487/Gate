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
    """逻辑/概念表序：与样例 E-R 同一批实体；列用 sample（可藏无物流壳列）。

    物理设计仍走 ``physical_tables`` 全列，不在这里裁。
    """
    raw = model if isinstance(model, dict) else {}
    phys = {str(t.get("name") or ""): t for t in physical_tables(raw)}
    sample = apply_er_display_mode(raw, "sample")
    sample_by = {str(t.get("name") or ""): t for t in physical_tables(sample)}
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
    out: list[dict[str, Any]] = []
    for n in names:
        if n in sample_by:
            out.append(sample_by[n])
        elif n in phys:
            out.append(phys[n])
    return out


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


def _concept_intro(n: int, nouns: list[str], *, noun: str = "系统") -> list[str]:
    from app.bake.schema.thesis_frames import concept_intro_lines

    return concept_intro_lines(n, nouns, noun=noun)


def _relation_lines(
    rels: list[dict[str, Any]],
    by_name: dict[str, dict[str, Any]],
) -> list[str]:
    from app.bake.schema.thesis_frames import concept_relation_lead

    lines = [
        concept_relation_lead(),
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
    from app.bake.schema.thesis_frames import concept_attr_line
    from app.bake.schema.zh_copy import delivery_system_noun

    title = str((model or {}).get("title") or "")
    lines = _concept_intro(len(nouns), nouns, noun=delivery_system_noun(title))
    for i, table in enumerate(entities, start=1):
        noun = _entity_noun(table) or str(table.get("name") or "")
        lines.append(concept_attr_line(i, noun, _own_attr_phrase(table)))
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


