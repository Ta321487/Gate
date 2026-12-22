"""演示封面 / 种子上传物：SQL 写 cover_url，工作区落真实文件，全域统一。

策略：
1. 档案主表若有 cover_url，空封面按 id 轮转到 /uploads/demo/cover-NN.jpg
2. schema.sql 里出现的 /uploads/** 路径，出包时生成对应占位文件（jpg/png/pdf）
3. cover-NN.jpg 优先 Unsplash 实图（本机缓存 → 直链），失败再本地氛围图
禁止再出现「库里有 URL、磁盘无文件」导致详情轮播「加载失败」。
"""

from __future__ import annotations

import hashlib
import logging
import re
import zlib
from pathlib import Path

log = logging.getLogger("gf.demo_covers")

# 封面池加厚，减少货架「连连看」撞脸（仍按 id 取模；超大目录另走 item- 专图）
COVER_COUNT = 24
COVER_URL_PREFIX = "/uploads/demo/cover-"

_UPLOAD_REF_RE = re.compile(
    r"/uploads/([A-Za-z0-9_./-]+\.(?:jpe?g|png|gif|webp|pdf))",
    re.IGNORECASE,
)
_IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
# cover- 池图；item-/show- 按行 id 专图（一场一图，减连连看）
_COVER_NAME_RE = re.compile(
    r"^demo/(?:cover|item|show)-\d{2}\.jpe?g$", re.IGNORECASE
)

# 最小合法 PDF（论坛附件等）
_MIN_PDF = b"""%PDF-1.1
1 0 obj<< /Type /Catalog /Pages 2 0 R >>endobj
2 0 obj<< /Type /Pages /Kids [3 0 R] /Count 1 >>endobj
3 0 obj<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Contents 4 0 R >>endobj
4 0 obj<< /Length 44 >>stream
BT /F1 12 Tf 40 100 Td (demo) Tj ET
endstream
endobj
xref
0 5
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000214 00000 n 
trailer<< /Size 5 /Root 1 0 R >>
startxref
307
%%EOF
"""


def cover_url_for_index(index: int) -> str:
    """1-based cover path：cover-01.jpg … cover-NN.jpg。"""
    n = ((int(index) - 1) % COVER_COUNT) + 1
    return f"{COVER_URL_PREFIX}{n:02d}.jpg"


def demo_cover_urls() -> list[str]:
    return [cover_url_for_index(i) for i in range(1, COVER_COUNT + 1)]


def _table_has_cover_url(sql: str, table: str) -> bool:
    if not table or not _IDENT_RE.match(table):
        return False
    m = re.search(
        rf"CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+`?{re.escape(table)}`?\s*\((.*?)\)\s*;",
        sql or "",
        re.IGNORECASE | re.DOTALL,
    )
    if not m:
        return False
    return bool(re.search(r"\bcover_url\b", m.group(1), re.IGNORECASE))


def ensure_demo_cover_urls_sql(sql: str, *, item_table: str | None) -> str:
    """档案主表空封面按 id 补 /uploads/demo/item-NN.jpg（一场一图；幂等）。"""
    text = sql or ""
    table = (item_table or "").strip()
    if not _table_has_cover_url(text, table):
        return text
    marker = f"-- 空封面时补默认图（{table}）"
    if marker in text and "CONCAT('/uploads/demo/item-'" in text:
        return text
    if marker in text:
        # 旧版 ELT(cover-01..N) 升为按 id 专图
        text = re.sub(
            rf"\n{re.escape(marker)}\nUPDATE `{re.escape(table)}` SET cover_url = ELT[\s\S]*?"
            rf"WHERE cover_url IS NULL OR TRIM\(cover_url\) = '';\n?",
            "\n",
            text,
            count=1,
            flags=re.IGNORECASE,
        )
    block = (
        f"\n{marker}\n"
        f"UPDATE `{table}` SET cover_url = CONCAT('/uploads/demo/item-', "
        f"LPAD(CAST(GREATEST(id, 1) AS CHAR), 2, '0'), '.jpg')\n"
        f"WHERE cover_url IS NULL OR TRIM(cover_url) = '';\n"
    )
    return text.rstrip() + "\n" + block


def collect_upload_refs(sql: str) -> list[str]:
    """schema.sql 中引用的 /uploads/ 相对路径（去重保序）。"""
    seen: set[str] = set()
    out: list[str] = []
    for m in _UPLOAD_REF_RE.finditer(sql or ""):
        rel = m.group(1).replace("\\", "/").lstrip("/")
        if ".." in rel or rel in seen:
            continue
        seen.add(rel)
        out.append(rel)
    for u in demo_cover_urls():
        rel = u[len("/uploads/") :]
        if rel not in seen:
            seen.add(rel)
            out.append(rel)
    # 按 id 专图：种子 CONCAT / 显式 show-NN 都要落盘
    for i in range(1, 33):
        for prefix in ("demo/item-", "demo/show-"):
            rel = f"{prefix}{i:02d}.jpg"
            if rel not in seen:
                seen.add(rel)
                out.append(rel)
    return out


def _solid_png(rgb: tuple[int, int, int], w: int = 32, h: int = 24) -> bytes:
    r, g, b = rgb
    raw = b"".join(b"\x00" + bytes([r, g, b]) * w for _ in range(h))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            len(data).to_bytes(4, "big")
            + tag
            + data
            + zlib.crc32(tag + data).to_bytes(4, "big")
        )

    ihdr = (
        w.to_bytes(4, "big")
        + h.to_bytes(4, "big")
        + b"\x08\x02\x00\x00\x00"
    )
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )


def _is_demo_cover_rel(rel: str) -> bool:
    return bool(_COVER_NAME_RE.match((rel or "").replace("\\", "/")))


# 封面亲缘域：只借同场景图，禁止「票务挂农产/办公」串台。
# 影院选座 ≠ 点播片库 ≠ 音乐：三者互不借用，避免脸面串台。
_COVER_AFFINITY: dict[str, tuple[str, ...]] = {
    "DOM-CINEMA": ("DOM-CINEMA",),
    "DOM-MEDIA": ("DOM-MEDIA",),
    "DOM-MUSIC": ("DOM-MUSIC",),
    "DOM-SHOP": ("DOM-SHOP",),
    "DOM-FOOD": ("DOM-FOOD", "DOM-SHOP"),
    "DOM-LIBRARY": ("DOM-LIBRARY", "DOM-DOCLIB", "DOM-BLOG"),
    "DOM-DOCLIB": ("DOM-DOCLIB", "DOM-LIBRARY", "DOM-BLOG"),
    "DOM-HOTEL": ("DOM-HOTEL", "DOM-MEETING"),
    "DOM-MEETING": ("DOM-MEETING", "DOM-HOTEL"),
    "DOM-EVENT": ("DOM-EVENT", "DOM-ACTIVITY"),
    "DOM-ACTIVITY": ("DOM-ACTIVITY", "DOM-EVENT"),
}


def cover_affinity_domains(domain: str) -> tuple[str, ...]:
    dom = (domain or "DOM-GENERIC").strip() or "DOM-GENERIC"
    return _COVER_AFFINITY.get(dom, (dom, "DOM-GENERIC"))


def _shop_exclusive_cover_kinds() -> frozenset[str]:
    """商城专皮集合：彼此图池互斥（有专池的 + 零售细分登记表）。"""
    from app.bake.auth_hero import _SHOP_KIND_AUTH_QUERY, _SHOP_KIND_FALLBACK
    from app.bake.shop_retail_niches import all_retail_niche_packs

    kinds = set(_SHOP_KIND_AUTH_QUERY) | set(_SHOP_KIND_FALLBACK)
    kinds.update(p.id for p in all_retail_niche_packs())
    kinds.discard("retail")
    return frozenset(k for k in kinds if k)


def _shop_kind_photo_ids(kind: str) -> list[str]:
    from app.bake.auth_hero import _SHOP_KIND_FALLBACK

    out: list[str] = []
    seen: set[str] = set()
    for pid in _SHOP_KIND_FALLBACK.get(kind) or []:
        p = str(pid or "").strip()
        if not p or p in seen:
            continue
        seen.add(p)
        out.append(p)
    return out


def _all_exclusive_kind_photo_ids() -> set[str]:
    banned: set[str] = set()
    for kind in _shop_exclusive_cover_kinds():
        banned.update(_shop_kind_photo_ids(kind))
    return banned


def _cover_photo_ids(domain: str, catalog_kind: str = "") -> list[str]:
    """封面 Unsplash id：域亲缘 + 商城货皮互斥（专皮只取本皮，绝不借邻皮）。"""
    from app.bake.auth_hero import _FALLBACK_PHOTOS, _normalize_shop_kind
    from app.bake.portal_banners import _PORTAL_FALLBACK

    kind = _normalize_shop_kind(catalog_kind)
    exclusive = _shop_exclusive_cover_kinds()
    if (domain or "").strip() == "DOM-SHOP" and kind in exclusive:
        # 专皮：只用本皮池；无池则空（走氛围图），禁止退回 DOM-SHOP 大池串台
        return _shop_kind_photo_ids(kind)

    seen: set[str] = set()
    out: list[str] = []
    for d in cover_affinity_domains(domain):
        for src in (_PORTAL_FALLBACK.get(d), _FALLBACK_PHOTOS.get(d)):
            for pid in src or []:
                p = str(pid or "").strip()
                if not p or p in seen:
                    continue
                seen.add(p)
                out.append(p)
    if (domain or "").strip() == "DOM-SHOP":
        banned = _all_exclusive_kind_photo_ids()
        out = [p for p in out if p not in banned]
    return out


def cover_search_query(
    domain: str,
    catalog_kind: str = "",
    *,
    title: str = "",
) -> str:
    """封面检索句：域/货皮底词 + 种子标题。换开题只换 SQL 标题，不堆题材词表。"""
    from app.bake.auth_hero import (
        _SHOP_KIND_AUTH_QUERY,
        _normalize_shop_kind,
        auth_hero_query_for,
        build_query,
    )

    tip = str(title or "").strip()
    kind = _normalize_shop_kind(catalog_kind)
    if (domain or "").strip() == "DOM-SHOP" and kind in _SHOP_KIND_AUTH_QUERY:
        base = f"{_SHOP_KIND_AUTH_QUERY[kind]} product catalog photo"
    else:
        base = build_query(domain or "DOM-GENERIC", "", catalog_kind=kind) or auth_hero_query_for(
            domain or "DOM-GENERIC"
        )
    if tip:
        return f"{base} {tip}".strip()
    return base


def _bake_page_and_pick(bake_salt: str, slot: int, title: str = "") -> tuple[int, int]:
    """同题多次 bake 不同页/位；同一包内不同槽也不撞。"""
    h = zlib.crc32(f"{bake_salt}|{slot}|{title}".encode("utf-8")) & 0xFFFFFFFF
    page = 1 + (h % 5)  # Unsplash search page 1..5
    pick = h % 8
    return page, pick


def _slot_from_demo_rel(rel: str) -> int | None:
    """demo/item-05.jpg → 5（1-based）；对不上时 None。"""
    m = re.match(
        r"^demo/(?:cover|item|show)-(\d{2})\.jpe?g$",
        (rel or "").replace("\\", "/"),
        re.IGNORECASE,
    )
    return int(m.group(1)) if m else None


def _product_id_titles_from_sql(sql: str) -> dict[int, str]:
    """凡 INSERT 列以 id, title 开头的种子，抽 id→title（不绑表名，换开题跟表走）。"""
    out: dict[int, str] = {}
    for block in re.finditer(
        r"INSERT\s+IGNORE\s+INTO\s+`?\w+`?\s*\(\s*`?id`?\s*,\s*`?title`?\s*,[^)]*\)\s*VALUES\s*([\s\S]*?);",
        sql or "",
        re.IGNORECASE,
    ):
        body = block.group(1)
        # 只吃行首 (id, 'title' …)，避开 TIMESTAMP(CONCAT(…)) 嵌套括号
        for row in re.finditer(
            r"\(\s*(\d+)\s*,\s*'((?:[^'\\]|\\'|'')*)'",
            body,
        ):
            pid = int(row.group(1))
            title = row.group(2).replace("\\'", "'").replace("''", "'")
            if title:
                out[pid] = title
    return out


def _pick_cover_photo_id(
    domain: str,
    slot: int,
    catalog_kind: str = "",
    *,
    title: str = "",
    bake_salt: str = "",
) -> str | None:
    """薄兜底 id 轮换；主路径应走 Search。bake_salt 让多次出包不落同一张。"""
    pool = _cover_photo_ids(domain, catalog_kind=catalog_kind)
    if not pool:
        return None
    h = zlib.crc32(f"{bake_salt}|{slot}|{title}".encode("utf-8")) & 0xFFFFFFFF
    return pool[h % len(pool)]


def _vault_shop_kind_tag(name: str) -> str:
    """从 DOM-SHOP-… 文件名抽出货皮标签；无专皮标注则 ''。"""
    base = (name or "").replace("\\", "/").rsplit("/", 1)[-1]
    if not base.startswith("DOM-SHOP"):
        return ""
    stem = base.rsplit(".", 1)[0]
    rest = stem[len("DOM-SHOP") :].lstrip("-").lower()
    if not rest:
        return ""
    exclusive = _shop_exclusive_cover_kinds()
    for part in rest.split("-"):
        if part in exclusive:
            return part
    return ""


def _vault_name_allowed(
    name: str,
    allowed: tuple[str, ...],
    *,
    domain: str = "",
    catalog_kind: str = "",
) -> bool:
    """缓存文件名以 DOM-* 前缀归属域；商城再按货皮互斥，禁止农产图进健身等。"""
    from app.bake.auth_hero import _normalize_shop_kind

    n = (name or "").replace("\\", "/")
    base = n.rsplit("/", 1)[-1]
    if not any(base.startswith(d) for d in allowed):
        return False
    if (domain or "").strip() != "DOM-SHOP":
        return True
    kind = _normalize_shop_kind(catalog_kind)
    tag = _vault_shop_kind_tag(base)
    exclusive = _shop_exclusive_cover_kinds()
    want = kind if kind in exclusive else ""
    if want:
        return tag == want
    # 通用零售 / 未指定货皮：只用无标签图，禁用任一专皮标签
    return tag == ""


def _vault_photo_candidates(domain: str, catalog_kind: str = "") -> list[Path]:
    """本机已有实图：域亲缘 + 商城货皮互斥（专皮不吸邻皮/无标签混池）。"""
    from app.bake import unsplash_fetch as uf
    from app.core.config import get_settings

    root = Path(get_settings().cache_dir)
    allowed = cover_affinity_domains(domain)
    primary = (domain or "DOM-GENERIC").strip() or "DOM-GENERIC"
    preferred: list[Path] = []
    related: list[Path] = []
    seen: set[str] = set()
    for sub in ("demo-covers", "portal-banners", "auth-heroes"):
        folder = root / sub
        if not folder.is_dir():
            continue
        for p in sorted(folder.glob("*.jpg")):
            try:
                if not p.is_file() or p.stat().st_size < uf.MIN_IMAGE_BYTES:
                    continue
            except OSError:
                continue
            if not _vault_name_allowed(
                p.name, allowed, domain=domain, catalog_kind=catalog_kind
            ):
                continue
            key = str(p.resolve())
            if key in seen:
                continue
            seen.add(key)
            if p.name.startswith(primary):
                preferred.append(p)
            else:
                related.append(p)
    return preferred + related


def _write_from_vault(
    dest: Path,
    *,
    domain: str,
    slot: int,
    catalog_kind: str = "",
    title: str = "",
    bake_salt: str = "",
) -> bool:
    import hashlib

    from app.bake import unsplash_fetch as uf

    raw_cands = _vault_photo_candidates(domain, catalog_kind=catalog_kind)
    if not raw_cands:
        return False
    # 按内容去重，避免同图不同文件名仍连连看
    cands: list[Path] = []
    seen_hash: set[str] = set()
    for p in raw_cands:
        try:
            digest = hashlib.md5(p.read_bytes()).hexdigest()
        except OSError:
            continue
        if digest in seen_hash:
            continue
        seen_hash.add(digest)
        cands.append(p)
    if not cands:
        return False
    # 题名 + salt 选位：换开题换脸，不依赖外网
    idx = zlib.crc32(
        f"{bake_salt}|{slot}|{title}".encode("utf-8")
    ) & 0xFFFFFFFF
    src = cands[idx % len(cands)]
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(src.read_bytes())
    except OSError as e:
        log.warning("demo cover vault copy failed %s → %s: %s", src, dest, e)
        return False
    return dest.is_file() and dest.stat().st_size >= uf.MIN_IMAGE_BYTES


def _demo_cover_cache_name(domain: str, pid: str, catalog_kind: str = "") -> str:
    from app.bake.auth_hero import _normalize_shop_kind

    dom = domain or "DOM-GENERIC"
    kind = _normalize_shop_kind(catalog_kind)
    if dom == "DOM-SHOP" and kind and kind in _shop_exclusive_cover_kinds():
        return f"{dom}-{kind}-{pid}.jpg"
    return f"{dom}-{pid}.jpg"


def _write_photo_cover(
    dest: Path,
    *,
    domain: str,
    slot: int,
    catalog_kind: str = "",
    title: str = "",
    bake_salt: str = "",
) -> bool:
    """封面：本机检索缓存 → 本机图库 → id 缓存 → 外网补洞（可断网交付）。

    题名只进检索句/选位；禁止为题材堆词表。外网挂了不得拖死落图。
    """
    from app.bake import unsplash_fetch as uf
    from app.core.config import get_settings

    settings = get_settings()
    key = uf.access_key()
    query = cover_search_query(domain or "DOM-GENERIC", catalog_kind, title=title)
    page, pick = _bake_page_and_pick(bake_salt or "-", slot, title)

    # 1) 同查询已下过的检索缓存（无网）
    cache_name = (
        f"search-{uf.cache_key_hash(domain, catalog_kind, query, bake_salt, str(slot), str(page))}.jpg"
    )
    search_cache = uf.cache_file(
        "demo-covers", cache_name, cache_dir=settings.cache_dir
    )
    if uf.cache_read(search_cache, dest):
        return True

    # 2) 本机图库（无网；题名选位）
    if _write_from_vault(
        dest,
        domain=domain,
        slot=slot,
        catalog_kind=catalog_kind,
        title=title,
        bake_salt=bake_salt,
    ):
        return True

    # 3) 固定 id 缓存（无网）
    pid = _pick_cover_photo_id(
        domain or "DOM-GENERIC",
        slot,
        catalog_kind,
        title=title,
        bake_salt=bake_salt,
    )
    id_cache = None
    if pid:
        cache_leaf = _demo_cover_cache_name(
            domain or "DOM-GENERIC", pid, catalog_kind
        )
        if bake_salt:
            cache_leaf = cache_leaf.replace(
                ".jpg", f"-{uf.cache_key_hash(bake_salt)[:6]}.jpg"
            )
        id_cache = uf.cache_file(
            "demo-covers",
            cache_leaf,
            cache_dir=settings.cache_dir,
        )
        if uf.cache_read(id_cache, dest):
            return True

    # 4) 外网补洞：失败快退，不重试拖死（Search 要 Key；直链 id 可不鉴权）
    if key:
        urls = uf.search_photo_urls(
            query,
            key,
            limit=8,
            page=page,
            orientation="portrait",
            timeout=5.0,
            retries=1,
        )
        if urls:
            start = pick % len(urls)
            ordered = urls[start:] + urls[:start]
            for img_url in ordered[:4]:
                ok = uf.download_image(img_url, dest, timeout=5.0, retries=1)
                if ok and dest.is_file() and dest.stat().st_size >= uf.MIN_IMAGE_BYTES:
                    uf.cache_write(search_cache, dest)
                    return True
                dest.unlink(missing_ok=True)
    if pid and id_cache is not None:
        url = uf.direct_photo_url(pid, width=900, height=1200, quality=82)
        ok = uf.download_image(url, dest, timeout=5.0, retries=1)
        if ok and dest.is_file() and dest.stat().st_size >= uf.MIN_IMAGE_BYTES:
            uf.cache_write(id_cache, dest)
            return True
        dest.unlink(missing_ok=True)
    return False


def _write_atmosphere_cover(
    dest: Path,
    *,
    domain: str,
    theme: str,
    slot: int,
) -> bool:
    from app.bake.local_atmosphere import (
        render_local_atmosphere,
        write_local_atmosphere_cached,
    )

    ok = write_local_atmosphere_cached(
        dest,
        domain=domain or "DOM-GENERIC",
        theme=theme or "lib-ink",
        kind="portal",
        slot=slot,
    )
    if not ok:
        ok = render_local_atmosphere(
            dest,
            domain=domain or "DOM-GENERIC",
            theme=theme or "lib-ink",
            kind="portal",
            slot=slot,
            width=640,
            height=480,
        )
    return bool(ok)


def _write_placeholder(
    dest: Path,
    *,
    domain: str,
    theme: str,
    slot: int,
    rel: str = "",
    force: bool = False,
    catalog_kind: str = "",
    title: str = "",
    bake_salt: str = "",
) -> bool:
    """按扩展名写文件；demo cover 优先实图，其它 jpg 仍可走氛围图。"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    from app.bake import unsplash_fetch as uf

    existing_ok = dest.is_file() and dest.stat().st_size > 64
    if existing_ok and not force:
        # 已有过小的氛围图：封面槽允许后续 force 重刷；非封面保持幂等
        if not _is_demo_cover_rel(rel):
            return True
        if dest.stat().st_size >= uf.MIN_IMAGE_BYTES:
            # 可能是实图或大氛围图；无 force 时不重下
            return True

    ext = dest.suffix.lower()
    try:
        if ext in {".jpg", ".jpeg", ".webp"}:
            if _is_demo_cover_rel(rel) or force:
                if _write_photo_cover(
                    dest,
                    domain=domain,
                    slot=slot,
                    catalog_kind=catalog_kind,
                    title=title,
                    bake_salt=bake_salt,
                ):
                    return True
            if not force and existing_ok:
                return True
            ok = _write_atmosphere_cover(
                dest, domain=domain, theme=theme, slot=slot
            )
            if ok:
                return True
            # 无 Pillow 时退到 PNG 字节写 jpg 名：浏览器仍常能显示；尽量少见
            dest.write_bytes(_solid_png((180, 120, 80 + (slot * 17) % 100)))
            return True
        if ext == ".png" or ext == ".gif":
            if existing_ok and not force:
                return True
            tone = 80 + (slot * 23) % 140
            dest.write_bytes(_solid_png((tone, 140, 200 - (slot * 11) % 80)))
            return True
        if ext == ".pdf":
            if existing_ok and not force:
                return True
            dest.write_bytes(_MIN_PDF)
            return True
        if existing_ok and not force:
            return True
        dest.write_bytes(_solid_png((160, 160, 160)))
        return True
    except OSError as e:
        log.warning("demo upload write failed %s: %s", dest, e)
        return False


_COVER_SKIN_STAMP = ".gf-cover-skin"


# 封面策略版号：检索主路径 / salt 换页变更时抬升，迫使已落盘槽重刷
_COVER_STRATEGY_VER = "v4-show-title"


def _cover_skin_token(domain: str, catalog_kind: str = "") -> str:
    """工作区封面货皮戳：DOM-SHOP|fitness|v3-search；换皮或策略升级必须重刷。"""
    from app.bake.auth_hero import _normalize_shop_kind

    dom = (domain or "").strip() or "DOM-GENERIC"
    kind = _normalize_shop_kind(catalog_kind)
    if dom == "DOM-SHOP":
        return f"{dom}|{kind or 'retail'}|{_COVER_STRATEGY_VER}"
    return f"{dom}|{_COVER_STRATEGY_VER}"


def _read_cover_skin_stamp(uploads_root: Path) -> str:
    p = Path(uploads_root) / "demo" / _COVER_SKIN_STAMP
    if not p.is_file():
        return ""
    try:
        return p.read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def _write_cover_skin_stamp(uploads_root: Path, token: str) -> None:
    demo = Path(uploads_root) / "demo"
    try:
        demo.mkdir(parents=True, exist_ok=True)
        (demo / _COVER_SKIN_STAMP).write_text(f"{token}\n", encoding="utf-8")
    except OSError as e:
        log.warning("demo cover skin stamp write failed: %s", e)


def materialize_demo_uploads(
    workspace: Path,
    sql: str,
    *,
    domain: str = "DOM-GENERIC",
    theme: str = "lib-ink",
    force_covers: bool = False,
    catalog_kind: str = "",
    bake_salt: str = "",
) -> list[str]:
    """把 SQL 引用的 /uploads/** 与标准 cover-NN 落到 backend/uploads/。

    force_covers=True 时重刷 demo/cover-NN.jpg（把氛围占位换成实图）。
    catalog_kind：商城货皮（farm / retail_fitness / …），专皮图池互斥不串台。
    bake_salt：库名/工程名等；同开题多次出包换检索页，禁止三包同脸。

    底线：货皮/域戳与上次不一致时，强制重写 demo 封面槽——禁止农产 item-01
    留在健身包（固定路径幂等曾踩）。
    """
    root = Path(workspace) / "backend" / "uploads"
    salt = (bake_salt or Path(workspace).name or "").strip()
    token = _cover_skin_token(domain, catalog_kind)
    prev = _read_cover_skin_stamp(root)
    skin_changed = bool(token) and prev != token
    refs = collect_upload_refs(sql)
    product_titles = _product_id_titles_from_sql(sql)
    written: list[str] = []
    used_photo_hashes: set[str] = set()
    for i, rel in enumerate(refs):
        dest = root / rel
        force = bool(force_covers and _is_demo_cover_rel(rel))
        if skin_changed and _is_demo_cover_rel(rel):
            force = True
        # 槽位跟文件名 NN / 商品 id，禁止用 refs 枚举下标（否则 item-01 与 cover 池错位连撞）
        nn = _slot_from_demo_rel(rel)
        slot = (nn - 1) if nn else i
        title = ""
        rel_n = rel.replace("\\", "/").lower()
        if nn and ("item-" in rel_n or "show-" in rel_n):
            title = product_titles.get(nn, "")
        if _write_placeholder(
            dest,
            domain=domain,
            theme=theme,
            slot=slot,
            rel=rel,
            force=force,
            catalog_kind=catalog_kind,
            title=title,
            bake_salt=salt,
        ):
            # 场次专图禁止同包连撞：撞哈希则换槽再刷一次
            if (
                force
                and nn
                and "show-" in rel_n
                and dest.is_file()
            ):
                try:
                    digest = hashlib.md5(dest.read_bytes()).hexdigest()
                except OSError:
                    digest = ""
                if digest and digest in used_photo_hashes:
                    _write_placeholder(
                        dest,
                        domain=domain,
                        theme=theme,
                        slot=slot + 17,
                        rel=rel,
                        force=True,
                        catalog_kind=catalog_kind,
                        title=title or f"show-{nn}",
                        bake_salt=f"{salt}|dedupe|{nn}",
                    )
                    try:
                        digest = hashlib.md5(dest.read_bytes()).hexdigest()
                    except OSError:
                        digest = ""
                if digest:
                    used_photo_hashes.add(digest)
            written.append(rel)
    if token and (
        skin_changed
        or any(_is_demo_cover_rel(r) for r in refs)
        or any(_is_demo_cover_rel(r) for r in written)
    ):
        _write_cover_skin_stamp(root, token)
    log.info(
        "demo uploads materialized %s files under %s (skin=%s changed=%s)",
        len(written),
        root,
        token or "-",
        skin_changed,
    )
    return written
