"""登录回跳：地址栏禁止 redirect=/path?x=1 嵌套问号（答辩观感）。"""

from __future__ import annotations

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SESSION = REPO / "skeletons/baseline/frontend/src/utils/session.js"
LOGIN = REPO / "skeletons/baseline/frontend/src/views/Login.vue"
ROUTER = REPO / "skeletons/baseline/frontend/src/router/index.js"
LAYOUT = REPO / "skeletons/baseline/frontend/src/layouts/PortalLayout.vue"


class LoginRedirectCleanTests(unittest.TestCase):
    def test_session_stashes_full_path_address_bar_path_only(self) -> None:
        text = SESSION.read_text(encoding="utf-8")
        self.assertIn("gf_post_login_redirect", text)
        self.assertIn("loginRouteLocation", text)
        self.assertIn("takePostLoginRedirect", text)
        self.assertIn("split(/[?#]/)", text)
        # requireLogin 须走 loginRouteLocation，禁止直接塞 fullPath 进 query
        block = text[text.find("export function requireLogin") : text.find("export function probeSession")]
        self.assertIn("loginRouteLocation", block)
        self.assertNotIn("query: { redirect: redir }", block)

    def test_login_and_guards_use_helpers(self) -> None:
        login = LOGIN.read_text(encoding="utf-8")
        self.assertIn("takePostLoginRedirect", login)
        self.assertIn("peekPostLoginRedirect", login)
        router = ROUTER.read_text(encoding="utf-8")
        self.assertIn("loginRouteLocation", router)
        self.assertNotIn("query: { redirect: to.fullPath }", router)
        layout = LAYOUT.read_text(encoding="utf-8")
        self.assertIn("goLogin", layout)
        self.assertIn("loginRouteLocation", layout)
        self.assertNotIn("redirect: $route.fullPath", layout)


if __name__ == "__main__":
    unittest.main()
