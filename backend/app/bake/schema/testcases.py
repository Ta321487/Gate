"""论文软件测试用例表：从交付 schema 推导（与模块图同口径）。

真相来源：domain.schema.json 的 menus / roles / entities / labels。
用例清单由菜单确定性生成；可选 LLM 只润色已有行的文案列（前置/步骤/输入/预期）。
禁止发明菜单外功能。模板 5～9 列由工厂预览选择（默认 6）。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.bake.schema.diagram_svg_util import read_json_dict
from app.bake.schema.modules import (
    _SKIP_MENU_KEYS,
    _archive_biz_label,
    _biz_id_for_item,
    _menu_label,
    looks_latin,
)

TESTCASE_FIELD_OPTIONS = (5, 6, 7, 8, 9)
DEFAULT_TESTCASE_FIELDS = 6
_TESTCASE_PATCH_REL = Path("islands") / "testcase_labels.json"
_PROSE_KEYS = ("precondition", "steps", "input", "expected")
_PROSE_MAX = {"precondition": 80, "steps": 200, "input": 120, "expected": 120}

_TEMPLATE_HEADERS: dict[int, list[tuple[str, str]]] = {
    5: [
        ("id", "编号"),
        ("item", "测试功能"),
        ("steps", "操作步骤"),
        ("expected", "预期结果"),
        ("actual", "测试结果"),
    ],
    6: [
        ("id", "编号"),
        ("item", "测试项"),
        ("steps", "操作步骤"),
        ("input", "输入数据"),
        ("expected", "预期结果"),
        ("actual", "实际结果"),
    ],
    7: [
        ("id", "编号"),
        ("item", "测试项"),
        ("steps", "操作步骤"),
        ("input", "输入数据"),
        ("expected", "预期结果"),
        ("actual", "实际结果"),
        ("verdict", "结论"),
    ],
    8: [
        ("id", "编号"),
        ("item", "测试项"),
        ("precondition", "前置条件"),
        ("steps", "操作步骤"),
        ("input", "输入数据"),
        ("expected", "预期结果"),
        ("actual", "实际结果"),
        ("verdict", "结论"),
    ],
    9: [
        ("id", "编号"),
        ("module", "测试模块"),
        ("item", "测试项"),
        ("precondition", "前置条件"),
        ("steps", "操作步骤"),
        ("input", "输入数据"),
        ("expected", "预期结果"),
        ("actual", "实际结果"),
        ("verdict", "结论"),
    ],
}

_PREFIX_ALIAS = {
    "profile": "PROFILE",
    "messages": "MSG",
    "archive": "ARCHIVE",
    "category": "CATE",
    "users": "USERS",
    "content": "NOTICE",
    "my_tickets": "TICKET",
    "ticket_pending": "PENDING",
    "ticket_records": "TREC",
    "cart": "CART",
    "my_orders": "MYORD",
    "orders": "ORDERS",
    "addresses": "ADDR",
    "my_reservations": "MYRSV",
    "reservations": "RSV",
    "slots": "SLOT",
    "guestbook": "GUEST",
    "dm": "DM",
    "favorites": "FAV",
    "browse_history": "HIST",
    "archive_logs": "ALOG",
    "coupons": "COUPON",
    "order_reviews": "REVIEW",
    "week_calendar": "CAL",
    "deadline": "DDL",
}

def normalize_testcase_fields(fields: int | str | None) -> int:
    try:
        n = int(fields)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return DEFAULT_TESTCASE_FIELDS
    return n if n in TESTCASE_FIELD_OPTIONS else DEFAULT_TESTCASE_FIELDS


def _read_json(path):
    return read_json_dict(path, missing={}) or {}


def testcase_labels_path(workspace: Path) -> Path:
    return workspace / _TESTCASE_PATCH_REL


def load_testcase_label_patch(workspace: Path) -> dict[str, Any]:
    return _read_json(testcase_labels_path(workspace))


def save_testcase_label_patch(workspace: Path, patch: dict[str, Any]) -> None:
    path = testcase_labels_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(patch, ensure_ascii=False, indent=2), encoding="utf-8")


def _role_label(schema: dict[str, Any], side: str) -> str:
    roles = schema.get("roles") if isinstance(schema.get("roles"), dict) else {}
    role = roles.get(side) if isinstance(roles.get(side), dict) else {}
    lab = str(role.get("label") or "").strip()
    if lab and not looks_latin(lab):
        return lab
    return "用户" if side == "user" else "管理员"


def _app_title(schema: dict[str, Any], fallback: str = "管理系统") -> str:
    labels = schema.get("labels") if isinstance(schema.get("labels"), dict) else {}
    return (
        str(labels.get("appName") or "").strip()
        or str(schema.get("title") or "").strip()
        or fallback
    )


def _entity_label(schema: dict[str, Any]) -> str:
    lab = _archive_biz_label(schema)
    return lab[:-2] if lab.endswith("模块") else lab


def _circ(n: int) -> str:
    if 1 <= n <= 20:
        return chr(0x2460 + n - 1)
    return f"{n}."


def _fmt_steps(parts: list[str]) -> str:
    return " ".join(f"{_circ(i)}{p}" for i, p in enumerate(parts, 1))


def _fmt(tpl: str, ctx: dict[str, str]) -> str:
    out = tpl or ""
    for k, v in ctx.items():
        out = out.replace("{" + k + "}", v)
    return out


def _module_name(key: str, label: str, schema: dict[str, Any]) -> str:
    biz = _biz_id_for_item(key, label)
    mapping = {
        "user": "用户模块",
        "admin": "管理员模块",
        "favorite": "收藏模块",
        "cart": "购物车模块",
        "order": "订单模块",
        "content": "公告模块",
        "guestbook": "留言模块",
        "dm": "私信模块",
    }
    if biz in mapping:
        return mapping[biz]
    if biz == "archive":
        return _archive_biz_label(schema)
    if biz in ("ticket", "slot"):
        stem = label.replace("我的", "").replace("管理", "").replace("审核", "").replace("记录", "").strip()
        fallback = "业务办理模块" if biz == "ticket" else "预约模块"
        return f"{stem}模块" if stem else fallback
    return label if label.endswith("模块") else f"{label}模块"


def _prefix_for(key: str, label: str) -> str:
    if "收藏" in (label or ""):
        return "FAV"
    if key in _PREFIX_ALIAS:
        return _PREFIX_ALIAS[key]
    if key.startswith("lookup_"):
        return "LOOKUP"
    raw = re.sub(r"[^A-Za-z0-9]+", "", key.upper()) or "FN"
    return raw[:10]


def _kind(key: str, side: str) -> str:
    if key == "archive":
        return f"archive_{side}"
    if key == "content":
        return f"content_{side}"
    if key == "guestbook":
        return f"guestbook_{side}"
    if key == "dm":
        return "dm"
    if key in ("my_reservations", "slots"):
        return "reserve_user"
    if key.startswith("lookup_"):
        return "lookup"
    if key in ("ai_assistant", "ai_knowledge"):
        return key
    from app.services.usecase_flows import seed_kinds

    if key in seed_kinds():
        return key
    return "open"


def _auth_cases(schema: dict[str, Any]) -> list[dict[str, Any]]:
    user = _role_label(schema, "user")
    admin = _role_label(schema, "admin")
    mod = "登录模块"
    return [
        {
            "id": "TC-LOGIN-001",
            "module": mod,
            "item": "正确用户名密码登录",
            "precondition": f"系统运行正常，已存在{admin}或{user}账号",
            "steps": _fmt_steps(["打开登录页", "输入用户名", "输入密码", "点击登录"]),
            "input": "username=admin, password=admin123",
            "expected": "登录成功，进入系统首页或工作台",
            "actual": "与预期一致",
            "verdict": "通过",
            "key": "auth",
            "side": "user",
        },
        {
            "id": "TC-LOGIN-002",
            "module": mod,
            "item": "错误密码登录",
            "precondition": "系统运行正常，已存在账号",
            "steps": _fmt_steps(["打开登录页", "输入用户名", "输入错误密码", "点击登录"]),
            "input": "username=admin, password=000000",
            "expected": "提示用户名或密码错误，停留在登录页",
            "actual": "与预期一致",
            "verdict": "通过",
            "key": "auth",
            "side": "user",
        },
        {
            "id": "TC-LOGIN-003",
            "module": mod,
            "item": "用户名为空登录",
            "precondition": "系统运行正常",
            "steps": _fmt_steps(["打开登录页", "不输入用户名", "输入密码", "点击登录"]),
            "input": "username=空, password=admin123",
            "expected": "提示请输入用户名或校验失败，无法登录",
            "actual": "与预期一致",
            "verdict": "通过",
            "key": "auth",
            "side": "user",
        },
        {
            "id": "TC-REG-001",
            "module": mod,
            "item": f"{user}注册",
            "precondition": "系统运行正常，注册入口可用",
            "steps": _fmt_steps(["打开注册页", "填写必填信息", "提交注册"]),
            "input": "按注册表单填写有效信息",
            "expected": "注册成功，可使用新账号登录",
            "actual": "与预期一致",
            "verdict": "通过",
            "key": "auth",
            "side": "user",
        },
    ]


def _expand_blueprint(
    kind: str,
    *,
    key: str,
    label: str,
    side: str,
    schema: dict[str, Any],
    seq_start: int,
) -> list[dict[str, Any]]:
    from app.bake.schema.usecase_descriptions import (
        _cinema_skin,
        _reservation_stem,
        _ticket_stem,
        _trade_flow_notes,
    )
    from app.services.usecase_flows import resolve_flow_spec

    module = _module_name(key, label, schema)
    prefix = _prefix_for(key, label)
    user = _role_label(schema, "user")
    admin = _role_label(schema, "admin")
    actor_label = str(schema.get("_testcase_actor") or "").strip()
    actor = actor_label or (user if side == "user" else admin)
    pre = f"已使用{actor}账号登录"
    ctx = {
        "label": label,
        "entity": _entity_label(schema) or label,
        "user": user,
        "admin": admin,
        "actor": actor,
        "pre": pre,
        "ticket_stem": _ticket_stem(label),
        "reserve_stem": _reservation_stem(schema, label),
    }
    spec = resolve_flow_spec(kind, face=_cinema_skin(schema))
    steps = []
    for raw in spec.get("flow") or []:
        line = _fmt(str(raw), ctx).strip()
        if not line or "登录成功" in line:
            continue
        steps.append(line)
    steps.extend(_trade_flow_notes(schema, kind))
    if not steps:
        steps = [f"进入「{label}」"]
    bp = [
        {
            "item": _fmt(str(spec.get("name") or label), ctx),
            "steps": steps,
            "expected": _fmt(str(spec.get("summary") or ""), ctx),
            "input": "按页面必填项填写",
            "pre": "{pre}",
        }
    ]
    out: list[dict[str, Any]] = []
    for i, row in enumerate(bp):
        steps_raw = row.get("steps") or []
        steps = [_fmt(str(s), ctx) for s in steps_raw]
        out.append(
            {
                "id": f"TC-{prefix}-{seq_start + i:03d}",
                "module": module,
                "item": _fmt(str(row.get("item") or ""), ctx),
                "precondition": _fmt(str(row.get("pre") or "{pre}"), ctx),
                "steps": _fmt_steps(steps),
                "input": _fmt(str(row.get("input") or "—"), ctx),
                "expected": _fmt(str(row.get("expected") or ""), ctx),
                "actual": "与预期一致",
                "verdict": "通过",
                "key": key,
                "side": side,
            }
        )
    return out


def build_testcase_rows(
    schema: dict[str, Any],
    figure_modules: list[dict[str, str]] | None = None,
) -> list[dict[str, Any]]:
    from app.bake.schema.usecase_descriptions import _case_kind

    menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
    caps = {str(c) for c in (schema.get("capabilities") or [])}
    has_user = bool(menus.get("user")) or "org_users" in caps

    rows: list[dict[str, Any]] = []
    if has_user:
        rows.extend(_auth_cases(schema))

    if figure_modules:
        from app.bake.schema.module_figure_tree import (
            _sequence_shell_label,
            is_login_module_label,
        )

        for i, mod in enumerate(figure_modules):
            label = str(mod.get("name") or "").strip()
            if not label or is_login_module_label(label) or _sequence_shell_label(label):
                continue
            side = str(mod.get("side") or "user").strip()
            if side not in ("user", "admin"):
                side = "user"
            mkey = str(mod.get("menu_key") or "").strip()
            key = mkey or f"fig{i}"
            ident = str(mod.get("identity") or "").strip()
            prefix = _prefix_for(key, label)
            start = 1 + sum(1 for r in rows if str(r.get("id") or "").startswith(f"TC-{prefix}-"))
            run_schema = schema
            if side != "user" and ident:
                run_schema = dict(schema)
                run_schema["_testcase_actor"] = ident
            added = _expand_blueprint(
                _case_kind(mkey or label, side),
                key=key,
                label=label,
                side=side,
                schema=run_schema,
                seq_start=start,
            )
            for row in added:
                row["module"] = label
            rows.extend(added)
        return rows

    seen: set[tuple[str, str]] = set()
    for side in ("user", "admin"):
        for raw in menus.get(side) or []:
            if not isinstance(raw, dict):
                continue
            key = str(raw.get("key") or "").strip()
            if not key or key in _SKIP_MENU_KEYS:
                continue
            label = _menu_label(raw)
            pair = (side, key)
            if pair in seen:
                continue
            seen.add(pair)
            prefix = _prefix_for(key, label)
            start = 1 + sum(1 for r in rows if str(r.get("id") or "").startswith(f"TC-{prefix}-"))
            rows.extend(
                _expand_blueprint(
                    _case_kind(key, side),
                    key=key,
                    label=label,
                    side=side,
                    schema=schema,
                    seq_start=start,
                )
            )
    return rows


def sanitize_testcase_label_patch(
    data: dict | None,
    allowed_ids: set[str] | None = None,
) -> dict[str, Any]:
    """只保留已有用例 id 的文案列；禁止增删用例、禁止改编号/模块/测试项。"""
    data = data or {}
    raw = data.get("cases")
    if not isinstance(raw, dict):
        raw = {}
    cases_out: dict[str, dict[str, str]] = {}
    for cid, body in raw.items():
        cid_s = str(cid or "").strip()
        if not cid_s or (allowed_ids is not None and cid_s not in allowed_ids):
            continue
        if not isinstance(body, dict):
            continue
        prose: dict[str, str] = {}
        for k in _PROSE_KEYS:
            if k not in body:
                continue
            val = str(body.get(k) or "").strip().replace("\n", " ")
            val = re.sub(r"\s+", " ", val)
            if not val or looks_latin(val) and k != "input":
                # input 允许 username=admin 这类
                if k != "input":
                    continue
            if k == "input" and not val:
                continue
            prose[k] = val[: _PROSE_MAX[k]]
        if prose:
            cases_out[cid_s] = prose
    return {"cases": cases_out}


def apply_testcase_label_patch(
    rows: list[dict[str, Any]],
    patch: dict | None,
) -> list[dict[str, Any]]:
    clean = sanitize_testcase_label_patch(
        patch, {str(r.get("id") or "") for r in rows if r.get("id")}
    )
    nmap = clean.get("cases") or {}
    if not nmap:
        return rows
    out: list[dict[str, Any]] = []
    for r in rows:
        row = dict(r)
        cid = str(row.get("id") or "")
        prose = nmap.get(cid)
        if isinstance(prose, dict):
            for k in _PROSE_KEYS:
                if k in prose and prose[k]:
                    row[k] = prose[k]
        out.append(row)
    return out


def project_rows(rows: list[dict[str, Any]], fields: int) -> list[dict[str, str]]:
    fields_n = normalize_testcase_fields(fields)
    headers = _TEMPLATE_HEADERS[fields_n]
    out: list[dict[str, str]] = []
    for r in rows:
        line: dict[str, str] = {}
        for key, _title in headers:
            if fields_n == 5 and key == "actual":
                line[key] = str(r.get("verdict") or "通过")
            else:
                line[key] = str(r.get(key) or "")
        out.append(line)
    return out


def render_testcase_markdown(
    *,
    title: str,
    fields: int,
    rows: list[dict[str, str]],
) -> str:
    from app.bake.schema.zh_copy import squeeze_cjk_alnum_spaces

    fields_n = normalize_testcase_fields(fields)
    headers = _TEMPLATE_HEADERS[fields_n]
    titles = [h[1] for h in headers]
    keys = [h[0] for h in headers]
    lines = [
        f"## {squeeze_cjk_alnum_spaces(title)} — 软件测试用例（{fields_n}字段）",
        "",
        "| " + " | ".join(titles) + " |",
        "| " + " | ".join(["---"] * len(titles)) + " |",
    ]
    for r in rows:
        cells = [
            squeeze_cjk_alnum_spaces(str(r.get(k) or ""))
            .replace("|", "\\|")
            .replace("\n", "<br>")
            for k in keys
        ]
        lines.append("| " + " | ".join(cells) + " |")
    lines.append("")
    return "\n".join(lines)


def testcase_model(
    schema: dict[str, Any] | None,
    *,
    fields: int = DEFAULT_TESTCASE_FIELDS,
    title_fallback: str = "管理系统",
    label_patch: dict[str, Any] | None = None,
    proposal_text: str = "",
) -> dict[str, Any]:
    schema = schema if isinstance(schema, dict) else {}
    from app.bake.schema.zh_copy import squeeze_cjk_alnum_spaces, squeeze_material

    fields_n = normalize_testcase_fields(fields)
    title = squeeze_cjk_alnum_spaces(_app_title(schema, title_fallback))
    figure_modules = None
    if (proposal_text or "").strip():
        from app.bake.schema.module_figure import module_model

        figure = module_model(schema, proposal_text=proposal_text, expand_details=False)
        got = figure.get("figure_modules") or []
        if got:
            figure_modules = got
    raw_rows = build_testcase_rows(schema, figure_modules)
    if label_patch:
        raw_rows = apply_testcase_label_patch(raw_rows, label_patch)
    projected = squeeze_material(project_rows(raw_rows, fields_n))
    headers = [{"key": k, "title": t} for k, t in _TEMPLATE_HEADERS[fields_n]]
    return {
        "title": title,
        "fields": fields_n,
        "columns": headers,
        "rows": projected,
        "count": len(projected),
        "markdown": render_testcase_markdown(title=title, fields=fields_n, rows=projected),
        "templates": [
            {"fields": n, "columns": [t for _, t in _TEMPLATE_HEADERS[n]]}
            for n in TESTCASE_FIELD_OPTIONS
        ],
        # 供 Agent 使用的骨架（含 id，未投影）
        "skeleton": [
            {
                "id": r.get("id"),
                "module": r.get("module"),
                "item": r.get("item"),
                "key": r.get("key"),
                "side": r.get("side"),
                "precondition": r.get("precondition"),
                "steps": r.get("steps"),
                "input": r.get("input"),
                "expected": r.get("expected"),
            }
            for r in raw_rows
        ],
    }


def load_testcase_model(
    workspace: Path,
    *,
    fields: int = DEFAULT_TESTCASE_FIELDS,
    with_label_patch: bool = True,
    proposal_text: str = "",
) -> dict[str, Any] | None:
    schema = _read_json(workspace / "domain.schema.json")
    if not schema:
        return None
    spec = _read_json(workspace / "spec.json")
    title_fb = str(spec.get("title") or "管理系统")
    patch = load_testcase_label_patch(workspace) if with_label_patch else None
    model = testcase_model(
        schema,
        fields=fields,
        title_fallback=title_fb,
        label_patch=patch,
        proposal_text=proposal_text,
    )
    try:
        from app.bake.overrides import apply_testcase_overrides, load_overrides_mirror

        mirror = load_overrides_mirror(workspace)
        block = (mirror or {}).get("testcases") if isinstance(mirror, dict) else None
        if isinstance(block, dict) and (block.get("hide") or block.get("cell_overrides")):
            model = apply_testcase_overrides(
                model,
                hide=block.get("hide") if isinstance(block.get("hide"), list) else [],
                cell_overrides=(
                    block.get("cell_overrides")
                    if isinstance(block.get("cell_overrides"), dict)
                    else {}
                ),
            )
    except Exception:  # noqa: BLE001
        pass
    return model


def build_testcase_skeleton(workspace: Path) -> dict[str, Any] | None:
    """无补丁骨架，供 Agent 约束目标 id。"""
    return load_testcase_model(workspace, fields=6, with_label_patch=False)
