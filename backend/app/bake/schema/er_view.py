"""人工拖过的 E-R 图：按当前表结构指纹存整张 SVG。

指纹对得上才在打开时盖过自动排版。网格不在这张 SVG 里。
也可从 SVG 抽出框心坐标，供 Draw.io 导出对齐厂内手调/预览。
"""

from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from app.bake.schema.diagram_cache import param_key, source_fingerprint

_DIR = Path("islands") / "er_view"
_MAX_SVG = 1_500_000
_SVG_RE = re.compile(r"<svg\b", re.I)
_TRANSLATE_RE = re.compile(
    r"translate\(\s*([-\d.]+)(?:[,\s]+)([-\d.]+)\s*\)",
    re.I,
)


def view_params(
    mode: str,
    entity: str | None,
    *,
    display: str = "sample",
) -> dict[str, str]:
    mode_n = "part" if (mode or "").strip().lower() == "part" else "total"
    ent = (entity or "").strip() if mode_n == "part" else ""
    disp = "full" if str(display or "").strip().lower() == "full" else "sample"
    return {"mode": mode_n, "entity": ent, "display": disp}


def _path(
    workspace: Path,
    mode: str,
    entity: str | None,
    *,
    display: str = "sample",
) -> Path:
    return Path(workspace) / _DIR / f"{param_key(view_params(mode, entity, display=display))}.json"


def load_user_svg(
    workspace: Path,
    mode: str,
    entity: str | None,
    *,
    display: str = "sample",
) -> str | None:
    """指纹一致才返回用户 SVG，否则当没存过。"""
    path = _path(workspace, mode, entity, display=display)
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    if data.get("fingerprint") != source_fingerprint(workspace, "er"):
        return None
    svg = data.get("svg")
    if not isinstance(svg, str) or not _SVG_RE.search(svg):
        return None
    if "<script" in svg.lower():
        return None
    return svg


def save_user_svg(
    workspace: Path,
    mode: str,
    entity: str | None,
    svg: str,
    *,
    display: str = "sample",
) -> dict[str, Any]:
    text = (svg or "").strip()
    if len(text) > _MAX_SVG or not _SVG_RE.search(text) or "<script" in text.lower():
        raise ValueError("不是可保存的 E-R 图")
    path = _path(workspace, mode, entity, display=display)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": 1,
        "fingerprint": source_fingerprint(workspace, "er"),
        "svg": text,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return {"ok": True, "bytes": len(text)}


def clear_user_svg(
    workspace: Path,
    mode: str,
    entity: str | None,
    *,
    display: str = "sample",
) -> bool:
    path = _path(workspace, mode, entity, display=display)
    if not path.is_file():
        return False
    path.unlink()
    return True


def _svg_local(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _svg_translate(transform: str | None) -> tuple[float, float]:
    m = _TRANSLATE_RE.search(transform or "")
    if not m:
        return 0.0, 0.0
    return float(m.group(1)), float(m.group(2))


def _svg_text(el: ET.Element) -> str:
    parts: list[str] = []
    for node in el.iter():
        if _svg_local(node.tag) == "text" and node.text:
            parts.append(str(node.text).strip())
    return "".join(parts).strip()


def layout_boxes_from_er_svg(svg: str | None) -> dict[str, Any]:
    """从厂内 E-R SVG（含手调 transform）抽出节点框。

    返回::
        {
          "entities": {表名: {cx, cy, hw, hh}},
          "rels": [{left, right, label, cx, cy, hw, hh}],
          "attrs": { "表.列": {cx, cy, rx, ry} },
        }
    解析失败或无节点 → 空字典字段，调用方回退栅格排版。
    """
    empty: dict[str, Any] = {"entities": {}, "rels": [], "attrs": {}}
    text = (svg or "").strip()
    if not text or not _SVG_RE.search(text):
        return empty
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return empty

    entities: dict[str, dict[str, float]] = {}
    rels: list[dict[str, Any]] = []
    attrs: dict[str, dict[str, float]] = {}

    for el in root.iter():
        if _svg_local(el.tag) != "g":
            continue
        cls = str(el.get("class") or "")
        if "er-node" not in cls.split():
            continue
        kind = str(el.get("data-kind") or "").strip()
        nid = str(el.get("data-id") or "").strip()
        if not nid:
            continue
        dx, dy = _svg_translate(el.get("transform"))
        try:
            cx = float(el.get("data-cx") or 0) + dx
            cy = float(el.get("data-cy") or 0) + dy
        except (TypeError, ValueError):
            continue

        if kind == "entity" and nid.startswith("entity:"):
            name = nid[7:]
            try:
                hw = float(el.get("data-hw") or 40)
                hh = float(el.get("data-hh") or 22)
            except (TypeError, ValueError):
                hw, hh = 40.0, 22.0
            entities[name] = {"cx": cx, "cy": cy, "hw": hw, "hh": hh}
        elif kind == "rel":
            left = str(el.get("data-left") or "")
            right = str(el.get("data-right") or "")
            if left.startswith("entity:"):
                left = left[7:]
            if right.startswith("entity:"):
                right = right[7:]
            try:
                hw = float(el.get("data-hw") or 36)
                hh = float(el.get("data-hh") or 22)
            except (TypeError, ValueError):
                hw, hh = 36.0, 22.0
            rels.append(
                {
                    "left": left,
                    "right": right,
                    "label": _svg_text(el),
                    "cx": cx,
                    "cy": cy,
                    "hw": hw,
                    "hh": hh,
                }
            )
        elif kind == "attr" and nid.startswith("attr:"):
            key = nid[5:]  # table.col
            try:
                rx = float(el.get("data-rx") or 28)
                ry = float(el.get("data-ry") or 14)
            except (TypeError, ValueError):
                rx, ry = 28.0, 14.0
            attrs[key] = {"cx": cx, "cy": cy, "rx": rx, "ry": ry}

    return {"entities": entities, "rels": rels, "attrs": attrs}


def reroute_er_from_svg(
    model: dict[str, Any],
    svg: str,
    *,
    mode: str = "total",
    entity: str | None = None,
) -> str:
    """框心冻结，只重算联系折线（对齐类图人工坐标后零交叉重路由）。

    总图：从当前 SVG 抽实体框心 → ``render_er_svg(..., fixed_entity_pos=…)``。
    属性图无联系折线可整理，原样重画。
    """
    from app.bake.schema.er_paint import render_er_svg

    mode_n = "part" if (mode or "").strip().lower() == "part" else "total"
    if mode_n == "part":
        return render_er_svg(model, mode="part", entity=entity)

    geo = layout_boxes_from_er_svg(svg)
    ents = geo.get("entities") or {}
    fixed: dict[str, tuple[float, float]] = {}
    for name, box in ents.items():
        if not isinstance(box, dict):
            continue
        try:
            fixed[str(name)] = (float(box["cx"]), float(box["cy"]))
        except (KeyError, TypeError, ValueError):
            continue
    if len(fixed) < 2:
        raise ValueError("当前图无法整理连线（实体框不足）")
    return render_er_svg(model, mode="total", fixed_entity_pos=fixed)
