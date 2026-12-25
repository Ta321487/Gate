"""交付复审：缩圈验收入口、单调性、合卷与运营交接（不进学生 ZIP）。"""

from __future__ import annotations

import hashlib
import io
import json
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.bake.gates import evaluate_domain_gates
from app.bake.gates.keys import GATE_MONOTONE_KEYS
from app.models import Project
from app.services.proposal import load_merged_proposal_text

_HASH_ROOTS = (
    "backend/src",
    "frontend/src",
    "sql",
    "README.md",
    "frontend/package.json",
    "backend/pom.xml",
)


def _utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def empty_review_state() -> dict[str, Any]:
    """公开：交付复审初始态（jobs 重置时共用）。"""
    return _empty_state()


def _empty_state() -> dict[str, Any]:
    return {
        "status": "idle",
        "round": 0,
        "frozen_checklist": [],
        "frozen_gates": {},
        "fix_notes": [],
        "rounds": [],
        "workspace_hash_at_pack": "",
        "last_qa": None,
        "last_verify": None,
        "pre_generate_ack_at": None,
        "first_pack_at": None,
        "first_pack_direct": None,
        "review_entered_at": None,
        "repack_count": 0,
    }


def get_review_state(project: Project) -> dict[str, Any]:
    raw = getattr(project, "delivery_review", None)
    if not isinstance(raw, dict) or not raw:
        return _empty_state()
    st = _empty_state()
    st.update(raw)
    return st


def save_review_state(project: Project, state: dict[str, Any]) -> None:
    project.delivery_review = state
    try:
        from sqlalchemy.orm.attributes import flag_modified

        flag_modified(project, "delivery_review")
    except Exception:  # noqa: BLE001
        pass


def review_status_of(project: Project) -> str:
    """列表履约细分：idle | active | closed。"""
    status = str(get_review_state(project).get("status") or "idle")
    return status if status in ("idle", "active", "closed") else "idle"


def workspace_delivery_hash(workspace: Path) -> str:
    """交付树内容指纹（不含 node_modules / target）。"""
    h = hashlib.sha256()
    if not workspace.is_dir():
        return ""
    files: list[Path] = []
    for rel in _HASH_ROOTS:
        p = workspace / rel
        if p.is_file():
            files.append(p)
        elif p.is_dir():
            for f in sorted(p.rglob("*")):
                if not f.is_file():
                    continue
                if set(f.parts) & {"node_modules", "target", ".git", "islands"}:
                    continue
                files.append(f)
    for path in sorted(files, key=lambda x: x.relative_to(workspace).as_posix()):
        rel = path.relative_to(workspace).as_posix()
        h.update(rel.encode("utf-8"))
        try:
            h.update(path.read_bytes())
        except OSError:
            h.update(b"<read_error>")
    return h.hexdigest()[:24]


def is_zip_stale(project: Project, workspace: Path | None = None) -> bool:
    st = get_review_state(project)
    packed = str(st.get("workspace_hash_at_pack") or "")
    if not packed:
        return False
    ws = workspace
    if ws is None:
        if not project.workspace_path:
            return False
        ws = Path(project.workspace_path)
    if not ws.is_dir():
        return False
    return workspace_delivery_hash(ws) != packed


# 「合卷后工程是否变更」要遍历工作区（单个项目约 1.4 万文件 / 近 70ms），
# 列表与 /stats / 详情 GET 每次现场重算会把进页卡死（P10）。
# 因此：后台对账线程负责重算并写缓存，只读投影信缓存（TTL 与列表 checklist
# 投影同量级）；下载 / 验圈 / delivery-review 写路径仍走 is_zip_stale 现场核验。
_ZIP_STALE_TTL_SEC = 20.0
_zip_stale_cache: dict[str, tuple[float, bool]] = {}


def reset_zip_stale_cache() -> None:
    """清空过期投影缓存（测试隔离；工作区整体重建后也可主动清）。"""
    _zip_stale_cache.clear()


def _zip_stale_cache_key(project: Project) -> str:
    pid = str(getattr(project, "id", "") or "")
    if pid:
        return pid
    return f"ws:{getattr(project, 'workspace_path', '') or ''}"


def prime_zip_stale(project: Project, stale: bool) -> None:
    """已知结论时直接写缓存（合卷后必然未过期，用刚算出的指纹口径）。"""
    _zip_stale_cache[_zip_stale_cache_key(project)] = (time.monotonic(), bool(stale))


def refresh_zip_stale(project: Project, workspace: Path | None = None) -> bool:
    """重算并写缓存；只应在后台线程等非请求路径调用（会遍历工作区）。"""
    stale = is_zip_stale(project, workspace)
    prime_zip_stale(project, stale)
    return stale


def is_zip_stale_cached(
    project: Project, workspace: Path | None = None, *, compute: bool = True
) -> bool:
    """TTL 缓存版 is_zip_stale。

    compute=False 供列表 / 统计等高频只读投影：只读缓存，未命中按「未过期」返回
    （与「尚未合卷」同口径；下载与详情仍会现场核验，不会放行过期包）。
    """
    key = _zip_stale_cache_key(project)
    hit = _zip_stale_cache.get(key)
    if hit is not None and (time.monotonic() - hit[0]) < _ZIP_STALE_TTL_SEC:
        return hit[1]
    if not compute:
        return False
    return refresh_zip_stale(project, workspace)


def checklist_done_names(checklist: list[Any]) -> list[str]:
    out: list[str] = []
    for item in checklist or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        if not name:
            continue
        if item.get("result") == "done":
            out.append(name)
    return out


def gates_ok_keys(gates: dict[str, Any]) -> dict[str, bool]:
    out: dict[str, bool] = {}
    for k in GATE_MONOTONE_KEYS:
        item = gates.get(k)
        if isinstance(item, dict):
            out[k] = bool(item.get("ok"))
    return out


def compare_monotonic(
    *,
    prev_checklist: list[Any],
    new_checklist: list[Any],
    prev_gates: dict[str, Any],
    new_gates: dict[str, Any],
    frozen_checklist: list[str] | None = None,
    frozen_gates: dict[str, bool] | None = None,
) -> tuple[bool, list[dict[str, str]]]:
    """检测安全区是否回退（done→pending、gate ok→fail）。"""
    regressions: list[dict[str, str]] = []
    prev_done = set(checklist_done_names(prev_checklist))
    prev_done.update(frozen_checklist or [])
    new_map = {
        str(x.get("name") or ""): x
        for x in (new_checklist or [])
        if isinstance(x, dict)
    }
    for name in sorted(prev_done):
        cur = new_map.get(name) or {}
        if cur.get("result") != "done":
            regressions.append(
                {
                    "kind": "checklist",
                    "key": name,
                    "message": f"清单实装项「{name}」由已通过回退为未通过",
                }
            )

    prev_ok = gates_ok_keys(prev_gates)
    prev_ok.update({k: v for k, v in (frozen_gates or {}).items() if v})
    new_ok = gates_ok_keys(new_gates)
    for key, was_ok in prev_ok.items():
        if was_ok and not new_ok.get(key):
            label = (prev_gates.get(key) or {}).get("label") or key
            regressions.append(
                {
                    "kind": "gate",
                    "key": key,
                    "message": f"质量检查项「{label}」由已通过回退为未通过",
                }
            )
    return (len(regressions) == 0, regressions)


def partition_zones(
    checklist: list[Any],
    fix_notes: list[Any],
    frozen_checklist: list[str],
) -> dict[str, Any]:
    """安全区 = 当前 result=done；毒区 = 当前未过。

    frozen 只用于单调性，不得把「曾经过、现在挂」的项继续画进安全区，
    否则界面全绿、验圈却报「仍有待收敛」。
    """
    _ = frozen_checklist  # 保留参数兼容旧调用
    safe: list[dict[str, Any]] = []
    poison: list[dict[str, Any]] = []
    for item in checklist or []:
        if not isinstance(item, dict):
            continue
        row = dict(item)
        if item.get("result") == "done":
            safe.append(row)
        elif item.get("result") != "out_of_mvp":
            poison.append(row)
    open_notes = [
        n for n in (fix_notes or [])
        if isinstance(n, dict) and str(n.get("status") or "open") == "open"
    ]
    return {"safe_zone": safe, "poison_zone": poison, "open_notes": open_notes}


def verify_fail_reasons(
    *,
    mono_ok: bool,
    zip_allowed: bool,
    poison_pending: list[Any],
    open_notes: list[Any],
    blocked_gates: list[dict[str, str]] | None = None,
) -> list[str]:
    """验圈未过的可读原因（给前端 toast / 面板）。"""
    reasons: list[str] = []
    if not mono_ok:
        reasons.append("已通过清单回退")
    if not zip_allowed:
        blocked = blocked_gates or []
        if blocked:
            labels = "、".join(str(b.get("label") or b.get("key") or "") for b in blocked[:3] if b)
            reasons.append(f"质量门禁未过（{labels}）" if labels else "质量门禁未过")
        else:
            reasons.append("质量门禁未过（打包未放行）")
    if poison_pending:
        names = [
            str(x.get("name") or "").strip()
            for x in poison_pending
            if isinstance(x, dict) and str(x.get("name") or "").strip()
        ]
        head = "、".join(names[:4])
        more = f" 等 {len(names)} 项" if len(names) > 4 else (f"（{head}）" if head else "")
        if len(names) <= 4 and head:
            reasons.append(f"待收敛清单：{head}")
        else:
            reasons.append(f"待收敛清单 {len(poison_pending)} 项{more}")
    if open_notes:
        reasons.append(f"未结案偏差 {len(open_notes)} 条")
    return reasons



def blocking_gates(gates: dict[str, Any] | None) -> list[dict[str, Any]]:
    """未过门禁（含交付质量摘要）——毒区只列 checklist，门禁失败须另露。

    zip_allowed 未放行且无分项失败时，补一条「交付打包」占位，与验圈返回口径一致。
    detail 原样带上，供「查看全文」弹层列全路径（禁止只靠被截过的 desc）。
    """
    g = gates if isinstance(gates, dict) else {}
    out: list[dict[str, Any]] = []
    for key, raw in g.items():
        if key in ("overall", "zip_allowed", "checklist") or not isinstance(raw, dict):
            continue
        if raw.get("ok"):
            continue
        label = str(raw.get("label") or key).strip() or key
        desc = str(raw.get("desc") or "").strip()
        # 禁止 [:160] 裁半截路径；desc/detail 全文由弹层滚动
        row: dict[str, Any] = {"key": str(key), "label": label, "desc": desc}
        detail = raw.get("detail")
        if isinstance(detail, dict) and detail:
            row["detail"] = detail
        out.append(row)
    if not out and not g.get("zip_allowed"):
        out.append(
            {
                "key": "zip_allowed",
                "label": "交付打包",
                "desc": "zip_allowed 未放行，请到「质量检查」页查看分项",
            }
        )
    return out


def last_round_pass(st: dict[str, Any] | None) -> bool:
    """最近一轮验圈是否通过（优先 rounds，其次 last_verify.round_pass）。"""
    raw = st if isinstance(st, dict) else {}
    rounds = raw.get("rounds") or []
    if rounds and isinstance(rounds[-1], dict):
        return bool(rounds[-1].get("round_pass"))
    last = raw.get("last_verify")
    if isinstance(last, dict) and isinstance(last.get("round_pass"), bool):
        return bool(last.get("round_pass"))
    return False


def review_allows_zip_promote(project: Project) -> bool:
    """复审进行中须验圈通过才可升 zip_ready；idle/closed 不拦截（保持旧 sync 口径）。"""
    st = get_review_state(project)
    if st.get("status") != "active":
        return True
    return last_round_pass(st)


def apply_qa_to_gates(
    gates: dict[str, Any],
    qa: dict[str, Any] | None,
    *,
    warn_blocks: bool | None = None,
) -> None:
    if not isinstance(qa, dict):
        return
    from app.core.config import get_settings

    if warn_blocks is None:
        warn_blocks = bool(get_settings().gf_qa_warn_blocks_pack)
    findings = [f for f in (qa.get("findings") or []) if isinstance(f, dict)]
    err_n = len([f for f in findings if f.get("level") == "error"])
    warn_n = len([f for f in findings if f.get("level") == "warn"])
    ok = bool(qa.get("ok")) and err_n == 0 and (not warn_blocks or warn_n == 0)
    summary = str(qa.get("summary") or "").strip()
    desc = summary[:240]
    if not ok:
        # FAIL 时优先露 findings，避免正面 summary 造成「自洽却 GATE FAIL」错觉
        parts: list[str] = []
        if err_n:
            parts.append(f"{err_n} 项 error")
        if warn_blocks and warn_n:
            parts.append(f"{warn_n} 项 warn")
        first = next((f for f in findings if f.get("level") == "error"), None)
        if first is None and warn_blocks:
            first = next((f for f in findings if f.get("level") == "warn"), None)
        tip = str((first or {}).get("msg") or "").strip()
        head = " · ".join(parts)
        if tip:
            desc = f"{head} · {tip}" if head else tip
        elif head:
            desc = f"{head} · {summary}" if summary else head
        desc = desc[:240]
    elif not desc:
        desc = "无 error 级问题" + ("" if not warn_n else f" · {warn_n} 项 warn（未挡包）")
    gates["p3q"] = {
        "ok": ok,
        "label": "交付质量摘要",
        "desc": desc,
        "detail": {
            "mode": qa.get("mode"),
            "error_count": err_n,
            "warn_count": warn_n,
            "warn_blocks": warn_blocks,
            "findings": findings[:12],
        },
    }
    if not ok:
        gates["zip_allowed"] = False
        gates["overall"] = False


def evaluate_workspace_gates(workspace: Path, spec: dict[str, Any]) -> dict[str, Any]:
    """与 evaluate_domain_gates 同口径（p3s 已在 gate 入口合并）。"""
    return evaluate_domain_gates(workspace, spec)


def open_fix_notes(st: dict[str, Any] | None) -> list[dict[str, Any]]:
    return [
        n
        for n in (st or {}).get("fix_notes") or []
        if isinstance(n, dict) and str(n.get("status") or "open") == "open"
    ]


def can_repack_after_verify(verify_result: dict[str, Any], review_state: dict[str, Any]) -> tuple[bool, str]:
    if not verify_result.get("monotonic_ok"):
        return False, "检测到已通过清单回退 · 请先修复后再重打包"
    if open_fix_notes(review_state):
        return False, "仍有未结案的复审偏差登记 · 请先处理或结案"
    if not verify_result.get("round_pass"):
        gates_src = verify_result.get("gates")
        if not isinstance(gates_src, dict):
            lv = (review_state or {}).get("last_verify")
            gates_src = lv.get("gates") if isinstance(lv, dict) else {}
        blocked = blocking_gates(gates_src if isinstance(gates_src, dict) else {})
        if blocked:
            labels = "、".join(b["label"] for b in blocked[:3])
            return False, (
                f"质量检查未通过（{labels}）· 当场可修则处理后验收并重打包；"
                "须重跑生成请先结束复审"
            )
        if int(verify_result.get("open_notes_count") or 0) or open_fix_notes(review_state):
            return False, "仍有未结案的复审偏差登记 · 请先处理或结案"
        pending = int((verify_result.get("round") or {}).get("pending_count") or 0)
        if pending:
            return False, "仍有待收敛清单项 · 请先验收通过"
        return False, "仍有待收敛项或未通过质量检查 · 请先验收通过"
    return True, ""


def record_first_pack(project: Project) -> None:
    st = get_review_state(project)
    if st.get("first_pack_at"):
        return
    st["first_pack_at"] = _utc_now()
    st["first_pack_direct"] = st.get("status") != "active" and not st.get("review_entered_at")
    save_review_state(project, st)


def record_repack(project: Project) -> None:
    st = get_review_state(project)
    st["repack_count"] = int(st.get("repack_count") or 0) + 1
    if st.get("first_pack_direct") is not False:
        st["first_pack_direct"] = False
    save_review_state(project, st)


def ack_pre_generate(project: Project) -> dict[str, Any]:
    st = get_review_state(project)
    st["pre_generate_ack_at"] = _utc_now()
    save_review_state(project, st)
    return st


def pre_generate_acked(project: Project) -> bool:
    st = get_review_state(project)
    return bool(st.get("pre_generate_ack_at"))


def has_proposal_material(project: Project) -> bool:
    return bool(project.source_path or getattr(project, "source_filename", None))


def require_pre_generate_ack(project: Project) -> str | None:
    """有开题材料时须先确认 proposal-diff。"""
    if not has_proposal_material(project):
        return None
    if pre_generate_acked(project):
        return None
    return "请先查看并确认「开题措辞核对」后再一键生成"


def start_review(project: Project) -> dict[str, Any]:
    st = get_review_state(project)
    if st.get("status") == "active":
        return st
    checklist = project.checklist if isinstance(project.checklist, list) else []
    gates = project.gates if isinstance(project.gates, dict) else {}
    st["status"] = "active"
    st["round"] = max(int(st.get("round") or 0), 1)
    st["frozen_checklist"] = checklist_done_names(checklist)
    st["frozen_gates"] = gates_ok_keys(gates)
    st["started_at"] = _utc_now()
    if not st.get("review_entered_at"):
        st["review_entered_at"] = st["started_at"]
    if st.get("first_pack_direct") is not False:
        st["first_pack_direct"] = False
    save_review_state(project, st)
    return st


def close_review(project: Project) -> dict[str, Any]:
    st = get_review_state(project)
    st["status"] = "closed"
    st["closed_at"] = _utc_now()
    save_review_state(project, st)
    return st


def add_fix_note(project: Project, text: str) -> dict[str, Any]:
    st = get_review_state(project)
    note = {
        "id": hashlib.sha1(f"{text}{_utc_now()}".encode()).hexdigest()[:10],
        "text": text.strip()[:500],
        "status": "open",
        "created_at": _utc_now(),
    }
    notes = list(st.get("fix_notes") or [])
    notes.append(note)
    st["fix_notes"] = notes[-40:]
    if st.get("status") == "idle":
        start_review(project)
        st = get_review_state(project)
        st["fix_notes"] = notes[-40:]
    save_review_state(project, st)
    return note


def resolve_fix_note(project: Project, note_id: str, *, done: bool = True) -> bool:
    st = get_review_state(project)
    changed = False
    for n in st.get("fix_notes") or []:
        if isinstance(n, dict) and n.get("id") == note_id:
            n["status"] = "done" if done else "open"
            n["resolved_at"] = _utc_now() if done else None
            changed = True
    if changed:
        save_review_state(project, st)
    return changed


def verify_round(
    project: Project,
    workspace: Path,
    *,
    prev_checklist: list[Any] | None = None,
    prev_gates: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """重跑门禁 + 单调性；更新 project gates/checklist。"""
    spec = dict(project.spec or {})
    st = get_review_state(project)
    # 写路径：唯一收口再评（evaluate 本身不改盘）
    try:
        from app.bake.pack_prune import close_student_pack_before_gates

        close_student_pack_before_gates(workspace, spec)
    except Exception:  # noqa: BLE001
        logger.exception("delivery verify heal failed project=%s", project.id)
    gates = evaluate_workspace_gates(workspace, spec)
    last_qa = st.get("last_qa")
    if isinstance(last_qa, dict) and last_qa:
        apply_qa_to_gates(gates, last_qa)
    checklist = gates.pop("checklist", []) or []

    if st.get("status") != "active":
        start_review(project)
        st = get_review_state(project)

    prev_cl = prev_checklist if prev_checklist is not None else (st.get("last_verify") or {}).get(
        "checklist"
    ) or project.checklist
    prev_g = prev_gates if prev_gates is not None else (st.get("last_verify") or {}).get("gates") or (
        project.gates or {}
    )

    mono_ok, regressions = compare_monotonic(
        prev_checklist=prev_cl or [],
        new_checklist=checklist,
        prev_gates=prev_g or {},
        new_gates=gates,
        frozen_checklist=list(st.get("frozen_checklist") or []),
        frozen_gates=dict(st.get("frozen_gates") or {}),
    )

    ws_hash = workspace_delivery_hash(workspace)
    poison_pending = [
        x for x in checklist
        if isinstance(x, dict) and x.get("result") not in ("done", "out_of_mvp")
    ]
    open_notes = open_fix_notes(st)
    blocked = blocking_gates(gates)
    round_pass = (
        mono_ok
        and gates.get("zip_allowed")
        and not poison_pending
        and not open_notes
    )
    fail_reasons = (
        []
        if round_pass
        else verify_fail_reasons(
            mono_ok=mono_ok,
            zip_allowed=bool(gates.get("zip_allowed")),
            poison_pending=poison_pending,
            open_notes=open_notes,
            blocked_gates=blocked,
        )
    )

    if mono_ok and gates.get("zip_allowed"):
        done_names = set(st.get("frozen_checklist") or [])
        done_names.update(checklist_done_names(checklist))
        st["frozen_checklist"] = sorted(done_names)
        ok_g = dict(st.get("frozen_gates") or {})
        ok_g.update({k: v for k, v in gates_ok_keys(gates).items() if v})
        st["frozen_gates"] = ok_g

    st["round"] = int(st.get("round") or 0) + 1
    round_rec = {
        "round": st["round"],
        "at": _utc_now(),
        "monotonic_ok": mono_ok,
        "regressions": regressions,
        "gates_ok": bool(gates.get("overall")),
        "zip_allowed": bool(gates.get("zip_allowed")),
        "pending_count": len(poison_pending),
        "open_notes_count": len(open_notes),
        "workspace_hash": ws_hash,
        "round_pass": round_pass,
        "fail_reasons": fail_reasons,
    }
    rounds = list(st.get("rounds") or [])
    rounds.append(round_rec)
    st["rounds"] = rounds[-30:]
    st["last_verify"] = {
        "at": round_rec["at"],
        "round": st["round"],
        "checklist": checklist,
        "gates": {k: v for k, v in gates.items() if k != "checklist"},
        "monotonic_ok": mono_ok,
        "regressions": regressions,
        "workspace_hash": ws_hash,
        "round_pass": round_pass,
        "gates_ok": bool(gates.get("overall")),
        "zip_allowed": bool(gates.get("zip_allowed")),
        "pending_count": len(poison_pending),
        "open_notes_count": len(open_notes),
        "fail_reasons": fail_reasons,
    }
    save_review_state(project, st)

    project.gates = {k: v for k, v in gates.items() if k != "checklist"}
    project.checklist = checklist

    zones = partition_zones(checklist, st.get("fix_notes") or [], st.get("frozen_checklist") or [])

    return {
        "round": round_rec,
        "gates": project.gates,
        "checklist": checklist,
        "monotonic_ok": mono_ok,
        "regressions": regressions,
        "round_pass": round_pass,
        "open_notes_count": len(open_notes),
        "zones": zones,
        "blocking_gates": blocked,
        "fail_reasons": fail_reasons,
        "pending_names": [
            str(x.get("name") or "")
            for x in poison_pending
            if isinstance(x, dict) and x.get("name")
        ],
        "zip_stale": is_zip_stale(project, workspace),
        "review": st,
    }


def finalize_pack_files(workspace: Path, zip_path: Path) -> str:
    """打 ZIP 并算指纹。不碰 ORM，可放进子进程。"""
    from app.services.jobs import pack_zip

    pack_zip(workspace, zip_path)
    return workspace_delivery_hash(workspace)


def apply_finalized_pack(
    project: Project,
    workspace: Path,
    zip_path: Path,
    ws_hash: str,
    *,
    is_repack: bool = False,
) -> dict[str, Any]:
    """ZIP 已落盘后，把指纹写回复审状态。"""
    _ = workspace
    if is_repack:
        record_repack(project)
    else:
        record_first_pack(project)
    st = get_review_state(project)
    st["workspace_hash_at_pack"] = ws_hash
    st["last_pack_at"] = _utc_now()
    save_review_state(project, st)
    # 刚打完包，指纹就是当前工程：过期投影立即置为 False，
    # 免得列表投影在 TTL 内沿用旧结论挡住 zip_ready 升位。
    prime_zip_stale(project, False)
    # 有答辩 PPT 时：业务指纹变则标脏（保留 deck）
    try:
        from app.services.defense_ppt.fingerprint import mark_biz_dirty_if_changed

        mark_biz_dirty_if_changed(project)
    except Exception:  # noqa: BLE001
        pass
    return {"workspace_hash": ws_hash, "zip_path": str(zip_path)}


def finalize_pack(
    project: Project,
    workspace: Path,
    zip_path: Path,
    *,
    is_repack: bool = False,
) -> dict[str, Any]:
    """打 ZIP 并记 workspace 指纹；首包与合卷共用。"""
    ws_hash = finalize_pack_files(workspace, zip_path)
    return apply_finalized_pack(
        project, workspace, zip_path, ws_hash, is_repack=is_repack
    )


def repack_project(project: Project, workspace: Path, zip_path: Path) -> dict[str, Any]:
    """合卷：复审场景下的重打包。"""
    return finalize_pack(project, workspace, zip_path, is_repack=True)


def forbid_full_rebake(project: Project, from_step: int) -> int | None:
    """复审进行中禁止 bake/填岛重跑；仅允许 gate/pack 步（4+）。返回 None = 应拒绝启动。"""
    st = get_review_state(project)
    if st.get("status") != "active":
        return from_step
    if from_step <= 3:
        return None
    return from_step


def build_review_payload(
    project: Project,
    workspace: Path | None = None,
    *,
    live_hash: bool = True,
) -> dict[str, Any]:
    """组装交付复审投影。

    live_hash=True（下载/验圈/复审页）：现场读树算 workspace_delivery_hash。
    live_hash=False（详情 GET，P10）：只读 zip_stale 缓存，禁止每次扫盘。
    """
    st = get_review_state(project)
    checklist = project.checklist if isinstance(project.checklist, list) else []
    zones = partition_zones(checklist, st.get("fix_notes") or [], st.get("frozen_checklist") or [])
    ws = workspace
    stale = False
    cur_hash = ""
    if ws and ws.is_dir():
        if live_hash:
            cur_hash = workspace_delivery_hash(ws)
            packed = str(st.get("workspace_hash_at_pack") or "")
            stale = bool(packed) and cur_hash != packed
            prime_zip_stale(project, stale)
        else:
            stale = is_zip_stale_cached(project, compute=False)
            cur_hash = str(st.get("workspace_hash_at_pack") or "")
    return {
        "review": st,
        "zones": zones,
        "blocking_gates": blocking_gates(project.gates or {}),
        "workspace_hash": cur_hash,
        "zip_stale": stale,
        "checklist": checklist,
        "gates": project.gates or {},
        "metrics": {
            "first_pack_at": st.get("first_pack_at"),
            "first_pack_direct": st.get("first_pack_direct"),
            "review_entered_at": st.get("review_entered_at"),
            "repack_count": int(st.get("repack_count") or 0),
            "pre_generate_ack_at": st.get("pre_generate_ack_at"),
        },
    }


def build_operator_handoff_zip(project: Project, workspace: Path | None) -> bytes:
    """运营交接包：材料 + 对照 + 复审记录（不进学生交付 ZIP）。"""
    spec = dict(project.spec or {})
    proposal = ""
    if project.source_path:
        try:
            proposal = load_merged_proposal_text(project.source_path)
        except Exception:  # noqa: BLE001
            proposal = ""
    payload = {
        "project_id": project.id,
        "title": project.title,
        "exported_at": _utc_now(),
        "checklist": project.checklist,
        "gates": project.gates,
        "delivery_review": get_review_state(project),
        "spec": spec,
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("handoff/checklist.json", json.dumps(project.checklist, ensure_ascii=False, indent=2))
        zf.writestr("handoff/gates.json", json.dumps(project.gates, ensure_ascii=False, indent=2))
        zf.writestr("handoff/spec.json", json.dumps(spec, ensure_ascii=False, indent=2))
        zf.writestr(
            "handoff/delivery_review.json",
            json.dumps(get_review_state(project), ensure_ascii=False, indent=2),
        )
        if proposal:
            zf.writestr("handoff/merged_proposal.txt", proposal)
        zf.writestr("handoff/manifest.json", json.dumps(payload, ensure_ascii=False, indent=2))
        qa_path = workspace / "islands" / "qa_report.json" if workspace else None
        if qa_path and qa_path.is_file():
            zf.write(qa_path, "handoff/qa_report.json")
    return buf.getvalue()
