"""预览已起时静默采系统实现截图（真后端登录 + Playwright 截屏）。"""

from __future__ import annotations

import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urljoin

import httpx

from app.models import Project
from app.services import runtime as rt

from .store import (
    format_shot_failures,
    impl_shots_dir,
    load_manifest,
    operator_capture_error,
    save_manifest,
    shot_already_ok,
    shot_file_name,
    write_progress,
)


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[4]


def _factory_frontend() -> Path:
    return _repo_root() / "frontend"


def _harness_script() -> Path:
    return Path(__file__).resolve().parent / "capture_pages.mjs"


def _preview_base(project: Project) -> tuple[str, str]:
    """返回 (fe_base, be_base)。"""
    fe = int(project.frontend_port or 0)
    be = int(project.backend_port or 0)
    if not fe or not rt.frontend_port_healthy(fe):
        raise RuntimeError("前端预览未就绪 · 请先在运行页启动预览")
    if not be or not rt.backend_port_healthy(be):
        raise RuntimeError("后端预览未就绪 · 请先在运行页启动预览")
    return f"http://127.0.0.1:{fe}", f"http://127.0.0.1:{be}"


def _load_spec(workspace: Path) -> dict[str, Any]:
    import json

    schema: dict[str, Any] = {}
    for name in ("domain.schema.json", "spec.json"):
        path = Path(workspace) / name
        if not path.is_file():
            continue
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        if not isinstance(raw, dict):
            continue
        if name == "spec.json":
            # demoAccounts / domain 常在 spec；schema 嵌套时拆开
            nested = raw.get("schema") if isinstance(raw.get("schema"), dict) else None
            if nested:
                schema = {**nested, **{k: v for k, v in schema.items() if k not in nested}}
            for key in ("demoAccounts", "domain", "roles", "menus", "capabilities"):
                if key in raw and key not in schema:
                    schema[key] = raw[key]
            if not schema.get("domain") and raw.get("domain"):
                schema["domain"] = raw["domain"]
        else:
            schema = {**raw, **schema}
    domain = str(schema.get("domain") or "")
    return {"domain": domain, "schema": schema}


def _looks_hashed_password(stored: str) -> bool:
    s = str(stored or "")
    if s.startswith(("$2a$", "$2b$", "$2y$")):
        return True
    if len(s) in (32, 64) and all(c in "0123456789abcdefABCDEF" for c in s):
        return True
    return False


def _safe_db_name(db_name: str) -> str:
    import re

    name = str(db_name or "").strip()
    if not name or not re.match(r"^[a-zA-Z0-9_]+$", name):
        return ""
    return name


def _list_sys_users(db_name: str) -> list[dict[str, str]]:
    """从学生预览库 sys_user 读账号（口令仅当明文时可用于登录）。"""
    name = _safe_db_name(db_name)
    if not name:
        return []
    from app.services.student_db import _connect_student_mysql

    try:
        conn = _connect_student_mysql()
    except Exception:  # noqa: BLE001
        return []
    rows: list[dict[str, str]] = []
    try:
        with conn.cursor() as cur:
            cur.execute(f"USE `{name}`")
            cur.execute(
                "SELECT username, password, role, "
                "IFNULL(super_admin,0), IFNULL(enabled,1) "
                "FROM sys_user"
            )
            for raw in cur.fetchall() or []:
                if not raw or len(raw) < 5:
                    continue
                rows.append(
                    {
                        "username": str(raw[0] or "").strip(),
                        "password": str(raw[1] or ""),
                        "role": str(raw[2] or "").strip().lower(),
                        "super_admin": "1" if int(raw[3] or 0) else "0",
                        "enabled": "1" if int(raw[4] or 0) else "0",
                    }
                )
    except Exception:  # noqa: BLE001
        return []
    finally:
        try:
            conn.close()
        except Exception:  # noqa: BLE001
            pass
    return [r for r in rows if r.get("username") and r.get("enabled") == "1"]


def _column_names(cur, db_name: str, table: str) -> set[str]:
    cur.execute(
        "SELECT COLUMN_NAME FROM information_schema.COLUMNS "
        "WHERE TABLE_SCHEMA=%s AND TABLE_NAME=%s",
        (db_name, table),
    )
    return {str(r[0]) for r in (cur.fetchall() or []) if r and r[0]}


def _is_force_change_path(path: str) -> bool:
    p = str(path or "").replace("\\", "/").lower()
    return "force-change" in p or p.rstrip("/").endswith("/change-password")


def _relax_auth_gates(db_name: str, usernames: list[str]) -> str:
    """采图前清改密墙 / 激活墙 / 登录锁（人不点这些路径）。

    只动指定演示账号；学生自行 mvn 不受影响。工厂预览已开 captcha-plain。
    若图位含强制改密页，调用方应跳过本清理（个案例外）。
    """
    name = _safe_db_name(db_name)
    users = [str(u).strip() for u in usernames if str(u).strip()]
    if not name or not users:
        return "skip"
    from app.services.student_db import _connect_student_mysql

    try:
        conn = _connect_student_mysql()
    except Exception as e:  # noqa: BLE001
        return f"db-connect-fail:{e}"
    try:
        with conn.cursor() as cur:
            cur.execute(f"USE `{name}`")
            cols = _column_names(cur, name, "sys_user")
            sets: list[str] = []
            if "must_change_password" in cols:
                sets.append("must_change_password=0")
            if "email_activated" in cols:
                sets.append("email_activated=1")
            if "failed_login_count" in cols:
                sets.append("failed_login_count=0")
            if "lock_until" in cols:
                sets.append("lock_until=NULL")
            if not sets:
                return "no-gate-cols"
            placeholders = ",".join(["%s"] * len(users))
            sql = f"UPDATE sys_user SET {', '.join(sets)} WHERE username IN ({placeholders})"
            cur.execute(sql, users)
            return f"cleared:{cur.rowcount}"
    except Exception as e:  # noqa: BLE001
        return f"relax-fail:{e}"
    finally:
        try:
            conn.close()
        except Exception:  # noqa: BLE001
            pass


def _creds_for_role(
    spec: dict[str, Any],
    role: str,
    *,
    db_name: str = "",
) -> tuple[str, str, str]:
    """返回 (username, password, source)。优先预览库 sys_user，口令明文直接采库。"""
    from app.services.student_api_smoke import _admin_user, _demo_account_creds, _portal_user

    want = str(role or "user").strip().lower() or "user"
    demo = _demo_account_creds(spec, want)
    db_rows = _list_sys_users(db_name)

    # 1) 库内同角色账号：明文口令 → 直接用库；哈希口令 → 配 demoAccounts 明文
    role_rows = [r for r in db_rows if r.get("role") == want]
    if want == "admin":
        # 总管优先（super_admin），否则任取 admin 角色
        supers = [r for r in role_rows if r.get("super_admin") == "1"]
        pool = supers or role_rows
    elif want == "staff" and not role_rows:
        # 多题岗位落在 admin 角色的非总管号（商家/馆员），库里往往没有 role=staff
        pool = [r for r in db_rows if r.get("role") == "admin" and r.get("super_admin") != "1"]
        if not demo:
            demo = _demo_account_creds(spec, "admin")
    else:
        pool = role_rows

    if pool:
        # demo 用户名若在库中，优先它
        preferred = None
        if demo:
            preferred = next((r for r in pool if r["username"] == demo[0]), None)
        # 岗位：优先非 admin 用户名的商家号（如 subadmin），避免误用总管
        if want == "staff" and preferred is None:
            preferred = next(
                (r for r in pool if r["username"] not in ("admin", "root")),
                None,
            )
        pick = preferred or pool[0]
        un = pick["username"]
        pw_stored = pick["password"]
        if pw_stored and not _looks_hashed_password(pw_stored):
            return un, pw_stored, f"db:{db_name}"
        if demo and demo[0] == un:
            return un, demo[1], f"db-user+demo-pass:{db_name}"
        if demo:
            # 库有该角色但口令已哈希：仍试 demo 明文（种子常同源）
            return un, demo[1], f"db-user+demo-pass:{db_name}"

    # 2) 仅有 JSON 演示账号
    if demo:
        return demo[0], demo[1], "demoAccounts"
    if want == "admin":
        u, p = _admin_user(spec)
        return u, p, "fallback"
    if want == "staff":
        # 无库无 demo 时不要瞎填 staff/staff123（库里常没有）
        return "subadmin", "admin123", "fallback"
    u, p = _portal_user(spec)
    return u, p, "fallback"


def _login_fail_tip(
    *,
    role: str,
    username: str,
    err: BaseException | str,
    db_name: str,
    db_users: list[dict[str, str]],
) -> str:
    """采图登录失败：产品提示（角色≠密码；不堆 factory-ui / 闸处理）。"""
    role_zh = {"user": "用户端", "admin": "管理端", "staff": "岗位端"}.get(
        str(role or "").lower(), str(role or "账号")
    )
    why = str(err).strip()
    for prefix in ("登录失败 · ", "登录失败·"):
        if why.startswith(prefix):
            why = why[len(prefix) :].strip()
            break
    reason = "用户名或密码错误" if "用户名或密码" in why else (why[:80] if why else "登录失败")
    parts = [
        f"{role_zh}登录失败：账号 {username or '（空）'} · {reason}。",
        "请填写可登录预览的明文密码，勿粘贴库内加密串。",
    ]
    if db_users:
        names = "、".join(
            f"{r.get('username')}（{r.get('role')}）" for r in db_users[:12]
        )
        parts.append(f"预览库账号：{names}（括号内为角色，非密码）。")
    else:
        parts.append(f"预览库 {db_name or '—'} 未读到启用账号。")
    has_staff_row = any(str(r.get("role") or "").lower() == "staff" for r in db_users)
    if str(role or "").lower() == "staff" and db_users and not has_staff_row:
        parts.append("库中无岗位角色账号，请改用商家/岗位演示账号（如 subadmin）。")
    return "".join(parts)


def _biz_message(body: Any) -> str:
    """学生包 {code,message,data} 或 FastAPI detail。"""
    if not isinstance(body, dict):
        return str(body or "").strip()[:200]
    for key in ("message", "msg", "detail", "error"):
        raw = body.get(key)
        if isinstance(raw, str) and raw.strip():
            return raw.strip()[:200]
        if isinstance(raw, dict):
            nested = raw.get("message") or raw.get("msg")
            if isinstance(nested, str) and nested.strip():
                return nested.strip()[:200]
    data = body.get("data")
    if isinstance(data, dict):
        for key in ("message", "msg"):
            raw = data.get(key)
            if isinstance(raw, str) and raw.strip():
                return raw.strip()[:200]
    return ""


def _cookies_from_httpx(client: httpx.Client) -> list[dict[str, str]]:
    """登录后的会话 Cookie（Playwright 须带上，单靠 localStorage 不够）。"""
    rows: list[dict[str, str]] = []
    try:
        for c in client.cookies.jar:
            name = str(getattr(c, "name", "") or "").strip()
            if not name:
                continue
            rows.append(
                {
                    "name": name,
                    "value": str(getattr(c, "value", "") or ""),
                    "path": str(getattr(c, "path", None) or "/"),
                }
            )
    except Exception:  # noqa: BLE001
        return rows
    return rows


def _api_login(be_base: str, username: str, password: str, *, login_as: str | None = None) -> dict[str, Any]:
    """真后端登录；验证码走明文。返回 user 字段 dict（含 token + cookies）。"""
    with httpx.Client(timeout=20.0, follow_redirects=True) as client:
        try:
            cr = client.get(urljoin(be_base, "/api/auth/captcha"))
            cr.raise_for_status()
        except httpx.HTTPError as e:
            raise RuntimeError(f"拉验证码失败 · {e}") from e
        body = cr.json() if cr.content else {}
        data = body.get("data") if isinstance(body, dict) else {}
        if not isinstance(data, dict):
            data = body if isinstance(body, dict) else {}
        code = str(data.get("code") or "").strip()
        if not code:
            hint = _biz_message(body) or "验证码未回显明文"
            raise RuntimeError(
                f"{hint} · 请用工厂「运行」页停止并重新启动后端预览"
                "（须带 captcha-plain；自行 mvn 起的预览默认无明文验证码）"
            )
        payload: dict[str, Any] = {
            "username": username,
            "password": password,
            "captcha": code,
        }
        if login_as:
            payload["loginAs"] = login_as
        try:
            lr = client.post(urljoin(be_base, "/api/auth/login"), json=payload)
        except httpx.HTTPError as e:
            raise RuntimeError(f"登录请求失败 · {username} · {e}") from e
        out: Any = {}
        try:
            out = lr.json() if lr.content else {}
        except Exception:  # noqa: BLE001
            out = {"message": (lr.text or "")[:200]}
        user: dict[str, Any] = {}
        if isinstance(out, dict):
            data2 = out.get("data")
            if isinstance(data2, dict) and (data2.get("token") or data2.get("accessToken")):
                user = dict(data2)
            elif out.get("token"):
                user = dict(out)
        token = str(user.get("token") or user.get("accessToken") or "").strip()
        if not token:
            why = _biz_message(out) or f"HTTP {lr.status_code}"
            as_bit = f" · loginAs={login_as}" if login_as else ""
            raise RuntimeError(f"登录失败 · {username}{as_bit} · {why}")
        if not user.get("token") and user.get("accessToken"):
            user = {**user, "token": token}
        # token === HttpSession id；Cookie 必须进浏览器，否则探针失败整站跳登录
        cookies = _cookies_from_httpx(client)
        if not any(c.get("name") == "JSESSIONID" for c in cookies) and token:
            cookies.append({"name": "JSESSIONID", "value": token, "path": "/"})
        user["_cookies"] = cookies
        return user


def _session_blob(user: dict[str, Any]) -> dict[str, Any]:
    cookies = user.get("_cookies") if isinstance(user.get("_cookies"), list) else []
    return {
        "token": str(user.get("token") or ""),
        "role": str(user.get("role") or "user"),
        "username": str(user.get("username") or ""),
        "nickname": str(user.get("nickname") or ""),
        "avatarUrl": str(user.get("avatarUrl") or ""),
        "profileEditable": str(bool(user.get("profileEditable"))).lower(),
        "superAdmin": str(bool(user.get("superAdmin"))).lower(),
        "staffPost": str(user.get("staffPost") or ""),
        "staffKind": str(user.get("staffKind") or ""),
        "cookies": cookies,
    }


def suggest_capture_creds(project: Project, workspace: Path) -> dict[str, Any]:
    """工厂弹层回显：建议账号（可改）。来源优先预览库，其次 demoAccounts。"""
    spec = _load_spec(workspace)
    db_name = str(getattr(project, "db_name", "") or "").strip()
    out: dict[str, Any] = {"db_name": db_name, "roles": {}}
    schema = spec.get("schema") if isinstance(spec.get("schema"), dict) else {}
    roles_meta = schema.get("roles") if isinstance(schema.get("roles"), dict) else {}
    posts = roles_meta.get("staff_posts") if isinstance(roles_meta.get("staff_posts"), list) else []
    want_roles = ["user", "admin"]
    if any(isinstance(p, dict) and p.get("id") for p in posts):
        want_roles.append("staff")
    for role in want_roles:
        user, pwd, src = _creds_for_role(spec, role, db_name=db_name)
        out["roles"][role] = {
            "username": user,
            "password": pwd,
            "source": src,
        }
    out["has_staff"] = "staff" in want_roles
    db_users = _list_sys_users(db_name)
    out["db_usernames"] = [
        {"username": r.get("username"), "role": r.get("role")} for r in db_users[:20]
    ]
    out["captcha_note"] = (
        "须用工厂「运行」页起的预览（带 captcha-plain）：API 可读验证码明文，登录页截图仍有验证码图。"
        "自行 mvn/npm 起的包默认无明文，采图会挂——不要另加第二套验证码方案。"
    )
    out["force_change_note"] = (
        "采图默认清改密/激活墙，避免截到改密页。"
        "若本开题论文就要「强制改密」那一屏，图位 path 含 force-change 时会保留闸；其它个案另开例外。"
    )
    return out


def capture_impl_shots(
    project: Project,
    workspace: Path,
    figures: list[dict[str, Any]],
    *,
    creds_override: dict[str, Any] | None = None,
    only_missing: bool = True,
) -> dict[str, Any]:
    """对有 path 的图位静默截屏；写 manifest。返回 merge 前的采图摘要。

    creds_override: {user:{username,password}, admin:{...}} 工厂弹层填写，优先于自动猜测。
    only_missing: 默认 True，已有非空 PNG 的图位跳过（二三十张时省一两分钟）。
    """
    fe_base, be_base = _preview_base(project)
    spec = _load_spec(workspace)
    root = impl_shots_dir(workspace)
    man0 = load_manifest(workspace)
    stored0 = man0.get("shots") if isinstance(man0.get("shots"), dict) else {}
    shots_plan: list[dict[str, Any]] = []
    roles_needed: set[str] = set()
    skipped_existing: list[str] = []
    for fig in figures:
        if not isinstance(fig, dict):
            continue
        path = str(fig.get("path") or "").strip()
        no = int(fig.get("figure_no") or 0)
        if not path or no <= 0:
            continue
        fid = str(fig.get("figure_id") or f"5.{no}")
        if only_missing and shot_already_ok(workspace, no, stored0.get(fid)):
            skipped_existing.append(fid)
            continue
        keep_gate = _is_force_change_path(path)
        # 登录页：匿名截（保留验证码图，与真包一致）；业务页按角色登录
        if "/login" in path.replace("\\", "/").lower() and not keep_gate:
            shots_plan.append(
                {
                    "id": fid,
                    "figure_no": no,
                    "path": path,
                    "role": "anon",
                    "out": shot_file_name(no),
                    "keep_auth_gate": False,
                }
            )
            continue
        role = str(fig.get("role") or "user").strip().lower() or "user"
        roles_needed.add(role)
        shots_plan.append(
            {
                "id": fid,
                "figure_no": no,
                "path": path,
                "role": role,
                "out": shot_file_name(no),
                "keep_auth_gate": keep_gate,
            }
        )
    if not shots_plan:
        if skipped_existing:
            write_progress(
                workspace,
                {
                    "status": "done",
                    "done": len(skipped_existing),
                    "total": len(skipped_existing),
                    "current_id": "",
                    "detail": "无可采缺图（已有文件均跳过）",
                },
            )
            return {
                "ok": True,
                "captured": [],
                "failed": [],
                "skipped_existing": skipped_existing,
                "elapsed_ms": 0,
                "only_missing": only_missing,
            }
        raise RuntimeError("没有可采的图位（模块未对上菜单路由）")

    write_progress(
        workspace,
        {
            "status": "running",
            "done": 0,
            "total": len(shots_plan),
            "current_id": "",
            "detail": "登录中…",
            "only_missing": only_missing,
            "skipped_existing": len(skipped_existing),
        },
    )

    sessions: dict[str, dict[str, str]] = {}
    db_name = str(getattr(project, "db_name", "") or "").strip()
    overrides = creds_override if isinstance(creds_override, dict) else {}
    planned_creds: list[tuple[str, str, str, str, str | None]] = []
    for role in sorted(roles_needed):
        ov = overrides.get(role) if isinstance(overrides.get(role), dict) else {}
        ov_user = str(ov.get("username") or "").strip()
        ov_pwd = str(ov.get("password") or "")
        if ov_user and ov_pwd:
            user, pwd, src = ov_user, ov_pwd, "factory-ui"
        else:
            user, pwd, src = _creds_for_role(spec, role, db_name=db_name)
        login_as = None
        # 门户多身份时 loginAs；管理端账号直接登
        if role == "user":
            schema = spec.get("schema") if isinstance(spec.get("schema"), dict) else {}
            roles = schema.get("roles") if isinstance(schema, dict) else {}
            user_slot = roles.get("user") if isinstance(roles, dict) else {}
            rid = str((user_slot or {}).get("id") or "").strip()
            if rid and rid not in ("user", "admin", "staff"):
                login_as = rid
        planned_creds.append((role, user, pwd, src, login_as))

    need_force_gate = any(s.get("keep_auth_gate") for s in shots_plan)
    # 人不点：清改密/激活/锁；验证码靠工厂起预览时的 captcha-plain
    # 若本次含强制改密图位 → 不清闸（个案例外）
    if need_force_gate:
        gate_note = "keep-force-change"
    else:
        gate_note = _relax_auth_gates(db_name, [u for _, u, _, _, _ in planned_creds])

    for role, user, pwd, src, login_as in planned_creds:
        try:
            user_obj = _api_login(be_base, user, pwd, login_as=login_as)
        except RuntimeError as e:
            db_users = _list_sys_users(db_name)
            tip = _login_fail_tip(
                role=role,
                username=user,
                err=e,
                db_name=db_name,
                db_users=db_users,
            )
            write_progress(
                workspace,
                {
                    "status": "error",
                    "done": 0,
                    "total": len(shots_plan),
                    "detail": tip[:400],
                },
            )
            raise RuntimeError(tip) from e
        # 普通采图：登录回包若仍带墙，再清一次库并去掉前端旗
        if not need_force_gate and (
            user_obj.get("mustChangePassword") or user_obj.get("mustActivateEmail")
        ):
            _relax_auth_gates(db_name, [user])
            user_obj = {
                **user_obj,
                "mustChangePassword": False,
                "mustActivateEmail": False,
            }
        sessions[role] = _session_blob(user_obj)

    plan = {
        "base_url": fe_base.rstrip("/"),
        "sessions": sessions,
        "shots": shots_plan,
        "out_dir": str(root),
        "progress_file": str(root / "progress.json"),
    }
    plan_path = root / "_capture_plan.json"
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")

    script = _harness_script()
    fe = _factory_frontend()
    if not script.is_file():
        raise RuntimeError(f"采图脚本缺失：{script}")
    node = "node.exe" if os.name == "nt" else "node"
    env = os.environ.copy()
    env["THESIS_IMPL_PLAN"] = str(plan_path)
    env["NODE_PATH"] = str(fe / "node_modules")
    env["LAYOUT_SMOKE_FE_ROOT"] = str(fe)
    # Windows 系统 Temp 偶发 EPERM（杀软/ACL）；与预览启动同源，改项目本地临时目录
    rt.apply_local_tmpdir(env, workspace / ".runtime-tmp" / "playwright")
    t0 = time.perf_counter()
    # 等稳加长后单张约 8–15s；超时按张数留余量
    proc = subprocess.run(
        [node, str(script)],
        cwd=str(script.parent),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=max(180, 40 * len(shots_plan)),
        check=False,
    )
    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    out = (proc.stdout or "").strip()
    err = (proc.stderr or "").strip()
    result: dict[str, Any] = {}
    if out:
        try:
            # 最后一行 JSON
            line = out.splitlines()[-1]
            result = json.loads(line)
        except Exception:  # noqa: BLE001
            result = {"ok": False, "detail": out[-1500:]}
    script_detail = ""
    if isinstance(result, dict):
        script_detail = str(result.get("detail") or result.get("error") or "").strip()
    if proc.returncode != 0 and not result:
        raw = (err or out)[-800:] or "采图进程失败"
        detail = operator_capture_error(raw)
        write_progress(
            workspace,
            {
                "status": "error",
                "done": 0,
                "total": len(shots_plan),
                "detail": detail,
            },
        )
        raise RuntimeError(detail)

    man = load_manifest(workspace)
    shots_map: dict[str, Any] = dict(man.get("shots") or {}) if isinstance(man.get("shots"), dict) else {}
    per = result.get("shots") if isinstance(result.get("shots"), list) else []
    ok_ids: list[str] = []
    fail_rows: list[dict[str, Any]] = []
    for row in per:
        if not isinstance(row, dict):
            continue
        fid = str(row.get("id") or "")
        if row.get("ok") and fid:
            shots_map[fid] = {
                "file": str(row.get("out") or ""),
                "path": str(row.get("path") or ""),
                "role": str(row.get("role") or ""),
                "ms": row.get("ms"),
            }
            ok_ids.append(fid)
        else:
            fail_rows.append(row)
    man["shots"] = shots_map
    man["captured_at"] = datetime.now(timezone.utc).isoformat()
    man["last_error"] = ""
    if fail_rows:
        # 按原因归并，禁止 5.1/5.2… 各跟同一句产品废话
        man["last_error"] = format_shot_failures(fail_rows)
        # 原文留底，避免清洗后无法排障
        man["last_error_raw"] = "；".join(
            f"{r.get('id')}:{r.get('detail') or r.get('error') or ''}"
            for r in fail_rows[:12]
            if isinstance(r, dict)
        )[:2000]
    if proc.returncode != 0 and not ok_ids:
        raw = (
            man.get("last_error_raw")
            or script_detail
            or err[-500:]
            or out[-500:]
            or "采图进程失败"
        )
        man["last_error_raw"] = str(raw)[:2000]
        tip = man.get("last_error") or operator_capture_error(raw)
        if not tip:
            tip = operator_capture_error(raw) or "截图失败，请确认预览就绪后重试"
        man["last_error"] = tip
        save_manifest(workspace, man)
        write_progress(
            workspace,
            {
                "status": "error",
                "done": 0,
                "total": len(shots_plan),
                "detail": tip[:400],
                "raw_detail": str(raw)[:800],
            },
        )
        raise RuntimeError(tip)
    if not fail_rows:
        man["last_error"] = ""
        man["last_error_raw"] = ""
    save_manifest(workspace, man)
    write_progress(
        workspace,
        {
            "status": "done",
            "done": len(ok_ids),
            "total": len(shots_plan),
            "current_id": "",
            "detail": "",
            "failed": len(fail_rows),
            "skipped_existing": len(skipped_existing),
        },
    )
    return {
        "ok": bool(ok_ids) and not fail_rows,
        "captured": ok_ids,
        "failed": fail_rows,
        "skipped_existing": skipped_existing,
        "elapsed_ms": elapsed_ms,
        "only_missing": only_missing,
        "gate_note": gate_note,
        "stdout_tail": out[-500:],
    }
