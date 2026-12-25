"""物理设计八列表：对齐大连科技学院毕设存档样例（王丹丹·甜品站）。

样例口径（抽自 ``1.论文…小熊家甜品…docx``）：
- 题注：``表4.1 用户表sys_user``（普通空格；中文名与英文表名紧贴，无括号）
- 导引：``（1）用户表sys_user，…存储在该表中，具体内容如表4.1所示。``
- 表头：序号 / 字段 / 说明 / 数据类型 / 长度 / 自增 / 主键 / 允许空
- 全框细线表（非三线）；单元格居中、禁折；字号 10.5pt
- 列宽百分比（OOXML pct，合计 5000=100%）：458/975/749/840/519/400/458/598
- int 无显式长度时写 ``11``（样例如此），不用「默认」

复制：HTML ``<table>``；下载：python-docx 真表。
"""

from __future__ import annotations

import io
import re
from typing import Any

from app.bake.schema.thesis_table_html import html_esc, word_joiner_latin

# 导出八列。往届稿里的「主外键」由吸收端认，这里写出「主键」。
PHYS_HEADER = ["序号", "字段", "说明", "数据类型", "长度", "自增", "主键", "允许空"]

# OOXML pct（1/50 个百分点）；样例合计 4997≈5000
PHYS_COL_WIDTHS_PCT = [458, 975, 749, 840, 519, 400, 458, 598]
PHYS_COL_WIDTHS_HTML = [f"{p / 50:.2f}%" for p in PHYS_COL_WIDTHS_PCT]

_THIN = "0.5pt solid #000"


def clean_cell(value: Any) -> str:
    s = str(value if value is not None else "")
    s = s.replace("\r\n", " ").replace("\n", " ").replace("\r", " ")
    return re.sub(r"[ \t]+", " ", s).strip()


def length_cell(base: str, length: str) -> str:
    """样例：int→11；有 DDL 长度用 DDL；其余空串（不写「默认」）。"""
    length = clean_cell(length)
    if length:
        return length
    b = (base or "").lower()
    if b in {"int", "integer", "tinyint", "smallint", "mediumint"}:
        return "11"
    if b == "bigint":
        return "20"
    return ""


def phys_col_rows(
    table: dict[str, Any],
    *,
    mark_yn,
    pk_fk_cell,
    parse_mysql_type,
) -> list[list[str]]:
    rows: list[list[str]] = [list(PHYS_HEADER)]
    for i, c in enumerate(table.get("columns") or [], start=1):
        if not isinstance(c, dict):
            continue
        name = clean_cell(c.get("name") or "")
        if not name:
            continue
        label = clean_cell(c.get("label") or name) or name
        base, length, _full = parse_mysql_type(str(c.get("type") or ""))
        base = clean_cell(base)
        not_null = bool(c.get("not_null")) or bool(c.get("pk"))
        auto_inc = bool(c.get("auto_increment"))
        rows.append(
            [
                str(i),
                name,
                label,
                base,
                length_cell(base, length),
                mark_yn(auto_inc),
                pk_fk_cell(c),
                mark_yn(not not_null),
            ]
        )
    return rows


def _cell_css(*, header: bool, nowrap: bool = True) -> str:
    parts = [
        f"border:{_THIN};",
        "padding:3pt 4pt;vertical-align:middle;text-align:center;",
        "color:#000;background:#fff;",
        "font-size:10.5pt;font-family:宋体,SimSun,Times New Roman,serif;",
        "word-break:keep-all;mso-line-break-override:none;",
    ]
    if header:
        parts.append("font-weight:bold;")
    else:
        parts.append("font-weight:normal;")
    if nowrap:
        parts.append("white-space:nowrap;")
    return "".join(parts)


def render_phys_html_table(rows: list[list[str]]) -> str:
    """方案 A：全框线 HTML 表；列宽跟样例 pct；td 居中 nowrap。"""
    if not rows:
        return ""
    head, *body = rows
    ncols = len(head)
    widths = list(PHYS_COL_WIDTHS_HTML)
    while len(widths) < ncols:
        widths.append("")

    th_css = _cell_css(header=True)
    th = "".join(
        f'<th nowrap="nowrap" style="{th_css}width:{widths[i]};">{html_esc(c)}</th>'
        for i, c in enumerate(head)
    )
    trs = [f"<tr>{th}</tr>"]
    td_css = _cell_css(header=False)
    for r in body:
        cells = list(r) + [""] * max(0, ncols - len(r))
        tds = []
        for i, c in enumerate(cells[:ncols]):
            raw = clean_cell(c)
            # 英文字段名插 Word Joiner，防 WPS 拦腰折
            content = html_esc(word_joiner_latin(raw)) if raw else "&nbsp;"
            tds.append(
                f'<td nowrap="nowrap" style="{td_css}width:{widths[i]};">{content}</td>'
            )
        trs.append(f"<tr>{''.join(tds)}</tr>")

    colgroup = "<colgroup>" + "".join(
        f'<col style="width:{w};" />' for w in widths[:ncols]
    ) + "</colgroup>"
    table_style = (
        "border-collapse:collapse;border:none;width:100%;table-layout:fixed;"
        "font-size:10.5pt;font-family:宋体,SimSun,Times New Roman,serif;"
        "color:#000;background:#fff;margin:0 0 12pt;"
    )
    return (
        f'<table class="thesis-phys-grid" border="1" cellspacing="0" cellpadding="0" '
        f'style="{table_style}">'
        f"{colgroup}{''.join(trs)}</table>"
    )


def _set_run_font(run, *, size_pt: float = 10.5, bold: bool = False) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt

    run.bold = bold
    run.font.size = Pt(size_pt)
    run.font.name = "Times New Roman"
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:eastAsia"), "宋体")


def _set_cell_center_nowrap(cell) -> None:
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Pt

    for p in cell.paragraphs:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pf = p.paragraph_format
        pf.space_before = Pt(0)
        pf.space_after = Pt(0)
        pf.line_spacing = 1.0
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    vAlign = tcPr.find(qn("w:vAlign"))
    if vAlign is None:
        vAlign = OxmlElement("w:vAlign")
        tcPr.append(vAlign)
    vAlign.set(qn("w:val"), "center")
    if tcPr.find(qn("w:noWrap")) is None:
        tcPr.append(OxmlElement("w:noWrap"))


def _set_cell_width_pct(cell, pct: int) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcW = tcPr.find(qn("w:tcW"))
    if tcW is None:
        tcW = OxmlElement("w:tcW")
        tcPr.append(tcW)
    tcW.set(qn("w:w"), str(pct))
    tcW.set(qn("w:type"), "pct")


def _set_table_full_grid(table) -> None:
    """样例全框细线（非三线）。"""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    tbl = table._tbl
    tblPr = tbl.tblPr
    if tblPr is None:
        tblPr = OxmlElement("w:tblPr")
        tbl.insert(0, tblPr)
    # 表宽 100%
    tblW = tblPr.find(qn("w:tblW"))
    if tblW is None:
        tblW = OxmlElement("w:tblW")
        tblPr.append(tblW)
    tblW.set(qn("w:w"), "5000")
    tblW.set(qn("w:type"), "pct")

    borders = tblPr.find(qn("w:tblBorders"))
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tblPr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = borders.find(qn(f"w:{edge}"))
        if el is None:
            el = OxmlElement(f"w:{edge}")
            borders.append(el)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), "auto")


def add_phys_table_to_doc(doc, rows: list[list[str]]) -> None:
    if not rows:
        return
    ncols = len(rows[0])
    table = doc.add_table(rows=len(rows), cols=ncols)
    table.autofit = False
    table.allow_autofit = False
    _set_table_full_grid(table)

    for ri, row in enumerate(rows):
        for ci, raw in enumerate(row):
            cell = table.cell(ri, ci)
            _set_cell_width_pct(cell, PHYS_COL_WIDTHS_PCT[ci])
            cell.text = ""
            p = cell.paragraphs[0]
            run = p.add_run(clean_cell(raw))
            _set_run_font(run, size_pt=10.5, bold=(ri == 0))
            _set_cell_center_nowrap(cell)


def build_physical_docx_bytes(
    *,
    intro: str,
    sections: list[tuple[str, str, list[list[str]]]],
) -> bytes:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Cm, Pt

    doc = Document()
    for section in doc.sections:
        section.top_margin = Cm(2.54)
        section.bottom_margin = Cm(2.54)
        section.left_margin = Cm(2.5)
        section.right_margin = Cm(2.5)

    title = doc.add_paragraph()
    from app.bake.schema.thesis_frames import physical_heading

    _set_run_font(title.add_run(physical_heading()), size_pt=12, bold=True)

    intro_p = doc.add_paragraph()
    _set_run_font(intro_p.add_run(clean_cell(intro)), size_pt=12)

    for lead, caption, rows in sections:
        p1 = doc.add_paragraph()
        _set_run_font(p1.add_run(clean_cell(lead)), size_pt=12)
        p2 = doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        _set_run_font(p2.add_run(clean_cell(caption)), size_pt=12, bold=True)
        add_phys_table_to_doc(doc, rows)
        doc.add_paragraph()

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
