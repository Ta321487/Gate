"""学生包胖骨架裁剪：未挂岛不得残留 Store；挂上的不得误删。"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from app.bake.pack_prune import (
    _fe_import_rels,
    _strip_absent_store_refs,
    _strip_type_usages,
    close_student_pack_before_gates,
    ensure_ai_assistant_routes,
    unwire_passthrough_enrichers,
    evaluate_pack_lean_gate,
    prune_student_pack,
    reseal_student_pack_after_baseline_heal,
    scan_factory_notes_leaks,
    scan_dangling_java_store_refs,
    scan_forbidden_island_files,
    scan_foreign_domain_comment_leaks,
    scan_missing_frontend_imports,
    scan_pack_branding_leaks,
    prune_shell_chrome_in_workspace,
    heal_missing_frontend_imports_from_baseline,
    scrub_factory_notes_from_source,
    scrub_factory_notes_in_workspace,
    scrub_pack_hygiene,
    scrub_pack_surfaces,
    scan_shell_chrome_leaks,
)
from app.bake.pack_source_rewrite import (
    collapse_unused_route_shells,
    scrub_java_fqcn_from_source,
    scan_java_fqcn_leaks,
)


REPO = Path(__file__).resolve().parents[2]
BASELINE_JAVA = (
    REPO
    / "skeletons/baseline/backend/src/main/java/com/thesis"
)
BASELINE_FE = REPO / "skeletons/baseline/frontend/src"


class PackPruneTests(unittest.TestCase):
    def test_scrub_java_fqcn_covers_util_time_not_only_map_of(self) -> None:
        """门禁对象是正文全类名，不局限 Map.of：util/time/io 都要收成短名。"""
        src = """package com.demo;
import java.util.HashMap;
public class T {
  Map m = java.util.Map.of("a", 1);
  List<String> xs = java.util.List.of();
  Object d = java.time.LocalDate.now();
  void f() { new java.util.ArrayList<String>(); }
  void g() {
    org.springframework.jdbc.support.KeyHolder kh =
        new org.springframework.jdbc.support.GeneratedKeyHolder();
  }
  String j() {
    return new com.fasterxml.jackson.databind.ObjectMapper().writeValueAsString(m);
  }
}
"""
        out = scrub_java_fqcn_from_source(src)
        # 正文不得再写全类名；import 行可以
        body = "\n".join(
            ln
            for ln in out.splitlines()
            if not ln.lstrip().startswith(("import ", "package "))
        )
        self.assertNotIn("java.util.", body)
        self.assertNotIn("java.time.", body)
        self.assertNotIn("org.springframework.", body)
        self.assertNotIn("com.fasterxml.jackson.", body)
        self.assertIn("Map.of(", body)
        self.assertIn("List.of()", body)
        self.assertIn("LocalDate.now()", body)
        self.assertIn("new ArrayList<", body)
        self.assertIn("KeyHolder kh", body)
        self.assertIn("new GeneratedKeyHolder()", body)
        self.assertIn("new ObjectMapper()", body)
        self.assertIn("import java.util.Map;", out)
        self.assertIn("import java.util.List;", out)
        self.assertIn("import java.time.LocalDate;", out)
        self.assertIn("import java.util.ArrayList;", out)
        self.assertIn("import org.springframework.jdbc.support.KeyHolder;", out)
        self.assertIn(
            "import org.springframework.jdbc.support.GeneratedKeyHolder;", out
        )
        self.assertIn("import com.fasterxml.jackson.databind.ObjectMapper;", out)

        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "ws"
            # _java_root 认 com/*/*/capability
            java = ws / "backend/src/main/java/com/demo/app/capability"
            java.mkdir(parents=True)
            dirty = java / "Dirty.java"
            dirty.write_text(src, encoding="utf-8")
            hits = scan_java_fqcn_leaks(ws)
            self.assertTrue(hits, "脏包须被扫到全类名")
            lean0 = evaluate_pack_lean_gate(ws, {"capabilities": ["archive"]})
            self.assertFalse(lean0["ok"])
            self.assertTrue(lean0["detail"].get("java_fqcn"))
            dirty.write_text(out, encoding="utf-8")
            self.assertEqual(scan_java_fqcn_leaks(ws), [])

    def test_shop_prunes_blind_box_and_exam(self) -> None:
        if not BASELINE_JAVA.is_dir():
            self.skipTest("baseline skeleton missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            java_dst = dest / "backend/src/main/java/com/demo/shop"
            fe_dst = dest / "frontend/src"
            java_dst.mkdir(parents=True)
            # 拷贝若干关键路径
            for rel in (
                "capability/BlindBoxStore.java",
                "capability/OrderStore.java",
                "capability/ArchiveStore.java",
                "capability/TicketStore.java",
                "capability/RecommendStore.java",
                "capability/BrowseHistoryStore.java",
                "config/TicketPolicy.java",
                "service/ExamStore.java",
                "service/SeatStore.java",
                "config/DomainRuntimeBinder.java",
                "controller/BlindBoxController.java",
                "controller/ExamController.java",
                "controller/OrderController.java",
                "controller/TicketController.java",
                "controller/BrowseHistoryController.java",
                "controller/GateController.java",
            ):
                src = BASELINE_JAVA / rel
                if not src.is_file():
                    continue
                out = java_dst / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, out)
            if (BASELINE_FE / "router/index.js").is_file():
                (fe_dst / "router").mkdir(parents=True, exist_ok=True)
                shutil.copy2(BASELINE_FE / "router/index.js", fe_dst / "router/index.js")
            for vue in (
                "views/admin/BlindPoolsAdmin.vue",
                "views/ExamPapers.vue",
                "views/admin/ExamPapersAdmin.vue",
                "views/user/SlotBook.vue",
                "views/user/MyCoupons.vue",
                "views/user/BrowseHistory.vue",
            ):
                src = BASELINE_FE / vue
                if src.is_file():
                    out = fe_dst / vue
                    out.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, out)
            for rel in (
                "capability/CouponStore.java",
                "capability/SlotStore.java",
                "controller/CouponController.java",
            ):
                src = BASELINE_JAVA / rel
                if src.is_file():
                    out = java_dst / rel
                    out.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src, out)

            spec = {
                "domain": "DOM-SHOP",
                "capabilities": [
                    "archive",
                    "order_lines",
                    "quota",
                    "wallet",
                    "dm",
                    "favorites",
                    "order_review",
                    "guestbook",
                ],
            }
            stats = prune_student_pack(dest, spec)
            self.assertGreater(stats["deleted_count"], 0)
            self.assertFalse((java_dst / "capability/BlindBoxStore.java").exists())
            self.assertFalse((java_dst / "service/ExamStore.java").exists())
            self.assertFalse((java_dst / "service/SeatStore.java").exists())
            self.assertFalse((java_dst / "capability/CouponStore.java").exists())
            self.assertFalse((java_dst / "capability/SlotStore.java").exists())
            self.assertFalse((java_dst / "capability/TicketStore.java").exists())
            self.assertFalse((java_dst / "config/TicketPolicy.java").exists())
            self.assertFalse((java_dst / "controller/TicketController.java").exists())
            self.assertFalse((fe_dst / "views/user/SlotBook.vue").exists())
            self.assertFalse((fe_dst / "views/user/MyCoupons.vue").exists())
            self.assertTrue((java_dst / "capability/OrderStore.java").exists())
            self.assertTrue((java_dst / "capability/ArchiveStore.java").exists())
            order = (java_dst / "capability/OrderStore.java").read_text(encoding="utf-8")
            self.assertNotIn("BlindBoxStore", order)
            self.assertNotIn("ExamStore", order)
            archive = (java_dst / "capability/ArchiveStore.java").read_text(encoding="utf-8")
            self.assertNotIn("TicketStore", archive)
            binder = (java_dst / "config/DomainRuntimeBinder.java").read_text(encoding="utf-8")
            self.assertNotIn("import com.thesis.capability.BlindBoxStore", binder)
            self.assertNotIn("BlindBoxStore.configure", binder)
            self.assertNotIn("TicketStore", binder)
            self.assertNotIn("TicketPolicy", binder)
            # 未挂 browse_history：删 Store 同时须抹 RecommendStore / binder，否则 javac 找不到符号
            self.assertFalse(
                (java_dst / "capability/BrowseHistoryStore.java").exists()
            )
            recommend = (java_dst / "capability/RecommendStore.java").read_text(
                encoding="utf-8"
            )
            self.assertNotIn("BrowseHistoryStore", recommend)
            self.assertNotIn("BrowseHistoryStore", binder)
            gate = (java_dst / "controller/GateController.java").read_text(encoding="utf-8")
            self.assertNotIn("TicketStore", gate)
            router = (fe_dst / "router/index.js").read_text(encoding="utf-8")
            self.assertNotIn("SlotBook.vue", router)
            self.assertNotIn("MyCoupons.vue", router)
            self.assertNotIn("MyTickets.vue", router)
            self.assertIn("const orderRoutes = [", router)
            self.assertNotIn("const ticketRoutes = [", router)
            self.assertNotIn("const slotRoutes = [", router)
            self.assertEqual(router.count("layouts/PortalLayout.vue"), 1)
            self.assertNotIn("function useTicketShell", router)
            # Vite 会静态解析 import()：裁掉 vue 后 enricher 体不得再留 BrowseHistory.vue
            self.assertFalse((fe_dst / "views/user/BrowseHistory.vue").exists())
            self.assertNotIn("BrowseHistory.vue", router)

    def test_fe_import_rels_normalizes_parent_paths(self) -> None:
        got = _fe_import_rels(
            "import ArchiveFieldControl from '../../components/ArchiveFieldControl.vue'\n"
            "import { x } from '@/utils/authEntry'\n"
        )
        self.assertIn("components/ArchiveFieldControl.vue", got)
        self.assertIn("utils/authEntry.js", got)

    def test_fe_import_rels_follows_sfc_src_siblings(self) -> None:
        """ArchiveBrowse.vue 拆出 setup.js/css 后，prune 须跟 src= 才能扫到组件 import。"""
        got = _fe_import_rels(
            '<script setup src="./ArchiveBrowse.setup.js"></script>\n'
            '<style scoped src="./ArchiveBrowse.css"></style>\n',
            from_rel="views/user/ArchiveBrowse.vue",
        )
        self.assertIn("views/user/ArchiveBrowse.setup.js", got)
        self.assertIn("views/user/ArchiveBrowse.css", got)
        nested = _fe_import_rels(
            "import EmptyHint from '../../components/EmptyHint.vue'\n",
            from_rel="views/user/ArchiveBrowse.setup.js",
        )
        self.assertIn("components/EmptyHint.vue", nested)

    def test_order_shell_keeps_one_route_table(self) -> None:
        src = (BASELINE_FE / "router/index.js").read_text(encoding="utf-8")
        out = collapse_unused_route_shells(src, "order")
        self.assertIn("const orderRoutes = [", out)
        self.assertIn("const specialRoutes = [", out)
        self.assertIn("const staffRoutes = {", out)
        self.assertNotIn("const ticketRoutes = [", out)
        self.assertNotIn("const slotRoutes = [", out)
        self.assertNotIn("const archiveTicketRoutes = [", out)
        self.assertNotIn("const archiveOnlyRoutes = [", out)
        self.assertNotIn("const baselineRoutes = [", out)
        self.assertNotIn("function useTicketShell", out)
        self.assertNotIn("function useOrderShell", out)
        self.assertIn("withPortalHub(orderRoutes)", out)
        self.assertEqual(out.count("layouts/PortalLayout.vue"), 1)
        self.assertIn("export default router", out)

        ticket = collapse_unused_route_shells(src, "ticket")
        self.assertIn("const ticketRoutes = [", ticket)
        self.assertIn("MyTickets.vue", ticket)
        self.assertIn("TicketsAdmin.vue", ticket)
        self.assertNotIn("const orderRoutes = [", ticket)
        self.assertEqual(ticket.count("layouts/PortalLayout.vue"), 1)

    def test_unreachable_page_drops_setup_and_css(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fe = Path(tmp) / "frontend" / "src"
            (fe / "router").mkdir(parents=True)
            (fe / "views/user").mkdir(parents=True)
            (fe / "views/admin").mkdir(parents=True)
            (fe / "router/index.js").write_text(
                "const orderRoutes = [\n"
                "  { path: '/', component: () => import('../layouts/PortalLayout.vue'), children: [\n"
                "    { path: 'archive', component: () => import('../views/user/ArchiveBrowse.vue') },\n"
                "  ]},\n"
                "]\n",
                encoding="utf-8",
            )
            for name in (
                "views/user/SlotBook",
                "views/user/MyTickets",
                "views/admin/TicketsAdmin",
                "views/admin/TicketRecordsAdmin",
            ):
                stem = fe / name
                stem.with_suffix(".vue").write_text("<template></template>\n", encoding="utf-8")
                stem.with_suffix(".setup.js").write_text("export default {}\n", encoding="utf-8")
                stem.with_suffix(".css").write_text(".x{}\n", encoding="utf-8")
            (fe / "views/user/ArchiveBrowse.vue").write_text(
                "<script setup src=\"./ArchiveBrowse.setup.js\"></script>\n"
                "<style scoped src=\"./ArchiveBrowse.css\"></style>\n",
                encoding="utf-8",
            )
            (fe / "views/user/ArchiveBrowse.setup.js").write_text("export default {}\n", encoding="utf-8")
            (fe / "views/user/ArchiveBrowse.css").write_text(".y{}\n", encoding="utf-8")
            prune_student_pack(
                Path(tmp),
                {"domain": "DOM-CINEMA", "capabilities": ["archive", "order_lines"]},
            )
            for name in (
                "views/user/SlotBook",
                "views/user/MyTickets",
                "views/admin/TicketsAdmin",
                "views/admin/TicketRecordsAdmin",
            ):
                for suf in (".vue", ".setup.js", ".css"):
                    self.assertFalse((fe / (name + suf)).exists(), name + suf)
            self.assertTrue((fe / "views/user/ArchiveBrowse.setup.js").is_file())
            self.assertTrue((fe / "views/user/ArchiveBrowse.css").is_file())

    def test_strip_absent_same_package_store_no_import(self) -> None:
        """AiBizContext 同包 DoclibStore/ExamStore 无 import 时也须抹掉。"""
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "com" / "campus" / "demo"
            (root / "capability").mkdir(parents=True)
            (root / "service").mkdir(parents=True)
            (root / "capability" / "OrderStore.java").write_text(
                "package com.campus.demo.capability;\npublic class OrderStore {}\n",
                encoding="utf-8",
            )
            (root / "service" / "AiBizContext.java").write_text("// placeholder\n", encoding="utf-8")
            src = """
package com.campus.demo.service;
import com.campus.demo.capability.OrderStore;
import com.campus.demo.capability.CouponStore;
public final class AiBizContext {
  public static String buildExcerpt(String q) {
    if (OrderStore.enabled()) return "o";
    if (wantCatalog(q)) {
      if (DoclibStore.enabled() && DoclibStore.ready()) return "d";
      return "cat";
    }
    if (wantExam(q) && ExamStore.enabled()) {
      appendExam();
    }
    if (wantCoupon(q) && CouponStore.enabled()) {
      return "c";
    }
    return null;
  }
  private static boolean wantCatalog(String q) { return q != null; }
  private static boolean wantExam(String q) { return false; }
  private static boolean wantCoupon(String q) { return false; }
  private static void appendExam() {}
}
"""
            out = _strip_absent_store_refs(root, src)
            self.assertIn("OrderStore", out)
            self.assertIn("wantCatalog", out)
            self.assertNotIn("DoclibStore", out)
            self.assertNotIn("ExamStore", out)
            self.assertNotIn("CouponStore", out)
            self.assertNotIn("wantExam", out)
            self.assertNotIn("appendExam", out)
            self.assertNotIn("&& false", out)

    def test_unpruned_aibiz_copy_is_p3lean_red_then_rewired(self) -> None:
        """基线整份 AiBizContext 覆进瘦包：p3lean 须红，prune 须按盘上 Store 抹掉。"""
        src = BASELINE_JAVA / "service/AiBizContext.java"
        if not src.is_file():
            self.skipTest("AiBizContext baseline missing")
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "ws"
            java_dst = dest / "backend/src/main/java/com/demo/shop"
            (java_dst / "capability").mkdir(parents=True)
            (java_dst / "service").mkdir(parents=True)
            for rel in (
                "capability/OrderStore.java",
                "capability/ArchiveStore.java",
            ):
                piece = BASELINE_JAVA / rel
                if piece.is_file():
                    shutil.copy2(piece, java_dst / rel)
            shutil.copy2(src, java_dst / "service/AiBizContext.java")
            spec = {
                "domain": "DOM-SHOP",
                "capabilities": ["archive", "order_lines", "ai_assistant"],
            }
            dangling = scan_dangling_java_store_refs(dest)
            self.assertTrue(
                any("CouponStore" in h for h in dangling), dangling
            )
            lean = evaluate_pack_lean_gate(dest, spec)
            self.assertFalse(lean["ok"])
            self.assertTrue(
                any("CouponStore" in h for h in lean["detail"]["dangling_stores"])
            )
            prune_student_pack(dest, spec)
            biz = (java_dst / "service/AiBizContext.java").read_text(encoding="utf-8")
            self.assertNotIn("CouponStore", biz)
            self.assertNotIn("DoclibStore", biz)
            self.assertNotIn("TicketStore", biz)
            self.assertNotIn("ExamStore", biz)
            self.assertEqual(
                [h for h in scan_dangling_java_store_refs(dest) if "AiBizContext" in h],
                [],
            )

    def test_strip_coupon_and_roster_ternary(self) -> None:
        loyalty = """
    public static Map<String, Object> matchCoupon(String username, String code, double amountYuan) {
        Map<String, Object> out = new LinkedHashMap<>();
        if (!couponEnabled || code == null || code.isBlank()) return out;
        if (!CouponStore.enabled()) {
            out.put("message", "券码无效");
            return out;
        }
        return CouponStore.matchForCheckout(username, code, amountYuan);
    }
    public static void onOrderCompleted(long orderId) {
        if (!pointsEnabled) return;
        LoyaltyStore.addPoints("u", 1, "x");
    }
"""
        out = _strip_type_usages(loyalty, "CouponStore")
        self.assertNotIn("CouponStore", out)
        self.assertIn('out.put("message", "券码无效");', out)
        self.assertIn("return out;", out)
        self.assertIn("if (!pointsEnabled) return;", out)
        self.assertNotIn("matchForCheckout", out)

        roster = """
        java.util.Set<String> onDuty = StaffRosterStore.enabled()
                ? StaffRosterStore.onDutyUsernames(java.time.LocalDate.now().toString())
                : java.util.Set.of();
"""
        out2 = _strip_type_usages(roster, "StaffRosterStore")
        self.assertNotIn("StaffRosterStore", out2)
        self.assertIn("Set.of()", out2)
        self.assertNotIn("java.util.Set.of()", out2)
        self.assertNotIn("java.util.Set<", out2)
        self.assertNotIn("false", out2.split("onDuty")[1][:40])

        # 称重未开：priceLineOf 内 if(enabled) 死掉后仍走件数×单价，禁止抹成 priced=item
        weigh = """
        public static Map priceLineOf(Map item, int qty, Map extra) {
            if (WeighSaleStore.enabled()) {
                return WeighSaleStore.priceLine(item, qty, extra);
            }
            double unit = unitPriceOf(item);
            Map out = new java.util.LinkedHashMap();
            out.put("lineYuan", unit * qty);
            return out;
        }
        Map priced = priceLineOf(item, qty, extra);
"""
        out3 = _strip_type_usages(weigh, "WeighSaleStore")
        self.assertNotIn("WeighSaleStore", out3)
        self.assertNotIn("priced = item", out3)
        self.assertIn("priceLineOf(item, qty, extra)", out3)
        self.assertIn('out.put("lineYuan"', out3)

        seat = """
        String st = "x";
        if (SeatStore.enabled()) {
            SeatStore.assertOrderRefundOpen(orderId);
        } else if (!"shipped".equals(st)) {
            throw new IllegalStateException("仅已发货及之后状态可申请售后");
        }
"""
        out4 = _strip_type_usages(seat, "SeatStore")
        self.assertNotIn("SeatStore", out4)
        self.assertIn('if (!"shipped".equals(st))', out4)
        self.assertNotIn("else if", out4)

        oneline = "        if (BlindBoxStore.enabled()) BlindBoxStore.ensureSchema();\n"
        out5 = _strip_type_usages(oneline, "BlindBoxStore")
        self.assertNotIn("BlindBoxStore", out5)
        self.assertNotIn("if (false)", out5)
        self.assertNotIn("null;", out5)

        sched = """
            int n = TicketStore.autoPassStalePending();
            if (n > 0) log.info("auto-passed {}", n);
            int m = TicketStore.autoRejectStalePeerPending();
            if (m > 0) log.info("auto-rejected {}", m);
"""
        out6 = _strip_type_usages(sched, "TicketStore")
        self.assertNotIn("TicketStore", out6)
        self.assertIn("int n = 0", out6)
        self.assertIn("int m = 0", out6)
        self.assertNotIn("= null", out6)

        # 工作台：dashboard/chartStats 须抹成空 Map，禁止 putAll(null) 锁死 KPI
        dash = """
        if (TicketStore.enabled()) {
            m.putAll(TicketStore.dashboard(userRole, uid, superAdmin));
            charts.putAll(TicketStore.chartStats());
        } else {
            m.putAll(TicketStore.dashboard(userRole, uid, superAdmin));
        }
"""
        out_dash = _strip_type_usages(dash, "TicketStore")
        self.assertNotIn("TicketStore", out_dash)
        self.assertNotIn("putAll(null)", out_dash.replace(" ", ""))
        self.assertIn("Map.of()", out_dash)
        self.assertNotIn("java.util.Map.of()", out_dash)

        # 预约+未挂寄养：if (enabled) 岛路径 else 主路径 —— else 体必须留下
        boarding = """
        Map<String, Object> slot;
        if (BoardingStore.enabled()) {
            BoardingStore.assertStay(early);
            if (slotId > 0) {
                Map<String, Object> picked = getSlot(slotId);
                if (picked != null) stayItemId = 1L;
            }
            slotId = BoardingStore.holdFrom(early, stayItemId);
            rangeHeld = true;
            slot = getSlot(slotId);
        } else {
            slot = getSlot(slotId);
        }
        if (slot == null) throw new IllegalArgumentException("时段不存在");
        if (isPastSlot(slot)) {
            if (rangeHeld) BoardingStore.releaseRange(stayItemId, stayFromHeld, stayToHeld);
            throw new IllegalStateException("该时段已过，不可预约");
        }
        } catch (RuntimeException e) {
            if (rangeHeld) BoardingStore.releaseRange(stayItemId, stayFromHeld, stayToHeld);
            else db().update(
                    "UPDATE slot SET booked=GREATEST(booked-1,0) WHERE id=?", slotId);
            throw e;
        }
"""
        out7 = _strip_type_usages(boarding, "BoardingStore")
        self.assertNotIn("BoardingStore", out7)
        self.assertIn("slot = getSlot(slotId)", out7)
        self.assertIn('throw new IllegalArgumentException("时段不存在")', out7)
        self.assertNotRegex(out7, r"\bif\s*\([^)]*\)\s*null\s*;")
        self.assertNotIn("if (false)", out7)
        # 悬空 else 禁止；回滚名额须在 !(rangeHeld) 下保留
        self.assertNotRegex(out7, r"(?m)^\s*else\b")
        self.assertIn("UPDATE slot SET booked=GREATEST(booked-1,0)", out7)
        self.assertIn("if (!(rangeHeld))", out7)

        # releaseStay 布尔谓词：if (!releaseStay) 回滚名额 —— 抹成 false 后须留下回滚
        release_stay = """
        if (!BoardingStore.releaseStay(RESV, SLOT, resvId)) {
            db().update("UPDATE slot SET booked=GREATEST(booked-1,0) WHERE id=?", slotId);
        }
"""
        out8 = _strip_type_usages(release_stay, "BoardingStore")
        self.assertNotIn("BoardingStore", out8)
        self.assertNotIn("if (!null)", out8)
        self.assertNotIn("if (null)", out8)
        self.assertIn("UPDATE slot SET booked=GREATEST(booked-1,0)", out8)

    def test_exam_domain_keeps_exam_store(self) -> None:
        if not BASELINE_JAVA.is_dir():
            self.skipTest("baseline skeleton missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            java_dst = dest / "backend/src/main/java/com/demo/exam"
            java_dst.mkdir(parents=True)
            for rel in ("service/ExamStore.java", "capability/OrderStore.java"):
                src = BASELINE_JAVA / rel
                if not src.is_file():
                    continue
                out = java_dst / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, out)
            prune_student_pack(
                dest,
                {"domain": "DOM-EXAM", "capabilities": ["archive", "exam", "content"]},
            )
            self.assertTrue((java_dst / "service/ExamStore.java").exists())

    def test_ticket_flow_keeps_ticket_store(self) -> None:
        if not BASELINE_JAVA.is_dir():
            self.skipTest("baseline skeleton missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            java_dst = dest / "backend/src/main/java/com/demo/borrow"
            java_dst.mkdir(parents=True)
            for rel in (
                "capability/TicketStore.java",
                "capability/ArchiveStore.java",
                "config/TicketPolicy.java",
                "controller/TicketController.java",
                "service/ExamStore.java",
            ):
                src = BASELINE_JAVA / rel
                if not src.is_file():
                    continue
                out = java_dst / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, out)
            prune_student_pack(
                dest,
                {
                    "domain": "DOM-LIBRARY",
                    "capabilities": ["archive", "ticket_flow", "content", "org_users"],
                },
            )
            self.assertTrue((java_dst / "capability/TicketStore.java").exists())
            self.assertTrue((java_dst / "config/TicketPolicy.java").exists())
            self.assertTrue((java_dst / "controller/TicketController.java").exists())
            self.assertFalse((java_dst / "service/ExamStore.java").exists())

    def test_p3lean_blocks_forbidden_leftovers(self) -> None:
        if not BASELINE_JAVA.is_dir():
            self.skipTest("baseline skeleton missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            java_dst = dest / "backend/src/main/java/com/demo/shop"
            java_dst.mkdir(parents=True)
            for rel in (
                "capability/OrderStore.java",
                "capability/BlindBoxStore.java",
                "service/ExamStore.java",
            ):
                src = BASELINE_JAVA / rel
                if not src.is_file():
                    continue
                out = java_dst / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, out)
            spec = {
                "domain": "DOM-SHOP",
                "capabilities": ["archive", "order_lines", "quota", "wallet"],
            }
            hits = scan_forbidden_island_files(dest, spec)
            self.assertTrue(any("BlindBox" in h for h in hits))
            self.assertTrue(any("Exam" in h for h in hits))
            lean = evaluate_pack_lean_gate(dest, spec)
            self.assertFalse(lean["ok"])
            prune_student_pack(dest, spec)
            self.assertEqual(scan_forbidden_island_files(dest, spec), [])
            self.assertTrue(evaluate_pack_lean_gate(dest, spec)["ok"])

    def test_invite_codes_pruned_when_opening_unwanted(self) -> None:
        """开题未挂邀请码：码池 Store/管理页/路由/注册核销一并裁掉。"""
        if not BASELINE_JAVA.is_dir() or not BASELINE_FE.is_dir():
            self.skipTest("baseline skeleton missing")
        store = BASELINE_JAVA / "service/InviteCodeStore.java"
        auth = BASELINE_JAVA / "controller/AuthController.java"
        sess = BASELINE_JAVA / "controller/AuthSessionController.java"
        vue = BASELINE_FE / "views/admin/InviteCodesAdmin.vue"
        router_src = BASELINE_FE / "router/index.js"
        if not all(p.is_file() for p in (store, auth, sess, vue, router_src)):
            self.skipTest("invite baseline missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            java_dst = dest / "backend/src/main/java/com/demo/shop"
            fe_dst = dest / "frontend/src"
            java_dst.mkdir(parents=True)
            for rel, src in (
                ("service/InviteCodeStore.java", store),
                ("controller/AuthController.java", auth),
                ("controller/AuthSessionController.java", sess),
                ("capability/OrderStore.java", BASELINE_JAVA / "capability/OrderStore.java"),
            ):
                out = java_dst / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, out)
            vue_out = fe_dst / "views/admin/InviteCodesAdmin.vue"
            vue_out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(vue, vue_out)
            router = fe_dst / "router/index.js"
            router.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(router_src, router)
            menu_routes = BASELINE_FE / "utils/menuRoutes.js"
            if menu_routes.is_file():
                mr_out = fe_dst / "utils/menuRoutes.js"
                mr_out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(menu_routes, mr_out)
            spec = {
                "domain": "DOM-SHOP",
                "capabilities": ["archive", "order_lines", "quota", "wallet"],
                "schema": {
                    "authPolicy": {"requireInvite": 0},
                    "menus": {"admin": [{"key": "products", "title": "商品"}]},
                },
            }
            self.assertTrue(
                any("InviteCode" in h for h in scan_forbidden_island_files(dest, spec))
            )
            prune_student_pack(dest, spec)
            self.assertFalse((java_dst / "service/InviteCodeStore.java").is_file())
            self.assertFalse(vue_out.is_file())
            auth_txt = (java_dst / "controller/AuthController.java").read_text(
                encoding="utf-8"
            )
            self.assertNotIn("InviteCodeStore", auth_txt)
            self.assertNotIn("consumeOrThrow", auth_txt)
            sess_txt = (java_dst / "controller/AuthSessionController.java").read_text(
                encoding="utf-8"
            )
            self.assertNotIn("InviteCodeStore", sess_txt)
            self.assertNotIn("invite-codes", sess_txt)
            rt = router.read_text(encoding="utf-8")
            self.assertNotIn("InviteCodesAdmin.vue", rt)
            self.assertNotIn("invite-codes", rt)
            if (fe_dst / "utils/menuRoutes.js").is_file():
                self.assertNotIn(
                    "invite_codes",
                    (fe_dst / "utils/menuRoutes.js").read_text(encoding="utf-8"),
                )
            self.assertEqual(scan_forbidden_island_files(dest, spec), [])

        # 开题明确要邀请码时保留（独立工作区，避免上轮已 scrub 路由导致 orphan 误删）
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            java_dst = dest / "backend/src/main/java/com/demo/shop"
            fe_dst = dest / "frontend/src"
            java_dst.mkdir(parents=True)
            for rel, src in (
                ("service/InviteCodeStore.java", store),
                ("controller/AuthController.java", auth),
                ("capability/OrderStore.java", BASELINE_JAVA / "capability/OrderStore.java"),
            ):
                out = java_dst / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, out)
            vue_out = fe_dst / "views/admin/InviteCodesAdmin.vue"
            vue_out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(vue, vue_out)
            router = fe_dst / "router/index.js"
            router.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(router_src, router)
            keep_spec = {
                "domain": "DOM-SHOP",
                "capabilities": ["archive", "order_lines", "quota", "wallet"],
                "schema": {
                    "authPolicy": {"requireInvite": 1},
                    "menus": {
                        "admin": [
                            {"key": "invite_codes", "title": "邀请码"},
                            {"key": "products", "title": "商品"},
                        ]
                    },
                },
            }
            prune_student_pack(dest, keep_spec)
            self.assertTrue((java_dst / "service/InviteCodeStore.java").is_file())
            self.assertTrue(vue_out.is_file())
            self.assertIn("InviteCodesAdmin.vue", router.read_text(encoding="utf-8"))

    def test_parking_pass_pruned_when_schema_off(self) -> None:
        """未开 parkingPass：次卡 Store/页/路由一并裁掉；PARKING 域打开则保留。"""
        if not BASELINE_JAVA.is_dir() or not BASELINE_FE.is_dir():
            self.skipTest("baseline skeleton missing")
        store = BASELINE_JAVA / "service/ParkingPassStore.java"
        ctrl = BASELINE_JAVA / "controller/ParkingPassController.java"
        binder = BASELINE_JAVA / "config/DomainRuntimeBinder.java"
        slot = BASELINE_JAVA / "capability/SlotStore.java"
        vue_u = BASELINE_FE / "views/user/ParkingPasses.vue"
        vue_a = BASELINE_FE / "views/admin/ParkingPassAdmin.vue"
        router_src = BASELINE_FE / "router/index.js"
        if not all(p.is_file() for p in (store, ctrl, binder, slot, vue_u, vue_a, router_src)):
            self.skipTest("parking-pass baseline missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            java_dst = dest / "backend/src/main/java/com/demo/shop"
            fe_dst = dest / "frontend/src"
            java_dst.mkdir(parents=True)
            for rel, src in (
                ("service/ParkingPassStore.java", store),
                ("controller/ParkingPassController.java", ctrl),
                ("config/DomainRuntimeBinder.java", binder),
                ("capability/SlotStore.java", slot),
            ):
                out = java_dst / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, out)
            for rel, src in (
                ("views/user/ParkingPasses.vue", vue_u),
                ("views/admin/ParkingPassAdmin.vue", vue_a),
            ):
                out = fe_dst / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, out)
            router = fe_dst / "router/index.js"
            router.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(router_src, router)
            menu_routes = BASELINE_FE / "utils/menuRoutes.js"
            if menu_routes.is_file():
                mr_out = fe_dst / "utils/menuRoutes.js"
                mr_out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(menu_routes, mr_out)
            # 挂 slot_reserve 留住 SlotStore，专门验次卡引用被抹掉（而非整岛删掉预约）
            spec = {
                "domain": "DOM-SHOP",
                "capabilities": ["archive", "order_lines", "quota", "wallet", "slot_reserve"],
                "schema": {"parkingPass": False, "menus": {"admin": [], "user": []}},
            }
            self.assertTrue(
                any("ParkingPass" in h for h in scan_forbidden_island_files(dest, spec))
            )
            prune_student_pack(dest, spec)
            self.assertFalse((java_dst / "service/ParkingPassStore.java").is_file())
            self.assertFalse((java_dst / "controller/ParkingPassController.java").is_file())
            self.assertFalse((fe_dst / "views/user/ParkingPasses.vue").is_file())
            self.assertFalse((fe_dst / "views/admin/ParkingPassAdmin.vue").is_file())
            binder_txt = (java_dst / "config/DomainRuntimeBinder.java").read_text(
                encoding="utf-8"
            )
            self.assertNotIn("ParkingPassStore", binder_txt)
            slot_txt = (java_dst / "capability/SlotStore.java").read_text(encoding="utf-8")
            self.assertNotIn("ParkingPassStore", slot_txt)
            rt = router.read_text(encoding="utf-8")
            self.assertNotIn("ParkingPasses.vue", rt)
            self.assertNotIn("ParkingPassAdmin.vue", rt)
            if (fe_dst / "utils/menuRoutes.js").is_file():
                mr = (fe_dst / "utils/menuRoutes.js").read_text(encoding="utf-8")
                self.assertNotIn("parking_pass", mr)
            self.assertEqual(scan_forbidden_island_files(dest, spec), [])

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            java_dst = dest / "backend/src/main/java/com/demo/park"
            fe_dst = dest / "frontend/src"
            java_dst.mkdir(parents=True)
            for rel, src in (
                ("service/ParkingPassStore.java", store),
                ("controller/ParkingPassController.java", ctrl),
            ):
                out = java_dst / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, out)
            vue_out = fe_dst / "views/user/ParkingPasses.vue"
            vue_out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(vue_u, vue_out)
            keep_spec = {
                "domain": "DOM-PARKING",
                "capabilities": ["archive", "slot_reserve"],
                "schema": {"parkingPass": True},
            }
            prune_student_pack(dest, keep_spec)
            self.assertTrue((java_dst / "service/ParkingPassStore.java").is_file())
            self.assertTrue(vue_out.is_file())

    def test_patient_profile_pruned_when_schema_off(self) -> None:
        """未开 patientProfile：就诊人 Store/页裁掉；开则保留。"""
        if not BASELINE_JAVA.is_dir() or not BASELINE_FE.is_dir():
            self.skipTest("baseline skeleton missing")
        store = BASELINE_JAVA / "service/PatientProfileStore.java"
        ctrl = BASELINE_JAVA / "controller/PatientProfileController.java"
        vue = BASELINE_FE / "views/user/PatientProfiles.vue"
        if not all(p.is_file() for p in (store, ctrl, vue)):
            self.skipTest("patient-profile baseline missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            java_dst = dest / "backend/src/main/java/com/demo/shop"
            fe_dst = dest / "frontend/src"
            for rel, src in (
                ("service/PatientProfileStore.java", store),
                ("controller/PatientProfileController.java", ctrl),
            ):
                out = java_dst / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, out)
            vue_out = fe_dst / "views/user/PatientProfiles.vue"
            vue_out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(vue, vue_out)
            spec = {
                "domain": "DOM-SHOP",
                "capabilities": ["archive", "order_lines"],
                "schema": {"patientProfile": False},
            }
            prune_student_pack(dest, spec)
            self.assertFalse((java_dst / "service/PatientProfileStore.java").is_file())
            self.assertFalse(vue_out.is_file())
            self.assertEqual(
                [h for h in scan_forbidden_island_files(dest, spec) if "PatientProfile" in h],
                [],
            )
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            java_dst = dest / "backend/src/main/java/com/demo/hosp"
            fe_dst = dest / "frontend/src"
            out = java_dst / "service/PatientProfileStore.java"
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(store, out)
            vue_out = fe_dst / "views/user/PatientProfiles.vue"
            vue_out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(vue, vue_out)
            keep = {
                "domain": "DOM-HOSPITAL",
                "capabilities": ["archive", "slot_reserve"],
                "schema": {"patientProfile": True},
            }
            prune_student_pack(dest, keep)
            self.assertTrue(out.is_file())
            self.assertTrue(vue_out.is_file())

    def test_shop_keeps_ticket_dashboard_workbench(self) -> None:
        """未挂 ticket_flow 仍保留仪表盘；p3lean 不得当残留毒区。"""
        if not BASELINE_JAVA.is_dir() or not BASELINE_FE.is_dir():
            self.skipTest("baseline skeleton missing")
        dash_java = BASELINE_JAVA / "controller/TicketDashboardController.java"
        dash_vue = BASELINE_FE / "views/admin/TicketDashboard.vue"
        ticket_store = BASELINE_JAVA / "capability/TicketStore.java"
        if not dash_java.is_file() or not dash_vue.is_file():
            self.skipTest("TicketDashboard baseline missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            java_dst = dest / "backend/src/main/java/com/demo/shop"
            fe_dst = dest / "frontend/src"
            java_dst.mkdir(parents=True)
            fe_dst.mkdir(parents=True)
            for rel, src in (
                ("controller/TicketDashboardController.java", dash_java),
                ("capability/TicketStore.java", ticket_store),
                ("capability/OrderStore.java", BASELINE_JAVA / "capability/OrderStore.java"),
            ):
                if not src.is_file():
                    continue
                out = java_dst / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, out)
            vue_out = fe_dst / "views/admin/TicketDashboard.vue"
            vue_out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dash_vue, vue_out)
            charts = BASELINE_FE / "components/DashboardCharts.vue"
            if charts.is_file():
                charts_out = fe_dst / "components/DashboardCharts.vue"
                charts_out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(charts, charts_out)
            spec = {
                "domain": "DOM-SHOP",
                "capabilities": ["archive", "order_lines", "quota", "wallet"],
            }
            # 登记在 ticket 岛内时，lean 也不得误杀工作台
            hits_before = scan_forbidden_island_files(dest, spec)
            self.assertFalse(
                any("TicketDashboard" in h for h in hits_before),
                hits_before,
            )
            self.assertTrue(any("TicketStore" in h for h in hits_before), hits_before)
            # 路由默认进工作台；裁岛不得把 dashboard 路由项 scrub 掉
            router = fe_dst / "router/index.js"
            router.parent.mkdir(parents=True, exist_ok=True)
            router.write_text(
                "export default [{ path: '/admin', children: [\n"
                "  { path: '', redirect: '/admin/dashboard' },\n"
                "  { path: 'dashboard', component: () => "
                "import('../views/admin/TicketDashboard.vue') },\n"
                "  { path: 'tickets', component: () => "
                "import('../views/admin/TicketsAdmin.vue') },\n"
                "] }]\n",
                encoding="utf-8",
            )
            tickets_vue = fe_dst / "views/admin/TicketsAdmin.vue"
            tickets_vue.write_text("<template></template>\n", encoding="utf-8")
            prune_student_pack(dest, spec)
            # 无 ticket_flow：工作台改名为 AdminDashboard（policy_lean），不得再留 Ticket* 文件名
            self.assertTrue(
                (java_dst / "controller/AdminDashboardController.java").is_file()
            )
            self.assertTrue((fe_dst / "views/admin/AdminDashboard.vue").is_file())
            self.assertFalse(
                (java_dst / "controller/TicketDashboardController.java").is_file()
            )
            self.assertFalse((fe_dst / "views/admin/TicketDashboard.vue").is_file())
            self.assertTrue((fe_dst / "components/DashboardCharts.vue").is_file())
            self.assertFalse((java_dst / "capability/TicketStore.java").is_file())
            rt = router.read_text(encoding="utf-8")
            self.assertIn("AdminDashboard.vue", rt)
            self.assertIn("path: 'dashboard'", rt)
            self.assertNotIn("TicketsAdmin.vue", rt)
            self.assertEqual(scan_forbidden_island_files(dest, spec), [])
            self.assertTrue(evaluate_pack_lean_gate(dest, spec)["ok"])

    def test_prune_restores_missing_workbench_keep(self) -> None:
        """手删 TicketDashboard 后 prune 须从基线回补（名带 Ticket 不等于 ticket 岛）。"""
        from app.bake.pack_prune import ensure_workbench_keep_from_baseline

        if not BASELINE_JAVA.is_dir() or not BASELINE_FE.is_dir():
            self.skipTest("baseline skeleton missing")
        dash_java = BASELINE_JAVA / "controller/TicketDashboardController.java"
        dash_vue = BASELINE_FE / "views/admin/TicketDashboard.vue"
        if not dash_java.is_file() or not dash_vue.is_file():
            self.skipTest("TicketDashboard baseline missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            java_dst = dest / "backend/src/main/java/com/demo/shop"
            fe_dst = dest / "frontend/src"
            (java_dst / "controller").mkdir(parents=True)
            (java_dst / "capability").mkdir(parents=True)
            (java_dst / "service").mkdir(parents=True)
            (fe_dst / "views/admin").mkdir(parents=True)
            (fe_dst / "components").mkdir(parents=True)
            # 故意不放工作台；常驻 Store 占位，缺 TicketStore 以验证回补后剥离
            (java_dst / "config").mkdir(parents=True)
            (java_dst / "config" / ".keep").write_text("", encoding="utf-8")
            for rel in (
                "capability/ArchiveStore.java",
                "capability/OrderStore.java",
                "service/SiteStatStore.java",
                "service/UserStore.java",
            ):
                p = java_dst / rel
                p.write_text(f"public class {p.stem} {{}}\n", encoding="utf-8")
            router = fe_dst / "router/index.js"
            router.parent.mkdir(parents=True, exist_ok=True)
            router.write_text(
                "export default [{ path: '/admin', children: [\n"
                "  { path: 'dashboard', component: () => "
                "import('../views/admin/TicketDashboard.vue') },\n"
                "] }]\n",
                encoding="utf-8",
            )
            healed = ensure_workbench_keep_from_baseline(dest)
            self.assertTrue(any("TicketDashboard.vue" in h for h in healed), healed)
            self.assertTrue(
                any("TicketDashboardController.java" in h for h in healed), healed
            )
            self.assertTrue((fe_dst / "views/admin/TicketDashboard.vue").is_file())
            self.assertTrue((fe_dst / "components/DashboardCharts.vue").is_file())
            ctrl = java_dst / "controller/TicketDashboardController.java"
            self.assertTrue(ctrl.is_file())
            body = ctrl.read_text(encoding="utf-8")
            self.assertIn("package com.demo.shop.controller;", body)
            self.assertNotIn("com.thesis", body)
            # 无 TicketStore.java 时不得残留 import，否则 Spring 起不来 → 前端「No static resource」
            self.assertNotRegex(body, r"import\s+[\w.]+\.TicketStore\s*;")
            self.assertIn("OrderStore", body)
            self.assertIn("ArchiveStore", body)

    def test_scrub_factory_notes_keeps_code_drops_factory_comments(self) -> None:
        src = (
            "// 开题挂了才出\n"
            "export const X = 1; // 正常说明\n"
            "const u = 'http://example.com/path'; // keep url\n"
            "/* §3 工厂注记 */\n"
            "const y = 2;\n"
            "<!-- bake 注入 -->\n"
            "<div/>\n"
            "/** 页脚短句：跟领域皮走 */\n"
            "// 避免把 {{x}} 打进学生包\n"
            "/* 填岛冲掉后店长看不到；档案/单据；同真源 */\n"
            "/** 招聘/房源等开题写了分享；市面不摆工具台 */\n"
            "/* 见 docs/vue-split-batch.md；基线 Vite；双通道；一个包 */\n"
            "/* 管理端为真源；禁止双源拼帧；工程生成；MyBatis 叠层 */\n"
            "// keep: baked banners are fine in comments\n"
            "const z = 3;\n"
        )
        out = scrub_factory_notes_from_source(src)
        self.assertNotIn("开题", out)
        self.assertNotIn("§3", out)
        self.assertNotIn("bake 注入", out)
        self.assertNotIn("领域皮", out)
        self.assertNotIn("学生包", out)
        self.assertNotIn("填岛", out)
        self.assertNotIn("同真源", out)
        self.assertNotIn("档案/单据", out)
        self.assertNotIn("vue-split-batch", out)
        self.assertNotIn("招聘/房源", out)
        self.assertNotIn("为真源", out)
        self.assertNotIn("双源", out)
        self.assertNotIn("工程生成", out)
        self.assertNotIn("叠层", out)
        self.assertIn("// keep: baked banners are fine in comments", out)
        self.assertIn("export const X = 1;", out)
        self.assertIn("// 正常说明", out)
        self.assertIn("http://example.com/path", out)
        self.assertIn("const y = 2;", out)
        self.assertIn("const z = 3;", out)

    def test_scrub_rewrites_architecture_javadoc_to_student_voice(self) -> None:
        """类头说明书腔改成学生可写注释，不是只删留白。"""
        src = (
            "/**\n"
            " * 能力 archive：分类 + 业务对象 CRUD / 检索 / 库存字段。\n"
            " * 默认表名兼容 LIBRARY（category / book）；其它领域可 bind 换表。\n"
            " */\n"
            "public final class ArchiveStore {}\n"
            "/** 收货地址簿：商城 / 点餐 / 交易壳共用。 */\n"
            "public final class AddressStore {}\n"
            "/** 注册等字段多时加宽面板，便于分栏 */\n"
            "const wide = true\n"
        )
        out = scrub_factory_notes_from_source(src)
        self.assertNotIn("能力 archive", out)
        self.assertNotIn("LIBRARY", out)
        self.assertNotIn("bind 换表", out)
        self.assertNotIn("交易壳", out)
        self.assertNotIn("分栏", out)
        self.assertIn("分类、业务资料与库存", out)
        self.assertIn("收货地址，下单时选用", out)
        self.assertIn("方便左右排开", out)
        self.assertIn("public final class ArchiveStore", out)

    def test_scrub_factory_notes_covers_frontend_root_plugin(self) -> None:
        """frontend/vue-script-setup-src.js 在 src 外，也须抹并被门禁扫到。"""
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            fe = dest / "frontend"
            fe.mkdir(parents=True)
            plugin = fe / "vue-script-setup-src.js"
            plugin.write_text(
                "/** 学生包 / 基线 Vite；见 docs/vue-split-batch.md */\n"
                "export function vueScriptSetupSrc() { return {} }\n",
                encoding="utf-8",
            )
            (fe / "src").mkdir(parents=True)
            self.assertIn("fe:vue-script-setup-src.js", scan_factory_notes_leaks(dest))
            touched = scrub_factory_notes_in_workspace(dest)
            self.assertIn("fe:vue-script-setup-src.js", touched)
            self.assertEqual(scan_factory_notes_leaks(dest), [])
            body = plugin.read_text(encoding="utf-8")
            self.assertNotIn("学生包", body)
            self.assertIn("vueScriptSetupSrc", body)

    def test_prune_shell_chrome_drops_side_rail_for_storefront(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            fe = dest / "frontend" / "src"
            (fe / "components").mkdir(parents=True)
            (fe / "layouts").mkdir(parents=True)
            (fe / "components" / "PortalSideRail.vue").write_text(
                "<template><aside/></template>\n", encoding="utf-8"
            )
            (fe / "layouts" / "PortalLayout.vue").write_text(
                "import PortalSideRail from '../components/PortalSideRail.vue'\n",
                encoding="utf-8",
            )
            spec = {"domain": "DOM-HOSPITAL", "shell_nav_style": "storefront"}
            self.assertTrue(scan_shell_chrome_leaks(dest, spec))
            deleted = prune_shell_chrome_in_workspace(dest, spec)
            self.assertIn("vue:components/PortalSideRail.vue", deleted)
            self.assertFalse((fe / "components" / "PortalSideRail.vue").is_file())
            self.assertEqual(scan_shell_chrome_leaks(dest, spec), [])

    def test_scrub_factory_notes_in_workspace_clears_listed_leaks(self) -> None:
        """门禁曾列的 js/css/vue 注记路径，工作区一键抹后须空。"""
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            fe = dest / "frontend" / "src"
            for rel in (
                "main.js",
                "router/index.js",
                "styles/accountFace.css",
                "styles/layout.css",
                "utils/notify.js",
                "utils/portalShellNav.js",
                "views/Profile.vue",
            ):
                path = fe / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(
                    f"/* 开题 · §3 · 软皮 · 工厂腔 */\nexport const _{rel.replace('/', '_').replace('.', '_')} = 1\n",
                    encoding="utf-8",
                )
            self.assertGreaterEqual(len(scan_factory_notes_leaks(dest)), 7)
            touched = scrub_factory_notes_in_workspace(dest)
            self.assertGreaterEqual(len(touched), 7)
            self.assertEqual(scan_factory_notes_leaks(dest), [])

    def test_prune_drops_side_rail_when_not_marketplace(self) -> None:
        if not BASELINE_FE.is_dir():
            self.skipTest("baseline skeleton missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            fe_dst = dest / "frontend/src"
            (fe_dst / "components").mkdir(parents=True)
            (fe_dst / "layouts").mkdir(parents=True)
            (fe_dst / "router").mkdir(parents=True)
            rail_src = BASELINE_FE / "components/PortalSideRail.vue"
            layout_src = BASELINE_FE / "layouts/PortalLayout.vue"
            if not rail_src.is_file() or not layout_src.is_file():
                self.skipTest("PortalSideRail/PortalLayout missing")
            shutil.copy2(rail_src, fe_dst / "components/PortalSideRail.vue")
            shutil.copy2(layout_src, fe_dst / "layouts/PortalLayout.vue")
            (fe_dst / "router/index.js").write_text(
                "export default [{ path: '/', component: () => "
                "import('../layouts/PortalLayout.vue') }]\n",
                encoding="utf-8",
            )
            util = fe_dst / "utils/portalShellNav.js"
            util.parent.mkdir(parents=True, exist_ok=True)
            util.write_text(
                "/** 开题 schemaMenus；§3 摆法 */\n"
                "export function classifyPortalMenus() { return {}; }\n",
                encoding="utf-8",
            )
            spec = {
                "domain": "DOM-LIBRARY",
                "shell_nav_style": "storefront",
                "capabilities": ["archive", "ticket_flow", "content"],
            }
            stats = prune_student_pack(dest, spec)
            self.assertFalse((fe_dst / "components/PortalSideRail.vue").is_file())
            layout = (fe_dst / "layouts/PortalLayout.vue").read_text(encoding="utf-8")
            self.assertNotIn("PortalSideRail", layout)
            util_txt = util.read_text(encoding="utf-8")
            self.assertNotIn("开题", util_txt)
            self.assertNotIn("§3", util_txt)
            self.assertIn("classifyPortalMenus", util_txt)
            self.assertGreaterEqual(stats.get("notes_scrubbed_count", 0), 1)

    def test_zip_final_confirm_fails_on_factory_notes_or_rail(self) -> None:
        """p3lean：注记未抹或误带 SideRail → ZIP 不得过。"""
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            fe = dest / "frontend/src"
            (fe / "utils").mkdir(parents=True)
            (fe / "components").mkdir(parents=True)
            (fe / "router").mkdir(parents=True)
            (fe / "router/index.js").write_text("export default []\n", encoding="utf-8")
            dirty = fe / "utils/portalShellNav.js"
            dirty.write_text(
                "/** 开题 schemaMenus §3 */\nexport const X = 1\n",
                encoding="utf-8",
            )
            (fe / "components/PortalSideRail.vue").write_text(
                "<template><aside/></template>\n",
                encoding="utf-8",
            )
            spec = {
                "domain": "DOM-LIBRARY",
                "shell_nav_style": "storefront",
                "capabilities": ["archive", "content"],
            }
            # 未跑 prune：lean 应红
            lean = evaluate_pack_lean_gate(dest, spec)
            self.assertFalse(lean["ok"])
            detail = lean.get("detail") or {}
            self.assertTrue(detail.get("factory_notes") or detail.get("chrome"))
            self.assertTrue(scan_factory_notes_leaks(dest))

            # prune 后应绿
            prune_student_pack(dest, spec)
            lean2 = evaluate_pack_lean_gate(dest, spec)
            self.assertTrue(lean2["ok"], lean2.get("desc"))
            self.assertFalse((fe / "components/PortalSideRail.vue").is_file())
            self.assertEqual(scan_factory_notes_leaks(dest), [])

    def test_trade_binder_rewrite_is_not_a_factory_note(self) -> None:
        """lean 在注记抹除之后整文件重写 Binder，生成注释不得再触发 p3lean。"""
        from app.bake.policy_lean import render_trade_domain_binder

        text = render_trade_domain_binder(
            "com.campus.perf_ticket_seat.config", seat_select=True
        )
        self.assertNotIn("空串表示未启用", text)
        self.assertEqual(scrub_factory_notes_from_source(text), text)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            java = dest / "backend/src/main/java/com/campus/perf_ticket_seat/config"
            java.mkdir(parents=True)
            (java / "DomainRuntimeBinder.java").write_text(
                "/** 商品-分类关联表；空串表示未启用多维 */\n"
                "public class DomainRuntimeBinder {}\n",
                encoding="utf-8",
            )
            (dest / "frontend/src/router").mkdir(parents=True)
            (dest / "frontend/src/router/index.js").write_text(
                "export default []\n", encoding="utf-8"
            )
            spec = {
                "domain": "DOM-CINEMA",
                "capabilities": ["archive", "order_lines", "seat_select"],
                "schema": {"menus": {"admin": [], "user": []}},
            }
            scrub_pack_surfaces(dest, spec)
            binder = (java / "DomainRuntimeBinder.java").read_text(encoding="utf-8")
            self.assertIn("SeatStore", binder)
            self.assertNotIn("空串表示未启用", binder)
            self.assertEqual(scan_factory_notes_leaks(dest), [])

    def test_generated_policy_comments_are_not_factory_notes(self) -> None:
        """生成进学生包的类头/字段注释，写出来就不能再靠后补抹除。"""
        from app.bake.policy_lean import render_trade_domain_binder
        from app.bake.runtime_policy import render as render_app_policy
        from app.bake.ticket_policy import render as render_ticket_policy

        samples = (
            render_app_policy(lean=False),
            render_ticket_policy(),
            render_trade_domain_binder(
                "com.campus.perf_ticket_seat.config", seat_select=True
            ),
        )
        for text in samples:
            self.assertEqual(scrub_factory_notes_from_source(text), text, text[:240])

    def test_lean_gate_summary_counts_full_lists_in_detail(self) -> None:
        """产品化：desc 只报件数；完整路径只在 detail（查看全文弹层）。"""
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            fe = dest / "frontend/src"
            (fe / "utils").mkdir(parents=True)
            (fe / "views/user").mkdir(parents=True)
            (fe / "router").mkdir(parents=True)
            (fe / "router/index.js").write_text("export default []\n", encoding="utf-8")
            for i in range(12):
                (fe / "utils" / f"leak{i}.js").write_text(
                    f"/** 开题 schemaMenus §{i} */\nexport const X{i} = 1\n",
                    encoding="utf-8",
                )
            spec = {
                "domain": "DOM-LIBRARY",
                "shell_nav_style": "storefront",
                "capabilities": ["archive", "content"],
            }
            lean = evaluate_pack_lean_gate(dest, spec)
            self.assertFalse(lean["ok"])
            desc = str(lean.get("desc") or "")
            self.assertNotIn("…", desc)
            self.assertNotIn("leak0.js", desc)
            self.assertRegex(desc, r"工厂注记\s+12\s+处")
            notes = (lean.get("detail") or {}).get("factory_notes") or []
            self.assertGreaterEqual(len(notes), 12)
            for i in range(12):
                self.assertTrue(
                    any(f"leak{i}.js" in str(n) for n in notes),
                    f"missing leak{i}.js in detail",
                )

    def test_prune_keeps_side_rail_for_marketplace(self) -> None:
        if not BASELINE_FE.is_dir():
            self.skipTest("baseline skeleton missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            fe_dst = dest / "frontend/src"
            (fe_dst / "components").mkdir(parents=True)
            (fe_dst / "layouts").mkdir(parents=True)
            (fe_dst / "router").mkdir(parents=True)
            rail_src = BASELINE_FE / "components/PortalSideRail.vue"
            layout_src = BASELINE_FE / "layouts/PortalLayout.vue"
            if not rail_src.is_file() or not layout_src.is_file():
                self.skipTest("PortalSideRail/PortalLayout missing")
            shutil.copy2(rail_src, fe_dst / "components/PortalSideRail.vue")
            shutil.copy2(layout_src, fe_dst / "layouts/PortalLayout.vue")
            (fe_dst / "router/index.js").write_text(
                "export default [{ path: '/', component: () => "
                "import('../layouts/PortalLayout.vue') }]\n",
                encoding="utf-8",
            )
            prune_student_pack(
                dest,
                {
                    "domain": "DOM-SHOP",
                    "shell_nav_style": "marketplace",
                    "capabilities": ["archive", "order_lines"],
                },
            )
            self.assertTrue((fe_dst / "components/PortalSideRail.vue").is_file())
            self.assertIn(
                "PortalSideRail",
                (fe_dst / "layouts/PortalLayout.vue").read_text(encoding="utf-8"),
            )

    def test_commission_off_scrubs_order_paid_without_null_stmt(self) -> None:
        """未开佣金：删 Commission*，OrderStore.onOrderPaid 不得留 null; 诱编译回拷。"""
        if not BASELINE_JAVA.is_dir() or not BASELINE_FE.is_dir():
            self.skipTest("baseline skeleton missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            java_dst = dest / "backend/src/main/java/com/thesis"
            for sub in ("controller", "service", "capability", "config"):
                (java_dst / sub).mkdir(parents=True)
            (java_dst / "config" / "AppConfig.java").write_text(
                "package com.thesis.config;\npublic class AppConfig {}\n",
                encoding="utf-8",
            )
            for rel in (
                "controller/CommissionController.java",
                "service/CommissionStore.java",
            ):
                src = BASELINE_JAVA / rel
                if src.is_file():
                    shutil.copy2(src, java_dst / rel)
            (java_dst / "capability" / "OrderStore.java").write_text(
                "package com.thesis.capability;\n"
                "import com.thesis.service.CommissionStore;\n"
                "public class OrderStore {\n"
                "  static void pay() {\n"
                "    CommissionStore.onOrderPaid(\"u\", 1L, 1.0);\n"
                "  }\n"
                "}\n",
                encoding="utf-8",
            )
            fe = dest / "frontend/src"
            for rel in (
                "components/MaterialChecklistFields.vue",
                "views/admin/CommissionAdmin.vue",
                "views/admin/MaterialChecklistAdmin.vue",
            ):
                src = BASELINE_FE / rel
                dst = fe / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                if src.is_file():
                    shutil.copy2(src, dst)
                else:
                    dst.write_text(f"<!-- {rel} -->\n", encoding="utf-8")
            (fe / "views/user").mkdir(parents=True, exist_ok=True)
            (fe / "views/user/ArchiveBrowse.setup.js").write_text(
                "/* 开题 · §3 · 软皮 · 工厂 */\n"
                "import MaterialChecklistFields from "
                "'../../components/MaterialChecklistFields.vue'\n"
                "export const x = 1\n",
                encoding="utf-8",
            )
            (fe / "styles").mkdir(parents=True, exist_ok=True)
            (fe / "styles/cardVoice.css").write_text(
                "/* bake 能力岛 门禁 */\n.card { }\n",
                encoding="utf-8",
            )
            (fe / "router").mkdir(parents=True, exist_ok=True)
            (fe / "router/index.js").write_text("export default []\n", encoding="utf-8")

            spec = {
                "domain": "DOM-SHOP",
                "capabilities": ["archive", "order"],
                "schema": {
                    "uxCrosscut": {
                        "commission": False,
                        "help": False,
                        "files": False,
                    }
                },
                "shell_nav_style": "storefront",
            }
            prune_student_pack(dest, spec)
            self.assertFalse((java_dst / "service/CommissionStore.java").is_file())
            self.assertFalse(
                (fe / "components/MaterialChecklistFields.vue").is_file()
            )
            # 删组件后须抹宿主 import，否则 Vite 红（基线整文件回拷曾踩）
            browse_setup = (fe / "views/user/ArchiveBrowse.setup.js").read_text(
                encoding="utf-8"
            )
            self.assertNotIn("MaterialChecklistFields", browse_setup)
            order = (java_dst / "capability/OrderStore.java").read_text(encoding="utf-8")
            self.assertNotIn("CommissionStore", order)
            self.assertNotIn("null;", order)
            lean = evaluate_pack_lean_gate(dest, spec)
            self.assertTrue(lean.get("ok"), lean.get("desc"))


class PackPruneFactorySelfGateTests(unittest.TestCase):
    """工厂自检：骨架禁脏注记；可选 Store/Controller 必须进裁剪名单。"""

    def test_baseline_frontend_has_no_factory_notes(self) -> None:
        from app.bake.pack_prune import scan_baseline_factory_notes

        if not BASELINE_FE.is_dir():
            self.skipTest("baseline frontend missing")
        hits = scan_baseline_factory_notes(BASELINE_FE)
        self.assertEqual(
            hits,
            [],
            "基线 FE 不得含工厂注记注释（应改骨架或扩 ALWAYS 前先抹干净）："
            + ", ".join(hits[:12]),
        )

    def test_baseline_java_and_fe_root_have_no_factory_notes(self) -> None:
        """Java 骨架 + frontend 根级 Vite 插件也禁脏注记（不靠出包才抹）。"""
        from app.bake.pack_prune import scan_skeleton_factory_notes

        java_root = REPO / "skeletons/baseline/backend/src/main/java"
        if not java_root.is_dir():
            self.skipTest("baseline java missing")
        java_hits = scan_skeleton_factory_notes(java_root, {".java"})
        self.assertEqual(
            java_hits,
            [],
            "基线 Java 不得含工厂注记注释：" + ", ".join(java_hits[:12]),
        )
        plugin = REPO / "skeletons/baseline/frontend/vue-script-setup-src.js"
        if plugin.is_file():
            raw = plugin.read_text(encoding="utf-8")
            self.assertEqual(
                scrub_factory_notes_from_source(raw),
                raw,
                "frontend/vue-script-setup-src.js 不得含工厂注记注释",
            )

    def test_persistence_overlays_have_no_factory_notes(self) -> None:
        from app.bake.pack_prune import scan_skeleton_factory_notes

        hits: list[str] = []
        for name in ("persistence-mybatis", "persistence-jpa"):
            root = REPO / "skeletons/overlays" / name
            if not root.is_dir():
                continue
            for rel in scan_skeleton_factory_notes(root, {".java", ".js", ".vue", ".ts", ".css"}):
                hits.append(f"{name}:{rel}")
        self.assertEqual(
            hits,
            [],
            "持久层叠层不得含工厂注记注释：" + ", ".join(hits[:16]),
        )

    def test_three_chain_stores_controllers_are_prune_registered(self) -> None:
        """jdbc / mybatis / jpa 三链路：可选 Store/Controller 都能按选题裁，禁止只登基线。"""
        from app.bake.pack_prune import scan_unregistered_skeleton_java
        from app.core.config import get_settings

        sk = get_settings().skeletons_dir
        if not (sk / "baseline").is_dir():
            self.skipTest("skeletons missing")
        hits = scan_unregistered_skeleton_java(sk)
        self.assertEqual(
            hits,
            [],
            "三链路新增 Store/Controller 须写入 Island/SchemaGate 或 ALWAYS_KEEP_JAVA："
            + ", ".join(hits[:20]),
        )

    def test_archive_item_detail_pruned_by_face(self) -> None:
        """详情页按主脸剪异域：订单/预约/工单/内容四套；骨架仍全脸。"""
        from app.bake.archive_detail_prune import (
            required_archive_detail_markers,
            resolve_archive_detail_face,
            scan_archive_detail_face_leaks,
        )

        src = BASELINE_FE / "views/user/ArchiveItemDetail.vue"
        if not src.is_file():
            self.skipTest("ArchiveItemDetail missing")
        skeleton = src.read_text(encoding="utf-8")
        self.assertIn("slotOn", skeleton)
        self.assertIn("ticketOn", skeleton)
        self.assertIn("立即借阅", skeleton)

        cases = (
            (["archive", "order_lines", "favorites"], "order", False),
            (["archive", "order_lines", "seat_select"], "order", True),
            (["archive", "slot_reserve"], "slot", False),
            (["archive", "ticket_flow"], "ticket", False),
            (["archive", "content"], "content", False),
        )
        for caps, face, keep_seat in cases:
            with self.subTest(face=face, seat=keep_seat):
                self.assertEqual(resolve_archive_detail_face(caps), face)
                with tempfile.TemporaryDirectory() as tmp:
                    dest = Path(tmp) / "ws"
                    fe = dest / "frontend/src/views/user"
                    fe.mkdir(parents=True)
                    out = fe / "ArchiveItemDetail.vue"
                    shutil.copy2(src, out)
                    spec = {"domain": "DOM-SHOP", "capabilities": caps}
                    prune_student_pack(dest, spec)
                    text = out.read_text(encoding="utf-8")
                    leaks = scan_archive_detail_face_leaks(text, face, caps)
                    self.assertEqual(leaks, [], f"{face} leaks: {leaks}")
                    for m in required_archive_detail_markers(face):
                        self.assertIn(m, text, f"{face} missing keep {m}")
                    if face == "order":
                        if keep_seat:
                            self.assertIn("seatOn", text)
                        else:
                            self.assertNotIn("seatOn", text)
                            self.assertNotIn("goSeatMap", text)
                            # 链头已删，主购钮须是 v-if 而非孤悬 v-else-if
                            self.assertNotIn('v-else-if="mallOrderOn"', text)
                            self.assertIn('v-if="mallOrderOn"', text)
                            self.assertNotIn(
                                'v-else-if="detailAttrLines.length"', text
                            )
                        # 收藏开态：stub 须知时不得吞掉 syncFavored
                        if "favorites" in caps:
                            self.assertIn("async function syncFavored", text)
                            self.assertIn("/api/favorites/ids", text)
                    lean = evaluate_pack_lean_gate(dest, spec)
                    self.assertTrue(lean["ok"], lean.get("desc"))

        # 未剪则 p3lean 红（订单包仍含借阅话术）
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            fe = dest / "frontend/src/views/user"
            fe.mkdir(parents=True)
            shutil.copy2(src, fe / "ArchiveItemDetail.vue")
            spec = {"domain": "DOM-SHOP", "capabilities": ["order_lines"]}
            lean = evaluate_pack_lean_gate(dest, spec)
            self.assertFalse(lean["ok"])
            detail = (lean.get("detail") or {}).get("archive_detail_face") or []
            self.assertTrue(detail, lean.get("desc"))

    def test_pack_themes_keeps_only_active_theme(self) -> None:
        """全厂 themes/* 不得进学生包；只留 spec.theme 色块。"""
        from app.bake.pack_themes import scan_foreign_theme_leaks, scrub_pack_themes

        styles_src = BASELINE_FE / "styles"
        if not (styles_src / "themes.css").is_file():
            self.skipTest("baseline themes.css missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            styles = dest / "frontend/src/styles"
            styles.mkdir(parents=True)
            shutil.copy2(styles_src / "themes.css", styles / "themes.css")
            shutil.copytree(styles_src / "themes", styles / "themes")
            spec = {
                "domain": "DOM-SHOP",
                "theme": "shop-lime",
                "capabilities": ["archive", "order_lines"],
            }
            before = scan_foreign_theme_leaks(dest, spec)
            self.assertTrue(before, "未剪应检出异域行业肤")
            lean0 = evaluate_pack_lean_gate(dest, spec)
            self.assertFalse(lean0["ok"])
            self.assertTrue((lean0.get("detail") or {}).get("foreign_themes"))

            notes = scrub_pack_themes(dest, spec)
            self.assertTrue(any(n.startswith("theme_keep:") for n in notes))
            self.assertTrue(any(n.startswith("theme_drop:") for n in notes))

            kept = list((styles / "themes").glob("*.css"))
            self.assertEqual([p.name for p in kept], ["shop.css"])
            shop = (styles / "themes/shop.css").read_text(encoding="utf-8")
            self.assertIn('data-theme="shop-lime"', shop)
            self.assertNotIn('data-theme="shop-coral"', shop)
            self.assertNotIn('data-theme="dorm-', shop)
            entry = (styles / "themes.css").read_text(encoding="utf-8")
            self.assertIn('@import "./themes/shop.css"', entry)
            self.assertNotIn("dorm.css", entry)
            self.assertNotIn("lib-ink", entry)

            self.assertEqual(scan_foreign_theme_leaks(dest, spec), [])
            # 最小壳：无岛残留/注记即可过 lean 的主题维
            (dest / "frontend/src/router").mkdir(parents=True, exist_ok=True)
            (dest / "frontend/src/router/index.js").write_text(
                "export default []\n", encoding="utf-8"
            )
            lean = evaluate_pack_lean_gate(dest, spec)
            self.assertFalse(
                (lean.get("detail") or {}).get("foreign_themes"), lean.get("desc")
            )

    def test_pack_themes_rehydrate_when_switching_after_scrub(self) -> None:
        """已瘦成上一档后换 shop-lime：从骨架回补再裁，不得 theme_missing。"""
        from app.bake.pack_themes import scan_foreign_theme_leaks, scrub_pack_themes

        styles_src = BASELINE_FE / "styles"
        if not (styles_src / "themes" / "shop.css").is_file():
            self.skipTest("baseline shop.css missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            styles = dest / "frontend/src/styles"
            styles.mkdir(parents=True)
            shutil.copy2(styles_src / "themes.css", styles / "themes.css")
            shutil.copytree(styles_src / "themes", styles / "themes")
            scrub_pack_themes(
                dest, {"domain": "DOM-SHOP", "theme": "shop-coral"}
            )
            self.assertEqual(
                scan_foreign_theme_leaks(
                    dest, {"domain": "DOM-SHOP", "theme": "shop-lime"}
                ),
                ["theme_missing:shop-lime"],
            )
            notes = scrub_pack_themes(
                dest, {"domain": "DOM-SHOP", "theme": "shop-lime"}
            )
            self.assertTrue(
                any(n.startswith("theme_rehydrate:") for n in notes), notes
            )
            self.assertTrue(any(n.startswith("theme_keep:") for n in notes), notes)
            self.assertEqual(
                scan_foreign_theme_leaks(
                    dest, {"domain": "DOM-SHOP", "theme": "shop-lime"}
                ),
                [],
            )
            shop = (styles / "themes/shop.css").read_text(encoding="utf-8")
            self.assertIn('data-theme="shop-lime"', shop)
            self.assertNotIn('data-theme="shop-coral"', shop)

    def test_pack_themes_rehydrate_cinema_teal_after_sand(self) -> None:
        """潮汐探针：瘦成 cinema-sand 后换 cinema-teal，不得 theme_missing。"""
        from app.bake.pack_themes import scan_foreign_theme_leaks, scrub_pack_themes

        styles_src = BASELINE_FE / "styles"
        if not (styles_src / "themes" / "cinema.css").is_file():
            self.skipTest("baseline cinema.css missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            styles = dest / "frontend/src/styles"
            styles.mkdir(parents=True)
            shutil.copy2(styles_src / "themes.css", styles / "themes.css")
            shutil.copytree(styles_src / "themes", styles / "themes")
            scrub_pack_themes(
                dest, {"domain": "DOM-CINEMA", "theme": "cinema-sand"}
            )
            self.assertEqual(
                scan_foreign_theme_leaks(
                    dest, {"domain": "DOM-CINEMA", "theme": "cinema-teal"}
                ),
                ["theme_missing:cinema-teal"],
            )
            notes = scrub_pack_themes(
                dest, {"domain": "DOM-CINEMA", "theme": "cinema-teal"}
            )
            self.assertTrue(
                any(n.startswith("theme_rehydrate:") for n in notes), notes
            )
            self.assertEqual(
                scan_foreign_theme_leaks(
                    dest, {"domain": "DOM-CINEMA", "theme": "cinema-teal"}
                ),
                [],
            )

    def test_scrub_pack_hygiene_clears_foreign_comments_and_branding(self) -> None:
        """出包加严：未开选座的异域注释 + thesis-frontend / 事件名须抹净。"""
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            fe = dest / "frontend/src"
            (fe / "stores").mkdir(parents=True)
            (fe / "components").mkdir(parents=True)
            (dest / "frontend").mkdir(parents=True, exist_ok=True)
            (dest / "backend").mkdir(parents=True)
            (dest / "backend" / "pom.xml").write_text(
                "<project><artifactId>agri-mall-app</artifactId></project>\n",
                encoding="utf-8",
            )
            dirty = fe / "stores" / "archive.js"
            dirty.write_text(
                "// 选座/购票须知（影院）\n"
                "export const buyNotice = ''\n",
                encoding="utf-8",
            )
            float_vue = fe / "components" / "AiAssistantFloat.vue"
            float_vue.write_text(
                "window.dispatchEvent(new CustomEvent('thesis-open-ai-assistant'))\n",
                encoding="utf-8",
            )
            (dest / "frontend" / "package.json").write_text(
                '{"name": "thesis-frontend", "version": "1.0.0"}\n',
                encoding="utf-8",
            )
            spec = {
                "domain": "DOM-SHOP",
                "capabilities": ["archive", "trade", "content"],
                "title": "农产商城",
            }
            self.assertTrue(scan_foreign_domain_comment_leaks(dest, spec))
            self.assertTrue(scan_pack_branding_leaks(dest))
            lean0 = evaluate_pack_lean_gate(dest, spec)
            self.assertFalse(lean0["ok"])
            detail0 = lean0.get("detail") or {}
            self.assertTrue(detail0.get("foreign_domain_comments") or detail0.get("branding"))

            touched = scrub_pack_hygiene(dest, spec)
            self.assertTrue(touched)
            self.assertEqual(scan_foreign_domain_comment_leaks(dest, spec), [])
            self.assertEqual(scan_pack_branding_leaks(dest), [])
            pkg = (dest / "frontend" / "package.json").read_text(encoding="utf-8")
            self.assertIn("agri-mall-frontend", pkg)
            self.assertNotIn("thesis-frontend", pkg)
            float_txt = float_vue.read_text(encoding="utf-8")
            self.assertIn("agri-mall-open-ai-assistant", float_txt)
            self.assertNotIn("thesis-open-ai-assistant", float_txt)
            archive_txt = dirty.read_text(encoding="utf-8")
            self.assertNotIn("选座", archive_txt)
            self.assertIn("buyNotice", archive_txt)

            (fe / "router").mkdir(parents=True, exist_ok=True)
            (fe / "router" / "index.js").write_text("export default []\n", encoding="utf-8")
            lean = evaluate_pack_lean_gate(dest, spec)
            self.assertFalse(
                (lean.get("detail") or {}).get("foreign_domain_comments"),
                lean.get("desc"),
            )
            self.assertFalse(
                (lean.get("detail") or {}).get("branding"), lean.get("desc")
            )

    def test_foreign_comment_kept_when_seat_select_on(self) -> None:
        """开了 seat_select 时，选座注释不算异域泄漏。"""
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            fe = dest / "frontend/src/stores"
            fe.mkdir(parents=True)
            (fe / "seat.js").write_text(
                "// 选座/购票须知\nexport const X = 1\n", encoding="utf-8"
            )
            spec_off = {"domain": "DOM-SHOP", "capabilities": ["archive", "trade"]}
            spec_on = {
                "domain": "DOM-CINEMA",
                "capabilities": ["archive", "trade", "seat_select"],
            }
            self.assertTrue(scan_foreign_domain_comment_leaks(dest, spec_off))
            self.assertEqual(scan_foreign_domain_comment_leaks(dest, spec_on), [])

    def test_missing_unsaved_guard_healed_and_lean_reds_until_fixed(self) -> None:
        """ArchiveAdmin.setup 引用 unsavedGuard 但漏拷 → lean 红；heal 从基线补齐。"""
        guard_src = BASELINE_FE / "utils" / "unsavedGuard.js"
        if not guard_src.is_file():
            self.skipTest("baseline unsavedGuard missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            fe = dest / "frontend" / "src"
            admin = fe / "views" / "admin"
            admin.mkdir(parents=True)
            (fe / "router").mkdir(parents=True)
            (fe / "router" / "index.js").write_text(
                "export default [{ path: '/admin/archive', component: () => "
                "import('../views/admin/ArchiveAdmin.vue') }]\n",
                encoding="utf-8",
            )
            (admin / "ArchiveAdmin.vue").write_text(
                '<script setup src="./ArchiveAdmin.setup.js"></script>\n',
                encoding="utf-8",
            )
            (admin / "ArchiveAdmin.setup.js").write_text(
                "import { useUnsavedGuard } from '../../utils/unsavedGuard.js'\n"
                "export const visible = { value: false }\n"
                "useUnsavedGuard(visible)\n",
                encoding="utf-8",
            )
            self.assertIn(
                "fe:utils/unsavedGuard.js",
                scan_missing_frontend_imports(dest),
            )
            lean0 = evaluate_pack_lean_gate(
                dest, {"domain": "DOM-SHOP", "capabilities": ["archive"]}
            )
            self.assertFalse(lean0["ok"])
            self.assertTrue((lean0.get("detail") or {}).get("missing_imports"))

            healed = heal_missing_frontend_imports_from_baseline(dest)
            self.assertIn("fe:utils/unsavedGuard.js", healed)
            self.assertTrue((fe / "utils" / "unsavedGuard.js").is_file())
            self.assertEqual(scan_missing_frontend_imports(dest), [])

    def test_addresses_region_options_healed(self) -> None:
        """地址页 import regionOptions 但漏拷 utils → heal 须回补，禁 Vite 红。"""
        src = BASELINE_FE / "utils" / "regionOptions.js"
        if not src.is_file():
            self.skipTest("baseline regionOptions missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            fe = dest / "frontend" / "src"
            user = fe / "views" / "user"
            user.mkdir(parents=True)
            (fe / "utils").mkdir(parents=True)
            (fe / "router").mkdir(parents=True)
            (fe / "router" / "index.js").write_text(
                "export default [{ path: '/addresses', component: () => "
                "import('../views/user/Addresses.vue') }]\n",
                encoding="utf-8",
            )
            (user / "Addresses.vue").write_text(
                "<script setup>\n"
                "import { regionOptions } from '../../utils/regionOptions.js'\n"
                "</script>\n",
                encoding="utf-8",
            )
            self.assertIn(
                "fe:utils/regionOptions.js",
                scan_missing_frontend_imports(dest),
            )
            healed = heal_missing_frontend_imports_from_baseline(dest)
            self.assertIn("fe:utils/regionOptions.js", healed)
            self.assertTrue((fe / "utils" / "regionOptions.js").is_file())
            self.assertEqual(scan_missing_frontend_imports(dest), [])

    def test_stale_csv_download_missing_saveblob_healed(self) -> None:
        """旧 csvDownload 无 saveBlob → 点档案管理 Vite 红；heal 整文件回拷基线。"""
        csv_src = BASELINE_FE / "utils" / "csvDownload.js"
        if not csv_src.is_file() or "saveBlob" not in csv_src.read_text(encoding="utf-8"):
            self.skipTest("baseline csvDownload.saveBlob missing")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            fe = dest / "frontend" / "src"
            admin = fe / "views" / "admin"
            utils = fe / "utils"
            admin.mkdir(parents=True)
            utils.mkdir(parents=True)
            (fe / "router").mkdir(parents=True)
            (fe / "router" / "index.js").write_text(
                "export default [{ path: '/admin/archive', component: () => "
                "import('../views/admin/ArchiveAdmin.vue') }]\n",
                encoding="utf-8",
            )
            (admin / "ArchiveAdmin.vue").write_text(
                '<script setup src="./ArchiveAdmin.setup.js"></script>\n',
                encoding="utf-8",
            )
            (admin / "ArchiveAdmin.setup.js").write_text(
                "import { saveBlob } from '../../utils/csvDownload.js'\n"
                "export function dl(b) { saveBlob('a.xlsx', b) }\n",
                encoding="utf-8",
            )
            # 故意落旧版：只有 downloadCsv
            (utils / "csvDownload.js").write_text(
                "export function downloadCsv() {}\n",
                encoding="utf-8",
            )
            misses = scan_missing_frontend_imports(dest)
            self.assertIn("fe:utils/csvDownload.js#saveBlob", misses)
            healed = heal_missing_frontend_imports_from_baseline(dest)
            self.assertTrue(
                any(h.startswith("fe:utils/csvDownload.js") for h in healed), healed
            )
            body = (utils / "csvDownload.js").read_text(encoding="utf-8")
            self.assertIn("export function saveBlob", body)
            self.assertEqual(scan_missing_frontend_imports(dest), [])

    def test_account_face_pruned_and_survives_layout_heal(self) -> None:
        """市集包只留 stall；reseal（layout 回拷后再 scrub）仍瘦。"""
        from app.bake.account_face_prune import (
            resolve_account_face,
            scan_account_face_leaks_in_workspace,
        )
        from app.bake.layout_heal import heal_layout_companions_from_baseline

        styles = BASELINE_FE / "styles"
        util = BASELINE_FE / "utils" / "portalShellNav.js"
        if not (styles / "accountFace.css").is_file() or not util.is_file():
            self.skipTest("baseline account face missing")

        spec = {
            "domain": "DOM-SHOP",
            "domain_group": "trade",
            "shell_nav_style": "marketplace",
            "theme": "shop-lime",
            "capabilities": ["archive", "order_lines"],
        }
        self.assertEqual(resolve_account_face(spec), "stall")

        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            fe = dest / "frontend" / "src"
            (fe / "styles").mkdir(parents=True)
            (fe / "utils").mkdir(parents=True)
            (fe / "router").mkdir(parents=True)
            shutil.copy2(styles / "accountFace.css", fe / "styles" / "accountFace.css")
            shutil.copy2(util, fe / "utils" / "portalShellNav.js")
            (fe / "router" / "index.js").write_text(
                "export default []\n", encoding="utf-8"
            )

            lean0 = evaluate_pack_lean_gate(dest, spec)
            self.assertFalse(lean0["ok"])
            self.assertTrue((lean0.get("detail") or {}).get("account_face"))

            notes = scrub_pack_surfaces(dest, spec)
            self.assertTrue(
                any("accountFace" in n or "portalShellNav" in n for n in notes),
                notes,
            )
            css = (fe / "styles" / "accountFace.css").read_text(encoding="utf-8")
            js = (fe / "utils" / "portalShellNav.js").read_text(encoding="utf-8")
            self.assertIn("[data-account-face='stall']", css)
            self.assertNotIn("[data-account-face='showcard']", css)
            self.assertNotIn("[data-account-face='reader']", css)
            self.assertIn("我的账户", js)
            self.assertNotIn("我的观影", js)
            self.assertNotIn("借阅证", js)
            self.assertNotIn("return 'showcard'", js)
            self.assertNotIn("borrow: 'reader'", js)
            self.assertNotIn("'reader'", js)
            self.assertEqual(scan_account_face_leaks_in_workspace(dest, spec), [])

            # 模拟门禁前 layout_heal 回拷胖 accountFace → 必须走 reseal
            heal_layout_companions_from_baseline(dest)
            fat = (fe / "styles" / "accountFace.css").read_text(encoding="utf-8")
            self.assertIn("[data-account-face='showcard']", fat)
            reseal = reseal_student_pack_after_baseline_heal(dest, spec)
            self.assertTrue(
                any(
                    "accountFace" in n or "portalShellNav" in n
                    for n in (reseal.get("surface_notes") or [])
                ),
                reseal,
            )
            lean = evaluate_pack_lean_gate(dest, spec)
            self.assertFalse(
                (lean.get("detail") or {}).get("account_face"), lean.get("desc")
            )
            css2 = (fe / "styles" / "accountFace.css").read_text(encoding="utf-8")
            self.assertNotIn("[data-account-face='showcard']", css2)
            js2 = (fe / "utils" / "portalShellNav.js").read_text(encoding="utf-8")
            self.assertNotIn("return 'showcard'", js2)
            self.assertNotIn("borrow: 'reader'", js2)

    def test_host_call_sites_use_close_not_raw_layout_scrub(self) -> None:
        """bake/jobs/质检/文案清洗不得自拼 layout_heal + scrub；须走 close。"""
        hosts = [
            REPO / "backend" / "app" / "bake" / "engine_bake.py",
            REPO / "backend" / "app" / "services" / "jobs.py",
            REPO / "backend" / "app" / "services" / "delivery_review.py",
            REPO / "backend" / "app" / "services" / "student_copy.py",
        ]
        for path in hosts:
            text = path.read_text(encoding="utf-8")
            self.assertIn(
                "close_student_pack_before_gates",
                text,
                f"{path.name} 须调用 close_student_pack_before_gates",
            )
            self.assertNotIn(
                "heal_layout_companions_from_baseline",
                text,
                f"{path.name} 禁止直接调 layout_heal（应经 reseal/close）",
            )
            self.assertNotIn(
                "scrub_pack_surfaces",
                text,
                f"{path.name} 禁止直接调 scrub_pack_surfaces（应经 reseal/close）",
            )

    def test_close_reseals_after_prune(self) -> None:
        """close = prune + reseal；reseal 键必在返回值里。"""
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            (dest / "frontend" / "src" / "router").mkdir(parents=True)
            (dest / "frontend" / "src" / "router" / "index.js").write_text(
                "export default []\n", encoding="utf-8"
            )
            (dest / "spec.json").write_text(
                '{"domain":"DOM-SHOP","capabilities":["archive","order_lines"],'
                '"shell_nav_style":"marketplace","theme":"shop-lime"}',
                encoding="utf-8",
            )
            java = dest / "backend/src/main/java/com/campus/demo/config"
            java.mkdir(parents=True)
            (java / "DomainRuntimeBinder.java").write_text(
                "package com.campus.demo.config;\n"
                "import com.campus.demo.capability.BrowseHistoryStore;\n"
                "public class DomainRuntimeBinder {\n"
                "  void run() { BrowseHistoryStore.configure(false, 20); }\n"
                "}\n",
                encoding="utf-8",
            )
            stats = close_student_pack_before_gates(dest)
            self.assertIn("reseal", stats)
            self.assertIn("layout_healed", stats["reseal"])
            self.assertIn("surface_notes", stats["reseal"])
            binder = (java / "DomainRuntimeBinder.java").read_text(encoding="utf-8")
            self.assertNotIn("BrowseHistoryStore", binder)

    def test_unwire_passthrough_enrichers_drops_dead_wires(self) -> None:
        """enrichers 列表不得挂 return baseRoutes 空壳。"""
        with tempfile.TemporaryDirectory() as tmp:
            fe = Path(tmp) / "frontend" / "src"
            (fe / "router").mkdir(parents=True)
            (fe / "router" / "index.js").write_text(
                "function withBlogFriendLinkRoutes(baseRoutes) {\n"
                "  return baseRoutes\n"
                "}\n"
                "function withFavoritesRoutes(baseRoutes) {\n"
                "  const routes = cloneRoutes(baseRoutes)\n"
                "  return routes\n"
                "}\n"
                "const enrichers = [\n"
                "    withBlogFriendLinkRoutes,\n"
                "    withFavoritesRoutes,\n"
                "]\n",
                encoding="utf-8",
            )
            deleted: list[str] = []
            self.assertTrue(unwire_passthrough_enrichers(fe, deleted))
            text = (fe / "router" / "index.js").read_text(encoding="utf-8")
            self.assertNotIn("withBlogFriendLinkRoutes,", text)
            self.assertIn("withFavoritesRoutes,", text)
            self.assertTrue(any("unwire:withBlogFriendLinkRoutes" in x for x in deleted))

    def test_ensure_ai_assistant_routes_unstubs_and_wires(self) -> None:
        """盘上有 AiKnowledgeAdmin 时，不得留下 withAiAssistantRoutes 空壳。"""
        with tempfile.TemporaryDirectory() as tmp:
            fe = Path(tmp) / "frontend" / "src"
            (fe / "views" / "admin").mkdir(parents=True)
            (fe / "views").mkdir(parents=True, exist_ok=True)
            (fe / "router").mkdir(parents=True)
            (fe / "views" / "admin" / "AiKnowledgeAdmin.vue").write_text(
                "<template></template>\n", encoding="utf-8"
            )
            (fe / "views" / "AiAssistant.vue").write_text(
                "<template></template>\n", encoding="utf-8"
            )
            (fe / "router" / "index.js").write_text(
                "function withAiAssistantRoutes(baseRoutes) {\n"
                "  return baseRoutes\n"
                "}\n"
                "function withFavoritesRoutes(baseRoutes) { return baseRoutes }\n"
                "const enrichers = [\n"
                "    withFavoritesRoutes,\n"
                "]\n",
                encoding="utf-8",
            )
            deleted: list[str] = []
            self.assertTrue(ensure_ai_assistant_routes(fe, deleted))
            text = (fe / "router" / "index.js").read_text(encoding="utf-8")
            self.assertIn("path: 'ai-knowledge'", text)
            self.assertIn("AiKnowledgeAdmin.vue", text)
            self.assertIn("withAiAssistantRoutes,", text)
            self.assertNotIn(
                "function withAiAssistantRoutes(baseRoutes) {\n  return baseRoutes\n}",
                text,
            )
            self.assertIn("heal:router.ai-knowledge", deleted)

    def test_echarts_npm_subpath_not_missing_fe_import(self) -> None:
        """DashboardCharts 的 echarts/core 是 npm 子路径，不得报 fe:components/echarts。"""
        from app.bake.pack_prune import _fe_norm_import_path, scan_missing_frontend_imports

        self.assertIsNone(
            _fe_norm_import_path(
                "echarts/core", from_rel="components/DashboardCharts.vue"
            )
        )
        self.assertIsNone(
            _fe_norm_import_path(
                "echarts/charts", from_rel="components/DashboardCharts.vue"
            )
        )
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "ws"
            fe = dest / "frontend" / "src"
            (fe / "components").mkdir(parents=True)
            (fe / "router").mkdir(parents=True)
            (fe / "router" / "index.js").write_text(
                "export default []\n", encoding="utf-8"
            )
            (fe / "components" / "DashboardCharts.vue").write_text(
                "<script setup>\n"
                "import * as echarts from 'echarts/core'\n"
                "import { PieChart } from 'echarts/charts'\n"
                "import { CanvasRenderer } from 'echarts/renderers'\n"
                "</script>\n",
                encoding="utf-8",
            )
            self.assertEqual(scan_missing_frontend_imports(dest), [])


if __name__ == "__main__":
    unittest.main()
