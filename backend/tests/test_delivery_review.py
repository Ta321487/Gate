"""交付复审：单调性、指纹与分区。"""

from __future__ import annotations

import unittest
from types import SimpleNamespace
from pathlib import Path

from app.services import delivery_review as dr


class DeliveryReviewTests(unittest.TestCase):
    def test_compare_monotonic_detects_checklist_regression(self):
        prev = [{"name": "登录", "result": "done"}, {"name": "报修", "result": "pending"}]
        new = [{"name": "登录", "result": "pending"}, {"name": "报修", "result": "pending"}]
        ok, reg = dr.compare_monotonic(prev_checklist=prev, new_checklist=new, prev_gates={}, new_gates={})
        self.assertFalse(ok)
        self.assertTrue(any(r["kind"] == "checklist" for r in reg))

    def test_compare_monotonic_gate_regression(self):
        prev_g = {"p2": {"ok": True, "label": "主流程"}}
        new_g = {"p2": {"ok": False, "label": "主流程"}}
        ok, reg = dr.compare_monotonic(
            prev_checklist=[],
            new_checklist=[],
            prev_gates=prev_g,
            new_gates=new_g,
            frozen_gates={"p2": True},
        )
        self.assertFalse(ok)
        self.assertTrue(any(r["kind"] == "gate" for r in reg))

    def test_partition_zones(self):
        checklist = [
            {"name": "登录", "result": "done"},
            {"name": "报修", "result": "pending"},
            {"name": "真支付", "result": "out_of_mvp"},
            {"name": "曾通过现挂", "result": "pending"},
        ]
        # frozen 不得把当前 pending 画进安全区
        zones = dr.partition_zones(
            checklist, [{"text": "a", "status": "open"}], ["登录", "曾通过现挂"]
        )
        safe_names = {x["name"] for x in zones["safe_zone"]}
        poison_names = {x["name"] for x in zones["poison_zone"]}
        self.assertEqual(safe_names, {"登录"})
        self.assertEqual(poison_names, {"报修", "曾通过现挂"})

    def test_verify_fail_reasons_lists_pending(self):
        reasons = dr.verify_fail_reasons(
            mono_ok=True,
            zip_allowed=True,
            poison_pending=[{"name": "商家入驻"}, {"name": "库存预警"}],
            open_notes=[],
        )
        self.assertTrue(any("商家入驻" in r for r in reasons))

    def test_workspace_hash_stable(self):
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            ws = Path(td) / "ws"
            (ws / "frontend/src").mkdir(parents=True)
            (ws / "sql").mkdir(parents=True)
            (ws / "README.md").write_text("demo", encoding="utf-8")
            (ws / "frontend/src/App.vue").write_text("<template>ok</template>", encoding="utf-8")
            h1 = dr.workspace_delivery_hash(ws)
            h2 = dr.workspace_delivery_hash(ws)
            self.assertEqual(h1, h2)
            (ws / "frontend/src/App.vue").write_text("<template>changed</template>", encoding="utf-8")
            self.assertNotEqual(h1, dr.workspace_delivery_hash(ws))

    def test_is_zip_stale(self):
        p = SimpleNamespace(
            workspace_path="",
            delivery_review={"workspace_hash_at_pack": "abc"},
        )
        self.assertFalse(dr.is_zip_stale(p))

    def test_can_repack_blocks_open_notes(self):
        verify = {"monotonic_ok": True, "round_pass": True}
        review = {"fix_notes": [{"id": "1", "text": "x", "status": "open"}]}
        ok, msg = dr.can_repack_after_verify(verify, review)
        self.assertFalse(ok)
        self.assertIn("偏差", msg)

    def test_blocking_gates_listed(self):
        gates = {
            "overall": False,
            "zip_allowed": False,
            "p0a": {"ok": True, "label": "结构"},
            "p3q": {"ok": False, "label": "交付质量摘要", "desc": "2 项 error"},
        }
        blocked = dr.blocking_gates(gates)
        self.assertEqual(len(blocked), 1)
        self.assertEqual(blocked[0]["key"], "p3q")
        self.assertIn("质量摘要", blocked[0]["label"])

    def test_blocking_gates_keeps_full_path_desc(self):
        long_desc = (
            "控件契约 3：\n"
            "[no_select_allow_create] views/admin/CategoriesAdmin.vue: "
            "下拉禁止 allow-create（不可创库外选项；filterable 筛选除外） (form.category)\n"
            "[no_select_allow_create] views/admin/ArchiveAdmin.vue: "
            "下拉禁止 allow-create（不可创库外选项；filterable 筛选除外） (form.type)\n"
            "[no_input_date_handfill] views/user/Profile.vue: "
            "日期须用日期选择器，禁止 el-input 手填 (form.birthday)"
        )
        self.assertGreater(len(long_desc), 160)
        gates = {
            "zip_allowed": False,
            "p3controls": {"ok": False, "label": "控件检查", "desc": long_desc},
        }
        blocked = dr.blocking_gates(gates)
        self.assertEqual(len(blocked), 1)
        self.assertEqual(blocked[0]["desc"], long_desc)
        self.assertIn("views/admin/CategoriesAdmin.vue", blocked[0]["desc"])
        self.assertIn("views/user/Profile.vue", blocked[0]["desc"])
        self.assertFalse(blocked[0]["desc"].endswith("views/ad"))

    def test_blocking_gates_passes_detail_for_full_text_modal(self):
        """查看全文弹层依赖 detail 完整列表，不能只带截断 desc。"""
        items = [f"fe:views/user/file{i}.js" for i in range(12)]
        gates = {
            "zip_allowed": False,
            "p3lean": {
                "ok": False,
                "label": "交付包洁净检查",
                "desc": "异域注释 12：" + ", ".join(items),
                "detail": {"foreign_domain_comments": items, "count": 12},
            },
        }
        blocked = dr.blocking_gates(gates)
        self.assertEqual(len(blocked), 1)
        self.assertEqual(blocked[0]["detail"]["foreign_domain_comments"], items)
        self.assertEqual(len(blocked[0]["detail"]["foreign_domain_comments"]), 12)
        self.assertNotIn("…", blocked[0]["desc"])

    def test_blocking_gates_synthetic_when_zip_denied_without_items(self):
        gates = {"overall": False, "zip_allowed": False, "p0a": {"ok": True, "label": "结构"}}
        blocked = dr.blocking_gates(gates)
        self.assertEqual(len(blocked), 1)
        self.assertEqual(blocked[0]["key"], "zip_allowed")
        self.assertIn("交付打包", blocked[0]["label"])

    def test_last_round_pass_prefers_rounds(self):
        st = {
            "rounds": [{"round_pass": False}, {"round_pass": True}],
            "last_verify": {"round_pass": False},
        }
        self.assertTrue(dr.last_round_pass(st))
        self.assertFalse(dr.last_round_pass({"status": "active"}))

    def test_review_allows_zip_promote(self):
        idle = SimpleNamespace(delivery_review={"status": "idle"})
        self.assertTrue(dr.review_allows_zip_promote(idle))
        active_fail = SimpleNamespace(
            delivery_review={"status": "active", "rounds": [{"round_pass": False}]}
        )
        self.assertFalse(dr.review_allows_zip_promote(active_fail))
        active_ok = SimpleNamespace(
            delivery_review={"status": "active", "rounds": [{"round_pass": True}]}
        )
        self.assertTrue(dr.review_allows_zip_promote(active_ok))

    def test_can_repack_mentions_blocking_gate(self):
        verify = {
            "monotonic_ok": True,
            "round_pass": False,
            "gates": {
                "p3q": {"ok": False, "label": "交付质量摘要", "desc": "error"},
                "zip_allowed": False,
            },
            "round": {"pending_count": 0},
        }
        ok, msg = dr.can_repack_after_verify(verify, {})
        self.assertFalse(ok)
        self.assertIn("质量检查", msg)
        self.assertIn("交付质量摘要", msg)

    def test_apply_qa_warn_blocks_when_enabled(self):
        gates = {"overall": True, "zip_allowed": True, "p0a": {"ok": True}}
        qa = {
            "ok": True,
            "summary": "warn",
            "findings": [{"level": "warn", "msg": "措辞", "where": "x"}],
        }
        dr.apply_qa_to_gates(gates, qa, warn_blocks=True)
        self.assertFalse(gates["p3q"]["ok"])
        self.assertFalse(gates["zip_allowed"])
        self.assertIn("1 项 warn", gates["p3q"]["desc"])
        self.assertIn("措辞", gates["p3q"]["desc"])

    def test_apply_qa_fail_desc_prefers_finding_over_positive_summary(self):
        gates = {"overall": True, "zip_allowed": True}
        qa = {
            "ok": False,
            "summary": "结构化字段层面音乐域基本自洽：entityKeys 对齐",
            "findings": [
                {
                    "level": "error",
                    "msg": "MyTickets.vue 图书馆残留",
                    "where": "frontend/src/views/user/MyTickets.vue",
                }
            ],
        }
        dr.apply_qa_to_gates(gates, qa, warn_blocks=True)
        self.assertFalse(gates["p3q"]["ok"])
        self.assertIn("1 项 error", gates["p3q"]["desc"])
        self.assertIn("MyTickets", gates["p3q"]["desc"])
        self.assertNotIn("基本自洽", gates["p3q"]["desc"])

    def test_verify_round_persists_round_pass_on_last_verify(self):
        """最近验圈读 last_verify.round_pass；缺字段前端会误显示「未过」。"""
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as td:
            ws = Path(td) / "ws"
            ws.mkdir()
            p = SimpleNamespace(
                spec={},
                gates={},
                checklist=[],
                delivery_review={"status": "active", "round": 0, "rounds": [], "fix_notes": []},
            )

            def _fake_gates(_workspace, _spec):
                return {
                    "overall": True,
                    "zip_allowed": True,
                    "p0a": {"ok": True, "label": "结构"},
                    "checklist": [{"name": "登录", "result": "done"}],
                }

            with patch.object(dr, "evaluate_workspace_gates", side_effect=_fake_gates):
                with patch.object(dr, "workspace_delivery_hash", return_value="hash"):
                    result = dr.verify_round(p, ws)

            self.assertTrue(result["round_pass"])
            last = (p.delivery_review or {}).get("last_verify") or {}
            self.assertIn("round_pass", last)
            self.assertTrue(last["round_pass"])
            self.assertEqual(last.get("pending_count"), 0)
            self.assertTrue(last.get("gates_ok"))
            self.assertEqual(last.get("round"), 1)
            rounds = (p.delivery_review or {}).get("rounds") or []
            self.assertTrue(rounds)
            self.assertEqual(rounds[-1].get("fail_reasons"), [])
            self.assertTrue(rounds[-1].get("round_pass"))

    def test_forbid_full_rebake_active_review(self):
        p = SimpleNamespace(delivery_review={"status": "active"})
        self.assertIsNone(dr.forbid_full_rebake(p, 0))
        self.assertIsNone(dr.forbid_full_rebake(p, 2))
        self.assertEqual(dr.forbid_full_rebake(p, 4), 4)

    def test_review_status_of(self):
        p = SimpleNamespace(delivery_review={"status": "active"})
        self.assertEqual(dr.review_status_of(p), "active")
        p = SimpleNamespace(delivery_review={})
        self.assertEqual(dr.review_status_of(p), "idle")

    def test_require_pre_generate_ack_no_material(self):
        p = SimpleNamespace(source_path=None, source_filename=None, delivery_review={})
        self.assertIsNone(dr.require_pre_generate_ack(p))


class ZipStaleProjectionCacheTests(unittest.TestCase):
    """过期投影 TTL 缓存：读路径不扫盘，重算只在后台/写路径发生。"""

    def setUp(self):
        dr.reset_zip_stale_cache()

    def tearDown(self):
        dr.reset_zip_stale_cache()

    def _project(self, ws):
        return SimpleNamespace(
            id="p-proj",
            workspace_path=str(ws),
            delivery_review={"workspace_hash_at_pack": "packed"},
        )

    def test_read_only_miss_never_scans(self):
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as td:
            ws = Path(td) / "ws"
            ws.mkdir()
            p = self._project(ws)
            with patch.object(dr, "workspace_delivery_hash") as scan:
                self.assertFalse(dr.is_zip_stale_cached(p, compute=False))
                scan.assert_not_called()

    def test_compute_writes_cache_then_reads_hit(self):
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as td:
            ws = Path(td) / "ws"
            ws.mkdir()
            p = self._project(ws)
            with patch.object(dr, "workspace_delivery_hash", return_value="changed"):
                self.assertTrue(dr.is_zip_stale_cached(p))
            with patch.object(dr, "workspace_delivery_hash") as scan:
                self.assertTrue(dr.is_zip_stale_cached(p))
                self.assertTrue(dr.is_zip_stale_cached(p, compute=False))
                scan.assert_not_called()

    def test_prime_overrides_ttl_window(self):
        import tempfile

        with tempfile.TemporaryDirectory() as td:
            ws = Path(td) / "ws"
            ws.mkdir()
            p = self._project(ws)
            dr.prime_zip_stale(p, False)
            self.assertFalse(dr.is_zip_stale_cached(p, compute=False))
            self.assertFalse(dr.is_zip_stale_cached(p))

    def test_expired_entry_recomputes(self):
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as td:
            ws = Path(td) / "ws"
            ws.mkdir()
            p = self._project(ws)
            dr.prime_zip_stale(p, False)
            with patch.object(dr, "_ZIP_STALE_TTL_SEC", 0.0):
                with patch.object(dr, "workspace_delivery_hash", return_value="changed") as scan:
                    self.assertTrue(dr.is_zip_stale_cached(p))
                    scan.assert_called_once()


if __name__ == "__main__":
    unittest.main()
