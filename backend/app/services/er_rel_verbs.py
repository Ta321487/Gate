"""工厂 E-R 菱形联系动词：via/子表 → 短中文。

真源：factory_er_rel_verb；种子 asset_seeds/er_rel_verbs.json。
消费面：er_labels._rel_zh_from_via；与 #8 表关系叙事句（旁注）分家。
"""

from __future__ import annotations

import threading
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

SOURCES = frozenset({"migrated", "scan", "manual"})
BAKE_SOURCES = frozenset({"migrated", "scan", "manual"})
VERB_MAX = 16
# 带 right/left/后缀等约束的规则 ≥ 此分，可压过 domain verbs.apply 的「提交+实体」
SPECIFIC_SCORE = 50

_lock = threading.RLock()
_rows_cache: list[dict[str, Any]] | None = None


def _norm(s: Any) -> str:
    return str(s or "").strip()


def rule_key(
    *,
    via: str = "",
    right: str = "",
    left: str = "",
    via_suffix: str = "",
    right_suffix: str = "",
    via_stem: str = "",
    via_contains: str = "",
    right_contains: str = "",
) -> str:
    return "|".join(
        [
            f"v={_norm(via)}",
            f"r={_norm(right)}",
            f"l={_norm(left)}",
            f"vs={_norm(via_suffix)}",
            f"rs={_norm(right_suffix)}",
            f"st={_norm(via_stem)}",
            f"vc={_norm(via_contains)}",
            f"rc={_norm(right_contains)}",
        ]
    )


def _fields_from_item(item: dict[str, Any]) -> dict[str, str]:
    return {
        "via": _norm(item.get("via")),
        "right": _norm(item.get("right")),
        "left": _norm(item.get("left")),
        "via_suffix": _norm(item.get("via_suffix")),
        "right_suffix": _norm(item.get("right_suffix")),
        "via_stem": _norm(item.get("via_stem")),
        "via_contains": _norm(item.get("via_contains")),
        "right_contains": _norm(item.get("right_contains")),
    }


def row_to_dict(row: Any) -> dict[str, Any]:
    fields = {
        "via": _norm(row.via),
        "right": _norm(row.right),
        "left": _norm(row.left),
        "via_suffix": _norm(row.via_suffix),
        "right_suffix": _norm(row.right_suffix),
        "via_stem": _norm(row.via_stem),
        "via_contains": _norm(row.via_contains),
        "right_contains": _norm(row.right_contains),
    }
    return {
        "id": int(row.id),
        **fields,
        "rule_key": _norm(row.rule_key) or rule_key(**fields),
        "verb_zh": _norm(row.verb_zh),
        "priority": int(row.priority or 0),
        "source": str(row.source or "manual"),
        "updated_at": row.updated_at.isoformat() if getattr(row, "updated_at", None) else None,
    }


def invalidate_cache() -> None:
    global _rows_cache
    with _lock:
        _rows_cache = None


def _seed_payload() -> list[dict[str, Any]]:
    from app.services.asset_seeds import load_seed_json

    out: list[dict[str, Any]] = []
    for raw in load_seed_json("er_rel_verbs"):
        if not isinstance(raw, dict):
            continue
        fields = _fields_from_item(raw)
        verb = _norm(raw.get("verb_zh"))
        if not verb:
            continue
        item = {
            **fields,
            "rule_key": rule_key(**fields),
            "verb_zh": verb,
            "priority": int(raw.get("priority") or 0),
            "source": _norm(raw.get("source")) or "migrated",
        }
        out.append(item)
    return out


def bootstrap_from_seed() -> None:
    rows = _seed_payload()
    with _lock:
        global _rows_cache
        _rows_cache = rows


async def load_all_rows(db: AsyncSession) -> list[dict[str, Any]]:
    global _rows_cache
    from app.models import FactoryErRelVerb

    result = await db.execute(
        select(FactoryErRelVerb).order_by(
            FactoryErRelVerb.priority.desc(), FactoryErRelVerb.id
        )
    )
    rows = [row_to_dict(r) for r in result.scalars().all()]
    with _lock:
        _rows_cache = rows
    return list(rows)


async def migrate_seed_if_empty(db: AsyncSession) -> dict[str, int]:
    from app.models import FactoryErRelVerb

    key_rows = await db.execute(select(FactoryErRelVerb.rule_key))
    have = {_norm(k) for (k,) in key_rows.all() if _norm(k)}
    inserted = 0
    for item in _seed_payload():
        key = _norm(item.get("rule_key"))
        if not key or key in have:
            continue
        db.add(
            FactoryErRelVerb(
                rule_key=key,
                via=item["via"],
                right=item["right"],
                left=item["left"],
                via_suffix=item["via_suffix"],
                right_suffix=item["right_suffix"],
                via_stem=item["via_stem"],
                via_contains=item["via_contains"],
                right_contains=item["right_contains"],
                verb_zh=item["verb_zh"],
                priority=int(item.get("priority") or 0),
                source=_norm(item.get("source")) or "migrated",
            )
        )
        inserted += 1
        have.add(key)
    if inserted:
        await db.commit()
    invalidate_cache()
    rows = await load_all_rows(db)
    return {"inserted": inserted, "total": len(rows)}


def _rows_or_seed(rows: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    data = rows
    if data is None:
        with _lock:
            data = list(_rows_cache) if _rows_cache is not None else None
    if not data:
        return _seed_payload()
    return list(data)


def _rule_matches(rule: dict[str, Any], via: str, right: str, left: str) -> bool:
    rv, rr, rl = _norm(rule.get("via")), _norm(rule.get("right")), _norm(rule.get("left"))
    vs = _norm(rule.get("via_suffix"))
    rs = _norm(rule.get("right_suffix"))
    stem = _norm(rule.get("via_stem"))
    vc = _norm(rule.get("via_contains"))
    rc = _norm(rule.get("right_contains"))
    if rv and rv != via:
        return False
    if rr and rr != right:
        return False
    if rl and rl != left:
        return False
    if vs and not via.endswith(vs):
        return False
    if rs and not right.endswith(rs):
        return False
    if stem:
        if not via.endswith("_username") or len(via) <= 9:
            return False
        if via[: -len("_username")] != stem:
            return False
    if vc and vc not in via:
        return False
    if rc and rc not in right:
        return False
    # 至少有一条匹配条件，禁止空规则吞一切
    if not any((rv, rr, rl, vs, rs, stem, vc, rc)):
        return False
    return True


def _score_rule(rule: dict[str, Any]) -> int:
    score = int(rule.get("priority") or 0)
    if _norm(rule.get("via")):
        score += 20
    if _norm(rule.get("right")):
        score += 40
    if _norm(rule.get("left")):
        score += 20
    if _norm(rule.get("via_suffix")):
        score += 15
    if _norm(rule.get("right_suffix")):
        score += 15
    if _norm(rule.get("via_stem")):
        score += 25
    if _norm(rule.get("via_contains")):
        score += 10
    if _norm(rule.get("right_contains")):
        score += 10
    return score


def resolve_er_rel_verb(
    via: str,
    right: str = "",
    left: str = "",
    *,
    rows: list[dict[str, Any]] | None = None,
) -> tuple[str, int]:
    """返回 (动词, 匹配分)；无命中 → ("", 0)。"""
    via, right, left = _norm(via), _norm(right), _norm(left)
    best_zh = ""
    best_score = -1
    for rule in _rows_or_seed(rows):
        if _norm(rule.get("source")) not in BAKE_SOURCES:
            continue
        if not _rule_matches(rule, via, right, left):
            continue
        sc = _score_rule(rule)
        zh = _norm(rule.get("verb_zh"))
        if not zh:
            continue
        if sc > best_score:
            best_score = sc
            best_zh = zh
    if best_score < 0:
        return "", 0
    return best_zh, best_score


def gap_report(*, rows: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    data = _rows_or_seed(rows)
    have = {
        _norm(r.get("rule_key"))
        for r in data
        if _norm(r.get("source")) in BAKE_SOURCES and _norm(r.get("rule_key"))
    }
    gaps = []
    for item in _seed_payload():
        key = _norm(item.get("rule_key"))
        if key and key not in have:
            gaps.append(
                {
                    "rule_key": key,
                    "verb_zh": item.get("verb_zh"),
                    "reason": "种子缺行",
                }
            )
    return {"gap_count": len(gaps), "gaps": gaps}


def weak_edge_gaps(
    model: dict[str, Any] | None,
    *,
    rows: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """可见边上仅命中弱默认（关联/归属或分低）→ 待补具体动词。

    只扫 model.relations（调用方须已裁到可见实体）；不写名给看不见的边。
    """
    gaps: list[dict[str, Any]] = []
    weak_verbs = frozenset({"关联", "归属", ""})
    for r in (model or {}).get("relations") or []:
        if not isinstance(r, dict):
            continue
        via = _norm(r.get("via"))
        right = _norm(r.get("right"))
        left = _norm(r.get("left"))
        if not left or not right:
            continue
        zh, score = resolve_er_rel_verb(via, right, left, rows=rows)
        strong = bool(zh) and zh not in weak_verbs and score >= SPECIFIC_SCORE
        if strong:
            continue
        gaps.append(
            {
                "left": left,
                "right": right,
                "via": via,
                "verb_zh": zh or "关联",
                "score": score,
                "reason": "可见边仅弱默认，建议登记具体联系动词",
            }
        )
    return {"gap_count": len(gaps), "gaps": gaps}


async def upsert_entry(
    db: AsyncSession,
    *,
    verb_zh: str,
    via: str = "",
    right: str = "",
    left: str = "",
    via_suffix: str = "",
    right_suffix: str = "",
    via_stem: str = "",
    via_contains: str = "",
    right_contains: str = "",
    priority: int = 0,
    source: str = "manual",
) -> dict[str, Any]:
    from app.models import FactoryErRelVerb

    fields = {
        "via": _norm(via),
        "right": _norm(right),
        "left": _norm(left),
        "via_suffix": _norm(via_suffix),
        "right_suffix": _norm(right_suffix),
        "via_stem": _norm(via_stem),
        "via_contains": _norm(via_contains),
        "right_contains": _norm(right_contains),
    }
    verb_zh = _norm(verb_zh)
    source = _norm(source) or "manual"
    if not verb_zh:
        raise ValueError("verb_zh 必填")
    if len(verb_zh) > VERB_MAX:
        raise ValueError(f"verb_zh 最长 {VERB_MAX} 字")
    if not any(fields.values()):
        raise ValueError("至少填一项匹配条件（via / right / 后缀等）")
    if source not in SOURCES:
        source = "manual"
    key = rule_key(**fields)
    result = await db.execute(
        select(FactoryErRelVerb).where(FactoryErRelVerb.rule_key == key)
    )
    row = result.scalar_one_or_none()
    if row:
        row.verb_zh = verb_zh
        row.priority = int(priority or 0)
        row.source = source
        row.updated_at = datetime.utcnow()
    else:
        row = FactoryErRelVerb(
            rule_key=key,
            **fields,
            verb_zh=verb_zh,
            priority=int(priority or 0),
            source=source,
        )
        db.add(row)
    await db.commit()
    await db.refresh(row)
    invalidate_cache()
    await load_all_rows(db)
    return row_to_dict(row)


async def delete_entry(db: AsyncSession, entry_id: int) -> bool:
    from app.models import FactoryErRelVerb

    row = await db.get(FactoryErRelVerb, entry_id)
    if not row:
        return False
    await db.delete(row)
    await db.commit()
    invalidate_cache()
    return True
