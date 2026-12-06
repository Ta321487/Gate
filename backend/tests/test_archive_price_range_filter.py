"""商城单价：区间筛，禁止关键词 LIKE 糊弄。"""

from __future__ import annotations

from tests._vue_src import vue_src

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "skeletons" / "baseline"
OVERLAYS = (
    ROOT / "skeletons" / "overlays" / "persistence-mybatis",
    ROOT / "skeletons" / "overlays" / "persistence-jpa",
)


class ArchivePriceRangeFilterTests(unittest.TestCase):
    def test_three_stores_skip_money_in_keyword_and_have_range(self) -> None:
        for root in (BASELINE, *OVERLAYS):
            store = (
                root
                / "backend/src/main/java/com/thesis/capability/ArchiveStore.java"
            ).read_text(encoding="utf-8")
            with self.subTest(store=str(root.relative_to(ROOT))):
                self.assertIn("authorColumnIsMoney", store)
                self.assertIn("appendPriceRangeFilter", store)
                self.assertIn("priceMin", store)
                self.assertIn("price_yuan", store)
                # 金额列不得无条件塞进 keyword LIKE 列清单
                self.assertIn("if (!authorColumnIsMoney())", store)
                self.assertIn('cols.add(authorColumn())', store)

    def test_controller_and_browse_ui(self) -> None:
        ctrl = (
            BASELINE
            / "backend/src/main/java/com/thesis/controller/ArchiveController.java"
        ).read_text(encoding="utf-8")
        self.assertIn("BigDecimal priceMin", ctrl)
        self.assertIn("BigDecimal priceMax", ctrl)
        self.assertIn("priceMin,", ctrl)

        fe = vue_src(BASELINE / "frontend/src/views/user/ArchiveBrowse.vue")
        self.assertIn("priceRangeFilterOn", fe)
        self.assertIn("priceMinFilter", fe)
        self.assertIn("priceMaxFilter", fe)
        self.assertIn("authorFieldIsMoney", fe)
        self.assertIn("最低价", fe)
        self.assertIn("最高价", fe)
        # 占位不再默认拼单价进关键词
        self.assertIn("if (!authorFieldIsMoney.value)", fe)
        # 价筛独立组：关步进器，避免与搜索钮重叠/双边框
        self.assertIn('class="price-range"', fe)
        self.assertIn(':controls="false"', fe)
        self.assertIn("search > :deep(.el-input)", fe)
        # 「搜索」与价筛同高，禁被后代 el-input 的 flex 挤成无字绿条
        self.assertIn('class="search-submit"', fe)
        css = (
            BASELINE / "frontend/src/views/user/ArchiveBrowse.css"
        ).read_text(encoding="utf-8")
        self.assertIn(".search-submit", css)
        self.assertIn("flex-shrink: 0", css)
        self.assertIn("height: var(--portal-control-h, 36px)", css)
        # 禁无 > 的后代选择器（会撑开价筛内框压住搜索）
        self.assertNotRegex(
            css,
            r"\.search\s+:deep\(\.el-input\)",
            "须用 .search > :deep(.el-input)，禁后代选择器",
        )

    def test_baseline_pageitems_price_overload_chain_compiles(self) -> None:
        """价参挂在长签名末尾；上一档转发必须带 null,null，禁直接缺参。"""
        for root in (BASELINE, *OVERLAYS):
            text = (
                root / "backend/src/main/java/com/thesis/capability/ArchiveStore.java"
            ).read_text(encoding="utf-8")
            with self.subTest(store=str(root.relative_to(ROOT))):
                self.assertIn("BigDecimal priceMin", text)
                self.assertIn("appendPriceRangeFilter", text)
                compact = text.replace(" ", "").replace("\n", "")
                self.assertTrue(
                    "deletedOnly,null,null)" in compact,
                    "listStatus 档须转发 null,null 给 priceMin/priceMax",
                )

    def test_lean_scan_catches_fe_price_without_be(self) -> None:
        """前端有价筛、Controller 无 priceMin → p3lean 应收口。"""
        import tempfile
        from pathlib import Path

        from app.bake.pack_prune import scan_archive_price_filter_fe_be_mismatch

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fe = root / "frontend" / "src" / "views" / "user"
            fe.mkdir(parents=True)
            (fe / "ArchiveBrowse.vue").write_text(
                "<script setup>\nconst priceMinFilter = ref(null)\n"
                "params.priceMin = priceMinFilter.value\n</script>\n",
                encoding="utf-8",
            )
            java = (
                root
                / "backend"
                / "src"
                / "main"
                / "java"
                / "com"
                / "thesis"
                / "controller"
            )
            java.mkdir(parents=True)
            (java / "ArchiveController.java").write_text(
                "public class ArchiveController {\n"
                "  // no priceMin\n"
                "  @RequestParam String keyword\n"
                "}\n",
                encoding="utf-8",
            )
            (java.parent / "capability").mkdir(parents=True, exist_ok=True)
            (java.parent / "capability" / "ArchiveStore.java").write_text(
                "public class ArchiveStore {}\n", encoding="utf-8"
            )
            hits = scan_archive_price_filter_fe_be_mismatch(root)
            self.assertTrue(
                any("be_no_priceMin" in h or "store_no_range" in h for h in hits),
                hits,
            )


if __name__ == "__main__":
    unittest.main()
