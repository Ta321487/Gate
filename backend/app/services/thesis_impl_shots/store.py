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
) -> dict[str, Any]:
    """图位 + 磁盘对账。

    无 path → skipped（无页面），不挡齐；有 path 无文件 → missing。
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
    progress = load_progress(workspace)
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
        "error": str(man.get("last_error") or ""),
        "progress": progress,
    }
