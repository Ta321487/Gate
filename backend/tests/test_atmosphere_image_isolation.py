"""氛围图 / 门户兜底：材料域与货皮不得串台（学生包脸面）。"""

from __future__ import annotations

import unittest

from app.bake.auth_hero import (
    _FALLBACK_PHOTOS,
    _SHOP_KIND_FALLBACK,
    _pick_fallback_id,
    build_query,
)
from app.bake.domain_skin import auth_hero_query_for
from app.bake.portal_banners import _PORTAL_FALLBACK, _photo_pool, _pick_portal_ids


class AtmosphereImageIsolationTests(unittest.TestCase):
    def test_cinema_query_not_live_theater_only_and_not_media_vod(self) -> None:
        cin = auth_hero_query_for("DOM-CINEMA").lower()
        media = auth_hero_query_for("DOM-MEDIA").lower()
        self.assertIn("cinema", cin)
        self.assertIn("ticket", cin)
        self.assertNotIn("live theater", cin)
        self.assertIn("streaming", media)
        self.assertNotIn("auditorium", media)
        # 点播不得落成「电影院银幕」与选座同锚
        self.assertNotEqual(cin, media)

    def test_portal_pool_never_imports_foreign_domains(self) -> None:
        """曾把全部 DOM 图源拼进池 → 活动题抽到卖场/机房图；禁止回归。"""
        samples = (
            "DOM-LIBRARY",
            "DOM-ACTIVITY",
            "DOM-CINEMA",
            "DOM-SHOP",
            "DOM-FOOD",
            "DOM-ATTEND",
            "DOM-CLUB",
            "DOM-EXAM",
        )
        for domain in samples:
            own = set(_PORTAL_FALLBACK.get(domain) or []) | set(
                _FALLBACK_PHOTOS.get(domain) or []
            )
            pool = set(_photo_pool(domain))
            if not own:
                self.assertEqual(
                    pool, set(), f"{domain}: 无专池时池应空，靠检索/本地氛围，勿借邻域"
                )
                continue
            foreign = pool - own
            self.assertFalse(
                foreign,
                f"{domain}: portal pool 含邻域 id {sorted(foreign)[:5]}",
            )

    def test_portal_picks_stay_in_own_pool(self) -> None:
        for domain in ("DOM-LIBRARY", "DOM-CINEMA", "DOM-FOOD", "DOM-ACTIVITY"):
            own = set(_PORTAL_FALLBACK.get(domain) or []) | set(
                _FALLBACK_PHOTOS.get(domain) or []
            )
            if not own:
                continue
            for theme in ("ink", "night", "leaf", "teal", "amber"):
                picks = _pick_portal_ids(domain, theme, 5)
                self.assertTrue(picks, f"{domain}/{theme} 应有本域兜底")
                foreign = [p for p in picks if p not in own]
                self.assertEqual(
                    foreign, [], f"{domain}/{theme} 抽到邻域图: {foreign}"
                )

    def test_shop_kind_portal_pool_exclusive(self) -> None:
        farm = set(_photo_pool("DOM-SHOP", catalog_kind="farm"))
        fit = set(_photo_pool("DOM-SHOP", catalog_kind="retail_fitness"))
        flowers = set(_photo_pool("DOM-SHOP", catalog_kind="flowers"))
        retail = set(_photo_pool("DOM-SHOP", catalog_kind="retail"))
        self.assertEqual(farm, set(_SHOP_KIND_FALLBACK["farm"]))
        self.assertEqual(fit, set(_SHOP_KIND_FALLBACK["fitness"]))
        self.assertEqual(flowers, set(_SHOP_KIND_FALLBACK["flowers"]))
        self.assertTrue(farm.isdisjoint(fit))
        self.assertTrue(farm.isdisjoint(flowers))
        banned = set()
        for ids in _SHOP_KIND_FALLBACK.values():
            banned.update(ids)
        self.assertTrue(retail.isdisjoint(banned))

    def test_shop_kind_auth_fallback_isolated(self) -> None:
        farm_id = _pick_fallback_id("DOM-SHOP", "shop-leaf", catalog_kind="farm")
        fit_id = _pick_fallback_id(
            "DOM-SHOP", "shop-leaf", catalog_kind="retail_fitness"
        )
        flower_id = _pick_fallback_id("DOM-SHOP", "shop-leaf", catalog_kind="flowers")
        self.assertIn(farm_id, _SHOP_KIND_FALLBACK["farm"])
        self.assertIn(fit_id, _SHOP_KIND_FALLBACK["fitness"])
        self.assertIn(flower_id, _SHOP_KIND_FALLBACK["flowers"])
        self.assertNotEqual(farm_id, fit_id)

    def test_no_placeholder_photo_ids(self) -> None:
        """禁止 0c0c / 0e0e 占位后缀混进兜底池（直链必 404）。"""
        bad_bits = ("0c0c0c", "0e0e0e", "0e0e1f", "a7c3f7d0", "c8f4b3b0")
        for label, src in (
            ("auth", _FALLBACK_PHOTOS),
            ("portal", _PORTAL_FALLBACK),
            ("shop", _SHOP_KIND_FALLBACK),
        ):
            for key, ids in src.items():
                for pid in ids or []:
                    low = str(pid).lower()
                    for bit in bad_bits:
                        self.assertNotIn(
                            bit,
                            low,
                            f"{label}:{key} 含占位/假 id {pid}",
                        )

    def test_farm_query_still_produce_not_aisle(self) -> None:
        q = build_query("DOM-SHOP", "shop-leaf", catalog_kind="farm")
        self.assertIn("produce", q.lower())
        self.assertNotIn("retail store", q.lower())


if __name__ == "__main__":
    unittest.main()
