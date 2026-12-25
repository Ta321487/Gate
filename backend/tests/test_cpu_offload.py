"""耗时计算进子进程：接口进程不被同一段纯 Python 占死。"""

from __future__ import annotations

import ast
import asyncio
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class CpuOffloadContractTest(unittest.TestCase):
    def test_schema_diagrams_leave_the_event_loop(self) -> None:
        src = (ROOT / "backend" / "app" / "api" / "projects" / "schema.py").read_text(
            encoding="utf-8"
        )
        ast.parse(src)
        self.assertIn("await _away(db, pack_er,", src)
        self.assertIn("await _away(db, pack_classes,", src)
        self.assertIn("await _away(db, pack_usecases,", src)
        self.assertNotIn("\n    model = pack_er(", src)
        self.assertIn("release_read_transaction", src)

    def test_bake_job_uses_run_cpu(self) -> None:
        src = (ROOT / "backend" / "app" / "services" / "jobs.py").read_text(encoding="utf-8")
        self.assertIn("workspace = await run_cpu(bake_project,", src)
        self.assertIn("await run_cpu(evaluate_workspace_gates,", src)
        self.assertIn("await run_cpu(finalize_pack_files,", src)


class CpuOffloadProcessTest(unittest.TestCase):
    def test_probe_runs_in_process_and_returns(self) -> None:
        from app.services.cpu_offload import _probe_add, run_cpu, shutdown_cpu_offload

        async def _go() -> int:
            try:
                return await run_cpu(_probe_add, 20, 22)
            finally:
                shutdown_cpu_offload()

        self.assertEqual(asyncio.run(_go()), 42)


if __name__ == "__main__":
    unittest.main()
