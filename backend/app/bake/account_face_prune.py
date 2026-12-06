"""账户中心脸：按 domain_group / shell_nav / trade_surface 只留本包脸。

骨架保留全脸 CSS + accountFaceCopy 表；出包后学生源码不得残留
「我的观影 / 借阅证」等异域标题与未挂脸 CSS 块。
layout_heal 会回拷完整 accountFace.css，须在 heal 后再跑本模块。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

ACCOUNT_FACE_CSS_REL = "styles/accountFace.css"
PORTAL_SHELL_NAV_REL = "utils/portalShellNav.js"

Face = str

# 与 portalShellNav.accountFaceFromDelivered 对齐
_GROUP_FACE: dict[str, Face] = {
    "borrow": "reader",
    "content": "desk",
    "ticket": "service",
    "approve": "inbox",
    "reserve": "booking",
    "apply": "event",
    "follow": "crm",
    "interact": "record",
}

# 异域可见标题（本脸自身不进 poison）
_FACE_TITLES: dict[Face, tuple[str, ...]] = {
    "stall": ("我的账户",),
    "member": ("会员中心",),
    "showcard": ("我的观影", "我的观演"),
    "reader": ("借阅证",),
    "desk": ("我的书桌",),
    "service": ("服务台",),
    "inbox": ("办公设置",),
    "booking": ("预约设置",),
    "event": ("活动设置",),
    "crm": ("我的档案",),
    "record": ("学习档案",),
    "plain": ("账户中心",),
}

_FACE_LEADS: dict[Face, str] = {
    "stall": "收藏、地址和优惠相关入口都在这里。",
    "member": "收藏、优惠和资料入口都在这里。",
    "showcard": "资料与安全设置；订票相关入口也在下面。",
    "reader": "资料与借阅相关入口都在这里。",
    "desk": "收藏和文稿入口在下面。",
    "service": "联系方式、安全设置与工单相关入口都在这里。",
    "inbox": "资料、安全与待办相关入口都在这里。",
    "booking": "资料与预约相关入口都在这里。",
    "event": "报名资料与活动相关入口都在这里。",
    "crm": "联系人资料与相关入口都在这里。",
    "record": "资料与试卷错题相关入口都在这里。",
    "plain": "资料与账户相关入口都在这里。",
}

_ALL_FACES: tuple[Face, ...] = tuple(_FACE_TITLES.keys())


def _spec_dict(spec: dict[str, Any] | None) -> dict[str, Any]:
    return dict(spec) if isinstance(spec, dict) else {}


def resolve_account_face(spec: dict[str, Any] | None) -> Face:
    """与前端 accountFaceFromDelivered 同口径。"""
    s = _spec_dict(spec)
    group = str(s.get("domain_group") or "").strip()
    if not group:
        domain = str(s.get("domain") or "").strip()
        if domain:
            try:
                from app.bake.domains import domain_group_of

                group = domain_group_of(domain)
            except Exception:  # noqa: BLE001
                group = "fallback"
    style = str(s.get("shell_nav_style") or "").strip().lower()
    if style not in ("marketplace", "storefront"):
        style = "storefront"
    trade = str(s.get("trade_surface_style") or "").strip()
    if group == "trade":
        if style == "marketplace":
            return "stall"
        if trade == "showtime":
            return "showcard"
        return "member"
    return _GROUP_FACE.get(group, "plain")


def forbidden_account_face_titles(face: Face) -> tuple[str, ...]:
    """本脸以外的账户标题（源码可见）。"""
    keep = {face, "plain"} if face != "plain" else {"plain"}
    hits: list[str] = []
    for fid, titles in _FACE_TITLES.items():
        if fid in keep:
            continue
        hits.extend(titles)
    return tuple(hits)


def scrub_account_face_css(text: str, face: Face) -> str:
    """只留通用 [data-account-face] + 本脸 + plain。"""
    if not text or "[data-account-face" not in text:
        return text
    keep = {face, "plain"} if face != "plain" else {"plain"}
    # 按「—— 分区注释」切开；首段为通用变量
    parts = re.split(r"(?=\n/\* ——)", text)
    if len(parts) <= 1:
        # 无分区注释：按脸选择器删块较难，退化为删异域选择器行族
        return _drop_foreign_face_selectors(text, keep)
    out: list[str] = [parts[0]]
    for chunk in parts[1:]:
        m = re.search(r"\[data-account-face=['\"](\w+)['\"]\]", chunk)
        if not m:
            out.append(chunk)
            continue
        if m.group(1) in keep:
            out.append(chunk)
    lean = "".join(out)
    lean = re.sub(r"\n{3,}", "\n\n", lean)
    return lean if lean.strip() else text


def _drop_foreign_face_selectors(text: str, keep: set[str]) -> str:
    for fid in _ALL_FACES:
        if fid in keep:
            continue
        # 删掉含该脸选择器的规则块（含前置分区注释）
        text = re.sub(
            rf"(?:/\* ——[^*]*\*/\s*)?(?:[^\n]*\[data-account-face=['\"]{re.escape(fid)}['\"]\][^\n]*\{{[^}}]*\}}\s*)+",
            "",
            text,
        )
        text = re.sub(
            rf"[^\n]*\[data-account-face=['\"]{re.escape(fid)}['\"]\][^\n]*\{{[^}}]*\}}\s*",
            "",
            text,
        )
    return re.sub(r"\n{3,}", "\n\n", text)


def _account_face_from_delivered_fn(face: Face) -> str:
    """只保留本脸可达分支；异域 showcard/reader 等键不得进学生包。"""
    if face == "stall":
        return (
            "export function accountFaceFromDelivered(delivered = APP_DELIVERED) {\n"
            "  const group = domainGroupFromDelivered(delivered)\n"
            "  const style = shellNavStyleFromDelivered(delivered)\n"
            "  if (group === 'trade' && style === 'marketplace') return 'stall'\n"
            "  return 'plain'\n"
            "}\n"
        )
    if face == "member":
        return (
            "export function accountFaceFromDelivered(delivered = APP_DELIVERED) {\n"
            "  const group = domainGroupFromDelivered(delivered)\n"
            "  const style = shellNavStyleFromDelivered(delivered)\n"
            "  if (group === 'trade' && style !== 'marketplace') return 'member'\n"
            "  return 'plain'\n"
            "}\n"
        )
    if face == "showcard":
        return (
            "export function accountFaceFromDelivered(delivered = APP_DELIVERED) {\n"
            "  const group = domainGroupFromDelivered(delivered)\n"
            "  const trade = String(delivered?.tradeSurfaceStyle || '').trim()\n"
            "  if (group === 'trade' && trade === 'showtime') return 'showcard'\n"
            "  return 'plain'\n"
            "}\n"
        )
    group = next((g for g, f in _GROUP_FACE.items() if f == face), None)
    if group:
        return (
            "export function accountFaceFromDelivered(delivered = APP_DELIVERED) {\n"
            "  const group = domainGroupFromDelivered(delivered)\n"
            f"  if (group === '{group}') return '{face}'\n"
            "  return 'plain'\n"
            "}\n"
        )
    return (
        "export function accountFaceFromDelivered(delivered = APP_DELIVERED) {\n"
        "  return 'plain'\n"
        "}\n"
    )


def scrub_account_face_copy_js(text: str, face: Face) -> str:
    """accountFaceFromDelivered 连键剃 + accountFaceCopy 表只留本脸 + plain。"""
    if "accountFaceFromDelivered" not in text and "accountFaceCopy" not in text:
        return text
    keep = {face, "plain"} if face != "plain" else {"plain"}

    # 1) 解析函数连异域键一起剃
    from_pat = re.compile(
        r"export function accountFaceFromDelivered\([\s\S]*?\n\}\n",
        re.M,
    )
    if from_pat.search(text):
        text = from_pat.sub(_account_face_from_delivered_fn(face), text, count=1)

    if "accountFaceCopy" not in text or "const table =" not in text:
        return text

    # 重建精简文案表
    entries: list[str] = []
    for fid in (face, "plain") if face != "plain" else ("plain",):
        if fid not in keep:
            continue
        title = _FACE_TITLES[fid][0]
        lead = _FACE_LEADS[fid]
        if fid == "showcard":
            entries.append(
                "    showcard: {\n"
                "      title: cinemaFaceFromDelivered(delivered) === 'performance' "
                "? '我的观演' : '我的观影',\n"
                "      lead: '资料与安全设置；订票相关入口也在下面。',\n"
                "    },"
            )
        else:
            entries.append(
                f"    {fid}: {{ title: '{title}', lead: '{lead}' }},"
            )
    table_body = "\n".join(entries)

    if face == "showcard":
        new_fn = (
            "/** 演艺皮用观演，影院皮用观影 */\n"
            "function cinemaFaceFromDelivered(delivered = APP_DELIVERED) {\n"
            "  const s = delivered?.schema || {}\n"
            "  return String(s.cinemaFace || s.labels?.cinemaFace || '').trim() || 'cinema'\n"
            "}\n"
            "\n"
            "/** 脸对应的短文案（标题/导语）；须学生可见口语 */\n"
            "export function accountFaceCopy(face, delivered = APP_DELIVERED) {\n"
            "  const f = String(face || 'plain')\n"
            f"  const table = {{\n{table_body}\n  }}\n"
            "  return table[f] || table.plain\n"
            "}\n"
        )
    else:
        new_fn = (
            "/** 脸对应的短文案（标题/导语）；须学生可见口语 */\n"
            "export function accountFaceCopy(face, delivered = APP_DELIVERED) {\n"
            "  const f = String(face || 'plain')\n"
            f"  const table = {{\n{table_body}\n  }}\n"
            "  return table[f] || table.plain\n"
            "}\n"
        )

    # 替换 cinemaFaceFromDelivered（若有）+ accountFaceCopy 整段
    pat = re.compile(
        r"(?:/\*\* 演艺皮用观演[\s\S]*?\*/\s*)?"
        r"(?:function cinemaFaceFromDelivered[\s\S]*?\n\}\n\s*)?"
        r"/\*\* 脸对应的短文案[\s\S]*?\*/\s*"
        r"export function accountFaceCopy\([\s\S]*?\n\}\n",
        re.M,
    )
    if pat.search(text):
        return pat.sub(new_fn, text, count=1)
    table_pat = re.compile(
        r"const table = \{[\s\S]*?\n  \}",
        re.M,
    )
    if table_pat.search(text):
        text = table_pat.sub(f"const table = {{\n{table_body}\n  }}", text, count=1)
        if face != "showcard":
            text = re.sub(
                r"/\*\* 演艺皮用观演[\s\S]*?\*/\s*"
                r"function cinemaFaceFromDelivered[\s\S]*?\n\}\n\s*",
                "",
                text,
                count=1,
            )
            text = re.sub(
                r"const showTitle = [\s\S]*?const showLead =[\s\S]*?\n",
                "",
                text,
                count=1,
            )
        return text
    return text


def scan_account_face_leaks(text_css: str, text_js: str, face: Face) -> list[str]:
    """返回异域残留标记（CSS 选择器 / 可见标题 / FromDelivered 异域键）。"""
    hits: list[str] = []
    keep = {face, "plain"} if face != "plain" else {"plain"}
    for fid in _ALL_FACES:
        if fid in keep:
            continue
        needle = f"[data-account-face='{fid}']"
        needle2 = f'[data-account-face="{fid}"]'
        if needle in text_css or needle2 in text_css:
            hits.append(f"css:{fid}")
    for title in forbidden_account_face_titles(face):
        if title in text_js:
            hits.append(f"js:{title}")
    # 只扫 accountFaceFromDelivered 正文，避免 shellMode 的 cinema 等误伤
    start = text_js.find("export function accountFaceFromDelivered")
    if start >= 0:
        end = text_js.find("\nexport function ", start + 10)
        if end < 0:
            end = text_js.find("\nfunction cinemaFaceFromDelivered", start + 10)
        if end < 0:
            end = text_js.find("\n/** 脸对应的短文案", start + 10)
        if end < 0:
            end = start + 800
        block = text_js[start:end]
        for fid in _ALL_FACES:
            if fid in keep:
                continue
            if f"'{fid}'" in block or f'"{fid}"' in block:
                hits.append(f"js:face:{fid}")
    return hits


def prune_account_face_in_workspace(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """剪账户脸 CSS + portalShellNav 文案表；返回变更笔记。"""
    ws = Path(workspace)
    fe = ws / "frontend" / "src"
    if not fe.is_dir():
        return []
    face = resolve_account_face(spec)
    notes: list[str] = []

    css_path = fe / ACCOUNT_FACE_CSS_REL
    if css_path.is_file():
        raw = css_path.read_text(encoding="utf-8")
        new = scrub_account_face_css(raw, face)
        if new != raw:
            css_path.write_text(new, encoding="utf-8", newline="\n")
            notes.append(f"scrub:accountFace.css:{face}")

    js_path = fe / PORTAL_SHELL_NAV_REL
    if js_path.is_file():
        raw = js_path.read_text(encoding="utf-8")
        new = scrub_account_face_copy_js(raw, face)
        if new != raw:
            js_path.write_text(new, encoding="utf-8", newline="\n")
            notes.append(f"scrub:portalShellNav.accountFace:{face}")

    return notes


def scan_account_face_leaks_in_workspace(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """p3lean：账户脸异域残留。"""
    ws = Path(workspace)
    fe = ws / "frontend" / "src"
    css_path = fe / ACCOUNT_FACE_CSS_REL
    js_path = fe / PORTAL_SHELL_NAV_REL
    if not css_path.is_file() and not js_path.is_file():
        return []
    face = resolve_account_face(spec)
    css = css_path.read_text(encoding="utf-8") if css_path.is_file() else ""
    js = js_path.read_text(encoding="utf-8") if js_path.is_file() else ""
    return [
        f"account_face:{m}" for m in scan_account_face_leaks(css, js, face)
    ]
