"""生成任务取消/中断不得把进行中项目误打回「待生成」。"""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JOBS = ROOT / "backend" / "app" / "services" / "jobs.py"


class JobCancelProjectStatusContractTest(unittest.TestCase):
    def test_cancelled_error_uses_finalize_helper(self):
        src = JOBS.read_text(encoding="utf-8")
        self.assertIn("async def _finalize_cancelled_bake_job", src)
        self.assertIn("await _finalize_cancelled_bake_job", src)
        # CancelledError 分支须走独立 finalize，禁止本会话直接 project=ready
        ce = src[src.index("except asyncio.CancelledError:") : src.index("except Exception as e:")]
        self.assertIn("_finalize_cancelled_bake_job", ce)
        self.assertNotIn("project.status = ProjectStatus.ready.value", ce)

    def test_start_job_finalizes_old_before_cancel(self):
        src = JOBS.read_text(encoding="utf-8")
        self.assertIn("已被新任务取代", src)
        # 先写终态再 t.cancel()，避免 CancelledError 踩新任务 generating
        idx_msg = src.index("已被新任务取代")
        idx_cancel = src.index("t.cancel()", idx_msg)
        self.assertLess(idx_msg, idx_cancel)

    def test_orphan_marks_project_failed_not_ready(self):
        src = JOBS.read_text(encoding="utf-8")
        # fail_orphaned_jobs 段：generating → failed（非 ready）
        orphan = src[src.index("async def fail_orphaned_jobs") : src.index("async def _finalize_cancelled_bake_job")]
        self.assertIn("ProjectStatus.failed.value", orphan)
        self.assertNotIn("ProjectStatus.ready.value", orphan)

    def test_finalize_skips_project_when_already_cancelled(self):
        src = JOBS.read_text(encoding="utf-8")
        helper = src[
            src.index("async def _finalize_cancelled_bake_job") : src.index("async def run_job")
        ]
        self.assertIn("already_final", helper)
        self.assertIn("任务中断 · 请重试", helper)
        self.assertIn("Job.id != job_id", helper)


if __name__ == "__main__":
    unittest.main()
