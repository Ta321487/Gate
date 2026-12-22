"""出包能力岛表：Island 登记、工作台豁免、invite 条件。

从 pack_prune 拆出；lean / prune 编排共用，禁止回指 pack_prune。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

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



