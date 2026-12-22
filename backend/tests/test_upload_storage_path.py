"""UploadStorage：仓库根启动须落到 backend/uploads，禁止空 user.dir/uploads 盖住真图。"""

from __future__ import annotations

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
UPLOAD = (
    REPO
    / "skeletons/baseline/backend/src/main/java/com/thesis/config/UploadStorage.java"
)


class UploadStoragePathTests(unittest.TestCase):
    def test_skeleton_resolves_backend_uploads_when_cwd_is_project_root(self) -> None:
        self.assertTrue(UPLOAD.is_file(), "missing UploadStorage.java")
        text = UPLOAD.read_text(encoding="utf-8")
        self.assertIn("resolveUploadsRoot", text)
        self.assertIn('resolve("backend").resolve("uploads")', text)
        self.assertIn("isPopulatedUploads", text)
        self.assertIn("projectRoot", text)


if __name__ == "__main__":
    unittest.main()
