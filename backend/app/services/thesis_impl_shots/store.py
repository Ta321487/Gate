"""系统实现截图落盘：workspace/thesis/impl-shots/。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def impl_shots_dir(workspace: Path) -> Path:
    d = Path(workspace) / "thesis" / "impl-shots"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _manifest_path(workspace: Path) -> Path:
    return impl_shots_dir(workspace) / "manifest.json"


def progress_path(workspace: Path) -> Path:
    return impl_shots_dir(workspace) / "progress.json"


def load_manifest(workspace: Path) -> dict[str, Any]:
    path = _manifest_path(workspace)
    if not path.is_file():
        return {"version": 1, "shots": {}}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {"version": 1, "shots": {}}
    if not isinstance(raw, dict):
        return {"version": 1, "shots": {}}
    shots = raw.get("shots")
    if not isinstance(shots, dict):
        raw["shots"] = {}
    raw.setdefault("version", 1)
    return raw


def save_manifest(workspace: Path, manifest: dict[str, Any]) -> None:
    path = _manifest_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def write_progress(workspace: Path, payload: dict[str, Any]) -> None:
    path = progress_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def load_progress(workspace: Path) -> dict[str, Any] | None:
    path = progress_path(workspace)
    if not path.is_file():
        return None
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return None
    return raw if isinstance(raw, dict) else None


def shot_file_name(figure_no: int) -> str:
    return f"fig-5-{int(figure_no)}.png"


def operator_capture_error(raw: str) -> str:
    """Playwright/Node 原文 → 产品提示（克制、可行动；不堆维护腔/英文堆栈）。"""
    text = str(raw or "").strip()
    if not text:
        return ""
    low = text.lower()
    if "eperm" in low or "mkdtemp" in low or "playwright-artifacts" in low:
        return "截图环境临时目录不可写，请重启工厂后端后重试采图"
    if (
        "executable doesn't exist" in low
        or "please run the following command to download new browsers" in low
        or ("playwright" in low and "install" in low and ("browser" in low or "chromium" in low))
    ):
        return "截图浏览器组件未就绪，请在工厂 frontend 安装 Playwright Chromium 后重试"
    if "browsertype.launch" in low:
        return "截图浏览器启动失败，请确认预览就绪并重启工厂后端后重试"
    if "落在登录页" in text:
        return "截到登录页而非业务页：会话未生效或账号无效，请确认预览由工厂「运行」启动后重采"
    if "net::" in low or "err_connection" in low or "econnrefused" in low:
        return "预览地址不可达，请确认工厂「运行」前后端均已就绪"
    if "timeout" in low or "超时" in text:
        return "页面打开超时，请确认预览就绪后重试"
    if "target closed" in low or "browser has been closed" in low:
        return "截图浏览器已关闭，请重试采图"
    if text.startswith("Playwright 采图失败"):
        return operator_capture_error(text.split("\n", 1)[-1]) or "截图失败，请确认预览就绪后重试"
    # 已是中文产品句：保留
    if any("\u4e00" <= ch <= "\u9fff" for ch in text[:80]):
        return text[:240]
    return "截图失败，请确认预览就绪后重试"


def format_shot_failures(fail_rows: list[dict[str, Any]]) -> str:
    """多张失败时按原因归并，避免 5.1/5.2… 重复同一句。"""
    groups: dict[str, list[str]] = {}
    for row in fail_rows:
        if not isinstance(row, dict):
            continue
        fid = str(row.get("id") or "").strip()
        msg = operator_capture_error(str(row.get("detail") or row.get("error") or "截图失败"))
        if not msg:
            msg = "截图失败，请确认预览就绪后重试"
        groups.setdefault(msg, []).append(fid)
    if not groups:
        return ""
    parts: list[str] = []
    for msg, ids in list(groups.items())[:4]:
        ids = [i for i in ids if i]
        if not ids:
            parts.append(msg)
            continue
        shown = "、".join(ids[:8])
        if len(ids) > 8:
            shown += f" 等{len(ids)}张"
        parts.append(f"{msg}（{shown}）")
    return "；".join(parts)


def shot_already_ok(workspace: Path, figure_no: int, stored: dict[str, Any] | None = None) -> bool:
    """磁盘上已有非空 PNG 则视为已采（只采缺图用）。"""
    root = impl_shots_dir(workspace)
    name = shot_file_name(figure_no)
    disk = root / name
    if stored and isinstance(stored, dict):
        rel = str(stored.get("file") or "").strip()
        if rel:
            alt = root / Path(rel).name
            if alt.is_file() and alt.stat().st_size > 0:
                return True
    return disk.is_file() and disk.stat().st_size > 0


def merge_status(
    figures: list[dict[str, Any]],
    workspace: Path,
    *,
    preview_ok: bool = False,
    include_capture_feedback: bool = False,
) -> dict[str, Any]:
    """图位 + 磁盘对账。

    无 path → skipped（无页面），不挡齐；有 path 无文件 → missing。

    include_capture_feedback：仅本次采图响应为 True。
    齐度/刚打开弹层必须 False——不回显上次失败红字与进度残骸，进入态是等操作。
    """
    man = load_manifest(workspace)
    stored = man.get("shots") if isinstance(man.get("shots"), dict) else {}
    root = impl_shots_dir(workspace)
    rows: list[dict[str, Any]] = []
    missing = 0
    ok_n = 0
    skipped = 0
    for fig in figures:
        if not isinstance(fig, dict):
            continue
        no = int(fig.get("figure_no") or 0)
        fid = str(fig.get("figure_id") or f"5.{no}")
        path = str(fig.get("path") or "").strip()
        name = shot_file_name(no) if no else ""
        disk = root / name if name else None
        entry = stored.get(fid) if isinstance(stored.get(fid), dict) else {}
        rel = str(entry.get("file") or name or "").strip()
        if rel and (root / Path(rel).name).is_file():
            disk = root / Path(rel).name
        status = "missing"
        hint = ""
        if not path:
            # 与 unreachable 同义；UI/齐度按「无页面·跳过」
            status = "skipped"
            hint = "无对应页面 · 不挡齐（改菜单对上 path，或正文已注明不配插图）"
            skipped += 1
        elif disk is not None and disk.is_file() and disk.stat().st_size > 0:
            status = "ok"
            ok_n += 1
        else:
            status = "missing"
            hint = "尚未采到截图" if preview_ok else "请先启动预览，再点采图"
            missing += 1
        rows.append(
            {
                **fig,
                "status": status,
                "hint": hint,
                "file": disk.name if disk and disk.is_file() else (name or ""),
                "available": status == "ok",
            }
        )
    total = len(rows)
    need = [r for r in rows if r.get("status") not in ("skipped", "unreachable")]
    need_n = len(need)
    ok_need = sum(1 for r in need if r.get("status") == "ok")
    gate_ok = need_n > 0 and ok_need == need_n and missing == 0
    # 全部无页面时：不算「图已齐」（没有可交插图），但也不算缺图红
    if need_n == 0 and skipped > 0:
        gate_ok = False
    progress: dict[str, Any] | None = None
    err = ""
    if include_capture_feedback:
        progress = load_progress(workspace)
        if isinstance(progress, dict) and progress.get("detail"):
            progress = {
                **progress,
                "detail": operator_capture_error(str(progress.get("detail") or ""))
                or str(progress.get("detail") or ""),
            }
        err = operator_capture_error(str(man.get("last_error") or ""))
    return {
        "ok": gate_ok,
        "preview_ok": preview_ok,
        "total": total,
        "need_count": need_n,
        "ok_count": ok_n,
        "missing_count": missing,
        "skipped_count": skipped,
        "unreachable_count": skipped,  # 兼容旧前端字段
        "figures": rows,
        "captured_at": man.get("captured_at") or "",
        "error": err,
        "progress": progress,
    }
