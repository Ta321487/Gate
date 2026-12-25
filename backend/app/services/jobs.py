"""生成 Job：bake 为主，LLM 分岛，门禁后打包。"""

from __future__ import annotations

import asyncio
import logging
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from app.bake.engine import bake_project
from app.bake.gates import evaluate_domain_gates
from app.core.config import get_settings
from app.core.database import SessionLocal
from app.llm.agents import (
    run_fix_agent,
    run_qa_agent,
    run_spec_agent,
)
from app.llm.unit_flow import format_fill_step_meta, run_fill_pipeline
from app.llm.runtime import load_llm_runtime
from app.models import Job, JobKind, JobStatus, Project, ProjectOverrides, ProjectStatus
from app.services.projects import MSG_DOWNLOAD_GATES
from app.services.proposal import load_merged_proposal_text
from app.services.bake_fail_classify import classify_bake_error
from app.services.gate_report import attach_gate_report
from app.services.cpu_offload import run_cpu
from app.services.delivery_review import (
    apply_finalized_pack,
    apply_qa_to_gates,
    evaluate_workspace_gates,
    finalize_pack_files,
    forbid_full_rebake,
)

logger = logging.getLogger("gf.job")


async def _reapply_project_overrides(
    db: AsyncSession, project_id: str, workspace: Path
) -> None:
    """若元库有 overrides，叠回工作区（失败只打日志，不挡 bake）。"""
    try:
        row = await db.get(ProjectOverrides, project_id)
        if not row or not isinstance(row.payload, dict) or not row.payload:
            return
        from app.bake.overrides import apply_overrides_to_workspace

        applied = await asyncio.to_thread(
            apply_overrides_to_workspace, workspace, dict(row.payload)
        )
        # 失效键回写 DB，便于控制台清理
        if applied.get("_stale") != (row.payload or {}).get("_stale") or applied.get(
            "module_labels"
        ) != (row.payload or {}).get("module_labels"):
            row.payload = applied
            flag_modified(row, "payload")
            await db.commit()
    except Exception:  # noqa: BLE001
        logger.exception("overrides reapply failed project=%s", project_id)


def _apply_job_error(
    job: Job,
    error: str | None,
    *,
    gates: dict[str, Any] | None = None,
) -> None:
    """同步 job.error 与稳定 error_code；清空 error 时清空 code。"""
    if not error:
        job.error = None
        job.error_code = None
        return
    job.error = error
    result = classify_bake_error(
        error,
        step=getattr(job, "step", None),
        steps=job.steps if isinstance(job.steps, list) else None,
        gates=gates,
    )
    job.error_code = result.code

STEP_DEFS = [
    ("parse_merge", "解析开题 · 合并 Spec"),
    ("copy_bake", "复制骨架 · 领域 SQL"),
    ("island_fill", "业务配置填充"),
    ("build_verify", "构建验证"),
    ("gate_e2e", "门禁：登录 + 主流程"),
    ("pack", "清单验收 · 打包 ZIP"),
]


def _default_steps() -> list[dict[str, Any]]:
    # pending 与前端 step-rail CSS 对齐（旧数据 wait 由前端兼容）
    return [{"key": k, "title": t, "status": "pending", "meta": ""} for k, t in STEP_DEFS]


def resume_step_index(steps: list[dict[str, Any]] | None) -> int:
    """失败/中断续跑起点：首个非 done 的步骤；全成功则 0。"""
    if not steps:
        return 0
    for i, s in enumerate(steps):
        st = str((s or {}).get("status") or "pending")
        if st != "done":
            return i
    return 0


def _short_error(exc: BaseException | str, *, limit: int = 280) -> str:
    """任务失败短文案；占用类自动补「谁可能占着」与重试指引（可略长于 limit）。"""
    from app.services.project_disk import humanize_job_exception

    text = humanize_job_exception(exc)
    text = " ".join(text.split()) or "未知错误"
    # 占用说明含路径与进程，280 会砍掉「怎么重试」；给足篇幅
    cap = 520 if "工作区文件被占用" in text else limit
    if len(text) > cap:
        return text[: cap - 1] + "…"
    return text


def _gate_fail_summary(gates: dict[str, Any] | None) -> str:
    """优先可接题边界 / 首个未过项文案；勿把已通过的 p2.detail 整包甩进日志。"""
    g = gates or {}
    acc = g.get("accept")
    if isinstance(acc, dict) and acc.get("ok") is False:
        return _short_error(acc.get("desc") or acc.get("label") or "可接题边界未通过", limit=200)
    # 含 p3q（QA）/ p3s（语义）；漏列时 overall=False 会落到笼统「主流程或功能清单未通过」
    for k in (
        "p3c",
        "p3d",
        "p3t",
        "p3q",
        "p3copy",
        "p3s",
        "p3lean",
        "p3layout",
        "p3controls",
        "p3n",
        "p3ac",
        "p3a",
        "p3b",
        "p2",
        "p1",
        "p0b",
        "p0a",
    ):
        item = g.get(k)
        if not isinstance(item, dict) or item.get("ok") is not False:
            continue
        label = item.get("label") or k
        desc = item.get("desc")
        if desc:
            return _short_error(f"{label} · {desc}", limit=200)
        detail = item.get("detail")
        if isinstance(detail, dict):
            bad = []
            if detail.get("files_ok") is False:
                bad.append("缺文件")
            if detail.get("missing"):
                bad.append("missing=" + ",".join(str(x) for x in detail["missing"][:6]))
            if detail.get("missing_routes"):
                bad.append("缺路由")
            if detail.get("logic") is False:
                bad.append("主路径逻辑")
            if detail.get("routes") is False:
                bad.append("路由")
            if bad:
                return _short_error(f"{label} · " + "；".join(bad), limit=200)
        return _short_error(label, limit=200)
    return "主流程或功能清单未通过"


_MODE_ZH = {
    "llm": "大模型",
    "deterministic": "确定性",
    "deterministic_recover": "确定性恢复",
    "deterministic_only": "仅确定性",
    "llm_fallback_deterministic": "大模型回退·确定性",
    "llm_failed": "大模型失败",
    "llm_failed_keep_old": "大模型失败·保留旧值",
    "clean": "无需补全",
    "skip": "跳过",
    "gaps_only": "仅补缺口",
    "branch_refine": "分支精炼",
}


def _mode_zh(mode: Any) -> str:
    key = str(mode or "").strip()
    return _MODE_ZH.get(key, key or "—")


def _fail_running_step(steps: list[dict[str, Any]] | None, meta: str) -> list[dict[str, Any]]:
    """把当前 run 步标为 fail；若无 run 则标首个非 done。"""
    out = [dict(s or {}) for s in (steps or [])]
    if not out:
        return out
    for s in out:
        if str(s.get("status") or "") == "run":
            s["status"] = "fail"
            s["meta"] = meta
            return out
    for s in out:
        if str(s.get("status") or "") != "done":
            s["status"] = "fail"
            s["meta"] = meta
            return out
    return out


# 任务日志 RUN 锚点：供控制台按次切段；时间戳由 append_log 统一加前缀
RUN_START_MARK = "======== RUN start"
RUN_END_MARK = "======== RUN end"


def format_run_start(job_id: int) -> str:
    return f"{RUN_START_MARK} · job={int(job_id)} ========"


def format_run_end(outcome: str, detail: str = "") -> str:
    """outcome：SUCCESS / FAIL / GATE_FAIL / CANCELLED。"""
    oc = (outcome or "FAIL").strip().upper() or "FAIL"
    d = (detail or "").replace("\n", " ").strip()
    if d:
        return f"{RUN_END_MARK} · {oc} · {d[:120]} ========"
    return f"{RUN_END_MARK} · {oc} ========"


def _append_log_sync(project_id: str, line: str) -> None:
    settings = get_settings()
    log_file = settings.logs_dir / project_id / "job.log"
    log_file.parent.mkdir(parents=True, exist_ok=True)
    with log_file.open("a", encoding="utf-8") as f:
        f.write(f"[{datetime.now().strftime('%m-%d %H:%M:%S')}] {line}\n")


async def append_log(project_id: str, line: str) -> None:
    await asyncio.to_thread(_append_log_sync, project_id, line)


def evaluate_gates(project: Project, workspace: Path) -> dict[str, Any]:
    """按领域跑门禁；Library 校验文件契约 + 主路径逻辑。"""
    return evaluate_domain_gates(workspace, project.spec or {})


# 工厂内部产物，不进学生交付 ZIP（含 .factory/defense-ppt 旁路、预览 JVM 临时目录）
_ZIP_EXCLUDE_NAMES = frozenset({"spec.json", "domain.schema.json"})
_ZIP_EXCLUDE_DIRS = frozenset(
    {"node_modules", "target", ".git", "islands", ".vite", ".factory", ".runtime-tmp"}
)


def pack_zip(workspace: Path, zip_path: Path) -> None:
    """打包学生交付 ZIP：跳过排除目录；先写临时文件再替换，避免中断留下坏包。"""
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = zip_path.with_suffix(zip_path.suffix + ".packing")
    if tmp_path.exists():
        try:
            tmp_path.unlink()
        except OSError:
            pass
    with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for dirpath, dirnames, filenames in workspace.walk():
            # 原地剪枝，避免扫进 node_modules / target
            dirnames[:] = [d for d in dirnames if d not in _ZIP_EXCLUDE_DIRS]
            base = Path(dirpath)
            for name in filenames:
                if name in _ZIP_EXCLUDE_NAMES:
                    continue
                path = base / name
                if not path.is_file():
                    continue
                rel = path.relative_to(workspace)
                if set(rel.parts) & _ZIP_EXCLUDE_DIRS:
                    continue
                zf.write(path, rel.as_posix())
    if zip_path.exists():
        zip_path.unlink()
    tmp_path.replace(zip_path)


async def fail_orphaned_jobs() -> int:
    """进程重启后，DB 里仍 running/queued 的任务已无内存 Task，标失败避免进度条卡死。"""
    from app.core.database import SessionLocal

    n = 0
    async with SessionLocal() as db:
        q = await db.execute(
            select(Job).where(
                Job.status.in_([JobStatus.queued.value, JobStatus.running.value])
            )
        )
        orphans: list[tuple[Job, bool]] = []
        for job in q.scalars().all():
            was_running = job.status == JobStatus.running.value
            job.status = JobStatus.failed.value
            _apply_job_error(job, "服务重启，任务中断 · 请从失败步骤重试")
            job.steps = _fail_running_step(job.steps, "服务重启中断")
            job.finished_at = datetime.now()
            kind = str(getattr(job, "kind", None) or JobKind.bake.value)
            # 答辩 PPT 旁路不得动 project.status / zip_ready
            # 中断 ≠ 用户取消：打回 failed，禁止伪装「待生成」
            if kind == JobKind.bake.value:
                project = await db.get(Project, job.project_id)
                if project and project.status == ProjectStatus.generating.value:
                    project.status = ProjectStatus.failed.value
                    project.zip_ready = False
            orphans.append((job, was_running))
            n += 1
        if n:
            await db.commit()
        orphan_msg = "服务重启，任务中断 · 请从失败步骤重试"
        for job, was_running in orphans:
            if not was_running:
                continue
            try:
                await append_log(job.project_id, format_run_end("FAIL", orphan_msg))
            except Exception:  # noqa: BLE001
                logger.exception("orphan job log append failed project=%s", job.project_id)
    return n


async def _finalize_cancelled_bake_job(job_id: int, *, project_id: str | None) -> None:
    """处理 run_job 收到的 CancelledError（独立会话，避免踩脏对象）。

    - 已被 cancel_job / start_job 写成 cancelled：只补日志，**不**改 project
      （start_job 场景下 project 已是新任务的 generating）。
    - 仍为 queued/running：视为进程中断，标 failed + project failed，
      禁止伪装成「用户取消 → 待生成」。
    """
    async with SessionLocal() as db2:
        job2 = await db2.get(Job, job_id)
        if not job2:
            return
        kind = str(getattr(job2, "kind", None) or JobKind.bake.value)
        st = str(job2.status or "")
        already_final = st in (
            JobStatus.success.value,
            JobStatus.failed.value,
            JobStatus.cancelled.value,
        )
        log_outcome = "CANCELLED"
        log_detail = ""
        if already_final:
            if not job2.finished_at:
                job2.finished_at = datetime.now()
            await db2.commit()
        else:
            # 未先被标终态 → 服务重载/进程退出类中断
            job2.status = JobStatus.failed.value
            _apply_job_error(job2, "任务中断 · 请重试")
            job2.steps = _fail_running_step(job2.steps, "任务中断")
            job2.finished_at = datetime.now()
            log_outcome = "FAIL"
            log_detail = "任务中断 · 请重试"
            if kind == JobKind.bake.value and project_id:
                other = await db2.execute(
                    select(Job.id)
                    .where(
                        Job.project_id == project_id,
                        Job.id != job_id,
                        Job.status.in_(
                            [JobStatus.queued.value, JobStatus.running.value]
                        ),
                    )
                    .limit(1)
                )
                if other.scalar_one_or_none() is None:
                    project2 = await db2.get(Project, project_id)
                    if project2 and project2.status == ProjectStatus.generating.value:
                        project2.status = ProjectStatus.failed.value
                        project2.zip_ready = False
            await db2.commit()
        if project_id:
            try:
                await append_log(project_id, format_run_end(log_outcome, log_detail))
            except Exception:  # noqa: BLE001
                pass


async def run_job(job_id: int, from_step: int = 0) -> None:
    async with SessionLocal() as db:
        job = await db.get(Job, job_id)
        if not job:
            return
        project = await db.get(Project, job.project_id)
        if not project:
            job.status = JobStatus.failed.value
            _apply_job_error(job, "项目不存在")
            await db.commit()
            return

        from_step = max(0, min(int(from_step or 0), len(STEP_DEFS) - 1))
        resolved = forbid_full_rebake(project, from_step)
        if resolved is None:
            job.status = JobStatus.failed.value
            _apply_job_error(
                job,
                "交付复审进行中 · 不可重跑生成：仅同步 ZIP 请验收后重打包；须改工程重出包请先结束复审",
            )
            job.finished_at = datetime.now()
            await db.commit()
            return
        from_step = resolved
        job.status = JobStatus.running.value
        job.started_at = datetime.now()
        _apply_job_error(job, None)
        job.steps = _default_steps()
        project.status = ProjectStatus.generating.value
        project.zip_ready = False
        project.delivery_mark = "none"
        if from_step <= 1:
            from app.services.delivery_review import empty_review_state

            project.delivery_review = empty_review_state()
            flag_modified(project, "delivery_review")
        await db.commit()

        async def set_step(idx: int, status: str, meta: str = "") -> None:
            steps = list(job.steps or [])
            if idx < len(steps):
                steps[idx] = {**steps[idx], "status": status, "meta": meta}
            job.steps = steps
            job.step = steps[idx]["key"] if idx < len(steps) else job.step
            job.progress = int((idx + (1 if status == "done" else 0.5)) / len(STEP_DEFS) * 100)
            await db.commit()
            await append_log(project.id, f"{steps[idx]['key']} {status} {meta}".strip())

        try:
            from app.bake.catalog import normalize_theme
            from app.bake.domain_schema import ensure_spec_schema
            from app.services import runtime as rt

            llm_rt = await load_llm_runtime(db)

            workspace: Path | None = None
            if project.workspace_path:
                wp = Path(project.workspace_path)
                if wp.exists():
                    workspace = wp

            await append_log(project.id, format_run_start(job_id))

            # 一点生成就停预览，避免 Spec 阶段仍挂着旧前端（列表「生成中+运行中」误导）
            await asyncio.to_thread(
                rt.stop_all, project.id, project.backend_port, project.frontend_port
            )
            project.backend_running = False
            project.frontend_running = False
            await db.commit()
            await append_log(project.id, "preview stopped · 生成前已停旧进程")

            # 续跑若工作区没了，至少从 bake 重来
            if from_step > 1 and workspace is None:
                await append_log(project.id, "RESUME · workspace missing → bake")
                from_step = 1

            if from_step > 0:
                await append_log(project.id, f"RESUME from step[{from_step}] {STEP_DEFS[from_step][0]}")
                for i in range(from_step):
                    await set_step(i, "done", "跳过 · 续跑")

            # 1 Spec Agent（上传时可能已跑；生成时再补强一次）
            if from_step <= 0:
                await set_step(0, "run", "解析与匹配")
                raw = ""
                if project.source_path:
                    # 读开题可能较慢（PDF / 多文件），勿堵事件循环
                    raw = await run_cpu(load_merged_proposal_text, project.source_path)
                if isinstance(project.spec, dict):
                    project.spec = await run_spec_agent(
                        db, llm_rt, project_id=project.id, raw_text=raw, spec=dict(project.spec)
                    )
                    if project.spec.get("title"):
                        project.title = str(project.spec["title"])[:200]
                    flag_modified(project, "spec")
                await set_step(
                    0,
                    "done",
                    "大模型润色"
                    if llm_rt.stage_on("parse_spec") and llm_rt.configured
                    else "关键词匹配",
                )
                await asyncio.sleep(0.2)

            # 2 bake —— copytree / 下图 / 灌库都是同步重活，必须进线程，否则整站 API 假死
            if from_step <= 1:
                await set_step(1, "run", "复制骨架")
                # 再停一次：防 Spec 期间又有人点了启动；rmtree 前必须空端口
                await asyncio.to_thread(
                    rt.stop_all, project.id, project.backend_port, project.frontend_port
                )
                # 与删项目同口径：等到 STORE/端口空闲，再给 Windows 句柄释放缓冲
                await asyncio.to_thread(
                    rt.wait_runtime_cleared,
                    project.id,
                    project.backend_port,
                    project.frontend_port,
                )
                project.backend_running = False
                project.frontend_running = False

                project.theme = normalize_theme(project.theme, project.domain)
                if isinstance(project.spec, dict):
                    from app.bake.stack_scan import (
                        normalize_ai_assistant,
                        normalize_persistence,
                        normalize_spring_security,
                    )

                    pers = normalize_persistence(
                        getattr(project, "persistence", None)
                        or project.spec.get("persistence")
                    )
                    sec = normalize_spring_security(
                        getattr(project, "spring_security", None)
                        if getattr(project, "spring_security", None) is not None
                        else project.spec.get("spring_security")
                    )
                    ai = normalize_ai_assistant(
                        getattr(project, "ai_assistant", None)
                        if getattr(project, "ai_assistant", None) is not None
                        else project.spec.get("ai_assistant")
                    )
                    project.persistence = pers
                    project.spring_security = sec
                    project.ai_assistant = ai
                    project.spec = ensure_spec_schema(
                        {
                            **project.spec,
                            "theme": project.theme,
                            "persistence": pers,
                            "spine": "spa",
                            "spring_security": sec,
                            "ai_assistant": ai,
                            "addons": {
                                **(project.spec.get("addons") or {}),
                                "spring_security": sec,
                                "ai_assistant": ai,
                            },
                        }
                    )
                    flag_modified(project, "spec")
                # 快照进线程，避免 ORM 对象跨线程
                bake_id, bake_spec, bake_db = project.id, dict(project.spec or {}), project.db_name
                await db.commit()
                workspace = await run_cpu(bake_project, bake_id, bake_spec, bake_db)
                project.workspace_path = str(workspace)
                # Overrides：DB 真源叠回 islands（stash 已保留盘上文件；此处补「仅 DB 有」）
                await _reapply_project_overrides(db, project.id, workspace)
                try:
                    from app.services.student_db import reset_student_schema

                    # 重 bake 必须洗库：INSERT IGNORE 否则会留下旧货皮/旧分类种子
                    await db.commit()
                    await run_cpu(
                        reset_student_schema,
                        workspace,
                        project.db_name,
                    )
                    await set_step(1, "done", "骨架就绪 · 库表已准备")
                except RuntimeError as e:
                    await set_step(1, "done", f"骨架就绪 · 库表跳过：{e}")
                await asyncio.sleep(0.2)
            elif workspace is None:
                raise RuntimeError("工作区不存在，无法续跑，请重新一键生成")

            # 3 拆解式填岛：Plan → Unit 并发 → Merge（ island / ER / 模块 / 用例 ）
            if from_step <= 2:
                await set_step(2, "run", "业务配置填充")
                from app.services.fill_events import fill_event_hub

                await fill_event_hub.reset(project.id)

                async def _fill_event(ev: dict) -> None:
                    await fill_event_hub.handle(project.id, ev)
                    t = ev.get("type", "")
                    uid = ev.get("unit_id", "")
                    if t == "unit_started":
                        await append_log(project.id, f"unit · start {uid}")
                    elif t == "unit_skipped":
                        await append_log(project.id, f"unit · skipped {uid}")
                    elif t in ("unit_done", "unit_failed"):
                        await append_log(
                            project.id,
                            f"unit · {t} {uid} {ev.get('error', '')}".strip(),
                        )

                spec_fill = dict(project.spec or {}) if isinstance(project.spec, dict) else {}
                summary = await run_fill_pipeline(
                    db,
                    project_id=project.id,
                    workspace=workspace,
                    spec=spec_fill,
                    source_path=project.source_path,
                    llm_enabled=bool(project.llm_enabled),
                    merge=True,
                    on_event=_fill_event,
                    llm_rt=llm_rt,
                )
                project.spec = spec_fill
                if isinstance(project.spec, dict) and summary.merge_result and not summary.merge_result.ok:
                    raise RuntimeError(summary.merge_result.detail or "填岛合并失败")
                flag_modified(project, "spec")
                accept = (project.spec or {}).get("accept") if isinstance(project.spec, dict) else None
                meta = format_fill_step_meta(summary, accept=accept)
                written_n = len(summary.merge_result.written_paths()) if summary.merge_result else 0
                await fill_event_hub.handle(
                    project.id,
                    {
                        "type": "fill_complete",
                        "done": summary.done,
                        "total": len(summary.results),
                    },
                )
                await set_step(2, "done", f"{meta} · 写入={written_n}")
                # 填岛可能回带未挂岛源码 / 工厂注记；门禁前唯一收口（失败禁止装绿）
                from app.bake.pack_prune import close_student_pack_before_gates

                try:
                    await db.commit()
                    await run_cpu(
                        close_student_pack_before_gates,
                        workspace,
                        dict(project.spec or {}),
                    )
                except Exception as he:  # noqa: BLE001
                    raise RuntimeError(f"学生包收口失败（填岛后裁剪）：{he}") from he
                # LLM 填岛可能重写 module_labels；手调键再叠一次
                await _reapply_project_overrides(db, project.id, workspace)
                await asyncio.sleep(0.2)

            # 4 构建验证 + Fix Agent（编译中通过 meta 刷新子进度文案）
            if from_step <= 3:
                await set_step(3, "run", "准备编译…")

                async def _build_status(msg: str) -> None:
                    await set_step(3, "run", msg)

                build_ok, build_meta = await run_fix_agent(
                    db,
                    llm_rt,
                    project_id=project.id,
                    workspace=workspace,
                    spec=project.spec,
                    on_status=_build_status,
                )
                if not build_ok:
                    raise RuntimeError(build_meta or "构建验证失败")
                await set_step(3, "done", build_meta)
                # Fix Agent 可能为消编译红从骨架回拷胖件；评门禁前唯一收口
                # evaluate 只评不改盘，收口必须在此完成（详情投影也会调 evaluate，禁止塞进门禁）
                from app.bake.pack_prune import close_student_pack_before_gates

                spec_heal = dict(project.spec or {})
                try:
                    await db.commit()
                    await run_cpu(
                        close_student_pack_before_gates, workspace, spec_heal
                    )
                except Exception as he:  # noqa: BLE001
                    raise RuntimeError(f"学生包收口失败（编译后裁剪）：{he}") from he
                await asyncio.sleep(0.2)

            # 5 gates：整段跑或续跑直打包前都必须过机闸+QA（关 LLM / 异常不得装绿放行）
            if from_step <= 4 or from_step == 5:
                if from_step == 5:
                    await append_log(
                        project.id,
                        "续跑打包前强制复检门禁 · 禁止跳过质量红解锁 ZIP",
                    )
                await set_step(4, "run", "门禁验收")
                # 支付等脏文案先洗再评；洗失败 = 生成失败
                try:
                    from app.services.student_copy import (
                        apply_student_copy_scrub,
                        prepare_student_copy_scrub,
                    )

                    await db.commit()
                    prepared = await run_cpu(
                        prepare_student_copy_scrub,
                        workspace,
                        dict(project.spec or {}),
                    )
                    apply_student_copy_scrub(project, prepared)
                    flag_modified(project, "spec")
                    flag_modified(project, "gates")
                    flag_modified(project, "checklist")
                except Exception as se:  # noqa: BLE001
                    raise RuntimeError(f"出包前学生文案清洗失败：{se}") from se

                gate_spec = dict(project.spec or {})
                await db.commit()
                gates = await run_cpu(evaluate_workspace_gates, workspace, gate_spec)
                project.gates = {k: v for k, v in gates.items() if k != "checklist"}
                project.checklist = gates.get("checklist") or []

                try:
                    qa = await run_qa_agent(
                        db,
                        llm_rt,
                        project_id=project.id,
                        workspace=workspace,
                        spec=project.spec,
                    )
                except Exception as qe:  # noqa: BLE001
                    await append_log(project.id, f"QA fail · {qe}")
                    qa = {
                        "ok": False,
                        "mode": "failed",
                        "summary": f"QA 执行失败，禁止放行 · {qe}",
                        "findings": [
                            {
                                "level": "error",
                                "msg": str(qe)[:200],
                                "where": "qa",
                            }
                        ],
                    }
                apply_qa_to_gates(gates, qa)
                project.gates = {k: v for k, v in gates.items() if k != "checklist"}
                project.checklist = gates.get("checklist") or []
                # 本 Job 落门禁快照；新任务新行，不覆盖历史 jobs.gate_report
                attach_gate_report(
                    job,
                    gates,
                    checklist=project.checklist if isinstance(project.checklist, list) else None,
                )
                await append_log(
                    project.id,
                    f"QA · ok={bool(qa.get('ok'))} · mode={qa.get('mode') or '?'} · "
                    f"{str(qa.get('summary') or '')[:120]}",
                )

                if not gates.get("overall") or not gates.get("zip_allowed"):
                    detail = _gate_fail_summary(gates)
                    await set_step(4, "fail", detail)
                    job.status = JobStatus.failed.value
                    _apply_job_error(
                        job,
                        f"{MSG_DOWNLOAD_GATES} · {detail}",
                        gates=gates if isinstance(gates, dict) else None,
                    )
                    job.finished_at = datetime.now()
                    project.status = ProjectStatus.failed.value
                    project.zip_ready = False
                    await db.commit()
                    await append_log(project.id, f"GATE FAIL · {detail}")
                    await append_log(project.id, format_run_end("GATE_FAIL", detail))
                    return

                await set_step(4, "done", "门禁与质量摘要通过")
                await asyncio.sleep(0.2)

            # 6 pack
            if from_step <= 5:
                await set_step(5, "run", "打包交付")
                settings = get_settings()
                from app.bake.naming import resolve_slug_from_spec, zip_storage_name

                slug = resolve_slug_from_spec(project.spec, project.domain)
                zip_path = settings.workspace_dir / zip_storage_name(project.id, slug)
                # 清理旧固定名，避免残留
                legacy = settings.workspace_dir / f"{project.id}-thesis-app.zip"
                if legacy.exists() and legacy != zip_path:
                    try:
                        legacy.unlink()
                    except OSError:
                        pass
                g_final = project.gates if isinstance(project.gates, dict) else {}
                if not g_final.get("overall") or not g_final.get("zip_allowed"):
                    detail = _gate_fail_summary(g_final)
                    raise RuntimeError(
                        f"打包前门禁未放行，禁止 SUCCESS · {detail}"
                    )
                await db.commit()
                ws_hash = await run_cpu(finalize_pack_files, workspace, zip_path)
                apply_finalized_pack(
                    project, workspace, zip_path, ws_hash, is_repack=False
                )
                flag_modified(project, "delivery_review")
                project.zip_path = str(zip_path)
                if isinstance(project.spec, dict):
                    from app.bake.naming import zip_download_name

                    project.spec["delivery_slug"] = slug
                    project.spec["zip_name"] = zip_download_name(slug, project.id)
                    meta = project.spec.get("match_meta")
                    if isinstance(meta, dict):
                        meta["delivery_slug"] = slug
                        meta["zip_name"] = project.spec["zip_name"]
                    flag_modified(project, "spec")
                project.zip_ready = True
                project.status = ProjectStatus.generated.value
                await set_step(5, "done", zip_path.name)

            g_ok = project.gates if isinstance(project.gates, dict) else {}
            if from_step <= 5 and (
                not g_ok.get("overall") or not g_ok.get("zip_allowed")
            ):
                detail = _gate_fail_summary(g_ok)
                raise RuntimeError(f"门禁未放行，禁止 SUCCESS · {detail}")

            # 续跑跳过门禁步时：仍把当时 project 门禁挂到本 Job（新行，不改历史）
            if getattr(job, "gate_report", None) is None and g_ok:
                attach_gate_report(
                    job,
                    g_ok,
                    checklist=project.checklist if isinstance(project.checklist, list) else None,
                )

            job.status = JobStatus.success.value
            job.progress = 100
            job.finished_at = datetime.now()
            await db.commit()
            await append_log(project.id, "SUCCESS · zip unlocked")
            await append_log(project.id, format_run_end("SUCCESS"))
        except asyncio.CancelledError:
            # cancel_job / start_job 可能已在别的会话写过终态；本会话 project 可能是脏的。
            # 禁止无脑把 project 打回 ready（会把新任务的 generating 踩掉，刷新后像「待生成+已取消」）。
            pid = str(project.id) if project and getattr(project, "id", None) else None
            try:
                await db.rollback()
            except Exception:  # noqa: BLE001
                pass
            await _finalize_cancelled_bake_job(int(job_id), project_id=pid)
            raise
        except Exception as e:  # noqa: BLE001
            logger.exception("job failed")
            err = _short_error(e)
            project_id = project.id
            try:
                job.status = JobStatus.failed.value
                job.steps = _fail_running_step(job.steps, err)
                _apply_job_error(job, err)
                job.finished_at = datetime.now()
                project.status = ProjectStatus.failed.value
                project.zip_ready = False
                project.delivery_mark = "none"
                await db.commit()
            except Exception:  # noqa: BLE001
                # Session 可能已被并发 commit 污染；换新会话落失败态
                logger.exception("job failed status commit failed; retry fresh session")
                async with SessionLocal() as db2:
                    job2 = await db2.get(Job, job_id)
                    project2 = await db2.get(Project, project_id)
                    if job2:
                        job2.status = JobStatus.failed.value
                        job2.steps = _fail_running_step(job2.steps, err)
                        _apply_job_error(job2, err)
                        job2.finished_at = datetime.now()
                    if project2:
                        project2.status = ProjectStatus.failed.value
                        project2.zip_ready = False
                        project2.delivery_mark = "none"
                    await db2.commit()
            await append_log(project_id, f"ERROR {err}")
            await append_log(project_id, format_run_end("FAIL", err))
            try:
                from app.services.fill_events import fill_event_hub

                snap = fill_event_hub.snapshot(project_id)
                if snap.get("phase") == "running":
                    await fill_event_hub.handle(
                        project_id,
                        {"type": "fill_failed", "error": err},
                    )
            except Exception:  # noqa: BLE001
                pass


_running: dict[int, asyncio.Task] = {}


def resolve_bake_from_step(project: Project, from_step: int = 0) -> int:
    """解析 bake 起点。

    一键生成 / 重新生成（from_step=0）必须整段跑（含 copy_bake）。
    禁止因「已有工作区 / 已生成」偷偷跳到门禁步——否则基线修洞后 ZIP 仍是旧工程。
    仅显式续跑（retry 传入 >0）才可跳过前序步骤；复审中仍由 forbid_full_rebake 拦截。
    """
    step = max(0, min(int(from_step or 0), len(STEP_DEFS) - 1))
    resolved = forbid_full_rebake(project, step)
    if resolved is None:
        raise ValueError(
            "交付复审进行中 · 不可重跑生成：仅同步 ZIP 请验收后重打包；须改工程重出包请先结束复审"
        )
    return int(resolved)


async def start_job(
    db: AsyncSession,
    project: Project,
    *,
    from_step: int = 0,
) -> Job:
    # 只取消同项目 bake 任务；答辩 PPT（kind=defense_ppt）互不干扰
    q = await db.execute(
        select(Job).where(
            Job.project_id == project.id,
            Job.status.in_([JobStatus.queued.value, JobStatus.running.value]),
        )
    )
    for old in q.scalars().all():
        kind = str(getattr(old, "kind", None) or JobKind.bake.value)
        if kind != JobKind.bake.value:
            continue
        # 先落终态再 cancel，避免 CancelledError 再把 project 从新任务的 generating 打回 ready
        old.status = JobStatus.cancelled.value
        _apply_job_error(old, "已被新任务取代")
        old.steps = _fail_running_step(old.steps, "已被新任务取代")
        old.finished_at = datetime.now()
        t = _running.pop(old.id, None)
        if t:
            t.cancel()

    from_step = resolve_bake_from_step(project, from_step)
    job = Job(
        project_id=project.id,
        kind=JobKind.bake.value,
        status=JobStatus.queued.value,
        step="queued" if from_step == 0 else f"resume:{STEP_DEFS[from_step][0]}",
        progress=0,
        steps=_default_steps(),
        units=[],
    )
    db.add(job)
    project.status = ProjectStatus.generating.value
    project.zip_ready = False
    project.delivery_mark = "none"
    if from_step <= 1:
        from app.services.delivery_review import empty_review_state

        project.delivery_review = empty_review_state()
        flag_modified(project, "delivery_review")
    await db.commit()
    await db.refresh(job)

    task = asyncio.create_task(run_job(job.id, from_step=from_step))
    _running[job.id] = task

    def _log_task_crash(t: asyncio.Task, jid: int = job.id) -> None:
        try:
            exc = t.exception()
        except asyncio.CancelledError:
            return
        if exc is not None:
            logger.exception("run_job 后台任务异常 · job #%s", jid, exc_info=exc)

    task.add_done_callback(_log_task_crash)
    return job


async def cancel_job(db: AsyncSession, job_id: int) -> bool:
    job = await db.get(Job, job_id)
    if not job:
        return False
    if job.status not in (JobStatus.queued.value, JobStatus.running.value):
        return True
    t = _running.pop(job_id, None)
    if t:
        t.cancel()
    job.status = JobStatus.cancelled.value
    _apply_job_error(job, "已取消")
    job.steps = _fail_running_step(job.steps, "已取消")
    job.finished_at = datetime.now()
    kind = str(getattr(job, "kind", None) or JobKind.bake.value)
    # 答辩 PPT 取消不得改 project.status
    if kind == JobKind.bake.value:
        project = await db.get(Project, job.project_id)
        if project and project.status == ProjectStatus.generating.value:
            project.status = ProjectStatus.ready.value
    await db.commit()
    return True


def register_running_task(job_id: int, task: asyncio.Task) -> None:
    """供旁路 runner（如答辩 PPT）登记内存 Task，便于 cancel。"""
    _running[job_id] = task


def pop_running_task(job_id: int) -> asyncio.Task | None:
    return _running.pop(job_id, None)
