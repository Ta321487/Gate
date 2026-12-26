"""骨架匹配 / build_spec。目录见 domains，主题见 themes。"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass

from app.bake.domains import (
    ARCHETYPES,
    ARCH_PATH_ORDER,
    DOMAIN_CAPABILITIES,
    DOMAIN_GROUPS,
    DOMAINS,
)
from app.bake.proposal_lexicon import FEATURE_HEAD_TERMS
from app.bake.themes import (  # re-export for callers
    AUTH_ENTRY_MODES,
    AUTH_ROLE_WIDGETS,
    AUTH_TEMPLATES,
    CHROME_STYLES,
    APPLY_SURFACE_STYLES,
    BORROW_SURFACE_STYLES,
    FOLLOW_SURFACE_STYLES,
    REPAIR_SURFACE_STYLES,
    APPROVE_SURFACE_STYLES,
    INTERACT_SURFACE_STYLES,
    CONTENT_SURFACE_STYLES,
    LAYOUT_SHELLS,
    PORTAL_HOME_STYLES,
    RESERVE_SURFACE_STYLES,
    TRADE_SURFACE_STYLES,
    TYPE_PAIRINGS,
    THEME_ALIASES,
    THEMES,
    all_theme_ids,
    default_theme,
    is_dark_theme,
    label_from_catalog,
    normalize_auth_entry_mode,
    normalize_auth_role_widget,
    normalize_auth_template,
    normalize_chrome,
    normalize_apply_surface_style,
    normalize_borrow_surface_style,
    normalize_follow_surface_style,
    normalize_repair_surface_style,
    normalize_approve_surface_style,
    normalize_interact_surface_style,
    normalize_content_surface_style,
    normalize_layout,
    normalize_portal_home_style,
    normalize_reserve_surface_style,
    normalize_theme,
    normalize_trade_surface_style,
    normalize_typeface,
    pick_auth_entry_mode,
    pick_auth_role_widget,
    pick_auth_template,
    pick_chrome,
    pick_layout,
    pick_theme,
    pick_typeface,
    resolve_apply_surface_style,
    resolve_borrow_surface_style,
    resolve_follow_surface_style,
    resolve_repair_surface_style,
    resolve_approve_surface_style,
    resolve_interact_surface_style,
    resolve_content_surface_style,
    resolve_or_pick,
    resolve_portal_home_style,
    resolve_reserve_surface_style,
    resolve_style_override,
    resolve_trade_surface_style,
    themes_for_domain,
)


def copy_features(features: list) -> list:
    return copy.deepcopy(features)


# 基线能力标签（build_spec / ensure_spec_schema / 门禁路由 from_baseline 共用）
BASELINE_TAGS: list[str] = [
    "captcha",
    "upload",
    "page",
    "errorcode",
    "profile",
    "avatar",
    "register",
]


@dataclass
class MatchResult:
    title: str
    archetype: str
    domain: str
    confidence: float
    hits: list[str]
    text_excerpt: str
    archetypes: list[str] | None = None
    match_warnings: list[str] | None = None
    match_source: str = "keyword"  # keyword | llm
    rationale: str = ""
    alts: list[dict] | None = None
    keyword_arch: str | None = None
    keyword_domain: str | None = None
    delivery_slug: str = ""


def catalog_brief_for_match() -> str:
    """给 Match Agent 的封闭目录摘要（短）。"""
    arch_lines = [f"- {k}: {v.get('label')}" for k, v in ARCHETYPES.items()]
    dom_lines: list[str] = []
    for k, v in DOMAINS.items():
        # 目录给 LLM 看锚+近义写法（展平）；打分仍按锚计 1
        surfaces: list[str] = []
        for _anchor, surfs in iter_keyword_anchors(v):
            surfaces.extend(surfs)
            if len(surfaces) >= 8:
                break
        kws = "、".join(surfaces[:8])
        flows = "；".join((v.get("flows") or [])[:2])
        hint = (v.get("match_hint") or "").strip()
        line = f"- {k}（{v.get('label')}）关键词:{kws} 流程:{flows}"
        if hint:
            line += f" 适用:{hint}"
        dom_lines.append(line)
    return (
        "骨架 ARCHETYPES:\n"
        + "\n".join(arch_lines)
        + "\n\n领域 DOMAINS:\n"
        + "\n".join(dom_lines)
    )


def merge_llm_match(kw: MatchResult, data: dict) -> MatchResult | None:
    """校验 LLM 推荐；非法则返回 None（调用方回落关键词）。

    Path B：关键词已打出多主路径并集时，与 LLM 结果做并集再 reconcile，
    禁止压成单行业皮丢掉开题里的第二条路径（如图书馆挤掉二手下单）。
    """
    arch = str(data.get("archetype") or "").strip()
    dom = str(data.get("domain") or "").strip()
    if arch not in ARCHETYPES or dom not in DOMAINS:
        return None
    try:
        raw_conf = float(data.get("confidence") if data.get("confidence") is not None else 0.7)
    except (TypeError, ValueError):
        raw_conf = 0.7
    raw_conf = max(0.35, min(0.95, raw_conf))

    llm_arches_raw = data.get("archetypes")
    llm_arches: list[str] = []
    if isinstance(llm_arches_raw, list):
        llm_arches = [str(a).strip() for a in llm_arches_raw if str(a).strip() in ARCHETYPES]
    if not llm_arches:
        llm_arches = [arch]

    combined: list[str] = []
    for a in list(kw.archetypes or []) + llm_arches + [arch]:
        if a in ARCHETYPES and a not in combined:
            combined.append(a)
    if not combined:
        combined = [arch]

    primary, dom_final, arches_final, recon_notes = reconcile_match(arch, dom, combined)

    same_dom = dom_final == kw.domain
    same_arch = primary == kw.archetype
    if same_dom and same_arch and set(arches_final) == set(kw.archetypes or []):
        conf = min(0.95, max(raw_conf, kw.confidence) + 0.05)
    elif same_dom:
        conf = min(0.92, (raw_conf * 0.7 + kw.confidence * 0.3))
    else:
        conf = min(0.88, raw_conf * 0.85)
    # 与关键词路径相同：行业皮被并集顶成 GENERIC 时置信度不得虚高
    demoted = (
        dom_final == "DOM-GENERIC"
        and (kw.keyword_domain or kw.domain) not in ("", "DOM-GENERIC")
        and any(isinstance(n, str) and n.startswith("提示：") for n in recon_notes)
    )
    if demoted:
        conf = min(conf, 0.58) * 0.9 + 0.05
    conf = round(max(0.28, min(0.95, conf)), 2)

    # 保留关键词 reconcile 提示 + 本轮并集提示；若 LLM 原推荐被改写则明示
    hits = [h for h in (kw.hits or []) if isinstance(h, str)]
    warnings: list[str] = []
    for n in recon_notes:
        if n not in hits:
            hits.append(n)
        if n.startswith("提示：") and n not in warnings:
            warnings.append(n)
    if dom != dom_final or arch != primary or set(llm_arches) != set(arches_final):
        tip = (
            f"提示：大模型初荐 {arch}×{dom}；已与关键词主路径并集调和为 "
            f"{primary}×{dom_final}（{'+'.join(arches_final)}），请人工确认。"
        )
        if tip not in hits:
            hits.append(tip)
        warnings.append(tip)
    elif not same_dom or not same_arch:
        kw_label = (DOMAINS.get(kw.domain) or {}).get("label") or kw.domain
        llm_label = (DOMAINS.get(dom_final) or {}).get("label") or dom_final
        tip = (
            f"提示：大模型推荐 {primary}×{dom_final}（{llm_label}）；"
            f"关键词初判为 {kw.archetype}×{kw.domain}（{kw_label}），请人工确认。"
        )
        warnings.append(tip)
        if tip not in hits:
            hits.append(tip)

    alts_out: list[dict] = []
    for item in data.get("alts") or []:
        if not isinstance(item, dict):
            continue
        a = str(item.get("archetype") or "").strip()
        d = str(item.get("domain") or "").strip()
        if a not in ARCHETYPES or d not in DOMAINS:
            continue
        if a == primary and d == dom_final:
            continue
        try:
            c = float(item.get("confidence") if item.get("confidence") is not None else 0.5)
        except (TypeError, ValueError):
            c = 0.5
        alts_out.append(
            {
                "archetype": a,
                "domain": d,
                "confidence": max(0.2, min(0.9, c)),
                "label": f"{ARCHETYPES[a]['label']} × {DOMAINS[d]['label']}",
            }
        )
        if len(alts_out) >= 3:
            break

    rationale = str(data.get("rationale") or "").strip()[:400]
    from app.bake.naming import sanitize_delivery_slug

    delivery_slug = sanitize_delivery_slug(
        str(data.get("slug") or data.get("delivery_slug") or ""),
        domain=dom_final,
    )

    return MatchResult(
        title=kw.title,
        archetype=primary,
        domain=dom_final,
        confidence=round(conf, 2),
        hits=hits,
        text_excerpt=kw.text_excerpt,
        archetypes=arches_final,
        match_warnings=warnings,
        match_source="llm",
        rationale=rationale,
        alts=alts_out,
        keyword_arch=kw.archetype,
        keyword_domain=kw.domain,
        delivery_slug=delivery_slug,
    )


def extract_title(text: str, fallback: str = "未命名毕设项目") -> str:
    """从开题/任务书等结构里捞课题名。

    优先级（通用，不按选题特判）：
    1) 表头/「题目：」明示  2) 「毕业设计题目」下一行  3) 整行「…的设计与实现」
    4) 引号内系统名（裁掉研究现状后）  5) 「设计并实现…」短语（同上，跳过助词/文献引用）
    6) 文首短行兜底
    """
    from app.services.proposal import (
        _SKIP_TITLE_LINE,
        _TITLE_EXPLICIT,
        _TITLE_FULL_LINE,
        _TITLE_HEADING,
        _TITLE_PHRASE,
        _TITLE_PHRASE_CITE_TAIL,
        _TITLE_QUOTED,
        _TITLE_TABLE,
        strip_non_dev_sections,
        title_search_body,
    )

    body = strip_non_dev_sections(text or "")
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]

    m = _TITLE_TABLE.search(body[:3000])
    if m and len(m.group(1).strip()) >= 4:
        return m.group(1).strip()[:80]

    for ln in lines[:40]:
        m = _TITLE_EXPLICIT.search(ln)
        if m and len(m.group(1).strip()) >= 4:
            t = m.group(1).strip()
            if not t.startswith("|"):
                return t[:80]

    # 任务书：「一、毕业设计题目」下一行才是题名
    for i, ln in enumerate(lines[:40]):
        if _TITLE_HEADING.match(ln) and i + 1 < len(lines):
            nxt = lines[i + 1].strip()
            if 4 <= len(nxt) <= 60 and not _SKIP_TITLE_LINE.match(nxt) and "。" not in nxt:
                return nxt[:80]

    for ln in lines[:20]:
        m = _TITLE_FULL_LINE.match(ln)
        if m:
            return m.group(1)[:80]

    # 弱线索只在研究现状之前捞，避免「别人做的系统」串成本课题名
    focus = title_search_body(body)[:8000]

    quoted: list[str] = []
    for m in _TITLE_QUOTED.finditer(focus):
        p = m.group(1).strip()
        if 4 <= len(p) <= 40 and not _SKIP_TITLE_LINE.match(p):
            quoted.append(p)
    if quoted:
        first_at = {p: next(i for i, x in enumerate(quoted) if x == p) for p in set(quoted)}
        best = max(
            set(quoted),
            key=lambda p: (quoted.count(p), -first_at[p], len(p)),
        )
        return best[:80]

    phrases: list[str] = []
    for m in _TITLE_PHRASE.finditer(focus):
        p = m.group(1).strip()
        if len(p) < 4 or len(p) > 40 or _SKIP_TITLE_LINE.match(p):
            continue
        if p.startswith(("了", "的", "等")):
            continue
        if _TITLE_PHRASE_CITE_TAIL.match(focus[m.end() : m.end() + 12]):
            continue
        phrases.append(p)
    if phrases:
        first_at = {p: next(i for i, x in enumerate(phrases) if x == p) for p in set(phrases)}
        best = max(
            set(phrases),
            key=lambda p: (phrases.count(p), -first_at[p], len(p)),
        )
        return best[:80]

    for ln in lines[:30]:
        if ln.startswith("基于") and 8 <= len(ln) <= 80 and "。" not in ln:
            return ln[:80]
        m = _TITLE_PHRASE.search(ln)
        if m:
            p = m.group(1).strip()
            if p and not p.startswith(("了", "的", "等")):
                return p[:80]

    for ln in lines[:12]:
        if _SKIP_TITLE_LINE.match(ln):
            continue
        if 8 <= len(ln) <= 48 and "。" not in ln and not ln.startswith("http"):
            return ln[:80]
    return fallback


# 同分时优先更具体的行为原型（避免 CRUD 因字典顺序压过预约/交易）
_ARCHETYPE_TIE_PRIORITY = ARCH_PATH_ORDER


def iter_keyword_anchors(meta: dict) -> list[tuple[str, tuple[str, ...]]]:
    """域/原型词表锚点：每个 ``keywords`` 项是一锚；可选 ``synonyms[锚]`` 为同簇写法。

    打分时簇内任一写法命中只 +1（防近义多的域虚高抢邻域）。无 ``synonyms`` 时
    与旧扁平词表等价。不接 ``SLOT_CLUSTERS``（那是页面话术轴）。
    """
    raw_syn = meta.get("synonyms") or {}
    syn = raw_syn if isinstance(raw_syn, dict) else {}
    out: list[tuple[str, tuple[str, ...]]] = []
    for kw in meta.get("keywords") or []:
        if not isinstance(kw, str) or not kw.strip():
            continue
        extras = syn.get(kw) or ()
        if isinstance(extras, str):
            extras = (extras,)
        surfaces = (kw,) + tuple(
            s.strip() for s in extras if isinstance(s, str) and s.strip() and s.strip() != kw
        )
        out.append((kw, surfaces))
    return out


def _catalog_scores(text: str, catalog: dict) -> list[tuple[str, int, list[str]]]:
    from app.bake.proposal_lexicon import keyword_mentioned

    scored: list[tuple[str, int, list[str]]] = []
    for key, meta in catalog.items():
        score = 0
        local_hits: list[str] = []
        for _anchor, surfaces in iter_keyword_anchors(meta):
            # 目录匹配忽略「扩展/对比」语境，避免范围外词抬主路径（全域通用）
            # 同簇取最长命中写法，便于题名 tie-break（更具体优先）
            hit = next(
                (
                    s
                    for s in sorted(surfaces, key=len, reverse=True)
                    if keyword_mentioned(text, s, ignore_contrast=True)
                ),
                None,
            )
            if hit:
                score += 1
                local_hits.append(hit)
        if score > 0:
            scored.append((key, score, local_hits))
    return scored


def score_catalog(
    text: str,
    catalog: dict,
    *,
    fallback: str | None = None,
    title: str | None = None,
) -> tuple[str, float, list[str]]:
    """关键词打分；全员 0 分时回落 fallback（域目录务必传 DOM-GENERIC，禁止误落第一项 LIBRARY）。

    同分时：题名命中更多关键词的域优先（不抬分、不做 ×N），避免正文噪声（如顺口「应急物资」）
    与题名主线（如「公共卫生事件」）打平后误落字典序。
    """
    scored = _catalog_scores(text, catalog)
    tie_rank = {k: i for i, k in enumerate(_ARCHETYPE_TIE_PRIORITY)}
    if not scored:
        if fallback and fallback in catalog:
            return fallback, 0.35, []
        best_key = next(iter(catalog))
        return best_key, 0.42, []
    title_s = (title or "").strip()

    def _title_hits(hits: list[str]) -> int:
        if not title_s:
            return 0
        return sum(1 for h in hits if h and h in title_s)

    scored.sort(
        key=lambda t: (
            -t[1],
            -_title_hits(t[2]),
            # 同分再比命中词总长：更长更具体的词优先（如「图书馆座位」压过「图书」）
            -sum(len(h) for h in t[2]),
            tie_rank.get(t[0], 99),
        )
    )
    best_key, best_score, hits = scored[0]
    conf = min(0.95, 0.45 + best_score * 0.12)
    return best_key, conf, hits


# 路径自洁：各族用自己的硬/软词，不再用「相对峰值」砍次路径（Path B 并集根因）。
# 旁路语境（预约/内容/交易已出现）下，FLOW 仅保留单据/公卫硬词；「申请/审核/流转」不够。
_FLOW_SOFT = frozenset({"申请", "审核", "审批", "流转", "递交"})
_FLOW_TICKET_HARD = frozenset(
    {
        "借阅",
        "借用",
        "借还",
        "报修",
        "保修",
        "维修",
        "工单",
        "派发",
        "派单",
        "回访",
        "投诉",
        "挂失",
        "申领",
        "领用",
        "巡检",
        "巡查",
        "报名",
        "请假",
        "跟进",
        "线索",
        "会签",
        "申报",
        "认定",
        "上报",
        "分拨",
        "转办",
        "随访",
        "晨检",
        "晨午检",
        "密接",
        "接触者",
        "病例",
        "健康监测",
        "健康打卡",
        "复工监测",
        "隔离观察",
        "健康筛查",
        "repair",
        "approval",
        "workflow",
    }
)
# 公卫「排查」易出现在「勿与…排查系统混淆」；有交易主路径时不单独抬 FLOW
_FLOW_EVENT_EXTRA = frozenset({"排查", "监测", "处置"})
# 真交易硬词（不含「支付/销售/成交」：易被范围外句或 CRM 话术误抬）
_TRADE_HARD = frozenset(
    {
        "交易",
        "二手",
        "订单",
        "下单",
        "购物",
        "购物车",
        "交换",
        "配送",
        "助餐",
        "拼单",
        "预售",
        "点单",
        "订餐",
        "代购",
        "接单",
        "结算",
        "团购",
        "转卖",
        "提货",
        "拍卖",
        "跑腿",
        "售票",
        "点餐",
        "电商",
        "直销",
        "order",
        "checkout",
        "cart",
    }
)
# 演示视频 / 背景论坛 / 商城收藏：有其它主路径时不抬内容流
_CONTENT_AMBIENT = frozenset({"视频", "论坛", "收藏"})
_STOCK_WEAK = frozenset({"库存"})
# 家政/上门服务预约：文中「维修」是服务项目名，不是报修工单（S-42 ↔ PROPERTY 分流）
_FLOW_SERVICE_BOOKING = ("家政预约", "上门维修预约", "上门服务预约", "家政上门")


def score_all_archetypes(text: str, *, title: str | None = None) -> list[str]:
    """开题命中的行为原型：各族自洁后凡过门槛一律进入并集。

    不再用全局峰值 ``min_keep`` 砍次路径（会误伤「预约=1 + 下单=3」类真交叉）。
    噪声改由各路径自己的硬/软词处理，再交给 reconcile / cross_paths。
    """
    scored = _catalog_scores(text, ARCHETYPES)
    has_reserve = any(k == "ARCH-RESERVE" and s > 0 for k, s, _ in scored)
    has_content = any(k == "ARCH-CONTENT" and s > 0 for k, s, _ in scored)
    has_trade = any(k == "ARCH-TRADE" and s > 0 for k, s, _ in scored)
    has_flow = any(k == "ARCH-FLOW" and s > 0 for k, s, _ in scored)
    side_ctx = has_reserve or has_content or has_trade
    service_booking = has_reserve and any(p in (text or "") for p in _FLOW_SERVICE_BOOKING)

    cleaned: list[tuple[str, int, list[str]]] = []
    for key, _score, hits in scored:
        if key == "ARCH-FLOW":
            if side_ctx:
                allow = set(_FLOW_TICKET_HARD)
                if not has_trade:
                    allow |= _FLOW_EVENT_EXTRA
                hard = [h for h in hits if h in allow and h not in _FLOW_SOFT]
                if service_booking:
                    hard = [h for h in hard if h != "维修"]
                if not hard:
                    continue
                cleaned.append((key, len(hard), hard))
            else:
                cleaned.append((key, len(hits), list(hits)))
        elif key == "ARCH-TRADE":
            hard = [h for h in hits if h in _TRADE_HARD]
            if not hard:
                continue
            cleaned.append((key, len(hard), hard))
        elif key == "ARCH-CONTENT":
            if has_trade or has_flow or has_reserve:
                hard = [h for h in hits if h not in _CONTENT_AMBIENT]
                if not hard:
                    continue
                cleaned.append((key, len(hard), hard))
            else:
                cleaned.append((key, len(hits), list(hits)))
        elif key == "ARCH-STOCK":
            hard = [h for h in hits if h not in _STOCK_WEAK]
            if not hard:
                continue
            cleaned.append((key, len(hard), hard))
        else:
            cleaned.append((key, len(hits), list(hits)))

    if not cleaned:
        return ["ARCH-CRUD"]

    # 有任一主路径时丢掉纯 CRUD 抬分（「信息维护」等）
    mains = [(k, s, h) for k, s, h in cleaned if k != "ARCH-CRUD"]
    kept = mains if mains else cleaned

    tie_rank = {k: i for i, k in enumerate(_ARCHETYPE_TIE_PRIORITY)}
    title_s = (title or "").strip()

    def _title_hits(hits: list[str]) -> int:
        if not title_s:
            return 0
        return sum(1 for h in hits if h and h in title_s)

    kept.sort(key=lambda t: (-t[1], -_title_hits(t[2]), tie_rank.get(t[0], 99)))
    return [k for k, _, _ in kept] or ["ARCH-CRUD"]


# 原型要求的能力：具体 DOM 若不覆盖，降为 GENERIC（行为优先于行业皮肤）
_ARCH_REQUIRED_CAPS: dict[str, frozenset[str]] = {
    "ARCH-RESERVE": frozenset({"slot_reserve"}),
    "ARCH-TRADE": frozenset({"order_lines"}),
    "ARCH-FLOW": frozenset({"ticket_flow"}),
    "ARCH-STOCK": frozenset({"ticket_flow"}),
    # 内容流：回帖审核（ticket）或即时收藏（favorites）任一即可撑起
    "ARCH-CONTENT": frozenset({"ticket_flow", "favorites"}),
    "ARCH-CRUD": frozenset(),
}

# 域皮肤自带的默认行为（仅当 ARCH 仍是 CRUD 时抬升，避免食堂题无订单词却落纯档案）
_DOMAIN_DEFAULT_ARCH: dict[str, str] = {
    "DOM-SHOP": "ARCH-TRADE",
    "DOM-FOOD": "ARCH-TRADE",
    "DOM-HOSPITAL": "ARCH-RESERVE",
    "DOM-PARKING": "ARCH-RESERVE",
    "DOM-MEETING": "ARCH-RESERVE",
    "DOM-SALON": "ARCH-RESERVE",
    "DOM-HOTEL": "ARCH-RESERVE",
    "DOM-CARRENT": "ARCH-RESERVE",
    "DOM-DORM": "ARCH-FLOW",
    "DOM-PROPERTY": "ARCH-FLOW",
    "DOM-IT": "ARCH-FLOW",
    "DOM-LIBRARY": "ARCH-FLOW",
    "DOM-EQUIP": "ARCH-FLOW",
    "DOM-ASSET": "ARCH-FLOW",
    "DOM-CRM": "ARCH-FLOW",
    "DOM-EVENT": "ARCH-FLOW",
    "DOM-ATTEND": "ARCH-FLOW",
    "DOM-FUND": "ARCH-FLOW",
    "DOM-LABSAFE": "ARCH-FLOW",
    "DOM-RECRUIT": "ARCH-FLOW",
    "DOM-DATING": "ARCH-FLOW",
    "DOM-GRADE": "ARCH-FLOW",
    "DOM-INTERN": "ARCH-FLOW",
    "DOM-PARCEL": "ARCH-FLOW",
    "DOM-ACTIVITY": "ARCH-FLOW",
    "DOM-LOST": "ARCH-FLOW",
    "DOM-COURSE": "ARCH-FLOW",
    "DOM-SEAL": "ARCH-FLOW",
    "DOM-FLEET": "ARCH-FLOW",
    "DOM-CERT": "ARCH-FLOW",
    "DOM-PROMO": "ARCH-FLOW",
    "DOM-FITOUT": "ARCH-FLOW",
    "DOM-ACAD": "ARCH-FLOW",
    "DOM-TRIP": "ARCH-FLOW",
    "DOM-EXPENSE": "ARCH-FLOW",
    "DOM-CREDIT": "ARCH-FLOW",
    "DOM-LABOR": "ARCH-FLOW",
    "DOM-EVAL": "ARCH-FLOW",
    "DOM-MORAL": "ARCH-FLOW",
    "DOM-AWARD": "ARCH-FLOW",
    "DOM-BED": "ARCH-FLOW",
    "DOM-CHECKIN": "ARCH-FLOW",
    "DOM-MUTUAL-TUTOR": "ARCH-FLOW",
    "DOM-MUTUAL-TOPIC": "ARCH-FLOW",
    "DOM-MUTUAL-TEAM": "ARCH-FLOW",
    "DOM-VISITOR": "ARCH-FLOW",
    "DOM-CARPASS": "ARCH-FLOW",
    "DOM-LISTING": "ARCH-FLOW",
    "DOM-PROCURE": "ARCH-FLOW",
    "DOM-CLUB": "ARCH-FLOW",
    "DOM-PROJ": "ARCH-FLOW",
    "DOM-ETHIC": "ARCH-FLOW",
    "DOM-PARTY": "ARCH-FLOW",
    "DOM-CONTRACT": "ARCH-FLOW",
    "DOM-INSTRUMENT": "ARCH-FLOW",
    "DOM-EXAM": "ARCH-CRUD",
    "DOM-SURVEY": "ARCH-CRUD",
    "DOM-VOTE": "ARCH-CRUD",
    "DOM-DOCLIB": "ARCH-CRUD",
    "DOM-CARPOOL": "ARCH-FLOW",
    "DOM-TOUR": "ARCH-FLOW",
    "DOM-TIMEBANK": "ARCH-FLOW",
    "DOM-CINEMA": "ARCH-TRADE",
    "DOM-MEDIA": "ARCH-CONTENT",
    "DOM-MUSIC": "ARCH-CONTENT",
    "DOM-FORUM": "ARCH-CONTENT",
    "DOM-BLOG": "ARCH-CONTENT",
}


def domain_covers_archetype(domain: str, archetype: str) -> bool:
    """具体行业域的能力积木是否撑得起该行为原型。"""
    if domain == "DOM-GENERIC" or not domain:
        return True
    need = _ARCH_REQUIRED_CAPS.get(archetype or "ARCH-CRUD", frozenset())
    if not need:
        return True
    caps = set(DOMAIN_CAPABILITIES.get(domain) or [])
    return bool(need & caps)


def domain_covers_archetypes(domain: str, archetypes: list[str]) -> bool:
    return all(domain_covers_archetype(domain, a) for a in archetypes)


# 工厂交叉预设样例头部会声明「交叉路径：X-…（ARCH-FLOW + ARCH-TRADE）」。
# 该声明属于开题正文：行业皮软旁路（点餐不抬单据等）不得吞掉声明的第二主路径。
_DECLARED_CROSS_RE = re.compile(r"交叉路径[：:][^\n]*")
_ARCH_TOKEN_RE = re.compile(r"ARCH-[A-Z]+")


def declared_cross_archetypes(text: str) -> set[str]:
    """开题显式声明交叉路径时返回声明的行为并集；无声明返回空集。"""
    out: set[str] = set()
    for line in _DECLARED_CROSS_RE.findall(text or ""):
        out.update(_ARCH_TOKEN_RE.findall(line))
    return out


def reconcile_match(
    archetype: str,
    domain: str,
    archetypes: list[str] | None = None,
    *,
    proposal_text: str = "",
) -> tuple[str, str, list[str], list[str]]:
    """行为优先：多 ARCH 并集。

    - 域完全盖不住 → 降 GENERIC，保留全部行为路径。
    - 域只能盖住一部分 → **一律**降 GENERIC 并保留并集（Path B：
      不再把「审核流」当可丢掉的轻路径；否则借阅+二手会落成纯商城）。
    """
    notes: list[str] = []
    arches = [a for a in (archetypes or [archetype]) if a in ARCHETYPES]
    if not arches:
        arches = ["ARCH-CRUD"]
    dom = domain if domain in DOMAINS else "DOM-GENERIC"
    dom_label = (DOMAINS.get(dom) or {}).get("label") or dom
    declared = declared_cross_archetypes(proposal_text)
    # 开题声明交叉路径（工厂 X-0x 样例）：行业皮盖不住声明的行为时，
    # 不做「对比/附属」软裁剪，交给下方「丢硬路径 → GENERIC」按真交叉处理。
    declares_cross = bool(declared) and not domain_covers_archetypes(dom, sorted(declared))
    if declares_cross:
        notes.append("提示：开题声明交叉路径，按声明行为并集出包（行业皮不吞第二主路径）。")

    if arches == ["ARCH-CRUD"]:
        promoted = _DOMAIN_DEFAULT_ARCH.get(dom)
        if promoted:
            arches = [promoted]
            notes.append(
                f"提示：按「{dom_label}」默认补齐行为 → "
                f"{ARCHETYPES.get(promoted, {}).get('label', promoted)}"
            )

    if dom != "DOM-GENERIC":
        # 旁路噪声裁剪：对比句里的预约/下单/审核勿逼行业皮改通用壳（通用壳更穿帮）。
        # 真交叉（借阅+二手等）仍走下方「丢硬路径 → GENERIC」。
        _soft_reserve_domains = frozenset(
            {
                "DOM-VISITOR",
                "DOM-CHECKIN",
                "DOM-CARPASS",
                "DOM-CINEMA",
                "DOM-PROPERTY",
                "DOM-DORM",
                "DOM-IT",
                "DOM-LOST",
                "DOM-ACTIVITY",
                "DOM-COURSE",
                "DOM-ATTEND",
                # 勿含 DOM-LIBRARY：借阅+座位预约是 Path B 真交叉，须降 GENERIC
                "DOM-EQUIP",
                "DOM-ASSET",
                "DOM-LISTING",
                "DOM-CLUB",
                "DOM-EXAM",
                "DOM-BLOG",
                "DOM-MEDIA",
                "DOM-FORUM",
                "DOM-RECRUIT",
                # 拼车「预约同行」≠会议室/车位预约壳
                "DOM-CARPOOL",
                "DOM-TIMEBANK",
                "DOM-DATING",
                "DOM-PARCEL",
                "DOM-TOUR",
                "DOM-MUSIC",
            }
        )
        _soft_trade_domains = frozenset(
            {
                # 认领/报修皮对比「二手/订单」时勿抬交易并集
                "DOM-LOST",
                "DOM-PROPERTY",
                "DOM-DORM",
                "DOM-IT",
                "DOM-ACTIVITY",
                "DOM-COURSE",
                "DOM-ATTEND",
                # 威客「接单」是投递初筛话术，勿抬购物车交易并集
                "DOM-RECRUIT",
                # 预约皮开题常写定金/支付：无 order_lines 的预约域勿逼降通用
                "DOM-PARKING",
                "DOM-MEETING",
                "DOM-SALON",
                "DOM-HOSPITAL",
                "DOM-HOTEL",
                "DOM-CARRENT",
                "DOM-VISITOR",
                "DOM-LISTING",
                "DOM-CLUB",
                "DOM-DATING",
                "DOM-EXAM",
                "DOM-BLOG",
                "DOM-MEDIA",
                "DOM-MUSIC",
                "DOM-FORUM",
                "DOM-CARPOOL",
                "DOM-TIMEBANK",
                "DOM-TOUR",
                "DOM-PARCEL",
            }
        )
        _soft_flow_domains = frozenset(
            {
                # 预约皮开题常写「审核/报名」对比词，勿逼降 GENERIC
                "DOM-HOTEL",
                "DOM-CARRENT",
                "DOM-MEETING",
                "DOM-PARKING",
                "DOM-SALON",
                "DOM-HOSPITAL",
                # 商城/点餐：入驻审核、商品审核、售后审核是交易壳内附属，勿抬单据流逼通用壳
                "DOM-SHOP",
                "DOM-FOOD",
                "DOM-CINEMA",
                # 内容/考试皮：审帖/审片/试卷发布审核 ≠ 报修工单壳
                "DOM-BLOG",
                "DOM-MEDIA",
                "DOM-MUSIC",
                "DOM-FORUM",
                "DOM-EXAM",
                "DOM-SURVEY",
                "DOM-VOTE",
                "DOM-DOCLIB",
                # 拼车/文旅/驿站/房源：成行确认、出团审、核销、上架审 ≠ 报修工单壳
                "DOM-CARPOOL",
                "DOM-TOUR",
                "DOM-PARCEL",
                "DOM-TIMEBANK",
                "DOM-LISTING",
            }
        )
        _soft_stock_domains = frozenset(
            {
                # 商城「库存预警」≠进销存工单壳；点餐/影院余票同理
                "DOM-SHOP",
                "DOM-FOOD",
                "DOM-CINEMA",
                "DOM-HOTEL",
                "DOM-CARRENT",
            }
        )
        if (
            dom in _soft_reserve_domains
            and "ARCH-RESERVE" in arches
            and not domain_covers_archetype(dom, "ARCH-RESERVE")
            and not declares_cross
        ):
            arches = [a for a in arches if a != "ARCH-RESERVE"]
            if dom == "DOM-CINEMA":
                notes.append(
                    f"提示：「{dom_label}」开题中的占座/选座按影票订单处理，不按场地预约壳。"
                )
                if not arches:
                    arches = ["ARCH-TRADE"]
            else:
                notes.append(
                    f"提示：「{dom_label}」开题中的预约/登记按单据流处理，不按场地预约壳。"
                )
                if not arches:
                    arches = ["ARCH-FLOW"]
        if (
            dom in _soft_trade_domains
            and "ARCH-TRADE" in arches
            and not domain_covers_archetype(dom, "ARCH-TRADE")
            and not declares_cross
        ):
            arches = [a for a in arches if a != "ARCH-TRADE"]
            notes.append(
                f"提示：「{dom_label}」开题中的交易/二手表述按对比或附属处理，不抬交易主路径。"
            )
            if not arches:
                arches = ["ARCH-FLOW"]
        if (
            dom in _soft_flow_domains
            and "ARCH-FLOW" in arches
            and not domain_covers_archetype(dom, "ARCH-FLOW")
            and not declares_cross
        ):
            arches = [a for a in arches if a != "ARCH-FLOW"]
            notes.append(
                f"提示：「{dom_label}」开题中的审核/报名表述按对比或附属处理，不抬单据主路径。"
            )
            if not arches:
                arches = [_DOMAIN_DEFAULT_ARCH.get(dom) or "ARCH-RESERVE"]
        if (
            dom in _soft_stock_domains
            and "ARCH-STOCK" in arches
            and not domain_covers_archetype(dom, "ARCH-STOCK")
            and not declares_cross
        ):
            arches = [a for a in arches if a != "ARCH-STOCK"]
            notes.append(
                f"提示：「{dom_label}」开题中的库存/预警按货架库存处理，不抬进销存工单壳。"
            )
            if not arches:
                arches = [_DOMAIN_DEFAULT_ARCH.get(dom) or "ARCH-TRADE"]
        covered = [a for a in arches if domain_covers_archetype(dom, a)]
        if not covered:
            notes.append(
                f"提示：行业皮「{dom_label}」撑不起当前行为，已改用通用壳，"
                "保留预约/下单/审核等能力。"
            )
            dom = "DOM-GENERIC"
        else:
            dropped = [a for a in arches if a not in covered]
            if dropped:
                drop_labels = "、".join(
                    ARCHETYPES.get(a, {}).get("label", a) for a in dropped
                )
                # Path B 真交叉：行业皮盖不住的硬路径仍降 GENERIC。
                # 仅软旁路时保行业皮（通用壳穿帮更严重）。
                notes.append(
                    f"提示：若保留「{dom_label}」将丢掉{drop_labels}；"
                    "已改用通用壳以保住开题全部主路径（行为优先于行业皮）。"
                )
                dom = "DOM-GENERIC"

    tie_rank = {k: i for i, k in enumerate(_ARCHETYPE_TIE_PRIORITY)}
    arches = sorted(dict.fromkeys(arches), key=lambda a: tie_rank.get(a, 99))
    primary = arches[0]
    return primary, dom, arches, notes


# reconcile_match 写进 hits 的两句。有这两句，通用壳是规则结果；没有就还没判死。
_GENERIC_UNION_MARKS = (
    "已改用通用壳以保住开题全部主路径",
    "撑不起当前行为，已改用通用壳",
)


def generic_union_decided(hits: list[str] | None) -> bool:
    """行业皮盖不住主路径、已按规则改用通用壳。其它落通用壳不算判死。"""
    for h in hits or []:
        if isinstance(h, str) and any(mark in h for mark in _GENERIC_UNION_MARKS):
            return True
    return False


def match_warnings_from_hits(hits: list[str] | None) -> list[str]:
    """从命中列表抽出给人看的匹配提示。"""
    return [h for h in (hits or []) if isinstance(h, str) and h.startswith("提示：")]


# reconcile_match 写成这两句，才表示通用壳是规则结论，不是没匹配上。
_GENERIC_UNION_MARKS = (
    "已改用通用壳以保住开题全部主路径",
    "撑不起当前行为，已改用通用壳",
)


def generic_union_decided(hits: list[str] | None) -> bool:
    """行业皮盖不住主路径、已按规则改用通用壳。其它落通用壳仍算没判死。"""
    for h in hits or []:
        if isinstance(h, str) and any(mark in h for mark in _GENERIC_UNION_MARKS):
            return True
    return False


# 开题里「要做什么」优先于综述噪声；标题词表见 proposal_lexicon
_FOCUS_SECTION = re.compile(
    r"(?:^|\n)\s*(?:[（(]?\d+(?:[.\-]\d+)*[)）.、.]?|[一二三四五六七八九十百]+[、．.]|"
    r"[（(][一二三四五六七八九十\d]+[)）])?\s*"
    rf"(?:{FEATURE_HEAD_TERMS}|"
    r"研究内容[^\n]{0,20}拟实现|拟实现[^\n]{0,12}功能)"
    r"[^\n]{0,80}\n([\s\S]{0,3500})",
    re.IGNORECASE,
)
# 功能段不得拖进关键问题/进度等（否则「扩展里顺口提支付」会抬交易流）
# 不用 \\b：中文后无词边界，「关键问题与解决思路」会截不断
_FOCUS_TAIL_CUT = re.compile(
    r"(?:^|\n)\s*(?:[（(]?\d+[)）.、]|[一二三四五六七八九十百]+[、．.]|"
    r"[（(][一二三四五六七八九十\d]+[)）]|第[一二三四五六七八九十\d]+[章节部分])?\s*"
    r"(?:关键问题|拟解决的关键问题|技术路线|进度安排|研究进度|时间安排|"
    r"预期成果|主要参考文献|参考文献|研究方法|系统测试|测试计划)"
)

# 研究现状 / 文献综述：转述他人工作，不作超范围承诺扫描
# 含「国内外设计或研究的现状」「本课题…研究的现状」等开题变体；
# 勿用「选题的意义和研究现状」整节起剥（会误删 选题意义 承诺句）。
_RESEARCH_STATUS_HEAD = re.compile(
    r"(?:^|\n)\s*(?:[（(]?\d+(?:[.\-]\d+)*[)）.、.]?|[一二三四五六七八九十百]+[、．.]|"
    r"[（(][一二三四五六七八九十\d]+[)）]|第[一二三四五六七八九十\d]+[章节部分])?\s*"
    r"(?:国内外研究现状|研究现状简述|研究现状|研究综述|文献综述|"
    r"本课题所涉及问题在国内外设计或研究的现状|"
    r"国内外设计或研究的现状|设计或研究的现状|研究的现状|"
    r"国内研究现状|国外研究现状|国内现状|国外现状)"
)
_RESEARCH_STATUS_END = re.compile(
    r"(?:^|\n)\s*(?:[（(]?\d+(?:[.\-]\d+)*[)）.、.]?|[一二三四五六七八九十百]+[、．.]|"
    r"[（(][一二三四五六七八九十\d]+[)）]|第[一二三四五六七八九十\d]+[章节部分])?\s*"
    r"(?:研究意义|研究内容|主要功能|功能需求|功能模块|功能清单|拟实现|"
    r"关键问题|技术路线|主要参考文献|参考文献)"
)


def strip_research_status_sections(text: str) -> str:
    """裁掉「国内外研究现状」等综述段，避免文献转述触发超范围拒收。"""
    raw = text or ""
    out: list[str] = []
    pos = 0
    while True:
        m = _RESEARCH_STATUS_HEAD.search(raw, pos)
        if not m:
            out.append(raw[pos:])
            break
        out.append(raw[pos : m.start()])
        rest = raw[m.end() :]
        end_m = _RESEARCH_STATUS_END.search(rest)
        if end_m:
            pos = m.end() + end_m.start()
        else:
            break
    return "".join(out).strip()


def _trim_focus_block(block: str) -> str:
    m = _FOCUS_TAIL_CUT.search(block or "")
    if not m or m.start() < 40:
        return (block or "").strip()
    return (block or "")[: m.start()].rstrip()


def _proposal_focus_parts(text: str) -> tuple[str, list[str], list[str]]:
    """共用：去噪声正文 + 功能段块 + 模块行。"""
    from app.services.proposal import extract_module_lines, strip_non_dev_sections

    raw = strip_non_dev_sections(text or "")
    blocks = []
    for m in _FOCUS_SECTION.finditer(raw):
        trimmed = _trim_focus_block(m.group(0))
        if trimmed:
            blocks.append(trimmed)
    # 同行写法：「主要功能：购物车下单；微信支付…」（无换行段体）
    for m in re.finditer(
        rf"(?:^|\n)\s*(?:[（(]?\d+(?:[.\-]\d+)*[)）.、.]?|[一二三四五六七八九十百]+[、．.]|"
        rf"[（(][一二三四五六七八九十\d]+[)）])?\s*"
        rf"[^\n]*(?:{FEATURE_HEAD_TERMS})[^\n]{{0,400}}",
        raw,
        re.IGNORECASE,
    ):
        line = m.group(0).strip()
        if not line:
            continue
        if any(line in b or b in line for b in blocks):
            continue
        blocks.append(line)
    modules = extract_module_lines(raw)
    return raw, blocks, modules


def proposal_impl_sections_for_scope(text: str) -> str:
    """仅「拟实现/主要功能」段 + 模块行，供业务过重扫描（不含文首现状综述）。"""
    _raw, blocks, modules = _proposal_focus_parts(text)
    parts = list(blocks)
    if modules:
        parts.append("\n".join(modules))
    return "\n".join(parts).strip()


def proposal_focus_for_match(text: str, *, title: str | None = None) -> str:
    """抽取对开发有用的片段并加权：功能/实现段 + 模块行；去掉参考文献噪声。

    ``title``：匹配入口已解析的题名（含文件名回落）。必须写入焦点并加权，
    否则「题名在文件名、正文不重复题名」时域词全丢，门面匹配会落到 GENERIC。
    """
    raw, blocks, modules = _proposal_focus_parts(text)
    head = "\n".join(ln for ln in raw.splitlines()[:8] if ln.strip())
    extracted = extract_title(raw)
    use_title = (title or "").strip() or extracted
    if use_title in ("", "未命名毕设项目"):
        use_title = extracted
    parts: list[str] = []
    if use_title and use_title != "未命名毕设项目":
        # 题名加权三次：民宿/影院/物业等主业词常只出现在题名
        parts.extend([use_title, use_title, use_title])
    if head:
        parts.append(head)
    if blocks:
        focus = "\n".join(blocks)
        parts.extend([focus, focus])
    if modules:
        mod_block = "\n".join(modules)
        # 模块行再加权重：直接对应要开发的实体/能力
        parts.extend([mod_block, mod_block, mod_block])
    scored = "\n".join(p for p in parts if p)
    return scored or raw


def _confidence_after_reconcile(
    arch_conf: float,
    dom_conf: float,
    *,
    keyword_domain: str,
    final_domain: str,
    recon_notes: list[str],
) -> float:
    """合成置信度；行业皮被行为并集顶成 GENERIC 时打折（全域通用，避免虚高 0.9）。"""
    conf = (arch_conf + dom_conf) / 2
    demoted = (
        final_domain == "DOM-GENERIC"
        and keyword_domain
        and keyword_domain != "DOM-GENERIC"
        and any(isinstance(n, str) and n.startswith("提示：") for n in (recon_notes or []))
    )
    if demoted:
        conf = min(conf, 0.58) * 0.9 + 0.05
    return round(max(0.28, min(0.95, conf)), 2)


def match_text(text: str, filename: str = "") -> MatchResult:
    title = extract_title(text, fallback=filename.rsplit(".", 1)[0] or "未命名毕设项目")
    scored = proposal_focus_for_match(text, title=title)
    arch_hits_all: list[str] = []
    for _k, _s, local in _catalog_scores(scored, ARCHETYPES):
        arch_hits_all.extend(local)
    arches = score_all_archetypes(scored, title=title)
    kw_primary = arches[0]
    _, arch_conf, _ = score_catalog(scored, ARCHETYPES, fallback="ARCH-CRUD")
    dom_kw, dom_conf, dom_hits = score_catalog(
        scored, DOMAINS, fallback="DOM-GENERIC", title=title
    )
    # 借阅+座位：题名双写时易被会议室/预约皮抢走；行业皮先落图书再 reconcile → 真交叉降通用
    # 「图书馆」只是地点词，必须有真实借阅行为（借阅/借还/借书/还书/续借）才算交叉；
    # 否则「图书馆座位预约」应落 DOM-MEETING（座位时段预约）。
    _borrow_words = ("借阅", "借还", "借书", "还书", "续借")
    _has_borrow = any(k in title for k in _borrow_words) or any(
        k in scored for k in _borrow_words
    )
    if (
        _has_borrow
        and any(k in title for k in ("图书", "借阅", "图书馆"))
        and any(k in scored for k in ("座位预约", "研习室", "自习座位", "图书馆座位"))
        and dom_kw in ("DOM-MEETING", "DOM-GENERIC", "DOM-HOTEL")
    ):
        lib = next(
            (t for t in _catalog_scores(scored, DOMAINS) if t[0] == "DOM-LIBRARY"),
            None,
        )
        if lib is not None:
            tip = (
                "提示：题名含借阅且正文含座位预约，行业皮先取图书；"
                "若行为并集盖不住将降通用壳（借阅+座位真交叉）。"
            )
            dom_kw = "DOM-LIBRARY"
            dom_conf = min(0.95, 0.45 + lib[1] * 0.12)
            dom_hits = list(dict.fromkeys(list(lib[2]) + list(dom_hits) + [tip]))
    # C-11：报名+投票复合 → 主路径 ACTIVITY（并挂 vote），勿落纯投票域
    from app.bake.features.vote import scan_vote_signup_composite

    if scan_vote_signup_composite(scored) and dom_kw == "DOM-VOTE":
        act = next(
            (t for t in _catalog_scores(scored, DOMAINS) if t[0] == "DOM-ACTIVITY"),
            None,
        )
        if act is not None:
            tip = "提示：开题同时含报名与投票，主路径取活动报名并挂投票能力（C-11）。"
            dom_kw = "DOM-ACTIVITY"
            dom_conf = min(0.95, 0.45 + act[1] * 0.12)
            dom_hits = list(dict.fromkeys(list(dom_hits) + act[2] + [tip]))
    # 食安排查：题名主写食品安全/风险排查时，正文「食堂/档口/菜品」勿抬点餐，
    # 否则 FOOD 无 ticket_flow → 被 ARCH-FLOW 顶成 GENERIC（样例 08）。
    if dom_kw == "DOM-FOOD" and any(
        k in title for k in ("食品安全", "食安风险", "风险排查", "食安排查")
    ):
        ev = next(
            (t for t in _catalog_scores(scored, DOMAINS) if t[0] == "DOM-EVENT"),
            None,
        )
        if ev is not None:
            tip = (
                "提示：题名主写食品安全/风险排查，主路径取事件上报"
                "（勿因食堂/档口误落点餐）。"
            )
            dom_kw = "DOM-EVENT"
            dom_conf = min(0.95, 0.45 + ev[1] * 0.12)
            dom_hits = list(dict.fromkeys(list(ev[2]) + list(dom_hits) + [tip]))
    # 影院选座：正文「下单」易抬商城；题名含影院/选座购票时保影院皮
    if dom_kw == "DOM-SHOP" and any(
        k in title for k in ("影院", "电影票", "选座购票", "电影院", "观影")
    ):
        cin = next(
            (t for t in _catalog_scores(scored, DOMAINS) if t[0] == "DOM-CINEMA"),
            None,
        )
        if cin is not None:
            tip = "提示：题名主写影院选座购票，主路径取影院（勿因下单误落商城）。"
            dom_kw = "DOM-CINEMA"
            dom_conf = min(0.95, 0.45 + cin[1] * 0.12)
            dom_hits = list(dict.fromkeys(list(cin[2]) + list(dom_hits) + [tip]))
    from app.bake.features.buyback import recycle_opening

    if recycle_opening(scored, title) and dom_kw in ("DOM-LIBRARY", "DOM-GENERIC", "DOM-DOCLIB"):
        tip = "提示：题面含旧书回收、估价或上门回收，主路径取商城上架，不取图书借阅。"
        dom_kw = "DOM-SHOP"
        dom_conf = max(dom_conf, 0.72)
        dom_hits = list(dict.fromkeys(list(dom_hits) + [tip]))
    # 商业租赁（衣服/设备/租赁商城）带押金租金：主路径取租约，勿因「商城」落买断
    if dom_kw in ("DOM-SHOP", "DOM-EQUIP", "DOM-GENERIC") and any(
        k in f"{title}\n{scored}" for k in ("服装租赁", "租衣服", "设备租赁", "租设备", "租赁商城")
    ) and any(k in f"{title}\n{scored}" for k in ("押金", "租金", "验损")):
        tip = "提示：题面是商业租赁（押金/租金），主路径取租约取还，不取买断商城或借用审批。"
        dom_kw = "DOM-CARRENT"
        dom_conf = max(dom_conf, 0.74)
        dom_hits = list(dict.fromkeys(list(dom_hits) + [tip]))
    # 社团年审：正文「活动报名」易抬 ACTIVITY；仅题名主写注册/年审/备案时保社团皮。
    # 「社团志愿活动报名」等仍走 ACTIVITY（裸「社团」不得改域）。
    _club_title_anchors = (
        "社团管理",
        "社团注册",
        "社团年审",
        "社团备案",
        "学生社团成立",
        "学生组织备案",
        "成立备案",
        "年度复核",
        "社团审批",
    )
    _activity_title_keep = (
        "活动报名",
        "志愿",
        "讲座报名",
        "三下乡",
        "研学",
        "夏令营",
        "军训",
        "大赛报名",
        "赛事报名",
        "在线报名",
    )
    if (
        dom_kw == "DOM-ACTIVITY"
        and any(k in title for k in _club_title_anchors)
        and not any(k in title for k in _activity_title_keep)
    ):
        club = next(
            (t for t in _catalog_scores(scored, DOMAINS) if t[0] == "DOM-CLUB"),
            None,
        )
        if club is not None:
            tip = "提示：题名主写社团注册/年审，主路径取社团管理（活动报名作附属）。"
            dom_kw = "DOM-CLUB"
            dom_conf = min(0.95, 0.45 + club[1] * 0.12)
            dom_hits = list(dict.fromkeys(list(club[2]) + list(dom_hits) + [tip]))
    arch, dom, arches, recon_notes = reconcile_match(
        kw_primary, dom_kw, arches, proposal_text=text
    )
    confidence = _confidence_after_reconcile(
        arch_conf,
        dom_conf,
        keyword_domain=dom_kw,
        final_domain=dom,
        recon_notes=recon_notes,
    )
    hits = list(dict.fromkeys(arch_hits_all + dom_hits + recon_notes))
    # 软超壳接题提示（不 reject，见 SOFT_OVERREACH）
    from app.bake.capabilities import scan_soft_out_of_mvp

    soft = scan_soft_out_of_mvp(text)
    if dom == "DOM-COURSE" and (
        "智能排课" in soft
        or any(
            k in (scored or "")
            for k in ("智能排课", "自动排课", "排课引擎", "排课系统", "教务排课")
        )
    ):
        tip = (
            "提示：开题拟选排课引擎 · 实包为选课占名额与冲突检测（无自动排课），接题须双显。"
        )
        if tip not in hits:
            hits.append(tip)
    if any(str(s).startswith("Redis") for s in soft) or re.search(
        r"(?i)\bredis\b", text or ""
    ):
        tip = (
            "提示：材料点名 Redis · 本包未接 Spring Session/缓存；"
            "接题双显「材料写了 / 实包未接」，禁止 README/论文假宣称已集成。"
        )
        if tip not in hits:
            hits.append(tip)
    warnings = match_warnings_from_hits(hits)
    return MatchResult(
        title=title,
        archetype=arch,
        domain=dom,
        confidence=confidence,
        hits=hits,
        text_excerpt=text[:2000],
        archetypes=arches,
        match_warnings=warnings,
        match_source="keyword",
        rationale="",
        alts=[],
        keyword_arch=kw_primary,
        keyword_domain=dom_kw,
    )


PASSWORD_HASH_MODES = frozenset({"none", "bcrypt", "md5", "sha256"})


def normalize_password_hash(mode: str | None) -> str:
    m = (mode or "none").strip().lower()
    if m in ("sha", "sha-256", "sha_256"):
        m = "sha256"
    return m if m in PASSWORD_HASH_MODES else "none"


def build_spec(
    title: str,
    archetype: str,
    domain: str,
    theme: str,
    llm_enabled: bool,
    match_mode: str,
    confidence: float,
    hits: list[str] | None = None,
    proposal: dict | None = None,
    password_hash: str = "none",
    archetypes: list[str] | None = None,
    match_meta: dict | None = None,
    chrome: str | None = None,
    layout: str | None = None,
    typeface: str | None = None,
    portal_home_style: str | None = None,
    content_surface_style: str | None = None,
    trade_surface_style: str | None = None,
    reserve_surface_style: str | None = None,
    borrow_surface_style: str | None = None,
    apply_surface_style: str | None = None,
    interact_surface_style: str | None = None,
    follow_surface_style: str | None = None,
    repair_surface_style: str | None = None,
    approve_surface_style: str | None = None,
    persistence: str | None = None,
    spine: str | None = None,
    spring_security: bool | None = None,
    ai_assistant: bool | None = None,
    match_path: dict | None = None,
) -> dict:
    from app.bake.domain_schema import attach_accept, build_domain_schema
    from app.bake.match_path_axes import match_path_override_scope, resolve_match_path
    from app.bake.staff_posts import roles_for_spec
    from app.bake.stack_scan import (
        normalize_ai_assistant,
        normalize_persistence,
        normalize_spine,
        normalize_spring_security,
    )

    dom = DOMAINS.get(domain, DOMAINS["DOM-GENERIC"])
    arch = ARCHETYPES.get(archetype, ARCHETYPES["ARCH-CRUD"])
    theme = normalize_theme(theme, domain)
    persistence = normalize_persistence(persistence)
    spine = normalize_spine(spine)
    spring_security = normalize_spring_security(spring_security)
    ai_assistant = normalize_ai_assistant(ai_assistant)
    seed = f"{title}|{domain}"
    auth_template = pick_auth_template(seed)
    auth_entry_mode = pick_auth_entry_mode(f"{seed}|entry")
    auth_role_widget = pick_auth_role_widget(f"{seed}|widget")
    chrome = resolve_or_pick(CHROME_STYLES, chrome, f"{seed}|chrome", "soft")
    layout = resolve_or_pick(LAYOUT_SHELLS, layout, f"{seed}|layout", "topbar")
    typeface = resolve_or_pick(TYPE_PAIRINGS, typeface, f"{seed}|type", "clean")
    portal_home = resolve_portal_home_style(domain, portal_home_style, seed)
    content_surface = resolve_content_surface_style(
        domain, content_surface_style, seed
    )
    trade_surface = resolve_trade_surface_style(domain, trade_surface_style, seed)
    reserve_surface = resolve_reserve_surface_style(
        domain, reserve_surface_style, seed
    )
    borrow_surface = resolve_borrow_surface_style(
        domain, borrow_surface_style, seed
    )
    apply_surface = resolve_apply_surface_style(
        domain, apply_surface_style, seed
    )
    interact_surface = resolve_interact_surface_style(
        domain, interact_surface_style, seed
    )
    follow_surface = resolve_follow_surface_style(
        domain, follow_surface_style, seed
    )
    repair_surface = resolve_repair_surface_style(
        domain, repair_surface_style, seed
    )
    approve_surface = resolve_approve_surface_style(
        domain, approve_surface_style, seed
    )
    # 资讯侧栏首页与登录/注册同一构图：强制 auth editorial
    if portal_home == "editorial":
        auth_template = "editorial"
    from app.bake.api_style import (
        api_style_labels,
        normalize_api_style,
        pick_api_style,
    )

    api_style = normalize_api_style(pick_api_style(seed))
    arches = list(archetypes or [archetype])
    proposal_text = ""
    if isinstance(proposal, dict):
        proposal_text = str(
            proposal.get("excerpt")
            or proposal.get("text")
            or proposal.get("summary")
            or proposal.get("background")
            or ""
        )
    elif isinstance(proposal, str):
        proposal_text = proposal
    if not proposal_text:
        proposal_text = title
    prev_path = match_path if isinstance(match_path, dict) else None
    path = resolve_match_path(
        domain,
        title,
        proposal_text,
        prev=prev_path,
    )
    # GENERIC 壳由 apply_generic_shell 一次组装（含岗位）；具名域在此建 schema
    with match_path_override_scope(domain, path.get("scene"), path.get("entry")):
        schema = (
            {}
            if domain == "DOM-GENERIC"
            else build_domain_schema(
                title,
                domain,
                archetype=archetype,
                archetypes=arches,
                proposal_text=proposal_text,
            )
        )
    spec = {
        "title": title,
        "archetype": archetype,
        "archetypes": arches,
        "archetype_label": arch["label"],
        "domain": domain,
        "domain_label": dom["label"],
        "industry": dom["label"],
        "theme": theme,
        "theme_label": THEMES.get(theme, theme),
        "chrome": chrome,
        "chrome_label": label_from_catalog(CHROME_STYLES, chrome),
        "layout": layout,
        "layout_label": label_from_catalog(LAYOUT_SHELLS, layout),
        "typeface": typeface,
        "typeface_label": label_from_catalog(TYPE_PAIRINGS, typeface),
        "portal_home_style": portal_home,
        "portal_home_style_label": label_from_catalog(PORTAL_HOME_STYLES, portal_home),
        "content_surface_style": content_surface,
        "content_surface_style_label": (
            label_from_catalog(CONTENT_SURFACE_STYLES, content_surface)
            if content_surface
            else ""
        ),
        "trade_surface_style": trade_surface,
        "trade_surface_style_label": (
            label_from_catalog(TRADE_SURFACE_STYLES, trade_surface)
            if trade_surface
            else ""
        ),
        "reserve_surface_style": reserve_surface,
        "reserve_surface_style_label": (
            label_from_catalog(RESERVE_SURFACE_STYLES, reserve_surface)
            if reserve_surface
            else ""
        ),
        "borrow_surface_style": borrow_surface,
        "borrow_surface_style_label": (
            label_from_catalog(BORROW_SURFACE_STYLES, borrow_surface)
            if borrow_surface
            else ""
        ),
        "apply_surface_style": apply_surface,
        "apply_surface_style_label": (
            label_from_catalog(APPLY_SURFACE_STYLES, apply_surface)
            if apply_surface
            else ""
        ),
        "interact_surface_style": interact_surface,
        "interact_surface_style_label": (
            label_from_catalog(INTERACT_SURFACE_STYLES, interact_surface)
            if interact_surface
            else ""
        ),
        "follow_surface_style": follow_surface,
        "follow_surface_style_label": (
            label_from_catalog(FOLLOW_SURFACE_STYLES, follow_surface)
            if follow_surface
            else ""
        ),
        "repair_surface_style": repair_surface,
        "repair_surface_style_label": (
            label_from_catalog(REPAIR_SURFACE_STYLES, repair_surface)
            if repair_surface
            else ""
        ),
        "approve_surface_style": approve_surface,
        "approve_surface_style_label": (
            label_from_catalog(APPROVE_SURFACE_STYLES, approve_surface)
            if approve_surface
            else ""
        ),
        "api_style": api_style,
        "api_style_label": api_style_labels(api_style),
        "auth_template": auth_template,
        "auth_template_label": label_from_catalog(AUTH_TEMPLATES, auth_template),
        "auth_entry_mode": auth_entry_mode,
        "auth_entry_mode_label": label_from_catalog(AUTH_ENTRY_MODES, auth_entry_mode),
        "auth_role_widget": auth_role_widget,
        "auth_role_widget_label": label_from_catalog(AUTH_ROLE_WIDGETS, auth_role_widget),
        "llm_enabled": llm_enabled,
        "password_hash": normalize_password_hash(password_hash),
        "spine": spine,
        "persistence": persistence,
        "persistence_label": (
            "Spring Data JPA（Hibernate）"
            if persistence == "jpa"
            else (
                "MyBatis + PageHelper"
                if persistence == "mybatis"
                else "Spring JDBC（JdbcTemplate）"
            )
        ),
        "spring_security": spring_security,
        "ai_assistant": ai_assistant,
        "addons": {
            "spring_security": spring_security,
            "ai_assistant": ai_assistant,
        },
        "match_mode": match_mode,
        "confidence": confidence,
        "hits": hits or [],
        "match_warnings": match_warnings_from_hits(hits),
        # 角色顺序跟领域清单，文案/补全跟 schema.roles（避免 Spec 漏子管）
        "roles": roles_for_spec(dom.get("roles") or [], schema),
        "entities": dom["entities"],
        "flows": dom["flows"],
        "baseline": list(BASELINE_TAGS),
        "out_of_mvp": dom["out_of_mvp"],
        "features": copy_features(dom["features"]),
        "gate": dom.get("gate") or {},
        "available_themes": themes_for_domain(domain),
        "schema": schema,
        "runtime": copy.deepcopy(dom.get("runtime") or {}),
    }
    if match_meta:
        spec["match_meta"] = match_meta
    if proposal:
        spec["proposal"] = proposal
    spec["match_path"] = path
    if domain == "DOM-GENERIC":
        from app.bake.archetype_shells import apply_generic_shell

        with match_path_override_scope(domain, path.get("scene"), path.get("entry")):
            spec = apply_generic_shell(spec, proposal_text=proposal_text)
    with match_path_override_scope(domain, path.get("scene"), path.get("entry")):
        return attach_accept(spec, proposal_text)
