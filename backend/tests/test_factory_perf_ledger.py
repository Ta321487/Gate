"""工厂控制台性能账本 P1–P10 契约（docs/factory-perf-ledger.md）。"""

from __future__ import annotations

import inspect
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BE = ROOT / "backend" / "app"
FE = ROOT / "frontend" / "src"


class FactoryPerfLedgerContract(unittest.TestCase):
    def test_ledger_doc_marks_all_fixed(self) -> None:
        doc = (ROOT / "docs" / "factory-perf-ledger.md").read_text(encoding="utf-8")
        self.assertIn("工厂控制台性能账本", doc)
        for pid in ("P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P9", "P10"):
            self.assertIn(pid, doc)
        self.assertGreaterEqual(doc.count("**已修**"), 10)

    def test_p1_poll_endpoint_and_frontend(self) -> None:
        crud = (BE / "api" / "projects" / "crud.py").read_text(encoding="utf-8")
        self.assertIn("/{project_id}/poll", crud)
        self.assertIn("get_project_poll", crud)
        self.assertIn("ProjectPollOut", crud)
        self.assertIn("build_review_payload", (BE / "api" / "projects" / "common.py").read_text(encoding="utf-8"))
        # poll 路径不得调用 build_review_payload
        poll_src = crud.split("async def get_project_poll", 1)[1].split(
            "async def get_project", 1
        )[0]
        self.assertNotIn("build_review_payload", poll_src)
        self.assertNotIn("refresh_project_projection", poll_src)
        self.assertNotIn("workspace_delivery_hash", poll_src)

        api = (FE / "api.js").read_text(encoding="utf-8")
        self.assertIn("/projects/${id}/poll", api)
        detail = (FE / "views" / "projectDetail" / "useProjectDetail.js").read_text(
            encoding="utf-8"
        )
        self.assertIn("getProjectPoll", detail)
        self.assertIn("...(p.value || {})", detail)

    def test_p2_runtime_action_uses_to_thread(self) -> None:
        src = (BE / "api" / "projects" / "runtime.py").read_text(encoding="utf-8")
        body = src.split("async def runtime_action", 1)[1].split(
            '@router.get("/{project_id}/fill-plan"', 1
        )[0]
        self.assertIn("await asyncio.to_thread(_blocking_runtime)", body)
        # sleep / start_* 只允许出现在 _blocking_runtime 闭包内
        outer, _, rest = body.partition("def _blocking_runtime")
        self.assertNotIn("time.sleep(", outer)
        self.assertNotIn("rt.start_backend(", outer)
        self.assertIn("time.sleep(", rest)
        self.assertIn("rt.start_backend(", rest)

    def test_p3_list_jobs_no_per_row_get(self) -> None:
        src = (BE / "api" / "jobs.py").read_text(encoding="utf-8")
        body = src.split("async def list_jobs", 1)[1].split(
            "async def get_job_gate_report", 1
        )[0]
        self.assertIn("Project.id.in_", body)
        self.assertNotIn("await db.get(Project", body)

    def test_p4_list_and_stats_defer_gates(self) -> None:
        crud = (BE / "api" / "projects" / "crud.py").read_text(encoding="utf-8")
        self.assertIn("defer(Project.gates)", crud)
        projects = (BE / "services" / "projects.py").read_text(encoding="utf-8")
        self.assertIn("defer(Project.gates)", projects)
        delivery = (BE / "services" / "project_delivery.py").read_text(encoding="utf-8")
        self.assertIn("unloaded", delivery)
        self.assertIn("zip_ready", delivery)

    def test_p5_find_overlaps_load_only(self) -> None:
        src = (BE / "services" / "thesis_absorb.py").read_text(encoding="utf-8")
        body = src.split("async def find_overlaps", 1)[1].split(
            "_FIGURE_CARRY_KEYS", 1
        )[0]
        self.assertIn("load_only", body)
        self.assertIn("FactoryThesisAbsorb.proposal_json", body)
        self.assertIn(".limit(200)", body)
        # 注释可提 draft_schema_sql；load_only 列清单不得包含它
        load_block = body.split("load_only(", 1)[1].split(")", 1)[0]
        self.assertNotIn("draft_schema_sql", load_block)

    def test_p6_reconcile_defaults_and_zip_stale_budget(self) -> None:
        cfg = (BE / "core" / "config.py").read_text(encoding="utf-8")
        self.assertIn("default=8.0", cfg)
        self.assertIn('alias="GF_RUNTIME_RECONCILE_SEC"', cfg)
        self.assertIn("default=1", cfg)
        self.assertIn('alias="GF_RECONCILE_SCAN_PER_PASS"', cfg)
        proj = (BE / "services" / "project_projection.py").read_text(encoding="utf-8")
        self.assertIn("compute=bool(scanned) or budget <= 0", proj)

    def test_p7_diagram_fit_debounce_shared(self) -> None:
        util = (FE / "utils" / "diagramFitDebounce.js").read_text(encoding="utf-8")
        self.assertIn("watchFrameHeightFit", util)
        self.assertIn("debounce", util)
        viewers = (
            "ModuleDiagramViewer.vue",
            "SequenceDiagramViewer.vue",
            "ActivityDiagramViewer.vue",
            "UseCaseDiagramViewer.vue",
            "ErDiagramViewer.vue",
            "ArchitectureDiagramViewer.vue",
        )
        for name in viewers:
            src = (FE / "components" / name).read_text(encoding="utf-8")
            self.assertIn("diagramFitDebounce", src, name)
            self.assertIn("watchFrameHeightFit", src, name)
        klass = (FE / "components" / "ClassDiagramViewer.vue").read_text(encoding="utf-8")
        self.assertIn("fitToFrameDebounced", klass)
        frame = (FE / "components" / "useDiagramFrameResize.js").read_text(
            encoding="utf-8"
        )
        self.assertIn("applyPreferredDebounced", frame)

    def test_p8_sse_and_runtime_release_pool(self) -> None:
        runtime = (BE / "api" / "projects" / "runtime.py").read_text(encoding="utf-8")
        fill_sig = runtime.split("async def stream_fill_events", 1)[1].split(
            ":", 1
        )[0]
        self.assertNotIn("get_db", fill_sig)
        fill = runtime.split("async def stream_fill_events", 1)[1].split(
            "async def get_logs", 1
        )[0]
        self.assertIn("SessionLocal()", fill)
        get_rt_sig = runtime.split("async def get_runtime", 1)[1].split(":", 1)[0]
        self.assertNotIn("get_db", get_rt_sig)
        get_rt = runtime.split("async def get_runtime", 1)[1].split(
            "def _project_brief", 1
        )[0]
        self.assertIn("probe:", get_rt)
        self.assertIn("expunge", get_rt)
        self.assertIn("SessionLocal()", get_rt)

        ppt = (BE / "api" / "defense_ppt.py").read_text(encoding="utf-8")
        ev_sig = ppt.split("async def stream_events", 1)[1].split(":", 1)[0]
        self.assertNotIn("get_db", ev_sig)
        ev = ppt.split("async def stream_events", 1)[1].split(
            "async def get_deck", 1
        )[0]
        self.assertIn("SessionLocal()", ev)

        verify = (BE / "api" / "projects" / "delivery_review.py").read_text(
            encoding="utf-8"
        )
        vbody = verify.split("async def verify_delivery_review", 1)[1].split(
            "async def repack_delivery_review", 1
        )[0]
        self.assertIn("asyncio.to_thread(verify_round", vbody)

        api = (FE / "api.js").read_text(encoding="utf-8")
        self.assertIn("probe: false", api)
        self.assertIn("project_id: projectId", api)
        rt = (FE / "views" / "projectDetail" / "usePdRuntime.js").read_text(
            encoding="utf-8"
        )
        # 监视轮询：默认/多数 tick 免 HTTP（字面 probe: false 或 silent:!probe / 分频）
        self.assertTrue(
            ("probe: false" in rt)
            or ("probe=false" in rt)
            or ("silent: !probe" in rt),
            "P8 runtime watch must avoid HTTP probe on poll ticks",
        )
        detail = (FE / "views" / "projectDetail" / "useProjectDetail.js").read_text(
            encoding="utf-8"
        )
        self.assertIn("listJobsPoll(pid)", detail)

    def test_p9_generating_detail_no_disk_walk(self) -> None:
        common = (BE / "api" / "projects" / "common.py").read_text(encoding="utf-8")
        detail_fn = common.split("def _detail", 1)[1].split("def _workspace_or_400", 1)[0]
        self.assertIn("ProjectStatus.generating", detail_fn)
        self.assertIn("verify_stale=False", detail_fn)
        self.assertIn("build_review_payload(p, workspace=None)", detail_fn)

        crud = (BE / "api" / "projects" / "crud.py").read_text(encoding="utf-8")
        get_body = crud.split("async def get_project", 1)[1].split(
            "async def patch_match", 1
        )[0]
        self.assertIn("runtime=False", get_body)

        detail = (FE / "views" / "projectDetail" / "useProjectDetail.js").read_text(
            encoding="utf-8"
        )
        reload_fn = detail.split("async function reload()", 1)[1].split(
            "async function loadSchema()", 1
        )[0]
        self.assertIn("getProjectPoll", reload_fn)
        self.assertIn("generating", reload_fn)

    def test_p10_detail_read_skips_gates_hash(self) -> None:
        crud = (BE / "api" / "projects" / "crud.py").read_text(encoding="utf-8")
        get_body = crud.split("async def get_project", 1)[1].split(
            "async def patch_match", 1
        )[0]
        self.assertIn("checklist=False", get_body)
        self.assertIn("probe_http=has_ports", get_body)
        # 非生成分支显式 checklist=False（不得再裸调 refresh(db, p) 全量门禁）
        non_gen = get_body.split("else:", 1)[1]
        self.assertIn("checklist=False", non_gen)
        self.assertNotIn(
            "await project_svc.refresh_project_projection(db, p)",
            non_gen,
        )

        common = (BE / "api" / "projects" / "common.py").read_text(encoding="utf-8")
        detail_fn = common.split("def _detail", 1)[1].split("def _workspace_or_400", 1)[0]
        self.assertIn("live_hash=False", detail_fn)
        self.assertIn("verify_stale=False", detail_fn)

        drv = (BE / "services" / "delivery_review.py").read_text(encoding="utf-8")
        self.assertIn("live_hash: bool = True", drv)
        self.assertIn("is_zip_stale_cached(project, compute=False)", drv)

        detail = (FE / "views" / "projectDetail" / "useProjectDetail.js").read_text(
            encoding="utf-8"
        )
        load_fn = detail.split("async function load(", 1)[1].split(
            "pdCtx.load = load", 1
        )[0]
        self.assertIn("Promise.all(after)", load_fn)
        art = detail.split("async function loadArtifactView()", 1)[1].split(
            "function onArtifactView", 1
        )[0]
        self.assertIn("Promise.all([loadSchema(), ensureModulesMeta()])", art)

        ppt = (FE / "ppt" / "useDefensePpt.js").read_text(encoding="utf-8")
        refresh = ppt.split("async function refreshPptStatus", 1)[1].split(
            "async function pollPptJob", 1
        )[0]
        self.assertIn("if (loadDeck)", refresh)
        self.assertNotIn("loadDeck || st.has_deck", refresh)
        # PptTab v-show 常驻：ComparePane 不得在 setup 顶层无条件 loadPptDeck
        compare = (
            FE / "components" / "defensePpt" / "DefensePptComparePane.vue"
        ).read_text(encoding="utf-8")
        self.assertNotRegex(
            compare,
            r"(?m)^loadPptDeck\(\)\s*$",
            "ComparePane must not prefetch deck while hidden under v-show",
        )
        # canDownload 翻转不得再打 defense-ppt（否则论文材料双请求）
        self.assertNotIn("refreshPptStatus()", ppt.split("watch(canDownload", 1)[1].split("return {", 1)[0])
        schema_api = (BE / "api" / "projects" / "schema.py").read_text(encoding="utf-8")
        get_schema = schema_api.split("async def get_schema", 1)[1].split(
            "async def get_thesis_db_export", 1
        )[0]
        self.assertIn("asyncio.to_thread", get_schema)
        self.assertIn("release_read_transaction", get_schema)
        get_mod = schema_api.split("async def get_modules", 1)[1].split(
            "def _impl_figures_from_modules", 1
        )[0]
        self.assertIn("asyncio.to_thread", get_mod)
        self.assertIn("align_cache_fresh", get_mod)


class FactoryPerfLedgerRuntimeSmoke(unittest.TestCase):
    def test_project_poll_out_schema_exists(self) -> None:
        from app.schemas import ProjectPollOut

        fields = set(ProjectPollOut.model_fields)
        self.assertIn("status", fields)
        self.assertIn("zip_ready", fields)
        self.assertNotIn("spec", fields)
        self.assertNotIn("gates", fields)
        self.assertNotIn("checklist", fields)

    def test_runtime_action_source_has_to_thread(self) -> None:
        from app.api.projects import runtime as runtime_mod

        src = inspect.getsource(runtime_mod.runtime_action)
        self.assertIn("to_thread", src)
        self.assertIn("_blocking_runtime", src)


if __name__ == "__main__":
    unittest.main()
