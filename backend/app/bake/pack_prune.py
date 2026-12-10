"""学生包胖骨架裁剪：按本题 capabilities 删除未挂岛源码，并改写残留引用。

P0：ZIP/工作区不得再堆盲盒/考试/选座等本题未开岛的 Store/Controller/Vue。
删类后须同步改写 OrderStore / DomainRuntimeBinder / router 等硬引用，否则 mvn/vite 红。
"""

from __future__ import annotations

import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.services.project_disk import remove_tree_reliable


@dataclass(frozen=True)
class Island:
    """可选能力岛：未命中 keep 条件则从学生包剔除。"""

    id: str
    keep_caps: frozenset[str]
    # 相对 backend/.../java/<pkg>/ 或整树 glob
    java_files: tuple[str, ...] = ()
    vue_files: tuple[str, ...] = ()
    types: tuple[str, ...] = ()
    router_enrichers: tuple[str, ...] = ()
    keep_domains: frozenset[str] = field(default_factory=frozenset)


# 全壳工作台：订单/预约/工单仪表盘共用，不随 ticket_flow 岛裁掉，也不进 p3lean 毒区。
_WORKBENCH_KEEP_JAVA: frozenset[str] = frozenset(
    {
        "controller/TicketDashboardController.java",
        "controller/AdminDashboardController.java",
    }
)
_WORKBENCH_KEEP_VUE: frozenset[str] = frozenset(
    {
        "views/admin/TicketDashboard.vue",
        "views/admin/AdminDashboard.vue",
        "components/DashboardCharts.vue",
    }
)

# 壳/账号/档案/订单等常驻源码：不进岛表，prune 也不删。
# 基线新增 *Store/*Controller 必须要么写入某 Island/SchemaGate，要么显式进本集合——禁止「落盘了却无人裁」。
ALWAYS_KEEP_JAVA: frozenset[str] = frozenset(
    {
        "capability/AddressStore.java",
        "capability/ArchiveStore.java",
        "capability/AuditLogStore.java",
        "capability/FavoriteStore.java",
        "capability/LoyaltyStore.java",
        "capability/OrderReviewStore.java",
        "capability/OrderStore.java",
        "capability/RecommendStore.java",
        "service/AccountCancelStore.java",
        "service/AuthSessionStore.java",
        "service/BannerStore.java",
        "service/DmStore.java",
        "service/GuestbookStore.java",
        "service/LoginLogStore.java",
        "service/MessageStore.java",
        "service/NoticeStore.java",
        "service/SiteStatStore.java",
        "service/UserStore.java",
        "controller/ArchiveController.java",
        "controller/AuditLogController.java",
        "controller/AuthController.java",
        "controller/AuthSessionController.java",
        "controller/BannerController.java",
        "controller/CategoryController.java",
        "controller/CommonController.java",
        "controller/DmController.java",
        "controller/FavoriteController.java",
        "controller/GateController.java",
        "controller/GuestbookController.java",
        "controller/LoyaltyController.java",
        "controller/MessageController.java",
        "controller/NoticeController.java",
        "controller/OrderController.java",
        "controller/OrderReviewController.java",
        "controller/ProfileController.java",
        "controller/RecommendController.java",
        "controller/ScheduleJobsController.java",
        "controller/SiteStatController.java",
        "controller/TagController.java",
        "controller/UsersAdminController.java",
    }
)


def registered_prune_java_rels() -> set[str]:
    """岛表 + schema 闸 + 邀请码 + 工作台：已登记可裁 Java 相对路径。"""
    out: set[str] = set(ALWAYS_KEEP_JAVA)
    out.update(_WORKBENCH_KEEP_JAVA)
    for island in _ISLANDS:
        out.update(r for r in island.java_files if r.endswith(".java"))
    for gate in _SCHEMA_GATES:
        out.update(gate.java_files)
    out.update(_INVITE_JAVA_RELS)
    return out


def scan_unregistered_java_pkg(java_pkg_root: Path) -> list[str]:
    """单包根下 capability/service *Store 与 controller *Controller 未登记 → 相对路径。

    工厂自己落的可选源码必须能按选题 capabilities 裁进包；漏登 = 未挂岛也会进 ZIP。
    """
    root = Path(java_pkg_root)
    if not root.is_dir():
        return []
    registered = registered_prune_java_rels()
    hits: list[str] = []
    for sub, pattern in (
        ("capability", "*Store.java"),
        ("service", "*Store.java"),
        ("controller", "*Controller.java"),
    ):
        folder = root / sub
        if not folder.is_dir():
            continue
        for path in sorted(folder.glob(pattern)):
            rel = path.relative_to(root).as_posix()
            if rel not in registered:
                hits.append(rel)
    return hits


def scan_unregistered_baseline_java(java_pkg_root: Path) -> list[str]:
    """兼容旧名：等同 ``scan_unregistered_java_pkg``。"""
    return scan_unregistered_java_pkg(java_pkg_root)


# 出包三链路骨架：jdbc 基线 + mybatis/jpa 叠层（Store 必须同登记口径，禁止只登一条链）
_PRUNE_REGISTRY_SKELETON_RELS: tuple[str, ...] = (
    "baseline/backend/src/main/java/com/thesis",
    "overlays/persistence-mybatis/backend/src/main/java/com/thesis",
    "overlays/persistence-jpa/backend/src/main/java/com/thesis",
)


def scan_unregistered_skeleton_java(skeletons_dir: Path) -> list[str]:
    """三链路 Store/Controller 未进岛表/ALWAYS_KEEP → ``链名:相对路径``。

    选题包只保留本题挂上的岛；三套骨架漏登任一链 = 该 persistence 出包仍可能胖。
    """
    sk = Path(skeletons_dir)
    out: list[str] = []
    labels = ("jdbc", "mybatis", "jpa")
    for label, rel in zip(labels, _PRUNE_REGISTRY_SKELETON_RELS, strict=True):
        root = sk / rel
        for hit in scan_unregistered_java_pkg(root):
            out.append(f"{label}:{hit}")
    return out


def scan_baseline_factory_notes(fe_src: Path) -> list[str]:
    """基线 frontend/src 注释仍含工厂注记 → 相对路径（骨架禁脏，不靠出包才抹）。"""
    root = Path(fe_src)
    if not root.is_dir():
        return []
    hits: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in {".vue", ".js", ".css", ".ts"}:
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if scrub_factory_notes_from_source(raw) != raw:
            try:
                hits.append(path.relative_to(root).as_posix())
            except ValueError:
                hits.append(path.name)
    return sorted(set(hits))


def scan_skeleton_factory_notes(root: Path, suffixes: set[str]) -> list[str]:
    """任意骨架树注释仍含工厂注记 → 相对路径。"""
    root = Path(root)
    if not root.is_dir():
        return []
    hits: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in suffixes:
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if scrub_factory_notes_from_source(raw) != raw:
            try:
                hits.append(path.relative_to(root).as_posix())
            except ValueError:
                hits.append(path.name)
    return sorted(set(hits))


def _is_workbench_keep(rel: str, *, kind: str) -> bool:
    rel_n = rel.replace("\\", "/").lstrip("./")
    if kind == "java":
        return (
            rel_n in _WORKBENCH_KEEP_JAVA
            or rel_n.endswith("/TicketDashboardController.java")
            or rel_n.endswith("/AdminDashboardController.java")
        )
    if rel_n in _WORKBENCH_KEEP_VUE:
        return True
    return (
        rel_n.endswith("/TicketDashboard.vue")
        or rel_n.endswith("/AdminDashboard.vue")
        or rel_n.endswith("/DashboardCharts.vue")
    )


# 未挂对应 cap 即裁。ticket_flow 整族可裁：Archive/Recommend/Binder 走类型剥离。
_ISLANDS: tuple[Island, ...] = (
    Island(
        "blind_box",
        frozenset({"blind_box"}),
        java_files=("capability/BlindBoxStore.java", "controller/BlindBoxController.java"),
        vue_files=(
            "views/admin/BlindPoolsAdmin.vue",
            "views/user/BlindBoxDraw.vue",
            "views/user/MyBlindDraws.vue",
        ),
        types=("BlindBoxStore",),
        router_enrichers=("withBlindBoxRoutes",),
    ),
    Island(
        "consign",
        frozenset({"consign"}),
        java_files=("capability/ConsignStore.java", "controller/ConsignController.java"),
        vue_files=("views/admin/ConsignsAdmin.vue", "views/user/MyConsigns.vue"),
        types=("ConsignStore",),
        router_enrichers=("withConsignRoutes",),
    ),
    Island(
        "buyback",
        frozenset({"buyback"}),
        java_files=("capability/BuybackStore.java", "controller/BuybackController.java"),
        vue_files=(
            "views/admin/BuybacksAdmin.vue",
            "views/admin/BuybackSlotsAdmin.vue",
            "views/user/BuybackApply.vue",
            "views/user/MyBuybacks.vue",
        ),
        types=("BuybackStore",),
        router_enrichers=("withBuybackRoutes",),
    ),
    Island(
        "group_buy",
        frozenset({"group_buy"}),
        java_files=("capability/GroupBuyStore.java", "controller/GroupBuyController.java"),
        vue_files=(
            "views/admin/GroupCampaignsAdmin.vue",
            "views/user/GroupBuy.vue",
        ),
        types=("GroupBuyStore",),
        router_enrichers=("withGroupBuyRoutes",),
    ),
    Island(
        "digital_goods",
        frozenset({"digital_goods"}),
        java_files=(
            "capability/DigitalGoodsStore.java",
            "controller/DigitalGoodsController.java",
        ),
        vue_files=(
            "views/admin/DigitalCodesAdmin.vue",
            "views/user/MyDigital.vue",
        ),
        types=("DigitalGoodsStore",),
        router_enrichers=("withDigitalRoutes",),
    ),
    Island(
        "weigh_sale",
        frozenset({"weigh_sale"}),
        java_files=("capability/WeighSaleStore.java", "controller/WeighSaleController.java"),
        vue_files=("views/admin/WeighSaleAdmin.vue",),
        types=("WeighSaleStore",),
        router_enrichers=("withWeighRoutes",),
    ),
    Island(
        "purchase_gate",
        frozenset({"purchase_gate"}),
        java_files=(
            "capability/PurchaseGateStore.java",
            "controller/PurchaseGateController.java",
        ),
        vue_files=("views/admin/PurchaseGateAdmin.vue",),
        types=("PurchaseGateStore",),
        router_enrichers=("withPurchaseGateRoutes",),
    ),
    Island(
        "delivery_window",
        frozenset({"delivery_window"}),
        java_files=(
            "capability/DeliveryWindowStore.java",
            "controller/DeliveryWindowController.java",
        ),
        vue_files=("views/admin/DeliverySlotsAdmin.vue",),
        types=("DeliveryWindowStore",),
        router_enrichers=("withDeliveryWindowRoutes",),
    ),
    Island(
        "line_custom",
        frozenset({"line_custom", "line_spec"}),
        java_files=(
            "capability/LineCustomStore.java",
            "controller/LineCustomController.java",
        ),
        vue_files=("views/admin/LineSpecsAdmin.vue",),
        types=("LineCustomStore",),
        router_enrichers=("withLineSpecRoutes",),
    ),
    Island(
        "rental_bond",
        frozenset({"rental_bond"}),
        java_files=("capability/RentalBondStore.java", "controller/RentalBondController.java"),
        vue_files=("views/admin/RentalInspectAdmin.vue",),
        types=("RentalBondStore",),
        router_enrichers=("withRentalBondRoutes",),
    ),
    Island(
        "lesson_pack",
        frozenset({"lesson_pack"}),
        java_files=("capability/LessonStore.java", "controller/LessonController.java"),
        vue_files=(
            "views/admin/LessonPacksAdmin.vue",
            "views/admin/LessonUsesAdmin.vue",
            "views/user/MyLessons.vue",
        ),
        types=("LessonStore",),
        router_enrichers=("withLessonRoutes",),
    ),
    Island(
        "boarding",
        frozenset({"boarding"}),
        java_files=("capability/BoardingStore.java", "controller/BoardingController.java"),
        vue_files=(
            "views/admin/StayLogsAdmin.vue",
            "views/user/MyStay.vue",
        ),
        types=("BoardingStore",),
        router_enrichers=("withBoardingRoutes",),
    ),
    Island(
        "shoot",
        frozenset({"shoot"}),
        java_files=("capability/ShootStore.java", "controller/ShootController.java"),
        vue_files=(
            "views/admin/ShootBundlesAdmin.vue",
            "views/admin/ShootFilesAdmin.vue",
            "views/user/MyShots.vue",
        ),
        types=("ShootStore",),
        router_enrichers=("withShootRoutes",),
    ),
    Island(
        "hotel_pms",
        frozenset({"front_desk", "room_board"}),
        java_files=(
            "capability/FrontDeskStore.java",
            "capability/RoomBoardStore.java",
            "controller/HotelPmsController.java",
        ),
        vue_files=(
            "views/admin/FrontCheckinAdmin.vue",
            "views/admin/FrontCheckoutAdmin.vue",
            "views/admin/RoomBoardAdmin.vue",
        ),
        types=("FrontDeskStore", "RoomBoardStore"),
        router_enrichers=("withHotelPmsRoutes",),
        keep_domains=frozenset({"DOM-HOTEL"}),
    ),
    Island(
        "venue_clean",
        frozenset({"venue_clean"}),
        java_files=("capability/VenueCleanStore.java", "controller/VenueCleanController.java"),
        vue_files=(
            "views/admin/CleanTasksAdmin.vue",
            "views/staff/StaffClean.vue",
        ),
        types=("VenueCleanStore",),
        router_enrichers=(),
    ),
    Island(
        "book_suggest",
        frozenset({"book_suggest"}),
        java_files=(
            "capability/BookSuggestStore.java",
            "controller/BookSuggestController.java",
        ),
        vue_files=(
            "views/admin/BookSuggestAdmin.vue",
            "views/user/BookSuggest.vue",
        ),
        types=("BookSuggestStore",),
        router_enrichers=("withBookSuggestRoutes",),
    ),
    Island(
        "parcel_shelf",
        frozenset({"parcel_shelf"}),
        java_files=(
            "capability/ParcelShelfStore.java",
            "controller/ParcelShelfController.java",
        ),
        vue_files=("views/admin/ParcelShelfAdmin.vue",),
        types=("ParcelShelfStore",),
        router_enrichers=("withParcelExtraRoutes",),
    ),
    Island(
        "parcel_ship",
        frozenset({"parcel_ship"}),
        java_files=(
            "capability/ParcelShipStore.java",
            "controller/ParcelShipController.java",
        ),
        vue_files=(
            "views/admin/ParcelShipAdmin.vue",
            "views/user/ParcelShip.vue",
        ),
        types=("ParcelShipStore",),
        router_enrichers=("withParcelExtraRoutes",),
    ),
    Island(
        "equipment_dict",
        frozenset({"room_equipment", "equipment_dict"}),
        java_files=(
            "capability/EquipmentDictStore.java",
            "controller/EquipmentDictController.java",
        ),
        vue_files=("views/admin/EquipmentDictAdmin.vue",),
        types=("EquipmentDictStore",),
        router_enrichers=("withRoomEquipmentRoutes",),
    ),
    Island(
        "exam",
        frozenset({"exam"}),
        java_files=("service/ExamStore.java", "controller/ExamController.java"),
        vue_files=(
            "views/ExamPapers.vue",
            "views/ExamAttempts.vue",
            "views/ExamTake.vue",
            "views/ExamPractice.vue",
            "views/ExamRank.vue",
            "views/ExamWrongbook.vue",
            "views/ExamCertificate.vue",
            "views/admin/ExamPapersAdmin.vue",
            "views/admin/ExamQuestionsAdmin.vue",
            "views/admin/ExamMarkAdmin.vue",
            "views/CertVerify.vue",
        ),
        types=("ExamStore",),
        router_enrichers=("withExamRoutes",),
    ),
    Island(
        "survey",
        frozenset({"survey"}),
        java_files=("service/SurveyStore.java", "controller/SurveyController.java"),
        vue_files=(
            "views/SurveyForms.vue",
            "views/SurveyFill.vue",
            "views/SurveyThanks.vue",
            "views/SurveyMine.vue",
            "views/admin/SurveyFormsAdmin.vue",
            "views/admin/SurveyStatsAdmin.vue",
        ),
        types=("SurveyStore",),
        router_enrichers=("withSurveyRoutes",),
    ),
    Island(
        "vote",
        frozenset({"vote"}),
        java_files=("service/VoteStore.java", "controller/VoteController.java"),
        vue_files=(
            "views/VoteBallot.vue",
            "views/VoteMine.vue",
            "views/VoteResults.vue",
            "views/VoteCast.vue",
            "views/VoteCampaigns.vue",
            "views/VotePoster.vue",
            "views/admin/VoteCandidatesAdmin.vue",
            "views/admin/VoteResultsAdmin.vue",
        ),
        types=("VoteStore",),
        router_enrichers=("withVoteRoutes",),
    ),
    Island(
        "seat_select",
        frozenset({"seat_select"}),
        java_files=("service/SeatStore.java", "controller/SeatController.java"),
        vue_files=(
            "views/user/SeatSelect.vue",
            "views/admin/SeatShowsAdmin.vue",
            "views/SeatMap.vue",
            "views/SeatShows.vue",
        ),
        types=("SeatStore",),
        router_enrichers=("withSeatSelectRoutes",),
    ),
    Island(
        "doclib",
        frozenset({"doclib"}),
        java_files=("service/DoclibStore.java", "controller/DoclibController.java"),
        vue_files=(
            "views/admin/DocFilesAdmin.vue",
            "views/admin/DocLogsAdmin.vue",
            "views/user/DocBrowse.vue",
            "views/DocBrowse.vue",
            "views/DocMine.vue",
        ),
        types=("DoclibStore",),
        router_enrichers=("withDoclibRoutes",),
    ),
    Island(
        "timebank",
        frozenset({"timebank"}),
        java_files=(
            "service/TimebankStore.java",
            "controller/TimebankController.java",
        ),
        vue_files=(
            "views/TimebankLedger.vue",
            "views/TimebankAccount.vue",
            "views/TimebankCatalog.vue",
            "views/TimebankAppeal.vue",
            "views/TimebankRank.vue",
            "views/admin/TimebankAccountsAdmin.vue",
            "views/admin/TimebankLedgerAdmin.vue",
            "views/admin/TimebankCatalogAdmin.vue",
            "views/admin/TimebankAppealsAdmin.vue",
        ),
        types=("TimebankStore",),
        router_enrichers=("withTimebankRoutes",),
    ),
    Island(
        "e_sign",
        frozenset({"e_sign"}),
        java_files=("service/ESignStore.java", "controller/ESignController.java"),
        vue_files=("views/ESignMine.vue", "views/admin/ESignAdmin.vue"),
        types=("ESignStore",),
        router_enrichers=("withESignRoutes",),
    ),
    Island(
        "stock_io",
        frozenset({"stock_io"}),
        java_files=("service/StockIoStore.java", "controller/StockIoController.java"),
        vue_files=(
            "views/admin/StockLedgerAdmin.vue",
            "views/admin/StockMovesAdmin.vue",
        ),
        types=("StockIoStore",),
        router_enrichers=("withStockIoRoutes",),
    ),
    Island(
        "lost_clue",
        frozenset({"lost_clue"}),
        java_files=(
            "service/LostMessageStore.java",
            "controller/LostMessageController.java",
        ),
        vue_files=("views/admin/LostCluesAdmin.vue",),
        types=("LostMessageStore",),
        router_enrichers=("withBorrowThickenRoutes",),
    ),
    Island(
        "grade_scores",
        frozenset({"grade_scores"}),
        java_files=(
            "service/GradeScoreStore.java",
            "controller/GradeScoreController.java",
        ),
        vue_files=(
            "views/admin/GradeScoresAdmin.vue",
            "views/GradeScoresMine.vue",
        ),
        types=("GradeScoreStore",),
        router_enrichers=("withGradeScoreRoutes",),
    ),
    Island(
        "fund_publicity",
        frozenset({"fund_publicity"}),
        java_files=(
            "service/FundPublicityStore.java",
            "controller/FundPublicityController.java",
            "controller/FundDisburseController.java",
        ),
        vue_files=(
            "views/admin/FundPublicityAdmin.vue",
            "views/admin/FundDisburseAdmin.vue",
            "views/user/FundPublicity.vue",
        ),
        types=("FundPublicityStore",),
        router_enrichers=("withFundIslandRoutes",),
    ),
    Island(
        "occupy_span",
        frozenset({"occupy_span"}),
        java_files=(
            "service/OccupySpanStore.java",
            "controller/OccupySpanController.java",
        ),
        vue_files=(
            "views/admin/OccupyAdmin.vue",
            "views/OccupyMine.vue",
        ),
        types=("OccupySpanStore",),
        router_enrichers=("withBorrowThickenRoutes",),
    ),
    Island(
        "material_check",
        frozenset({"material_check"}),
        java_files=(
            "service/MaterialCheckStore.java",
            "controller/MaterialCheckController.java",
        ),
        vue_files=(
            "views/admin/MaterialChecklistAdmin.vue",
            "components/MaterialChecklistFields.vue",
        ),
        types=("MaterialCheckStore",),
        router_enrichers=("withBorrowThickenRoutes",),
    ),
    Island(
        "balance_ledger",
        frozenset({"balance_ledger"}),
        java_files=(
            "service/BalanceLedgerStore.java",
            "controller/BalanceLedgerController.java",
        ),
        vue_files=(
            "views/admin/BalanceAccountsAdmin.vue",
            "views/admin/BalanceLedgerAdmin.vue",
            "views/BalanceLedgerMine.vue",
            "views/BalanceMine.vue",
        ),
        types=("BalanceLedgerStore",),
        router_enrichers=("withBorrowThickenRoutes",),
    ),
    Island(
        "claim_proof",
        frozenset({"claim_proof"}),
        java_files=(
            "service/ClaimProofStore.java",
            "controller/ClaimProofController.java",
        ),
        vue_files=("components/ClaimProofFields.vue",),
        types=("ClaimProofStore",),
        router_enrichers=(),
    ),
    Island(
        "borrow_credit",
        frozenset({"borrow_credit"}),
        java_files=("capability/BorrowCreditStore.java",),
        vue_files=(),
        types=("BorrowCreditStore",),
        router_enrichers=(),
    ),
    Island(
        "browse_history",
        frozenset({"browse_history"}),
        java_files=(
            "capability/BrowseHistoryStore.java",
            "controller/BrowseHistoryController.java",
        ),
        vue_files=("views/user/BrowseHistory.vue",),
        types=("BrowseHistoryStore",),
        router_enrichers=("withBrowseHistoryRoutes",),
    ),
    Island(
        "archive_log",
        frozenset({"archive_log"}),
        java_files=(
            "capability/ArchiveLogStore.java",
            "controller/ArchiveLogController.java",
            "controller/AdminArchiveLogController.java",
        ),
        vue_files=("views/admin/ArchiveLogsAdmin.vue",),
        types=("ArchiveLogStore",),
        router_enrichers=("withArchiveLogRoutes",),
    ),
    Island(
        "staff_roster",
        frozenset({"staff_roster"}),
        java_files=(
            "capability/StaffRosterStore.java",
            "controller/StaffRosterController.java",
        ),
        vue_files=("views/admin/StaffRosterAdmin.vue",),
        types=("StaffRosterStore",),
        router_enrichers=("withStaffRosterRoutes",),
    ),
    Island(
        "content_report",
        frozenset({"content_report"}),
        java_files=(),
        vue_files=("views/admin/ContentReportsAdmin.vue",),
        types=(),
        router_enrichers=("withContentReportRoutes",),
    ),
    Island(
        "item_comment",
        frozenset({"item_comment"}),
        java_files=(
            "service/ItemCommentStore.java",
            "controller/ItemCommentController.java",
        ),
        vue_files=("views/admin/ItemCommentAdmin.vue",),
        types=("ItemCommentStore",),
        router_enrichers=("withItemCommentRoutes",),
    ),
    Island(
        "slot_reserve",
        frozenset({"slot_reserve"}),
        java_files=(
            "capability/SlotStore.java",
            "controller/SlotController.java",
            "service/ReserveBlacklistStore.java",
            "controller/ReserveBlacklistController.java",
        ),
        vue_files=(
            "views/user/SlotBook.vue",
            "views/user/MyReservations.vue",
            "views/user/ReserveBlacklistAppeal.vue",
            "views/admin/ReservationsAdmin.vue",
            "views/admin/ReserveBlacklistAdmin.vue",
            "views/staff/StaffSlots.vue",
        ),
        types=("SlotStore", "ReserveBlacklistStore"),
        router_enrichers=(),
        keep_domains=frozenset(
            {
                "DOM-HOSPITAL",
                "DOM-PARKING",
                "DOM-MEETING",
                "DOM-SALON",
                "DOM-HOTEL",
                "DOM-CARRENT",
            }
        ),
    ),
    Island(
        "coupon",
        frozenset({"coupon"}),
        java_files=(
            "capability/CouponStore.java",
            "controller/CouponController.java",
        ),
        vue_files=(
            "views/user/MyCoupons.vue",
            "views/admin/CouponsAdmin.vue",
        ),
        types=("CouponStore",),
        router_enrichers=("withCouponRoutes",),
    ),
    Island(
        "listing_deal",
        frozenset({"listing_deal"}),
        java_files=(
            "service/ListingDealStore.java",
            "controller/ListingDealController.java",
        ),
        vue_files=("views/admin/ListingDealAdmin.vue",),
        types=("ListingDealStore",),
        router_enrichers=("withListingDealRoutes",),
    ),
    Island(
        "apply_blacklist",
        frozenset({"apply_blacklist"}),
        java_files=(
            "service/ApplyBlacklistStore.java",
            "controller/ApplyBlacklistController.java",
        ),
        vue_files=("views/admin/ApplyBlacklistAdmin.vue",),
        types=("ApplyBlacklistStore",),
        router_enrichers=(),
    ),
    Island(
        "fund_disburse",
        frozenset({"fund_publicity", "fund_disburse"}),
        java_files=(
            "service/FundDisburseStore.java",
            "controller/FundDisburseController.java",
        ),
        vue_files=("views/admin/FundDisburseAdmin.vue",),
        types=("FundDisburseStore",),
        router_enrichers=("withFundIslandRoutes",),
    ),
    Island(
        "ai_assistant",
        frozenset({"ai_assistant"}),
        java_files=(
            "service/AiAssistantStore.java",
            "service/DeepSeekClient.java",
            "service/AiBizContext.java",
            "controller/AiAssistantController.java",
        ),
        vue_files=(
            "views/AiAssistant.vue",
            "views/admin/AiKnowledgeAdmin.vue",
            "components/AiAssistantFloat.vue",
        ),
        types=("AiAssistantStore", "DeepSeekClient", "AiBizContext"),
        router_enrichers=("withAiAssistantRoutes",),
    ),
    Island(
        "message_template",
        frozenset({"message_template"}),
        java_files=("controller/MessageTemplateController.java",),
        vue_files=("views/admin/MessageTemplatesAdmin.vue",),
        types=(),
        router_enrichers=("withMessageTemplateRoutes",),
    ),
    Island(
        "stock_notify",
        frozenset({"stock_warn_notify", "stock_io"}),
        java_files=(
            "capability/StockNotifyStore.java",
            "controller/StockNotifyController.java",
        ),
        vue_files=(),
        types=("StockNotifyStore",),
        router_enrichers=(),
    ),
    Island(
        "ticket_flow",
        frozenset({"ticket_flow"}),
        java_files=(
            "capability/TicketApplyOps.java",
            "capability/TicketApproveOps.java",
            "capability/TicketAsserts.java",
            "capability/TicketCfgOps.java",
            "capability/TicketCompleteOps.java",
            "capability/TicketCopy.java",
            "capability/TicketDashOps.java",
            "capability/TicketDeriveOps.java",
            "capability/TicketGuardOps.java",
            "capability/TicketLineOps.java",
            "capability/TicketLookupStore.java",
            "capability/TicketNotifyOps.java",
            "capability/TicketPatchOps.java",
            "capability/TicketProgressOps.java",
            "capability/TicketQueryOps.java",
            "capability/TicketQueueOps.java",
            "capability/TicketReviseOps.java",
            "capability/TicketRowMaps.java",
            "capability/TicketSql.java",
            "capability/TicketStatusOps.java",
            "capability/TicketStore.java",
            "config/TicketPolicy.java",
            "controller/TicketController.java",
            # 下列仅登记在岛内便于对照；实际裁剪/lean 由 _WORKBENCH_KEEP_* 豁免
            "controller/TicketDashboardController.java",
            "controller/LookupController.java",
            "controller/LookupAdminController.java",
        ),
        vue_files=(
            "views/user/MyTickets.vue",
            "views/user/PeerTickets.vue",
            "views/user/MutualResults.vue",
            "views/user/WeekCalendar.vue",
            "views/user/MyLoss.vue",
            "views/user/MyPermits.vue",
            "views/admin/TicketsAdmin.vue",
            "views/admin/TicketRecordsAdmin.vue",
            "views/admin/TicketDashboard.vue",
            "views/admin/LookupSitesAdmin.vue",
            "views/admin/LookupTypesAdmin.vue",
            "views/admin/OverdueAdmin.vue",
            "views/admin/LossAdmin.vue",
            "views/admin/PermitsAdmin.vue",
            "views/admin/CareOptionsAdmin.vue",
            "views/admin/PriceSpansAdmin.vue",
            "views/staff/StaffTickets.vue",
            "components/TicketProgressDialog.vue",
            "components/TicketRateDialog.vue",
            "utils/ticketApplyShared.js",
            "utils/ticketFormPrint.js",
            "utils/useTicketApplyForm.js",
            "utils/useTicketSchemaFlags.js",
        ),
        types=("TicketStore", "TicketLookupStore", "TicketPolicy"),
        router_enrichers=(),
    ),
)


def _caps(spec: dict[str, Any]) -> set[str]:
    raw = spec.get("capabilities")
    if not isinstance(raw, list):
        sch = spec.get("schema") if isinstance(spec.get("schema"), dict) else {}
        raw = sch.get("capabilities") if isinstance(sch.get("capabilities"), list) else []
    out = {str(x).strip() for x in raw if str(x).strip()}
    # addons
    if spec.get("ai_assistant") or (isinstance(spec.get("addons"), dict) and spec["addons"].get("ai_assistant")):
        out.add("ai_assistant")
    return out


def _domain(spec: dict[str, Any]) -> str:
    return str(spec.get("domain") or "").strip()


def _should_keep(island: Island, caps: set[str], domain: str) -> bool:
    if island.keep_caps & caps:
        return True
    if island.keep_domains and domain in island.keep_domains:
        return True
    # hotel_pms: also keep if DOM-HOTEL even without those caps
    return False


def _java_root(dest: Path) -> Path | None:
    base = dest / "backend" / "src" / "main" / "java"
    if not base.is_dir():
        return None
    # com/<vendor>/<app>/...
    hits = list(base.glob("com/*/*"))
    for h in hits:
        if h.is_dir() and (h / "config").is_dir():
            return h
    # fallback：带 capability / service / controller 的包根（裁剪夹具可能无 config）
    for h in hits:
        if h.is_dir() and (
            (h / "capability").is_dir()
            or (h / "service").is_dir()
            or (h / "controller").is_dir()
        ):
            return h
    for p in base.rglob("capability"):
        if p.is_dir():
            return p.parent
    for p in base.rglob("service"):
        if p.is_dir():
            return p.parent
    return None


def _fe_src(dest: Path) -> Path | None:
    p = dest / "frontend" / "src"
    return p if p.is_dir() else None


def _delete_rel(root: Path, rel: str, deleted: list[str]) -> None:
    path = root / rel.replace("\\", "/")
    if path.is_file() or path.is_dir():
        # 与整树删除同口径：Windows 短锁重试（project_disk.remove_tree_reliable）
        remove_tree_reliable(path)
        deleted.append(rel)


def _skip_balanced(text: str, open_idx: int, open_ch: str = "(", close_ch: str = ")") -> int:
    """open_idx 指向开括号，返回匹配闭括号之后的下标；失败返回 -1。"""
    if open_idx < 0 or open_idx >= len(text) or text[open_idx] != open_ch:
        return -1
    depth = 0
    j = open_idx
    while j < len(text):
        ch = text[j]
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    return -1


def _replace_type_calls(text: str, type_name: str, method: str, replacement: str) -> str:
    """替换 Type.method(...)（支持嵌套括号）为 replacement。"""
    t = re.escape(type_name)
    fqn = rf"(?:[\w.]+\.)?{t}"
    pat = re.compile(rf"{fqn}\.{re.escape(method)}\s*\(")
    while True:
        m = pat.search(text)
        if not m:
            break
        end = _skip_balanced(text, m.end() - 1)
        if end < 0:
            break
        text = text[: m.start()] + replacement + text[end:]
    return text


def _collapse_and_false_guards(text: str) -> str:
    """``if (wantX(q) && false)`` / ``if (false && …)`` → ``if (false)``，交给删块。"""
    for _ in range(12):
        nxt = re.sub(
            r"\bif\s*\(\s*((?:[^()]|\([^()]*\))+?)\s*&&\s*false\s*\)",
            "if (false)",
            text,
        )
        nxt = re.sub(
            r"\bif\s*\(\s*false\s*&&\s*((?:[^()]|\([^()]*\))+?)\s*\)",
            "if (false)",
            nxt,
        )
        if nxt == text:
            break
        text = nxt
    return text


def _remove_unreferenced_private_static_methods(text: str) -> str:
    """删掉正文里已无引用的 private static 方法（AiBizContext 死岛 want*/append*）。"""
    # method sig … name( … ) {
    sig = re.compile(
        r"(?m)^([ \t]*)private static [^\n]*?\b([A-Za-z_]\w*)\s*\([^;]*?\)\s*\{"
    )
    changed = True
    while changed:
        changed = False
        for m in list(sig.finditer(text)):
            name = m.group(2)
            # 定义处 + 可能的调用；仅定义则删
            if len(re.findall(rf"\b{re.escape(name)}\b", text)) > 1:
                continue
            end = _skip_balanced(text, m.end() - 1, "{", "}")
            if end < 0:
                continue
            # 吃掉方法前空行
            start = m.start()
            while start > 0 and text[start - 1] in " \t":
                start -= 1
            if start > 0 and text[start - 1] == "\n":
                start -= 1
            text = text[:start] + text[end:]
            changed = True
            break
    return text


def _remove_balanced_if_false(text: str) -> str:
    """删掉 if (false …) 整块；else { body } 保留 body；else if 降级为 if。

    未挂岛时 Store.enabled() → false，常见形态是
    ``if (false) { 岛路径 } else { 主路径 }``——必须留下 else 体，
    否则会留下未赋值局部变量（如 ``Map slot;``）和后续「不是语句」。
    """
    # if (false) / if (false && …) / if(false||…)
    pattern = re.compile(r"\bif\s*\(\s*false\b")
    while True:
        m = pattern.search(text)
        if not m:
            break
        paren = text.find("(", m.start())
        after_cond = _skip_balanced(text, paren, "(", ")")
        if after_cond < 0:
            break
        rest = text[after_cond:]
        brace = re.match(r"\s*\{", rest)
        if not brace:
            # if (false) stmt;
            semi = rest.find(";")
            if semi < 0:
                break
            text = text[: m.start()] + text[after_cond + semi + 1 :]
            continue
        end_if = _skip_balanced(text, after_cond + brace.end() - 1, "{", "}")
        if end_if < 0:
            break
        j = end_if
        rest2 = text[j:]
        else_if = re.match(r"\s*else\s+(if\b)", rest2)
        if else_if:
            j += else_if.start(1)
            text = text[: m.start()] + text[j:]
            continue
        else_m = re.match(r"\s*else\s*\{", rest2)
        if else_m:
            end_else = _skip_balanced(rest2, else_m.end() - 1, "{", "}")
            if end_else < 0:
                break
            body = rest2[else_m.end() : end_else - 1]
            text = text[: m.start()] + body + text[j + end_else :]
            continue
        text = text[: m.start()] + text[j:]
    return text


def _skip_stmt_end(text: str, start: int) -> int:
    """从语句起点扫到分号后（支持嵌套 () / {}），失败返回 -1。"""
    i = start
    n = len(text)
    while i < n and text[i] in " \t\n\r":
        i += 1
    if i >= n:
        return -1
    depth_paren = depth_brace = 0
    while i < n:
        ch = text[i]
        if ch == "(":
            depth_paren += 1
        elif ch == ")":
            depth_paren -= 1
        elif ch == "{":
            depth_brace += 1
        elif ch == "}":
            depth_brace -= 1
        elif ch == ";" and depth_paren == 0 and depth_brace == 0:
            return i + 1
        i += 1
    return -1


def _remove_if_null_stmts(text: str) -> str:
    """处理 ``if (cond) null;``（void 调用抹成 null）。

    - 无 else：整句删（避免 javac「不是语句」）
    - ``else if``：升格为 if
    - ``else { body }`` / ``else stmt;``：变成 ``if (!(cond)) …``（寄养裁掉后
      ``if (rangeHeld) release; else 回滚名额`` 必须留下回滚，不能剩悬空 else）
    """
    pattern = re.compile(r"\bif\s*\(")
    pos = 0
    while True:
        m = pattern.search(text, pos)
        if not m:
            break
        open_paren = m.end() - 1
        after_cond = _skip_balanced(text, open_paren, "(", ")")
        if after_cond < 0:
            pos = m.end()
            continue
        null_m = re.match(r"\s*null\s*;", text[after_cond:])
        if not null_m:
            pos = after_cond
            continue
        cond = text[open_paren + 1 : after_cond - 1].strip()
        after_null = after_cond + null_m.end()
        rest = text[after_null:]

        else_if = re.match(r"\s*else\s+(if\b)", rest)
        if else_if:
            j = after_null + else_if.start(1)
            text = text[: m.start()] + text[j:]
            pos = m.start()
            continue

        else_brace = re.match(r"\s*else\s*\{", rest)
        if else_brace:
            end_else = _skip_balanced(rest, else_brace.end() - 1, "{", "}")
            if end_else < 0:
                pos = after_null
                continue
            body = rest[else_brace.end() : end_else - 1]
            repl = f"if (!({cond})) {{{body}}}"
            text = text[: m.start()] + repl + text[after_null + end_else :]
            pos = m.start() + len(repl)
            continue

        else_kw = re.match(r"\s*else\b", rest)
        if else_kw:
            stmt_start = after_null + else_kw.end()
            stmt_end = _skip_stmt_end(text, stmt_start)
            if stmt_end < 0:
                pos = after_null
                continue
            while stmt_start < len(text) and text[stmt_start] in " \t\n\r":
                stmt_start += 1
            stmt = text[stmt_start:stmt_end].strip()
            repl = f"if (!({cond})) {stmt}"
            text = text[: m.start()] + repl + text[stmt_end:]
            pos = m.start() + len(repl)
            continue

        text = text[: m.start()] + text[after_null:]
        pos = m.start()
    return text


def _strip_ticket_policy(text: str) -> str:
    """按左侧声明类型替换 TicketPolicy.CONST，避免 int/boolean/String 互串。"""
    fqn = r"(?:[\w.]+\.)?TicketPolicy"
    text = re.sub(rf"(?m)^\s*import\s+[\w.]+\.TicketPolicy\s*;\s*\n", "", text)

    def _lit(java_type: str) -> str:
        t = java_type.strip()
        if t in {"boolean", "Boolean"}:
            return "false"
        if t in {"String"}:
            return '""'
        if t in {"double", "Double", "float", "Float"}:
            return "0"
        return "0"

    text = re.sub(
        rf"(?m)^(\s*(?:private|protected|public)\s+(?:final\s+)?)(boolean|Boolean|int|Integer|long|Long|double|Double|float|Float|String)\s+(\w+)\s*=\s*{fqn}\.\w+\s*;",
        lambda m: f"{m.group(1)}{m.group(2)} {m.group(3)} = {_lit(m.group(2))};",
        text,
    )
    # 表达式里残留：布尔语境占多数；字符串拼接极少
    text = re.sub(rf"{fqn}\.\w+\b", "false", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def _strip_type_usages(text: str, type_name: str) -> str:
    """从残留 Java 中抹掉对已删类型的引用，换成可编译的空操作。"""
    text = re.sub(
        rf"(?m)^\s*import\s+[\w.]+\.{re.escape(type_name)}\s*;\s*\n",
        "",
        text,
    )
    text = re.sub(rf"\{{@link\s+{re.escape(type_name)}\}}", type_name, text)
    fqn = rf"(?:[\w.]+\.)?{re.escape(type_name)}"

    if type_name == "TicketPolicy":
        return _strip_ticket_policy(text)

    # 岗位菜单未扫词：登录仍要菜单包，不能 putAll(null)
    if type_name == "RoleMenuStore":
        text = _replace_type_calls(
            text,
            type_name,
            "loginMenuPayload",
            'java.util.Map.of("menuUsePacks", Boolean.TRUE, "menuKeys", java.util.List.of())',
        )
    if type_name == "OrgStore":
        text = _replace_type_calls(text, type_name, "subtreeIds", "java.util.Set.of()")
    # 佣金未开：订单支付回调整句删掉，禁止留 null; 诱使 Fix Agent 回拷 CommissionStore
    if type_name == "CommissionStore":
        text = _replace_type_calls(text, type_name, "onOrderPaid", "")
        text = re.sub(r"(?m)^\s*;\s*\n", "", text)
        text = re.sub(r"(?<=\{)\s*;", "", text)

    if type_name == "TicketStore":
        # 工作台：无单据包仍会 putAll(dashboard)；抹成空 Map，禁止 putAll(null) 把 KPI 锁死成 0
        text = _replace_type_calls(text, type_name, "dashboard", "java.util.Map.of()")
        text = _replace_type_calls(text, type_name, "chartStats", "java.util.Map.of()")
        text = re.sub(rf"{fqn}\.scheduleChangeNotify\b", "false", text)
        text = re.sub(rf"{fqn}\.allowContractExpireRemind\b", "false", text)
        text = _replace_type_calls(text, type_name, "notifyArchiveExpireDays", "0")
        text = _replace_type_calls(text, type_name, "approveAutoPassHours", "0")
        text = _replace_type_calls(text, type_name, "peerTimeoutRejectHours", "0")
        text = re.sub(rf"{fqn}\.notifyArchiveExpireDays\b(?!\s*\()", "0", text)
        # 占位表名仅出现在 if(false) 死分支；用普通标识避免交源码穿帮
        text = re.sub(rf"{fqn}\.TICKET\b", '"ticket"', text)
        text = re.sub(rf"{fqn}\.PROGRESS\b", '""', text)
        text = re.sub(
            rf"{fqn}\.mode\s*\(\s*\)\s*\.\s*name\s*\(\s*\)\s*\.\s*toLowerCase\s*\(\s*\)",
            '"off"',
            text,
        )
        text = re.sub(rf"{fqn}\.mode\s*\(\s*\)\s*==\s*{fqn}\.Mode\.\w+", "false", text)
        text = re.sub(rf"{fqn}\.mode\s*\(\s*\)\s*!=\s*{fqn}\.Mode\.\w+", "true", text)
        text = re.sub(rf"{fqn}\.Mode\.\w+", "null", text)
        text = re.sub(rf"{fqn}\.get\s*\([^)]*\)\s*==\s*null", "true", text)
        text = re.sub(rf"{fqn}\.get\s*\([^)]*\)\s*!=\s*null", "false", text)
        text = _replace_type_calls(text, type_name, "itemFkColumn", '"item_id"')
        text = _replace_type_calls(
            text, type_name, "listApprovedUsernamesForItem", "java.util.List.of()"
        )
        text = _replace_type_calls(text, type_name, "autoPassStalePending", "0")
        text = _replace_type_calls(text, type_name, "autoRejectStalePeerPending", "0")
        text = _replace_type_calls(text, type_name, "runMainPathSelfCheck", "true")
        text = _replace_type_calls(text, type_name, "isArchiveMode", "false")
        text = re.sub(rf"{fqn}\.is[A-Z]\w*\s*\(\s*\)", "false", text)
        text = re.sub(rf"{fqn}\.ratingDimsRequiredOnApply\s*\(\s*\)", "false", text)
        text = re.sub(rf"{fqn}\.hasColumn\s*\([^)]*\)", "false", text)

    if type_name == "TicketLookupStore":
        text = _replace_type_calls(text, type_name, "meta", "java.util.Map.of()")
        for meth in (
            "listSites",
            "listSitesAdmin",
            "listUnits",
            "listUnitsAdmin",
            "listTypes",
            "listTypesAdmin",
        ):
            text = _replace_type_calls(text, type_name, meth, "java.util.List.of()")

    # 无参 / 简单布尔（含 TicketStore.enabled 字段与 enabled() 方法）
    text = re.sub(rf"{fqn}\.(?:enabled|snackReady|ready)\s*\(\s*\)", "false", text)
    text = re.sub(rf"{fqn}\.(?:enabled|snackReady|ready|useDeadline|noShowAfterEnd|approveEndsFlow|allowRating|repairThicken)\b(?!\s*\()", "false", text)
    text = re.sub(rf"{fqn}\.(?:userRole|MODE)\b(?!\s*\()", "null", text)
    text = _replace_type_calls(text, type_name, "isBox", "false")
    text = _replace_type_calls(text, type_name, "pityText", '""')
    # 字符串辅助：抹成空串，避免 String x = null; x.isBlank() 运行期 NPE
    for meth in ("careIds", "careLabels", "stayLabel"):
        text = _replace_type_calls(text, type_name, meth, '""')
    for meth in (
        "drawAll",
        "listOpenShows",
        "listPublishedPapers",
        "listOnSale",
        "listActiveTemplates",
    ):
        text = _replace_type_calls(text, type_name, meth, "java.util.List.of()")
    text = _replace_type_calls(text, type_name, "onDutyUsernames", "java.util.Set.of()")
    for meth in (
        "remindAheadMinutes",
        "expireSweep",
        "expirePastShows",
        "releaseExpiredHolds",
        "remindDueSweep",
        "scheduleOpenCloseSweep",
        "remindCloseSweep",
        "expireSoonNotify",
    ):
        text = _replace_type_calls(text, type_name, meth, "0")
    for meth in (
        "getSnack",
        "progressForOrder",
        "pageMyAttempts",
        "getAccount",
        "matchForCheckout",
        "matchCoupon",
    ):
        text = _replace_type_calls(text, type_name, meth, "null")
    # 布尔谓词：抹成 false，避免 if (!null) → javac「一元运算符 ! 的操作数类型错误」
    for meth in (
        "releaseStay",
        "isStayReservation",
        "holdActive",
        "hasHold",
    ):
        text = _replace_type_calls(text, type_name, meth, "false")

    # WeighSaleStore.priceLine：禁止抹成「priced = item」（档案无 lineYuan，下单 NPE）。
    # OrderStore 已用 priceLineOf：enabled()→false 后死分支 return priceLine 再被换成 null。
    text = _replace_type_calls(text, type_name, "priceLine", "null")

    # 三元：false ? … : fallback → fallback
    text = re.sub(r"\bfalse\s*\?\s*[^;]*?:\s*", "", text)

    # return Type.foo(...);
    ret_pat = re.compile(rf"return\s+{fqn}\.\w+\s*\(")
    while True:
        m = ret_pat.search(text)
        if not m:
            break
        end = _skip_balanced(text, m.end() - 1)
        if end < 0:
            break
        k = end
        while k < len(text) and text[k] in " \t":
            k += 1
        if k < len(text) and text[k] == ";":
            k += 1
        text = text[: m.start()] + "return null;" + text[k:]

    # 整行 void 调用 Type.foo(...);
    call_pat = re.compile(rf"(?m)^\s*{fqn}\.\w+\s*\(")
    while True:
        m = call_pat.search(text)
        if not m:
            break
        end = _skip_balanced(text, m.end() - 1)
        if end < 0:
            break
        k = end
        while k < len(text) and text[k] in " \t":
            k += 1
        if k < len(text) and text[k] == ";":
            k += 1
        if k < len(text) and text[k] == "\n":
            k += 1
        text = text[: m.start()] + text[k:]

    # 残留 Type.foo(...) → null（断言类变空串再清分号行）
    for meth in (
        "assertCanBuy",
        "assertPurchasable",
        "assertOnSale",
        "assertListed",
        "assertJoin",
        "assertOrderRefundOpen",
        "configure",
        "bind",
        "unbind",
        "deliverOnPay",
        "quote",
    ):
        text = _replace_type_calls(text, type_name, meth, "null")

    gen_pat = re.compile(rf"{fqn}\.\w+\s*\(")
    for _ in range(40):
        m = gen_pat.search(text)
        if not m:
            break
        end = _skip_balanced(text, m.end() - 1)
        if end < 0:
            break
        text = text[: m.start()] + "null" + text[end:]

    # 清掉变成「null;」的空语句（含同行块内 `{ null; }`，否则 javac「不是语句」→ Fix 回拷已删岛）
    text = re.sub(r"(?m)^\s*null\s*;\s*\n", "", text)
    text = re.sub(r"\{\s*null\s*;\s*\}", "{}", text)
    text = re.sub(r"(?<=[{;])\s*null\s*;", "", text)
    # int n = Type.foo() → int n = null 会炸编译；数值原语改 0，布尔改 false
    text = re.sub(
        r"\b(int|long|short|byte|float|double)\s+(\w+)\s*=\s*null\b",
        r"\1 \2 = 0",
        text,
    )
    text = re.sub(r"\bboolean\s+(\w+)\s*=\s*null\b", r"boolean \1 = false", text)
    # if (cond) Type.foo(); → if (cond) null; → 整句删（含 rangeHeld / false）
    text = _remove_if_null_stmts(text)
    # 条件里残留裸 null（谓词漏网）：!null ≈ 恒真，null ≈ 恒假
    text = re.sub(r"\bif\s*\(\s*!\s*\(\s*null\s*\)\s*\)", "if (!false)", text)
    text = re.sub(r"\bif\s*\(\s*!\s*null\s*\)", "if (!false)", text)
    text = re.sub(r"\bif\s*\(\s*null\s*\)", "if (false)", text)
    text = re.sub(r"\bif\s*\(\s*false\s*\)\s*[^;{\n]+;", "", text)

    # AiBizContext：Store.enabled()→false 后常见 if (wantX(q) && false) —— 须收成 if (false) 再删块
    text = _collapse_and_false_guards(text)
    text = _remove_balanced_if_false(text)
    # if(false) 体删完后，残留的 if (x) null; 再清一轮
    text = _remove_if_null_stmts(text)
    text = re.sub(
        r"\bif\s*\(\s*!\s*false\s*\)\s*\{([^{}]*)\}",
        r"\1",
        text,
    )
    text = re.sub(r"\bif\s*\(\s*!\s*false\s*\)\s*", "", text)
    # if (!enabled) / if (!snackReady) 展开后：return X; return null; 或 throw 后死代码
    text = re.sub(
        r"return\s+([a-zA-Z_][\w]*)\s*;\s*return\s+null\s*;",
        r"return \1;",
        text,
    )
    # snackReady：if (!false) { throw ... } 后整段卖品逻辑不可达 — 保留 throw，砍掉后面到方法级需人工；
    # 这里把「throw ...;」紧随的「return;」清掉
    text = re.sub(r"(throw\s+[^;]+;)\s*return\s*;", r"\1", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def _passthrough_enricher(name: str) -> str:
    return (
        f"function {name}(baseRoutes) {{\n"
        f"  return baseRoutes\n"
        f"}}\n"
    )


def _strip_router_enrichers(router_text: str, enrichers: set[str]) -> str:
    if not enrichers:
        return router_text
    text = router_text
    # remove from enrichers array entries
    for name in enrichers:
        text = re.sub(rf"(?m)^\s*{re.escape(name)}\s*,\s*\n", "", text)
        text = re.sub(rf",\s*{re.escape(name)}\b", "", text)
        # replace function body with passthrough (keep name for any residual refs)
        text = re.sub(
            rf"function\s+{re.escape(name)}\s*\(\s*baseRoutes\s*\)\s*\{{.*?\n\}}",
            _passthrough_enricher(name).rstrip(),
            text,
            flags=re.S,
        )
    return text


def _remove_java_void_method(src: str, name: str) -> str:
    """按方法签名删掉 public static void name(...){...}（含紧邻 javadoc）。"""
    sig = re.search(rf"(?m)^([ \t]*)public static void {re.escape(name)}\s*\(", src)
    if not sig:
        return src
    start = sig.start()
    pre = src[:start]
    i = len(pre)
    while i > 0 and pre[i - 1] in " \t":
        i -= 1
    while i > 0 and pre[i - 1] in "\r\n":
        i -= 1
        while i > 0 and pre[i - 1] in " \t":
            i -= 1
    if i >= 2 and pre[i - 2 : i] == "*/":
        open_at = pre.rfind("/**", 0, i)
        if open_at != -1 and pre[i:].strip() == "":
            start = open_at
            if start > 0 and pre[start - 1] == "\n":
                start -= 1
    brace = src.find("{", sig.end() - 1)
    if brace < 0:
        return src
    end = _skip_balanced(src, brace, "{", "}")
    if end < 0:
        return src
    while end < len(src) and src[end] in "\r\n":
        end += 1
    return src[:start] + src[end:]


def _scrub_order_cinema_snacks(text: str) -> str:
    """无选座岛时，OrderStore 不得残留影院卖品 API（交源码观感）。"""
    if "attachCinemaSnacks" not in text and "restoreSnackStockForOrder" not in text:
        return text
    text = _remove_java_void_method(text, "attachCinemaSnacks")
    text = _remove_java_void_method(text, "restoreSnackStockForOrder")
    text = re.sub(r"(?m)^[ \t]*restoreSnackStockForOrder\s*\([^;]*\)\s*;\s*\n", "", text)
    text = re.sub(r"(?m)^[ \t]*attachCinemaSnacks\s*\([^;]*\)\s*;\s*\n", "", text)
    text = re.sub(
        r"(?m)^[ \t]*if\s*\(\s*LoyaltyStore\.isCouponEnabled\s*\(\s*\)\s*\)\s*\{\s*\}\s*\n",
        "",
        text,
    )
    text = text.replace(
        "选座等「先下单再履约」失败时关单：退余额、释放券，不回补库存（库存由调用方按是否已扣处理）。",
        "下单失败关单：退余额；不回补库存（库存由调用方按是否已扣处理）。",
    )
    return text


_FE_LOCAL_SUFFIXES = (".vue", ".js", ".ts", ".tsx", ".jsx", ".css", ".scss")


def _fe_norm_import_path(raw: str, *, from_rel: str | None = None) -> str | None:
    """把 import / src 路径归一成 fe 下 views|components|utils|layouts 相对路径。

    裸包名（``vue`` / ``element-plus``）、npm 子路径（``echarts/core``）与 ``@scope/pkg``
    返回 None，禁止当成 ``components/echarts/...`` 断引用。
    """
    rel = str(raw or "").replace("\\", "/").strip()
    if not rel or rel.startswith("http:") or rel.startswith("https:"):
        return None
    if rel.startswith("@/"):
        rel = rel[2:]
    elif rel.startswith("./"):
        leaf = rel[2:]
        base = Path(from_rel).parent.as_posix() if from_rel else ""
        rel = f"{base}/{leaf}" if base and base != "." else leaf
    elif rel.startswith("../"):
        # ../../components/Foo.vue → components/Foo.vue
        while rel.startswith("../"):
            rel = rel[3:]
        if rel.startswith("./"):
            rel = rel[2:]
    elif not rel.startswith(("views/", "components/", "utils/", "layouts/")):
        # 同目录无 ./ ：ArchiveAdmin.setup.js（禁止把 echarts/core 拼进 components/）
        if (
            from_rel
            and "/" not in rel
            and (
                any(rel.endswith(ext) for ext in _FE_LOCAL_SUFFIXES)
                or ".setup." in rel
            )
        ):
            base = Path(from_rel).parent.as_posix()
            rel = f"{base}/{rel}" if base and base != "." else rel
        else:
            return None
    rel = rel.lstrip("/")
    if not rel.startswith(("views/", "components/", "utils/", "layouts/")):
        return None
    if not rel.endswith(_FE_LOCAL_SUFFIXES):
        if rel.startswith("utils/"):
            return rel + ".js"
        # 同时记 vue/js，BFS 只保留真实存在的
        return rel
    return rel


def _fe_import_rels(text: str, *, from_rel: str | None = None) -> set[str]:
    """收集相对前端 src 的 import / SFC src= 路径（views/components/utils/layouts）。"""
    out: set[str] = set()

    def _add(raw: str) -> None:
        norm = _fe_norm_import_path(raw, from_rel=from_rel)
        if not norm:
            return
        if norm.endswith((".vue", ".js", ".ts", ".tsx", ".jsx", ".css", ".scss")):
            out.add(norm)
            return
        # 无后缀：utils 已在 norm 里补 .js；其它补 vue+js 候选
        out.add(norm + ".vue")
        out.add(norm + ".js")

    for pat in (
        r"import\(['\"]([^'\"]+)['\"]\)",
        r"from\s+['\"]([^'\"]+)['\"]",
    ):
        for m in re.findall(pat, text):
            _add(m)
    # <script setup src="./x.js"> / <style scoped src="./x.css">
    for m in re.findall(
        r"<(?:script|style)\b[^>]*\bsrc\s*=\s*['\"]([^'\"]+)['\"]",
        text,
        flags=re.I,
    ):
        _add(m)
    return out


def _scrub_killed_imports_in_text(text: str, killed: set[str]) -> str:
    """删掉指向已裁文件的 import / 组件注册行。"""
    if not killed:
        return text
    names = {Path(k).name for k in killed}
    stems = {Path(k).stem for k in killed}
    for name in names:
        text = re.sub(
            rf"(?m)^\s*import\s+.+\s+from\s+['\"][^'\"]*{re.escape(name)}['\"]\s*;?\s*\n",
            "",
            text,
        )
        text = re.sub(
            rf"(?m)^\s*const\s+\w+\s*=\s*\(\)\s*=>\s*import\(['\"][^'\"]*{re.escape(name)}['\"]\)\s*;?\s*\n",
            "",
            text,
        )
    for stem in stems:
        # <AiAssistantFloat .../>（可嵌在 <template> 同行，不要求行首）
        text = re.sub(
            rf"<{re.escape(stem)}\b[^>]*/>\s*",
            "",
            text,
        )
        # <AiAssistantFloat>...</AiAssistantFloat>
        text = re.sub(
            rf"(?s)<{re.escape(stem)}\b[^>]*>.*?</{re.escape(stem)}\s*>",
            "",
            text,
        )
        # components: { AiAssistantFloat }
        text = re.sub(rf"\b{re.escape(stem)}\s*,\s*", "", text)
        text = re.sub(rf",\s*\b{re.escape(stem)}\b", "", text)
    return text


def _fe_seed_rels(fe: Path) -> set[str]:
    """router + 壳层公共页 + App/main 的入口集合。"""
    seeds: set[str] = set()
    router = fe / "router" / "index.js"
    if router.is_file():
        try:
            seeds |= _fe_import_rels(router.read_text(encoding="utf-8"))
        except OSError:
            pass
    seeds.update(
        {
            "views/Login.vue",
            "views/Register.vue",
            "views/Home.vue",
            "views/Profile.vue",
            "views/Notices.vue",
            "views/NoticeDetail.vue",
            "views/Agreement.vue",
            "views/Privacy.vue",
            "views/ForgotPassword.vue",
            "views/ActivateAccount.vue",
            "views/ForceChangePassword.vue",
            "layouts/PortalLayout.vue",
            "layouts/AdminLayout.vue",
            "layouts/WorkLayout.vue",
            "views/user/PortalHome.vue",
            "views/user/ArchiveBrowse.vue",
            "views/admin/ArchiveAdmin.vue",
            "views/admin/CategoriesAdmin.vue",
            "views/admin/UsersAdmin.vue",
            "views/admin/NoticesAdmin.vue",
            "views/admin/TicketDashboard.vue",
            "components/DashboardCharts.vue",
        }
    )
    for seed_name in ("App.vue", "main.js"):
        sp = fe / seed_name
        if sp.is_file():
            try:
                seeds |= _fe_import_rels(sp.read_text(encoding="utf-8"))
            except OSError:
                pass
    return seeds


def _fe_reachable_and_missing(fe: Path) -> tuple[set[str], list[str]]:
    """BFS：存在的可达相对路径 + 被引用但盘上缺失的路径（Vite 会炸的那种）。

    种子列表里尚未落盘的壳页不算断引用（只作入口提示）；只有**已存在文件**里的
    import/src 指到空文件才记 missing。
    """
    if not fe or not fe.is_dir():
        return set(), []
    reachable: set[str] = set()
    missing: set[str] = set()
    seen_miss: set[str] = set()
    queue: list[str] = []
    for seed in _fe_seed_rels(fe):
        rel = seed.replace("\\", "/")
        if (fe / rel).is_file():
            queue.append(rel)
    while queue:
        rel = queue.pop().replace("\\", "/")
        if rel in reachable or rel in seen_miss:
            continue
        path = fe / rel
        if not path.is_file():
            if rel.startswith(("views/", "components/", "utils/", "layouts/")):
                missing.add(rel)
                seen_miss.add(rel)
            continue
        reachable.add(rel)
        try:
            deps = _fe_import_rels(path.read_text(encoding="utf-8"), from_rel=rel)
        except OSError:
            continue
        for d in deps:
            if d not in reachable and d not in seen_miss:
                queue.append(d)
    return reachable, sorted(missing)


def scan_missing_frontend_imports(workspace: Path) -> list[str]:
    """存活页引用了但盘上没有的 fe 文件（如只同步了 ArchiveAdmin.setup 却漏 unsavedGuard）。"""
    fe = _fe_src(Path(workspace))
    if not fe:
        return []
    _, missing = _fe_reachable_and_missing(fe)
    hits = [f"fe:{m}" for m in missing]
    hits.extend(scan_missing_frontend_named_exports(workspace))
    return hits


def scan_archive_price_filter_fe_be_mismatch(workspace: Path) -> list[str]:
    """浏览页有价筛 UI/参数，但 ArchiveController 无 priceMin → 价区间形同虚设。"""
    workspace = Path(workspace)
    fe_root = _fe_src(workspace)
    if not fe_root:
        return []
    browse = fe_root / "views" / "user" / "ArchiveBrowse.vue"
    setup = fe_root / "views" / "user" / "ArchiveBrowse.setup.js"
    fe_text = ""
    if browse.is_file():
        fe_text += browse.read_text(encoding="utf-8")
    if setup.is_file():
        fe_text += setup.read_text(encoding="utf-8")
    if "priceMinFilter" not in fe_text and "priceMin:" not in fe_text:
        return []
    try:
        from app.bake.java_package import find_java_package_root

        ctrl = find_java_package_root(workspace) / "controller" / "ArchiveController.java"
        store = find_java_package_root(workspace) / "capability" / "ArchiveStore.java"
    except Exception:
        return ["archive_price:java_root_missing"]
    hits: list[str] = []
    if not ctrl.is_file():
        hits.append("archive_price:controller_missing")
        return hits
    ct = ctrl.read_text(encoding="utf-8")
    if "BigDecimal priceMin" not in ct and "priceMin" not in ct:
        hits.append("archive_price:fe_has_filter/be_no_priceMin")
    if store.is_file():
        st = store.read_text(encoding="utf-8")
        if "appendPriceRangeFilter" not in st and "authorColumnIsMoney" not in st:
            hits.append("archive_price:store_no_range_filter")
    return hits


_FE_NAMED_IMPORT_RE = re.compile(
    r"import\s*\{([^}]+)\}\s*from\s*['\"]([^'\"]+)['\"]"
)


def _fe_js_export_names(text: str) -> set[str]:
    """粗提 ESM 具名导出（function/const/export { … }），够闸 utils 缺导出。"""
    names: set[str] = set()
    for m in re.finditer(r"export\s+(?:async\s+)?function\s+(\w+)", text):
        names.add(m.group(1))
    for m in re.finditer(r"export\s+(?:const|let|var|class)\s+(\w+)", text):
        names.add(m.group(1))
    for m in re.finditer(r"export\s*\{([^}]+)\}", text):
        for part in m.group(1).split(","):
            part = part.strip()
            if not part or part.startswith("//"):
                continue
            # export { foo as bar } → 对外名 bar
            if re.search(r"\bas\b", part):
                names.add(re.split(r"\bas\b", part)[-1].strip())
            else:
                names.add(part.split()[0])
    return names


def _fe_named_import_needs(
    text: str, *, from_rel: str | None = None
) -> list[tuple[str, str]]:
    """``import { a, b as c } from '../utils/x.js'`` → [(rel, export_name), …]。"""
    out: list[tuple[str, str]] = []
    for m in _FE_NAMED_IMPORT_RE.finditer(text):
        clause, raw_path = m.group(1), m.group(2)
        norm = _fe_norm_import_path(raw_path, from_rel=from_rel)
        if not norm or not norm.endswith((".js", ".ts")):
            continue
        for part in clause.split(","):
            part = part.strip()
            if not part or part.startswith("type "):
                continue
            # import { foo as bar } → 模块须导出 foo
            need = (
                re.split(r"\bas\b", part)[0].strip()
                if re.search(r"\bas\b", part)
                else part.split()[0]
            )
            if need:
                out.append((norm, need))
    return out


def scan_missing_frontend_named_exports(workspace: Path) -> list[str]:
    """可达页具名 import 了但目标文件未导出（旧 utils 漏 saveBlob → 点菜单 Vite 红）。"""
    fe = _fe_src(Path(workspace))
    if not fe:
        return []
    reachable, _ = _fe_reachable_and_missing(fe)
    hits: list[str] = []
    export_cache: dict[str, set[str]] = {}
    for rel in sorted(reachable):
        path = fe / rel
        if not path.is_file() or path.suffix.lower() not in {".js", ".vue", ".ts"}:
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        for dep_rel, name in _fe_named_import_needs(raw, from_rel=rel):
            dep = fe / dep_rel
            if not dep.is_file():
                continue
            if dep_rel not in export_cache:
                try:
                    export_cache[dep_rel] = _fe_js_export_names(
                        dep.read_text(encoding="utf-8")
                    )
                except OSError:
                    export_cache[dep_rel] = set()
            if name not in export_cache[dep_rel]:
                hits.append(f"fe:{dep_rel}#{name}")
    return sorted(set(hits))


def heal_missing_frontend_imports_from_baseline(workspace: Path) -> list[str]:
    """从基线回补可达但缺失的 utils/views/components（定点同步漏拷伴文件）。

    多轮：补上的文件还可能再 import 别的缺失件。基线也没有的仍留给 p3lean 红。
    另：文件在但缺具名导出（如旧 csvDownload 无 saveBlob）→ 用基线整文件覆盖。
    """
    from app.core.config import get_settings

    workspace = Path(workspace)
    fe = _fe_src(workspace)
    if not fe or not fe.is_dir():
        return []
    sk = get_settings().skeletons_dir / "baseline" / "frontend" / "src"
    if not sk.is_dir():
        return []
    touched: list[str] = []
    for _ in range(8):
        _, missing = _fe_reachable_and_missing(fe)
        progressed = False
        for rel in missing:
            src = sk / rel
            if not src.is_file():
                continue
            dst = fe / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            touched.append(f"fe:{rel}")
            progressed = True
        # 具名导出缺失：整文件回拷基线（定点同步常漏改 utils）
        for hit in scan_missing_frontend_named_exports(workspace):
            # fe:utils/csvDownload.js#saveBlob
            if not hit.startswith("fe:") or "#" not in hit:
                continue
            rel = hit[3:].split("#", 1)[0]
            src = sk / rel
            dst = fe / rel
            if not src.is_file():
                continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
            touched.append(hit)
            progressed = True
        if not progressed:
            break
    return touched


def _strip_absent_store_refs(java_root: Path, text: str) -> str:
    """回补工作台后：盘上已无的 Store 类型引用须抹掉，否则 javac/Spring 起不来。

    同包引用（如 AiBizContext 里的 DoclibStore / ExamStore）往往无 import，
    只扫 import 会漏抹 → 未挂岛包 javac「找不到符号」。
    """
    names: list[str] = []
    seen: set[str] = set()

    def _add(tname: str) -> None:
        if tname in seen:
            return
        seen.add(tname)
        names.append(tname)

    for m in re.finditer(
        r"import\s+[\w.]+\.(?:capability|service)\.(\w+)\s*;", text
    ):
        _add(m.group(1))
    # 同包 / 无 import：正文里的 *Store 标识
    for m in re.finditer(r"\b([A-Z][A-Za-z0-9]*Store)\b", text):
        _add(m.group(1))

    for tname in names:
        if (java_root / "capability" / f"{tname}.java").is_file():
            continue
        if (java_root / "service" / f"{tname}.java").is_file():
            continue
        text = _strip_type_usages(text, tname)
    # 再收一刀：&& false 守卫 + 无引用 private static（交源码勿留考试/投票空壳）
    if "class AiBizContext" in text:
        text = _collapse_and_false_guards(text)
        text = _remove_balanced_if_false(text)
        text = _remove_unreferenced_private_static_methods(text)
        # 岛段注释（办理票/预约/券/考试…）块已删时勿留标题；货架勿再写「文库」
        text = re.sub(
            r"(?m)^[ \t]*// ——[^\n]*(?:借阅|报修|请假|预约|券|考试|问卷|投票|选座|时间银行|电子签|文库)[^\n]*\n(?:[ \t]*\n)?",
            "",
            text,
        )
        text = text.replace("货架 / 文库", "货架")
        text = text.replace("积分 / 券", "积分")
        # Doclib if/else 剥完后：wantCatalog 块常留空行，收成单句
        text = re.sub(
            r"if \(wantCatalog\(q\)\) \{\s*appendCatalog\(sb, q, hint\);\s*\}",
            "if (wantCatalog(q)) {\n                appendCatalog(sb, q, hint);\n            }",
            text,
        )
        text = _scrub_aibiz_foreign_intent_strings(java_root, text)
        text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def _rewire_absent_store_refs(java_root: Path) -> list[str]:
    """按盘上真实 Store 文件再抹一遍引用（防基线整份 AiBizContext 覆写瘦包）。"""
    if not java_root or not java_root.is_dir():
        return []
    touched: list[str] = []
    for java in java_root.rglob("*.java"):
        raw = java.read_text(encoding="utf-8")
        new = _strip_absent_store_refs(java_root, raw)
        if new != raw:
            java.write_text(new, encoding="utf-8")
            touched.append(java.relative_to(java_root).as_posix())
    return touched


_STORE_USE_RE = re.compile(
    r"import\s+[\w.]+\.(?:capability|service)\.([A-Z][A-Za-z0-9]*Store)\s*;"
    r"|\b([A-Z][A-Za-z0-9]*Store)\s*[\.(]"
)


def scan_dangling_java_store_refs(workspace: Path) -> list[str]:
    """javac 级：正文仍调用/import 盘上没有的 *Store。"""
    java_root = _java_root(Path(workspace))
    if not java_root:
        return []
    hits: list[str] = []
    for java in java_root.rglob("*.java"):
        text = java.read_text(encoding="utf-8")
        names: set[str] = set()
        for m in _STORE_USE_RE.finditer(text):
            names.add(m.group(1) or m.group(2))
        rel = java.relative_to(java_root).as_posix()
        for tname in sorted(names):
            if (java_root / "capability" / f"{tname}.java").is_file():
                continue
            if (java_root / "service" / f"{tname}.java").is_file():
                continue
            hits.append(f"java:{rel}:{tname}")
    return hits


# 未挂对应岛时，AiBizContext 意图词里勿留邻域串台（交源码老师一眼能问）
_AIBIZ_INTENT_NOISE: dict[str, tuple[str, ...]] = {
    "DoclibStore": (
        "资料",
        "文件",
        "下载",
        "课件",
        "制度",
        "文库",
        "模板",
    ),
    "TicketStore": (
        "图书",
        "借什么",
        "在馆",
        "借阅",
        "续借",
        "归还",
        "请假",
        "销假",
        "假条",
        "报修",
        "工单",
        "逾期",
    ),
    "SlotStore": ("预约", "订场", "车位", "会议室", "时段"),
    "SeatStore": ("选座", "场次", "影票", "座位"),
    "ExamStore": ("考试", "试卷", "答题", "成绩", "错题"),
    "SurveyStore": ("问卷", "调研"),
    "VoteStore": ("投票", "选举", "评选"),
    "TimebankStore": ("时间银行", "志愿时", "服务时长"),
    "ESignStore": ("电子签", "签章", "签署"),
    "CouponStore": ("优惠券", "代金券", "领券", "我的券"),
}


def _scrub_aibiz_foreign_intent_strings(java_root: Path, text: str) -> str:
    """从 containsAny / 字符串列表里拿掉未挂岛邻域词（保留农产/商城通用词）。"""
    drop: list[str] = []
    for store, words in _AIBIZ_INTENT_NOISE.items():
        if (java_root / "capability" / f"{store}.java").is_file():
            continue
        if (java_root / "service" / f"{store}.java").is_file():
            continue
        drop.extend(words)
    # 农产货架（种子/工具）勿留餐饮/图书意图词
    sql_blob = ""
    cur = java_root
    for _ in range(10):
        cand = cur / "sql"
        if cand.is_dir():
            for sp in cand.glob("*.sql"):
                try:
                    sql_blob += sp.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    pass
            break
        if cur.parent == cur:
            break
        cur = cur.parent
    if ("种子" in sql_blob and "工具" in sql_blob) or ("水果" in sql_blob and "蔬菜" in sql_blob):
        drop.extend(("面食", "饮品", "菜品", "套餐", "图书", "借什么", "在馆"))
    # 去重保序
    seen: set[str] = set()
    words_u: list[str] = []
    for w in drop:
        if w not in seen:
            seen.add(w)
            words_u.append(w)
    for w in words_u:
        text = re.sub(rf',\s*"{re.escape(w)}"', "", text)
        text = re.sub(rf'"{re.escape(w)}"\s*,\s*', "", text)
        text = re.sub(rf'"{re.escape(w)}"', "", text)
    # 清理 containsAny 空参残余：containsAny(q, ) / 连续逗号
    text = re.sub(r",\s*,", ",", text)
    text = re.sub(r"containsAny\((\w+),\s*\)", r"containsAny(\1)", text)
    text = re.sub(r"containsAny\((\w+),\s*,", r"containsAny(\1,", text)
    return text


def ensure_workbench_keep_from_baseline(workspace: Path) -> list[str]:
    """工作台常驻件缺则从基线回补（不随 ticket_flow；防手擦/漏同步把 TicketDashboard 当岛删掉）。"""
    from app.core.config import get_settings

    workspace = Path(workspace)
    sk_root = get_settings().skeletons_dir / "baseline"
    sk_fe = sk_root / "frontend" / "src"
    sk_java = sk_root / "backend" / "src" / "main" / "java" / "com" / "thesis"
    touched: list[str] = []

    fe = _fe_src(workspace)
    if fe and sk_fe.is_dir():
        has_admin_dash = (fe / "views/admin/AdminDashboard.vue").is_file()
        for rel in sorted(_WORKBENCH_KEEP_VUE):
            # 无单据 lean 已改名为 AdminDashboard：勿再回拷 TicketDashboard
            if has_admin_dash and rel.endswith("TicketDashboard.vue"):
                continue
            src = sk_fe / rel
            dst = fe / rel
            if dst.is_file() or not src.is_file():
                continue
            # 基线没有 AdminDashboard.vue：缺则从 TicketDashboard 回补并改名
            if rel.endswith("AdminDashboard.vue") and not src.is_file():
                src = sk_fe / "views/admin/TicketDashboard.vue"
                if not src.is_file():
                    continue
            dst.parent.mkdir(parents=True, exist_ok=True)
            if rel.endswith("AdminDashboard.vue"):
                raw = src.read_text(encoding="utf-8").replace(
                    "TicketDashboard", "AdminDashboard"
                )
                dst.write_text(raw, encoding="utf-8")
            else:
                shutil.copy2(src, dst)
            touched.append(f"fe:{rel}")

    java_root = _java_root(workspace)
    java_base = workspace / "backend" / "src" / "main" / "java"
    if java_root and java_base.is_dir() and sk_java.is_dir():
        pkg = ".".join(java_root.relative_to(java_base).as_posix().split("/"))
        has_admin_ctrl = (java_root / "controller/AdminDashboardController.java").is_file()
        for rel in sorted(_WORKBENCH_KEEP_JAVA):
            if has_admin_ctrl and rel.endswith("TicketDashboardController.java"):
                continue
            src = sk_java / rel
            dst = java_root / rel
            if dst.is_file():
                continue
            if rel.endswith("AdminDashboardController.java") and not src.is_file():
                src = sk_java / "controller/TicketDashboardController.java"
            if not src.is_file():
                continue
            raw = src.read_text(encoding="utf-8").replace("com.thesis", pkg)
            if rel.endswith("AdminDashboardController.java"):
                raw = raw.replace(
                    "TicketDashboardController", "AdminDashboardController"
                )
            # 基线仍 import TicketStore 等；本包未挂岛时必须先剥离再落盘
            raw = _strip_absent_store_refs(java_root, raw)
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(raw, encoding="utf-8")
            touched.append(f"java:{rel}")
    return touched


def _sweep_unreachable_frontend(fe: Path) -> list[str]:
    """删掉 router 与存活页面都引用不到的 views/components（交源码观感）。"""
    if not (fe / "router" / "index.js").is_file():
        return []
    reachable, _missing = _fe_reachable_and_missing(fe)

    deleted: list[str] = []
    for folder in ("views", "components"):
        root = fe / folder
        if not root.is_dir():
            continue
        for p in sorted(root.rglob("*.vue")):
            rel = p.relative_to(fe).as_posix()
            if rel in reachable or _is_workbench_keep(rel, kind="vue"):
                continue
            remove_tree_reliable(p)
            deleted.append(rel)
    return deleted


def _scrub_frontend_killed_refs(fe: Path, killed: set[str]) -> None:
    """布局/残留页里抹掉已删组件的 import 与标签。"""
    if not killed:
        return
    for path in list(fe.rglob("*.vue")) + list(fe.rglob("*.js")):
        if not path.is_file():
            continue
        raw = path.read_text(encoding="utf-8")
        new = _scrub_killed_imports_in_text(raw, killed)
        if new != raw:
            path.write_text(new, encoding="utf-8")


def _skip_js_braces(text: str, open_idx: int) -> int:
    """open_idx 指向 ``{``，返回匹配 ``}`` 之后下标；失败 -1。"""
    if open_idx < 0 or open_idx >= len(text) or text[open_idx] != "{":
        return -1
    depth = 0
    i = open_idx
    while i < len(text):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i + 1
        elif ch in ("'", '"', "`"):
            quote = ch
            i += 1
            while i < len(text):
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == quote:
                    break
                i += 1
        i += 1
    return -1


def _remove_getschema_if_blocks(text: str, attr: str) -> str:
    """按花括号配对删除 ``if (getSchema().attr …) { … }`` 整块。"""
    needle = re.compile(rf"if\s*\(\s*getSchema\(\)\.{re.escape(attr)}\b")
    while True:
        m = needle.search(text)
        if not m:
            break
        # 吃到条件闭括号后的 {
        j = m.end()
        while j < len(text) and text[j] != "{":
            j += 1
        if j >= len(text):
            break
        end = _skip_js_braces(text, j)
        if end < 0:
            break
        # 吃掉块后换行
        while end < len(text) and text[end] in " \t":
            end += 1
        if end < len(text) and text[end] == "\n":
            end += 1
        start = m.start()
        # 若 if 前有缩进，从行首删
        line_start = text.rfind("\n", 0, start) + 1
        text = text[:line_start] + text[end:]
    return text


def _cleanup_router_holes(text: str) -> str:
    """掏空路由对象后清掉空 if / 空 push·splice，避免 Vite 语法红。"""
    prev = None
    while prev != text:
        prev = text
        text = re.sub(r"(?ms)^\s*if\s*\([^;{]*\)\s*\{\s*\}\s*\n", "", text)
        text = re.sub(
            r"(?m)^\s*[^\n]*\.(?:push|splice)\(\s*\)\s*;?\s*\n",
            "",
            text,
        )
        text = re.sub(
            r"(?m)^\s*[^\n]*\.splice\s*\(\s*[^,]+,\s*0\s*,\s*\)\s*;?\s*\n",
            "",
            text,
        )
        text = re.sub(r",\s*\)", ")", text)
        text = re.sub(r",\s*,", ",", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def _scrub_router_vue_imports(router_text: str, vue_rels: set[str]) -> str:
    """删掉指向已裁 Vue 的路由对象字面量，避免 Vite 解析缺失文件。"""
    if not vue_rels:
        return _cleanup_router_holes(router_text)
    text = router_text
    for rel in sorted(vue_rels, key=len, reverse=True):
        rel_n = rel.replace("\\", "/")
        if _is_workbench_keep(rel_n, kind="vue"):
            continue
        # { path: '...', component: () => import('../views/...') }
        text = re.sub(
            rf"\{{[^{{}}]*import\(\s*['\"]\.\./{re.escape(rel_n)}['\"]\s*\)[^{{}}]*\}}\s*,?",
            "",
            text,
        )
        # 残留的单行 import 引用（防御）
        text = re.sub(
            rf"[^\n]*import\(\s*['\"]\.\./{re.escape(rel_n)}['\"]\s*\)[^\n]*\n?",
            "",
            text,
        )
    text = re.sub(r",\s*,", ",", text)
    text = re.sub(r"\[\s*,", "[", text)
    text = re.sub(r",\s*\]", "]", text)
    return _cleanup_router_holes(text)


_ARCHIVE_ITEM_ROUTE_INJECT = """
    if (has('archive') && !has('archive/item/:id')) {
      const archIdx = kids.findIndex((c) => c.path === 'archive')
      kids.splice(archIdx >= 0 ? archIdx + 1 : kids.length, 0, {
        path: 'archive/item/:id',
        component: () => import('../views/user/ArchiveItemDetail.vue'),
      })
    }
"""


def ensure_archive_item_detail_route(fe: Path, deleted: list[str] | None = None) -> bool:
    """盘上仍有 ArchiveItemDetail.vue 时，路由器必须能进 /archive/item/:id。

    精简包若只留了列表路由、漏掉详情，门户点商品会落到 404「商品已下架」。
    """
    fe = Path(fe)
    detail = fe / "views" / "user" / "ArchiveItemDetail.vue"
    router = fe / "router" / "index.js"
    if not detail.is_file() or not router.is_file():
        return False
    text = router.read_text(encoding="utf-8")
    if "archive/item/:id" in text:
        return False
    marker = "    const style = String(APP_DELIVERED?.portalHomeStyle || '').trim()"
    if marker not in text:
        return False
    new = text.replace(marker, _ARCHIVE_ITEM_ROUTE_INJECT + "\n" + marker, 1)
    if new == text or "archive/item/:id" not in new:
        return False
    router.write_text(new, encoding="utf-8")
    if deleted is not None:
        deleted.append("heal:router.archive/item/:id")
    return True


_ACCOUNT_CENTER_FN = """
/** 账户向入口短页：头像「我的」落地，避免下拉平铺一长串 */
function withAccountCenterRoutes(baseRoutes) {
  const routes = cloneRoutes(baseRoutes)
  const kids = routes.find((r) => r.path === '/')?.children
  if (kids && !kids.some((c) => c.path === 'account')) {
    const profileIdx = kids.findIndex((c) => c.path === 'profile')
    const at = profileIdx >= 0 ? profileIdx : kids.length
    kids.splice(at, 0, {
      path: 'account',
      component: () => import('../views/user/AccountCenter.vue'),
    })
  }
  return routes
}

"""


def ensure_account_center_route(fe: Path, deleted: list[str] | None = None) -> bool:
    """盘上仍有 AccountCenter.vue 时，路由器必须挂 /account。

    漏挂会落到商城 404「商品已下架」，答辩点「我的账户」即翻车。
    """
    fe = Path(fe)
    page = fe / "views" / "user" / "AccountCenter.vue"
    router = fe / "router" / "index.js"
    if not page.is_file() or not router.is_file():
        return False
    text = router.read_text(encoding="utf-8")
    if "AccountCenter.vue" in text and "path: 'account'" in text:
        return False
    new = text
    if "function withAccountCenterRoutes" not in new:
        for marker in ("function withGroupBuyRoutes", "function withPurchaseGateRoutes", "function withFavoritesRoutes"):
            if marker in new:
                new = new.replace(marker, _ACCOUNT_CENTER_FN + marker, 1)
                break
        else:
            return False
    if "withAccountCenterRoutes," not in new:
        for needle in (
            "withFavoritesRoutes,\n",
            "withDmRoutes,\n",
            "withOrderReviewRoutes,\n",
            "withBlindBoxRoutes,\n",
        ):
            if needle in new:
                new = new.replace(needle, needle + "    withAccountCenterRoutes,\n", 1)
                break
        else:
            return False
    if new == text:
        return False
    if "AccountCenter.vue" not in new:
        return False
    router.write_text(new, encoding="utf-8")
    if deleted is not None:
        deleted.append("heal:router.account")
    return True


# 盘上有 AI 页时不允许留下「return baseRoutes」空壳，否则 /admin/ai-knowledge 落成商城 404
_AI_ASSISTANT_FN = """
/** AI 助手：对话页 + 管理端知识库（有页则挂，勿 hasCap 空壳漏路由） */
function withAiAssistantRoutes(baseRoutes) {
  const routes = cloneRoutes(baseRoutes)
  const portal = routes.find((r) => r.path === '/')
  const kids = portal?.children
  if (kids && !kids.some((c) => c.path === 'ai-assistant')) {
    const noticeIdx = kids.findIndex((c) => c.path === 'notices')
    const at = noticeIdx >= 0 ? noticeIdx : kids.length
    kids.splice(at, 0, {
      path: 'ai-assistant',
      component: () => import('../views/AiAssistant.vue'),
    })
  }
  const admin = routes.find((r) => r.path === '/admin')
  const adminKids = admin?.children
  if (adminKids && !adminKids.some((c) => c.path === 'ai-knowledge')) {
    const noticeIdx = adminKids.findIndex((c) => c.path === 'notices')
    const at = noticeIdx >= 0 ? noticeIdx : adminKids.length
    adminKids.splice(at, 0, {
      path: 'ai-knowledge',
      component: () => import('../views/admin/AiKnowledgeAdmin.vue'),
    })
  }
  return routes
}

"""

_AI_ASSISTANT_STUB = """function withAiAssistantRoutes(baseRoutes) {
  return baseRoutes
}
"""


def ensure_ai_assistant_routes(fe: Path, deleted: list[str] | None = None) -> bool:
    """盘上仍有 AI 知识库/对话页时，路由器必须挂 /admin/ai-knowledge（及门户 ai-assistant）。

    漏挂或 enricher 被掏成 return baseRoutes，会落到商城 404「商品已下架」。
    """
    fe = Path(fe)
    admin_page = fe / "views" / "admin" / "AiKnowledgeAdmin.vue"
    portal_page = fe / "views" / "AiAssistant.vue"
    router = fe / "router" / "index.js"
    if not router.is_file():
        return False
    if not admin_page.is_file() and not portal_page.is_file():
        return False
    text = router.read_text(encoding="utf-8")
    has_path = "path: 'ai-knowledge'" in text and "AiKnowledgeAdmin.vue" in text
    stubbed = _AI_ASSISTANT_STUB in text or (
        "function withAiAssistantRoutes" in text
        and "AiKnowledgeAdmin.vue" not in text
        and "path: 'ai-knowledge'" not in text
    )
    wired = "withAiAssistantRoutes," in text
    if has_path and wired and not stubbed:
        return False
    new = text
    if stubbed and "function withAiAssistantRoutes" in new:
        if _AI_ASSISTANT_STUB in new:
            new = new.replace(_AI_ASSISTANT_STUB, _AI_ASSISTANT_FN.lstrip("\n"), 1)
        else:
            new2, n = re.subn(
                r"function withAiAssistantRoutes\(baseRoutes\) \{\s*return baseRoutes\s*\}\s*",
                _AI_ASSISTANT_FN.lstrip("\n"),
                new,
                count=1,
            )
            if n:
                new = new2
            else:
                return False
    elif "function withAiAssistantRoutes" not in new:
        for marker in (
            "function withSurveyRoutes",
            "function withGroupBuyRoutes",
            "function withFavoritesRoutes",
        ):
            if marker in new:
                new = new.replace(marker, _AI_ASSISTANT_FN + marker, 1)
                break
        else:
            return False
    if "withAiAssistantRoutes," not in new:
        for needle in (
            "withAccountCenterRoutes,\n",
            "withFavoritesRoutes,\n",
            "withDmRoutes,\n",
            "withOrderReviewRoutes,\n",
            "withBlindBoxRoutes,\n",
        ):
            if needle in new:
                new = new.replace(needle, needle + "    withAiAssistantRoutes,\n", 1)
                break
        else:
            return False
    if new == text:
        return False
    if "AiKnowledgeAdmin.vue" not in new and admin_page.is_file():
        return False
    router.write_text(new, encoding="utf-8")
    if deleted is not None:
        deleted.append("heal:router.ai-knowledge")
    return True





def _extract_router_fn(router_text: str, name: str) -> str | None:
    """抽出 ``function name(baseRoutes) { ... }`` 整段（含结尾换行）。"""
    m = re.search(
        rf"function\s+{re.escape(name)}\s*\(\s*baseRoutes\s*\)\s*\{{",
        router_text,
    )
    if not m:
        return None
    brace = router_text.find("{", m.start())
    if brace < 0:
        return None
    end = _skip_balanced(router_text, brace, "{", "}")
    if end < 0:
        return None
    while end < len(router_text) and router_text[end] in "\r\n":
        end += 1
    return router_text[m.start() : end]


def _is_passthrough_enricher_fn(router_text: str, name: str) -> bool:
    body = _extract_router_fn(router_text, name)
    if not body:
        return False
    return bool(
        re.search(
            rf"function\s+{re.escape(name)}\s*\(\s*baseRoutes\s*\)\s*"
            r"\{\s*return\s+baseRoutes\s*;?\s*\}",
            body,
            flags=re.S,
        )
    )


def unwire_passthrough_enrichers(fe: Path, deleted: list[str] | None = None) -> bool:
    """enrichers 列表里不得留下「return baseRoutes」空壳名——接线等于没接，还掩盖漏挂。"""
    fe = Path(fe)
    router = fe / "router" / "index.js"
    if not router.is_file():
        return False
    text = router.read_text(encoding="utf-8")
    em = re.search(r"const enrichers\s*=\s*\[([\s\S]*?)\]", text)
    if not em:
        return False
    names = re.findall(r"(with\w+Routes)", em.group(1))
    to_drop = [n for n in names if _is_passthrough_enricher_fn(text, n)]
    if not to_drop:
        return False
    new = text
    for name in to_drop:
        new = re.sub(rf"(?m)^\s*{re.escape(name)}\s*,\s*\n", "", new)
        new = re.sub(rf",\s*{re.escape(name)}\b", "", new)
    if new == text:
        return False
    router.write_text(new, encoding="utf-8")
    if deleted is not None:
        for name in to_drop:
            deleted.append(f"heal:router.unwire:{name}")
    return True


def heal_page_present_stub_enrichers(
    dest: Path, deleted: list[str] | None = None
) -> bool:
    """岛页仍在盘上、但 enricher 被掏成空壳 → 从基线路由回填函数体并接线。

    对应翻车类：救火瘦路由 / prune 误 stub 后，Vue 还在、入口 404「商品已下架」。
    """
    dest = Path(dest)
    fe = _fe_src(dest)
    if not fe:
        return False
    router = fe / "router" / "index.js"
    if not router.is_file():
        return False
    repo = Path(__file__).resolve().parents[3]  # backend/app/bake → repo
    baseline = repo / "skeletons" / "baseline" / "frontend" / "src" / "router" / "index.js"
    if not baseline.is_file():
        return False
    base_text = baseline.read_text(encoding="utf-8")
    text = router.read_text(encoding="utf-8")
    new = text
    healed: list[str] = []
    for island in _ISLANDS:
        if not island.router_enrichers or not island.vue_files:
            continue
        page_hit = False
        for rel in island.vue_files:
            if (fe / rel.replace("\\", "/")).is_file():
                page_hit = True
                break
        if not page_hit:
            continue
        for name in island.router_enrichers:
            if not _is_passthrough_enricher_fn(new, name):
                # 函数体已实装：仍可能漏接线
                if f"{name}," not in new:
                    for needle in (
                        "withFavoritesRoutes,\n",
                        "withDmRoutes,\n",
                        "withAccountCenterRoutes,\n",
                        "withGuestbookRoutes,\n",
                    ):
                        if needle in new:
                            new = new.replace(needle, needle + f"    {name},\n", 1)
                            healed.append(f"wire:{name}")
                            break
                continue
            fn = _extract_router_fn(base_text, name)
            if not fn:
                continue
            stub = _extract_router_fn(new, name)
            if not stub:
                continue
            new = new.replace(stub, fn, 1)
            if f"{name}," not in new:
                for needle in (
                    "withFavoritesRoutes,\n",
                    "withDmRoutes,\n",
                    "withAccountCenterRoutes,\n",
                    "withGuestbookRoutes,\n",
                ):
                    if needle in new:
                        new = new.replace(needle, needle + f"    {name},\n", 1)
                        break
            healed.append(name)
    if new == text or not healed:
        return False
    router.write_text(new, encoding="utf-8")
    if deleted is not None:
        for name in healed:
            deleted.append(f"heal:router.enricher:{name}")
    return True



def _invite_wanted(spec: dict[str, Any]) -> bool:
    """开题挂了邀请码菜单或 requireInvite>0 才保留码池源码。"""
    schema = spec.get("schema") if isinstance(spec.get("schema"), dict) else {}
    pol = schema.get("authPolicy") if isinstance(schema.get("authPolicy"), dict) else {}
    try:
        if int(pol.get("requireInvite") or 0) > 0:
            return True
    except (TypeError, ValueError):
        pass
    admin = (schema.get("menus") or {}).get("admin") or []
    return any(isinstance(m, dict) and m.get("key") == "invite_codes" for m in admin)


_INVITE_JAVA_RELS = ("service/InviteCodeStore.java",)
_INVITE_VUE_RELS = ("views/admin/InviteCodesAdmin.vue",)


def _remove_java_annotated_methods(text: str, mapping_substrings: tuple[str, ...]) -> str:
    """删掉带指定 Mapping 注解的整段方法（含注解行）。

    先跳过注解块再按方法体花括号配对，避免 ``/path/{code}`` 路径变量被当成方法体。
    """
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    i = 0
    while i < len(lines):
        line = lines[i]
        if any(s in line for s in mapping_substrings) and "@" in line:
            j = i
            while j < len(lines) and lines[j].lstrip().startswith("@"):
                j += 1
            while j < len(lines) and "{" not in lines[j]:
                j += 1
            if j >= len(lines):
                break
            brace = 0
            while j < len(lines):
                for ch in lines[j]:
                    if ch == "{":
                        brace += 1
                    elif ch == "}":
                        brace -= 1
                j += 1
                if brace <= 0:
                    break
            i = j
            continue
        out.append(line)
        i += 1
    return "".join(out)


def _scrub_invite_java(text: str) -> str:
    text = re.sub(r"(?m)^\s*import\s+[\w.]+\.InviteCodeStore\s*;\s*\n", "", text)
    text = re.sub(
        r"(?s)\s*if\s*\(\s*AppPolicy\.AUTH_REQUIRE_INVITE\s*>\s*0\s*\)\s*\{"
        r"\s*InviteCodeStore\.consumeOrThrow\([^;]*\);\s*\}",
        "",
        text,
    )
    text = _remove_java_annotated_methods(
        text,
        ("/api/admin/invite-codes",),
    )
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def _prune_invite_codes(
    dest: Path,
    *,
    java_root: Path | None,
    fe: Path | None,
    deleted: list[str],
) -> None:
    """开题未挂邀请码：删码池 Store/管理页，并抹掉 Controller/路由引用。"""
    if java_root:
        for rel in _INVITE_JAVA_RELS:
            p = java_root / rel
            if p.is_file():
                remove_tree_reliable(p)
                deleted.append(f"java:{rel}")
        for java in java_root.rglob("*.java"):
            raw = java.read_text(encoding="utf-8")
            if "InviteCodeStore" not in raw and "invite-codes" not in raw:
                continue
            new = _scrub_invite_java(raw)
            if new != raw:
                java.write_text(new, encoding="utf-8")
                deleted.append(f"scrub:{java.name}.invite")
    if fe:
        vue_killed: set[str] = set()
        for rel in _INVITE_VUE_RELS:
            rel_n = rel.replace("\\", "/")
            p = fe / rel_n
            if p.is_file():
                remove_tree_reliable(p)
                deleted.append(f"vue:{rel_n}")
            vue_killed.add(rel_n)
        router = fe / "router" / "index.js"
        if router.is_file():
            rt = router.read_text(encoding="utf-8")
            nt = _scrub_router_vue_imports(rt, vue_killed)
            nt2 = re.sub(
                r"\{[^{}]*path:\s*['\"]invite-codes['\"][^{}]*\}\s*,?",
                "",
                nt,
            )
            nt2 = re.sub(r",\s*,", ",", nt2)
            if nt2 != rt:
                router.write_text(nt2, encoding="utf-8")
                deleted.append("scrub:router.invite-codes")
        routes_util = fe / "utils" / "menuRoutes.js"
        if routes_util.is_file():
            raw = routes_util.read_text(encoding="utf-8")
            new = re.sub(
                r"(?m)^\s*invite_codes\s*:\s*['\"][^'\"]+['\"]\s*,?\s*\n",
                "",
                raw,
            )
            if new != raw:
                routes_util.write_text(new, encoding="utf-8")
                deleted.append("scrub:menuRoutes.invite_codes")


@dataclass(frozen=True)
class SchemaGate:
    """schema / thicken 开关：未开则删源码（各域共用，禁止只关菜单留死代码）。"""

    id: str
    java_files: tuple[str, ...]
    vue_files: tuple[str, ...] = ()
    types: tuple[str, ...] = ()
    router_paths: tuple[str, ...] = ()
    schema_if_attrs: tuple[str, ...] = ()
    menu_keys: tuple[str, ...] = ()
    # 条件表达式里的布尔方法 → false（避免 if(null) 编译红）
    bool_methods: tuple[str, ...] = ()


def _spec_schema(spec: dict[str, Any]) -> dict[str, Any]:
    s = spec.get("schema")
    return s if isinstance(s, dict) else {}


def _spec_thicken(spec: dict[str, Any], key: str) -> dict[str, Any]:
    t = _spec_schema(spec).get(key)
    return t if isinstance(t, dict) else {}


def _schema_gate_wanted(gate: SchemaGate, spec: dict[str, Any]) -> bool:
    schema = _spec_schema(spec)
    ct = _spec_thicken(spec, "contentThicken")
    it = _spec_thicken(spec, "interactThicken")
    oc = schema.get("orgCrosscut") if isinstance(schema.get("orgCrosscut"), dict) else {}
    gid = gate.id
    if gid == "parking_pass":
        return bool(schema.get("parkingPass"))
    if gid == "patient_profile":
        return bool(schema.get("patientProfile"))
    if gid == "reserve_blacklist":
        return bool(schema.get("reserveBlacklist"))
    if gid == "category_follow":
        return bool(ct.get("categoryFollow"))
    if gid == "friend_links":
        return bool(ct.get("friendLinks"))
    if gid == "play_progress":
        return bool(ct.get("playProgress"))
    if gid == "media_episode":
        return bool(ct.get("episodeList"))
    if gid == "user_follow":
        return bool(ct.get("followersOnlyComment") or it.get("followersOnlyComment"))
    if gid == "org_dict":
        return bool(oc.get("dict"))
    if gid == "org_site_settings":
        return bool(oc.get("siteSettings"))
    if gid == "org_tree":
        return bool(oc.get("org"))
    if gid == "org_role_menus":
        return bool(oc.get("roleMenus"))
    if gid == "ux_help":
        ux = schema.get("uxCrosscut") if isinstance(schema.get("uxCrosscut"), dict) else {}
        return bool(ux.get("help"))
    if gid == "ux_files":
        ux = schema.get("uxCrosscut") if isinstance(schema.get("uxCrosscut"), dict) else {}
        return bool(ux.get("files"))
    if gid == "ux_commission":
        ux = schema.get("uxCrosscut") if isinstance(schema.get("uxCrosscut"), dict) else {}
        return bool(ux.get("commission"))
    return False


# 各域出包共用：开题/加厚没写到的开关，源码一并擦掉
_SCHEMA_GATES: tuple[SchemaGate, ...] = (
    SchemaGate(
        "parking_pass",
        java_files=(
            "service/ParkingPassStore.java",
            "controller/ParkingPassController.java",
        ),
        vue_files=(
            "views/user/ParkingPasses.vue",
            "views/admin/ParkingPassAdmin.vue",
        ),
        types=("ParkingPassStore",),
        router_paths=("parking-passes",),
        schema_if_attrs=("parkingPass",),
        menu_keys=("parking_pass", "parking_pass_admin"),
        bool_methods=("spendOne",),
    ),
    SchemaGate(
        "patient_profile",
        java_files=(
            "service/PatientProfileStore.java",
            "controller/PatientProfileController.java",
        ),
        vue_files=("views/user/PatientProfiles.vue",),
        types=("PatientProfileStore",),
        router_paths=("patient-profiles",),
        schema_if_attrs=("patientProfile",),
        menu_keys=("patient_profile",),
    ),
    SchemaGate(
        "reserve_blacklist",
        java_files=(
            "service/ReserveBlacklistStore.java",
            "controller/ReserveBlacklistController.java",
        ),
        vue_files=(
            "views/admin/ReserveBlacklistAdmin.vue",
            "views/user/ReserveBlacklistAppeal.vue",
        ),
        types=("ReserveBlacklistStore",),
        router_paths=("reserve/blacklist", "reserve/blacklist-appeal"),
        schema_if_attrs=("reserveBlacklist",),
        menu_keys=("reserve_blacklist", "reserve_blacklist_appeal"),
    ),
    SchemaGate(
        "category_follow",
        java_files=(
            "service/CategoryFollowStore.java",
            "controller/CategoryFollowController.java",
        ),
        types=("CategoryFollowStore",),
    ),
    SchemaGate(
        "friend_links",
        java_files=(
            "service/BlogFriendLinkStore.java",
            "controller/BlogFriendLinkController.java",
        ),
        vue_files=("views/admin/BlogFriendLinksAdmin.vue",),
        types=("BlogFriendLinkStore",),
        router_paths=("blog-friend-links",),
        menu_keys=("blog_friend_links",),
    ),
    SchemaGate(
        "play_progress",
        java_files=(
            "service/MediaPlayProgressStore.java",
            "controller/MediaPlayProgressController.java",
        ),
        types=("MediaPlayProgressStore",),
    ),
    SchemaGate(
        "media_episode",
        java_files=(
            "service/MediaEpisodeStore.java",
            "controller/MediaEpisodeController.java",
        ),
        types=("MediaEpisodeStore",),
    ),
    SchemaGate(
        "user_follow",
        java_files=(
            "service/UserFollowStore.java",
            "controller/UserFollowController.java",
        ),
        types=("UserFollowStore",),
    ),
    SchemaGate(
        "org_dict",
        java_files=(
            "service/DictStore.java",
            "controller/DictController.java",
        ),
        vue_files=("views/admin/DictAdmin.vue",),
        types=("DictStore",),
        router_paths=("dict",),
        menu_keys=("dict",),
    ),
    SchemaGate(
        "org_site_settings",
        java_files=(
            "service/SiteSettingStore.java",
            "controller/SiteSettingController.java",
        ),
        vue_files=("views/admin/SiteSettingsAdmin.vue",),
        types=("SiteSettingStore",),
        router_paths=("site-settings",),
        menu_keys=("site_settings",),
    ),
    SchemaGate(
        "org_tree",
        java_files=(
            "service/OrgStore.java",
            "controller/OrgController.java",
        ),
        vue_files=("views/admin/OrgAdmin.vue",),
        types=("OrgStore",),
        router_paths=("org",),
        menu_keys=("org",),
    ),
    SchemaGate(
        "org_role_menus",
        java_files=(
            "service/RoleMenuStore.java",
            "controller/RoleMenuController.java",
        ),
        vue_files=("views/admin/RoleMenusAdmin.vue",),
        types=("RoleMenuStore",),
        router_paths=("role-menus",),
        menu_keys=("role_menus",),
    ),
    SchemaGate(
        "ux_help",
        java_files=(
            "service/HelpStore.java",
            "controller/HelpController.java",
        ),
        vue_files=(
            "views/Help.vue",
            "views/admin/HelpAdmin.vue",
        ),
        types=("HelpStore",),
        router_paths=("help",),
        menu_keys=("help", "help_admin"),
    ),
    SchemaGate(
        "ux_files",
        java_files=("controller/FileController.java",),
        vue_files=("views/admin/FilesAdmin.vue",),
        types=(),
        router_paths=("files",),
        menu_keys=("files",),
    ),
    SchemaGate(
        "ux_commission",
        java_files=(
            "service/CommissionStore.java",
            "controller/CommissionController.java",
        ),
        vue_files=("views/admin/CommissionAdmin.vue",),
        types=("CommissionStore",),
        router_paths=("commissions",),
        menu_keys=("commissions",),
    ),
)

# 兼容旧测试 / 外部引用
_PARKING_PASS_JAVA_RELS = _SCHEMA_GATES[0].java_files
_PARKING_PASS_VUE_RELS = _SCHEMA_GATES[0].vue_files


def _parking_pass_wanted(spec: dict[str, Any]) -> bool:
    return _schema_gate_wanted(_SCHEMA_GATES[0], spec)


def _scrub_schema_gate_java(text: str, gate: SchemaGate) -> str:
    for tname in gate.types:
        for meth in gate.bool_methods:
            text = _replace_type_calls(text, tname, meth, "false")
        text = _strip_type_usages(text, tname)
    # 调用被掏空后残留的空 try/catch
    text = re.sub(
        r"try\s*\{\s*\}\s*catch\s*\([^)]*\)\s*\{\s*\}",
        "",
        text,
    )
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def _prune_schema_gate(
    dest: Path,
    gate: SchemaGate,
    *,
    java_root: Path | None,
    fe: Path | None,
    deleted: list[str],
) -> None:
    """未开 schema/thicken 开关：删对应 Store/页，并抹掉残留引用。"""
    if java_root:
        for rel in gate.java_files:
            p = java_root / rel
            if p.is_file():
                remove_tree_reliable(p)
                deleted.append(f"java:{rel}")
        needles = set(gate.types) | set(gate.router_paths)
        for java in java_root.rglob("*.java"):
            raw = java.read_text(encoding="utf-8")
            if not any(n and n in raw for n in needles):
                continue
            if not any(t in raw for t in gate.types):
                continue
            new = _scrub_schema_gate_java(raw, gate)
            if new != raw:
                java.write_text(new, encoding="utf-8")
                deleted.append(f"scrub:{java.name}.{gate.id}")
    if fe:
        vue_killed: set[str] = set()
        for rel in gate.vue_files:
            rel_n = rel.replace("\\", "/")
            p = fe / rel_n
            if p.is_file():
                remove_tree_reliable(p)
                deleted.append(f"vue:{rel_n}")
            vue_killed.add(rel_n)
        router = fe / "router" / "index.js"
        if router.is_file() and (vue_killed or gate.router_paths or gate.schema_if_attrs):
            rt = router.read_text(encoding="utf-8")
            # 先按花括号删 getSchema().xxx 整块，再掏 import，避免留半截括号
            nt = rt
            for attr in gate.schema_if_attrs:
                nt = _remove_getschema_if_blocks(nt, attr)
            nt = _scrub_router_vue_imports(nt, vue_killed) if vue_killed else nt
            for path in gate.router_paths:
                nt = re.sub(
                    rf"\{{[^{{}}]*path:\s*['\"]{re.escape(path)}['\"][^{{}}]*\}}\s*,?",
                    "",
                    nt,
                )
            nt = _cleanup_router_holes(nt)
            # 友情链接 enricher：未开则改成透传，避免 splice 空参
            if gate.id == "friend_links":
                nt2 = re.sub(
                    r"function\s+withBlogFriendLinkRoutes\s*\(\s*baseRoutes\s*\)\s*\{.*?\n\}",
                    _passthrough_enricher("withBlogFriendLinkRoutes").rstrip(),
                    nt,
                    flags=re.S,
                )
                if nt2 != nt:
                    nt = nt2
            if gate.id == "ux_help":
                nt2 = re.sub(
                    r"function\s+withHelpRoutes\s*\(\s*baseRoutes\s*\)\s*\{.*?\n\}",
                    _passthrough_enricher("withHelpRoutes").rstrip(),
                    nt,
                    flags=re.S,
                )
                if nt2 != nt:
                    nt = nt2
            if gate.id == "ux_files":
                nt2 = re.sub(
                    r"function\s+withFileRoutes\s*\(\s*baseRoutes\s*\)\s*\{.*?\n\}",
                    _passthrough_enricher("withFileRoutes").rstrip(),
                    nt,
                    flags=re.S,
                )
                if nt2 != nt:
                    nt = nt2
            if gate.id == "ux_commission":
                nt2 = re.sub(
                    r"function\s+withCommissionRoutes\s*\(\s*baseRoutes\s*\)\s*\{.*?\n\}",
                    _passthrough_enricher("withCommissionRoutes").rstrip(),
                    nt,
                    flags=re.S,
                )
                if nt2 != nt:
                    nt = nt2
            if nt != rt:
                router.write_text(nt, encoding="utf-8")
                deleted.append(f"scrub:router.{gate.id}")
        if gate.menu_keys:
            routes_util = fe / "utils" / "menuRoutes.js"
            if routes_util.is_file():
                raw = routes_util.read_text(encoding="utf-8")
                new = raw
                for key in gate.menu_keys:
                    new = re.sub(
                        rf"(?m)^\s*{re.escape(key)}\s*:\s*['\"][^'\"]+['\"]\s*,?\s*\n",
                        "",
                        new,
                    )
                if new != raw:
                    routes_util.write_text(new, encoding="utf-8")
                    deleted.append(f"scrub:menuRoutes.{gate.id}")
        if vue_killed:
            _scrub_frontend_killed_refs(fe, vue_killed)


# 学生包注释禁工厂注记（骨架可留；bake 后抹掉）。代码标识符不在此列。
_FACTORY_NOTE_MARKERS = re.compile(
    r"(?:开题|§\s*\d|\bbake\b|工厂|AOCI|aoci|能力岛|扫词|软皮|领域皮|域组|"
    r"门禁|pack_prune|GROUP_PRIMARY|schemaMenus|毕设工厂|说明书腔|"
    r"对标站|本期不做|不在本期|DOM-[A-Z]{2,}|\.md\]|"
    r"domain-group-ui|opening-feature|crosscut-delivery|"
    r"工厂口径|graduate_factory|TEMP_LIVELY|app\.llm|毕设港|只缓解|修工厂|"
    r"学生包|填岛|同真源|为真源|备选真源|双源|编号合同|工程生成|叠层|"
    r"档案/单据|vue-split-batch|基线\s*Vite|"
    r"招聘/房源|市面不摆|一个包|双通道)",
    re.I,
)

# 未开对应能力时，注释里的异域话术也须抹（共享 Store 关岛后仍可能留选座/借阅注记）
_FOREIGN_COMMENT_RULES: tuple[tuple[frozenset[str], re.Pattern[str]], ...] = (
    (
        frozenset({"seat_select"}),
        re.compile(
            r"选座|购票须知|观演须知|观影须知|影院选座|占座释放|cinema\b|SeatStore",
            re.I,
        ),
    ),
    (
        frozenset({"slot_reserve"}),
        re.compile(r"预约须知|号源|挂号须知|SlotBook", re.I),
    ),
)


def _comment_is_factory_note(comment: str) -> bool:
    return bool(_FACTORY_NOTE_MARKERS.search(comment or ""))


def scrub_factory_notes_from_source(text: str) -> str:
    """删除含工厂注记的 //、/* */、<!-- -->；保留其余注释与全部代码。"""
    if not text:
        return text
    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""

        # 字符串：原样拷贝，避免误伤 URL / 正则
        if ch in ("'", '"', "`"):
            quote = ch
            out.append(ch)
            i += 1
            while i < n:
                c = text[i]
                out.append(c)
                if c == "\\" and i + 1 < n:
                    out.append(text[i + 1])
                    i += 2
                    continue
                if c == quote:
                    i += 1
                    break
                i += 1
            continue

        # HTML 注释
        if ch == "<" and text.startswith("<!--", i):
            end = text.find("-->", i + 4)
            if end < 0:
                out.append(text[i:])
                break
            block = text[i : end + 3]
            if not _comment_is_factory_note(block):
                out.append(block)
            i = end + 3
            continue

        # 块注释
        if ch == "/" and nxt == "*":
            end = text.find("*/", i + 2)
            if end < 0:
                out.append(text[i:])
                break
            block = text[i : end + 2]
            if not _comment_is_factory_note(block):
                out.append(block)
            i = end + 2
            continue

        # 行注释
        if ch == "/" and nxt == "/":
            end = text.find("\n", i)
            if end < 0:
                block = text[i:]
                if not _comment_is_factory_note(block):
                    out.append(block)
                break
            block = text[i:end]
            if not _comment_is_factory_note(block):
                out.append(block)
            i = end
            continue

        out.append(ch)
        i += 1
    return "".join(out)


def _scrub_tree_factory_notes(root: Path, suffixes: set[str]) -> list[str]:
    """遍历目录抹工厂注释；返回改写过的相对路径。"""
    if not root or not root.is_dir():
        return []
    touched: list[str] = []
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.lower() not in suffixes:
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        new = scrub_factory_notes_from_source(raw)
        if new != raw:
            path.write_text(new, encoding="utf-8")
            try:
                touched.append(path.relative_to(root).as_posix())
            except ValueError:
                touched.append(path.name)
    return touched


def _frontend_root_note_files(workspace: Path) -> list[Path]:
    """frontend/src 之外仍进包、须抹注记的根级脚本（如 Vite 插件）。"""
    fe_root = Path(workspace) / "frontend"
    if not fe_root.is_dir():
        return []
    out: list[Path] = []
    for name in ("vue-script-setup-src.js",):
        p = fe_root / name
        if p.is_file():
            out.append(p)
    return out


def scrub_factory_notes_in_workspace(workspace: Path) -> list[str]:
    """抹学生包前端/Java 源码里的工厂注记注释；返回 ``fe:…`` / ``java:…`` 路径。

    bake 裁剪末尾会调；「工厂清洗文案」覆写基线 Vue 后也必须再调，
    否则骨架注释（开题/§3/软皮）会重新进包，p3lean 再红。
    """
    workspace = Path(workspace)
    touched: list[str] = []
    fe = _fe_src(workspace)
    if fe:
        for rel in _scrub_tree_factory_notes(fe, {".vue", ".js", ".css", ".ts"}):
            touched.append(f"fe:{rel}")
    for path in _frontend_root_note_files(workspace):
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        new = scrub_factory_notes_from_source(raw)
        if new != raw:
            path.write_text(new, encoding="utf-8")
            touched.append(f"fe:{path.name}")
    java_root = _java_root(workspace)
    if java_root:
        for rel in _scrub_tree_factory_notes(java_root, {".java"}):
            touched.append(f"java:{rel}")
    return touched


def _pack_caps(spec: dict[str, Any] | None) -> set[str]:
    if not isinstance(spec, dict):
        return set()
    return {str(c).strip() for c in (spec.get("capabilities") or []) if str(c).strip()}


def _foreign_comment_patterns(spec: dict[str, Any] | None) -> list[re.Pattern[str]]:
    caps = _pack_caps(spec)
    out: list[re.Pattern[str]] = []
    for need, pat in _FOREIGN_COMMENT_RULES:
        if caps.isdisjoint(need):
            out.append(pat)
    # 非图书域：注释勿留馆员/借阅须知（ticket_flow 农产售后仍可有「单据」）
    domain = str((spec or {}).get("domain") or "").strip().upper()
    if domain and domain not in {"DOM-LIBRARY", "DOM-ARCHIVES"}:
        out.append(re.compile(r"馆员|图书借阅|借阅须知|还书逾期", re.I))
    return out


def _comment_is_foreign_note(comment: str, patterns: list[re.Pattern[str]]) -> bool:
    if not comment or not patterns:
        return False
    return any(p.search(comment) for p in patterns)


def scrub_foreign_domain_comments_from_source(
    text: str, patterns: list[re.Pattern[str]]
) -> str:
    """按能力删异域注释；逻辑同工厂注记抹除，谓词换成异域词。"""
    if not text or not patterns:
        return text

    def hit(block: str) -> bool:
        return _comment_is_foreign_note(block, patterns)

    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        nxt = text[i + 1] if i + 1 < n else ""
        if ch in ("'", '"', "`"):
            quote = ch
            out.append(ch)
            i += 1
            while i < n:
                c = text[i]
                out.append(c)
                if c == "\\" and i + 1 < n:
                    out.append(text[i + 1])
                    i += 2
                    continue
                if c == quote:
                    i += 1
                    break
                i += 1
            continue
        if ch == "<" and text.startswith("<!--", i):
            end = text.find("-->", i + 4)
            if end < 0:
                out.append(text[i:])
                break
            block = text[i : end + 3]
            if not hit(block):
                out.append(block)
            i = end + 3
            continue
        if ch == "/" and nxt == "*":
            end = text.find("*/", i + 2)
            if end < 0:
                out.append(text[i:])
                break
            block = text[i : end + 2]
            if not hit(block):
                out.append(block)
            i = end + 2
            continue
        if ch == "/" and nxt == "/":
            end = text.find("\n", i)
            if end < 0:
                block = text[i:]
                if not hit(block):
                    out.append(block)
                break
            block = text[i:end]
            if not hit(block):
                out.append(block)
            i = end
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def scrub_foreign_domain_comments_in_workspace(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """未开选座等能力时，抹共享源码注释里的异域话术。"""
    patterns = _foreign_comment_patterns(spec)
    if not patterns:
        return []
    workspace = Path(workspace)
    touched: list[str] = []

    def walk(root: Path, suffixes: set[str], prefix: str) -> None:
        if not root or not root.is_dir():
            return
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in suffixes:
                continue
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError:
                continue
            new = scrub_foreign_domain_comments_from_source(raw, patterns)
            if new != raw:
                path.write_text(new, encoding="utf-8")
                try:
                    rel = path.relative_to(root).as_posix()
                except ValueError:
                    rel = path.name
                touched.append(f"{prefix}:{rel}")

    walk(_fe_src(workspace), {".vue", ".js", ".css", ".ts"}, "fe")
    walk(_java_root(workspace), {".java"}, "java")
    return touched


def _pom_artifact_id(workspace: Path) -> str:
    pom = Path(workspace) / "backend" / "pom.xml"
    if not pom.is_file():
        return ""
    try:
        text = pom.read_text(encoding="utf-8")
    except OSError:
        return ""
    # 跳过 parent 的 artifactId，取项目自身（通常在 </parent> 后）
    parts = re.split(r"</parent>", text, maxsplit=1)
    chunk = parts[1] if len(parts) > 1 else text
    m = re.search(r"<artifactId>\s*([A-Za-z0-9._-]+)\s*</artifactId>", chunk)
    return (m.group(1) if m else "").strip()


def _pack_npm_name(workspace: Path, spec: dict[str, Any] | None = None) -> str:
    art = _pom_artifact_id(workspace)
    if art:
        if art.endswith("-app"):
            return art[: -len("-app")] + "-frontend"
        if art.endswith("-backend"):
            return art[: -len("-backend")] + "-frontend"
        return f"{art}-frontend"
    title = str((spec or {}).get("title") or "").strip()
    if title:
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", title).strip("-").lower()
        if slug:
            return f"{slug[:32]}-frontend"
    return "student-frontend"


def _pack_ai_open_event(workspace: Path, spec: dict[str, Any] | None = None) -> str:
    art = _pom_artifact_id(workspace)
    stem = art[: -len("-app")] if art.endswith("-app") else (art or "app")
    stem = re.sub(r"[^a-zA-Z0-9-]+", "-", stem).strip("-").lower() or "app"
    return f"{stem}-open-ai-assistant"


def scrub_pack_branding(workspace: Path, spec: dict[str, Any] | None = None) -> list[str]:
    """抹骨架通用品牌：thesis-frontend、thesis-open-ai-assistant → 本题 artifact 名。"""
    workspace = Path(workspace)
    touched: list[str] = []
    npm = _pack_npm_name(workspace, spec)
    event = _pack_ai_open_event(workspace, spec)

    for rel in ("frontend/package.json", "frontend/package-lock.json"):
        path = workspace / rel
        if not path.is_file():
            continue
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        new = raw.replace('"name": "thesis-frontend"', f'"name": "{npm}"')
        if new != raw:
            path.write_text(new, encoding="utf-8")
            touched.append(rel)

    fe = _fe_src(workspace)
    if fe and fe.is_dir():
        for path in fe.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in {".vue", ".js", ".ts"}:
                continue
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError:
                continue
            new = raw.replace("thesis-open-ai-assistant", event)
            if new != raw:
                path.write_text(new, encoding="utf-8")
                try:
                    touched.append("fe:" + path.relative_to(fe).as_posix())
                except ValueError:
                    touched.append(f"fe:{path.name}")
    return touched


def scrub_pack_hygiene(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """出包加严：工厂注记 + 异域注释 + 骨架品牌名。"""
    touched = scrub_factory_notes_in_workspace(workspace)
    touched.extend(scrub_foreign_domain_comments_in_workspace(workspace, spec))
    touched.extend(scrub_pack_branding(workspace, spec))
    return touched


def scan_foreign_domain_comment_leaks(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    patterns = _foreign_comment_patterns(spec)
    if not patterns:
        return []
    workspace = Path(workspace)
    hits: list[str] = []

    def walk(root: Path | None, suffixes: set[str], prefix: str) -> None:
        if not root or not root.is_dir():
            return
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in suffixes:
                continue
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError:
                continue
            if scrub_foreign_domain_comments_from_source(raw, patterns) != raw:
                try:
                    rel = path.relative_to(root).as_posix()
                except ValueError:
                    rel = path.name
                hits.append(f"{prefix}:{rel}")

    walk(_fe_src(workspace), {".vue", ".js", ".css", ".ts"}, "fe")
    walk(_java_root(workspace), {".java"}, "java")
    return sorted(set(hits))


def scan_pack_branding_leaks(workspace: Path) -> list[str]:
    """骨架通用品牌残留：npm 名 thesis-frontend、事件名 thesis-open-ai-assistant。

    不含 Java 包名 ``com.thesis``（基线交付身份，改包名另有通道）。
    """
    workspace = Path(workspace)
    hits: list[str] = []
    for rel in ("frontend/package.json", "frontend/package-lock.json"):
        path = workspace / rel
        if path.is_file():
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError:
                continue
            if '"name": "thesis-frontend"' in raw:
                hits.append(rel)
    fe = _fe_src(workspace)
    if fe and fe.is_dir():
        for path in fe.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in {".vue", ".js", ".ts"}:
                continue
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError:
                continue
            if "thesis-open-ai-assistant" in raw:
                try:
                    hits.append("fe:" + path.relative_to(fe).as_posix())
                except ValueError:
                    hits.append(f"fe:{path.name}")
    return sorted(set(hits))


def _prune_portal_side_rail(
    fe: Path, spec: dict[str, Any], deleted: list[str], vue_killed: set[str]
) -> None:
    """非 marketplace：裁掉淘宝式右侧栏组件（开题/软皮未要则不进学生包）。"""
    if not fe or not fe.is_dir():
        return
    nav = str(spec.get("shell_nav_style") or "").strip().lower()
    if nav == "marketplace":
        return
    rel = "components/PortalSideRail.vue"
    rail = fe / rel
    if rail.is_file():
        remove_tree_reliable(rail)
        deleted.append(f"vue:{rel}")
        vue_killed.add(rel)
        _scrub_frontend_killed_refs(fe, {rel})


def prune_shell_chrome_in_workspace(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """按软皮裁壳件（非 marketplace 去 PortalSideRail）。清洗文案须调，勿只靠 bake。

    ``shell_nav_style`` 缺省时按域解析（医院等非 SHOP → storefront）。
    """
    workspace = Path(workspace)
    if spec is None:
        sp = workspace / "spec.json"
        if sp.is_file():
            import json

            spec = json.loads(sp.read_text(encoding="utf-8"))
        else:
            spec = {}
    assert isinstance(spec, dict)
    spec = dict(spec)
    nav = str(spec.get("shell_nav_style") or "").strip().lower()
    if not nav:
        try:
            from app.bake.shell_face import resolve_shell_nav_style

            nav = resolve_shell_nav_style(
                str(spec.get("domain") or ""),
                str(spec.get("title") or ""),
                "",
                None,
            )
            spec["shell_nav_style"] = nav
        except Exception:  # noqa: BLE001
            pass
    fe = _fe_src(workspace)
    deleted: list[str] = []
    vue_killed: set[str] = set()
    _prune_portal_side_rail(fe, spec, deleted, vue_killed)
    return deleted


def scrub_pack_surfaces(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """详情脸 / 账户脸 / 注记卫生 / 死依赖 / 行业肤。

    layout_heal / import heal 回拷基线后必须再跑，否则 accountFace 全脸、
    themes 堆肤、详情 seatOn 死分支会重新进盘。
    """
    workspace = Path(workspace)
    if spec is None:
        sp = workspace / "spec.json"
        if sp.is_file():
            import json

            spec = json.loads(sp.read_text(encoding="utf-8"))
        else:
            spec = {}
    assert isinstance(spec, dict)
    notes: list[str] = []
    caps = _caps(spec)
    fe = _fe_src(workspace)

    if fe:
        from app.bake.archive_detail_prune import (
            prune_archive_item_detail_in_fe,
            resolve_archive_detail_face,
        )

        detail_rel = prune_archive_item_detail_in_fe(fe, caps)
        if detail_rel:
            notes.append(
                f"scrub:ArchiveItemDetail.{resolve_archive_detail_face(caps)}"
            )

        from app.bake.account_face_prune import prune_account_face_in_workspace

        notes.extend(prune_account_face_in_workspace(workspace, spec))

    notes.extend(scrub_pack_hygiene(workspace, spec))

    from app.bake.pack_deps import scrub_student_pack_deps

    notes.extend(scrub_student_pack_deps(workspace, spec))

    from app.bake.pack_themes import scrub_pack_themes

    notes.extend(scrub_pack_themes(workspace, spec))

    # AppPolicy / DomainRuntimeBinder：只留本题常量与挂载字段（老师翻 ZIP 问穿）
    from app.bake.policy_lean import lean_policy_surface

    notes.extend(lean_policy_surface(workspace, spec))
    return notes


def heal_student_pack_before_gates(
    workspace: Path, spec: dict[str, Any] | None = None
) -> dict[str, Any]:
    """仅按 capabilities 重裁（含末尾 scrub_pack_surfaces）。

    若刚跑过 / 还要跑 layout_heal 或基线回拷伴文件，请用
    ``close_student_pack_before_gates``（剪 → 回拷伴 → 再 scrub），
    禁止在宿主里手写 layout_heal + scrub 顺序。
    """
    return prune_student_pack(workspace, spec)


def reseal_student_pack_after_baseline_heal(
    workspace: Path, spec: dict[str, Any] | None = None
) -> dict[str, Any]:
    """基线伴文件回拷之后的唯一收口：layout heal → import heal → 表面 scrub。

    layout_heal 会把 accountFace / 布局 CSS 等整份拷回；必须再瘦，否则 p3lean 红。
    bake / jobs / delivery_review 禁止各自拼这三步。
    """
    workspace = Path(workspace)
    from app.bake.layout_heal import heal_layout_companions_from_baseline

    layout_healed = heal_layout_companions_from_baseline(workspace)
    import_healed = heal_missing_frontend_imports_from_baseline(workspace)
    surface_notes = scrub_pack_surfaces(workspace, spec)
    return {
        "layout_healed": list(layout_healed or []),
        "import_healed": list(import_healed or []),
        "surface_notes": list(surface_notes or []),
    }


def close_student_pack_before_gates(
    workspace: Path, spec: dict[str, Any] | None = None
) -> dict[str, Any]:
    """评 p3lean / 门禁前的唯一写盘收口：整包 prune + 基线伴回拷后再 scrub。

    填岛后、Fix Agent 后、质检验圈、学生文案清洗后，都应走本入口，
    而不是只 prune 或只 layout_heal。
    """
    prune_stats = prune_student_pack(workspace, spec)
    reseal = reseal_student_pack_after_baseline_heal(workspace, spec)
    # reseal 的 lean 会整文件重写 DomainRuntimeBinder，必须在那之后再抹断 Store
    java_root = _java_root(Path(workspace))
    if java_root:
        for rel in _rewire_absent_store_refs(java_root):
            reseal.setdefault("surface_notes", []).append(f"rewire-store:{rel}")
    from app.bake.portal_banners import restamp_gov_portal_captions

    for rel in restamp_gov_portal_captions(Path(workspace), spec):
        reseal.setdefault("surface_notes", []).append(f"portal-caption:{rel}")
    out = dict(prune_stats)
    out["reseal"] = reseal
    # 表面再剪记入 deleted，便于日志
    extra = list(reseal.get("surface_notes") or [])
    deleted = list(out.get("deleted") or [])
    deleted.extend(extra)
    out["deleted"] = deleted
    out["deleted_count"] = len(deleted)
    return out


def prune_student_pack(dest: Path, spec: dict[str, Any] | None = None) -> dict[str, Any]:
    """按 spec 裁剪工作区；返回统计。可对已有工作区幂等重跑。"""
    dest = Path(dest)
    if spec is None:
        sp = dest / "spec.json"
        if sp.is_file():
            import json

            spec = json.loads(sp.read_text(encoding="utf-8"))
        else:
            spec = {}
    assert isinstance(spec, dict)
    caps = _caps(spec)
    domain = _domain(spec)
    java_root = _java_root(dest)
    fe = _fe_src(dest)
    deleted: list[str] = []
    stripped_types: list[str] = []
    enrichers_to_kill: set[str] = set()
    vue_killed: set[str] = set()
    notes_scrubbed: list[str] = []

    for island in _ISLANDS:
        if _should_keep(island, caps, domain):
            continue
        # special: parcel enricher shared — only kill routes file refs if BOTH parcel caps off
        if island.id == "parcel_shelf" and ("parcel_ship" in caps):
            # still delete shelf store but keep enricher for ship
            pass
        if island.id == "parcel_ship" and ("parcel_shelf" in caps):
            pass
        if island.id in ("parcel_shelf", "parcel_ship"):
            if "parcel_shelf" not in caps and "parcel_ship" not in caps:
                enrichers_to_kill.update(island.router_enrichers)
        elif island.id in ("occupy_span", "material_check", "balance_ledger", "lost_clue"):
            # shared withBorrowThickenRoutes — only kill if all related caps off
            related = {"occupy_span", "material_check", "balance_ledger", "lost_clue", "borrow_credit"}
            if not (related & caps):
                enrichers_to_kill.update(island.router_enrichers)
        else:
            enrichers_to_kill.update(island.router_enrichers)

        if java_root:
            for rel in island.java_files:
                if rel.endswith(".vue"):
                    continue
                if _is_workbench_keep(rel, kind="java"):
                    continue
                p = java_root / rel
                if p.is_file():
                    remove_tree_reliable(p)
                    deleted.append(f"java:{rel}")
        if fe:
            for rel in island.vue_files:
                rel_n = rel.replace("\\", "/")
                if _is_workbench_keep(rel_n, kind="vue"):
                    continue
                vue_killed.add(rel_n)
                p = fe / rel
                if p.is_file():
                    remove_tree_reliable(p)
                    deleted.append(f"vue:{rel}")
        stripped_types.extend(island.types)

    # strip usages from remaining java
    if java_root and stripped_types:
        for java in java_root.rglob("*.java"):
            raw = java.read_text(encoding="utf-8")
            new = raw
            for tname in stripped_types:
                if tname in new:
                    new = _strip_type_usages(new, tname)
            if new != raw:
                java.write_text(new, encoding="utf-8")

    # 无 seat_select：OrderStore 里影院卖品方法/调用整段删掉（交源码不能留空壳）
    if java_root and "SeatStore" in set(stripped_types):
        for order in java_root.rglob("OrderStore.java"):
            raw = order.read_text(encoding="utf-8")
            new = _scrub_order_cinema_snacks(raw)
            if new != raw:
                order.write_text(new, encoding="utf-8")
                deleted.append("scrub:OrderStore.cinemaSnacks")

    # router：enricher 置空透传 + 抹掉已删 Vue 的 import 路由项
    if fe:
        router = fe / "router" / "index.js"
        if router.is_file() and (enrichers_to_kill or vue_killed):
            rt = router.read_text(encoding="utf-8")
            nt = _strip_router_enrichers(rt, enrichers_to_kill)
            nt = _scrub_router_vue_imports(nt, vue_killed)
            if nt != rt:
                router.write_text(nt, encoding="utf-8")

        # 布局等残留引用
        _scrub_frontend_killed_refs(fe, vue_killed)

        # 路由不可达的 views/components 再扫一遍（补名单漏网）
        for rel in _sweep_unreachable_frontend(fe):
            deleted.append(f"vue-orphan:{rel}")
            vue_killed.add(rel)
        if vue_killed:
            _scrub_frontend_killed_refs(fe, vue_killed)
            if router.is_file():
                rt = router.read_text(encoding="utf-8")
                nt = _scrub_router_vue_imports(rt, vue_killed)
                if nt != rt:
                    router.write_text(nt, encoding="utf-8")

    # 邀请码：开题未挂则连源码一起裁（禁止只关菜单留空壳页）
    if not _invite_wanted(spec):
        _prune_invite_codes(dest, java_root=java_root, fe=fe, deleted=deleted)

    # schema / thicken 未开：连源码一起裁（各域共用；禁止只关开关留死代码）
    for gate in _SCHEMA_GATES:
        if not _schema_gate_wanted(gate, spec):
            _prune_schema_gate(
                dest, gate, java_root=java_root, fe=fe, deleted=deleted
            )

    # 壳：非市集软皮不带右侧栏源码
    if fe:
        _prune_portal_side_rail(fe, spec, deleted, vue_killed)

    # 工作台常驻：手擦/漏同步把 TicketDashboard 当 ticket 岛删掉时回补
    # （须在 import heal 之前：回补页会再引用 domainSchema/csvDownload 等伴文件）
    workbench_healed = ensure_workbench_keep_from_baseline(dest)
    if workbench_healed:
        deleted.extend(f"heal-workbench:{x}" for x in workbench_healed)

    # 定点同步漏伴文件：存活页已 import 但盘上缺 → 从基线回补
    # （须在详情/账户脸/主题剪之前；heal 后再剪，防回拷胖件）
    import_healed = heal_missing_frontend_imports_from_baseline(dest)
    if import_healed:
        deleted.extend(f"heal:{x}" for x in import_healed)

    # 详情页源码在、路由却被精简漏掉 → 补 /archive/item/:id，禁点进「商品已下架」404
    if fe and ensure_archive_item_detail_route(fe, deleted):
        pass
    # 账户中心页在、路由漏挂 → 补 /account（同会落成商城 404 皮）
    if fe and ensure_account_center_route(fe, deleted):
        pass
    # AI 知识库页在、enricher 空壳或未接线 → 补 /admin/ai-knowledge
    if fe and ensure_ai_assistant_routes(fe, deleted):
        pass
    # 有页却空壳 / 接线却空壳：整类收口，勿等下一条 404 截图
    if fe and heal_page_present_stub_enrichers(dest, deleted):
        pass
    if fe and unwire_passthrough_enrichers(fe, deleted):
        pass


    # 收藏/足迹/购物车 FE↔BE 传参风格拧了 → 统一回写（防 POST method not supported）
    from app.bake.api_style import heal_api_style_alignment

    api_healed = heal_api_style_alignment(dest, spec)
    if api_healed:
        deleted.extend(f"heal-api-style:{x}" for x in api_healed)

    # 表面瘦身：详情脸 / 账户脸 / 注记 / 死依赖 / 行业肤
    surface_notes = scrub_pack_surfaces(dest, spec)
    deleted.extend(surface_notes)
    # 注记卫生路径记入 notes_scrubbed（与历史字段兼容）
    for n in surface_notes:
        if n.startswith("fe:") or n.startswith("java:") or "brand" in n:
            notes_scrubbed.append(n)

    # 基线整份覆写 AiBizContext 后，岛名单 strip 已跑过也仍会 javac 红
    if java_root:
        for rel in _rewire_absent_store_refs(java_root):
            deleted.append(f"rewire-store:{rel}")

    return {
        "domain": domain,
        "capabilities": sorted(caps),
        "deleted": deleted,
        "stripped_types": sorted(set(stripped_types)),
        "router_enrichers_cleared": sorted(enrichers_to_kill),
        "deleted_count": len(deleted),
        "notes_scrubbed": notes_scrubbed,
        "notes_scrubbed_count": len(notes_scrubbed),
    }


def scan_forbidden_island_files(
    dest: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """扫描学生包：未挂岛却仍存在的 Java/Vue 路径（门禁用）。"""
    dest = Path(dest)
    if spec is None:
        sp = dest / "spec.json"
        if sp.is_file():
            import json

            spec = json.loads(sp.read_text(encoding="utf-8"))
        else:
            spec = {}
    assert isinstance(spec, dict)
    caps = _caps(spec)
    domain = _domain(spec)
    java_root = _java_root(dest)
    fe = _fe_src(dest)
    hits: list[str] = []

    for island in _ISLANDS:
        if _should_keep(island, caps, domain):
            continue
        if java_root:
            for rel in island.java_files:
                if rel.endswith(".vue"):
                    continue
                if _is_workbench_keep(rel, kind="java"):
                    continue
                if (java_root / rel).is_file():
                    hits.append(f"java:{rel}")
            for tname in island.types:
                for p in java_root.rglob(f"{tname}.java"):
                    rel_hit = p.relative_to(java_root).as_posix()
                    if _is_workbench_keep(rel_hit, kind="java"):
                        continue
                    hits.append(f"java:{rel_hit}")
        if fe:
            for rel in island.vue_files:
                rel_n = rel.replace("\\", "/")
                if _is_workbench_keep(rel_n, kind="vue"):
                    continue
                if (fe / rel_n).is_file():
                    hits.append(f"vue:{rel_n}")
    if not _invite_wanted(spec):
        if java_root:
            for rel in _INVITE_JAVA_RELS:
                if (java_root / rel).is_file():
                    hits.append(f"java:{rel}")
        if fe:
            for rel in _INVITE_VUE_RELS:
                rel_n = rel.replace("\\", "/")
                if (fe / rel_n).is_file():
                    hits.append(f"vue:{rel_n}")
    for gate in _SCHEMA_GATES:
        if _schema_gate_wanted(gate, spec):
            continue
        if java_root:
            for rel in gate.java_files:
                if (java_root / rel).is_file():
                    hits.append(f"java:{rel}")
        if fe:
            for rel in gate.vue_files:
                rel_n = rel.replace("\\", "/")
                if (fe / rel_n).is_file():
                    hits.append(f"vue:{rel_n}")
    return sorted(set(hits))


def scan_factory_notes_leaks(workspace: Path) -> list[str]:
    """学生包源码注释里仍含工厂注记 → 路径列表（ZIP 最终确认用）。"""
    workspace = Path(workspace)
    hits: list[str] = []
    fe = _fe_src(workspace)
    java_root = _java_root(workspace)
    scans: list[tuple[str, Path, set[str]]] = []
    if fe and fe.is_dir():
        scans.append(("fe", fe, {".vue", ".js", ".css", ".ts"}))
    if java_root and java_root.is_dir():
        scans.append(("java", java_root, {".java"}))
    for prefix, root, suffixes in scans:
        for path in root.rglob("*"):
            if not path.is_file() or path.suffix.lower() not in suffixes:
                continue
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError:
                continue
            if scrub_factory_notes_from_source(raw) != raw:
                try:
                    rel = path.relative_to(root).as_posix()
                except ValueError:
                    rel = path.name
                hits.append(f"{prefix}:{rel}")
    for path in _frontend_root_note_files(workspace):
        try:
            raw = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if scrub_factory_notes_from_source(raw) != raw:
            hits.append(f"fe:{path.name}")
    return sorted(set(hits))


def scan_shell_chrome_leaks(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """壳件与软皮不符：如非 marketplace 仍带 PortalSideRail。"""
    workspace = Path(workspace)
    if spec is None:
        sp = workspace / "spec.json"
        if sp.is_file():
            import json

            spec = json.loads(sp.read_text(encoding="utf-8"))
        else:
            spec = {}
    assert isinstance(spec, dict)
    hits: list[str] = []
    fe = _fe_src(workspace)
    if not fe:
        return hits
    nav = str(spec.get("shell_nav_style") or "").strip().lower()
    rail = fe / "components" / "PortalSideRail.vue"
    if nav != "marketplace" and rail.is_file():
        hits.append("vue:components/PortalSideRail.vue")
    return hits


def evaluate_pack_lean_gate(
    workspace: Path, spec: dict[str, Any] | None = None
) -> dict[str, Any]:
    """p3lean：未挂岛无残留 + 无工厂注记 + 无异域注释 + 无骨架品牌残留 + 无断引用 + 壳件对齐 + 无死依赖 + 库名/单启动类 + README 无假表 + 详情主脸无异域 + 账户脸无异域 + 无异域行业肤 + AppPolicy/Binder 策略面。"""
    from app.bake.account_face_prune import scan_account_face_leaks_in_workspace
    from app.bake.archive_detail_prune import scan_archive_detail_leaks_in_workspace
    from app.bake.pack_deps import (
        scan_dead_declared_deps,
        scan_delivery_identity_issues,
        scan_readme_schema_phantoms,
    )
    from app.bake.api_style import scan_api_style_fe_be_mismatch
    from app.bake.pack_themes import scan_foreign_theme_leaks
    from app.bake.policy_lean import scan_policy_lean_leaks

    hits = scan_forbidden_island_files(workspace, spec)
    notes = scan_factory_notes_leaks(workspace)
    foreign_notes = scan_foreign_domain_comment_leaks(workspace, spec)
    branding = scan_pack_branding_leaks(workspace)
    missing_imports = scan_missing_frontend_imports(workspace)
    chrome = scan_shell_chrome_leaks(workspace, spec)
    dead = scan_dead_declared_deps(workspace, spec)
    identity = scan_delivery_identity_issues(workspace)
    phantoms = scan_readme_schema_phantoms(workspace)
    detail_face = scan_archive_detail_leaks_in_workspace(workspace, spec)
    account_face = scan_account_face_leaks_in_workspace(workspace, spec)
    themes = scan_foreign_theme_leaks(workspace, spec)
    api_style = scan_api_style_fe_be_mismatch(workspace)
    archive_price = scan_archive_price_filter_fe_be_mismatch(workspace)
    policy_lean = scan_policy_lean_leaks(workspace, spec)
    dangling_stores = scan_dangling_java_store_refs(workspace)
    ok = (
        not hits
        and not notes
        and not foreign_notes
        and not branding
        and not missing_imports
        and not chrome
        and not dead
        and not identity
        and not phantoms
        and not detail_face
        and not account_face
        and not themes
        and not api_style
        and not archive_price
        and not policy_lean
        and not dangling_stores
    )
    def _count(label: str, items: list[str]) -> None:
        """列表摘要只报件数；完整路径只进 detail，由「查看全文」弹层列。"""
        if items:
            parts.append(f"{label} {len(items)} 处")

    parts: list[str] = []
    _count("未挂岛残留", hits)
    _count("工厂注记", notes)
    _count("异域注释", foreign_notes)
    _count("骨架品牌残留", branding)
    _count("前端断引用", missing_imports)
    _count("壳件不符", chrome)
    _count("死依赖", dead)
    _count("交付身份", identity)
    _count("README 假表/列", phantoms)
    _count("详情异域残留", detail_face)
    _count("账户脸异域残留", account_face)
    if themes:
        missing = [t for t in themes if str(t).startswith("theme_missing")]
        foreign = [t for t in themes if t not in missing]
        _count("本题行业肤缺失", missing)
        _count("异域行业肤", foreign)
    _count("接口风格拧了", api_style)
    _count("档案价筛前后端拧了", archive_price)
    _count("策略面异域/死字段", policy_lean)
    _count("Java 断 Store", dangling_stores)
    desc = "；".join(parts) if parts else "交付包洁净"
    return {
        "ok": ok,
        "label": "交付包洁净检查",
        "desc": desc,
        "detail": {
            "forbidden": list(hits),
            "factory_notes": list(notes),
            "foreign_domain_comments": list(foreign_notes),
            "branding": list(branding),
            "missing_imports": list(missing_imports),
            "chrome": list(chrome),
            "dead_deps": list(dead),
            "identity": list(identity),
            "readme_phantoms": list(phantoms),
            "archive_detail_face": list(detail_face),
            "account_face": list(account_face),
            "foreign_themes": list(themes),
            "api_style": list(api_style),
            "archive_price": list(archive_price),
            "policy_lean": list(policy_lean),
            "dangling_stores": list(dangling_stores),
            "count": len(hits)
            + len(notes)
            + len(foreign_notes)
            + len(branding)
            + len(missing_imports)
            + len(chrome)
            + len(dead)
            + len(identity)
            + len(phantoms)
            + len(detail_face)
            + len(account_face)
            + len(themes)
            + len(api_style)
            + len(archive_price)
            + len(policy_lean)
            + len(dangling_stores),
        },
    }
