"""匹配证据分栏（只读派生，不参与打分、不改域、不写库）。

页面原来只报「命中」，把壳的词和域的词并列成一串，读起来像「域也对上了」。
这里用现有两张表把事实拆开，供确认页如实展示：

- arch_hits   ：命中只属于壳（ARCHETYPES[archetype].keywords），证明「这类系统能接」
- domain_hits ：命中属于该域自己的锚点（DOMAINS[domain] 的 keywords/synonyms），
                这才是「域对得上」的证据
- foreign_hits：命中不属于本域，但属于别的具名域（如推荐落 GENERIC 时的「图书/借阅」）。
                它是真行业证据，只是没落在本单推荐域上，不能混进 other_hits 当噪声
- other_hits  ：哪张表都不在（含提示行），对本单没有证据力

- alt_domains            ：备选里出现过的「别的域」
- alts_same_domain_only  ：有备选、但备选全在同域换壳 = 没探索过其他域

刻意不做：从题名猜「未登记的对象词」。剥词后只剩「方木/用品」这类碎片，
写进页面比不写更误导。
"""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Iterable


def _syn_list(value: Any) -> Iterable[str]:
    if isinstance(value, (list, tuple, set)):
        for v in value:
            if isinstance(v, str) and v.strip():
                yield v.strip()
    elif isinstance(value, str) and value.strip():
        yield value.strip()


@lru_cache(maxsize=1)
def _domain_anchors() -> dict[str, frozenset[str]]:
    """每个域自己的锚点（keywords + synonyms 的键与值）。"""
    from app.bake.domains import DOMAINS

    out: dict[str, frozenset[str]] = {}
    for dom, meta in (DOMAINS or {}).items():
        if not isinstance(meta, dict):
            continue
        words: set[str] = set(_syn_list(meta.get("keywords")))
        for head, syns in (meta.get("synonyms") or {}).items():
            words.update(_syn_list(head))
            words.update(_syn_list(syns))
        out[dom] = frozenset(words)
    return out


@lru_cache(maxsize=1)
def _domain_word_index() -> dict[str, tuple[str, ...]]:
    """词 → 所属具名域（一个词可同属多域）；不含 GENERIC 兜底域。"""
    out: dict[str, list[str]] = {}
    for dom, words in _domain_anchors().items():
        if dom == "DOM-GENERIC":
            continue
        for w in words:
            bucket = out.setdefault(w, [])
            if dom not in bucket:
                bucket.append(dom)
    return {w: tuple(sorted(d)) for w, d in out.items()}


@lru_cache(maxsize=64)
def _domain_label(domain: str) -> str:
    from app.bake.domains import DOMAINS

    meta = (DOMAINS or {}).get(domain) or {}
    return str(meta.get("label") or domain) if isinstance(meta, dict) else domain


@lru_cache(maxsize=32)
def _arch_anchors(archetype: str) -> frozenset[str]:
    from app.bake.domains import ARCHETYPES

    meta = (ARCHETYPES or {}).get(archetype) or {}
    return frozenset(_syn_list(meta.get("keywords")) if isinstance(meta, dict) else ())


@lru_cache(maxsize=32)
def _arch_label(archetype: str) -> str:
    from app.bake.domains import ARCHETYPES

    meta = (ARCHETYPES or {}).get(archetype) or {}
    return str(meta.get("label") or "") if isinstance(meta, dict) else ""


def split_hits(
    hits: Iterable[str], *, archetype: str = "", domain: str = ""
) -> dict[str, list[str]]:
    arch = _arch_anchors(archetype) if archetype else frozenset()
    dom = _domain_anchors().get(domain, frozenset())
    index = _domain_word_index()
    arch_hits: list[str] = []
    domain_hits: list[str] = []
    foreign_hits: list[str] = []
    other_hits: list[str] = []
    for h in hits or []:
        if not isinstance(h, str) or not h.strip():
            continue
        h = h.strip()
        if h in dom:
            domain_hits.append(h)
        elif h in arch:
            arch_hits.append(h)
        elif h in index:
            # 是真行业词，只是不属于本域。域锚点优先于壳锚点：像「借阅/下单/挂号」
            # 这类既被某个壳顺手列进关键词、又确实是某域锚点的词，按行业词计，
            # 不算「未计入」——否则一提借阅就显示「无行业证据」。
            foreign_hits.append(h)
        else:
            other_hits.append(h)
    return {
        "arch_hits": arch_hits,
        "domain_hits": domain_hits,
        "foreign_hits": foreign_hits,
        "other_hits": other_hits,
    }


def foreign_domain_rank(
    foreign_hits: Iterable[str], *, exclude: str = "", top_n: int = 3
) -> list[dict[str, Any]]:
    """他域命中的归属排行：[{domain,label,count,words}]，按命中数降序。"""
    index = _domain_word_index()
    counts: dict[str, list[str]] = {}
    for h in foreign_hits or []:
        if not isinstance(h, str) or not h.strip():
            continue
        for d in index.get(h.strip(), ()):  # 一个词可能同属多域
            if not d or d == exclude:
                continue
            bucket = counts.setdefault(d, [])
            if h.strip() not in bucket:
                bucket.append(h.strip())
    out = [
        {
            "domain": d,
            "label": _domain_label(d),
            "count": len(words),
            "words": words,
        }
        for d, words in counts.items()
    ]
    out.sort(key=lambda r: (-int(r["count"]), str(r["domain"])))
    return out[: max(1, int(top_n))]



def alt_domains(alts: Any, current: str) -> list[str]:
    """备选里出现过的「别的域」。空 = 备选只在同域内换壳。"""
    doms: list[str] = []
    if not isinstance(alts, list):
        return doms
    for a in alts:
        d = a.get("domain") if isinstance(a, dict) else None
        if isinstance(d, str) and d and d != current and d not in doms:
            doms.append(d)
    return doms


def build_match_evidence(spec: Any) -> dict[str, Any]:
    """从已存 spec 派生出证据分栏。失败一律返回 {}，不抛。"""
    try:
        if not isinstance(spec, dict):
            return {}
        meta = spec.get("match_meta") if isinstance(spec.get("match_meta"), dict) else {}
        domain = str(spec.get("domain") or meta.get("keyword_domain") or "")
        archetype = str(spec.get("archetype") or meta.get("keyword_arch") or "")
        hits = [
            h
            for h in (spec.get("hits") or [])
            if isinstance(h, str) and not h.startswith("提示：")
        ]
        split = split_hits(hits, archetype=archetype, domain=domain)
        alts = meta.get("alts") if isinstance(meta.get("alts"), list) else []
        cross = alt_domains(alts, domain)
        foreign = foreign_domain_rank(split["foreign_hits"], exclude=domain)
        kw_dom = str(meta.get("keyword_domain") or "")
        raw_hits = [
            h for h in (spec.get("hits") or []) if isinstance(h, str)
        ]
        from app.bake.catalog import generic_union_decided

        # dual_path 只认 reconcile 写进命中的那两句规则，不认「关键词曾经有域」。
        decided = domain == "DOM-GENERIC" and generic_union_decided(raw_hits)
        decision_note = ""
        if decided:
            for h in raw_hits:
                if "已改用通用壳" in h:
                    decision_note = h
                    break
        downgrade_kind = ""
        if domain == "DOM-GENERIC":
            downgrade_kind = "dual_path" if decided else "no_domain"
        return {
            "domain": domain,
            "archetype": archetype,
            "arch_label": _arch_label(archetype) if archetype else "",
            **split,
            "foreign_domains": foreign,
            "foreign_top": foreign[0]["domain"] if foreign else "",
            "keyword_domain": kw_dom,
            "keyword_arch": str(meta.get("keyword_arch") or ""),
            "downgrade_kind": downgrade_kind,
            "decision_note": decision_note,
            "alt_domains": cross,
            "alt_count": len(alts),
            "alts_same_domain_only": bool(alts) and not cross,
            "domain_evidence_only_shell": (
                not split["domain_hits"]
                and not split["foreign_hits"]
                and bool(split["arch_hits"])
            ),
        }
    except Exception:  # noqa: BLE001 - 证据栏宁缺不炸
        return {}
