"""演示封面：SQL 补 cover_url + 工作区落真实上传文件。"""

from __future__ import annotations

from pathlib import Path

from app.bake.demo_covers import (
    COVER_COUNT,
    collect_upload_refs,
    cover_url_for_index,
    ensure_demo_cover_urls_sql,
    materialize_demo_uploads,
)
from app.bake.engine_sql import domain_sql


_SHOP_DDL = """
CREATE TABLE IF NOT EXISTS product (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  title VARCHAR(200) NOT NULL,
  cover_url VARCHAR(255),
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);
INSERT IGNORE INTO product (id, title) VALUES (1, '红富士'), (2, '生菜');
"""


def test_cover_url_round_robin():
    assert cover_url_for_index(1) == "/uploads/demo/cover-01.jpg"
    assert cover_url_for_index(COVER_COUNT) == f"/uploads/demo/cover-{COVER_COUNT:02d}.jpg"
    assert cover_url_for_index(COVER_COUNT + 1) == "/uploads/demo/cover-01.jpg"


def test_ensure_demo_cover_urls_sql_updates_empty():
    out = ensure_demo_cover_urls_sql(_SHOP_DDL, item_table="product")
    assert "-- 空封面时补默认图（product）" in out
    assert "CONCAT('/uploads/demo/item-'" in out
    assert "ELT(1 + MOD" not in out
    # 幂等
    again = ensure_demo_cover_urls_sql(out, item_table="product")
    assert again.count("-- 空封面时补默认图（product）") == 1


def test_ensure_upgrades_legacy_elt_block():
    legacy = (
        _SHOP_DDL
        + "\n-- 空封面时补默认图（product）\n"
        + "UPDATE `product` SET cover_url = ELT(1 + MOD(GREATEST(id, 1) - 1, 8), "
        + "'/uploads/demo/cover-01.jpg', '/uploads/demo/cover-02.jpg')\n"
        + "WHERE cover_url IS NULL OR TRIM(cover_url) = '';\n"
    )
    out = ensure_demo_cover_urls_sql(legacy, item_table="product")
    assert out.count("-- 空封面时补默认图（product）") == 1
    assert "CONCAT('/uploads/demo/item-'" in out
    assert "ELT(1 + MOD" not in out


def test_ensure_skips_when_no_cover_column():
    ddl = """
CREATE TABLE IF NOT EXISTS biz_item (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  title VARCHAR(200) NOT NULL
);
"""
    assert "空封面时补默认图" not in ensure_demo_cover_urls_sql(
        ddl, item_table="biz_item"
    )


def test_collect_refs_includes_sql_and_standard_covers():
    sql = "VALUES (1, '/uploads/demo/monitor.jpg', 'x'), (2, '/uploads/seed-permit.png', 'y')"
    refs = collect_upload_refs(sql)
    assert "demo/monitor.jpg" in refs
    assert "seed-permit.png" in refs
    assert "demo/cover-01.jpg" in refs
    assert "demo/item-01.jpg" in refs
    assert "demo/show-01.jpg" in refs


def test_materialize_writes_real_files(tmp_path: Path):
    sql = (
        _SHOP_DDL
        + "\nINSERT INTO post_attach (url) VALUES ('/uploads/demo/monitor.jpg');\n"
        + ensure_demo_cover_urls_sql(_SHOP_DDL, item_table="product")
    )
    written = materialize_demo_uploads(
        tmp_path, sql, domain="DOM-SHOP", theme="shop-coral"
    )
    assert "demo/cover-01.jpg" in written
    assert "demo/monitor.jpg" in written
    cover = tmp_path / "backend" / "uploads" / "demo" / "cover-01.jpg"
    monitor = tmp_path / "backend" / "uploads" / "demo" / "monitor.jpg"
    assert cover.is_file() and cover.stat().st_size > 64
    assert monitor.is_file() and monitor.stat().st_size > 64


def test_cinema_cover_pool_has_photos():
    from app.bake.auth_hero import _FALLBACK_PHOTOS
    from app.bake.demo_covers import _cover_photo_ids, cover_affinity_domains
    from app.bake.portal_banners import _PORTAL_FALLBACK

    assert "DOM-CINEMA" in _FALLBACK_PHOTOS
    assert "DOM-CINEMA" in _PORTAL_FALLBACK
    ids = _cover_photo_ids("DOM-CINEMA")
    assert len(ids) >= 6
    assert cover_affinity_domains("DOM-CINEMA") == (
        "DOM-CINEMA",
        "DOM-MEDIA",
        "DOM-MUSIC",
    )


def test_vault_candidates_stay_in_affinity(tmp_path: Path, monkeypatch):
    """票务封面不得吸入农产/考勤缓存图。"""
    from app.bake import demo_covers as dc
    from app.core import config as cfg

    cache = tmp_path / "cache"
    for sub, name in (
        ("portal-banners", "DOM-CINEMA-stage.jpg"),
        ("portal-banners", "DOM-MUSIC-band.jpg"),
        ("portal-banners", "DOM-SHOP-farm.jpg"),
        ("auth-heroes", "DOM-ATTEND-office.jpg"),
    ):
        d = cache / sub
        d.mkdir(parents=True, exist_ok=True)
        (d / name).write_bytes(b"\xff\xd8\xff" + b"X" * 3000)

    class _S:
        cache_dir = cache

    monkeypatch.setattr(cfg, "get_settings", lambda: _S())
    cands = dc._vault_photo_candidates("DOM-CINEMA")
    names = {p.name for p in cands}
    assert "DOM-CINEMA-stage.jpg" in names
    assert "DOM-MUSIC-band.jpg" in names
    assert "DOM-SHOP-farm.jpg" not in names
    assert "DOM-ATTEND-office.jpg" not in names


def test_force_covers_rewrites_existing(tmp_path: Path, monkeypatch):
    """force_covers 可把已有小文件刷成实图（单测绕过本机图库，模拟下载）。"""
    from app.bake import demo_covers as dc
    from app.bake import unsplash_fetch as uf

    sql = ensure_demo_cover_urls_sql(_SHOP_DDL, item_table="product")
    cover = tmp_path / "backend" / "uploads" / "demo" / "cover-01.jpg"
    cover.parent.mkdir(parents=True, exist_ok=True)
    cover.write_bytes(b"\xff\xd8\xff" + b"tiny" * 30)  # 伪 jpeg 头，远小于实图

    fake = b"\xff\xd8\xff" + (b"PHOTO" * 800)

    def _fake_download(url, dest, **kwargs):
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        Path(dest).write_bytes(fake)
        return True

    monkeypatch.setattr(dc, "_write_from_vault", lambda *a, **k: False)
    monkeypatch.setattr(uf, "download_image", _fake_download)
    monkeypatch.setattr(uf, "cache_read", lambda *a, **k: False)
    monkeypatch.setattr(uf, "cache_write", lambda *a, **k: None)

    materialize_demo_uploads(
        tmp_path, sql, domain="DOM-CINEMA", theme="cinema-teal", force_covers=True
    )
    assert cover.is_file() and cover.stat().st_size == len(fake)


def test_domain_sql_shop_gets_cover_update():
    sql = domain_sql(
        "DOM-SHOP",
        "agri_mall_test",
        "ARCH-TRADE",
        archetypes=["ARCH-TRADE"],
        capabilities=["archive", "order_lines"],
        title="超新农产品销售网站",
        proposal_text="农产品商城上下架订单",
    )
    assert "-- 空封面时补默认图（product）" in sql
    assert "CONCAT('/uploads/demo/item-'" in sql
    assert "twemoji@" not in sql
    assert "jsdmirror.com/gh/twitter" not in sql


def test_farm_and_fitness_no_emoji_product_covers():
    """农产/方木货架封面走本地 uploads，禁止种子写死 twemoji。"""
    cases = (
        ("超新农产品销售网站", "农产品商城上下架订单购物车"),
        ("方木健身用品电商平台", "健身器材哑铃杠铃商城购物车下单"),
    )
    for title, body in cases:
        sql = domain_sql(
            "DOM-SHOP",
            "cover_skin",
            "ARCH-TRADE",
            archetypes=["ARCH-TRADE"],
            capabilities=["archive", "order_lines"],
            title=title,
            proposal_text=body,
        )
        assert "twemoji@" not in sql, title
        assert "jsdmirror.com/gh/twitter" not in sql, title
        assert "CONCAT('/uploads/demo/item-'" in sql, title
