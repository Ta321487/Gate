"""工厂 E-R 菱形联系动词维护 API。"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(tags=["E-R联系动词"])
from app.core.database import get_db
from app.services import er_rel_verbs as erv


class ErRelVerbUpsert(BaseModel):
    verb_zh: str = Field(..., max_length=erv.VERB_MAX)
    via: str = ""
    right: str = ""
    left: str = ""
    via_suffix: str = ""
    right_suffix: str = ""
    via_stem: str = ""
    via_contains: str = ""
    right_contains: str = ""
    priority: int = 0
    source: str = "manual"


@router.get("/system/er-rel-verbs/meta", summary="E-R联系动词·选项")
async def er_rel_verbs_meta(db: AsyncSession = Depends(get_db)):
    rows = await erv.load_all_rows(db)
    return {
        "ok": True,
        "total": len(rows),
        "verb_max": erv.VERB_MAX,
        "specific_score": erv.SPECIFIC_SCORE,
    }


@router.get("/system/er-rel-verbs", summary="E-R联系动词列表")
async def list_er_rel_verbs(
    q: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    rows = await erv.load_all_rows(db)
    if q:
        qq = q.strip().lower()
        rows = [
            r
            for r in rows
            if qq in (r.get("verb_zh") or "").lower()
            or qq in (r.get("via") or "").lower()
            or qq in (r.get("right") or "").lower()
            or qq in (r.get("rule_key") or "").lower()
        ]
    return {"ok": True, "total": len(rows), "items": rows}


@router.post("/system/er-rel-verbs/migrate", summary="迁入/补齐 E-R 联系动词种子")
async def migrate_er_rel_verbs(db: AsyncSession = Depends(get_db)):
    stats = await erv.migrate_seed_if_empty(db)
    return {"ok": True, **stats}


@router.get("/system/er-rel-verbs/gaps", summary="缺少的 E-R 联系动词")
async def er_rel_verbs_gaps(db: AsyncSession = Depends(get_db)):
    rows = await erv.load_all_rows(db)
    return {"ok": True, **erv.gap_report(rows=rows)}


@router.put("/system/er-rel-verbs", summary="新增或更新联系动词")
async def upsert_er_rel_verb(body: ErRelVerbUpsert, db: AsyncSession = Depends(get_db)):
    try:
        row = await erv.upsert_entry(
            db,
            verb_zh=body.verb_zh,
            via=body.via,
            right=body.right,
            left=body.left,
            via_suffix=body.via_suffix,
            right_suffix=body.right_suffix,
            via_stem=body.via_stem,
            via_contains=body.via_contains,
            right_contains=body.right_contains,
            priority=body.priority,
            source=body.source,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    return {"ok": True, "item": row}


@router.delete("/system/er-rel-verbs/{entry_id}", summary="删除联系动词")
async def delete_er_rel_verb(entry_id: int, db: AsyncSession = Depends(get_db)):
    ok = await erv.delete_entry(db, entry_id)
    if not ok:
        raise HTTPException(status_code=404, detail="未找到")
    return {"ok": True}
