"""p3lean / 壳件扫描：未挂岛残留、壳 chrome、交付包洁净总闸。

从 pack_prune 拆出；对外仍经 pack_prune 再导出。
不回指 pack_prune（编排层）。
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.services.project_disk import remove_tree_reliable
from app.bake.pack_factory_notes import (
    scan_factory_notes_leaks,
    scan_foreign_domain_comment_leaks,
    scan_pack_branding_leaks,
)
from app.bake.pack_islands import (
    _INVITE_JAVA_RELS,
    _INVITE_VUE_RELS,
    _ISLANDS,
    _caps,
    _domain,
    _invite_wanted,
    _is_workbench_keep,
    _should_keep,
)
from app.bake.pack_schema_gate import _SCHEMA_GATES, _schema_gate_wanted
from app.bake.pack_health import (
    scan_archive_price_filter_fe_be_mismatch,
    scan_dangling_java_store_refs,
    scan_missing_frontend_imports,
)
from app.bake.pack_source_rewrite import _scrub_frontend_killed_refs
from app.bake.pack_workspace import _fe_src, _java_root

def _prune_portal_side_rail(
    fe: Path, spec: dict[str, Any], deleted: list[str], vue_killed: set[str]
) -> None:
    """非 marketplace：裁掉淘宝式右侧栏组件（开题/软皮未要则不进学生包）。"""
    if not fe or not fe.is_dir():
        return
    nav = str(spec.get("shell_nav_style") or "").strip().lower()
    if nav == "marketplace":
        return
    rel = "components/PortalSideRail.vue"
    rail = fe / rel
    if rail.is_file():
        remove_tree_reliable(rail)
        deleted.append(f"vue:{rel}")
        vue_killed.add(rel)
        _scrub_frontend_killed_refs(fe, {rel})


def prune_shell_chrome_in_workspace(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """按软皮裁壳件（非 marketplace 去 PortalSideRail）。清洗文案须调，勿只靠 bake。

    ``shell_nav_style`` 缺省时按域解析（医院等非 SHOP → storefront）。
    """
    workspace = Path(workspace)
    if spec is None:
        sp = workspace / "spec.json"
        if sp.is_file():
            import json

            spec = json.loads(sp.read_text(encoding="utf-8"))
        else:
            spec = {}
    assert isinstance(spec, dict)
    spec = dict(spec)
    nav = str(spec.get("shell_nav_style") or "").strip().lower()
    if not nav:
        try:
            from app.bake.shell_face import resolve_shell_nav_style

            nav = resolve_shell_nav_style(
                str(spec.get("domain") or ""),
                str(spec.get("title") or ""),
                "",
                None,
            )
            spec["shell_nav_style"] = nav
        except Exception:  # noqa: BLE001
            pass
    fe = _fe_src(workspace)
    deleted: list[str] = []
    vue_killed: set[str] = set()
    _prune_portal_side_rail(fe, spec, deleted, vue_killed)
    return deleted

def scan_forbidden_island_files(
    dest: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """扫描学生包：未挂岛却仍存在的 Java/Vue 路径（门禁用）。"""
    dest = Path(dest)
    if spec is None:
        sp = dest / "spec.json"
        if sp.is_file():
            import json

            spec = json.loads(sp.read_text(encoding="utf-8"))
        else:
            spec = {}
    assert isinstance(spec, dict)
    caps = _caps(spec)
    domain = _domain(spec)
    java_root = _java_root(dest)
    fe = _fe_src(dest)
    hits: list[str] = []

    for island in _ISLANDS:
        if _should_keep(island, caps, domain):
            continue
        if java_root:
            for rel in island.java_files:
                if rel.endswith(".vue"):
                    continue
                if _is_workbench_keep(rel, kind="java"):
                    continue
                if (java_root / rel).is_file():
                    hits.append(f"java:{rel}")
            for tname in island.types:
                for p in java_root.rglob(f"{tname}.java"):
                    rel_hit = p.relative_to(java_root).as_posix()
                    if _is_workbench_keep(rel_hit, kind="java"):
                        continue
                    hits.append(f"java:{rel_hit}")
        if fe:
            for rel in island.vue_files:
                rel_n = rel.replace("\\", "/")
                if _is_workbench_keep(rel_n, kind="vue"):
                    continue
                if (fe / rel_n).is_file():
                    hits.append(f"vue:{rel_n}")
    if not _invite_wanted(spec):
        if java_root:
            for rel in _INVITE_JAVA_RELS:
                if (java_root / rel).is_file():
                    hits.append(f"java:{rel}")
        if fe:
            for rel in _INVITE_VUE_RELS:
                rel_n = rel.replace("\\", "/")
                if (fe / rel_n).is_file():
                    hits.append(f"vue:{rel_n}")
    for gate in _SCHEMA_GATES:
        if _schema_gate_wanted(gate, spec):
            continue
        if java_root:
            for rel in gate.java_files:
                if (java_root / rel).is_file():
                    hits.append(f"java:{rel}")
        if fe:
            for rel in gate.vue_files:
                rel_n = rel.replace("\\", "/")
                if (fe / rel_n).is_file():
                    hits.append(f"vue:{rel_n}")
    return sorted(set(hits))


def scan_shell_chrome_leaks(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """壳件与软皮不符：如非 marketplace 仍带 PortalSideRail。"""
    workspace = Path(workspace)
    if spec is None:
        sp = workspace / "spec.json"
        if sp.is_file():
            import json

            spec = json.loads(sp.read_text(encoding="utf-8"))
        else:
            spec = {}
    assert isinstance(spec, dict)
    hits: list[str] = []
    fe = _fe_src(workspace)
    if not fe:
        return hits
    nav = str(spec.get("shell_nav_style") or "").strip().lower()
    rail = fe / "components" / "PortalSideRail.vue"
    if nav != "marketplace" and rail.is_file():
        hits.append("vue:components/PortalSideRail.vue")
    return hits


def evaluate_pack_lean_gate(
    workspace: Path, spec: dict[str, Any] | None = None
) -> dict[str, Any]:
    """p3lean：未挂岛无残留 + 无工厂注记 + 无异域注释 + 无骨架品牌残留 + 无断引用 + 壳件对齐 + 无死依赖 + 库名/单启动类 + README 无假表 + 详情主脸无异域 + 账户脸无异域 + 无异域行业肤 + AppPolicy/Binder 策略面 + 无工厂栈全类名（JDK/Spring/MyBatis/Jackson…）。"""
    from app.bake.account_face_prune import scan_account_face_leaks_in_workspace
    from app.bake.archive_detail_prune import scan_archive_detail_leaks_in_workspace
    from app.bake.pack_deps import (
        scan_dead_declared_deps,
        scan_delivery_identity_issues,
        scan_readme_schema_phantoms,
    )
    from app.bake.api_style import scan_api_style_fe_be_mismatch
    from app.bake.pack_themes import scan_foreign_theme_leaks
    from app.bake.policy_lean import scan_policy_lean_leaks

    hits = scan_forbidden_island_files(workspace, spec)
    notes = scan_factory_notes_leaks(workspace)
    foreign_notes = scan_foreign_domain_comment_leaks(workspace, spec)
    branding = scan_pack_branding_leaks(workspace)
    missing_imports = scan_missing_frontend_imports(workspace)
    chrome = scan_shell_chrome_leaks(workspace, spec)
    dead = scan_dead_declared_deps(workspace, spec)
    identity = scan_delivery_identity_issues(workspace)
    phantoms = scan_readme_schema_phantoms(workspace)
    detail_face = scan_archive_detail_leaks_in_workspace(workspace, spec)
    account_face = scan_account_face_leaks_in_workspace(workspace, spec)
    themes = scan_foreign_theme_leaks(workspace, spec)
    api_style = scan_api_style_fe_be_mismatch(workspace)
    archive_price = scan_archive_price_filter_fe_be_mismatch(workspace)
    policy_lean = scan_policy_lean_leaks(workspace, spec)
    dangling_stores = scan_dangling_java_store_refs(workspace)
    from app.bake.pack_source_rewrite import scan_java_fqcn_leaks

    java_fqcn = scan_java_fqcn_leaks(workspace)
    ok = (
        not hits
        and not notes
        and not foreign_notes
        and not branding
        and not missing_imports
        and not chrome
        and not dead
        and not identity
        and not phantoms
        and not detail_face
        and not account_face
        and not themes
        and not api_style
        and not archive_price
        and not policy_lean
        and not dangling_stores
        and not java_fqcn
    )
    def _count(label: str, items: list[str]) -> None:
        """列表摘要只报件数；完整路径只进 detail，由「查看全文」弹层列。"""
        if items:
            parts.append(f"{label} {len(items)} 处")

    parts: list[str] = []
    _count("未挂岛残留", hits)
    _count("工厂注记", notes)
    _count("异域注释", foreign_notes)
    _count("骨架品牌残留", branding)
    _count("前端断引用", missing_imports)
    _count("壳件不符", chrome)
    _count("死依赖", dead)
    _count("交付身份", identity)
    _count("README 假表/列", phantoms)
    _count("详情异域残留", detail_face)
    _count("账户脸异域残留", account_face)
    if themes:
        missing = [t for t in themes if str(t).startswith("theme_missing")]
        foreign = [t for t in themes if t not in missing]
        _count("本题行业肤缺失", missing)
        _count("异域行业肤", foreign)
    _count("接口风格拧了", api_style)
    _count("档案价筛前后端拧了", archive_price)
    _count("策略面异域/死字段", policy_lean)
    _count("Java 断 Store", dangling_stores)
    _count("工厂栈全类名", java_fqcn)
    desc = "；".join(parts) if parts else "交付包洁净"
    return {
        "ok": ok,
        "label": "交付包洁净检查",
        "desc": desc,
        "detail": {
            "forbidden": list(hits),
            "factory_notes": list(notes),
            "foreign_domain_comments": list(foreign_notes),
            "branding": list(branding),
            "missing_imports": list(missing_imports),
            "chrome": list(chrome),
            "dead_deps": list(dead),
            "identity": list(identity),
            "readme_phantoms": list(phantoms),
            "archive_detail_face": list(detail_face),
            "account_face": list(account_face),
            "foreign_themes": list(themes),
            "api_style": list(api_style),
            "archive_price": list(archive_price),
            "policy_lean": list(policy_lean),
            "dangling_stores": list(dangling_stores),
            "java_fqcn": list(java_fqcn),
            "count": len(hits)
            + len(notes)
            + len(foreign_notes)
            + len(branding)
            + len(missing_imports)
            + len(chrome)
            + len(dead)
            + len(identity)
            + len(phantoms)
            + len(detail_face)
            + len(account_face)
            + len(themes)
            + len(api_style)
            + len(archive_price)
            + len(policy_lean)
            + len(dangling_stores)
            + len(java_fqcn),
        },
    }
