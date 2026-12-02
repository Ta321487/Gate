"""演示封面 / 种子上传物：SQL 写 cover_url，工作区落真实文件，全域统一。

策略：
1. 档案主表若有 cover_url，空封面按 id 轮转到 /uploads/demo/cover-NN.jpg
2. schema.sql 里出现的 /uploads/** 路径，出包时生成对应占位文件（jpg/png/pdf）
3. cover-NN.jpg 优先 Unsplash 实图（本机缓存 → 直链），失败再本地氛围图
禁止再出现「库里有 URL、磁盘无文件」导致详情轮播「加载失败」。
"""

from __future__ import annotations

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


# 封面亲缘域：只借同场景图，禁止「票务挂农产/办公」串台
_COVER_AFFINITY: dict[str, tuple[str, ...]] = {
    "DOM-CINEMA": ("DOM-CINEMA", "DOM-MEDIA", "DOM-MUSIC"),
    "DOM-MEDIA": ("DOM-MEDIA", "DOM-CINEMA", "DOM-MUSIC"),
    "DOM-MUSIC": ("DOM-MUSIC", "DOM-MEDIA", "DOM-CINEMA"),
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


def _cover_photo_ids(domain: str) -> list[str]:
    """封面 Unsplash id：仅本域 + 亲缘域，绝不扫全厂图池。"""
    from app.bake.auth_hero import _FALLBACK_PHOTOS
    from app.bake.portal_banners import _PORTAL_FALLBACK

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
    return out


def _pick_cover_photo_id(domain: str, slot: int) -> str | None:
    pool = _cover_photo_ids(domain)
    if not pool:
        return None
    return pool[int(slot) % len(pool)]


def _vault_name_allowed(name: str, allowed: tuple[str, ...]) -> bool:
    """缓存文件名以 DOM-* 前缀归属域；无前缀的不跨域乱用。"""
    n = (name or "").replace("\\", "/")
    base = n.rsplit("/", 1)[-1]
    for d in allowed:
        if base.startswith(d):
            return True
    return False


def _vault_photo_candidates(domain: str) -> list[Path]:
    """本机已有实图：只收本域/亲缘前缀，禁止拿农产/考勤图填票务封面。"""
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
            if not _vault_name_allowed(p.name, allowed):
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


def _write_from_vault(dest: Path, *, domain: str, slot: int) -> bool:
    import hashlib

    from app.bake import unsplash_fetch as uf

    raw_cands = _vault_photo_candidates(domain)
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
    src = cands[int(slot) % len(cands)]
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(src.read_bytes())
    except OSError as e:
        log.warning("demo cover vault copy failed %s → %s: %s", src, dest, e)
        return False
    return dest.is_file() and dest.stat().st_size >= uf.MIN_IMAGE_BYTES


def _write_photo_cover(
    dest: Path,
    *,
    domain: str,
    slot: int,
) -> bool:
    """封面优先实拍：本机亲缘图库 → Unsplash 亲缘 id（多 id 试）。"""
    from app.bake import unsplash_fetch as uf
    from app.core.config import get_settings

    if _write_from_vault(dest, domain=domain, slot=slot):
        return True

    settings = get_settings()
    pool = _cover_photo_ids(domain or "DOM-GENERIC")
    if not pool:
        return False

    # 从 slot 起轮询，避免单 id 404 就整槽失败
    n = len(pool)
    start = int(slot) % n
    for i in range(min(n, 6)):
        pid = pool[(start + i) % n]
        if not pid:
            continue
        cache_path = uf.cache_file(
            "demo-covers",
            f"{domain or 'DOM-GENERIC'}-{pid}.jpg",
            cache_dir=settings.cache_dir,
        )
        if uf.cache_read(cache_path, dest):
            return True
        url = uf.direct_photo_url(pid, width=900, height=1200, quality=82)
        ok = uf.download_image(url, dest, timeout=6.0, retries=2)
        if ok and dest.is_file() and dest.stat().st_size >= uf.MIN_IMAGE_BYTES:
            uf.cache_write(cache_path, dest)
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
                if _write_photo_cover(dest, domain=domain, slot=slot):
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


def materialize_demo_uploads(
    workspace: Path,
    sql: str,
    *,
    domain: str = "DOM-GENERIC",
    theme: str = "lib-ink",
    force_covers: bool = False,
) -> list[str]:
    """把 SQL 引用的 /uploads/** 与标准 cover-NN 落到 backend/uploads/。

    force_covers=True 时重刷 demo/cover-NN.jpg（把氛围占位换成实图）。
    """
    root = Path(workspace) / "backend" / "uploads"
    written: list[str] = []
    for i, rel in enumerate(collect_upload_refs(sql)):
        dest = root / rel
        force = bool(force_covers and _is_demo_cover_rel(rel))
        if _write_placeholder(
            dest,
            domain=domain,
            theme=theme,
            slot=i,
            rel=rel,
            force=force,
        ):
            written.append(rel)
    log.info("demo uploads materialized %s files under %s", len(written), root)
    return written
