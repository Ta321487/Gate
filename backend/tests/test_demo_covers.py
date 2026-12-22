"""演示封面：SQL 补 cover_url + 工作区落真实上传文件。"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.bake.demo_covers import (
    COVER_COUNT,
    collect_upload_refs,
    cover_url_for_index,
    ensure_demo_cover_urls_sql,
    materialize_demo_uploads,
)
from app.bake.engine_sql import domain_sql


@pytest.fixture(autouse=True)
def _no_unsplash_network(monkeypatch):
    """单测禁止打 Unsplash；检索主路径另测 query/salt，不靠挂网。"""
    from app.bake import unsplash_fetch as uf

    monkeypatch.setattr(uf, "access_key", lambda: "")
    monkeypatch.setattr(uf, "search_photo_urls", lambda *a, **k: [])
    monkeypatch.setattr(
        uf,
        "download_image",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("unexpected download")),
    )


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


def test_materialize_writes_real_files(tmp_path: Path, monkeypatch):
    """不打外网：封面写氛围/占位即可；挂网检索另有单测。"""
    from app.bake import demo_covers as dc

    monkeypatch.setattr(dc, "_write_photo_cover", lambda *a, **k: False)
    sql = (
        _SHOP_DDL
        + "\nINSERT INTO post_attach (url) VALUES ('/uploads/demo/monitor.jpg');\n"
        + ensure_demo_cover_urls_sql(_SHOP_DDL, item_table="product")
    )
    written = materialize_demo_uploads(
        tmp_path, sql, domain="DOM-SHOP", theme="shop-coral", bake_salt="ut1"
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
    assert len(ids) >= 5
    # 影院选座不与点播/音乐互借，避免脸面串台
    assert cover_affinity_domains("DOM-CINEMA") == ("DOM-CINEMA",)
    assert "DOM-MEDIA" not in cover_affinity_domains("DOM-CINEMA")
    assert "DOM-MUSIC" not in cover_affinity_domains("DOM-CINEMA")


def test_vault_candidates_stay_in_affinity(tmp_path: Path, monkeypatch):
    """票务封面不得吸入农产/考勤/点播/音乐缓存图。"""
    from app.bake import demo_covers as dc
    from app.core import config as cfg

    cache = tmp_path / "cache"
    for sub, name in (
        ("portal-banners", "DOM-CINEMA-stage.jpg"),
        ("portal-banners", "DOM-MUSIC-band.jpg"),
        ("portal-banners", "DOM-MEDIA-vod.jpg"),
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
    assert "DOM-MUSIC-band.jpg" not in names
    assert "DOM-MEDIA-vod.jpg" not in names
    assert "DOM-SHOP-farm.jpg" not in names
    assert "DOM-ATTEND-office.jpg" not in names


def test_shop_vault_kinds_do_not_cross(tmp_path: Path, monkeypatch):
    """商城货皮互斥：健身不吸农产/无标签混池；农产不吸健身；通用零售不吸专皮。"""
    from app.bake import demo_covers as dc
    from app.core import config as cfg

    cache = tmp_path / "cache"
    for sub, name in (
        ("demo-covers", "DOM-SHOP-farm-aaaa.jpg"),
        ("demo-covers", "DOM-SHOP-fitness-bbbb.jpg"),
        ("portal-banners", "DOM-SHOP-untagged.jpg"),
        ("portal-banners", "DOM-FOOD-kitchen.jpg"),
    ):
        d = cache / sub
        d.mkdir(parents=True, exist_ok=True)
        (d / name).write_bytes(b"\xff\xd8\xff" + b"X" * 3000)

    class _S:
        cache_dir = cache

    monkeypatch.setattr(cfg, "get_settings", lambda: _S())

    fit = {p.name for p in dc._vault_photo_candidates("DOM-SHOP", "retail_fitness")}
    assert fit == {"DOM-SHOP-fitness-bbbb.jpg"}

    farm = {p.name for p in dc._vault_photo_candidates("DOM-SHOP", "farm")}
    assert farm == {"DOM-SHOP-farm-aaaa.jpg"}

    retail = {p.name for p in dc._vault_photo_candidates("DOM-SHOP", "retail")}
    assert retail == {"DOM-SHOP-untagged.jpg"}

    bare = {p.name for p in dc._vault_photo_candidates("DOM-SHOP", "")}
    assert bare == {"DOM-SHOP-untagged.jpg"}


def test_shop_cover_photo_ids_kind_isolated():
    """专皮封面 id 互不借用；通用零售池剔除专皮独占 id。"""
    from app.bake.auth_hero import _SHOP_KIND_FALLBACK, _normalize_shop_kind
    from app.bake.demo_covers import _cover_photo_ids

    assert _normalize_shop_kind("retail_fitness") == "fitness"
    assert _normalize_shop_kind("farm") == "farm"
    assert _normalize_shop_kind("retail_pharmacy") == "retail"

    farm_ids = set(_cover_photo_ids("DOM-SHOP", "farm"))
    fit_ids = set(_cover_photo_ids("DOM-SHOP", "retail_fitness"))
    assert farm_ids == set(_SHOP_KIND_FALLBACK["farm"])
    assert fit_ids == set(_SHOP_KIND_FALLBACK["fitness"])
    # 专皮 fallback 只做薄兜底；质量靠 Search+bake_salt，禁止靠穷举 id
    assert 1 <= len(fit_ids) <= 6
    assert not farm_ids & fit_ids

    retail_ids = set(_cover_photo_ids("DOM-SHOP", "retail"))
    banned = set(_SHOP_KIND_FALLBACK["farm"]) | set(_SHOP_KIND_FALLBACK["fitness"])
    assert retail_ids.isdisjoint(banned)


def test_cover_slot_follows_filename_not_ref_index():
    from app.bake.demo_covers import _slot_from_demo_rel

    assert _slot_from_demo_rel("demo/item-05.jpg") == 5
    assert _slot_from_demo_rel("demo/cover-12.jpg") == 12
    assert _slot_from_demo_rel("demo/monitor.jpg") is None


def test_vault_before_unsplash_network(tmp_path: Path, monkeypatch):
    """本机图库能命中时不得打 Unsplash（断网可交付）。"""
    from app.bake import demo_covers as dc
    from app.bake import unsplash_fetch as uf

    vault = tmp_path / "vault.jpg"
    vault.write_bytes(b"\xff\xd8\xff" + b"VAULT" * 800)
    monkeypatch.setattr(dc, "_vault_photo_candidates", lambda *a, **k: [vault])
    monkeypatch.setattr(uf, "access_key", lambda: "fake-key")
    called: list[str] = []

    def _boom_search(*a, **k):
        called.append("search")
        raise AssertionError("should not search")

    def _boom_dl(*a, **k):
        called.append("download")
        raise AssertionError("should not download")

    monkeypatch.setattr(uf, "search_photo_urls", _boom_search)
    monkeypatch.setattr(uf, "download_image", _boom_dl)

    dest = tmp_path / "out.jpg"
    assert dc._write_photo_cover(
        dest, domain="DOM-CINEMA", slot=3, title="潮汐专场", bake_salt="t1"
    )
    assert dest.read_bytes() == vault.read_bytes()
    assert not called


def test_product_titles_drive_search_query_not_id_pool():
    """种子标题直接拼进检索句；换题名即换查询，不靠中文题材词表。"""
    from app.bake.demo_covers import (
        _bake_page_and_pick,
        _product_id_titles_from_sql,
        cover_search_query,
    )

    sql = """
INSERT IGNORE INTO product (id, title, author, isbn, category_id, stock, status) VALUES
(1, '增肌六角哑铃 10kg 一对', '129.00', 'FT-DB10', 1, 50, 'available'),
(5, '减脂塑形瑜伽垫 10mm', '69.00', 'FT-YG10', 2, 40, 'available');
"""
    titles = _product_id_titles_from_sql(sql)
    assert titles[1].startswith("增肌六角哑铃")
    assert "瑜伽垫" in titles[5]
    q_dumb = cover_search_query("DOM-SHOP", "retail_fitness", title=titles[1])
    q_yoga = cover_search_query("DOM-SHOP", "retail_fitness", title=titles[5])
    assert titles[1] in q_dumb
    assert titles[5] in q_yoga
    assert q_dumb != q_yoga
    # 演艺换开题：同一域底词 + 不同剧名，不写话剧/音乐会分支
    q_show = cover_search_query("DOM-CINEMA", title="潮汐剧场·夏夜专场")
    assert "潮汐剧场·夏夜专场" in q_show
    pages = {_bake_page_and_pick(f"db_{i}", 0, titles[1])[0] for i in range(12)}
    assert len(pages) >= 3


def test_materialize_rewrites_when_shop_skin_stamp_changes(tmp_path: Path, monkeypatch):
    """底线：农产留下的 item-01 不得在健身 bake 时因「文件已在」被沿用。"""
    from app.bake import demo_covers as dc

    sql = ensure_demo_cover_urls_sql(_SHOP_DDL, item_table="product")
    item = tmp_path / "backend" / "uploads" / "demo" / "item-01.jpg"
    item.parent.mkdir(parents=True, exist_ok=True)
    farm_bytes = b"\xff\xd8\xff" + b"FARM" * 2000
    item.write_bytes(farm_bytes)
    (item.parent / dc._COVER_SKIN_STAMP).write_text(
        "DOM-SHOP|farm\n", encoding="utf-8"
    )

    fit_bytes = b"\xff\xd8\xff" + b"FITX" * 2000
    calls: list[str] = []

    def _fake_photo(dest, *, domain, slot, catalog_kind="", title="", bake_salt=""):
        calls.append(str(catalog_kind or ""))
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        Path(dest).write_bytes(fit_bytes)
        return True

    monkeypatch.setattr(dc, "_write_photo_cover", _fake_photo)

    materialize_demo_uploads(
        tmp_path,
        sql,
        domain="DOM-SHOP",
        theme="shop-leaf",
        catalog_kind="retail_fitness",
    )
    assert calls, "货皮变更必须重写封面槽"
    assert item.read_bytes() == fit_bytes
    stamp = (item.parent / dc._COVER_SKIN_STAMP).read_text(encoding="utf-8").strip()
    assert stamp.startswith("DOM-SHOP|fitness")

    # 同皮再 bake：戳一致则不因「已有大图」强刷（幂等）
    calls.clear()
    materialize_demo_uploads(
        tmp_path,
        sql,
        domain="DOM-SHOP",
        theme="shop-leaf",
        catalog_kind="retail_fitness",
    )
    assert not calls
    assert item.read_bytes() == fit_bytes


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
