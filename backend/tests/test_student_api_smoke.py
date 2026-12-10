"""学生端 API 全量冒烟编排单测（mock，不启真预览）。"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from app.services.student_api_smoke import FactorySmokeError, run_student_api_smoke


def test_smoke_requires_healthy_runtime():
    with pytest.raises(FactorySmokeError) as ei:
        run_student_api_smoke(
            project_id="p1",
            workspace=Path("."),
            spec={},
            backend_url="http://127.0.0.1:18080",
            frontend_url="http://127.0.0.1:15173",
            backend_status="stopped",
            frontend_status="healthy",
        )
    assert ei.value.payload.get("need_runtime") is True
    assert ei.value.payload.get("error_source") == "factory"
    assert "运行页" in ei.value.detail


def test_student_message_verbatim_on_apply_fail(tmp_path: Path):
    """mock 学生返回 message=名额不足 → 结果字符串全等。"""
    inv = {
        "count": 1,
        "controller_count": 1,
        "endpoints": [
            {
                "method": "GET",
                "path": "/api/tickets",
                "surface": "portal",
                "handler": "list",
                "flow_keys": [],
            }
        ],
        "surfaces": [],
    }

    class FakeResp:
        def __init__(self, status_code: int, payload):
            self.status_code = status_code
            self._payload = payload
            self.text = ""

        def json(self):
            return self._payload

    call_n = {"n": 0}

    def fake_request(method, url, **kwargs):
        call_n["n"] += 1
        u = str(url)
        if "captcha" in u:
            return FakeResp(200, {"code": 0, "data": {"key": "k", "code": "ABCD"}})
        if "login" in u:
            return FakeResp(200, {"code": 0, "data": {"username": "user"}})
        if "/api/meta" in u or u.rstrip("/").endswith(":18080"):
            return FakeResp(200, {"ok": True})
        if "ticket-main-path" in u:
            return FakeResp(200, {"code": 0, "data": {"ok": True}})
        if "/api/archive" in u:
            return FakeResp(
                200,
                {"code": 0, "data": {"list": [{"id": 1, "title": "活动A"}]}},
            )
        if "/api/tickets?" in u or u.endswith("/api/tickets"):
            return FakeResp(200, {"code": 0, "data": {"list": []}})
        if u.endswith("/api/tickets/apply"):
            return FakeResp(200, {"code": 4001, "message": "名额不足", "data": None})
        if method.upper() == "GET":
            return FakeResp(200, {"code": 0, "data": {}})
        return FakeResp(200, {"code": 0, "data": {}})

    fe_resp = FakeResp(200, {"ok": True})

    with (
        patch("app.services.student_api_smoke.load_api_inventory", return_value=inv),
        patch("httpx.Client") as Client,
    ):
        inst = MagicMock()
        inst.request.side_effect = fake_request
        inst.get.return_value = fe_resp
        inst.__enter__ = MagicMock(return_value=inst)
        inst.__exit__ = MagicMock(return_value=False)
        Client.return_value = inst

        out = run_student_api_smoke(
            project_id="p-msg",
            workspace=tmp_path,
            spec={
                "domain": "DOM-ACTIVITY",
                "runtime": {"ticket_mode": "archive"},
                "gate": {
                    "flow_api": {
                        "apply": {"need": ["/apply"]},
                        "approve": {"need": ["approve"]},
                        "return": {"need": ["/return"]},
                    }
                },
            },
            backend_url="http://127.0.0.1:18080",
            frontend_url="http://127.0.0.1:15173",
            backend_status="healthy",
            frontend_status="healthy",
        )

    apply_steps = [s for s in out["main_flow"] if s.get("name") == "apply"]
    assert apply_steps, "应有 apply 步骤"
    body = apply_steps[0].get("student_body")
    assert body is not None
    assert body.get("message") == "名额不足"
    assert apply_steps[0].get("error_source") == "student"
    assert apply_steps[0].get("ok") is False


def test_apply_json_includes_period_when_pick_date_range():
    from app.services.student_api_smoke import _apply_json

    body = _apply_json({"itemId": 9}, {})
    assert body is not None
    assert body["itemId"] == 9
    assert body.get("periodStart")
    assert body.get("periodEnd")
    assert body.get("dueAt")


def test_apply_json_includes_claim_code_when_required():
    from app.services.student_api_smoke import _apply_json

    body = _apply_json(
        {"itemId": 1, "claimCode": "3182"},
        {"schema": {"entities": {"ticket": {"requireClaimCode": True}}}},
    )
    assert body is not None
    assert body.get("pickupCode") == "3182"
    assert body.get("remark") == "3182"


def test_warm_context_verifies_archive_detail(monkeypatch):
    from app.services.student_api_smoke import _warm_context

    calls: list[str] = []

    def fake_request(client, method, url, **kwargs):
        u = str(url)
        calls.append(u)
        if "/api/archive?page" in u:
            return 200, {"code": 0, "data": {"list": [{"id": 9, "title": "A"}]}}, None
        if "/api/archive/9" in u:
            return 200, {"code": 0, "data": {"id": 9, "title": "A", "isbn": "x"}}, None
        if "/api/tickets" in u:
            return 200, {"code": 0, "data": {"list": []}}, None
        return 200, {"code": 0, "data": {}}, None

    monkeypatch.setattr("app.services.student_api_smoke._request", fake_request)
    ctx: dict = {}
    _warm_context(None, "http://127.0.0.1:18080/", ctx)
    assert ctx.get("itemId") == 9
    assert any("/api/archive/9" in c for c in calls)


def test_warm_context_skips_phantom_ticket_book_id(monkeypatch):
    """单据 bookId 指向已删档案时不得当作 apply 的 itemId。"""
    from app.services.student_api_smoke import _warm_context

    def fake_request(client, method, url, **kwargs):
        u = str(url)
        if "/api/archive?page" in u:
            return 200, {"code": 0, "data": {"list": []}}, None
        if "/api/archive/99" in u:
            return 200, {"code": 4004, "message": "对象不存在", "data": None}, None
        if "/api/tickets" in u:
            return (
                200,
                {
                    "code": 0,
                    "data": {
                        "list": [{"id": 1, "bookId": 99, "status": "pending"}],
                    },
                },
                None,
            )
        return 200, {"code": 0, "data": {}}, None

    monkeypatch.setattr("app.services.student_api_smoke._request", fake_request)
    ctx: dict = {}
    _warm_context(None, "http://127.0.0.1:18080/", ctx)
    assert ctx.get("itemId") is None
    assert ctx.get("pendingTicketId") == 1


def test_gate_fail_detail_uses_data_message(tmp_path: Path):
    inv = {
        "count": 0,
        "controller_count": 0,
        "endpoints": [],
        "surfaces": [],
    }

    class FakeResp:
        def __init__(self, status_code: int, payload):
            self.status_code = status_code
            self._payload = payload
            self.text = ""

        def json(self):
            return self._payload

    def fake_request(method, url, **kwargs):
        u = str(url)
        if "captcha" in u:
            return FakeResp(200, {"code": 0, "data": {"code": "ABCD"}})
        if "login" in u:
            return FakeResp(200, {"code": 0, "data": {}})
        if "ticket-main-path" in u:
            return FakeResp(
                200,
                {
                    "code": 0,
                    "message": "ok",
                    "data": {"ok": False, "message": "主路径未通过"},
                },
            )
        if "/api/meta" in u:
            return FakeResp(200, {"ok": True})
        if "/api/archive" in u or "/api/tickets" in u:
            return FakeResp(200, {"code": 0, "data": {"list": []}})
        return FakeResp(200, {"code": 0, "data": {}})

    with (
        patch("app.services.student_api_smoke.load_api_inventory", return_value=inv),
        patch("httpx.Client") as Client,
    ):
        inst = MagicMock()
        inst.request.side_effect = fake_request
        inst.get.return_value = FakeResp(200, {"ok": True})
        inst.__enter__ = MagicMock(return_value=inst)
        inst.__exit__ = MagicMock(return_value=False)
        Client.return_value = inst

        out = run_student_api_smoke(
            project_id="p-gate",
            workspace=tmp_path,
            # gate 自检只在「单据主链域」跑（见 student_api_smoke._ticket_flow_keys）；
            # 只给 domain 会让自检整步 skip，测不到 detail 回传
            spec={
                "domain": "DOM-ATTEND",
                "gate": {
                    "flow_api": {
                        "apply": {"file": "TicketController.java", "need": ["/apply"]},
                        "approve": {"file": "TicketController.java", "need": ["approve"]},
                        "return": {"file": "TicketController.java", "need": ["/return"]},
                    }
                },
            },
            backend_url="http://127.0.0.1:18080",
            frontend_url="http://127.0.0.1:15173",
            backend_status="healthy",
            frontend_status="healthy",
        )

    gate = next(s for s in out["main_flow"] if s["name"] == "gate_self_check")
    assert gate["ok"] is False
    assert gate["detail"] == "主路径未通过"


def test_attend_flow_plan_is_apply_approve_return():
    from app.services.student_api_smoke import _flow_api

    spec = {
        "domain": "DOM-ATTEND",
        "gate": {
            "flow_api": {
                "apply": {},
                "approve": {},
                "return": {},
            }
        },
    }
    assert list(_flow_api(spec).keys()) == ["apply", "approve", "return"]


def test_fill_path_skip_missing_id():
    from app.services.student_api_smoke import _fill_path

    filled, reason = _fill_path("/api/tickets/{id}/approve", {})
    assert filled is None
    assert reason and "缺少" in reason


def _fake_client(fake_request, fe_ok=True):
    class FakeResp:
        def __init__(self, status_code: int, payload):
            self.status_code = status_code
            self._payload = payload
            self.text = ""

        def json(self):
            return self._payload

    inst = MagicMock()
    inst.request.side_effect = fake_request
    inst.get.return_value = FakeResp(200, {"ok": True}) if fe_ok else FakeResp(500, {})
    inst.__enter__ = MagicMock(return_value=inst)
    inst.__exit__ = MagicMock(return_value=False)
    return inst, FakeResp


def test_instrument_dual_chain_runs_ticket_and_reserve(tmp_path: Path):
    """借+约双链：单据跑完后必须继续 reserve/cancel，不能提前 return。"""
    inv = {"count": 0, "controller_count": 0, "endpoints": [], "surfaces": []}
    ticket_seq = {"n": 0}

    class FakeResp:
        def __init__(self, status_code: int, payload):
            self.status_code = status_code
            self._payload = payload
            self.text = ""

        def json(self):
            return self._payload

    def fake_request(method, url, **kwargs):
        u = str(url)
        if "captcha" in u:
            return FakeResp(200, {"code": 0, "data": {"code": "ABCD"}})
        if "login" in u:
            return FakeResp(200, {"code": 0, "data": {}})
        if "ticket-main-path" in u:
            return FakeResp(200, {"code": 0, "data": {"ok": True, "mode": "archive"}})
        if "/api/meta" in u:
            return FakeResp(200, {"ok": True})
        if "/api/archive" in u and method.upper() == "GET":
            return FakeResp(200, {"code": 0, "data": {"list": [{"id": 7, "title": "仪器A"}]}})
        if "/api/tickets/apply" in u:
            return FakeResp(200, {"code": 0, "data": {"id": 100, "status": "pending"}})
        if "/approve" in u:
            return FakeResp(200, {"code": 0, "data": {"id": 100, "status": "approved"}})
        if "/return" in u:
            return FakeResp(200, {"code": 0, "data": {"id": 100, "status": "returned"}})
        if "/api/tickets" in u:
            ticket_seq["n"] += 1
            if ticket_seq["n"] <= 2:
                return FakeResp(200, {"code": 0, "data": {"list": []}})
            return FakeResp(
                200, {"code": 0, "data": {"list": [{"id": 100, "status": "pending"}]}}
            )
        if "/api/slots/reserve" in u:
            return FakeResp(200, {"code": 0, "data": {"id": 55}})
        if "/cancel" in u:
            return FakeResp(200, {"code": 0, "data": {"id": 55, "status": "cancelled"}})
        if "/api/slots" in u and "reservations" not in u:
            return FakeResp(200, {"code": 0, "data": {"list": [{"id": 9}]}})
        if "/api/slots/reservations" in u:
            return FakeResp(200, {"code": 0, "data": {"list": [{"id": 55}]}})
        return FakeResp(200, {"code": 0, "data": {}})

    with (
        patch("app.services.student_api_smoke.load_api_inventory", return_value=inv),
        patch("httpx.Client") as Client,
    ):
        inst = MagicMock()
        inst.request.side_effect = fake_request

        class FR:
            status_code = 200
            text = ""

            def json(self):
                return {"ok": True}

        inst.get.return_value = FR()
        inst.__enter__ = MagicMock(return_value=inst)
        inst.__exit__ = MagicMock(return_value=False)
        Client.return_value = inst

        out = run_student_api_smoke(
            project_id="p-inst",
            workspace=tmp_path,
            spec={
                "domain": "DOM-INSTRUMENT",
                "runtime": {"ticket_mode": "archive"},
                "gate": {
                    "flow_api": {
                        "apply": {},
                        "approve": {},
                        "return": {},
                        "overdue": {},
                        "remind": {},
                        "reserve": {},
                        "cancel": {},
                    }
                },
            },
            backend_url="http://127.0.0.1:18080",
            frontend_url="http://127.0.0.1:15173",
            backend_status="healthy",
            frontend_status="healthy",
        )

    names = [s["name"] for s in out["main_flow"]]
    assert "apply" in names
    assert "approve" in names
    assert "return" in names
    assert "reserve" in names
    assert "cancel" in names
    assert "flow_api_gap" not in names
    assert next(s for s in out["main_flow"] if s["name"] == "reserve")["ok"] is True


def test_favorites_chain_toggles_item(tmp_path: Path):
    inv = {"count": 0, "controller_count": 0, "endpoints": [], "surfaces": []}

    class FakeResp:
        def __init__(self, status_code: int, payload):
            self.status_code = status_code
            self._payload = payload
            self.text = ""

        def json(self):
            return self._payload

    def fake_request(method, url, **kwargs):
        u = str(url)
        if "captcha" in u:
            return FakeResp(200, {"code": 0, "data": {"code": "ABCD"}})
        if "login" in u:
            return FakeResp(200, {"code": 0, "data": {}})
        if "ticket-main-path" in u:
            return FakeResp(200, {"code": 0, "data": {"ok": True, "mode": "archive"}})
        if "/api/meta" in u:
            return FakeResp(200, {"ok": True})
        if "/api/archive" in u:
            return FakeResp(200, {"code": 0, "data": {"list": [{"id": 3}]}})
        if "/api/favorites/3/toggle" in u:
            return FakeResp(200, {"code": 0, "data": {"favorited": True}})
        if "/api/favorites" in u:
            return FakeResp(200, {"code": 0, "data": {"list": [{"id": 3}]}})
        return FakeResp(200, {"code": 0, "data": {}})

    with (
        patch("app.services.student_api_smoke.load_api_inventory", return_value=inv),
        patch("httpx.Client") as Client,
    ):
        inst = MagicMock()
        inst.request.side_effect = fake_request

        class FR:
            status_code = 200
            text = ""

            def json(self):
                return {"ok": True}

        inst.get.return_value = FR()
        inst.__enter__ = MagicMock(return_value=inst)
        inst.__exit__ = MagicMock(return_value=False)
        Client.return_value = inst

        out = run_student_api_smoke(
            project_id="p-fav",
            workspace=tmp_path,
            spec={
                "domain": "DOM-MEDIA",
                "gate": {"flow_api": {"favorites": {}}},
            },
            backend_url="http://127.0.0.1:18080",
            frontend_url="http://127.0.0.1:15173",
            backend_status="healthy",
            frontend_status="healthy",
        )

    names = [s["name"] for s in out["main_flow"]]
    assert "favorites" in names
    assert "favorites_list" in names
    assert next(s for s in out["main_flow"] if s["name"] == "favorites")["ok"] is True
    assert "flow_api_gap" not in names


def test_shop_cart_path_style_and_demo_pay(tmp_path: Path):
    """cart_mutate=path + 演示支付：须打 /api/cart/{id} 且下单带 payChannel。"""
    inv = {"count": 0, "controller_count": 0, "endpoints": [], "surfaces": []}
    seen: list[tuple[str, str, Any]] = []

    class FakeResp:
        def __init__(self, status_code: int, payload):
            self.status_code = status_code
            self._payload = payload
            self.text = ""

        def json(self):
            return self._payload

    def fake_request(method, url, **kwargs):
        u = str(url)
        body = kwargs.get("json")
        seen.append((method.upper(), u, body))
        if "captcha" in u:
            return FakeResp(200, {"code": 0, "data": {"code": "ABCD"}})
        if "login" in u:
            return FakeResp(200, {"code": 0, "data": {}})
        if "/api/meta" in u:
            return FakeResp(200, {"ok": True})
        if "/api/archive" in u:
            return FakeResp(200, {"code": 0, "data": {"list": [{"id": 9, "title": "果"}]}})
        if u.rstrip("/").endswith("/api/cart"):
            return FakeResp(405, {"code": 4001, "message": "Request method 'POST' is not supported"})
        if "/api/cart/9" in u:
            return FakeResp(200, {"code": 0, "data": {"ok": True}})
        if u.endswith("/api/orders"):
            ch = (body or {}).get("payChannel")
            pw = (body or {}).get("payPassword")
            if ch not in ("alipay", "wechat") or not pw or len(str(pw)) < 4:
                return FakeResp(200, {"code": 4001, "message": "请选择支付宝或微信支付"})
            return FakeResp(200, {"code": 0, "data": {"id": 1}})
        return FakeResp(200, {"code": 0, "data": {}})

    with (
        patch("app.services.student_api_smoke.load_api_inventory", return_value=inv),
        patch("httpx.Client") as Client,
    ):
        inst = MagicMock()
        inst.request.side_effect = fake_request
        inst.get.return_value = FakeResp(200, {"ok": True})
        inst.__enter__ = MagicMock(return_value=inst)
        inst.__exit__ = MagicMock(return_value=False)
        Client.return_value = inst

        out = run_student_api_smoke(
            project_id="p-shop-style",
            workspace=tmp_path,
            spec={
                "domain": "DOM-SHOP",
                "api_style": {"item_ref": "path", "cart_mutate": "path"},
                "schema": {"shopMarketplace": True, "demoPay": True},
                "gate": {"flow_api": {"cart": {}, "place": {}}},
            },
            backend_url="http://127.0.0.1:18080",
            frontend_url="http://127.0.0.1:15173",
            backend_status="healthy",
            frontend_status="healthy",
        )

    cart = next(s for s in out["main_flow"] if s["name"] == "cart")
    place = next(s for s in out["main_flow"] if s["name"] == "place")
    gate = next(s for s in out["main_flow"] if s["name"] == "gate_self_check")
    assert cart["ok"] is True
    assert place["ok"] is True
    assert gate.get("skip") is True
    assert any("/api/cart/9" in u for _, u, _ in seen)
    assert not any(
        m == "POST" and u.rstrip("/").endswith("/api/cart") for m, u, _ in seen
    )
    assert any(
        (b or {}).get("payChannel") == "alipay" and (b or {}).get("payPassword") == "1234"
        for m, u, b in seen
        if u.endswith("/api/orders")
    )


def test_inventory_skip_reason_protects_session():
    from app.services.student_api_smoke import _inventory_skip_reason

    assert _inventory_skip_reason("POST", "/api/auth/logout")
    assert _inventory_skip_reason("POST", "/api/admin/online-sessions/abc/kick")
    assert _inventory_skip_reason("POST", "/api/auth/my-sessions/abc/kick")
    assert _inventory_skip_reason("POST", "/api/auth/force-change-password")
    assert _inventory_skip_reason("POST", "/api/auth/login")
    # 勿误伤 login-logs（旧 startswith 会误跳过）
    assert _inventory_skip_reason("GET", "/api/auth/login-logs") is None
    assert _inventory_skip_reason("POST", "/api/cart") is None


def test_remaining_flow_keys_probed_via_need_not_special_cased(tmp_path: Path):
    """未专有编排的 flow_api 键按 need/inventory 通用探测，不靠能力名特例。"""
    inv = {
        "count": 2,
        "controller_count": 1,
        "endpoints": [
            {
                "method": "GET",
                "path": "/api/dm/conversations",
                "surface": "portal",
                "handler": "conversations",
                "flow_keys": ["dm"],
            },
            {
                "method": "GET",
                "path": "/api/loyalty/me",
                "surface": "portal",
                "handler": "me",
                "flow_keys": ["loyalty"],
            },
        ],
        "surfaces": [],
    }

    class FakeResp:
        def __init__(self, status_code: int, payload):
            self.status_code = status_code
            self._payload = payload
            self.text = ""

        def json(self):
            return self._payload

    seen: list[str] = []

    def fake_request(method, url, **kwargs):
        u = str(url)
        seen.append(u)
        if "captcha" in u:
            return FakeResp(200, {"code": 0, "data": {"code": "ABCD"}})
        if "login" in u:
            return FakeResp(200, {"code": 0, "data": {}})
        if "/api/meta" in u:
            return FakeResp(200, {"ok": True})
        if "/api/archive" in u:
            return FakeResp(200, {"code": 0, "data": {"list": [{"id": 9}]}})
        return FakeResp(200, {"code": 0, "data": {"list": []}})

    with (
        patch("app.services.student_api_smoke.load_api_inventory", return_value=inv),
        patch("httpx.Client") as Client,
    ):
        inst = MagicMock()
        inst.request.side_effect = fake_request
        inst.get.return_value = FakeResp(200, {"ok": True})
        inst.__enter__ = MagicMock(return_value=inst)
        inst.__exit__ = MagicMock(return_value=False)
        Client.return_value = inst

        out = run_student_api_smoke(
            project_id="p-islands",
            workspace=tmp_path,
            spec={
                "domain": "DOM-SHOP",
                "gate": {
                    "flow_api": {
                        "cart": {},
                        "place": {},
                        "dm": {"need": ["/api/dm"]},
                        "loyalty": {"need": ["/api/loyalty"]},
                        "vote": {"need": ["/api/vote"]},
                    }
                },
            },
            backend_url="http://127.0.0.1:18080",
            frontend_url="http://127.0.0.1:15173",
            backend_status="healthy",
            frontend_status="healthy",
        )

    names = [s["name"] for s in out["main_flow"]]
    for key in ("dm", "loyalty", "vote", "cart", "place"):
        assert key in names
    assert "flow_api_gap" not in names
    assert any("/api/dm/conversations" in u for u in seen)
    assert any("/api/loyalty/me" in u for u in seen)
    assert any("/api/vote" in u for u in seen)


def test_summarize_fails_any_main_flow_step_without_name_whitelist():
    from app.services.student_api_smoke import _summarize

    out = _summarize(
        backend_url="http://x",
        frontend_url="http://y",
        inventory={"count": 0},
        endpoints_out=[],
        main_flow=[
            {"name": "fe_health", "ok": True},
            {"name": "be_health", "ok": True},
            {"name": "login:user", "ok": True},
            {"name": "seat_select", "ok": False, "error_source": "student", "skip": False},
        ],
    )
    assert out["ok"] is False
    assert out["student_failures"] >= 1


def test_empty_flow_api_synthesizes_portal_gets(tmp_path: Path):
    """无 flow_api 的域也要从 inventory 合成门户探测，不能整段跳过。"""
    inv = {
        "count": 1,
        "controller_count": 1,
        "endpoints": [
            {
                "method": "GET",
                "path": "/api/archive",
                "surface": "portal",
                "handler": "list",
                "flow_keys": [],
            }
        ],
        "surfaces": [],
    }

    class FakeResp:
        def __init__(self, status_code: int, payload):
            self.status_code = status_code
            self._payload = payload
            self.text = ""

        def json(self):
            return self._payload

    def fake_request(method, url, **kwargs):
        u = str(url)
        if "captcha" in u:
            return FakeResp(200, {"code": 0, "data": {"code": "ABCD"}})
        if "login" in u:
            return FakeResp(200, {"code": 0, "data": {}})
        if "/api/meta" in u:
            return FakeResp(200, {"ok": True})
        return FakeResp(200, {"code": 0, "data": {"list": []}})

    with (
        patch("app.services.student_api_smoke.load_api_inventory", return_value=inv),
        patch("httpx.Client") as Client,
    ):
        inst = MagicMock()
        inst.request.side_effect = fake_request
        inst.get.return_value = FakeResp(200, {"ok": True})
        inst.__enter__ = MagicMock(return_value=inst)
        inst.__exit__ = MagicMock(return_value=False)
        Client.return_value = inst

        out = run_student_api_smoke(
            project_id="p-empty-fa",
            workspace=tmp_path,
            spec={"domain": "DOM-GENERIC", "gate": {"flow_api": {}}},
            backend_url="http://127.0.0.1:18080",
            frontend_url="http://127.0.0.1:15173",
            backend_status="healthy",
            frontend_status="healthy",
        )

    names = [s["name"] for s in out["main_flow"]]
    assert "flow_plan" in names
    assert any(n.startswith("api_") for n in names)
    assert not any(
        s.get("name") == "flow_api" and s.get("skip") for s in out["main_flow"]
    )


def test_all_domains_default_flow_api_probeable_on_baseline():
    """68 域默认 gate.flow_api：专有链或 need/inventory 须能探到，禁止按域开特例。"""
    from pathlib import Path

    from app.bake.api_inventory import load_api_inventory
    from app.bake.domains import DOMAINS
    from app.services.student_api_smoke import (
        _flow_need_paths,
        _inventory_probes_for_flow_key,
    )

    special = {
        "apply",
        "approve",
        "return",
        "complete",
        "cart",
        "place",
        "reserve",
        "cancel",
        "favorites",
        "publish",
        "overdue",
        "remind",
    }
    root = Path(__file__).resolve().parents[2]
    inv = load_api_inventory(root / "skeletons" / "baseline", {"gate": {"flow_api": {}}})
    assert inv and inv.get("endpoints")
    endpoints = list(inv["endpoints"])
    ctx = {"itemId": 1, "id": 1, "ticketId": 1}
    bad: list[str] = []
    for dom, meta in sorted(DOMAINS.items()):
        fa = ((meta or {}).get("gate") or {}).get("flow_api") or {}
        if not isinstance(fa, dict) or not fa:
            # 空 flow_api 靠 inventory 合成；基线至少要有门户 GET
            if not any(
                str(e.get("method")).upper() == "GET"
                and str(e.get("surface")) in ("portal", "baseline")
                and str(e.get("path", "")).startswith("/api/")
                and "{" not in str(e.get("path", ""))
                for e in endpoints
            ):
                bad.append(f"{dom}: empty flow_api and no portal GET")
            continue
        for key, rule in fa.items():
            if key in special:
                continue
            needs = _flow_need_paths(rule)
            cands = _inventory_probes_for_flow_key(key, needs, endpoints, ctx)
            if not cands and needs:
                bad.append(f"{dom}.{key}: need={needs}")
    assert not bad, "不可探测:\n" + "\n".join(bad)


def test_logout_probe_skipped_keeps_flow_logged_in(tmp_path: Path):
    """inventory 含 logout 时必须跳过，否则会清会话导致 cart 未登录。"""
    inv = {
        "count": 2,
        "controller_count": 1,
        "endpoints": [
            {
                "method": "POST",
                "path": "/api/auth/logout",
                "surface": "baseline",
                "handler": "logout",
                "flow_keys": [],
                "controller": "AuthController",
            },
            {
                "method": "POST",
                "path": "/api/cart",
                "surface": "portal",
                "handler": "add",
                "flow_keys": [],
            },
        ],
        "surfaces": [],
    }

    class FakeResp:
        def __init__(self, status_code: int, payload):
            self.status_code = status_code
            self._payload = payload
            self.text = ""

        def json(self):
            return self._payload

    logged_out = {"n": 0}

    def fake_request(method, url, **kwargs):
        u = str(url)
        if "captcha" in u:
            return FakeResp(200, {"code": 0, "data": {"code": "ABCD"}})
        if u.rstrip("/").endswith("/api/auth/login") or "/api/auth/login" in u and "login-logs" not in u:
            if method.upper() == "POST":
                return FakeResp(200, {"code": 0, "data": {}})
        if "logout" in u:
            logged_out["n"] += 1
            return FakeResp(200, {"code": 0, "data": None})
        if "/api/meta" in u:
            return FakeResp(200, {"ok": True})
        if "/api/archive" in u:
            return FakeResp(200, {"code": 0, "data": {"list": [{"id": 2}]}})
        if "/api/cart" in u:
            if logged_out["n"]:
                return FakeResp(200, {"code": 40100, "message": "未登录", "data": None})
            return FakeResp(200, {"code": 0, "data": {}})
        if "/api/orders" in u:
            if logged_out["n"]:
                return FakeResp(200, {"code": 40100, "message": "未登录", "data": None})
            return FakeResp(200, {"code": 0, "data": {"id": 1}})
        return FakeResp(200, {"code": 0, "data": {}})

    with (
        patch("app.services.student_api_smoke.load_api_inventory", return_value=inv),
        patch("httpx.Client") as Client,
    ):
        inst = MagicMock()
        inst.request.side_effect = fake_request
        inst.get.return_value = FakeResp(200, {"ok": True})
        inst.__enter__ = MagicMock(return_value=inst)
        inst.__exit__ = MagicMock(return_value=False)
        Client.return_value = inst

        out = run_student_api_smoke(
            project_id="p-logout-skip",
            workspace=tmp_path,
            spec={
                "domain": "DOM-SHOP",
                "gate": {"flow_api": {"cart": {}, "place": {}}},
            },
            backend_url="http://127.0.0.1:18080",
            frontend_url="http://127.0.0.1:15173",
            backend_status="healthy",
            frontend_status="healthy",
        )

    assert logged_out["n"] == 0
    logout_row = next(e for e in out["endpoints"] if e.get("path") == "/api/auth/logout")
    assert logout_row.get("skip") is True
    assert logout_row.get("controller") == "AuthController"
    cart = next(s for s in out["main_flow"] if s["name"] == "cart")
    assert cart.get("ok") is True


def test_portal_user_prefers_demo_accounts():
    from app.services.student_api_smoke import _admin_user, _portal_user, _resolve_portal_creds

    spec = {
        "domain": "DOM-SHOP",
        "schema": {
            "demoAccounts": [
                {"role": "admin", "username": "boss", "password": "boss999"},
                {"role": "user", "username": "buyer", "password": "buyer999"},
            ]
        },
    }
    assert _portal_user(spec) == ("buyer", "buyer999")
    assert _admin_user(spec) == ("boss", "boss999")
    u, p, la = _resolve_portal_creds(spec)
    assert (u, p, la) == ("buyer", "buyer999", None)
    u2, p2, la2 = _resolve_portal_creds(
        spec, username="x", password="y", login_as="user"
    )
    assert (u2, p2, la2) == ("x", "y", "user")
    u3, p3, la3 = _resolve_portal_creds(spec, login_as="portal")
    assert (u3, p3, la3) == ("buyer", "buyer999", "portal")


def test_smoke_override_creds_and_login_as(tmp_path: Path):
    """显式凭据 + loginAs 写入门户登录 body；管理端仍走 demoAccounts。"""
    inv = {
        "count": 0,
        "controller_count": 0,
        "endpoints": [],
        "surfaces": [],
    }

    class FakeResp:
        def __init__(self, status_code: int, payload):
            self.status_code = status_code
            self._payload = payload
            self.text = ""

        def json(self):
            return self._payload

    logins: list[dict] = []

    def fake_request(method, url, **kwargs):
        u = str(url)
        if "captcha" in u:
            return FakeResp(200, {"code": 0, "data": {"code": "ABCD"}})
        if "login" in u:
            body = kwargs.get("json") or {}
            logins.append(dict(body))
            return FakeResp(200, {"code": 0, "data": {"username": body.get("username")}})
        if "/api/meta" in u or u.rstrip("/").endswith(":18080"):
            return FakeResp(200, {"ok": True})
        return FakeResp(200, {"code": 0, "data": {}})

    with (
        patch("app.services.student_api_smoke.load_api_inventory", return_value=inv),
        patch("httpx.Client") as Client,
    ):
        inst = MagicMock()
        inst.request.side_effect = fake_request
        inst.get.return_value = FakeResp(200, {"ok": True})
        inst.__enter__ = MagicMock(return_value=inst)
        inst.__exit__ = MagicMock(return_value=False)
        Client.return_value = inst

        out = run_student_api_smoke(
            project_id="p-creds",
            workspace=tmp_path,
            spec={
                "domain": "DOM-SHOP",
                "schema": {
                    "demoAccounts": [
                        {"role": "admin", "username": "boss", "password": "boss999"},
                        {"role": "user", "username": "buyer", "password": "buyer999"},
                    ]
                },
            },
            backend_url="http://127.0.0.1:18080",
            frontend_url="http://127.0.0.1:15173",
            backend_status="healthy",
            frontend_status="healthy",
            username="alice",
            password="alice123",
            login_as="user",
        )

    assert out["main_flow"]
    assert any(s.get("name") == "login:alice" and s.get("ok") for s in out["main_flow"])
    assert any(s.get("name") == "login:boss" and s.get("ok") for s in out["main_flow"])
    portal_login = next(b for b in logins if b.get("username") == "alice")
    assert portal_login.get("password") == "alice123"
    assert portal_login.get("loginAs") == "user"
    assert portal_login.get("captcha") == "ABCD"
    admin_login = next(b for b in logins if b.get("username") == "boss")
    assert admin_login.get("password") == "boss999"
    assert "loginAs" not in admin_login
