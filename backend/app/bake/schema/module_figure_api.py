"""功能图·组模型，并给序列图挑三张。
"""

from __future__ import annotations

from app.bake.schema.module_figure_match import (
    DEFAULT_MODULE_LAYOUT,
    _read_json,
    apply_proposal_hints,
    function_list_links_for_merge,
    load_module_label_patch,
    looks_latin,
    normalize_module_layout,
    re,
)

from app.bake.schema.module_figure_tree import (
    _model_by_biz,
    _model_by_identity,
    attach_module_label_gate,
)

def module_model(
    schema: dict[str, Any] | None,
    *,
    proposal_text: str = "",
    title_fallback: str = "管理系统",
    layout: str = DEFAULT_MODULE_LAYOUT,
    expand_details: bool = True,
    links: dict[str, dict[str, list[str]]] | None = None,
    separate: list[dict[str, str]] | None = None,
    function_links: list[dict[str, Any]] | None = None,
    honor_operator_fold: bool = False,
) -> dict[str, Any]:
    schema = schema if isinstance(schema, dict) else {}
    labels = schema.get("labels") if isinstance(schema.get("labels"), dict) else {}
    title = (
        str(labels.get("appName") or "").strip()
        or str(schema.get("title") or "").strip()
        or title_fallback
    )
    layout_n = normalize_module_layout(layout)
    if layout_n == "identity":
        model = _model_by_identity(
            schema,
            title=title,
            proposal_text=proposal_text,
            expand_details=expand_details,
            links=links,
            separate=separate,
            function_links=function_links,
            honor_operator_fold=honor_operator_fold,
        )
    else:
        model = _model_by_biz(schema, title=title)
    model = apply_proposal_hints(model, proposal_text)
    return attach_module_label_gate(model)


def apply_module_hide(
    model: dict[str, Any], hide_ids: set[str] | frozenset[str] | list[str] | None
) -> dict[str, Any]:
    """从图面树去掉指定 id（含子树）；不改 menus / 包内路由。根节点不可藏。"""
    hide = {str(x).strip() for x in (hide_ids or []) if str(x).strip()}
    hide.discard("root")
    if not hide or not isinstance(model, dict):
        return model

    def prune(n: dict[str, Any] | None) -> dict[str, Any] | None:
        if not isinstance(n, dict):
            return None
        nid = str(n.get("id") or "").strip()
        if nid and nid in hide:
            return None
        kids_in = n.get("children") or []
        kids_out: list[dict[str, Any]] = []
        for c in kids_in:
            kept = prune(c if isinstance(c, dict) else None)
            if kept is not None:
                kids_out.append(kept)
        out = dict(n)
        if kids_out:
            out["children"] = kids_out
        elif "children" in out:
            out.pop("children", None)
        return out

    root = model.get("root")
    if isinstance(root, dict):
        pruned = prune(root)
        if pruned is not None:
            model = dict(model)
            model["root"] = pruned
            model["module_hide"] = sorted(hide)
    return model


def build_module_model(
    workspace: Path,
    *,
    with_label_patch: bool = True,
    apply_hide: bool = True,
    proposal_text: str = "",
    layout: str = DEFAULT_MODULE_LAYOUT,
    expand_details: bool = True,
) -> dict[str, Any] | None:
    schema = _read_json(workspace / "domain.schema.json")
    if not schema:
        return None
    spec = _read_json(workspace / "spec.json")
    title_fb = str(spec.get("title") or "管理系统")
    links, separate, shown = function_list_links_for_merge(workspace)
    model = module_model(
        schema,
        proposal_text=proposal_text,
        title_fallback=title_fb,
        layout=layout,
        expand_details=expand_details,
        links=links,
        separate=separate,
        function_links=shown,
        honor_operator_fold=True,
    )
    if with_label_patch:
        raw_patch = load_module_label_patch(workspace)
        clean_patch = sanitize_module_label_patch(raw_patch)
        override_ids = set((clean_patch.get("nodes") or {}).keys())
        model = apply_module_label_patch(model, clean_patch)
        # 人工补丁也可能写回「模块」/散文 → 再跑闸；findings 标 source
        # 闸在剪枝前跑：隐藏不得用来消文案红
        model = attach_module_label_gate(model, override_ids=override_ids)
    if apply_hide:
        try:
            from app.bake.overrides import load_overrides_mirror

            mirror = load_overrides_mirror(workspace)
            hide = (mirror or {}).get("module_hide") if isinstance(mirror, dict) else None
            if hide:
                model = apply_module_hide(model, hide)
        except Exception:  # noqa: BLE001
            pass
    return model


def load_module_model(
    workspace: Path,
    *,
    proposal_text: str = "",
    layout: str = DEFAULT_MODULE_LAYOUT,
    expand_details: bool = True,
) -> dict[str, Any] | None:
    return build_module_model(
        workspace,
        with_label_patch=True,
        apply_hide=True,
        proposal_text=proposal_text,
        layout=layout,
        expand_details=expand_details,
    )


def iter_nodes(model: dict[str, Any] | None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def walk(n: dict | None) -> None:
        if not isinstance(n, dict):
            return
        out.append(n)
        for c in n.get("children") or []:
            if isinstance(c, dict):
                walk(c)

    if isinstance(model, dict):
        walk(model.get("root") if isinstance(model.get("root"), dict) else None)
    return out


def collect_module_label_gaps(model: dict[str, Any] | None) -> list[dict[str, str]]:
    gaps: list[dict[str, str]] = []
    for n in iter_nodes(model):
        lab = str(n.get("label") or "")
        if looks_latin(lab):
            gaps.append(
                {
                    "id": str(n.get("id") or ""),
                    "label": lab,
                    "source": str(n.get("source") or ""),
                }
            )
    return gaps


def sanitize_module_label_patch(
    data: dict | None,
    gaps: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    data = data or {}
    allowed = {g["id"] for g in (gaps or [])} if gaps is not None else None
    raw_nodes = data.get("nodes")
    if isinstance(raw_nodes, dict):
        items = raw_nodes
    else:
        items = {k: v for k, v in data.items() if k not in ("mode", "nodes")}
    nodes_out: dict[str, str] = {}
    for k, v in items.items():
        key = str(k).strip()
        if not key or (allowed is not None and key not in allowed):
            continue
        lab = str(v or "").strip().replace("\n", "")
        lab = re.sub(r"\s+", "", lab)
        if not lab or looks_latin(lab):
            continue
        nodes_out[key] = lab[:16]
    return {"nodes": nodes_out}


def apply_module_label_patch(model: dict[str, Any], patch: dict | None) -> dict[str, Any]:
    clean = sanitize_module_label_patch(patch)
    nmap = clean.get("nodes") or {}
    if not nmap:
        return model

    def walk(n: dict) -> None:
        nid = str(n.get("id") or "")
        if nid in nmap:
            n["label"] = nmap[nid]
        for c in n.get("children") or []:
            if isinstance(c, dict):
                walk(c)

    root = model.get("root")
    if isinstance(root, dict):
        walk(root)
        model["title"] = str(root.get("label") or model.get("title") or "")
    return model
