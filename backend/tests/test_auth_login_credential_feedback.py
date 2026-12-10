"""登录凭证失败须能弹出提示：禁止用 40100 导致游客态静默吞掉。"""

from __future__ import annotations

import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
AUTH = (
    REPO
    / "skeletons/baseline/backend/src/main/java/com/thesis/controller/AuthController.java"
)
LOGIN = REPO / "skeletons/baseline/frontend/src/views/Login.vue"
REGISTER = REPO / "skeletons/baseline/frontend/src/views/Register.vue"
HTTP = REPO / "skeletons/baseline/frontend/src/api/http.js"


class AuthLoginCredentialFeedbackTests(unittest.TestCase):
    def test_wrong_password_is_bad_request_not_40100(self) -> None:
        text = AUTH.read_text(encoding="utf-8")
        # 密码错 / 未注册：业务校验，须 BAD_REQUEST 才能走 notifyFail
        self.assertIn('ErrorCode.BAD_REQUEST, "用户名或密码错误"', text)
        self.assertIn('ErrorCode.BAD_REQUEST, "账号不存在，请先完成注册再登录"', text)
        self.assertIn('ErrorCode.BAD_REQUEST, "所选身份与账号不符"', text)
        self.assertNotIn('ErrorCode.UNAUTHORIZED, "用户名或密码错误"', text)
        self.assertNotIn('ErrorCode.UNAUTHORIZED, "所选身份与账号不符"', text)

    def test_login_catch_and_register_draft_hint(self) -> None:
        login = LOGIN.read_text(encoding="utf-8")
        self.assertIn("thesis.register.draft", login)
        self.assertIn("检测到未完成的注册", login)
        self.assertIn("code === 40100", login)
        reg = REGISTER.read_text(encoding="utf-8")
        self.assertIn("function goLogin", reg)
        self.assertIn("注册尚未完成", reg)
        self.assertIn("注册失败，请检查填写后重试", reg)

    def test_guest_40100_still_silent_in_http(self) -> None:
        """足迹等游客接口仍须静默；仅登录凭证不得再用 40100。"""
        http = HTTP.read_text(encoding="utf-8")
        unauth = http.split("isUnauthorizedPayload(body)", 1)[1].split(
            "notifyFail(body.message", 1
        )[0]
        self.assertIn("localStorage.getItem('token')", unauth)
        self.assertIn("kickToLogin", unauth)
        # 无 token 分支不得在 40100 上无条件 notifyFail（会刷屏）
        guest_branch = unauth.split("if (localStorage.getItem('token'))", 1)[0]
        self.assertNotIn("notifyFail", guest_branch)


if __name__ == "__main__":
    unittest.main()
