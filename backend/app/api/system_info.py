"""system_info.py — 由 system 聚合。"""

from __future__ import annotations

import asyncio
import subprocess
import time
from datetime import datetime

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import get_db
from app.llm.client import (
    monthly_tokens_breakdown,
    project_lifetime_token_rows,
    project_usage_chart,
    project_usage_rows,
    support_usage,
)
from app.llm.runtime import DEFAULT_DS, get_llm_flags, set_llm_flags
from app.models import LlmCall, Project, ProjectStatus, SettingRow
from app.schemas import (
    ApiOk,
    DeepSeekBalance,
    DeepSeekBalanceInfo,
    DeepSeekSettings,
    DeepSeekUpdate,
    GeminiSettings,
    GeminiUpdate,
    SampleProposalRequest,
    SampleProposalResult,
    SystemInfo,
    UnsplashSettings,
)
from app.services import runtime as rt
from app.services.projects import mask_key, reclaim_idle_ports

from app.api.system_router import router  # noqa: E402

_TOOL_VER_CACHE: dict[str, tuple[float, str]] = {}
_TOOL_VER_TTL = 60.0


def _cmd_version(name: str, *args: str) -> str:
    """用与 runtime 相同的可执行解析（Windows 上 mvn → mvn.cmd）。"""
    key = name + " ".join(args)
    now = time.monotonic()
    hit = _TOOL_VER_CACHE.get(key)
    if hit and now - hit[0] < _TOOL_VER_TTL:
        return hit[1]
    exe = rt._resolve_cmd(name)
    if not exe:
        val = "未检测到"
    else:
        try:
            out = subprocess.check_output(
                [exe, *args], stderr=subprocess.STDOUT, text=True, timeout=5
            )
            val = out.strip().splitlines()[0][:40]
        except Exception:  # noqa: BLE001
            val = "未检测到"
    _TOOL_VER_CACHE[key] = (now, val)
    return val


def _java_ver() -> str:
    key = "java"
    now = time.monotonic()
    hit = _TOOL_VER_CACHE.get(key)
    if hit and now - hit[0] < _TOOL_VER_TTL:
        return hit[1]
    try:
        out = subprocess.check_output(
            ["java", "-version"], stderr=subprocess.STDOUT, text=True, timeout=5
        )
        val = out.strip().splitlines()[0].replace('"', "")[:48]
    except Exception:  # noqa: BLE001
        val = "未检测到"
    _TOOL_VER_CACHE[key] = (now, val)
    return val


def _probe_used_ports(
    rows: list,
) -> tuple[list[int], list[int], list[int], list[int]]:
    """一次 netstat + 进程表。返回 managed_*/idle_*（used = 二者并集）。"""
    listening = rt.listening_tcp_ports()
    managed_be, managed_fe = [], []
    idle_be, idle_fe = [], []
    for pid, be, fe in rows:
        if rt.side_active(pid, be, "backend", listening):
            (managed_be if rt.backend_running(pid) else idle_be).append(be)
        if rt.side_active(pid, fe, "frontend", listening):
            (managed_fe if rt.frontend_running(pid) else idle_fe).append(fe)
    return managed_be, managed_fe, idle_be, idle_fe


def _probe_tool_versions() -> tuple[str, str, str]:
    return _java_ver(), _cmd_version("mvn", "-v"), _cmd_version("node", "-v")


def _factory_db_label() -> str:
    url = get_settings().database_url or ""
    if "sqlite" in url:
        # sqlite+aiosqlite:///D:/.../factory.db
        path = url.split("///")[-1] if "///" in url else url
        return f"SQLite · {path}"
    if "mysql" in url:
        # 隐藏密码
        try:
            after = url.split("://", 1)[1]
            cred, rest = after.split("@", 1)
            user = cred.split(":")[0]
            return f"MySQL · {user}@{rest.split('?')[0]}"
        except Exception:  # noqa: BLE001
            return "MySQL · (已配置)"
    return url[:64] or "未配置"


def _probe_student_mysql() -> str:
    """学生毕设库（GF_STUDENT_MYSQL_*），与工厂元数据库分开。"""
    s = get_settings()
    target = f"{s.gf_student_mysql_user}@{s.gf_student_mysql_host}:{s.gf_student_mysql_port}"
    try:
        import pymysql

        conn = pymysql.connect(
            host=s.gf_student_mysql_host,
            port=s.gf_student_mysql_port,
            user=s.gf_student_mysql_user,
            password=s.gf_student_mysql_password,
            connect_timeout=2,
        )
        conn.close()
        return f"{target} · 可达"
    except Exception as e:  # noqa: BLE001
        msg = str(e).split("\n")[0][:48]
        return f"{target} · 失败（{msg}）"


@router.get("/system", response_model=SystemInfo, tags=["系统"], summary="运行环境信息")
async def system_info(db: AsyncSession = Depends(get_db)):
    s = get_settings()
    result = await db.execute(select(Project.id, Project.backend_port, Project.frontend_port))
    rows = list(result.all())
    # 同步探测放到线程，避免堵死事件循环拖慢其它接口
    (managed_be, managed_fe, idle_be, idle_fe), (jdk, maven, node), mysql = await asyncio.gather(
        asyncio.to_thread(_probe_used_ports, rows),
        asyncio.to_thread(_probe_tool_versions),
        asyncio.to_thread(_probe_student_mysql),
    )
    managed_be, managed_fe = sorted(set(managed_be)), sorted(set(managed_fe))
    idle_be, idle_fe = sorted(set(idle_be)), sorted(set(idle_fe))
    return SystemInfo(
        jdk=jdk,
        maven=maven,
        node=node,
        mysql=mysql,
        factory_db=_factory_db_label(),
        public_host=s.public_host,
        bind_host=s.bind_host,
        backend_ports=f"{s.backend_port_start}–{s.backend_port_end}",
        frontend_ports=f"{s.frontend_port_start}–{s.frontend_port_end}",
        used_backend=sorted(set(managed_be) | set(idle_be)),
        used_frontend=sorted(set(managed_fe) | set(idle_fe)),
        managed_backend=managed_be,
        managed_frontend=managed_fe,
        idle_backend=idle_be,
        idle_frontend=idle_fe,
        workspace=str(s.workspace_dir.resolve()),
        uploads=str(s.uploads_dir.resolve()),
        skeletons=str(s.skeletons_dir.resolve()),
        cache=str(s.cache_dir.resolve()),
        preview_max_running=int(s.gf_preview_max_running),
        preview_running=len(managed_be),
    )


def read_changelog(limit: int = 80) -> dict:
    """本机仓库提交说明。帮助页不承担这件事。"""
    from app.core.config import ROOT

    limit = max(1, min(int(limit or 2000), 2000))
    root = str(ROOT)
    try:
        log = subprocess.run(
            [
                "git", "-C", root, "log", f"-n{limit}",
                "--since=400 days ago",
                "--date=short", "--pretty=format:%ad%x09%s",
            ],
            capture_output=True,
            text=True,
            timeout=8,
            encoding="utf-8",
            errors="replace",
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"ok": False, "error": str(exc)[:200], "items": [], "dirty": 0, "limit": limit}
    if log.returncode != 0:
        err = (log.stderr or log.stdout or "").strip().splitlines()
        return {
            "ok": False,
            "error": (err[-1] if err else "git log 失败")[:200],
            "items": [],
            "dirty": 0,
            "limit": limit,
        }
    items = []
    for line in (log.stdout or "").splitlines():
        parts = line.split("\t", 1)
        if len(parts) != 2 or not parts[0] or not parts[1]:
            continue
        items.append({"date": parts[0], "subject": parts[1]})
    dirty = 0
    try:
        status = subprocess.run(
            ["git", "-C", root, "status", "--porcelain"],
            capture_output=True,
            text=True,
            timeout=8,
            encoding="utf-8",
            errors="replace",
        )
        if status.returncode == 0:
            dirty = sum(1 for line in (status.stdout or "").splitlines() if line.strip())
    except (OSError, subprocess.TimeoutExpired):
        dirty = 0
    return {"ok": True, "items": items, "dirty": dirty, "limit": limit}


@router.get("/system/changelog", tags=["系统"], summary="本机 git 提交（更新日志）")
async def system_changelog(limit: int = 2000):
    return await asyncio.to_thread(read_changelog, limit)


@router.get("/system/layout-gate", response_model=ApiOk, tags=["系统"], summary="起包前布局检查摘要")
async def system_layout_gate():
    """基线台账对账与结构契约摘要。全表视觉检测不在本接口执行，见返回字段 smoke。"""
    from app.bake.layout_gate_status import layout_gate_snapshot

    from app.services.cpu_offload import run_cpu

    data = await run_cpu(layout_gate_snapshot)
    return ApiOk(ok=bool(data.get("ok")), message=str(data.get("summary") or ""), data=data)


@router.get(
    "/system/form-controls-gate",
    response_model=ApiOk,
    tags=["系统"],
    summary="可交互控件检查摘要",
)
async def system_form_controls_gate():
    """基线 C1～C3 控件契约摘要。出包另挂 p3controls，见返回字段 bake。"""
    from app.bake.form_controls_gate_status import form_controls_gate_snapshot

    from app.services.cpu_offload import run_cpu

    data = await run_cpu(form_controls_gate_snapshot)
    return ApiOk(ok=bool(data.get("ok")), message=str(data.get("summary") or ""), data=data)


@router.get("/system/cache", response_model=ApiOk, tags=["系统"], summary="共享缓存占用")
async def system_cache_status():
    """data/cache 与工作区 .runtime-tmp 占用；有预览在跑时 can_purge=false。"""
    from app.services import factory_cache_purge as cache_purge

    data = await asyncio.to_thread(cache_purge.cache_status)
    return ApiOk(ok=True, message="ok", data=data)


@router.post("/system/cache/purge", response_model=ApiOk, tags=["系统"], summary="清理共享缓存")
async def system_cache_purge():
    """删除 data/cache 内容，并清各工作区 .runtime-tmp。不动开题/工程/骨架/本机 Maven 仓库。

    有预览进程在跑时拒绝，避免弄坏联接中的前端依赖。
    """
    from app.services import factory_cache_purge as cache_purge

    data = await asyncio.to_thread(cache_purge.purge_factory_cache)
    return ApiOk(ok=bool(data.get("ok")), message=str(data.get("message") or ""), data=data)


@router.post("/system/free-ports", response_model=ApiOk, tags=["系统"], summary="释放僵尸端口")
async def free_ports(db: AsyncSession = Depends(get_db)):
    """清理未托管但仍占端口的僵尸进程；正在预览的项目不会被停止。"""
    result = await db.execute(select(Project))
    projects = list(result.scalars().all())

    def _run() -> tuple[int, int, dict[str, tuple[bool, bool]]]:
        listening = rt.listening_tcp_ports()
        cleaned = 0
        still_active = 0
        flags: dict[str, tuple[bool, bool]] = {}
        for p in projects:
            if rt.free_idle_ports(p.id, p.backend_port, p.frontend_port, listening):
                cleaned += 1
                flags[p.id] = (False, False)
            else:
                be = rt.side_active(p.id, p.backend_port, "backend", listening)
                fe = rt.side_active(p.id, p.frontend_port, "frontend", listening)
                flags[p.id] = (be, fe)
                if be or fe:
                    still_active += 1
            # free 可能改了端口占用，刷新 listening 成本高；批量结束前用旧集合同步即可
        return cleaned, still_active, flags

    cleaned, still_active, flags = await asyncio.to_thread(_run)
    await reclaim_idle_ports(db)
    for p in projects:
        be, fe = flags.get(p.id, (False, False))
        p.backend_running = be
        p.frontend_running = fe
        if not be and not fe:
            p.backend_port = 0
            p.frontend_port = 0
        if not be and not fe and p.status == ProjectStatus.running.value:
            p.status = ProjectStatus.generated.value
    await db.commit()
    data = {"cleaned": cleaned, "still_active": still_active}
    if cleaned and still_active:
        return ApiOk(
            message=(
                f"已清理 {cleaned} 个僵尸占用；另有 {still_active} 个预览仍在运行，"
                "请到项目详情停止"
            ),
            data=data,
        )
    if cleaned:
        return ApiOk(message=f"已清理 {cleaned} 个项目的僵尸端口占用", data=data)
    if still_active:
        return ApiOk(
            message=(
                f"当前 {still_active} 个占用均为正在运行的预览，"
                "请到对应项目详情停止；本按钮不会停运行中的预览"
            ),
            data=data,
        )
    return ApiOk(message="没有可释放的空闲占用", data=data)


@router.get("/catalog", tags=["系统"], summary="骨架与领域目录")
async def catalog():
    import logging
    import time

    log = logging.getLogger(__name__)
    t0 = time.perf_counter()
    from app.bake.catalog import (
        ARCHETYPES,
        CHROME_STYLES,
        DOMAIN_GROUPS,
        DOMAINS,
        LAYOUT_SHELLS,
        APPLY_SURFACE_STYLES,
        BORROW_SURFACE_STYLES,
        FOLLOW_SURFACE_STYLES,
        REPAIR_SURFACE_STYLES,
        APPROVE_SURFACE_STYLES,
        INTERACT_SURFACE_STYLES,
        CONTENT_SURFACE_STYLES,
        PORTAL_HOME_STYLES,
        RESERVE_SURFACE_STYLES,
        TRADE_SURFACE_STYLES,
        TYPE_PAIRINGS,
        themes_for_domain,
    )
    from app.bake.api_style import CART_MUTATE_STYLES, ITEM_REF_STYLES
    from app.bake.shell_color_swatches import list_shell_swatches
    from app.bake.shell_face import theme_shell_previews

    t_imp = (time.perf_counter() - t0) * 1000.0
    domain_group_of = {
        dom_id: group_id
        for group_id, _label, members in DOMAIN_GROUPS
        for dom_id in members
    }

    def _domain_row(dom_id: str) -> dict:
        meta = DOMAINS[dom_id]
        name = meta["label"]
        return {
            "id": dom_id,
            "name": name,
            "label": f"{dom_id} · {name}",
            "group": domain_group_of.get(dom_id),
        }

    payload = {
        "archetypes": [
            {"id": k, "label": f"{k} · {v['label']}"} for k, v in ARCHETYPES.items()
        ],
        "domains": [
            _domain_row(k) for k in DOMAINS if k != "DOM-GENERIC"
        ]
        + [_domain_row("DOM-GENERIC")],
        "domain_groups": [
            {"id": gid, "label": glabel, "domains": list(members)}
            for gid, glabel, members in DOMAIN_GROUPS
        ],
        "themes_by_domain": {k: themes_for_domain(k) for k in DOMAINS},
        "theme_shell_previews": theme_shell_previews(),
        "chrome_styles": list(CHROME_STYLES),
        "layout_shells": list(LAYOUT_SHELLS),
        "type_pairings": list(TYPE_PAIRINGS),
        "portal_home_styles": list(PORTAL_HOME_STYLES),
        "content_surface_styles": list(CONTENT_SURFACE_STYLES),
        "trade_surface_styles": list(TRADE_SURFACE_STYLES),
        "reserve_surface_styles": list(RESERVE_SURFACE_STYLES),
        "borrow_surface_styles": list(BORROW_SURFACE_STYLES),
        "apply_surface_styles": list(APPLY_SURFACE_STYLES),
        "interact_surface_styles": list(INTERACT_SURFACE_STYLES),
        "follow_surface_styles": list(FOLLOW_SURFACE_STYLES),
        "repair_surface_styles": list(REPAIR_SURFACE_STYLES),
        "approve_surface_styles": list(APPROVE_SURFACE_STYLES),
        "api_style_axes": {
            "item_ref": list(ITEM_REF_STYLES),
            "cart_mutate": list(CART_MUTATE_STYLES),
        },
        "shell_color_swatches": list_shell_swatches(),
    }
    log.info(
        "timing route=catalog ms=%.1f import_ms=%.1f db_queries=0",
        (time.perf_counter() - t0) * 1000.0,
        t_imp,
    )
    return payload

