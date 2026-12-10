"""档案独立详情：商城货架脸护栏。

钉住：
- 买区 aid-buybox 钉右栏底（与左图齐高，禁顶对齐留下半截空）；
- 下单态不露「单价(元)」表单腔价签标签；
- 收藏进页拉 /api/favorites/ids，开态用 aid-fav 轻量星标（禁 warning 实心）。
"""

from __future__ import annotations

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DETAIL = (
    REPO
    / "skeletons"
    / "baseline"
    / "frontend"
    / "src"
    / "views"
    / "user"
    / "ArchiveItemDetail.vue"
)
BROWSE = (
    REPO
    / "skeletons"
    / "baseline"
    / "frontend"
    / "src"
    / "views"
    / "user"
    / "ArchiveBrowse.vue"
)
BROWSE_CSS = (
    REPO
    / "skeletons"
    / "baseline"
    / "frontend"
    / "src"
    / "views"
    / "user"
    / "ArchiveBrowse.css"
)


class ArchiveItemDetailShopTests(unittest.TestCase):
    def test_buybox_pinned_and_shop_price(self) -> None:
        text = DETAIL.read_text(encoding="utf-8")
        self.assertIn('class="aid-buybox"', text)
        self.assertIn("detailAttrLines", text)
        self.assertIn("shouldShowDetailAttr", text)
        self.assertIn("showPriceLabel", text)
        self.assertIn("if (mallOrderOn.value || seatOn.value) return false", text)
        self.assertIn(".aid-buybox", text)
        self.assertIn("margin-top: auto", text)
        self.assertIn(".aid-info", text)
        # 数量与主操作须在 buybox 内，禁散落在 info 顶段
        buy_at = text.find('class="aid-buybox"')
        self.assertGreater(buy_at, 0)
        chunk = text[buy_at : buy_at + 1200]
        self.assertIn('class="aid-qty"', chunk)
        self.assertIn('class="aid-acts"', chunk)
        head = text[:buy_at]
        self.assertNotIn('class="aid-qty"', head)

    def test_farm_attrs_not_jammed_into_meta_line(self) -> None:
        """产地/采摘走属性行；metaLine 禁再拼「产地/采摘」，避免一行灰字堆满。"""
        text = DETAIL.read_text(encoding="utf-8")
        meta_at = text.find("const metaLine = computed")
        attrs_at = text.find("const detailAttrLines = computed")
        self.assertGreater(meta_at, 0)
        self.assertGreater(attrs_at, meta_at)
        meta_chunk = text[meta_at:attrs_at]
        self.assertNotIn("bits.push(`产地", meta_chunk)
        self.assertNotIn("bits.push(`采摘", meta_chunk)
        skip_at = text.find("const skip = new Set([", attrs_at)
        self.assertGreater(skip_at, 0)
        skip_chunk = text[skip_at : skip_at + 220]
        self.assertNotIn("'region'", skip_chunk)
        self.assertNotIn("'harvestOn'", skip_chunk)

    def test_kicker_prefers_category_over_entity(self) -> None:
        """眉题用类目（工具），禁整域「农产品」压在浇水壶上。"""
        text = DETAIL.read_text(encoding="utf-8")
        at = text.find("const entityLabel = computed")
        self.assertGreater(at, 0)
        chunk = text[at : at + 420]
        self.assertIn("categoryName", chunk)
        self.assertIn("categoryNames", chunk)
        self.assertIn("if (cat) return cat", chunk)

    def test_guest_detail_does_not_touch_browse_history(self) -> None:
        """游客逛 /archive/item/:id 不得 POST 足迹（否则 40100 整页踢登录）。"""
        text = DETAIL.read_text(encoding="utf-8")
        i = text.find("touchBrowseHistory(")
        self.assertGreater(i, 0)
        chunk = text[max(0, i - 160) : i + 20]
        self.assertIn("isLoggedIn()", chunk)
        http = (
            REPO
            / "skeletons/baseline/frontend/src/api/http.js"
        ).read_text(encoding="utf-8")
        # 无 token 遇 40100 不 kickToLogin
        unauth = http.split("isUnauthorizedPayload(body)", 1)[1].split(
            "notifyFail(body.message", 1
        )[0]
        self.assertIn("localStorage.getItem('token')", unauth)
        self.assertIn("kickToLogin", unauth)

    def test_favorite_state_synced_and_soft_toggle(self) -> None:
        """进页须 syncFavored；开态用 aid-fav.is-on，禁 warning 实心与加购抢主色。"""
        text = DETAIL.read_text(encoding="utf-8")
        self.assertIn("async function syncFavored", text)
        self.assertIn("/api/favorites/ids", text)
        self.assertIn("syncFavored(row.value.id)", text)
        self.assertIn('class="aid-fav"', text)
        self.assertIn("'is-on': favored", text)
        self.assertIn("StarFilled", text)
        self.assertIn("favoritedVerb", text)
        self.assertNotIn("favored ? '已收藏' : '收藏'", text)
        self.assertIn(".aid-fav.is-on", text)

        browse = BROWSE.read_text(encoding="utf-8")
        self.assertIn('class="act-secondary act-fav"', browse)
        self.assertNotIn("favIds.includes(row.id) ? 'warning'", browse)
        self.assertNotIn("favIds.includes(detail.id) ? 'warning'", browse)
        css = BROWSE_CSS.read_text(encoding="utf-8")
        self.assertIn(".act-fav.is-on", css)


if __name__ == "__main__":
    unittest.main()
