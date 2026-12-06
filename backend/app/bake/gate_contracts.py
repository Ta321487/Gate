"""薄领域门禁契约：文件清单 + gate_* 工厂（非 gates/ 评测包）。"""

from __future__ import annotations


# 薄报修壳门禁：文件均在 baseline，多领域共用（文案用 features 对齐）
_GATE_STANDALONE_TICKET_FILES = [
    "backend/src/main/java/com/thesis/capability/TicketStore.java",
    "backend/src/main/java/com/thesis/capability/TicketLookupStore.java",
    "backend/src/main/java/com/thesis/common/AdminAuth.java",
    "backend/src/main/java/com/thesis/controller/TicketController.java",
    "backend/src/main/java/com/thesis/controller/TicketDashboardController.java",
    "backend/src/main/java/com/thesis/controller/LookupController.java",
    "backend/src/main/java/com/thesis/controller/LookupAdminController.java",
    "backend/src/main/java/com/thesis/controller/UsersAdminController.java",
    "backend/src/main/java/com/thesis/controller/GateController.java",
    "backend/src/main/java/com/thesis/controller/NoticeController.java",
    "backend/src/main/java/com/thesis/controller/MessageController.java",
    "backend/src/main/java/com/thesis/service/MessageStore.java",
    "backend/src/main/java/com/thesis/controller/AuthController.java",
    "backend/src/main/java/com/thesis/controller/ProfileController.java",
    "backend/src/main/java/com/thesis/config/DomainRuntimeBinder.java",
    "frontend/src/views/user/MyTickets.vue",
    "frontend/src/views/admin/TicketsAdmin.vue",
    "frontend/src/views/admin/TicketRecordsAdmin.vue",
    "frontend/src/views/admin/TicketDashboard.vue",
    "frontend/src/views/admin/LookupSitesAdmin.vue",
    "frontend/src/views/admin/LookupTypesAdmin.vue",
    "frontend/src/views/admin/UsersAdmin.vue",
    "frontend/src/views/Notices.vue",
    "frontend/src/views/NoticeDetail.vue",
    "frontend/src/views/admin/NoticesAdmin.vue",
    "frontend/src/components/MessageBell.vue",
    "frontend/src/views/Profile.vue",
    "frontend/src/views/Login.vue",
    "frontend/src/views/Register.vue",
    "frontend/src/layouts/PortalLayout.vue",
    "frontend/src/layouts/AdminLayout.vue",
    "frontend/src/utils/domainSchema.js",
    "frontend/src/appDelivered.js",
    "frontend/src/router/index.js",
    "sql/schema.sql",
]


def gate_standalone_ticket(
    *,
    flow_feature: str,
    records_feature: str,
    users_feature: str,
    site_feature: str,
    type_feature: str,
    dashboard_feature: str = "管理端工作台",
    notice_feature: str = "公告管理",
) -> dict:
    """报修类薄领域共用 ZIP/路由/主路径门禁。"""
    return {
        "routes": [
            {"seg": "tickets", "from_feature": flow_feature},
            {"seg": "admin/dashboard", "from_feature": dashboard_feature},
            {"seg": "admin/tickets", "from_feature": flow_feature},
            {"seg": "admin/ticket-records", "from_feature": records_feature},
            {"seg": "admin/sites", "from_feature": site_feature},
            {"seg": "admin/types", "from_feature": type_feature},
            {"seg": "admin/users", "from_feature": users_feature},
            {"seg": "admin/notices", "from_feature": notice_feature},
            {"seg": "notices", "from_feature": notice_feature},
            {"seg": "notices/:id", "from_feature": notice_feature},
            {"seg": "profile", "from_baseline": "profile"},
            {"seg": "register", "from_baseline": "register"},
        ],
        "files": list(_GATE_STANDALONE_TICKET_FILES),
        "flow_api": {
            "apply": {"file": "TicketController.java", "need": ["/apply", "applyStandalone"]},
            "approve": {"file": "TicketController.java", "need": ["approve"]},
            "complete": {"file": "TicketController.java", "need": ["/complete", "complete"]},
        },
        "admin_invariants": {
            "require_super_auth": True,
            "master_kind": "lookup",
            "master_menus": ["lookup_site", "lookup_type"],
            "super_menus": ["users", "content", "lookup_site", "lookup_type"],
        },
    }


# 薄借用壳：档案检索 + 单据流（设备/组 A；文件均在 baseline）
_GATE_ARCHIVE_TICKET_FILES = [
    "backend/src/main/java/com/thesis/capability/ArchiveStore.java",
    "backend/src/main/java/com/thesis/capability/TicketStore.java",
    "backend/src/main/java/com/thesis/capability/RecommendStore.java",
    "backend/src/main/java/com/thesis/common/AdminAuth.java",
    "backend/src/main/java/com/thesis/controller/ArchiveController.java",
    "backend/src/main/java/com/thesis/controller/CategoryController.java",
    "backend/src/main/java/com/thesis/controller/TicketController.java",
    "backend/src/main/java/com/thesis/controller/TicketDashboardController.java",
    "backend/src/main/java/com/thesis/controller/RecommendController.java",
    "backend/src/main/java/com/thesis/controller/UsersAdminController.java",
    "backend/src/main/java/com/thesis/controller/GateController.java",
    "backend/src/main/java/com/thesis/controller/NoticeController.java",
    "backend/src/main/java/com/thesis/controller/MessageController.java",
    "backend/src/main/java/com/thesis/service/MessageStore.java",
    "backend/src/main/java/com/thesis/controller/AuthController.java",
    "backend/src/main/java/com/thesis/controller/ProfileController.java",
    "backend/src/main/java/com/thesis/config/DomainRuntimeBinder.java",
    "frontend/src/views/user/ArchiveBrowse.vue",
    "frontend/src/components/RecommendStrip.vue",
    "frontend/src/components/MessageBell.vue",
    "frontend/src/views/user/MyTickets.vue",
    "frontend/src/views/admin/ArchiveAdmin.vue",
    "frontend/src/views/admin/CategoriesAdmin.vue",
    "frontend/src/views/admin/TicketsAdmin.vue",
    "frontend/src/views/admin/TicketRecordsAdmin.vue",
    "frontend/src/views/admin/TicketDashboard.vue",
    "frontend/src/views/admin/UsersAdmin.vue",
    "frontend/src/views/Notices.vue",
    "frontend/src/views/NoticeDetail.vue",
    "frontend/src/views/admin/NoticesAdmin.vue",
    "frontend/src/views/Profile.vue",
    "frontend/src/views/Login.vue",
    "frontend/src/views/Register.vue",
    "frontend/src/layouts/PortalLayout.vue",
    "frontend/src/layouts/AdminLayout.vue",
    "frontend/src/utils/domainSchema.js",
    "frontend/src/appDelivered.js",
    "frontend/src/router/index.js",
    "sql/schema.sql",
]

_GATE_OVERDUE_FILE = "frontend/src/views/admin/OverdueAdmin.vue"


def gate_archive_ticket(
    *,
    archive_feature: str,
    flow_feature: str,
    records_feature: str,
    users_feature: str,
    category_feature: str = "分类管理",
    overdue_feature: str = "归还 / 逾期",
    dashboard_feature: str = "管理端工作台",
    notice_feature: str = "公告管理",
    with_deadline: bool = True,
    user_publish: bool = False,
    publish_feature: str = "用户发帖",
) -> dict:
    """借用/收藏类薄领域：archive + ticket_flow（±quota ±deadline）共用门禁。"""
    routes = [
        {"seg": "archive", "from_feature": archive_feature},
        {"seg": "tickets", "from_feature": flow_feature},
        {"seg": "admin/dashboard", "from_feature": dashboard_feature},
        {"seg": "admin/archive", "from_feature": archive_feature},
        {"seg": "admin/categories", "from_feature": category_feature},
        {"seg": "admin/tickets", "from_feature": flow_feature},
        {"seg": "admin/ticket-records", "from_feature": records_feature},
        {"seg": "admin/users", "from_feature": users_feature},
        {"seg": "admin/notices", "from_feature": notice_feature},
        {"seg": "notices", "from_feature": notice_feature},
        {"seg": "notices/:id", "from_feature": notice_feature},
        {"seg": "profile", "from_baseline": "profile"},
        {"seg": "register", "from_baseline": "register"},
    ]
    files = list(_GATE_ARCHIVE_TICKET_FILES)
    if user_publish:
        routes.insert(1, {"seg": "my-archive", "from_feature": publish_feature})
        files.append("frontend/src/views/user/MyArchive.vue")
    if with_deadline:
        routes.insert(
            7 + (1 if user_publish else 0),
            {"seg": "admin/overdue", "from_feature": overdue_feature},
        )
        files.append(_GATE_OVERDUE_FILE)
    flow_api = {
        "apply": {"file": "TicketController.java", "need": ["/apply", "TicketStore.apply"]},
        "approve": {"file": "TicketController.java", "need": ["approve"]},
        "return": {"file": "TicketController.java", "need": ["/return", "complete"]},
    }
    if user_publish:
        flow_api["publish"] = {
            "file": "ArchiveController.java",
            "need": ["/publish", "ArchiveStore.addUserPost"],
        }
    if with_deadline:
        flow_api["overdue"] = {"file": "TicketController.java", "need": ["/overdue", "markOverdue"]}
        flow_api["remind"] = {"file": "TicketController.java", "need": ["/remind", "remind"]}
    return {
        "routes": routes,
        "files": files,
        "flow_api": flow_api,
        "admin_invariants": {
            "require_super_auth": True,
            "master_kind": "archive",
            "master_menus": ["archive", "category"],
            "super_menus": ["users", "content", "archive", "category"],
        },
    }


_GATE_ORDER_FILES = [
    "backend/src/main/java/com/thesis/capability/ArchiveStore.java",
    "backend/src/main/java/com/thesis/capability/OrderStore.java",
    "backend/src/main/java/com/thesis/controller/ArchiveController.java",
    "backend/src/main/java/com/thesis/controller/OrderController.java",
    "backend/src/main/java/com/thesis/controller/TicketDashboardController.java",
    "backend/src/main/java/com/thesis/controller/MessageController.java",
    "backend/src/main/java/com/thesis/service/MessageStore.java",
    "frontend/src/views/user/ArchiveBrowse.vue",
    "frontend/src/views/user/Cart.vue",
    "frontend/src/views/user/MyOrders.vue",
    "frontend/src/views/admin/ArchiveAdmin.vue",
    "frontend/src/views/admin/OrdersAdmin.vue",
    "frontend/src/views/admin/TicketDashboard.vue",
    "frontend/src/components/MessageBell.vue",
    "frontend/src/layouts/PortalLayout.vue",
    "frontend/src/layouts/AdminLayout.vue",
    "frontend/src/utils/apiCalls.js",
    "frontend/src/router/index.js",
    "sql/schema.sql",
]

_GATE_SLOT_FILES = [
    "backend/src/main/java/com/thesis/capability/ArchiveStore.java",
    "backend/src/main/java/com/thesis/capability/SlotStore.java",
    "backend/src/main/java/com/thesis/controller/ArchiveController.java",
    "backend/src/main/java/com/thesis/controller/SlotController.java",
    "backend/src/main/java/com/thesis/controller/TicketDashboardController.java",
    "backend/src/main/java/com/thesis/controller/MessageController.java",
    "backend/src/main/java/com/thesis/service/MessageStore.java",
    "frontend/src/views/user/ArchiveBrowse.vue",
    "frontend/src/views/user/SlotBook.vue",
    "frontend/src/views/user/MyReservations.vue",
    "frontend/src/views/admin/ArchiveAdmin.vue",
    "frontend/src/views/admin/ReservationsAdmin.vue",
    "frontend/src/views/admin/TicketDashboard.vue",
    "frontend/src/components/MessageBell.vue",
    "frontend/src/layouts/PortalLayout.vue",
    "frontend/src/layouts/AdminLayout.vue",
    "frontend/src/router/index.js",
    "sql/schema.sql",
]

_GATE_LOYALTY_FILES = [
    "backend/src/main/java/com/thesis/capability/LoyaltyStore.java",
    "backend/src/main/java/com/thesis/controller/LoyaltyController.java",
    "frontend/src/views/user/Cart.vue",
    "frontend/src/views/admin/UsersAdmin.vue",
    "frontend/src/utils/domainSchema.js",
]


_GATE_GUESTBOOK_FILES = [
    "backend/src/main/java/com/thesis/service/GuestbookStore.java",
    "backend/src/main/java/com/thesis/controller/GuestbookController.java",
    "frontend/src/views/Guestbook.vue",
    "frontend/src/views/admin/GuestbookAdmin.vue",
    "frontend/src/layouts/PortalLayout.vue",
    "frontend/src/layouts/AdminLayout.vue",
    "frontend/src/router/index.js",
]


def merge_guestbook_gate(gate: dict, caps: list[str] | None) -> dict:
    """叠加留言板文件、路由与 flow_api。"""
    caps = set(caps or [])
    if "guestbook" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_GUESTBOOK_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    if "guestbook" not in have:
        routes.append({"seg": "guestbook", "from_feature": "访客留言"})
    if "admin/guestbook" not in have:
        routes.append({"seg": "admin/guestbook", "from_feature": "访客留言"})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["guestbook"] = {"file": "GuestbookController.java", "need": ["/api/guestbook"]}
    out["flow_api"] = flow
    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    if "guestbook" not in super_menus:
        # 插在 content 前
        if "content" in super_menus:
            super_menus.insert(super_menus.index("content"), "guestbook")
        else:
            super_menus.append("guestbook")
        inv["super_menus"] = super_menus
        out["admin_invariants"] = inv
    return out


_GATE_ITEM_COMMENT_FILES = [
    "backend/src/main/java/com/thesis/service/ItemCommentStore.java",
    "backend/src/main/java/com/thesis/controller/ItemCommentController.java",
    "frontend/src/views/user/ArchiveBrowse.vue",
    "frontend/src/views/admin/ItemCommentAdmin.vue",
    "frontend/src/router/index.js",
]


def merge_item_comment_gate(gate: dict, caps: list[str] | None) -> dict:
    """条下评论：详情抽屉 + 管理端删评 + API。"""
    caps = set(caps or [])
    if "item_comment" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_ITEM_COMMENT_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    if "admin/item-comments" not in have:
        routes.append({"seg": "admin/item-comments", "from_feature": "条下评论"})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["item_comment"] = {
        "file": "ItemCommentController.java",
        "need": ["/api/item-comments"],
    }
    out["flow_api"] = flow
    return out


_GATE_AI_ASSISTANT_FILES = [
    "backend/src/main/java/com/thesis/service/AiAssistantStore.java",
    "backend/src/main/java/com/thesis/service/AiBizContext.java",
    "backend/src/main/java/com/thesis/service/DeepSeekClient.java",
    "backend/src/main/java/com/thesis/controller/AiAssistantController.java",
    "frontend/src/views/AiAssistant.vue",
    "frontend/src/views/admin/AiKnowledgeAdmin.vue",
    "frontend/src/components/AiAssistantFloat.vue",
    "frontend/src/layouts/PortalLayout.vue",
    "frontend/src/layouts/AdminLayout.vue",
    "frontend/src/router/index.js",
]


def merge_ai_assistant_gate(gate: dict, caps: list[str] | None) -> dict:
    """叠加 AI 助手文件、路由与 flow_api。"""
    caps = set(caps or [])
    if "ai_assistant" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_AI_ASSISTANT_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    if "ai-assistant" not in have:
        routes.append({"seg": "ai-assistant", "from_feature": "AI智能助手"})
    if "admin/ai-knowledge" not in have:
        routes.append({"seg": "admin/ai-knowledge", "from_feature": "AI智能助手"})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["ai_assistant"] = {
        "file": "AiAssistantController.java",
        "need": ["/api/ai-assistant"],
    }
    out["flow_api"] = flow
    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    if "ai_knowledge" not in super_menus:
        if "content" in super_menus:
            super_menus.insert(super_menus.index("content"), "ai_knowledge")
        else:
            super_menus.append("ai_knowledge")
        inv["super_menus"] = super_menus
        out["admin_invariants"] = inv
    return out


_GATE_EXAM_FILES = [
    "backend/src/main/java/com/thesis/service/ExamStore.java",
    "backend/src/main/java/com/thesis/controller/ExamController.java",
    "frontend/src/views/ExamPapers.vue",
    "frontend/src/views/ExamTake.vue",
    "frontend/src/views/ExamAttempts.vue",
    "frontend/src/views/ExamPractice.vue",
    "frontend/src/views/ExamRank.vue",
    "frontend/src/views/ExamWrongbook.vue",
    "frontend/src/views/admin/ExamQuestionsAdmin.vue",
    "frontend/src/views/admin/ExamPapersAdmin.vue",
    "frontend/src/views/admin/ExamMarkAdmin.vue",
    "frontend/src/layouts/PortalLayout.vue",
    "frontend/src/layouts/AdminLayout.vue",
    "frontend/src/router/index.js",
    "frontend/src/utils/menuRoutes.js",
]


_GATE_SURVEY_FILES = [
    "backend/src/main/java/com/thesis/service/SurveyStore.java",
    "backend/src/main/java/com/thesis/controller/SurveyController.java",
    "frontend/src/views/SurveyForms.vue",
    "frontend/src/views/SurveyFill.vue",
    "frontend/src/views/SurveyMine.vue",
    "frontend/src/views/admin/SurveyFormsAdmin.vue",
    "frontend/src/views/admin/SurveyStatsAdmin.vue",
    "frontend/src/layouts/PortalLayout.vue",
    "frontend/src/layouts/AdminLayout.vue",
    "frontend/src/router/index.js",
    "frontend/src/utils/menuRoutes.js",
]


_GATE_DOCLIB_FILES = [
    "backend/src/main/java/com/thesis/service/DoclibStore.java",
    "backend/src/main/java/com/thesis/controller/DoclibController.java",
    "frontend/src/views/DocBrowse.vue",
    "frontend/src/views/DocMine.vue",
    "frontend/src/views/admin/DocFilesAdmin.vue",
    "frontend/src/views/admin/DocLogsAdmin.vue",
    "frontend/src/layouts/PortalLayout.vue",
    "frontend/src/layouts/AdminLayout.vue",
    "frontend/src/router/index.js",
    "frontend/src/utils/menuRoutes.js",
]


_GATE_TIMEBANK_FILES = [
    "backend/src/main/java/com/thesis/service/TimebankStore.java",
    "backend/src/main/java/com/thesis/controller/TimebankController.java",
    "frontend/src/views/TimebankAccount.vue",
    "frontend/src/views/TimebankLedger.vue",
    "frontend/src/views/admin/TimebankAccountsAdmin.vue",
    "frontend/src/views/admin/TimebankLedgerAdmin.vue",
    "frontend/src/layouts/PortalLayout.vue",
    "frontend/src/layouts/AdminLayout.vue",
    "frontend/src/router/index.js",
    "frontend/src/utils/menuRoutes.js",
]


_GATE_SEAT_SELECT_FILES = [
    "backend/src/main/java/com/thesis/service/SeatStore.java",
    "backend/src/main/java/com/thesis/controller/SeatController.java",
    "frontend/src/views/SeatShows.vue",
    "frontend/src/views/SeatMap.vue",
    "frontend/src/layouts/PortalLayout.vue",
    "frontend/src/layouts/AdminLayout.vue",
    "frontend/src/router/index.js",
    "frontend/src/utils/menuRoutes.js",
]


_GATE_STOCK_IO_FILES = [
    "backend/src/main/java/com/thesis/service/StockIoStore.java",
    "backend/src/main/java/com/thesis/controller/StockIoController.java",
    "frontend/src/views/admin/StockMovesAdmin.vue",
    "frontend/src/views/admin/StockLedgerAdmin.vue",
    "frontend/src/layouts/AdminLayout.vue",
    "frontend/src/router/index.js",
    "frontend/src/utils/menuRoutes.js",
]


_GATE_E_SIGN_FILES = [
    "backend/src/main/java/com/thesis/service/ESignStore.java",
    "backend/src/main/java/com/thesis/controller/ESignController.java",
    "frontend/src/views/ESignMine.vue",
    "frontend/src/views/admin/ESignAdmin.vue",
    "frontend/src/layouts/PortalLayout.vue",
    "frontend/src/layouts/AdminLayout.vue",
    "frontend/src/router/index.js",
    "frontend/src/utils/menuRoutes.js",
]


def merge_seat_select_gate(gate: dict, caps: list[str] | None) -> dict:
    """叠加选座购票文件、路由与 flow_api。"""
    caps = set(caps or [])
    if "seat_select" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_SEAT_SELECT_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    for seg, feat in (
        ("seats/shows", "选座购票"),
        ("seats/map/:id", "选座购票"),
    ):
        if seg not in have:
            routes.append({"seg": seg, "from_feature": feat})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["seat_select"] = {"file": "SeatController.java", "need": ["/api/seats"]}
    out["flow_api"] = flow
    return out


def merge_stock_scrap_gate(gate: dict, caps: list[str] | None) -> dict:
    """E-08：报废/盘点挂载时断言 StockIoStore 与入出库管理页含 scrap/count。"""
    caps = set(caps or [])
    if "stock_scrap" not in caps and "stock_count" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in (
        "backend/src/main/java/com/thesis/service/StockIoStore.java",
        "backend/src/main/java/com/thesis/controller/StockIoController.java",
        "frontend/src/views/admin/StockMovesAdmin.vue",
        "frontend/src/views/admin/StockLedgerAdmin.vue",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files
    if "stock_scrap" in caps:
        flow = dict(out.get("flow_api") or {})
        stock = dict(flow.get("stock_io") or {"file": "StockIoController.java", "need": ["/api/stock-io"]})
        need = list(stock.get("need") or [])
        for path in ("/api/stock-io", "/api/stock-io/scrap-requests"):
            if path not in need:
                need.append(path)
        stock["need"] = need
        stock.setdefault("file", "StockIoController.java")
        flow["stock_io"] = stock
        out["flow_api"] = flow
    return out


def merge_stock_io_gate(gate: dict, caps: list[str] | None) -> dict:
    """叠加浅进销存文件、路由与 flow_api。"""
    caps = set(caps or [])
    if "stock_io" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_STOCK_IO_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    for seg, feat in (
        ("admin/stock/moves", "入出库与库存流水"),
        ("admin/stock/ledger", "入出库与库存流水"),
    ):
        if seg not in have:
            routes.append({"seg": seg, "from_feature": feat})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["stock_io"] = {"file": "StockIoController.java", "need": ["/api/stock-io"]}
    out["flow_api"] = flow
    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    for key in ("stock_moves", "stock_ledger"):
        if key not in super_menus:
            if "content" in super_menus:
                super_menus.insert(super_menus.index("content"), key)
            else:
                super_menus.append(key)
    inv["super_menus"] = super_menus
    out["admin_invariants"] = inv
    return out


_GATE_BALANCE_LEDGER_FILES = (
    "backend/src/main/java/com/thesis/service/BalanceLedgerStore.java",
    "backend/src/main/java/com/thesis/controller/BalanceLedgerController.java",
    "frontend/src/views/BalanceMine.vue",
    "frontend/src/views/BalanceLedgerMine.vue",
    "frontend/src/views/admin/BalanceAccountsAdmin.vue",
    "frontend/src/views/admin/BalanceLedgerAdmin.vue",
)


def merge_balance_ledger_gate(gate: dict, caps: list[str] | None) -> dict:
    caps = set(caps or [])
    if "balance_ledger" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_BALANCE_LEDGER_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    for seg, feat in (
        ("balance/mine", "额度台账与扣减"),
        ("balance/ledger", "额度台账与扣减"),
        ("admin/balance/accounts", "额度台账与扣减"),
        ("admin/balance/ledger", "额度台账与扣减"),
    ):
        if seg not in have:
            routes.append({"seg": seg, "from_feature": feat})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["balance_ledger"] = {
        "file": "BalanceLedgerController.java",
        "need": ["/api/balance"],
    }
    out["flow_api"] = flow
    return out


_GATE_OCCUPY_SPAN_FILES = (
    "backend/src/main/java/com/thesis/service/OccupySpanStore.java",
    "backend/src/main/java/com/thesis/controller/OccupySpanController.java",
    "frontend/src/views/OccupyMine.vue",
    "frontend/src/views/admin/OccupyAdmin.vue",
)


def merge_occupy_span_gate(gate: dict, caps: list[str] | None) -> dict:
    caps = set(caps or [])
    if "occupy_span" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_OCCUPY_SPAN_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    for seg, feat in (
        ("occupy/mine", "时段占用与冲突检测"),
        ("admin/occupy", "时段占用与冲突检测"),
    ):
        if seg not in have:
            routes.append({"seg": seg, "from_feature": feat})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["occupy_span"] = {
        "file": "OccupySpanController.java",
        "need": ["/api/occupy"],
    }
    out["flow_api"] = flow
    return out


_GATE_MATERIAL_CHECK_FILES = (
    "backend/src/main/java/com/thesis/service/MaterialCheckStore.java",
    "backend/src/main/java/com/thesis/controller/MaterialCheckController.java",
    "frontend/src/views/admin/MaterialChecklistAdmin.vue",
    "frontend/src/components/MaterialChecklistFields.vue",
)


def merge_material_check_gate(gate: dict, caps: list[str] | None) -> dict:
    caps = set(caps or [])
    if "material_check" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_MATERIAL_CHECK_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    if "admin/material/checklist" not in have:
        routes.append(
            {"seg": "admin/material/checklist", "from_feature": "材料清单与缺件核验"}
        )
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["material_check"] = {
        "file": "MaterialCheckController.java",
        "need": ["/api/material"],
    }
    out["flow_api"] = flow
    return out


_GATE_LOSTFOUND_FILES = (
    "backend/src/main/java/com/thesis/service/ClaimProofStore.java",
    "backend/src/main/java/com/thesis/controller/ClaimProofController.java",
    "backend/src/main/java/com/thesis/service/LostMessageStore.java",
    "backend/src/main/java/com/thesis/controller/LostMessageController.java",
    "frontend/src/views/admin/LostCluesAdmin.vue",
    "frontend/src/components/ClaimProofFields.vue",
)


def merge_lostfound_gate(gate: dict, caps: list[str] | None) -> dict:
    caps = set(caps or [])
    if "claim_proof" not in caps and "lost_clue" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_LOSTFOUND_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    if "lost_clue" in caps and "admin/lost/clues" not in have:
        routes.append({"seg": "admin/lost/clues", "from_feature": "路人线索"})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    if "claim_proof" in caps:
        flow["claim_proof"] = {
            "file": "ClaimProofController.java",
            "need": ["/api/lost/proof"],
        }
    if "lost_clue" in caps:
        flow["lost_clue"] = {
            "file": "LostMessageController.java",
            "need": ["/api/lost/message"],
        }
    out["flow_api"] = flow
    return out


def dual_surface_menu_keys(cap: str) -> tuple[frozenset[str], frozenset[str]]:
    """返回 (admin_keys, user_keys)；空集表示该侧允许走主路径控件而非独立菜单。"""
    if cap == "balance_ledger":
        return (
            frozenset({"balance_accounts", "balance_ledger_admin"}),
            frozenset({"balance_mine", "balance_ledger_mine"}),
        )
    if cap == "occupy_span":
        return (
            frozenset({"occupy_admin", "ticket_pending", "ticket_records"}),
            frozenset({"occupy_mine", "my_tickets", "week_calendar"}),
        )
    if cap == "material_check":
        return (
            frozenset({"material_checklist", "ticket_pending"}),
            frozenset({"my_tickets"}),  # 申请弹窗清单为主路径
        )
    if cap == "claim_proof":
        return (
            frozenset({"ticket_pending", "ticket_records"}),
            frozenset({"my_tickets"}),
        )
    if cap == "lost_clue":
        return (
            frozenset({"lost_clues"}),
            frozenset({"archive"}),  # 启事详情留线索为主路径
        )
    return frozenset(), frozenset()


def merge_timebank_gate(gate: dict, caps: list[str] | None) -> dict:
    """叠加时间银行文件、路由与 flow_api。"""
    caps = set(caps or [])
    if "timebank" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_TIMEBANK_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    for seg, feat in (
        ("tb/account", "时长账户与流水"),
        ("tb/ledger", "时长账户与流水"),
        ("admin/tb/accounts", "时长账户与流水"),
        ("admin/tb/ledger", "时长账户与流水"),
    ):
        if seg not in have:
            routes.append({"seg": seg, "from_feature": feat})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["timebank"] = {"file": "TimebankController.java", "need": ["/api/timebank"]}
    out["flow_api"] = flow
    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    for key in ("tb_accounts", "tb_ledger_admin"):
        if key not in super_menus:
            if "content" in super_menus:
                super_menus.insert(super_menus.index("content"), key)
            else:
                super_menus.append(key)
    inv["super_menus"] = super_menus
    out["admin_invariants"] = inv
    return out


def merge_e_sign_gate(gate: dict, caps: list[str] | None) -> dict:
    """叠加本地签章文件、路由与 flow_api。"""
    caps = set(caps or [])
    if "e_sign" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_E_SIGN_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    for seg, feat in (
        ("e-sign", "本地签章"),
        ("admin/e-sign", "本地签章"),
    ):
        if seg not in have:
            routes.append({"seg": seg, "from_feature": feat})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["e_sign"] = {"file": "ESignController.java", "need": ["/api/e-sign"]}
    out["flow_api"] = flow
    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    if "e_sign_admin" not in super_menus:
        if "content" in super_menus:
            super_menus.insert(super_menus.index("content"), "e_sign_admin")
        else:
            super_menus.append("e_sign_admin")
    inv["super_menus"] = super_menus
    out["admin_invariants"] = inv
    return out


def merge_doclib_gate(gate: dict, caps: list[str] | None) -> dict:
    """叠加文库下载文件、路由与 flow_api。"""
    caps = set(caps or [])
    if "doclib" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_DOCLIB_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    for seg, feat in (
        ("doc/browse", "资料下载与台账"),
        ("doc/mine", "资料下载与台账"),
        ("admin/doc/files", "资料下载与台账"),
        ("admin/doc/logs", "资料下载与台账"),
    ):
        if seg not in have:
            routes.append({"seg": seg, "from_feature": feat})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["doclib"] = {"file": "DoclibController.java", "need": ["/api/doclib"]}
    out["flow_api"] = flow
    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    for key in ("doc_files", "doc_logs"):
        if key not in super_menus:
            if "content" in super_menus:
                super_menus.insert(super_menus.index("content"), key)
            else:
                super_menus.append(key)
    inv["super_menus"] = super_menus
    out["admin_invariants"] = inv
    return out


_GATE_VOTE_FILES = [
    "backend/src/main/java/com/thesis/service/VoteStore.java",
    "backend/src/main/java/com/thesis/controller/VoteController.java",
    "frontend/src/views/VoteCampaigns.vue",
    "frontend/src/views/VoteCast.vue",
    "frontend/src/views/VoteMine.vue",
    "frontend/src/views/admin/VoteCandidatesAdmin.vue",
    "frontend/src/views/admin/VoteResultsAdmin.vue",
    "frontend/src/layouts/PortalLayout.vue",
    "frontend/src/layouts/AdminLayout.vue",
    "frontend/src/router/index.js",
    "frontend/src/utils/menuRoutes.js",
]


def merge_vote_gate(gate: dict, caps: list[str] | None) -> dict:
    """叠加投票评选文件、路由与 flow_api。"""
    caps = set(caps or [])
    if "vote" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_VOTE_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    for seg, feat in (
        ("vote/campaigns", "投票与计票"),
        ("vote/cast/:id", "投票与计票"),
        ("vote/mine", "投票与计票"),
        ("admin/vote/candidates", "投票与计票"),
        ("admin/vote/results", "投票与计票"),
    ):
        if seg not in have:
            routes.append({"seg": seg, "from_feature": feat})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["vote"] = {"file": "VoteController.java", "need": ["/api/vote"]}
    out["flow_api"] = flow
    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    for key in ("vote_candidates", "vote_results"):
        if key not in super_menus:
            if "content" in super_menus:
                super_menus.insert(super_menus.index("content"), key)
            else:
                super_menus.append(key)
    inv["super_menus"] = super_menus
    out["admin_invariants"] = inv
    return out


def merge_survey_gate(gate: dict, caps: list[str] | None) -> dict:
    """叠加问卷文件、路由与 flow_api。"""
    caps = set(caps or [])
    if "survey" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_SURVEY_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    for seg, feat in (
        ("survey/forms", "问卷填写与回收"),
        ("survey/fill/:id", "问卷填写与回收"),
        ("survey/mine", "问卷填写与回收"),
        ("admin/survey/forms", "问卷填写与回收"),
        ("admin/survey/stats", "问卷填写与回收"),
    ):
        if seg not in have:
            routes.append({"seg": seg, "from_feature": feat})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["survey"] = {"file": "SurveyController.java", "need": ["/api/survey"]}
    out["flow_api"] = flow
    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    for key in ("survey_forms", "survey_stats"):
        if key not in super_menus:
            if "content" in super_menus:
                super_menus.insert(super_menus.index("content"), key)
            else:
                super_menus.append(key)
    inv["super_menus"] = super_menus
    out["admin_invariants"] = inv
    return out


def merge_exam_gate(gate: dict, caps: list[str] | None) -> dict:
    """叠加在线考试文件、路由与 flow_api。"""
    caps = set(caps or [])
    if "exam" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_EXAM_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    for seg, feat in (
        ("exam/papers", "在线作答与判分"),
        ("exam/attempts", "在线作答与判分"),
        ("exam/take/:id", "在线作答与判分"),
        ("exam/practice", "在线作答与判分"),
        ("exam/rank", "在线作答与判分"),
        ("exam/wrongbook", "在线作答与判分"),
        ("admin/exam/questions", "题库与组卷"),
        ("admin/exam/papers", "题库与组卷"),
        ("admin/exam/mark", "在线作答与判分"),
    ):
        if seg not in have:
            routes.append({"seg": seg, "from_feature": feat})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["exam"] = {"file": "ExamController.java", "need": ["/api/exam"]}
    out["flow_api"] = flow
    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    for key in ("exam_questions", "exam_papers"):
        if key not in super_menus:
            if "content" in super_menus:
                super_menus.insert(super_menus.index("content"), key)
            else:
                super_menus.append(key)
    inv["super_menus"] = super_menus
    out["admin_invariants"] = inv
    return out


_GATE_DM_FILES = [
    "backend/src/main/java/com/thesis/service/DmStore.java",
    "backend/src/main/java/com/thesis/controller/DmController.java",
    "frontend/src/views/user/Dm.vue",
    "frontend/src/layouts/PortalLayout.vue",
    "frontend/src/router/index.js",
]


def merge_dm_gate(gate: dict, caps: list[str] | None) -> dict:
    """叠一对一私信文件、路由与 flow_api（仅门户，无管理端）。"""
    caps = set(caps or [])
    if "dm" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_DM_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    if "dm" not in have:
        routes.append({"seg": "dm", "from_feature": "一对一私信"})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["dm"] = {"file": "DmController.java", "need": ["/api/dm"]}
    out["flow_api"] = flow
    return out


_GATE_FAVORITES_FILES = [
    "backend/src/main/java/com/thesis/capability/FavoriteStore.java",
    "backend/src/main/java/com/thesis/controller/FavoriteController.java",
    "frontend/src/views/user/MyFavorites.vue",
    "frontend/src/views/user/ArchiveBrowse.vue",
    "frontend/src/utils/apiCalls.js",
    "frontend/src/router/index.js",
]


def merge_favorites_gate(
    gate: dict,
    caps: list[str] | None,
    *,
    feature: str = "商品收藏",
) -> dict:
    caps = set(caps or [])
    if "favorites" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_FAVORITES_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    if "favorites" not in have:
        routes.append({"seg": "favorites", "from_feature": feature})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["favorites"] = {"file": "FavoriteController.java", "need": ["/api/favorites"]}
    out["flow_api"] = flow
    return out



def merge_post_like_gate(gate: dict, caps: list[str] | None) -> dict:
    """E-03：点赞挂载时断言 FavoriteStore/Controller 点赞 API。"""
    caps = set(caps or [])
    if "post_like" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in (
        "backend/src/main/java/com/thesis/capability/FavoriteStore.java",
        "backend/src/main/java/com/thesis/controller/FavoriteController.java",
        "frontend/src/views/user/ArchiveBrowse.vue",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files
    flow = dict(out.get("flow_api") or {})
    flow["post_like"] = {"file": "FavoriteController.java", "need": ["/api/likes/"]}
    out["flow_api"] = flow
    return out


def merge_content_report_gate(gate: dict, caps: list[str] | None) -> dict:
    """E-03：举报挂载时断言管理端路由 + 举报 API。"""
    caps = set(caps or [])
    if "content_report" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in (
        "backend/src/main/java/com/thesis/capability/FavoriteStore.java",
        "backend/src/main/java/com/thesis/controller/FavoriteController.java",
        "frontend/src/views/user/ArchiveBrowse.vue",
        "frontend/src/views/admin/ContentReportsAdmin.vue",
        "frontend/src/router/index.js",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    if "content-reports" not in have:
        routes.append({"seg": "content-reports", "from_feature": "举报"})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["content_report"] = {
        "file": "FavoriteController.java",
        "need": ["/api/content-reports", "/api/admin/content-reports"],
    }
    out["flow_api"] = flow
    return out



def merge_audit_log_gate(gate: dict, caps: list[str] | None) -> dict:
    """E-04：审计日志挂载时断言 Store/Controller/管理端页面。"""
    caps = set(caps or [])
    if "audit_log" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in (
        "backend/src/main/java/com/thesis/capability/AuditLogStore.java",
        "backend/src/main/java/com/thesis/controller/AuditLogController.java",
        "frontend/src/views/admin/AuditLogsAdmin.vue",
        "frontend/src/router/index.js",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    if "audit-logs" not in have:
        routes.append({"seg": "audit-logs", "from_feature": "操作日志"})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["audit_log"] = {
        "file": "AuditLogController.java",
        "need": ["/api/admin/audit-logs"],
    }
    out["flow_api"] = flow
    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    if "audit_logs" not in super_menus:
        if "guestbook" in super_menus:
            super_menus.insert(super_menus.index("guestbook"), "audit_logs")
        else:
            super_menus.append("audit_logs")
    inv["super_menus"] = super_menus
    out["admin_invariants"] = inv
    return out



def merge_message_template_gate(gate: dict, caps: list[str] | None) -> dict:
    """E-06：消息模板挂载时断言 Store/Controller/管理页。"""
    caps = set(caps or [])
    if "message_template" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in (
        "backend/src/main/java/com/thesis/service/MessageStore.java",
        "backend/src/main/java/com/thesis/controller/MessageTemplateController.java",
        "frontend/src/views/admin/MessageTemplatesAdmin.vue",
        "frontend/src/router/index.js",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    if "message-templates" not in have:
        routes.append({"seg": "message-templates", "from_feature": "消息模板"})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["message_template"] = {
        "file": "MessageTemplateController.java",
        "need": ["/api/admin/message-templates"],
    }
    out["flow_api"] = flow
    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    if "message_templates" not in super_menus:
        if "audit_logs" in super_menus:
            super_menus.insert(super_menus.index("audit_logs"), "message_templates")
        else:
            super_menus.append("message_templates")
    inv["super_menus"] = super_menus
    out["admin_invariants"] = inv
    return out



def merge_code_qr_gate(gate: dict, caps: list[str] | None) -> dict:
    """E-07：二维码出示挂载时断言 MyTickets + CodeQr 组件。"""
    caps = set(caps or [])
    if "code_qr" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in (
        "frontend/src/components/CodeQrBlock.vue",
        "frontend/src/views/user/MyTickets.vue",
        "frontend/src/utils/codeQr.js",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files
    return out


def merge_staff_roster_gate(gate: dict, caps: list[str] | None) -> dict:
    """E-09：周排班挂载时断言管理端 + 预约/派单弱挂钩。"""
    caps = set(caps or [])
    if "staff_roster" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in (
        "backend/src/main/java/com/thesis/capability/StaffRosterStore.java",
        "backend/src/main/java/com/thesis/controller/StaffRosterController.java",
        "frontend/src/views/admin/StaffRosterAdmin.vue",
        "frontend/src/views/user/SlotBook.vue",
        "frontend/src/views/admin/TicketsAdmin.vue",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files

    routes = list(out.get("admin_routes") or [])
    have = {str(r.get("seg") or "") for r in routes if isinstance(r, dict)}
    if "staff-roster" not in have:
        routes.append({"seg": "staff-roster", "from_feature": "排班"})
    out["admin_routes"] = routes

    flow = dict(out.get("flow_api") or {})
    flow["staff_roster"] = {
        "label": "排班",
        "need": ["/api/admin/staff-roster", "/api/staff-roster/on-duty"],
    }
    out["flow_api"] = flow

    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    if "staff_roster" not in super_menus:
        if "users" in super_menus:
            super_menus.insert(super_menus.index("users"), "staff_roster")
        else:
            super_menus.append("staff_roster")
    inv["super_menus"] = super_menus
    out["admin_invariants"] = inv
    return out


def merge_room_equipment_gate(gate: dict, caps: list[str] | None) -> dict:
    """E-10：会议室设备清单挂载时断言字典管理 + 档案/预约展示面。"""
    caps = set(caps or [])
    if "room_equipment" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in (
        "backend/src/main/java/com/thesis/capability/EquipmentDictStore.java",
        "backend/src/main/java/com/thesis/capability/ArchiveStore.java",
        "backend/src/main/java/com/thesis/controller/EquipmentDictController.java",
        "frontend/src/views/admin/EquipmentDictAdmin.vue",
        "frontend/src/views/admin/ArchiveAdmin.vue",
        "frontend/src/views/user/ArchiveBrowse.vue",
        "frontend/src/views/user/SlotBook.vue",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files

    routes = list(out.get("admin_routes") or [])
    have = {str(r.get("seg") or "") for r in routes if isinstance(r, dict)}
    if "equipment-dict" not in have:
        routes.append({"seg": "equipment-dict", "from_feature": "设备字典"})
    out["admin_routes"] = routes

    flow = dict(out.get("flow_api") or {})
    flow["room_equipment"] = {
        "file": "EquipmentDictController.java",
        "label": "配套设备",
        "need": ["/api/admin/equipment-dict", "/api/equipment-dict/options"],
    }
    out["flow_api"] = flow

    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    if "equipment_dict" not in super_menus:
        if "archive" in super_menus:
            super_menus.insert(super_menus.index("archive"), "equipment_dict")
        else:
            super_menus.append("equipment_dict")
    inv["super_menus"] = super_menus
    out["admin_invariants"] = inv
    return out


def merge_book_hold_gate(gate: dict, caps: list[str] | None) -> dict:
    """E-11：图书预约挂载时断言申请/确认借阅 API + 浏览/我的单据页。"""
    caps = set(caps or [])
    if "book_hold" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in (
        "backend/src/main/java/com/thesis/capability/TicketStore.java",
        "backend/src/main/java/com/thesis/controller/TicketController.java",
        "frontend/src/views/user/ArchiveBrowse.vue",
        "frontend/src/views/user/MyTickets.vue",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files

    flow = dict(out.get("flow_api") or {})
    flow["book_hold"] = {
        "file": "TicketController.java",
        "label": "图书预约",
        "need": ["/api/tickets/apply", "/{id}/claim-hold"],
    }
    out["flow_api"] = flow
    return out


def merge_post_mute_gate(gate: dict, caps: list[str] | None) -> dict:
    """E-12：禁言挂载时断言 UserStore/UsersAdmin/发帖拦截。"""
    caps = set(caps or [])
    if "post_mute" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in (
        "backend/src/main/java/com/thesis/service/UserStore.java",
        "backend/src/main/java/com/thesis/controller/UsersAdminController.java",
        "backend/src/main/java/com/thesis/capability/TicketStore.java",
        "backend/src/main/java/com/thesis/capability/ArchiveStore.java",
        "frontend/src/views/admin/UsersAdmin.vue",
        "frontend/src/views/admin/ContentReportsAdmin.vue",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files
    flow = dict(out.get("flow_api") or {})
    flow["post_mute"] = {
        "file": "UsersAdminController.java",
        "label": "帖子禁言",
        "need": ["/api/admin/users", "post-mute"],
    }
    out["flow_api"] = flow
    return out


def merge_book_lost_gate(gate: dict, caps: list[str] | None) -> dict:
    """丢失申报/赔偿：断言单据 API 与我的借阅/记录页。"""
    caps = set(caps or [])
    if "book_lost" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in (
        "backend/src/main/java/com/thesis/capability/TicketStore.java",
        "backend/src/main/java/com/thesis/controller/TicketController.java",
        "frontend/src/views/user/MyTickets.vue",
        "frontend/src/views/admin/TicketRecordsAdmin.vue",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files
    flow = dict(out.get("flow_api") or {})
    flow["book_lost"] = {
        "file": "TicketController.java",
        "label": "丢失申报与赔偿",
        "need": ["/{id}/report-lost", "/{id}/compensate"],
    }
    out["flow_api"] = flow
    return out


def merge_parcel_shelf_gate(gate: dict, caps: list[str] | None) -> dict:
    """驿站货架：断言 Store/API/管理页。"""
    caps = set(caps or [])
    if "parcel_shelf" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in (
        "backend/src/main/java/com/thesis/capability/ParcelShelfStore.java",
        "backend/src/main/java/com/thesis/controller/ParcelShelfController.java",
        "frontend/src/views/admin/ParcelShelfAdmin.vue",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("admin_routes") or [])
    have = {str(r.get("seg") or "") for r in routes if isinstance(r, dict)}
    if "parcel-shelf" not in have:
        routes.append({"seg": "parcel-shelf", "from_feature": "货架管理"})
    out["admin_routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["parcel_shelf"] = {
        "label": "货架管理",
        "need": ["/api/admin/parcel-shelf"],
    }
    out["flow_api"] = flow
    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    if "parcel_shelf" not in super_menus:
        super_menus.append("parcel_shelf")
    inv["super_menus"] = super_menus
    out["admin_invariants"] = inv
    return out


def merge_parcel_ship_gate(gate: dict, caps: list[str] | None) -> dict:
    """寄件登记：断言 Store/API/门户与管理页。"""
    caps = set(caps or [])
    if "parcel_ship" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in (
        "backend/src/main/java/com/thesis/capability/ParcelShipStore.java",
        "backend/src/main/java/com/thesis/controller/ParcelShipController.java",
        "frontend/src/views/user/ParcelShip.vue",
        "frontend/src/views/admin/ParcelShipAdmin.vue",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("admin_routes") or [])
    have = {str(r.get("seg") or "") for r in routes if isinstance(r, dict)}
    if "parcel-ship" not in have:
        routes.append({"seg": "parcel-ship", "from_feature": "寄件登记"})
    out["admin_routes"] = routes
    user_routes = list(out.get("user_routes") or [])
    uhave = {str(r.get("seg") or "") for r in user_routes if isinstance(r, dict)}
    if "parcel-ship" not in uhave:
        user_routes.append({"seg": "parcel-ship", "from_feature": "寄件登记"})
    out["user_routes"] = user_routes
    flow = dict(out.get("flow_api") or {})
    flow["parcel_ship"] = {
        "label": "寄件登记",
        "need": ["/api/parcel-ship", "/api/admin/parcel-ship"],
    }
    out["flow_api"] = flow
    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    if "parcel_ship" not in super_menus:
        if "ticket_pending" in super_menus:
            super_menus.insert(super_menus.index("ticket_pending"), "parcel_ship")
        else:
            super_menus.append("parcel_ship")
    inv["super_menus"] = super_menus
    out["admin_invariants"] = inv
    return out


def merge_book_suggest_gate(gate: dict, caps: list[str] | None) -> dict:
    """E-13：图书荐购挂载时断言 Store/API/门户与管理页。"""
    caps = set(caps or [])
    if "book_suggest" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in (
        "backend/src/main/java/com/thesis/capability/BookSuggestStore.java",
        "backend/src/main/java/com/thesis/controller/BookSuggestController.java",
        "frontend/src/views/user/BookSuggest.vue",
        "frontend/src/views/admin/BookSuggestAdmin.vue",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files

    routes = list(out.get("admin_routes") or [])
    have = {str(r.get("seg") or "") for r in routes if isinstance(r, dict)}
    if "book-suggest" not in have:
        routes.append({"seg": "book-suggest", "from_feature": "图书荐购"})
    out["admin_routes"] = routes

    user_routes = list(out.get("user_routes") or [])
    uhave = {str(r.get("seg") or "") for r in user_routes if isinstance(r, dict)}
    if "book-suggest" not in uhave:
        user_routes.append({"seg": "book-suggest", "from_feature": "图书荐购"})
    out["user_routes"] = user_routes

    flow = dict(out.get("flow_api") or {})
    flow["book_suggest"] = {
        "label": "图书荐购",
        "need": ["/api/book-suggest", "/api/admin/book-suggest"],
    }
    out["flow_api"] = flow

    inv = dict(out.get("admin_invariants") or {})
    super_menus = list(inv.get("super_menus") or [])
    if "book_suggest" not in super_menus:
        if "ticket_pending" in super_menus:
            super_menus.insert(super_menus.index("ticket_pending"), "book_suggest")
        else:
            super_menus.append("book_suggest")
    inv["super_menus"] = super_menus
    out["admin_invariants"] = inv
    return out


_GATE_ARCHIVE_FAVORITES_FILES = [
    "backend/src/main/java/com/thesis/capability/ArchiveStore.java",
    "backend/src/main/java/com/thesis/capability/FavoriteStore.java",
    "backend/src/main/java/com/thesis/capability/RecommendStore.java",
    "backend/src/main/java/com/thesis/common/AdminAuth.java",
    "backend/src/main/java/com/thesis/controller/ArchiveController.java",
    "backend/src/main/java/com/thesis/controller/CategoryController.java",
    "backend/src/main/java/com/thesis/controller/FavoriteController.java",
    "backend/src/main/java/com/thesis/controller/RecommendController.java",
    "backend/src/main/java/com/thesis/controller/UsersAdminController.java",
    "backend/src/main/java/com/thesis/controller/GateController.java",
    "backend/src/main/java/com/thesis/controller/NoticeController.java",
    "backend/src/main/java/com/thesis/controller/MessageController.java",
    "backend/src/main/java/com/thesis/service/MessageStore.java",
    "backend/src/main/java/com/thesis/controller/AuthController.java",
    "backend/src/main/java/com/thesis/controller/ProfileController.java",
    "backend/src/main/java/com/thesis/controller/TicketDashboardController.java",
    "backend/src/main/java/com/thesis/config/DomainRuntimeBinder.java",
    "frontend/src/views/user/ArchiveBrowse.vue",
    "frontend/src/views/user/MyFavorites.vue",
    "frontend/src/components/RecommendStrip.vue",
    "frontend/src/components/MessageBell.vue",
    "frontend/src/views/admin/ArchiveAdmin.vue",
    "frontend/src/views/admin/CategoriesAdmin.vue",
    "frontend/src/views/admin/TicketDashboard.vue",
    "frontend/src/views/admin/UsersAdmin.vue",
    "frontend/src/views/Notices.vue",
    "frontend/src/views/NoticeDetail.vue",
    "frontend/src/views/admin/NoticesAdmin.vue",
    "frontend/src/views/Profile.vue",
    "frontend/src/views/Login.vue",
    "frontend/src/views/Register.vue",
    "frontend/src/layouts/PortalLayout.vue",
    "frontend/src/layouts/AdminLayout.vue",
    "frontend/src/utils/domainSchema.js",
    "frontend/src/utils/apiCalls.js",
    "frontend/src/appDelivered.js",
    "frontend/src/router/index.js",
    "sql/schema.sql",
]


def gate_archive_only(
    *,
    archive_feature: str,
    users_feature: str,
    category_feature: str = "分类管理",
    dashboard_feature: str = "管理端工作台",
    notice_feature: str = "公告管理",
) -> dict:
    """档案浏览壳（无单据、无收藏）；考试等岛能力再 merge 路由。"""
    routes = [
        {"seg": "archive", "from_feature": archive_feature},
        {"seg": "admin/dashboard", "from_feature": dashboard_feature},
        {"seg": "admin/archive", "from_feature": archive_feature},
        {"seg": "admin/categories", "from_feature": category_feature},
        {"seg": "admin/users", "from_feature": users_feature},
        {"seg": "admin/notices", "from_feature": notice_feature},
        {"seg": "notices", "from_feature": notice_feature},
        {"seg": "notices/:id", "from_feature": notice_feature},
        {"seg": "profile", "from_baseline": "profile"},
        {"seg": "register", "from_baseline": "register"},
    ]
    # 复用收藏壳文件集但去掉收藏页（门禁只认存在的基线文件）
    files = [
        f
        for f in _GATE_ARCHIVE_FAVORITES_FILES
        if "Favorite" not in f and "favorites" not in f.lower()
    ]
    return {
        "routes": routes,
        "files": files,
        # 无单据也要有主链探测点：档案列表（考试/问卷/投票/文库等岛再 merge 专有键）
        "flow_api": {
            "archive": {
                "file": "ArchiveController.java",
                "need": ["/api/archive"],
            },
        },
        "admin_invariants": {
            "require_super_auth": True,
            "master_kind": "archive",
            "master_menus": ["archive", "category"],
            "super_menus": ["users", "content", "archive", "category"],
        },
    }


def gate_archive_favorites(
    *,
    archive_feature: str,
    favorites_feature: str,
    users_feature: str,
    category_feature: str = "分类管理",
    dashboard_feature: str = "管理端工作台",
    notice_feature: str = "公告管理",
    user_publish: bool = False,
    publish_feature: str = "用户投稿",
) -> dict:
    """内容流：档案浏览 + 即时收藏（无单据审核）；可选用户投稿。"""
    routes = [
        {"seg": "archive", "from_feature": archive_feature},
        {"seg": "favorites", "from_feature": favorites_feature},
        {"seg": "admin/dashboard", "from_feature": dashboard_feature},
        {"seg": "admin/archive", "from_feature": archive_feature},
        {"seg": "admin/categories", "from_feature": category_feature},
        {"seg": "admin/users", "from_feature": users_feature},
        {"seg": "admin/notices", "from_feature": notice_feature},
        {"seg": "notices", "from_feature": notice_feature},
        {"seg": "notices/:id", "from_feature": notice_feature},
        {"seg": "profile", "from_baseline": "profile"},
        {"seg": "register", "from_baseline": "register"},
    ]
    files = list(_GATE_ARCHIVE_FAVORITES_FILES)
    flow_api: dict = {
        "favorites": {"file": "FavoriteController.java", "need": ["/api/favorites"]},
    }
    if user_publish:
        routes.insert(1, {"seg": "my-archive", "from_feature": publish_feature})
        files.append("frontend/src/views/user/MyArchive.vue")
        flow_api["publish"] = {
            "file": "ArchiveController.java",
            "need": ["/api/archive/publish"],
        }
    return {
        "routes": routes,
        "files": files,
        "flow_api": flow_api,
        "admin_invariants": {
            "require_super_auth": True,
            "master_kind": "archive",
            "master_menus": ["archive", "category"],
            "super_menus": ["users", "content", "archive", "category"],
        },
    }


def merge_user_publish_gate(
    gate: dict,
    *,
    enabled: bool,
    publish_feature: str = "用户投稿",
) -> dict:
    """扫词开 userPublish 后叠加 my-archive 与 publish API（内容壳 favorites 门禁）。"""
    if not enabled:
        return gate
    out = dict(gate or {})
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    if "my-archive" not in have:
        routes.insert(0, {"seg": "my-archive", "from_feature": publish_feature})
    out["routes"] = routes
    files = list(out.get("files") or [])
    for f in (
        "frontend/src/views/user/MyArchive.vue",
        "frontend/src/views/user/ArchiveBrowse.vue",
        "backend/src/main/java/com/thesis/controller/ArchiveController.java",
        "backend/src/main/java/com/thesis/capability/ArchiveStore.java",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files
    flow = dict(out.get("flow_api") or {})
    flow["publish"] = {
        "file": "ArchiveController.java",
        "need": ["/api/archive/publish"],
    }
    out["flow_api"] = flow
    return out


_GATE_UX_FILES = [
    "backend/src/main/java/com/thesis/capability/BrowseHistoryStore.java",
    "backend/src/main/java/com/thesis/controller/BrowseHistoryController.java",
    "frontend/src/views/user/BrowseHistory.vue",
    "frontend/src/utils/apiCalls.js",
    "frontend/src/router/index.js",
]


def merge_ux_gate(gate: dict, caps: list[str] | None) -> dict:
    caps = set(caps or [])
    if not caps.intersection({"search_assist", "browse_history", "gallery"}):
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    if "browse_history" in caps:
        for f in _GATE_UX_FILES:
            if f not in files:
                files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    if (
        "browse_history" in caps
        and "browse-history" not in have
        and "browse_history" not in have
    ):
        routes.append({"seg": "browse-history", "from_feature": "浏览历史"})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    if "browse_history" in caps:
        flow["browse_history"] = {
            "file": "BrowseHistoryController.java",
            "need": ["/api/browse-history"],
        }
    if "search_assist" in caps:
        flow["search_assist"] = {
            "file": "ArchiveController.java",
            "need": ["/api/archive/suggest"],
        }
    out["flow_api"] = flow
    return out


_GATE_ARCHIVE_LOG_FILES = [
    "backend/src/main/java/com/thesis/capability/ArchiveLogStore.java",
    "backend/src/main/java/com/thesis/controller/ArchiveLogController.java",
    "backend/src/main/java/com/thesis/controller/AdminArchiveLogController.java",
    "frontend/src/views/admin/ArchiveLogsAdmin.vue",
    "frontend/src/views/user/ArchiveBrowse.vue",
    "frontend/src/router/index.js",
]


def merge_archive_log_gate(gate: dict, caps: list[str] | None) -> dict:
    caps = set(caps or [])
    if "archive_log" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_ARCHIVE_LOG_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    if "admin/archive-logs" not in have:
        routes.append({"seg": "admin/archive-logs", "from_feature": "健康打卡/监测记录"})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    flow["archive_log"] = {
        "file": "ArchiveLogController.java",
        "need": ["/api/archive-logs", "/api/admin/archive-logs"],
    }
    out["flow_api"] = flow
    return out


_GATE_COUPON_FILES = [
    "backend/src/main/java/com/thesis/capability/CouponStore.java",
    "backend/src/main/java/com/thesis/controller/CouponController.java",
    "frontend/src/views/user/MyCoupons.vue",
    "frontend/src/views/admin/CouponsAdmin.vue",
    "frontend/src/router/index.js",
]

_GATE_ORDER_REVIEW_FILES = [
    "backend/src/main/java/com/thesis/capability/OrderReviewStore.java",
    "backend/src/main/java/com/thesis/controller/OrderReviewController.java",
    "frontend/src/views/user/MyOrderReviews.vue",
    "frontend/src/views/admin/OrderReviewsAdmin.vue",
    "frontend/src/router/index.js",
]

_GATE_SCHEDULE_FILES = [
    "backend/src/main/java/com/thesis/config/DemoScheduleJobs.java",
]


def merge_order_extras_gate(gate: dict, caps: list[str] | None, *, timeout_minutes: int = 0) -> dict:
    caps = set(caps or [])
    if (
        "order_review" not in caps
        and timeout_minutes <= 0
        and "coupon" not in caps
        and "flash_price" not in caps
    ):
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    need_files: list[str] = []
    if "coupon" in caps:
        need_files.extend(_GATE_COUPON_FILES)
        need_files.extend(_GATE_SCHEDULE_FILES)
    if "order_review" in caps:
        need_files.extend(_GATE_ORDER_REVIEW_FILES)
    if "flash_price" in caps:
        need_files.extend(
            [
                "backend/src/main/java/com/thesis/capability/ArchiveStore.java",
                "backend/src/main/java/com/thesis/capability/OrderStore.java",
                "backend/src/main/java/com/thesis/controller/ArchiveController.java",
                "frontend/src/views/admin/ArchiveAdmin.vue",
                "frontend/src/views/user/ArchiveBrowse.vue",
                "frontend/src/views/user/PortalHome.vue",
            ]
        )
    if timeout_minutes > 0:
        need_files.extend(_GATE_SCHEDULE_FILES)
    for f in need_files:
        if f not in files:
            files.append(f)
    out["files"] = files
    routes = list(out.get("routes") or [])
    have = {r.get("seg") for r in routes if isinstance(r, dict)}
    if "order_review" in caps and "order-reviews" not in have and "order_reviews" not in have:
        routes.append({"seg": "order-reviews", "from_feature": "订单评价"})
    if (
        "order_review" in caps
        and "admin/order-reviews" not in have
        and "admin/order_reviews" not in have
    ):
        routes.append({"seg": "admin/order-reviews", "from_feature": "订单评价"})
    if "coupon" in caps and "coupons" not in have:
        routes.append({"seg": "coupons", "from_feature": "优惠券"})
    if "coupon" in caps and "admin/coupons" not in have:
        routes.append({"seg": "admin/coupons", "from_feature": "优惠券"})
    out["routes"] = routes
    flow = dict(out.get("flow_api") or {})
    if "order_review" in caps:
        flow["order_review"] = {
            "file": "OrderReviewController.java",
            "need": ["/api/order-reviews"],
        }
    if "coupon" in caps:
        flow["coupon"] = {"file": "CouponController.java", "need": ["/api/coupons"]}
    if "flash_price" in caps:
        # 窗内货架走档案列表 promoActive；成交价在下单链（place）另检
        flow["flash_price"] = {
            "file": "ArchiveController.java",
            "need": ["/api/archive", "promoActive"],
        }
    out["flow_api"] = flow
    return out


def merge_product_spec_gate(gate: dict, caps: list[str] | None) -> dict:
    """商品规格说明：档案字段 + 下单快照；无独立菜单。"""
    caps = set(caps or [])
    if "product_spec" not in caps:
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in (
        "backend/src/main/java/com/thesis/capability/ArchiveStore.java",
        "backend/src/main/java/com/thesis/capability/OrderStore.java",
        "frontend/src/views/admin/ArchiveAdmin.vue",
        "frontend/src/views/user/ArchiveBrowse.vue",
    ):
        if f not in files:
            files.append(f)
    out["files"] = files
    flow = dict(out.get("flow_api") or {})
    flow["product_spec"] = {
        "file": "ArchiveController.java",
        "need": ["/api/archive"],
    }
    out["flow_api"] = flow
    return out


def merge_loyalty_gate(gate: dict, caps: list[str] | None) -> dict:
    """订单壳 gate 上叠加忠诚度文件与 flow_api。"""
    caps = set(caps or [])
    if not caps.intersection({"wallet", "points", "spend_discount", "member_tier", "coupon"}):
        return gate
    out = dict(gate or {})
    files = list(out.get("files") or [])
    for f in _GATE_LOYALTY_FILES:
        if f not in files:
            files.append(f)
    out["files"] = files
    flow = dict(out.get("flow_api") or {})
    need = ["/api/loyalty"]
    if "wallet" in caps:
        need.append("/api/loyalty/demo-recharge")
    flow["loyalty"] = {"file": "LoyaltyController.java", "need": need}
    out["flow_api"] = flow
    return out


def gate_order_shell(
    *,
    archive_feature: str,
    cart_feature: str,
    orders_feature: str,
    users_feature: str = "用户管理",
    dashboard_feature: str = "管理端工作台",
) -> dict:
    return {
        "routes": [
            {"seg": "archive", "from_feature": archive_feature},
            {"seg": "cart", "from_feature": cart_feature},
            {"seg": "orders", "from_feature": orders_feature},
            {"seg": "admin/dashboard", "from_feature": dashboard_feature},
            {"seg": "admin/archive", "from_feature": archive_feature},
            {"seg": "admin/orders", "from_feature": orders_feature},
            {"seg": "admin/users", "from_feature": users_feature},
            {"seg": "profile", "from_baseline": "profile"},
            {"seg": "register", "from_baseline": "register"},
        ],
        "files": list(_GATE_ORDER_FILES),
        "flow_api": {
            "place": {"file": "OrderController.java", "need": ["/api/orders", "placeOrder"]},
            "cart": {"file": "OrderController.java", "need": ["/api/cart"]},
        },
        "admin_invariants": {
            "require_super_auth": True,
            "master_kind": "archive",
            "master_menus": ["archive", "category"],
            "super_menus": ["users", "content", "archive", "category"],
        },
    }


def gate_slot_shell(
    *,
    archive_feature: str,
    reserve_feature: str,
    users_feature: str = "用户管理",
    dashboard_feature: str = "管理端工作台",
    with_orders: bool = False,
) -> dict:
    routes = [
        {"seg": "archive", "from_feature": archive_feature},
        {"seg": "slots", "from_feature": reserve_feature},
        {"seg": "reservations", "from_feature": reserve_feature},
        {"seg": "admin/dashboard", "from_feature": dashboard_feature},
        {"seg": "admin/archive", "from_feature": archive_feature},
        {"seg": "admin/reservations", "from_feature": reserve_feature},
        {"seg": "admin/users", "from_feature": users_feature},
        {"seg": "profile", "from_baseline": "profile"},
        {"seg": "register", "from_baseline": "register"},
    ]
    files = list(_GATE_SLOT_FILES)
    if with_orders:
        routes.insert(3, {"seg": "orders", "from_feature": reserve_feature})
        routes.insert(-2, {"seg": "admin/orders", "from_feature": reserve_feature})
        files.extend([
            "backend/src/main/java/com/thesis/capability/OrderStore.java",
            "backend/src/main/java/com/thesis/controller/OrderController.java",
            "frontend/src/views/user/MyOrders.vue",
            "frontend/src/views/admin/OrdersAdmin.vue",
        ])
    return {
        "routes": routes,
        "files": files,
        "flow_api": {
            "reserve": {"file": "SlotController.java", "need": ["/reserve", "reserve"]},
            "cancel": {"file": "SlotController.java", "need": ["/cancel", "cancel"]},
            "complete": {"file": "SlotController.java", "need": ["/complete", "complete"]},
            "rate": {"file": "SlotController.java", "need": ["/rate", "rate"]},
        },
        "admin_invariants": {
            "require_super_auth": True,
            "master_kind": "archive",
            "master_menus": ["archive", "category"],
            "super_menus": ["users", "content", "archive", "category"],
        },
    }

