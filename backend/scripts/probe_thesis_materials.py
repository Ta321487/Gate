"""按域读论文材料（与项目接口同一套加载函数）。

HTTP 接口按已有项目读 workspace，没有「68 域」目录。本脚本为每个域写临时
domain.schema.json + 该域 SQL 模板，再调用接口背后的 load_* / rubric。

不读系统实现截图。不画 SVG / draw.io（几何另算）。用域默认题名，不扫题名分叉皮。

在 backend 目录运行::

    .\\.venv\\Scripts\\python.exe scripts\\probe_thesis_materials.py
    .\\.venv\\Scripts\\python.exe scripts\\probe_thesis_materials.py --domain DOM-SHOP
    .\\.venv\\Scripts\\python.exe scripts\\probe_thesis_materials.py --canary

报告写到仓库 data/thesis_material_probe.json。有 error 或材料缺失时退出码为 1。
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import Any

_BACKEND = Path(__file__).resolve().parents[1]
_ROOT = _BACKEND.parent
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from app.bake.domain_schema import build_domain_schema  # noqa: E402
from app.bake.domains import AUDIT_GROUP_CANARIES, DOMAINS  # noqa: E402
from app.bake.schema.activity import load_activity_model  # noqa: E402
from app.bake.schema.architecture import load_architecture_model  # noqa: E402
from app.bake.schema.class_model import load_class_model  # noqa: E402
from app.bake.schema.diagram_rubric import attach_rubric_gate  # noqa: E402
from app.bake.schema.er import (  # noqa: E402
    apply_er_display_mode,
    collect_english_gaps,
    count_er_gaps,
    load_schema_model,
)
from app.bake.schema.modules import load_module_model  # noqa: E402
from app.bake.schema.sequence import load_sequence_model  # noqa: E402
from app.bake.schema.testcases import load_testcase_model  # noqa: E402
from app.bake.schema.thesis_tables import render_thesis_db_export  # noqa: E402
from app.bake.schema.usecase_descriptions import load_usecase_description_model  # noqa: E402
from app.bake.schema.usecases import load_usecase_model  # noqa: E402

_SQL_TEMPLATES = _BACKEND / "app" / "bake" / "sql" / "templates"
_REPORT = _ROOT / "data" / "thesis_material_probe.json"

# 与 GET /projects/{id}/schema/* 的 JSON 同一套，去掉截图和 svg 下载。
_KINDS = (
    "modules",
    "architecture",
    "classes",
    "sequences",
    "activities",
    "usecases",
    "usecase_desc",
    "testcases",
    "er",
    "thesis_db",
)


def _title_for(domain: str) -> str:
    meta = DOMAINS.get(domain) or {}
    title = str(meta.get("label") or domain).strip() or domain
    if "管理" not in title:
        title = f"{title}管理系统"
    return title


def _domains(canary: bool, only: str) -> list[str]:
    if only:
        dom = only.strip()
        if dom not in DOMAINS:
            raise SystemExit(f"未知域 {dom}")
        return [dom]
    if canary:
        return [dom for _gid, dom, _title in AUDIT_GROUP_CANARIES if dom in DOMAINS]
    return sorted(d for d in DOMAINS if d and d != "DOM-GENERIC")


def _write_workspace(root: Path, domain: str, title: str) -> tuple[Path, str]:
    ws = root / domain
    if ws.exists():
        shutil.rmtree(ws)
    (ws / "sql").mkdir(parents=True)
    schema = build_domain_schema(title, domain)
    (ws / "domain.schema.json").write_text(
        json.dumps(schema, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (ws / "spec.json").write_text(
        json.dumps({"title": title, "domain": domain}, ensure_ascii=False),
        encoding="utf-8",
    )
    tpl = _SQL_TEMPLATES / f"{domain}.sql"
    note = ""
    if tpl.is_file():
        shutil.copyfile(tpl, ws / "sql" / "schema.sql")
    else:
        note = "无 SQL 模板，E-R / 类图 / 库表说明跳过"
    return ws, note


def _findings(model: dict[str, Any] | None) -> list[dict[str, str]]:
    if not isinstance(model, dict):
        return []
    gate = model.get("rubric_gate") if isinstance(model.get("rubric_gate"), dict) else {}
    out: list[dict[str, str]] = []
    for item in gate.get("findings") or []:
        if not isinstance(item, dict):
            continue
        out.append(
            {
                "level": str(item.get("level") or "warn"),
                "where": str(item.get("where") or ""),
                "msg": str(item.get("msg") or ""),
            }
        )
    return out


def _gate(model: dict[str, Any] | None, kind: str, **opts: Any) -> dict[str, Any] | None:
    if not isinstance(model, dict):
        return None
    return attach_rubric_gate(model, kind=kind, **opts)


def _read_kind(ws: Path, kind: str, title: str, has_sql: bool) -> dict[str, Any]:
    if kind in ("classes", "er", "thesis_db") and not has_sql:
        return {"ok": False, "missing": True, "msg": "无 schema.sql", "findings": []}
    model: dict[str, Any] | None = None
    if kind == "modules":
        model = _gate(load_module_model(ws, proposal_text="", expand_details=True), "modules")
    elif kind == "architecture":
        model = _gate(load_architecture_model(ws, title_fallback=title), "architecture")
    elif kind == "classes":
        model = _gate(
            load_class_model(ws, title_fallback=title, display_mode="sample"),
            "classes",
        )
    elif kind == "sequences":
        model = _gate(
            load_sequence_model(ws, proposal_text="", title_fallback=title),
            "sequences",
        )
    elif kind == "activities":
        model = _gate(
            load_activity_model(ws, proposal_text="", title_fallback=title),
            "activities",
        )
    elif kind == "usecases":
        model = _gate(
            load_usecase_model(ws, actor="user", proposal_text=""),
            "usecases",
        )
    elif kind == "usecase_desc":
        model = _gate(
            load_usecase_description_model(ws, proposal_text="", count=4, table_start="3.1"),
            "usecase_desc",
        )
    elif kind == "testcases":
        model = load_testcase_model(ws, proposal_text="")
        rows = (model or {}).get("rows") if isinstance(model, dict) else None
        if not rows:
            return {"ok": False, "missing": True, "msg": "测试用例没有行", "findings": []}
        return {"ok": True, "missing": False, "msg": f"{len(rows)} 行", "findings": []}
    elif kind == "er":
        raw = load_schema_model(ws)
        model = apply_er_display_mode(raw, "sample") if raw else None
        if isinstance(model, dict):
            gaps = count_er_gaps(collect_english_gaps(model))
            model["er_gap_count"] = gaps
        model = _gate(model, "er", mode="total")
        extra: list[dict[str, str]] = []
        if isinstance(model, dict) and int(model.get("er_gap_count") or 0) > 0:
            extra.append(
                {
                    "level": "warn",
                    "where": "er.gaps",
                    "msg": f"英文残留 {model.get('er_gap_count')} 处",
                }
            )
    elif kind == "thesis_db":
        raw = load_schema_model(ws)
        shown = apply_er_display_mode(raw, "sample") if raw else None
        if not isinstance(shown, dict):
            return {"ok": False, "missing": True, "msg": "无库表模型", "findings": []}
        exported = render_thesis_db_export(shown, db_name=title)
        empty = [
            name
            for name in ("conceptual", "logical", "physical")
            if not str(exported.get(name) or "").strip()
        ]
        if empty:
            return {
                "ok": False,
                "missing": True,
                "msg": "库表说明为空：" + "、".join(empty),
                "findings": [],
            }
        return {"ok": True, "missing": False, "msg": "概念/逻辑/物理三段都有", "findings": []}
    else:
        return {"ok": False, "missing": True, "msg": f"未知种类 {kind}", "findings": []}

    if not isinstance(model, dict):
        return {"ok": False, "missing": True, "msg": "接口同等加载返回空", "findings": []}
    found = _findings(model)
    if kind == "er":
        found = extra + found
    errors = [f for f in found if f.get("level") == "error"]
    return {
        "ok": not errors,
        "missing": False,
        "msg": f"error {len(errors)} · warn {len(found) - len(errors)}",
        "findings": found,
    }


def _probe_one(root: Path, domain: str) -> dict[str, Any]:
    title = _title_for(domain)
    t0 = time.perf_counter()
    ws, sql_note = _write_workspace(root, domain, title)
    has_sql = (ws / "sql" / "schema.sql").is_file()
    kinds: dict[str, Any] = {}
    for kind in _KINDS:
        try:
            kinds[kind] = _read_kind(ws, kind, title, has_sql)
        except Exception as exc:  # noqa: BLE001
            kinds[kind] = {
                "ok": False,
                "missing": True,
                "msg": f"{type(exc).__name__}: {exc}",
                "findings": [],
                "trace": traceback.format_exc(limit=8),
            }
    bad = [k for k, row in kinds.items() if not row.get("ok")]
    return {
        "domain": domain,
        "title": title,
        "sql_note": sql_note,
        "seconds": round(time.perf_counter() - t0, 1),
        "ok": not bad,
        "bad_kinds": bad,
        "kinds": kinds,
    }


def _flat_rows(report: dict[str, Any]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for item in report["domains"]:
        for kind, row in item["kinds"].items():
            findings = row.get("findings") or []
            if findings:
                for f in findings:
                    rows.append(
                        {
                            "domain": item["domain"],
                            "kind": kind,
                            "level": f.get("level") or "error",
                            "where": f.get("where") or "",
                            "msg": f.get("msg") or row.get("msg") or "",
                        }
                    )
                continue
            if row.get("ok"):
                continue
            rows.append(
                {
                    "domain": item["domain"],
                    "kind": kind,
                    "level": "error",
                    "where": "",
                    "msg": str(row.get("msg") or "失败"),
                }
            )
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description="按域读论文材料并列出规则红灯")
    ap.add_argument("--domain", default="", help="只跑一个域，如 DOM-SHOP")
    ap.add_argument("--canary", action="store_true", help="只跑各组代表域")
    args = ap.parse_args()
    domains = _domains(args.canary, args.domain)
    print(
        f"domains {len(domains)} · skip impl-shots/svg · report {_REPORT}",
        flush=True,
    )
    items: list[dict[str, Any]] = []
    with tempfile.TemporaryDirectory(prefix="thesis-materials-") as tmp:
        root = Path(tmp)
        for i, domain in enumerate(domains, 1):
            item = _probe_one(root, domain)
            items.append(item)
            warns = sum(
                1
                for row in item["kinds"].values()
                for f in (row.get("findings") or [])
                if f.get("level") == "warn"
            )
            mark = "OK" if item["ok"] else "BAD " + ",".join(item["bad_kinds"])
            print(
                f"[{i}/{len(domains)}] {domain} {item['seconds']}s {mark} warns={warns}",
                flush=True,
            )
    report = {
        "domain_count": len(items),
        "ok_count": sum(1 for x in items if x["ok"]),
        "bad_count": sum(1 for x in items if not x["ok"]),
        "skipped": ["impl-shots", "svg", "drawio"],
        "skin": "域默认题名，未扫题名分叉皮",
        "domains": items,
    }
    report["rows"] = _flat_rows(report)
    _REPORT.parent.mkdir(parents=True, exist_ok=True)
    _REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"done ok {report['ok_count']}/{report['domain_count']} "
        f"rows {len(report['rows'])} -> {_REPORT}",
        flush=True,
    )
    return 0 if report["bad_count"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
