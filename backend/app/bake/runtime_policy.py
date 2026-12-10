# -*- coding: utf-8 -*-
"""非单据业务参数与能力开关 → 交付包内 Java 策略类（bake 生成，不再写对应 thesis.*）。

与 ``ticket_policy.TicketPolicy`` 分工写死：
- TicketPolicy：单据主流程 / 借阅罚金 / SLA / 续借信用 / 匹配文案 / ticket-* 开关；
- AppPolicy：档案表位、下拉主数据、订单表位、预约表位、数值阈值、非单据能力开关。

``thesis.use-quota`` / 启动期身份键 / 门户访客键 / allow-appoint-from-users 仍留在 yml，
不得产成 AppPolicy 常量（见 ``KEEP_YML_KEYS``）。

``FIELDS`` + ``FLAG_KEYS`` 是唯一真源：骨架 ``AppPolicy.java`` 与 bake 生成物都由它渲染。
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

# ---------------------------------------------------------------- 常量与位置
POLICY_CLASS = "AppPolicy"
POLICY_PACKAGE = "com.thesis.config"
POLICY_REL = Path("backend/src/main/java/com/thesis/config") / f"{POLICY_CLASS}.java"

#: 必须留在 yml 的键（启动期 / 门户 / 门禁 / 与订单共用），不得下沉
KEEP_YML_KEYS: tuple[str, ...] = (
    "title",
    "register-role",
    "password-hash",
    "portal-guest-browse",
    "guest-teaser-limit",
    "allow-appoint-from-users",
    "use-quota",
    # AI 助手润色：交付默认关，与 DEEPSEEK_API_KEY 解耦
    "ai-reply-polish",
)

# (yml 键, Java 常量, Java 类型, 默认字面量, binder 字段名, 渲染分组)
FIELDS: tuple[tuple[str, str, str, str, str, str], ...] = (
    # ---------- 档案 / 订单 / 预约表位 ----------
    ("archive-category-table", "ARCHIVE_CATEGORY_TABLE", "String", '"category"', "archiveCategoryTable", "table"),
    ("archive-item-table", "ARCHIVE_ITEM_TABLE", "String", '"book"', "archiveItemTable", "table"),
    ("archive-tag-table", "ARCHIVE_TAG_TABLE", "String", '""', "archiveTagTable", "table"),
    ("archive-item-tag-table", "ARCHIVE_ITEM_TAG_TABLE", "String", '""', "archiveItemTagTable", "table"),
    ("order-cart-table", "ORDER_CART_TABLE", "String", '""', "orderCartTable", "table"),
    ("order-table", "ORDER_TABLE", "String", '""', "orderTable", "table"),
    ("order-line-table", "ORDER_LINE_TABLE", "String", '""', "orderLineTable", "table"),
    ("slot-table", "SLOT_TABLE", "String", '""', "slotTable", "table"),
    ("reservation-table", "RESERVATION_TABLE", "String", '""', "reservationTable", "table"),
    ("lookup-site-table", "LOOKUP_SITE_TABLE", "String", '""', "lookupSiteTable", "table"),
    ("lookup-unit-table", "LOOKUP_UNIT_TABLE", "String", '""', "lookupUnitTable", "table"),
    ("lookup-type-table", "LOOKUP_TYPE_TABLE", "String", '""', "lookupTypeTable", "table"),
    # ---------- 下拉展示标签 ----------
    ("lookup-site-label", "LOOKUP_SITE_LABEL", "String", '"楼栋"', "lookupSiteLabel", "label"),
    ("lookup-unit-label", "LOOKUP_UNIT_LABEL", "String", '"房间"', "lookupUnitLabel", "label"),
    ("lookup-unit-capacity-label", "LOOKUP_UNIT_CAPACITY_LABEL", "String", '"容量"', "lookupUnitCapacityLabel", "label"),
    ("lookup-type-label", "LOOKUP_TYPE_LABEL", "String", '"类型"', "lookupTypeLabel", "label"),
    # ---------- 数值阈值 ----------
    ("stock-warn-below", "STOCK_WARN_BELOW", "int", "10", "stockWarnBelow", "numeric"),
    ("points-earn-per-yuan", "POINTS_EARN_PER_YUAN", "int", "1", "pointsEarnPerYuan", "numeric"),
    ("cancel-free-hours", "CANCEL_FREE_HOURS", "int", "0", "cancelFreeHours", "numeric"),
    ("reschedule-max-times", "RESCHEDULE_MAX_TIMES", "int", "0", "rescheduleMaxTimes", "numeric"),
    ("remind-ahead-minutes", "REMIND_AHEAD_MINUTES", "int", "0", "remindAheadMinutes", "numeric"),
    ("no-show-limit", "NO_SHOW_LIMIT", "int", "0", "noShowLimit", "numeric"),
    ("late-grace-minutes", "LATE_GRACE_MINUTES", "int", "15", "lateGraceMinutes", "numeric"),
    (
        "hospital-cancel-cutoff-minutes",
        "HOSPITAL_CANCEL_CUTOFF_MINUTES",
        "int",
        "0",
        "hospitalCancelCutoffMinutes",
        "numeric",
    ),
    (
        "hospital-id-limit-per-day",
        "HOSPITAL_ID_LIMIT_PER_DAY",
        "int",
        "0",
        "hospitalIdLimitPerDay",
        "numeric",
    ),
    (
        "forum-daily-post-limit",
        "FORUM_DAILY_POST_LIMIT",
        "int",
        "0",
        "forumDailyPostLimit",
        "numeric",
    ),
    (
        "doclib-daily-download-limit",
        "DOCLIB_DAILY_DOWNLOAD_LIMIT",
        "int",
        "0",
        "dailyDownloadLimit",
        "numeric",
    ),
    (
        "essence-points-reward",
        "ESSENCE_POINTS_REWARD",
        "int",
        "0",
        "essencePointsReward",
        "numeric",
    ),
    (
        "points-checkin-amount",
        "POINTS_CHECK_IN_AMOUNT",
        "int",
        "10",
        "pointsCheckInAmount",
        "numeric",
    ),
    (
        "report-handle-days",
        "REPORT_HANDLE_DAYS",
        "int",
        "0",
        "reportHandleDays",
        "numeric",
    ),
    ("parking-hourly-yuan", "PARKING_HOURLY_YUAN", "int", "0", "parkingHourlyYuan", "numeric"),
    ("parking-overtime-yuan", "PARKING_OVERTIME_YUAN", "int", "0", "parkingOvertimeYuan", "numeric"),
    (
        "meeting-min-duration-minutes",
        "MEETING_MIN_DURATION_MINUTES",
        "int",
        "0",
        "meetingMinDurationMinutes",
        "numeric",
    ),
    ("salon-reschedule-fee-yuan", "SALON_RESCHEDULE_FEE_YUAN", "int", "0", "salonRescheduleFeeYuan", "numeric"),
    (
        "hotel-late-checkout-fee-yuan",
        "HOTEL_LATE_CHECKOUT_FEE_YUAN",
        "int",
        "0",
        "hotelLateCheckoutFeeYuan",
        "numeric",
    ),
    (
        "carrent-mileage-over-fee-yuan",
        "CARRENT_MILEAGE_OVER_FEE_YUAN",
        "int",
        "0",
        "carrentMileageOverFeeYuan",
        "numeric",
    ),
    (
        "instrument-overtime-yuan",
        "INSTRUMENT_OVERTIME_YUAN",
        "int",
        "0",
        "instrumentOvertimeYuan",
        "numeric",
    ),
    # ---------- 账号安全阈值（常开默认；禁止 thesis.auth-*）----------
    (
        "auth-lock-max-attempts",
        "AUTH_LOCK_MAX_ATTEMPTS",
        "int",
        "5",
        "authLockMaxAttempts",
        "numeric",
    ),
    (
        "auth-lock-minutes",
        "AUTH_LOCK_MINUTES",
        "int",
        "15",
        "authLockMinutes",
        "numeric",
    ),
    (
        "auth-password-max-days",
        "AUTH_PASSWORD_MAX_DAYS",
        "int",
        "0",
        "authPasswordMaxDays",
        "numeric",
    ),
    (
        "auth-remember-days",
        "AUTH_REMEMBER_DAYS",
        "int",
        "7",
        "authRememberDays",
        "numeric",
    ),
    (
        "auth-password-min-length",
        "AUTH_PASSWORD_MIN_LENGTH",
        "int",
        "6",
        "authPasswordMinLength",
        "numeric",
    ),
    (
        "auth-session-idle-minutes",
        "AUTH_SESSION_IDLE_MINUTES",
        "int",
        "30",
        "authSessionIdleMinutes",
        "numeric",
    ),
    (
        "auth-max-sessions",
        "AUTH_MAX_SESSIONS",
        "int",
        "5",
        "authMaxSessions",
        "numeric",
    ),
    (
        "auth-require-invite",
        "AUTH_REQUIRE_INVITE",
        "int",
        "0",
        "authRequireInvite",
        "numeric",
    ),
    (
        "auth-require-email-activate",
        "AUTH_REQUIRE_EMAIL_ACTIVATE",
        "int",
        "1",
        "authRequireEmailActivate",
        "numeric",
    ),
)

#: 交付包 lean 时仍必须写出的常量（鉴权 / 壳控制器硬引用；缺则 javac 红）。
ALWAYS_EMIT_CONSTS: frozenset[str] = frozenset(
    {
        "AUTH_LOCK_MAX_ATTEMPTS",
        "AUTH_LOCK_MINUTES",
        "AUTH_PASSWORD_MAX_DAYS",
        "AUTH_REMEMBER_DAYS",
        "AUTH_PASSWORD_MIN_LENGTH",
        "AUTH_SESSION_IDLE_MINUTES",
        "AUTH_MAX_SESSIONS",
        "AUTH_REQUIRE_INVITE",
        "AUTH_REQUIRE_EMAIL_ACTIVATE",
        "SENSITIVE_CONFIRM",
        "COMMISSION_ENABLED",
        "SHOP_MARKETPLACE",
    }
)

#: 能力开关：(yml 键, Java 常量)。类型固定 boolean、默认 false；
#: binder 字段名由 yml 键转小驼峰（测试会对骨架做机械校验）。
FLAG_KEYS: tuple[tuple[str, str], ...] = (
    ("archive-soft-delete", "ARCHIVE_SOFT_DELETE"),
    ("archive-user-publish", "ARCHIVE_USER_PUBLISH"),
    ("archive-publish-review", "ARCHIVE_PUBLISH_REVIEW"),
    ("archive-log-enabled", "ARCHIVE_LOG_ENABLED"),
    ("shop-marketplace", "SHOP_MARKETPLACE"),
    ("stock-warn-notify", "STOCK_WARN_NOTIFY"),
    ("stock-io-enabled", "STOCK_IO_ENABLED"),
    ("wallet-enabled", "WALLET_ENABLED"),
    ("points-enabled", "POINTS_ENABLED"),
    ("points-pay-enabled", "POINTS_PAY_ENABLED"),
    ("order-review-enabled", "ORDER_REVIEW_ENABLED"),
    ("favorites-enabled", "FAVORITES_ENABLED"),
    ("material-check-enabled", "MATERIAL_CHECK_ENABLED"),
    ("occupy-span-enabled", "OCCUPY_SPAN_ENABLED"),
    ("seat-select-enabled", "SEAT_SELECT_ENABLED"),
    ("parcel-shelf-enabled", "PARCEL_SHELF_ENABLED"),
    ("claim-proof-enabled", "CLAIM_PROOF_ENABLED"),
    ("lost-clue-enabled", "LOST_CLUE_ENABLED"),
    ("post-mute-enabled", "POST_MUTE_ENABLED"),
    ("content-report-enabled", "CONTENT_REPORT_ENABLED"),
    ("content-sensitive-filter", "CONTENT_SENSITIVE_FILTER"),
    ("content-mention-notify", "CONTENT_MENTION_NOTIFY"),
    ("content-category-follow", "CONTENT_CATEGORY_FOLLOW"),
    ("content-comment-author-notify", "CONTENT_COMMENT_AUTHOR_NOTIFY"),
    ("content-friend-links", "CONTENT_FRIEND_LINKS"),
    ("content-play-progress", "CONTENT_PLAY_PROGRESS"),
    ("content-media-episode", "CONTENT_MEDIA_EPISODE"),
    ("content-share-code", "CONTENT_SHARE_CODE"),
    ("content-favorite-group", "CONTENT_FAVORITE_GROUP"),
    ("content-doclib-chapter", "CONTENT_DOCLIB_CHAPTER"),
    ("content-doclib-feedback", "CONTENT_DOCLIB_FEEDBACK"),
    ("content-doclib-tag-cloud", "CONTENT_DOCLIB_TAG_CLOUD"),
    ("content-doclib-download-gate", "CONTENT_DOCLIB_DOWNLOAD_GATE"),
    ("content-doclib-points-download", "CONTENT_DOCLIB_POINTS_DOWNLOAD"),
    ("content-essence-points-reward", "CONTENT_ESSENCE_POINTS_REWARD"),
    ("points-checkin-enabled", "POINTS_CHECK_IN_ENABLED"),
    ("content-report-reason-dict", "CONTENT_REPORT_REASON_DICT"),
    ("content-comment-report", "CONTENT_COMMENT_REPORT"),
    ("content-followers-only-comment", "CONTENT_FOLLOWERS_ONLY_COMMENT"),
    ("content-publish-approve-notify", "CONTENT_PUBLISH_APPROVE_NOTIFY"),
    ("dm-shop-cs", "DM_SHOP_CS"),
    ("e-sign-enabled", "E_SIGN_ENABLED"),
    ("exam-enabled", "EXAM_ENABLED"),
    ("doclib-enabled", "DOCLIB_ENABLED"),
    ("survey-enabled", "SURVEY_ENABLED"),
    ("vote-enabled", "VOTE_ENABLED"),
    ("timebank-enabled", "TIMEBANK_ENABLED"),
    ("timebank-redeem-on-approve", "TIMEBANK_REDEEM_ON_APPROVE"),
    ("grade-scores-enabled", "GRADE_SCORES_ENABLED"),
    ("balance-ledger-enabled", "BALANCE_LEDGER_ENABLED"),
    ("balance-ledger-debit-on-approve", "BALANCE_LEDGER_DEBIT_ON_APPROVE"),
    ("slot-require-remark", "SLOT_REQUIRE_REMARK"),
    ("slot-require-confirm", "SLOT_REQUIRE_CONFIRM"),
    ("slot-allow-rating", "SLOT_ALLOW_RATING"),
    ("reserve-blacklist-enabled", "RESERVE_BLACKLIST_ENABLED"),
    ("hospital-waitlist-enabled", "HOSPITAL_WAITLIST_ENABLED"),
    ("patient-profile-enabled", "PATIENT_PROFILE_ENABLED"),
    ("parking-pass-enabled", "PARKING_PASS_ENABLED"),
    ("meeting-minutes-required", "MEETING_MINUTES_REQUIRED"),
    ("hotel-notice-required", "HOTEL_NOTICE_REQUIRED"),
    ("instrument-training-required", "INSTRUMENT_TRAINING_REQUIRED"),
    ("sensitive-confirm", "SENSITIVE_CONFIRM"),
    ("commission-enabled", "COMMISSION_ENABLED"),
)


def _yml_to_field(yml_key: str) -> str:
    """yml 键 → binder 小驼峰（archive-soft-delete → archiveSoftDelete）。"""
    parts = yml_key.split("-")
    return parts[0] + "".join(p[:1].upper() + p[1:] for p in parts[1:])


def all_fields() -> tuple[tuple[str, str, str, str, str, str], ...]:
    """全表：(yml 键, Java 常量, 类型, 默认字面量, binder 字段, 分组)。"""
    flags = tuple(
        (key, const, "boolean", "false", _yml_to_field(key), "flag")
        for key, const in FLAG_KEYS
    )
    return FIELDS + flags


FIELD_BY_KEY: dict[str, tuple[str, str, str, str, str, str]] = {f[0]: f for f in all_fields()}
CONST_BY_KEY: dict[str, str] = {f[0]: f[1] for f in all_fields()}
FIELD_BY_FIELD: dict[str, tuple[str, str, str, str, str, str]] = {f[4]: f for f in all_fields()}

#: AppPolicy 下沉的全部 yml 键（验收差分用）
SINK_YML_KEYS: tuple[str, ...] = tuple(f[0] for f in all_fields())


def _int_or(raw: Any, default: int) -> int:
    try:
        return int(raw or default)
    except (TypeError, ValueError):
        return default


def _clamp(n: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, n))


def _runtime_context(domain: str, spec: dict[str, Any]) -> dict[str, Any]:
    """与 _patch_thesis_yml 同源解析 runtime / caps / 实体。"""
    from app.bake.catalog import DOMAINS
    from app.bake.domains import DOMAIN_CAPABILITIES

    # 目录 runtime 作底；spec 只覆盖已写键。残缺 overlay（只写 enable_ticket）
    # 不得冲掉本题条目表。
    catalog_rt = dict((DOMAINS.get(domain) or {}).get("runtime") or {})
    overlay = dict(spec.get("runtime") or {})
    runtime = {**catalog_rt, **overlay}
    caps = set(spec.get("capabilities") or DOMAIN_CAPABILITIES.get(domain) or [])
    schema = spec.get("schema") or {}
    archive_ent = (schema.get("entities") or {}).get("archive") or {}
    return {"runtime": runtime, "caps": caps, "schema": schema, "archive_ent": archive_ent}


#: 域目录 runtime 表位 → AppPolicy 常量。对账只认目录值，不认骨架 book/product。
_CATALOG_TABLE_CONSTS: tuple[tuple[str, str], ...] = (
    ("archive_category_table", "ARCHIVE_CATEGORY_TABLE"),
    ("archive_item_table", "ARCHIVE_ITEM_TABLE"),
    ("archive_tag_table", "ARCHIVE_TAG_TABLE"),
    ("archive_item_tag_table", "ARCHIVE_ITEM_TAG_TABLE"),
    ("order_cart_table", "ORDER_CART_TABLE"),
    ("order_table", "ORDER_TABLE"),
    ("order_line_table", "ORDER_LINE_TABLE"),
    ("slot_table", "SLOT_TABLE"),
    ("reservation_table", "RESERVATION_TABLE"),
)


def catalog_table_consts(domain: str) -> dict[str, str]:
    """本题目录写了的表名。空目录不编造。"""
    from app.bake.catalog import DOMAINS

    rt = (DOMAINS.get(domain) or {}).get("runtime") or {}
    out: dict[str, str] = {}
    for key, const in _CATALOG_TABLE_CONSTS:
        val = rt.get(key)
        if val:
            out[const] = str(val)
    return out


def collect(domain: str, spec: dict[str, Any]) -> dict[str, Any]:
    """按开题收集 AppPolicy 取值（常量 → 值）；未出现者渲染时回落到类内默认值。"""
    ctx = _runtime_context(domain, spec)
    runtime, caps, schema, archive_ent = (
        ctx["runtime"],
        ctx["caps"],
        ctx["schema"],
        ctx["archive_ent"],
    )
    out: dict[str, Any] = {}
    ux = schema.get("uxCrosscut") if isinstance(schema.get("uxCrosscut"), dict) else {}
    if ux.get("confirm"):
        out["SENSITIVE_CONFIRM"] = True
    if ux.get("commission"):
        out["COMMISSION_ENABLED"] = True

    # ---- 档案表位与档案侧开关 ----
    if "archive" in caps:
        cat = runtime.get("archive_category_table") or "category"
        out["ARCHIVE_CATEGORY_TABLE"] = str(cat)
        item = runtime.get("archive_item_table")
        if item:
            out["ARCHIVE_ITEM_TABLE"] = str(item)
        if archive_ent.get("softDelete"):
            out["ARCHIVE_SOFT_DELETE"] = True
        if archive_ent.get("userPublish"):
            out["ARCHIVE_USER_PUBLISH"] = True
        if archive_ent.get("publishReview"):
            out["ARCHIVE_PUBLISH_REVIEW"] = True
        n_forum = _int_or(schema.get("forumDailyPostLimit"), 0)
        if n_forum > 0:
            out["FORUM_DAILY_POST_LIMIT"] = n_forum
        thicken = schema.get("contentThicken") if isinstance(schema.get("contentThicken"), dict) else {}
        if thicken.get("sensitiveWords"):
            out["CONTENT_SENSITIVE_FILTER"] = True
        if thicken.get("mentionNotify"):
            out["CONTENT_MENTION_NOTIFY"] = True
        if thicken.get("categoryFollow"):
            out["CONTENT_CATEGORY_FOLLOW"] = True
        if thicken.get("commentAuthorNotify"):
            out["CONTENT_COMMENT_AUTHOR_NOTIFY"] = True
        if thicken.get("friendLinks"):
            out["CONTENT_FRIEND_LINKS"] = True
        if thicken.get("playProgress"):
            out["CONTENT_PLAY_PROGRESS"] = True
        if thicken.get("episodeList"):
            out["CONTENT_MEDIA_EPISODE"] = True
        if thicken.get("shareCode"):
            out["CONTENT_SHARE_CODE"] = True
        if thicken.get("favoriteGroup") or thicken.get("playlistVisibility"):
            out["CONTENT_FAVORITE_GROUP"] = True
        if thicken.get("docChapter") or thicken.get("docVersion"):
            out["CONTENT_DOCLIB_CHAPTER"] = True
        if thicken.get("docFeedback"):
            out["CONTENT_DOCLIB_FEEDBACK"] = True
        if thicken.get("docTagCloud"):
            out["CONTENT_DOCLIB_TAG_CLOUD"] = True
        if (
            thicken.get("downloadQuota")
            or thicken.get("downloadAudit")
            or thicken.get("downloadRoles")
            or thicken.get("docPreview")
            or thicken.get("watermark")
            or thicken.get("trialRead")
            or thicken.get("downloadLog")
        ):
            out["CONTENT_DOCLIB_DOWNLOAD_GATE"] = True
        n_dl = _int_or(schema.get("dailyDownloadLimit"), 0)
        if n_dl > 0:
            out["DOCLIB_DAILY_DOWNLOAD_LIMIT"] = n_dl
        if thicken.get("docPointsDownload") or thicken.get("docPaidDownload"):
            out["CONTENT_DOCLIB_POINTS_DOWNLOAD"] = True
        if thicken.get("essencePointsReward"):
            out["CONTENT_ESSENCE_POINTS_REWARD"] = True
            n_ess = _int_or(schema.get("essencePointsReward"), 0)
            if n_ess > 0:
                out["ESSENCE_POINTS_REWARD"] = n_ess
        if thicken.get("pointsCheckIn") or schema.get("pointsCheckInEnabled"):
            out["POINTS_CHECK_IN_ENABLED"] = True
            n_ci = _int_or(schema.get("pointsCheckInAmount"), 0)
            if n_ci > 0:
                out["POINTS_CHECK_IN_AMOUNT"] = n_ci
        if thicken.get("reportReasonDict"):
            out["CONTENT_REPORT_REASON_DICT"] = True
        if thicken.get("commentReport"):
            out["CONTENT_COMMENT_REPORT"] = True
        if thicken.get("followersOnlyComment"):
            out["CONTENT_FOLLOWERS_ONLY_COMMENT"] = True
        # I-02：婚恋互关复用 UserFollowStore（同一 FLAG；FE 用 interactThicken.datingUserFollow）
        interact = (
            schema.get("interactThicken")
            if isinstance(schema.get("interactThicken"), dict)
            else {}
        )
        if interact.get("datingUserFollow"):
            out["CONTENT_FOLLOWERS_ONLY_COMMENT"] = True
        if thicken.get("publishApproveNotify"):
            out["CONTENT_PUBLISH_APPROVE_NOTIFY"] = True
        n_report = _int_or(schema.get("reportHandleDays"), 0)
        if n_report > 0:
            out["REPORT_HANDLE_DAYS"] = n_report
        if schema.get("shopMarketplace"):
            out["SHOP_MARKETPLACE"] = True
        if schema.get("stockWarnNotify"):
            out["STOCK_WARN_NOTIFY"] = True
            out["STOCK_WARN_BELOW"] = _clamp(_int_or(schema.get("stockWarnBelow"), 10), 1, 999)
        tag = runtime.get("archive_tag_table")
        item_tag = runtime.get("archive_item_tag_table")
        if tag and item_tag:
            out["ARCHIVE_TAG_TABLE"] = str(tag)
            out["ARCHIVE_ITEM_TAG_TABLE"] = str(item_tag)

    # ---- 下拉主数据 ----
    site = runtime.get("lookup_site_table")
    unit = runtime.get("lookup_unit_table")
    typ = runtime.get("lookup_type_table")
    if site:
        out["LOOKUP_SITE_TABLE"] = str(site)
        out["LOOKUP_SITE_LABEL"] = str(runtime.get("lookup_site_label") or "楼栋")
    if unit:
        out["LOOKUP_UNIT_TABLE"] = str(unit)
        out["LOOKUP_UNIT_LABEL"] = str(runtime.get("lookup_unit_label") or "房间")
        # None 缺省「容量」；显式 "" 表示隐藏（物业/IT）；宿舍写「床位数」
        if "lookup_unit_capacity_label" in runtime:
            cap = runtime.get("lookup_unit_capacity_label")
            out["LOOKUP_UNIT_CAPACITY_LABEL"] = "" if cap is None else str(cap)
    if typ:
        out["LOOKUP_TYPE_TABLE"] = str(typ)
        out["LOOKUP_TYPE_LABEL"] = str(runtime.get("lookup_type_label") or "类型")

    # ---- 购物车 / 订单表位 ----
    if "order_lines" in caps:
        out["ORDER_CART_TABLE"] = str(runtime.get("order_cart_table") or "cart_line")
        out["ORDER_TABLE"] = str(runtime.get("order_table") or "biz_order")
        out["ORDER_LINE_TABLE"] = str(runtime.get("order_line_table") or "order_line")

    # ---- 钱包 / 积分 ----
    loyalty = schema.get("loyalty") or {}
    if "wallet" in caps:
        out["WALLET_ENABLED"] = True
    if "points" in caps:
        out["POINTS_ENABLED"] = True
        pts = loyalty.get("points") if isinstance(loyalty.get("points"), dict) else {}
        epy = _int_or(pts.get("earnPerYuan"), 1)
        if epy > 0:
            out["POINTS_EARN_PER_YUAN"] = epy
        if pts.get("payEnabled"):
            out["POINTS_PAY_ENABLED"] = True

    # ---- 能力开关（caps / 域特判）----
    from app.bake.features.order_extras import domain_wants_order_review

    if domain_wants_order_review(domain, caps):
        out["ORDER_REVIEW_ENABLED"] = True
    if "favorites" in caps:
        out["FAVORITES_ENABLED"] = True
    if "dm" in caps:
        shop_cs = bool(schema.get("dmShopCs"))
        if not shop_cs and str(schema.get("dmPeerMode") or "").strip().lower() == "merchant":
            shop_cs = True
        # 与 menu_utils：多店有 dm 即收窄店铺客服，避免文案已是「联系商家」而 Java 仍 false
        if not shop_cs and schema.get("shopMarketplace"):
            shop_cs = True
        out["DM_SHOP_CS"] = bool(shop_cs)
    if "content_report" in caps:
        out["CONTENT_REPORT_ENABLED"] = True
    if "post_mute" in caps:
        out["POST_MUTE_ENABLED"] = True
    if "parcel_shelf" in caps:
        out["PARCEL_SHELF_ENABLED"] = True
    if "archive_log" in caps:
        out["ARCHIVE_LOG_ENABLED"] = True
    if "exam" in caps:
        out["EXAM_ENABLED"] = True
    if "survey" in caps:
        out["SURVEY_ENABLED"] = True
    if "vote" in caps:
        out["VOTE_ENABLED"] = True
    if "doclib" in caps:
        out["DOCLIB_ENABLED"] = True
    if "timebank" in caps:
        out["TIMEBANK_ENABLED"] = True
        out["TIMEBANK_REDEEM_ON_APPROVE"] = True
    if "seat_select" in caps:
        out["SEAT_SELECT_ENABLED"] = True
    if "stock_io" in caps:
        out["STOCK_IO_ENABLED"] = True
    if "e_sign" in caps:
        out["E_SIGN_ENABLED"] = True
    if "balance_ledger" in caps:
        out["BALANCE_LEDGER_ENABLED"] = True
        out["BALANCE_LEDGER_DEBIT_ON_APPROVE"] = True
    if domain == "DOM-GRADE":
        out["GRADE_SCORES_ENABLED"] = True
    if "occupy_span" in caps:
        out["OCCUPY_SPAN_ENABLED"] = True
    if "material_check" in caps:
        out["MATERIAL_CHECK_ENABLED"] = True
    if "claim_proof" in caps:
        out["CLAIM_PROOF_ENABLED"] = True
    if "lost_clue" in caps:
        out["LOST_CLUE_ENABLED"] = True

    # ---- 时段预约表位 + 预约侧开关/阈值（一律 AppPolicy，不进 yml）----
    resv_ent = (schema.get("entities") or {}).get("reservation") or {}
    if not isinstance(resv_ent, dict):
        resv_ent = {}
    if "slot_reserve" in caps:
        out["SLOT_TABLE"] = str(runtime.get("slot_table") or "resource_slot")
        out["RESERVATION_TABLE"] = str(runtime.get("reservation_table") or "reservation")
        if resv_ent.get("requireRemark"):
            out["SLOT_REQUIRE_REMARK"] = True
        if resv_ent.get("requireConfirm"):
            out["SLOT_REQUIRE_CONFIRM"] = True
        if resv_ent.get("allowRating"):
            out["SLOT_ALLOW_RATING"] = True
        for schema_key, const in (
            ("cancelFreeHours", "CANCEL_FREE_HOURS"),
            ("rescheduleMaxTimes", "RESCHEDULE_MAX_TIMES"),
            ("remindAheadMinutes", "REMIND_AHEAD_MINUTES"),
            ("noShowLimit", "NO_SHOW_LIMIT"),
            ("lateGraceMinutes", "LATE_GRACE_MINUTES"),
            ("hospitalCancelCutoffMinutes", "HOSPITAL_CANCEL_CUTOFF_MINUTES"),
            ("hospitalIdLimitPerDay", "HOSPITAL_ID_LIMIT_PER_DAY"),
            ("parkingHourlyYuan", "PARKING_HOURLY_YUAN"),
            ("parkingOvertimeYuan", "PARKING_OVERTIME_YUAN"),
            ("meetingMinDurationMinutes", "MEETING_MIN_DURATION_MINUTES"),
            ("salonRescheduleFeeYuan", "SALON_RESCHEDULE_FEE_YUAN"),
            ("hotelLateCheckoutFeeYuan", "HOTEL_LATE_CHECKOUT_FEE_YUAN"),
            ("carrentMileageOverFeeYuan", "CARRENT_MILEAGE_OVER_FEE_YUAN"),
            ("instrumentOvertimeYuan", "INSTRUMENT_OVERTIME_YUAN"),
        ):
            n = _int_or(schema.get(schema_key), 0)
            if n > 0:
                out[const] = n
        if schema.get("reserveBlacklist"):
            out["RESERVE_BLACKLIST_ENABLED"] = True
        if schema.get("hospitalWaitlist") or resv_ent.get("allowWaitlist"):
            out["HOSPITAL_WAITLIST_ENABLED"] = True
        if schema.get("patientProfile"):
            out["PATIENT_PROFILE_ENABLED"] = True
        if schema.get("parkingPass"):
            out["PARKING_PASS_ENABLED"] = True
        if schema.get("meetingMinutesRequired") or resv_ent.get("meetingMinutesRequired"):
            out["MEETING_MINUTES_REQUIRED"] = True
        if schema.get("hotelNoticeRequired") or resv_ent.get("hotelNoticeRequired"):
            out["HOTEL_NOTICE_REQUIRED"] = True
        if schema.get("instrumentTrainingRequired"):
            out["INSTRUMENT_TRAINING_REQUIRED"] = True

    # ---- 注册鉴权（跟 schema.authPolicy；邀请码开题未写则为 0）----
    auth_pol = schema.get("authPolicy") if isinstance(schema.get("authPolicy"), dict) else {}
    if auth_pol:
        for schema_key, const in (
            ("lockMaxAttempts", "AUTH_LOCK_MAX_ATTEMPTS"),
            ("lockMinutes", "AUTH_LOCK_MINUTES"),
            ("passwordMaxDays", "AUTH_PASSWORD_MAX_DAYS"),
            ("rememberDays", "AUTH_REMEMBER_DAYS"),
            ("passwordMinLength", "AUTH_PASSWORD_MIN_LENGTH"),
            ("sessionIdleMinutes", "AUTH_SESSION_IDLE_MINUTES"),
            ("maxSessions", "AUTH_MAX_SESSIONS"),
            ("requireInvite", "AUTH_REQUIRE_INVITE"),
            ("requireEmailActivate", "AUTH_REQUIRE_EMAIL_ACTIVATE"),
        ):
            if schema_key in auth_pol:
                out[const] = _int_or(auth_pol.get(schema_key), 0)

    return out


#: 语义字段的中文注释（渲染进 Java，便于学生/老师阅读）
COMMENTS: dict[str, str] = {
    "ARCHIVE_CATEGORY_TABLE": "档案分类表名",
    "ARCHIVE_ITEM_TABLE": "档案条目表名",
    "ARCHIVE_TAG_TABLE": "档案标签表名；空串表示未启用标签",
    "ARCHIVE_ITEM_TAG_TABLE": "档案条目-标签关联表；空串表示未启用",
    "ORDER_CART_TABLE": "购物车表名；空串表示未启用订单",
    "ORDER_TABLE": "订单主表名",
    "ORDER_LINE_TABLE": "订单明细表名",
    "SLOT_TABLE": "可预约时段表名",
    "RESERVATION_TABLE": "预约记录表名",
    "LOOKUP_SITE_TABLE": "下拉主数据：楼栋 / 站点表",
    "LOOKUP_UNIT_TABLE": "下拉主数据：房间 / 单元表",
    "LOOKUP_TYPE_TABLE": "下拉主数据：类型表",
    "LOOKUP_SITE_LABEL": "楼栋 / 站点列展示名",
    "LOOKUP_UNIT_LABEL": "房间 / 单元列展示名",
    "LOOKUP_UNIT_CAPACITY_LABEL": "单元容量列展示名；空串表示隐藏该列",
    "LOOKUP_TYPE_LABEL": "类型列展示名",
    "STOCK_WARN_BELOW": "库存预警阈值（件）",
    "POINTS_EARN_PER_YUAN": "每消费一元赠送的积分",
    "CANCEL_FREE_HOURS": "预约开始前可免费取消的时限（小时）；0 表示不限制",
    "RESCHEDULE_MAX_TIMES": "预约改约次数上限；0 表示不限制",
    "REMIND_AHEAD_MINUTES": "预约开始前站内信提醒（分钟）；0 表示关闭",
    "NO_SHOW_LIMIT": "爽约次数上限；0 表示不限制",
    "LATE_GRACE_MINUTES": "签到迟到宽限（分钟）",
    "HOSPITAL_CANCEL_CUTOFF_MINUTES": "挂号退号截止（开诊前分钟）；0 表示不额外限制",
    "HOSPITAL_ID_LIMIT_PER_DAY": "同就诊人每日限号；0 表示不限制",
    "FORUM_DAILY_POST_LIMIT": "论坛每日发帖上限；0 表示不限制",
    "REPORT_HANDLE_DAYS": "内容举报处理时限（天）；0 表示不设时限",
    "CONTENT_SENSITIVE_FILTER": "发帖/跟帖本地敏感词拦截",
    "CONTENT_MENTION_NOTIFY": "跟帖 @登录名 站内信提醒",
    "PARKING_HOURLY_YUAN": "车位小时费率（元）；0 表示未启用时长计费",
    "PARKING_OVERTIME_YUAN": "车位超时加收默认金额（元）；0 表示未启用",
    "MEETING_MIN_DURATION_MINUTES": "会议室最低预约时长（分钟）；0 表示不限制",
    "SALON_RESCHEDULE_FEE_YUAN": "美业改约手续费默认金额（元）；0 表示未启用",
    "HOTEL_LATE_CHECKOUT_FEE_YUAN": "客房延迟退房加收默认金额（元）；0 表示未启用",
    "CARRENT_MILEAGE_OVER_FEE_YUAN": "租车里程超支加收默认金额（元）；0 表示未启用",
    "INSTRUMENT_OVERTIME_YUAN": "仪器机时超时加收默认金额（元）；0 表示未启用",
    "AUTH_LOCK_MAX_ATTEMPTS": "连续登录失败达此次数后进入冷却",
    "AUTH_LOCK_MINUTES": "登录失败冷却时长（分钟）",
    "AUTH_PASSWORD_MAX_DAYS": "密码最长有效天数；0 表示不强制定期更换",
    "AUTH_REMEMBER_DAYS": "勾选记住登录时会话延长天数",
    "AUTH_PASSWORD_MIN_LENGTH": "注册与改密的最短密码长度",
    "AUTH_SESSION_IDLE_MINUTES": "前端闲置超时提示参考（分钟）",
    "AUTH_MAX_SESSIONS": "同账号同时有效会话上限；超出踢最旧",
    "AUTH_REQUIRE_INVITE": "注册是否必须邀请码；1=必须",
    "AUTH_REQUIRE_EMAIL_ACTIVATE": "注册后是否须站内激活码；1=必须",
    "SLOT_REQUIRE_REMARK": "预约须填写备注",
    "SLOT_REQUIRE_CONFIRM": "预约须管理端确认",
    "SLOT_ALLOW_RATING": "办结后允许用户评价",
    "RESERVE_BLACKLIST_ENABLED": "预约黑名单与申诉",
    "HOSPITAL_WAITLIST_ENABLED": "号源满时可候补",
    "PATIENT_PROFILE_ENABLED": "就诊人多档案",
    "PARKING_PASS_ENABLED": "停车次卡",
    "MEETING_MINUTES_REQUIRED": "会议结束后须上传纪要附件",
    "HOTEL_NOTICE_REQUIRED": "客房预约须勾选入住须知",
    "INSTRUMENT_TRAINING_REQUIRED": "仪器机时预约须勾选培训合格",
    "SENSITIVE_CONFIRM": "删除、驳回须带确认标记",
    "COMMISSION_ENABLED": "一级佣金台账",

    "ARCHIVE_SOFT_DELETE": "档案软删除（标记删除，不物理抹掉）",
    "ARCHIVE_USER_PUBLISH": "允许用户自行发布档案内容",
    "ARCHIVE_PUBLISH_REVIEW": "用户发布需审核后上架",
    "ARCHIVE_LOG_ENABLED": "档案变更日志",
    "SHOP_MARKETPLACE": "店铺入驻 / 多商家市集",
    "STOCK_WARN_NOTIFY": "库存低于阈值时提醒",
    "STOCK_IO_ENABLED": "进销存流水",
    "WALLET_ENABLED": "钱包余额",
    "POINTS_ENABLED": "积分账户",
    "POINTS_PAY_ENABLED": "积分直接抵付",
    "ORDER_REVIEW_ENABLED": "订单评价",
    "FAVORITES_ENABLED": "收藏",
    "MATERIAL_CHECK_ENABLED": "物资核对",
    "OCCUPY_SPAN_ENABLED": "占用时段登记",
    "SEAT_SELECT_ENABLED": "在线选座",
    "PARCEL_SHELF_ENABLED": "包裹上架",
    "CLAIM_PROOF_ENABLED": "领取凭证",
    "LOST_CLUE_ENABLED": "失物线索",
    "POST_MUTE_ENABLED": "帖子禁言",
    "CONTENT_REPORT_ENABLED": "内容举报",
    "CONTENT_SENSITIVE_FILTER": "发帖/跟帖本地敏感词拦截",
    "CONTENT_MENTION_NOTIFY": "跟帖 @登录名 站内信提醒",
    "CONTENT_CATEGORY_FOLLOW": "专栏/分类订阅与更新站内信",
    "CONTENT_COMMENT_AUTHOR_NOTIFY": "博客新评论通知作者",
    "CONTENT_FRIEND_LINKS": "博客友情链接栏",
    "CONTENT_PLAY_PROGRESS": "影音播放进度与完播标记",
    "CONTENT_MEDIA_EPISODE": "影音选集分集列表",
    "CONTENT_SHARE_CODE": "片单只读分享码",
    "CONTENT_DOCLIB_CHAPTER": "文库章节目录与版本记录",
    "CONTENT_DOCLIB_FEEDBACK": "文库纠错与侵权投诉",
    "CONTENT_DOCLIB_TAG_CLOUD": "文库热门标签云",
    "CONTENT_DOCLIB_DOWNLOAD_GATE": "文库预览/权限/限额/审核/水印",
    "CONTENT_DOCLIB_POINTS_DOWNLOAD": "文库下载扣积分/点券",
    "CONTENT_ESSENCE_POINTS_REWARD": "精华帖奖励积分",
    "POINTS_CHECK_IN_ENABLED": "每日登录奖励积分",
    "CONTENT_REPORT_REASON_DICT": "内容举报原因字典",
    "CONTENT_COMMENT_REPORT": "评论举报",
    "CONTENT_FOLLOWERS_ONLY_COMMENT": "评论仅粉丝可见",
    "CONTENT_PUBLISH_APPROVE_NOTIFY": "投稿审过站内信通知",
    "DOCLIB_DAILY_DOWNLOAD_LIMIT": "文库每日下载上限；0 表示不限制",
    "ESSENCE_POINTS_REWARD": "标精华时奖励作者的积分；0 表示不奖",
    "POINTS_CHECK_IN_AMOUNT": "每日登录奖励积分数",
    "DM_SHOP_CS": "私信走店铺客服（买家只能选商家）",
    "E_SIGN_ENABLED": "本地签章",
    "EXAM_ENABLED": "在线考试",
    "DOCLIB_ENABLED": "文档库",
    "SURVEY_ENABLED": "问卷",
    "VOTE_ENABLED": "投票",
    "TIMEBANK_ENABLED": "时间银行",
    "TIMEBANK_REDEEM_ON_APPROVE": "审核通过时兑入时间币",
    "GRADE_SCORES_ENABLED": "成绩分数",
    "BALANCE_LEDGER_ENABLED": "余额流水账",
    "BALANCE_LEDGER_DEBIT_ON_APPROVE": "审核通过时扣减余额",
}

GROUP_TITLES: dict[str, str] = {
    "table": "档案 / 订单 / 预约表位",
    "label": "下拉展示标签",
    "numeric": "数值阈值",
    "flag": "功能开关（按本课题启用）",
}

_ESCAPE = str.maketrans({"\\": "\\\\", '"': '\\"'})


def _literal(jtype: str, value: Any) -> str:
    if jtype == "String":
        return '"' + str(value).translate(_ESCAPE) + '"'
    if jtype == "boolean":
        return "true" if value else "false"
    if jtype == "double":
        return f"{float(value):g}"
    return str(int(value))


def _literal_from_default(jtype: str, default: str) -> Any:
    if jtype == "boolean":
        return default.strip().lower() == "true"
    if jtype == "String":
        return default.strip().strip('"')
    if jtype == "double":
        return float(default)
    return int(default)


def default_values() -> dict[str, Any]:
    return {f[1]: _literal_from_default(f[2], f[3]) for f in all_fields()}


def render(values: dict[str, Any] | None = None, *, lean: bool = False) -> str:
    """渲染 AppPolicy.java。

    - ``lean=False``（默认）：骨架全集，缺省回落默认值——供三骨架对账。
    - ``lean=True``：只写 ``values`` 里出现的常量（交付包）；禁止把异域 false 开关塞进 ZIP。
    """
    given = dict(values or {})
    lines = [
        f"package {POLICY_PACKAGE};",
        "",
        "/**",
        " * 本课题业务规则与功能开关（档案表位、下拉、订单等）。",
        " * <p>按本课题需求生成；需要调整业务口径时改这里的常量即可。</p>",
        " */",
        f"public final class {POLICY_CLASS} {{",
        "",
        f"    private {POLICY_CLASS}() {{}}",
    ]
    for group in ("table", "label", "numeric", "flag"):
        rows = [f for f in all_fields() if f[5] == group]
        if lean:
            rows = [f for f in rows if f[1] in given]
        if not rows:
            continue
        lines.append("")
        lines.append(f"    // ---------- {GROUP_TITLES[group]} ----------")
        for _key, const, jtype, default, _field, _grp in rows:
            cm = COMMENTS.get(const)
            if cm:
                lines.append(f"    /** {cm} */")
            value = given[const] if const in given else _literal_from_default(jtype, default)
            lines.append(f"    public static final {jtype} {const} = {_literal(jtype, value)};")
    lines.append("}")
    return "\n".join(lines) + "\n"


def write_policy(dest: Path | str, domain: str, spec: dict[str, Any]) -> Path | None:
    """把本项目的非单据策略写成 Java 类；骨架缺目录时跳过（非 Java 交付）。

    路径跟当前学生包根走（remap 后的 ``com.campus.*``），禁止写死 thesis 导致填岛同步空写。
    交付包走 lean：只写本题 collect + 常驻鉴权/壳常量。
    """
    from app.bake.policy_lean import write_lean_app_policy

    dest_p = Path(dest)
    merged = dict(spec)
    merged["domain"] = domain
    return write_lean_app_policy(dest_p, domain, merged)


def policy_preview(domain: str, spec: dict[str, Any]) -> str:
    """把生成的策略按旧 yml 键值形式回显（仅门禁/用例核对，不参与交付）。

    只回显本轮 collect 实际写出的键（与旧 yml「未命中不写」一致），避免假开关污染断言。
    """
    values = collect(domain, spec)
    lines = []
    for key, const, jtype, _default, _field, _grp in all_fields():
        if const not in values:
            continue
        lines.append(f"  {key}: {_literal(jtype, values[const]).strip('\"')}")
    return "\n".join(lines) + "\n"
