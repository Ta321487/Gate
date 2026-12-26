"""活动图泳道词：页面交给控制器时，留在用户泳道还是进系统泳道。

真源：``factory_activity_lane_word``；种子 ``asset_seeds/activity_lane_words.json``。
只追加缺键，已有行不回写。
"""

from __future__ import annotations

import threading
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

_lock = threading.RLock()
_rows_cache: list[dict[str, Any]] | None = None

_LANES = frozenset({"user", "system"})
_MATCHES = frozenset({"contains", "confirm", "prefix"})


def _norm(s: Any) -> str:
    return str(s or "").strip()


def _seed_payload() -> list[dict[str, str]]:
    from app.services.asset_seeds import load_seed_json

    out: list[dict[str, str]] = []
    for item in load_seed_json("activity_lane_words"):
        lane = _norm(item.get("lane"))
        match = _norm(item.get("match"))
        word = _norm(item.get("word"))
        if lane not in _LANES or match not in _MATCHES or not word:
            continue
        out.append({
            "lane": lane,
            "match": match,
            "word": word,
            "source": _norm(item.get("source")) or "migrated",
        })
    return out


def row_to_dict(row: Any) -> dict[str, Any]:
    return {
        "id": int(row.id),
        "lane": _norm(row.lane),
        "match": _norm(row.match),
        "word": _norm(row.word),
        "source": _norm(row.source) or "manual",
    }


def bootstrap_from_seed() -> None:
    with _lock:
        global _rows_cache
        _rows_cache = [dict(x) for x in _seed_payload()]


def _rows_or_seed() -> list[dict[str, Any]]:
    with _lock:
        if _rows_cache is not None:
            return list(_rows_cache)
    return [dict(x) for x in _seed_payload()]


def grouped() -> dict[str, tuple[str, ...]]:
    """活动图同步读取。库已加载走库，否则走种子。"""
    user: list[str] = []
    confirm: list[str] = []
    system: list[str] = []
    for item in _rows_or_seed():
        word = _norm(item.get("word"))
        if not word:
            continue
        lane = _norm(item.get("lane"))
        match = _norm(item.get("match"))
        if lane == "system" and match == "prefix":
            system.append(word)
        elif lane == "user" and match == "confirm":
            confirm.append(word)
        elif lane == "user" and match == "contains":
            user.append(word)
    return {"user": tuple(user), "confirm": tuple(confirm), "system": tuple(system)}


async def load_all_rows(db: AsyncSession) -> list[dict[str, Any]]:
    global _rows_cache
    from app.models import FactoryActivityLaneWord

    result = await db.execute(
        select(FactoryActivityLaneWord).order_by(
            FactoryActivityLaneWord.lane,
            FactoryActivityLaneWord.match,
            FactoryActivityLaneWord.id,
        )
    )
    rows = [row_to_dict(r) for r in result.scalars().all()]
    with _lock:
        _rows_cache = rows
    return list(rows)


async def migrate_seed_if_empty(db: AsyncSession) -> dict[str, int]:
    from app.models import FactoryActivityLaneWord

    key_rows = await db.execute(
        select(
            FactoryActivityLaneWord.lane,
            FactoryActivityLaneWord.match,
            FactoryActivityLaneWord.word,
        )
    )
    have = {(_norm(a), _norm(b), _norm(c)) for a, b, c in key_rows.all()}
    inserted = 0
    for item in _seed_payload():
        key = (item["lane"], item["match"], item["word"])
        if key in have:
            continue
        db.add(FactoryActivityLaneWord(**item))
        inserted += 1
        have.add(key)
    if inserted:
        await db.commit()
    rows = await load_all_rows(db)
    return {"inserted": inserted, "total": len(rows)}


async def upsert_entry(
    db: AsyncSession,
    *,
    lane: str,
    match: str,
    word: str,
    source: str = "manual",
) -> dict[str, Any]:
    from app.models import FactoryActivityLaneWord

    lane_n = _norm(lane)
    match_n = _norm(match)
    word_n = _norm(word)
    if lane_n not in _LANES or match_n not in _MATCHES or not word_n:
        raise ValueError("泳道、匹配方式或词不合法")
    result = await db.execute(
        select(FactoryActivityLaneWord).where(
            FactoryActivityLaneWord.lane == lane_n,
            FactoryActivityLaneWord.match == match_n,
            FactoryActivityLaneWord.word == word_n,
        )
    )
    row = result.scalar_one_or_none()
    if row is None:
        row = FactoryActivityLaneWord(
            lane=lane_n,
            match=match_n,
            word=word_n,
            source=_norm(source) or "manual",
        )
        db.add(row)
    await db.commit()
    await db.refresh(row)
    await load_all_rows(db)
    return row_to_dict(row)


async def delete_entry(db: AsyncSession, entry_id: int) -> bool:
    from app.models import FactoryActivityLaneWord

    row = await db.get(FactoryActivityLaneWord, entry_id)
    if row is None:
        return False
    await db.delete(row)
    await db.commit()
    await load_all_rows(db)
    return True
