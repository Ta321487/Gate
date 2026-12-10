"""Bake：门户轮播图（与登录 auth-hero 分套资产）。"""

from __future__ import annotations

import hashlib
import logging
import re
from pathlib import Path
from typing import Any

from app.bake.auth_hero import _FALLBACK_PHOTOS, build_query
from app.bake import unsplash_fetch as uf
from app.core.config import get_settings

log = logging.getLogger("gf.portal_banners")

# 兼容旧测 monkeypatch；实现落在 unsplash_fetch
_download = uf.download_image
_search_photo_urls = uf.search_photo_urls

# 默认抽几帧：过少轮播显得空；过多拖 bake / 占磁盘
PORTAL_BANNER_COUNT = 5

# 门户专用兜底图（与 auth_hero 列表错开；每域尽量多图，不足时再拼 GENERIC）
_PORTAL_FALLBACK: dict[str, list[str]] = {
    "DOM-LIBRARY": [
        "1524995997941-a1c2fe3ad0e4",
        "1497633762265-9d179a990aa6",
        "1519682337058-a94d519337bc",
        "1481627834876-b7833e8f5570",
        "1507842217343-583bb7270b66",
        "1521587760476-6c12a4b040da",
    ],
    "DOM-EQUIP": [
        "1581092918056-0c4c3acd3789",
        "1581092160562-40aa08e78837",
        "1576086213369-97a306d36557",
        "1581091226825-a6a2a5aee158",
        "1532094349884-543bc11b234d",
        "1497366216548-37526070297c",
    ],
    "DOM-ASSET": [
        "1553413077-190dd305871c",
        "1586528116311-ad8dd3c8310d",
        "1566576912321-884a322b5463",
        "1587295505552-e48d4365a2f8",
        "1497215728101-856f4ea42174",
        "1486406146926-c627a92ad1ab",
    ],

    "DOM-ATTEND": [
        "1556761179-b4dda1f7e3e8",
        "1521791138484-c2a0e5d94c05",
        "1600880292203-757bb62b4baf",
        "1551836022-d5d88e9218df",
        "1552664730-d307ca884978",
        "1522202176988-66273c2fd55f",
    ],
    "DOM-FUND": [
        "1523240795612-9a054b0db644",
        "1524178232363-1fb2b075b655",
        "1758270705518-b61b40527e76",
        "1541178735493-479c1a27ed24",
        "1556761179-b4dda1f7e3e8",
        "1486312338219-ce68d2c6f44d",
    ],
    "DOM-LABSAFE": [
        "1602052577122-f73b9710adba",
        "1646956141271-05281b4ef472",
        "1616996691748-3f5f78093ab0",
        "1618053448492-2b629c2c912c",
        "1669344319217-19810a5e3d3b",
        "1504384308090-c894fdcc538f",
    ],
    "DOM-RECRUIT": [
        "1523240795612-9a054b0db644",
        "1524178232363-1fb2b075b655",
        "1505373877841-8d25f7d46678",
        "1522202176988-66273c2fd55f",
        "1556761179-b4dda1f7e3e8",
        "1600880292203-757bb62b4baf",
    ],
    "DOM-DATING": [
        "1522202176988-66273c2fd55f",
        "1556761179-b4dda1f7e3e8",
        "1521791138484-c2a0e5d94c05",
        "1600880292203-757bb62b4baf",
        "1551836022-d5d88e9218df",
        "1552664730-d307ca884978",
    ],
    "DOM-MUTUAL-TUTOR": [
        "1523240795612-9a054b0db644",
        "1524178232363-1fb2b075b655",
        "1522202176988-66273c2fd55f",
        "1556761179-b4dda1f7e3e8",
        "1486312338219-ce68d2c6f44d",
        "1455390582262-044cdead135a",
    ],
    "DOM-MUTUAL-TOPIC": [
        "1524995997941-a1c2fe3ad0e4",
        "1486312338219-ce68d2c6f44d",
        "1509062522246-3755977927d7",
        "1523240795612-9a054b0db644",
        "1499750310102-2b4b9a5b1d8a",
        "1455390582262-044cdead135a",
    ],
    "DOM-MUTUAL-TEAM": [
        "1522202176988-66273c2fd55f",
        "1552664730-d307ca884978",
        "1521791138484-c2a0e5d94c05",
        "1600880292203-757bb62b4baf",
        "1551836022-d5d88e9218df",
        "1497366216548-37526070297c",
    ],
    "DOM-GRADE": [
        "1524995997941-a1c2fe3ad0e4",
        "1486312338219-ce68d2c6f44d",
        "1455390582262-044cdead135a",
        "1509062522246-3755977927d7",
        "1523240795612-9a054b0db644",
        "1499750310102-2b4b9a5b1d8a",
    ],
    "DOM-INTERN": [
        "1523240795612-9a054b0db644",
        "1522202176988-66273c2fd55f",
        "1552664730-d307ca884978",
        "1497366216548-37526070297c",
        "1486406146926-c627a92ad1ab",
        "1521791138484-c2a0e5d94c05",
    ],
    "DOM-PARCEL": [
        "1553413077-190dd305871c",
        "1566576912321-884a322b5463",
        "1586528116311-ad8dd3c8310d",
        "1587295505552-e48d4365a2f8",
        "1497215728101-856f4ea42174",
        "1441986300917-64674bd600d8",
    ],

    "DOM-CRM": [
        "1556761179-b4dda1f7e3e8",
        "1521791138484-c2a0e5d94c05",
        "1600880292203-757bb62b4baf",
        "1551836022-d5d88e9218df",
        "1552664730-d307ca884978",
        "1522202176988-66273c2fd55f",
    ],
    "DOM-EVENT": [
        "1551836022-d5d88e9218df",
        "1522202176988-66273c2fd55f",
        "1552664730-d307ca884978",
        "1556761179-b4dda1f7e3e8",
        "1521791138484-c2a0e5d94c05",
        "1600880292203-757bb62b4baf",
    ],
    "DOM-ACTIVITY": [
        "1523580494863-6f3031224c94",
        "1505373877841-8d25f7d46678",
        "1540575467063-178a50c2df87",
        "1529156069898-49953e39b1ac",
        "1517245386807-bb43f82c33c4",
        "1522071820081-009f0129c71c",
    ],
    "DOM-COURSE": [
        "1523240795612-9a054b0db644",
        "1509062522246-3755977927d7",
        "1524178232363-1fb2b075b655",
        "1486312338219-ce68d2c6f44d",
        "1455390582262-044cdead135a",
        "1499750310102-2b4b9a5b1d8a",
    ],
    "DOM-LOST": [
        "1497366811353-6870744d04b2",
        "1497366754035-f200968a6e72",
        "1529156069898-49953e39b1ac",
        "1486406146926-c627a92ad1ab",
        "1497366216548-37526070297c",
        "1497215728101-856f4ea42174",
    ],
    "DOM-SHOP": [
        "1441986300917-64674bd600d8",
        "1472851294608-062f824d29cc",
        "1556742049-0cfed4f6a45d",
        "1483985988106-5bed74ebaa38",
        "1497215728101-856f4ea42174",
        "1441984904996-e0b6ba687e04",
    ],
    "DOM-FOOD": [
        "1414235077428-338989a2e8c0",
        "1555939594-58d7cb561ad1",
        "1504674900247-0877df9cc836",
        "1517248135467-4c7edcad34c4",
        "1565299624946-b28f40a0ae38",
        "1559339352-11d035aa65de",
    ],
    "DOM-MEDIA": [
        "1626814026160-2237a95fc5a0",
        "1572188863110-46d457c9234d",
        "1716323373551-88465fb4d986",
        "1728724383030-5ac7f7a645d8",
        "1614239684991-44a6a38e152f",
        "1536440136628-849c17754e3d",
    ],
    "DOM-CINEMA": [
        "1668890094751-6986d0ca9dfc",
        "1739433437953-25af9fa13cf8",
        "1732029541807-1eede3bec4f3",
        "1760170437237-a3654545ab4c",
        "1791744661098-ef18fdf7d882",
        "1514525253161-7a46d19cd819",
    ],
    "DOM-MUSIC": [
        "1511379938547-c1f69419868d",
        "1514320291860-5e1ff1ff9c9a",
        "1493225457124-a3eb161ffa5f",
        "1514525253161-7a46d19cd819",
        "1470225620780-dbe8f1019dba",
        "1511379938546-c1fef3a1a8f0",
    ],
    "DOM-FORUM": [
        "1522071820081-009f0129c71c",
        "1552664730-d307ca884978",
        "1517245386807-bb43f82c33c4",
        "1516321318423-f06f85e504b3",
        "1522202176988-66273c2fd55f",
        "1529156069898-49953e39b1ac",
    ],
    "DOM-BLOG": [
        "1432821596592-e2c18b78144f",
        "1456327102063-fb1691c3f9a1",
        "1499750310102-2b4b9a5b1d8a",
        "1486312338219-ce68d2c6f44d",
        "1455390582262-044cdead135a",
        "1497215728101-856f4ea42174",
    ],

    # 以下与 auth_hero 错开顺序；图源均复用现网已有 Unsplash id
    "DOM-DORM": [
        "1497366216548-37526070297c",
        "1562774053-701939374585",
        "1541339907198-e08756dedf3f",
        "1498243691581-b145c3f54a5a",
        "1486406146926-c627a92ad1ab",
        "1529156069898-49953e39b1ac",
    ],
    "DOM-PROPERTY": [
        "1460317443168-6bc7e1a8e3b0",
        "1545324418-cc1a3fa10c00",
        "1486406146926-c627a92ad1ab",
        "1497215728101-856f4ea42174",
        "1497366811353-6870744d04b2",
        "1553413077-190dd305871c",
    ],
    "DOM-IT": [
        "1518770660439-4636190af475",
        "1558494949-ef010cbdcc31",
        "1451188502541-13943edb6acb",
        "1581091226825-a6a2a5aee158",
        "1532094349884-543bc11b234d",
        "1504384308090-c894fdcc538f",
    ],
    "DOM-HOSPITAL": [
        "1579684385127-1ef15d508118",
        "1519494026892-80bbd2d6fd0d",
        "1551836022-d5d88e9218df",
        "1522202176988-66273c2fd55f",
        "1556761179-b4dda1f7e3e8",
        "1521791138484-c2a0e5d94c05",
    ],
    "DOM-PARKING": [
        "1590674899484-d5640e854abe",
        "1506521780686-c9a7f9e1c3f7",
        "1553413077-190dd305871c",
        "1586528116311-ad8dd3c8310d",
        "1497215728101-856f4ea42174",
        "1486406146926-c627a92ad1ab",
    ],
    "DOM-MEETING": [
        "1431540015161-0bf868a2d407",
        "1497366216548-37526070297c",
        "1517245386807-bb43f82c33c4",
        "1556761179-b4dda1f7e3e8",
        "1522071820081-009f0129c71c",
        "1497366811353-6870744d04b2",
    ],
    "DOM-SALON": [
        "1522337660859-02fbefca4702",
        "1560066984-138dadb4c035",
        "1517245386807-bb43f82c33c4",
        "1529156069898-49953e39b1ac",
        "1552664730-d307ca884978",
        "1522202176988-66273c2fd55f",
    ],
    "DOM-HOTEL": [
        "1551882547-ff40c63fe5fa",
        "1566073771259-6a8506099945",
        "1497366216548-37526070297c",
        "1486406146926-c627a92ad1ab",
        "1497215728101-856f4ea42174",
        "1441986300917-64674bd600d8",
    ],
    "DOM-CARRENT": [
        "1492144534705-7e91d30b5d07",
        "1449968766-5ae1de75f3e0",
        "1486262715619-67fd91b2f62e",
        "1503373888890-c9df2c6ad4fa",
        "1511918969580-7d5d0d2d5f5b",
        "1552519507-da3b142bf880",
    ],
}

_DEFAULT_CAPTIONS = [
    {"title": "欢迎使用", "lead": "检索业务对象并提交申请。"},
    {"title": "使用须知", "lead": "请按流程申请，按时完结单据。"},
    {"title": "服务时间", "lead": "工作日开放办理，详见公告。"},
    {"title": "便捷办理", "lead": "在线提交、进度可查，少跑腿。"},
    {"title": "公告提醒", "lead": "重要变更与临时通知见公告栏。"},
]

# 第 2 帧起的办事句。只许当「没有本域轮播」时的最后兜底，禁止拿去给商城/点餐等凑满 5 帧。
_GOV_PAD_CAPTIONS = [dict(c) for c in _DEFAULT_CAPTIONS[1:]]
_GOV_PAD_LEADS = {c["lead"] for c in _GOV_PAD_CAPTIONS}


def shop_portal_banners(kind: str, *, notice_title: str = "") -> list[dict[str, str]]:
    """商城门户第 2 帧起的导语。第一帧「欢迎使用」由 authLead 另接。"""
    notice = (notice_title or "").strip() or (
        "农产活动" if kind == "farm" else "商城公告"
    )
    if kind == "farm":
        return [
            {"title": "当季农产品", "lead": "按产地、采摘时间与分类浏览水果、蔬菜和粮油，看清规格与库存。"},
            {"title": "加入购物车", "lead": "选好规格后加入购物车，确认收货地址再提交订单。"},
            {"title": "发货进度", "lead": "下单后在订单页查看确认、发货与签收进度。"},
            {"title": "售后说明", "lead": "收货后如需退换，在订单里提交售后并填写原因。"},
            {"title": notice, "lead": "产地活动与到货通知见公告栏。"},
        ]
    noun = {
        "print": "文印服务",
        "flowers": "鲜花",
        "errand": "代买项目",
        "points": "积分商品",
        "campus": "闲置商品",
    }.get(kind, "商品")
    return [
        {"title": f"浏览{noun}", "lead": f"按分类查看{noun}、价格与库存，再决定是否下单。"},
        {"title": "加入购物车", "lead": "选好后加入购物车，确认地址再提交订单。"},
        {"title": "订单进度", "lead": "下单后在订单页查看确认、发货与完成进度。"},
        {"title": "售后说明", "lead": "如需退换，在订单里提交售后并填写原因。"},
        {"title": notice, "lead": "活动与到货通知见公告栏。"},
    ]


def food_portal_banners(*, canteen: bool) -> list[dict[str, str]]:
    """点餐门户第 2 帧起。第一帧「欢迎使用」由 authLead 另接。"""
    if canteen:
        return [
            {"title": "今日菜品", "lead": "按窗口和分类选菜，看清单价与可售份数。"},
            {"title": "加入清单", "lead": "选好后加入清单，确认取餐方式再下单。"},
            {"title": "出餐进度", "lead": "下单后在订单页查看出餐与取餐进度。"},
            {"title": "取餐说明", "lead": "凭取餐码到对应窗口取餐。"},
            {"title": "食堂公告", "lead": "供餐时间与窗口调整见公告栏。"},
        ]
    return [
        {"title": "今日菜品", "lead": "按分类选菜，看清单价与可售份数。"},
        {"title": "加入清单", "lead": "选好后加入清单，确认堂食、自取或配送再下单。"},
        {"title": "出餐进度", "lead": "下单后在订单页查看出餐与配送进度。"},
        {"title": "订单说明", "lead": "未出餐前可在订单里取消。"},
        {"title": "门店公告", "lead": "供餐时间与临时调整见公告栏。"},
    ]


_WELCOME_TITLE = "欢迎使用"


def _is_welcome_title(title: str) -> bool:
    t = (title or "").strip()
    return t == _WELCOME_TITLE or t.startswith("欢迎")


def _welcome_lead(schema: dict[str, Any]) -> str:
    from app.bake.domain_schema import ui_copy_polluted

    labels = schema.get("labels") or {}
    for key in ("portalBannerWelcomeLead", "portalBannerLead", "authLead"):
        raw = labels.get(key)
        if not raw:
            continue
        text = str(raw).strip()
        # 开题合并前缀 / 开题报告套话不能上轮播
        if ui_copy_polluted(text):
            continue
        for sep in ("。", "；", ";", "\n"):
            if sep in text:
                head = text.split(sep, 1)[0].strip()
                if head and not ui_copy_polluted(head):
                    return head + ("。" if sep == "。" else "。")
        return text if text.endswith("。") else text + "。"
    return _DEFAULT_CAPTIONS[0]["lead"]


def _ensure_welcome_first(
    captions: list[dict[str, str]], schema: dict[str, Any] | None
) -> list[dict[str, str]]:
    """各域轮播第一帧固定「欢迎使用」，领域句从第二帧起。"""
    from app.bake.domain_schema import ui_copy_polluted

    schema = schema or {}
    welcome = {"title": _WELCOME_TITLE, "lead": _welcome_lead(schema)}
    rest: list[dict[str, str]] = []
    for cap in captions:
        title = str(cap.get("title") or "").strip()
        lead = str(cap.get("lead") or "").strip()
        if ui_copy_polluted(lead):
            lead = ""
        if _is_welcome_title(title):
            if not welcome.get("lead") or welcome["lead"] == _DEFAULT_CAPTIONS[0]["lead"]:
                if lead:
                    welcome["lead"] = lead
            continue
        rest.append({"title": title or "通知", "lead": lead})
    return [welcome, *rest]


def domain_wants_portal_banners(domain: str) -> bool:
    from app.bake.catalog import DOMAINS

    dom = DOMAINS.get(domain) or {}
    if dom.get("portal_banners"):
        return True
    runtime = dom.get("runtime") or {}
    return bool(runtime.get("portal_banners"))


def _caption_seeds(
    schema: dict[str, Any] | None,
    *,
    domain: str = "",
    catalog_kind: str = "",
) -> list[dict[str, str]]:
    from app.bake.domain_schema import ui_copy_polluted

    schema = schema or {}
    banners = schema.get("portalBanners")
    if isinstance(banners, list) and banners:
        out = []
        for b in banners:
            if not isinstance(b, dict):
                continue
            title = str(b.get("title") or "").strip()
            lead = str(b.get("lead") or "").strip()
            if ui_copy_polluted(lead):
                lead = ""
            if title or lead:
                out.append({"title": title or "通知", "lead": lead})
        if out:
            return _ensure_welcome_first(out, schema)
    dom = (domain or str(schema.get("domain") or "")).strip()
    if dom == "DOM-SHOP":
        kind = (catalog_kind or str(schema.get("shopCatalogKind") or "")).strip()
        if not kind:
            from app.bake.scene_scan import shop_product_kind

            kind = shop_product_kind(str(schema.get("title") or ""), "")
        return _ensure_welcome_first(
            shop_portal_banners(kind),
            schema,
        )
    if dom == "DOM-FOOD":
        from app.bake.scene_scan import food_product_kind

        canteen = food_product_kind(str(schema.get("title") or ""), "") == "canteen"
        return _ensure_welcome_first(
            food_portal_banners(canteen=canteen),
            schema,
        )
    labels = schema.get("labels") or {}
    lead0 = str(labels.get("portalBannerLead") or "").strip()
    if ui_copy_polluted(lead0):
        lead0 = ""
    if lead0:
        return _ensure_welcome_first(
            [
                {
                    "title": str(labels.get("portalBannerTitle") or _WELCOME_TITLE),
                    "lead": lead0,
                }
            ],
            schema,
        )
    return _ensure_welcome_first([], schema)


def _expand_captions(
    captions: list[dict[str, str]],
    count: int,
    *,
    domain: str = "",
    catalog_kind: str = "",
) -> list[dict[str, str]]:
    """不足 count 时只补本域自己的句，不用办事兜底凑满。"""
    if not captions:
        if domain == "DOM-SHOP":
            captions = shop_portal_banners(catalog_kind or "retail")
        elif domain == "DOM-FOOD":
            captions = food_portal_banners(canteen=False)
        else:
            captions = [dict(_DEFAULT_CAPTIONS[0])]
    out = [dict(c) for c in captions]
    seen = {(c["title"], c["lead"]) for c in out}
    if domain == "DOM-SHOP":
        pads = shop_portal_banners(catalog_kind or "retail")
    elif domain == "DOM-FOOD":
        pads = food_portal_banners(canteen=False)
    else:
        pads = [c for c in captions if c.get("lead") not in _GOV_PAD_LEADS]
    for pad in pads:
        if len(out) >= count:
            break
        key = (pad["title"], pad["lead"])
        if key in seen:
            continue
        seen.add(key)
        out.append(dict(pad))
    # 仍不足则停止在已有条数（宁可少帧，也不复用同文案硬凑）
    return out[:count]


def _photo_pool(domain: str, catalog_kind: str = "") -> list[str]:
    """本域（+ 商城专皮）兜底图池；禁止拼其它 DOM 图源，避免门户串台。

    张数不够时由 fetch 侧 Unsplash 检索（跟本域 query）与本地氛围图补齐，
    绝不用图书馆题去抽食堂/影院图凑数。
    """
    from app.bake.auth_hero import _SHOP_KIND_FALLBACK, _normalize_shop_kind

    seen: set[str] = set()
    out: list[str] = []

    def add_all(ids: list[str] | None) -> None:
        for pid in ids or []:
            if not isinstance(pid, str):
                continue
            p = pid.strip()
            if not p or p in seen:
                continue
            seen.add(p)
            out.append(p)

    kind = _normalize_shop_kind(catalog_kind)
    # 商城专皮：只用本皮池；无专池不退回「全厂图库」
    if domain == "DOM-SHOP" and kind in _SHOP_KIND_FALLBACK:
        add_all(_SHOP_KIND_FALLBACK.get(kind))
        return out

    add_all(_PORTAL_FALLBACK.get(domain))
    add_all(_FALLBACK_PHOTOS.get(domain))

    # 通用零售：剔除专皮独占 id，避免农产图进鞋服卖场脸面
    if domain == "DOM-SHOP":
        banned: set[str] = set()
        for ids in _SHOP_KIND_FALLBACK.values():
            banned.update(str(x).strip() for x in (ids or []) if x)
        out = [p for p in out if p not in banned]
    return out


def _pick_portal_ids(
    domain: str,
    theme: str,
    count: int = PORTAL_BANNER_COUNT,
    catalog_kind: str = "",
) -> list[str]:
    from app.bake.auth_hero import _normalize_shop_kind

    kind = _normalize_shop_kind(catalog_kind)
    photos = _photo_pool(domain, catalog_kind=kind)
    if not photos:
        return []
    h = int(
        hashlib.md5(f"portal|{domain}|{theme}|{kind or '-'}".encode()).hexdigest()[:8],
        16,
    )
    start = h % len(photos)
    rotated = photos[start:] + photos[:start]
    # 只取不重复的前 count 张（池多大就多少，绝不 modulo 复用同一 id）
    return rotated[: min(count, len(rotated))]


def _download_portal_photo(pid: str, dest: Path, *, timeout: float = 4.0) -> bool:
    return _download(
        uf.direct_photo_url(pid, width=1800, height=720),
        dest,
        timeout=timeout,
    )


def _content_md5(path: Path) -> str:
    try:
        return hashlib.md5(path.read_bytes()).hexdigest()
    except OSError:
        return ""


def fetch_portal_banners(
    workspace: Path,
    domain: str,
    theme: str,
    schema: dict[str, Any] | None = None,
    count: int = PORTAL_BANNER_COUNT,
    catalog_kind: str = "",
    bake_salt: str = "",
) -> list[dict[str, str]]:
    """写入 public/portal-banners/{n}.jpg；失败不抛。网络慢时尽快跳过。"""
    if not domain_wants_portal_banners(domain):
        return []

    count = max(3, min(int(count or PORTAL_BANNER_COUNT), 8))
    settings = get_settings()
    public = workspace / "frontend" / "public" / "portal-banners"
    public.mkdir(parents=True, exist_ok=True)

    # 清掉旧轮播，避免残留 1.jpg/3.jpg 缺号或旧重复图
    for old in public.glob("*.jpg"):
        try:
            old.unlink()
        except OSError:
            pass

    from app.bake.auth_hero import _normalize_shop_kind

    kind = _normalize_shop_kind(catalog_kind)
    salt = (bake_salt or Path(workspace).name or "").strip() or "-"
    captions = _expand_captions(
        _caption_seeds(schema, domain=domain, catalog_kind=kind),
        count,
        domain=domain,
        catalog_kind=kind,
    )
    # 多备几张，失败可换；池已按域/货皮隔离，不会串邻域图
    candidates = _pick_portal_ids(
        domain, theme, max(count * 2, 12), catalog_kind=kind
    )
    # 农产等货皮跟 auth 同查询，避免门户也落成鞋服卖场
    query = build_query(domain, theme, catalog_kind=kind) + " wide interior"
    key = (getattr(settings, "unsplash_access_key", None) or "").strip()
    search_page = 1 + (int(uf.cache_key_hash(salt, domain, kind or "-", "portal")[:4], 16) % 5)

    slides: list[dict[str, str]] = []
    used_hashes: set[str] = set()
    net_fail = 0

    def _try_slot_from_cache_or_net(
        *,
        cache_name: str,
        fetch,
    ) -> bool:
        """命中本机缓存或短窗拉取；成功追加一张 slide。fetch(dest)->bool。"""
        nonlocal net_fail
        if len(slides) >= count or len(slides) >= len(captions):
            return False
        slot = len(slides) + 1
        dest = public / f"{slot}.jpg"
        cache_path = uf.cache_file(
            "portal-banners", cache_name, cache_dir=settings.cache_dir
        )
        ok = uf.cache_read(cache_path, dest)
        if not ok:
            if net_fail >= 4:
                log.warning("portal banner network aborted after failures (%s)", domain)
                return False
            ok = bool(fetch(dest))
            if ok and dest.is_file():
                uf.cache_write(cache_path, dest)
            else:
                net_fail += 1
                dest.unlink(missing_ok=True)
                return True  # 继续尝试下一候选
        if not ok or not dest.is_file() or dest.stat().st_size < uf.MIN_IMAGE_BYTES:
            dest.unlink(missing_ok=True)
            return True
        digest = _content_md5(dest)
        if not digest or digest in used_hashes:
            dest.unlink(missing_ok=True)
            log.warning("portal banner skip duplicate image for %s", domain)
            return True
        used_hashes.add(digest)
        cap = captions[len(slides)]
        slides.append({
            "src": f"/portal-banners/{slot}.jpg",
            "title": cap["title"],
            "lead": cap["lead"],
        })
        return True

    # 有 Key：先批量检索（bake_salt 换页），按结果逐张下载（每帧不同图）
    api_urls: list[str] = []
    if key:
        api_urls = _search_photo_urls(
            query, key, limit=max(count + 3, 8), page=search_page, timeout=8.0
        )
        if not api_urls:
            log.warning("portal banners unsplash search empty for %s", domain)

    kind_tag = f"{kind}-" if kind else ""
    for img_url in api_urls:
        if len(slides) >= count or len(slides) >= len(captions):
            break
        if net_fail >= 4:
            break
        ck = uf.cache_key_hash(
            "portal-api", domain, theme, kind or "-", salt, img_url
        )
        _try_slot_from_cache_or_net(
            cache_name=f"{domain}-{kind_tag}{ck}.jpg",
            fetch=lambda dest, u=img_url: _download(u, dest, timeout=4.0),
        )

    # 不足再用固定 photo id 补齐（仍去重；id 已按域/货皮过滤）
    for pid in candidates:
        if len(slides) >= count or len(slides) >= len(captions):
            break
        if net_fail >= 4:
            break
        ck = uf.cache_key_hash("portal", domain, theme, kind or "-", pid)
        _try_slot_from_cache_or_net(
            cache_name=f"{domain}-{kind_tag}{ck}.jpg",
            fetch=lambda dest, p=pid: _download_portal_photo(p, dest, timeout=4.0),
        )

    # 外网不足：按 themes.css 色板本地补齐（同域不同 slot 构图有差，配色跟 theme）
    filled_local = 0
    if len(slides) < count and len(slides) < len(captions):
        from app.bake.local_atmosphere import write_local_atmosphere_cached

        local_cache = settings.cache_dir / "local-atmosphere"
        while len(slides) < count and len(slides) < len(captions):
            slot = len(slides) + 1
            dest = public / f"{slot}.jpg"
            if not write_local_atmosphere_cached(
                dest,
                domain=domain,
                theme=theme,
                kind="portal",
                slot=slot,
                cache_dir=local_cache,
            ):
                log.warning("portal banner local fill failed at slot %s (%s)", slot, domain)
                break
            digest = _content_md5(dest)
            if not digest or digest in used_hashes:
                if not write_local_atmosphere_cached(
                    dest,
                    domain=domain,
                    theme=theme,
                    kind="portal",
                    slot=slot + 100,
                    cache_dir=local_cache,
                ):
                    break
                digest = _content_md5(dest)
                if not digest or digest in used_hashes:
                    dest.unlink(missing_ok=True)
                    break
            used_hashes.add(digest)
            filled_local += 1
            cap = captions[len(slides)]
            slides.append({
                "src": f"/portal-banners/{slot}.jpg",
                "title": cap["title"],
                "lead": cap["lead"],
            })

    log.info(
        "portal banners: %s × %s (unique)%s%s",
        domain,
        len(slides),
        " · api" if api_urls else "",
        f" · local×{filled_local}" if filled_local else "",
    )
    return slides


def portal_banners_from_workspace(
    workspace: Path, schema: dict[str, Any] | None = None
) -> list[dict[str, str]]:
    public = workspace / "frontend" / "public" / "portal-banners"
    if not public.is_dir():
        return []
    dom = str((schema or {}).get("domain") or "")
    captions = _expand_captions(
        _caption_seeds(schema, domain=dom),
        PORTAL_BANNER_COUNT,
        domain=dom,
    )
    slides: list[dict[str, str]] = []
    used_hashes: set[str] = set()
    for i in range(1, 9):
        if len(slides) >= len(captions):
            break
        path = public / f"{i}.jpg"
        if not path.is_file() or path.stat().st_size < 2000:
            continue
        digest = _content_md5(path)
        if not digest or digest in used_hashes:
            continue
        used_hashes.add(digest)
        cap = captions[len(slides)]
        slides.append({
            "src": f"/portal-banners/{i}.jpg",
            "title": cap["title"],
            "lead": cap["lead"],
        })
    return slides


_SYS_BANNER_INSERT_RE = re.compile(
    r"INSERT\s+INTO\s+sys_banner\b[\s\S]*?;\s*",
    flags=re.IGNORECASE,
)

_WELCOME_FALLBACK_SEED = (
    "INSERT INTO sys_banner (slot, title, lead_text, image_url, link_url, sort_order, enabled)\n"
    "SELECT 'home', '欢迎使用', '系统已就绪，可开始浏览业务入口。', '', '/notices', 0, 1 FROM DUAL\n"
    "WHERE NOT EXISTS (SELECT 1 FROM sys_banner WHERE slot='home' AND title='欢迎使用');\n"
)


def _sql_quote(value: str) -> str:
    return "'" + str(value or "").replace("\\", "\\\\").replace("'", "''") + "'"


def render_sys_banner_seed_sql(banners: list[dict[str, Any]] | None) -> str:
    """把门户轮播帧写成 sys_banner 种子（与管理端同源）。无帧时回退欢迎条。"""
    rows: list[dict[str, Any]] = []
    for b in banners or []:
        if not isinstance(b, dict):
            continue
        title = str(b.get("title") or "").strip()
        lead = str(b.get("lead") or "").strip()
        src = str(b.get("src") or b.get("imageUrl") or b.get("image_url") or "").strip()
        link = str(b.get("linkUrl") or b.get("href") or b.get("link_url") or "").strip()
        if not (title or src):
            continue
        rows.append(
            {
                "title": title or "通知",
                "lead": lead,
                "src": src,
                "link": link,
            }
        )
    if not rows:
        return _WELCOME_FALLBACK_SEED
    lines: list[str] = [
        "-- 门户轮播种子：与 frontend/public/portal-banners 及管理端广告位同源",
    ]
    has_image = any(str(r.get("src") or "").strip() for r in rows)
    if has_image:
        # 有真图帧时关掉空图「欢迎使用」，避免首页轮播只剩无图文案底
        lines.append(
            "UPDATE sys_banner SET enabled=0 "
            "WHERE slot='home' AND (image_url IS NULL OR TRIM(image_url)='');"
        )
    for i, row in enumerate(rows):
        title_q = _sql_quote(row["title"])
        lead_q = _sql_quote(row["lead"])
        src_q = _sql_quote(row["src"])
        link_q = _sql_quote(row["link"])
        # 有图按 image_url 幂等；无图按 title（兼容欢迎条）
        if row["src"]:
            exists = (
                f"SELECT 1 FROM sys_banner WHERE slot='home' AND image_url={src_q}"
            )
        else:
            exists = (
                f"SELECT 1 FROM sys_banner WHERE slot='home' AND title={title_q}"
            )
        lines.append(
            "INSERT INTO sys_banner (slot, title, lead_text, image_url, link_url, sort_order, enabled)\n"
            f"SELECT 'home', {title_q}, {lead_q}, {src_q}, {link_q}, {i}, 1 FROM DUAL\n"
            f"WHERE NOT EXISTS ({exists});"
        )
    return "\n".join(lines) + "\n"


def inject_portal_banner_seeds(sql: str, banners: list[dict[str, Any]] | None) -> str:
    """替换 schema.sql 里已有的 sys_banner INSERT，写入门户帧（或欢迎兜底）。"""
    text = sql or ""
    text = _SYS_BANNER_INSERT_RE.sub("", text)
    seed = render_sys_banner_seed_sql(banners)
    marker = "CREATE TABLE IF NOT EXISTS sys_banner"
    idx = text.lower().find(marker.lower())
    if idx < 0:
        return text.rstrip() + "\n\n" + seed
    # 插在 sys_banner 建表语句之后
    semi = text.find(";", idx)
    if semi < 0:
        return text.rstrip() + "\n\n" + seed
    return text[: semi + 1] + "\n\n" + seed + text[semi + 1 :]


def restamp_gov_portal_captions(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """已出包若轮播仍是办事兜底四句，收口时换成该域自己的导语。

    只替换这四句的标题和导语，不动欢迎帧与图片路径。各域都走，不限商城。
    """
    spec = spec if isinstance(spec, dict) else {}
    schema = dict(spec.get("schema") or {}) if isinstance(spec.get("schema"), dict) else {}
    domain = str(spec.get("domain") or schema.get("domain") or "").strip()
    if not domain:
        return []
    title = str(spec.get("title") or schema.get("title") or "")
    body = str(spec.get("proposal_text") or spec.get("proposal") or "")
    schema.setdefault("domain", domain)
    schema.setdefault("title", title)
    raw_banners = schema.get("portalBanners")
    if isinstance(raw_banners, list):
        schema["portalBanners"] = [
            b
            for b in raw_banners
            if isinstance(b, dict) and str(b.get("lead") or "") not in _GOV_PAD_LEADS
        ]
    kind = ""
    if domain == "DOM-SHOP":
        from app.bake.scene_scan import shop_product_kind

        kind = shop_product_kind(title, body)
    seeded = _caption_seeds(schema, domain=domain, catalog_kind=kind)
    caps = [
        c
        for c in seeded
        if str(c.get("lead") or "") not in _GOV_PAD_LEADS
        and not _is_welcome_title(str(c.get("title") or ""))
    ]
    if len(caps) < len(_GOV_PAD_CAPTIONS):
        return []
    notes: list[str] = []
    targets = (
        workspace / "frontend" / "src" / "appDelivered.js",
        workspace / "sql" / "schema.sql",
        workspace / "domain.schema.json",
        workspace / "frontend" / "public" / "domain.schema.json",
    )
    for path in targets:
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        if not any(old["lead"] in text for old in _GOV_PAD_CAPTIONS):
            continue
        new = text
        for old, cap in zip(_GOV_PAD_CAPTIONS, caps):
            new = new.replace(old["lead"], cap["lead"])
            new = new.replace(old["title"], cap["title"])
        if new == text:
            continue
        path.write_text(new, encoding="utf-8")
        notes.append(path.relative_to(workspace).as_posix())
    return notes


def restamp_shop_gov_portal_captions(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """兼容旧名。各域都收。"""
    return restamp_gov_portal_captions(workspace, spec)
