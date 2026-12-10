"""论文材料表 HTML：校模板三线表。

口径（GB/T 7713 常见三线表）：
- 第一条线：表顶粗横线
- 第二条线：栏头下（或左右字段表的首行下）粗横线
- 最后一条线：表底粗横线
- 无竖线、无行间细线
- 白底黑字、宋体；禁止 ``border="1"`` 全框线

仅服务论文材料导出 / 粘贴 Word，不进学生包业务 UI。
"""

from __future__ import annotations

import re
from typing import Literal

THICK = "1.5pt solid #000"
NONE = "none"

WORD_P = (
    "margin:0 0 6pt;color:#000;background:#fff;"
    "font-size:12pt;font-family:宋体,SimSun,serif;line-height:1.5;"
)

# 物理八列表：固定正文宽度（约 A4 版心），禁止 width:100% 被 Word 压窄后拦腰断词
WORD_TABLE = (
    "border-collapse:collapse;border:none;width:100%;"
    "font-size:10.5pt;font-family:宋体,SimSun,serif;color:#000;background:#fff;"
    "margin:0 0 12pt;page-break-inside:avoid;"
)

Align = Literal["left", "center", "right"]


def html_esc(s: str) -> str:
    return (
        str(s or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def word_joiner_latin(s: str) -> str:
    """英文标识符插入 Word Joiner，强制 Word/WPS 不在词中折行。"""
    text = str(s or "")
    if not text:
        return text
    out: list[str] = []
    for i, ch in enumerate(text):
        out.append(ch)
        nxt = text[i + 1] if i + 1 < len(text) else ""
        if ch.isascii() and (ch.isalnum() or ch == "_") and nxt and nxt.isascii() and (
            nxt.isalnum() or nxt == "_"
        ):
            out.append("\u2060")
    return "".join(out)


def _cell_border_css(*, is_header_row: bool, is_first_row: bool, is_last_row: bool) -> str:
    top = THICK if (is_header_row or is_first_row) else NONE
    bottom = THICK if (is_header_row or is_last_row) else NONE
    return (
        f"border-top:{top};border-bottom:{bottom};"
        "border-left:none;border-right:none;"
    )


def th_style(
    *,
    is_header_row: bool = True,
    is_first_row: bool = True,
    is_last_row: bool = False,
    align: Align = "center",
    nowrap: bool = True,
    width: str = "",
    font_size: str = "10.5pt",
) -> str:
    parts = [
        _cell_border_css(
            is_header_row=is_header_row,
            is_first_row=is_first_row,
            is_last_row=is_last_row,
        ),
        "padding:3pt 4pt;vertical-align:middle;",
        f"text-align:{align};font-weight:bold;color:#000;background:#fff;",
        f"font-size:{font_size};font-family:宋体,SimSun,serif;",
        "word-break:keep-all;mso-line-break-override:none;",
    ]
    if nowrap:
        parts.append("white-space:nowrap;")
    if width:
        parts.append(f"width:{width};")
    return "".join(parts)


def td_style(
    *,
    is_header_row: bool = False,
    is_first_row: bool = False,
    is_last_row: bool = False,
    align: Align = "center",
    font_size: str = "10.5pt",
    vertical: str = "middle",
    nowrap: bool = False,
    width: str = "",
) -> str:
    parts = [
        _cell_border_css(
            is_header_row=is_header_row,
            is_first_row=is_first_row,
            is_last_row=is_last_row,
        ),
        f"padding:3pt 4pt;vertical-align:{vertical};text-align:{align};",
        "font-weight:normal;color:#000;background:#fff;",
        f"font-size:{font_size};font-family:宋体,SimSun,serif;",
        "word-break:keep-all;mso-line-break-override:none;",
    ]
    if nowrap:
        parts.append("white-space:nowrap;")
    if width:
        parts.append(f"width:{width};")
    return "".join(parts)


def table_open(
    *,
    font_size: str = "10.5pt",
    table_layout: str = "",
    width: str = "",
) -> str:
    style = WORD_TABLE.replace("font-size:10.5pt", f"font-size:{font_size}")
    # 默认 auto：按单元格内容分配列宽（对齐样例）；仅调用方显式要求才 fixed
    if table_layout:
        style = f"table-layout:{table_layout};" + style
    if width:
        # 已有 width:100% 时替换，避免重复
        if "width:" in style:
            style = re.sub(r"width:[^;]+;", f"width:{width};", style, count=1)
        else:
            style = f"width:{width};" + style
    return (
        f'<table class="thesis-three-line" border="0" cellspacing="0" '
        f'cellpadding="0" style="{style}">'
    )


def rows_to_html_table(
    rows: list[list[str]],
    *,
    td_align: Align = "center",
    th_align: Align = "center",
    font_size: str = "10.5pt",
    escape: bool = True,
    col_widths: list[str] | None = None,
    td_nowrap: bool | list[bool] = False,
    table_width: str = "",
    protect_latin: bool = False,
) -> str:
    """首行表头的网格表（测例 / 物理设计等）。

    物理八列表请传 ``col_widths`` + 全列 ``td_nowrap`` + ``table_width``，
    并 ``protect_latin=True``，避免 Word 把 lead_text 拆成 lead_te/xt。
    """
    if not rows:
        return ""
    head, *body = rows
    ncols = len(head)
    widths = list(col_widths or [])
    while len(widths) < ncols:
        widths.append("")
    if isinstance(td_nowrap, bool):
        nowrap_flags = [td_nowrap] * ncols
    else:
        nowrap_flags = list(td_nowrap)
        while len(nowrap_flags) < ncols:
            nowrap_flags.append(False)

    def _cell_html(raw: str, *, join_latin: bool) -> str:
        text = str(raw if raw is not None else "")
        if not text.strip():
            return "&nbsp;"
        if join_latin:
            text = word_joiner_latin(text)
        return html_esc(text) if escape else text

    th_cells: list[str] = []
    for i, c in enumerate(head):
        th_css = th_style(
            font_size=font_size,
            align=th_align,
            nowrap=True,
            width=widths[i],
        )
        # HTML nowrap 属性：WPS/旧 Word 比纯 CSS 更认
        th_cells.append(
            f'<th nowrap="nowrap" style="{th_css}">'
            f"{_cell_html(c, join_latin=False)}</th>"
        )
    trs = [f"<tr>{''.join(th_cells)}</tr>"]
    n = len(body)
    for ri, r in enumerate(body):
        last = ri == n - 1
        cells = list(r) + [""] * max(0, ncols - len(r))
        tds: list[str] = []
        for i, c in enumerate(cells[:ncols]):
            nw = nowrap_flags[i]
            td_css = td_style(
                is_last_row=last,
                align=td_align,
                font_size=font_size,
                nowrap=nw,
                width=widths[i],
            )
            attr = ' nowrap="nowrap"' if nw else ""
            tds.append(
                f"<td{attr} style=\"{td_css}\">"
                f"{_cell_html(c, join_latin=protect_latin)}</td>"
            )
        trs.append(f"<tr>{''.join(tds)}</tr>")

    # 有显式列宽才 fixed；否则 auto，让 Word 像样例一样按内容撑列
    layout = "fixed" if any(widths) else ""
    colgroup = ""
    if any(widths):
        colgroup = "<colgroup>" + "".join(
            f'<col width="{w}" style="width:{w};" />' if w else "<col />"
            for w in widths[:ncols]
        ) + "</colgroup>"
    return (
        table_open(font_size=font_size, table_layout=layout, width=table_width)
        + colgroup
        + "".join(trs)
        + "</table>"
    )


def kv_rows_to_html_table(
    pairs: list[tuple[str, str]],
    *,
    label_width: str = "88pt",
    font_size: str = "12pt",
    value_align: Align = "left",
) -> str:
    """左右「字段名 | 内容」表（用例描述表）。首行当下栏头：顶/首行下/底三条粗横线。"""
    if not pairs:
        return ""
    trs: list[str] = []
    n = len(pairs)
    for i, (label, value) in enumerate(pairs):
        first = i == 0
        last = i == n - 1
        th_css = th_style(
            is_header_row=first,
            is_first_row=first,
            is_last_row=last,
            align="center",
            width=label_width,
            font_size=font_size,
        )
        td_css = td_style(
            is_header_row=first,
            is_first_row=first,
            is_last_row=last,
            align=value_align,
            font_size=font_size,
            vertical="top",
        )
        trs.append(
            f"<tr><th style=\"{th_css}\">{html_esc(label)}</th>"
            f'<td style="{td_css}">{value}</td></tr>'
        )
    return table_open(font_size=font_size) + "<tbody>" + "".join(trs) + "</tbody></table>"


def wrap_word_html(inner: str) -> str:
    """整页白底黑字，带 Word 命名空间，减少 WPS/Word 粘贴乱折。"""
    return (
        "<html xmlns:o=\"urn:schemas-microsoft-com:office:office\" "
        "xmlns:w=\"urn:schemas-microsoft-com:office:word\" "
        "xmlns=\"http://www.w3.org/TR/REC-html40\">"
        "<head><meta charset=\"utf-8\">"
        "<style>"
        "table.thesis-three-line td,table.thesis-three-line th"
        "{mso-line-break-override:none;}"
        "</style>"
        "<!--[if gte mso 9]><xml><w:WordDocument>"
        "<w:View>Print</w:View><w:Zoom>100</w:Zoom>"
        "<w:DoNotOptimizeForBrowser/>"
        "</w:WordDocument></xml><![endif]-->"
        "</head>"
        '<body lang="ZH-CN" style="color:#000;background:#fff;margin:12pt;'
        'font-family:宋体,SimSun,serif;font-size:12pt;">'
        f"{inner}</body></html>"
    )


_BODY_INNER_RE = re.compile(r"<body[^>]*>(.*)</body>", re.I | re.S)


def html_body_inner(doc: str) -> str:
    """预览用：去掉 html/body 壳，只取正文。"""
    s = str(doc or "")
    m = _BODY_INNER_RE.search(s)
    return (m.group(1) if m else s).strip()
