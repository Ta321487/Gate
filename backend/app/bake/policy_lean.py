# -*- coding: utf-8 -*-
"""学生包策略面瘦身：AppPolicy 只留本题常量；DomainRuntimeBinder 去掉异域/未挂单据死字段。

骨架仍保留全集（``runtime_policy.render(..., lean=False)``）；交付包 ``write_policy`` /
``scrub_pack_surfaces`` / ``p3lean`` 走 lean。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from app.bake.runtime_policy import (
    ALWAYS_EMIT_CONSTS,
    all_fields,
    catalog_table_consts,
    collect,
    default_values,
    render,
)

_CONST_META: dict[str, tuple[str, str]] = {
    f[1]: (f[2], f[3]) for f in all_fields()
}

_TICKET_FIELD_NAMES = frozenset(
    {
        "enableTicket",
        "ticketMode",
        "ticketTable",
        "useDeadline",
        "allowMultiTicket",
        "checkTimeConflict",
    }
)

_FIELD_DECL = re.compile(
    r"(?ms)^(?P<all>"
    # 注释限定在单行内：否则 .*? 会跨行吞掉类声明（曾把 public class 一起删掉）
    r"(?:[ \t]*/\*\*(?:[^*\n]|\*(?!/))*\*/[ \t]*\n)?"
    r"(?:[ \t]*@Value\([^)]*\)[ \t]*\n)?"
    r"[ \t]*(?:private|protected|public)[ \t]+(?:final[ \t]+)?"
    r"(?P<jtype>boolean|Boolean|int|Integer|long|Long|double|Double|float|Float|String)"
    r"[ \t]+(?P<name>\w+)(?:[ \t]*=[ \t]*(?P<init>[^;]+))?;[ \t]*\n"
    r")"
)


def _caps(spec: dict[str, Any]) -> set[str]:
    return {str(x) for x in (spec.get("capabilities") or [])}


def _domain(spec: dict[str, Any]) -> str:
    return str(spec.get("domain") or spec.get("matchedDomain") or "").strip()


def _ticket_wanted(spec: dict[str, Any]) -> bool:
    caps = _caps(spec)
    if "ticket_flow" in caps:
        return True
    runtime = spec.get("runtime") or {}
    if runtime.get("enable_ticket") is True:
        return True
    if runtime.get("enable_ticket") is False:
        return False
    return False


def lean_app_policy_values(domain: str, spec: dict[str, Any]) -> dict[str, Any]:
    """本题 AppPolicy 取值：collect 命中 + 常驻鉴权/壳引用 + 档案/订单结构性缺省。"""
    values = dict(collect(domain, spec))
    defaults = default_values()
    for const in ALWAYS_EMIT_CONSTS:
        values.setdefault(const, defaults[const])

    caps = _caps(spec)
    catalog_tables = catalog_table_consts(domain)
    for const, table in catalog_tables.items():
        values.setdefault(const, table)
    if "archive" in caps:
        for const in (
            "ARCHIVE_CATEGORY_TABLE",
            "ARCHIVE_SOFT_DELETE",
            "ARCHIVE_USER_PUBLISH",
            "ARCHIVE_PUBLISH_REVIEW",
            "ARCHIVE_TAG_TABLE",
            "ARCHIVE_ITEM_TAG_TABLE",
            "ARCHIVE_LOG_ENABLED",
        ):
            values.setdefault(const, defaults[const])
        # 条目表只跟目录/collect；禁止骨架默认 book 填进非图书域
    if "order_lines" in caps:
        for const in (
            "ORDER_CART_TABLE",
            "ORDER_TABLE",
            "ORDER_LINE_TABLE",
            # 交易 binder / OrderStore 硬引用；关着也写出缺省，禁止 fill_refs 当 foreign
            "FAVORITES_ENABLED",
            "SHOP_MARKETPLACE",
            "DM_SHOP_CS",
        ):
            values.setdefault(const, defaults[const])
    if "favorites" in caps:
        values.setdefault("FAVORITES_ENABLED", defaults["FAVORITES_ENABLED"])
    if "shop_marketplace" in caps or "SHOP" in (domain or "").upper():
        values.setdefault("SHOP_MARKETPLACE", defaults["SHOP_MARKETPLACE"])
    if "dm_shop_cs" in caps:
        values.setdefault("DM_SHOP_CS", defaults["DM_SHOP_CS"])
    # 钱包/积分簇：LoyaltyStore 硬依赖这些常量，关着也要写出缺省
    if "wallet" in caps or "points" in caps or "order_lines" in caps:
        for const in (
            "WALLET_ENABLED",
            "POINTS_ENABLED",
            "POINTS_EARN_PER_YUAN",
            "POINTS_PAY_ENABLED",
            "POINTS_CHECK_IN_ENABLED",
            "POINTS_CHECK_IN_AMOUNT",
        ):
            values.setdefault(const, defaults[const])
    if "slot_reserve" in caps or "slot" in caps:
        for const in (
            "SLOT_TABLE",
            "RESERVATION_TABLE",
            "SLOT_REQUIRE_REMARK",
            "SLOT_REQUIRE_CONFIRM",
            "SLOT_ALLOW_RATING",
            "CANCEL_FREE_HOURS",
            "RESCHEDULE_MAX_TIMES",
            "REMIND_AHEAD_MINUTES",
            "NO_SHOW_LIMIT",
            "LATE_GRACE_MINUTES",
            "RESERVE_BLACKLIST_ENABLED",
        ):
            values.setdefault(const, defaults[const])
    return values


#: 盘上还在的能力岛 → AppPolicy 必须开。残缺 spec 不得把浏览页已调的接口写成 false。
_STORE_ENABLE_FLAGS: tuple[tuple[str, str], ...] = (
    ("OrderReviewStore.java", "ORDER_REVIEW_ENABLED"),
    ("FavoriteStore.java", "FAVORITES_ENABLED"),
)


def align_enabled_flags_to_stores(
    workspace: Path, values: dict[str, Any]
) -> dict[str, Any]:
    java_root = Path(workspace) / "backend" / "src" / "main" / "java"
    if not java_root.is_dir():
        return values
    for filename, const in _STORE_ENABLE_FLAGS:
        if next(java_root.rglob(filename), None) is not None:
            values[const] = True
    return values


def write_lean_app_policy(
    workspace: Path, domain: str, spec: dict[str, Any]
) -> Path | None:
    """覆盖学生包 AppPolicy 为 lean 版。"""
    from app.bake.java_package import java_package_of_file, resolve_student_config_java
    from app.bake.runtime_policy import POLICY_CLASS, POLICY_PACKAGE

    path = resolve_student_config_java(workspace, POLICY_CLASS)
    if path is None:
        return None
    values = lean_app_policy_values(domain, spec)
    values = align_enabled_flags_to_stores(workspace, values)
    text = render(values, lean=True)
    pkg = java_package_of_file(workspace, path)
    if pkg != POLICY_PACKAGE:
        text = text.replace(f"package {POLICY_PACKAGE};", f"package {pkg};", 1)
    path.write_text(text, encoding="utf-8")
    return path


def _should_drop_binder_field(
    name: str, init: str, *, keep_consts: set[str], keep_ticket: bool
) -> bool:
    init_s = init.strip()
    if not keep_ticket:
        if name in _TICKET_FIELD_NAMES or name.startswith("ticket"):
            return True
        if "TicketPolicy." in init_s:
            return True
    m = re.search(r"AppPolicy\.(\w+)", init_s)
    if m and m.group(1) not in keep_consts:
        return True
    return False


def slim_domain_runtime_binder_text(
    text: str,
    *,
    keep_consts: set[str],
    keep_ticket: bool,
) -> str:
    """删掉 binder 中未保留 AppPolicy 常量字段，以及未挂单据时的 ticket* 死字段。

    无初值的 ``@Value`` 字段也认。删掉的名字只从整行注释和以分号结束的语句里拿掉，
    不把名字换成 false/0，也不按别的 Java 文件里的 ``.某某`` 决定留不留。
    """
    removed: set[str] = set()

    def _repl(m: re.Match[str]) -> str:
        name = m.group("name")
        init = m.group("init") or ""
        if _should_drop_binder_field(
            name, init, keep_consts=keep_consts, keep_ticket=keep_ticket
        ):
            removed.add(name)
            return ""
        return m.group("all")

    out = _FIELD_DECL.sub(_repl, text)
    for name in sorted(removed, key=len, reverse=True):
        out = re.sub(rf"(?m)^[ \t]*//.*\b{re.escape(name)}\b.*\n", "", out)
        out = re.sub(
            rf"(?m)^[^\n]*\b{re.escape(name)}\b[^\n]*;\s*\n",
            "",
            out,
        )

    out = re.sub(r"(?m)^\s*if\s*\([^)]*\)\s*\{\s*\}\s*\n", "", out)
    out = re.sub(
        r"(?m)^\s*if\s*\([^)]*\)\s*\{\s*\}(?:\s*else\s*\{\s*\})?\s*\n", "", out
    )
    out = re.sub(r"\n{3,}", "\n\n", out)

    if not keep_ticket:
        out = re.sub(r"(?m)^\s*import\s+[\w.]+\.TicketPolicy\s*;\s*\n", "", out)
        out = re.sub(r"(?m)^\s*import\s+[\w.]+\.TicketStore\s*;\s*\n", "", out)
        out = re.sub(r"(?m)^\s*import\s+[\w.]+\.TicketLookupStore\s*;\s*\n", "", out)

    # 字段删完后，run() 等处仍可能裸写 AppPolicy.异域常量 → 换成缺省字面量
    def _lit_for(const: str) -> str:
        meta = _CONST_META.get(const)
        if not meta:
            return "false"
        jtype, default = meta
        if jtype == "boolean":
            return "true" if default.strip().lower() == "true" else "false"
        if jtype == "String":
            return default if default.startswith('"') else f'"{default}"'
        return default

    def _repl_apolicy(m: re.Match[str]) -> str:
        const = m.group(1)
        if const in keep_consts:
            return m.group(0)
        return _lit_for(const)

    out = re.sub(r"AppPolicy\.(\w+)", _repl_apolicy, out)

    # 删掉已无引用的 AppPolicy 以外能力 import（保守：仅清明显已删 Store）
    for dead in (
        "ExamStore",
        "SurveyStore",
        "VoteStore",
        "DoclibStore",
        "TimebankStore",
        "SeatStore",
        "SlotStore",
        "GradeScoreStore",
        "BalanceLedgerStore",
        "ESignStore",
        "OccupySpanStore",
        "MaterialCheckStore",
        "ClaimProofStore",
        "LostMessageStore",
        "ParcelShelfStore",
        "ParcelShipStore",
        "BookSuggestStore",
        "BorrowCreditStore",
        "FundPublicityStore",
        "ArchiveLogStore",
        "StaffRosterStore",
        "EquipmentDictStore",
    ):
        if re.search(rf"\b{dead}\b", out) is None:
            out = re.sub(rf"(?m)^\s*import\s+[\w.]+\.{dead}\s*;\s*\n", "", out)
    return out


def slim_domain_runtime_binder(
    workspace: Path, *, keep_consts: set[str], keep_ticket: bool
) -> str | None:
    java_root = workspace / "backend" / "src" / "main" / "java"
    if not java_root.is_dir():
        return None
    hits = list(java_root.rglob("DomainRuntimeBinder.java"))
    if not hits:
        return None
    path = hits[0]
    raw = path.read_text(encoding="utf-8")
    new = slim_domain_runtime_binder_text(
        raw, keep_consts=keep_consts, keep_ticket=keep_ticket
    )
    if new != raw:
        path.write_text(new, encoding="utf-8")
        return str(path.relative_to(workspace)).replace("\\", "/")
    return None


def _scan_app_policy_consts(path: Path) -> set[str]:
    if not path.is_file():
        return set()
    text = path.read_text(encoding="utf-8")
    return set(re.findall(r"public\s+static\s+final\s+\w+\s+(\w+)\s*=", text))


def _scan_app_policy_refs(java_root: Path) -> set[str]:
    refs: set[str] = set()
    for p in java_root.rglob("*.java"):
        text = p.read_text(encoding="utf-8")
        refs.update(re.findall(r"AppPolicy\.(\w+)", text))
    return refs


def scan_policy_lean_leaks(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """p3lean：AppPolicy/Binder 仍含本题未收常量或未挂单据 ticket 死字段。"""
    workspace = Path(workspace)
    spec = spec or {}
    domain = _domain(spec) or "DOM-UNKNOWN"
    values = align_enabled_flags_to_stores(
        workspace, lean_app_policy_values(domain, spec)
    )
    keep = set(values)
    keep_ticket = _ticket_wanted(spec)
    hits: list[str] = []

    java_root = workspace / "backend" / "src" / "main" / "java"
    if not java_root.is_dir():
        return hits

    policy_files = list(java_root.rglob("AppPolicy.java"))
    if policy_files:
        present = _scan_app_policy_consts(policy_files[0])
        foreign = sorted(present - keep)
        for name in foreign:
            hits.append(f"app_policy_foreign:{name}")
        pol_text = policy_files[0].read_text(encoding="utf-8")
        # 对账目录表名（影院 cinema_show、点餐 dish、图书 book…），禁止只盯 product/book
        for const, expected in catalog_table_consts(domain).items():
            got = re.search(
                rf'{re.escape(const)}\s*=\s*"([^"]*)"', pol_text
            )
            if not got:
                hits.append(f"app_policy_table_missing:{const}:{expected}")
            elif got.group(1) != expected:
                hits.append(
                    f"app_policy_table:{const}:{got.group(1)}!={expected}"
                )
        for filename, const in _STORE_ENABLE_FLAGS:
            if next(java_root.rglob(filename), None) is None:
                continue
            if re.search(rf"{re.escape(const)}\s*=\s*false\b", pol_text):
                hits.append(f"app_policy_flag_off:{const}")

    binders = list(java_root.rglob("DomainRuntimeBinder.java"))
    if binders:
        text = binders[0].read_text(encoding="utf-8")
        if "class DomainRuntimeBinder" not in text:
            hits.append("binder_broken:missing_class")
        if not keep_ticket and "TicketPolicy." in text:
            hits.append("binder_ticket_policy_ref")
        if not keep_ticket:
            for m in re.finditer(
                r"private\s+(?:final\s+)?(?:boolean|int|String|double)\s+(ticket\w+|enableTicket)\b",
                text,
            ):
                hits.append(f"binder_dead_field:{m.group(1)}")
        # 异域 yml 开关不得进无单据交易包
        if not keep_ticket and "order_lines" in _caps(spec):
            for needle in (
                "thesis.exam-",
                "thesis.blind-box",
                "thesis.seat-hold",
                "thesis.book-suggest",
                "thesis.parcel-",
                "thesis.hotel-",
                "thesis.boarding-",
                "thesis.housekeeping-",
                "thesis.venue-clean",
                "thesis.rental-bond",
                "thesis.lesson-pack",
                "thesis.digital-goods",
                "thesis.consign-",
                "thesis.weigh-sale",
                "thesis.shoot-",
                "thesis.front-desk",
                "thesis.room-board",
                "thesis.purchase-gate",
                "thesis.group-buy",
                "thesis.delivery-window",
                "thesis.no-casual-refund",
                "thesis.line-custom",
                "thesis.packaging-fee",
                "thesis.points-expire",
                "thesis.member-tier",
                "thesis.spend-discount",
            ):
                if needle in text:
                    hits.append(f"binder_foreign_yml:{needle}")

    # 无单据：不得再留 TicketDashboard 文件名
    if not keep_ticket:
        for p in workspace.rglob("TicketDashboard*"):
            if "node_modules" in str(p) or "target" in str(p):
                continue
            hits.append(f"workbench_ticket_name:{p.name}")
        for p in list(java_root.rglob("*.java")) + list(
            (workspace / "frontend" / "src").rglob("*.vue")
            if (workspace / "frontend" / "src").is_dir()
            else []
        ):
            try:
                t = p.read_text(encoding="utf-8")
            except OSError:
                continue
            if "TicketDashboard" in t:
                hits.append(
                    f"workbench_ticket_ref:{p.relative_to(workspace).as_posix()}"
                )

    # Archive / AI / Login 探针（全包出厂必须过）
    dom_u = domain.upper()
    caps = _caps(spec)
    keep_parking = "PARKING" in dom_u or "carpass" in caps or "parking" in caps
    keep_exam = "EXAM" in dom_u or "exam" in caps
    keep_dorm = "DORM" in dom_u or "CHECKIN" in dom_u or "dorm" in domain.lower()
    keep_library = "LIBRARY" in dom_u or "BOOK" in dom_u or "borrow" in caps
    keep_repair = "REPAIR" in dom_u or "repair" in caps or (
        keep_ticket and "ticket_flow" in caps
    )
    for p in java_root.rglob("ArchiveStore.java"):
        t = p.read_text(encoding="utf-8")
        if not keep_dorm and "查寝" in t:
            hits.append("archive_foreign:查寝")
        if not keep_parking and "parking_mutex" in t:
            hits.append("archive_foreign:parking_mutex")
        if not keep_exam and "exam_pass_min" in t:
            hits.append("archive_foreign:exam_pass_min")
        if not keep_ticket and "domain-ticket-" in t:
            hits.append("archive_ticket_json_ref")
    # 无单据：整包不得再引用已删的 domain-ticket-* 资源名（Ticket* 类应已 prune）
    if not keep_ticket:
        for p in java_root.rglob("*.java"):
            if p.name.startswith("Ticket"):
                continue
            try:
                t = p.read_text(encoding="utf-8")
            except OSError:
                continue
            if "domain-ticket-" in t:
                hits.append(
                    f"ticket_json_ref:{p.relative_to(workspace).as_posix()}"
                )
    # 非查寝域：前端/后端不得留查寝兜底文案
    if not keep_dorm:
        fe_src = workspace / "frontend" / "src"
        scan_paths = list(java_root.rglob("*.java"))
        if fe_src.is_dir():
            scan_paths.extend(fe_src.rglob("*.js"))
            scan_paths.extend(fe_src.rglob("*.vue"))
        for p in scan_paths:
            try:
                t = p.read_text(encoding="utf-8")
            except OSError:
                continue
            if "查寝" in t:
                hits.append(
                    f"checkin_copy:{p.relative_to(workspace).as_posix()}"
                )
    for p in java_root.rglob("AiAssistantStore.java"):
        t = p.read_text(encoding="utf-8")
        if not keep_library and 'return "借阅"' in t:
            hits.append("ai_foreign:借阅")
        if not keep_repair and 'return "水电"' in t:
            hits.append("ai_foreign:水电")
        if not keep_repair and 'return "门禁"' in t:
            hits.append("ai_foreign:门禁")
        if not keep_repair and 'return "事假类"' in t:
            hits.append("ai_foreign:事假类")
    login = workspace / "frontend" / "src" / "views" / "Login.vue"
    if login.is_file():
        lt = login.read_text(encoding="utf-8")
        # 仅当仍含工厂 DOM 编号正则时红
        if "DOM-[A-Z]{2,}" in lt or r"\d{1,2}-DOM-" in lt:
            hits.append("login_factory:DOM_pattern")
    return hits


def render_trade_domain_binder(
    java_package: str, *, browse_history: bool = False, seat_select: bool = False
) -> str:
    """无单据的交易/商城包：整文件生成 DomainRuntimeBinder。

    @Value 只留启动必留键 + 本题常见可调项；禁止堆 ``no-casual-refund`` /
    ``blind-box`` 等工厂腔英文键（关着也不进 ZIP）。
    未挂 browse_history 时不要写出 BrowseHistoryStore：reseal 会整文件重写 binder，
    写完才剪岛，否则验收收口留下「Java 断 Store」。
    挂了 seat_select 必须 ``SeatStore.configure``：只在 AppPolicy 写 true、
    启动不调用时，场次接口一直报未开通，首页场次列表是空的。
    """
    root_pkg = java_package.rsplit(".", 1)[0]
    browse_import = (
        f"import {root_pkg}.capability.BrowseHistoryStore;\n" if browse_history else ""
    )
    browse_field = (
        """
    /** 是否记录浏览足迹 */
    @Value("${thesis.browse-history-enabled:false}")
    private boolean browseHistoryEnabled;
"""
        if browse_history
        else ""
    )
    browse_call = (
        "        BrowseHistoryStore.configure(browseHistoryEnabled, 20);\n"
        if browse_history
        else ""
    )
    seat_import = (
        f"import {root_pkg}.service.SeatStore;\n" if seat_select else ""
    )
    seat_call = (
        "        SeatStore.configure(AppPolicy.SEAT_SELECT_ENABLED);\n"
        if seat_select
        else ""
    )
    return f"""package {java_package};

import {root_pkg}.capability.ArchiveStore;
{browse_import}import {root_pkg}.capability.FavoriteStore;
import {root_pkg}.capability.LoyaltyStore;
import {root_pkg}.capability.OrderReviewStore;
import {root_pkg}.capability.OrderStore;
import {root_pkg}.common.PasswordHashes;
import {root_pkg}.service.DmStore;
{seat_import}import {root_pkg}.service.UserStore;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;

/**
 * 启动时挂上表名和开关。
 */
@Component
@Order(0)
public class DomainRuntimeBinder implements ApplicationRunner {{

    private final String archiveCategoryTable = AppPolicy.ARCHIVE_CATEGORY_TABLE;
    private final String archiveItemTable = AppPolicy.ARCHIVE_ITEM_TABLE;
    private final boolean archiveSoftDelete = AppPolicy.ARCHIVE_SOFT_DELETE;
    private final boolean archiveUserPublish = AppPolicy.ARCHIVE_USER_PUBLISH;
    private final boolean archivePublishReview = AppPolicy.ARCHIVE_PUBLISH_REVIEW;
    private final String archiveTagTable = AppPolicy.ARCHIVE_TAG_TABLE;
    private final String archiveItemTagTable = AppPolicy.ARCHIVE_ITEM_TAG_TABLE;

    private final String orderCartTable = AppPolicy.ORDER_CART_TABLE;
    private final String orderTable = AppPolicy.ORDER_TABLE;
    private final String orderLineTable = AppPolicy.ORDER_LINE_TABLE;

    private final boolean walletEnabled = AppPolicy.WALLET_ENABLED;
    private final boolean pointsEnabled = AppPolicy.POINTS_ENABLED;
    private final int pointsEarnPerYuan = AppPolicy.POINTS_EARN_PER_YUAN;
    private final boolean pointsPayEnabled = AppPolicy.POINTS_PAY_ENABLED;
    private final boolean orderReviewEnabled = AppPolicy.ORDER_REVIEW_ENABLED;
    private final boolean favoritesEnabled = AppPolicy.FAVORITES_ENABLED;
    private final boolean shopMarketplace = AppPolicy.SHOP_MARKETPLACE;
    private final boolean dmShopCs = AppPolicy.DM_SHOP_CS;

    /** 新用户默认角色 */
    @Value("${{thesis.register-role:user}}")
    private String registerRole;

    /** 密码存储方式 */
    @Value("${{thesis.password-hash:none}}")
    private String passwordHash;

    /** 下单是否校验库存 */
    @Value("${{thesis.use-quota:true}}")
    private boolean useQuota;

    /** 售后退款申请时限（天）；0 表示不限制 */
    @Value("${{thesis.after-sale-days:0}}")
    private int afterSaleDays;

    /** 是否按多个分类筛选 */
    @Value("${{thesis.multi-category-enabled:false}}")
    private boolean multiCategoryEnabled;

    /** 资料与分类的关联表；不填则不做多分类 */
    @Value("${{thesis.archive-item-category-table:}}")
    private String archiveItemCategoryTable;
{browse_field}
    @Override
    public void run(ApplicationArguments args) {{
        ArchiveStore.bind(archiveCategoryTable, archiveItemTable);
        ArchiveStore.configureSoftDelete(archiveSoftDelete);
        ArchiveStore.configureUserPublish(archiveUserPublish);
        ArchiveStore.configurePublishReview(archivePublishReview);
        ArchiveStore.configureShopMarketplace(shopMarketplace);
        DmStore.configureShopCustomerService(dmShopCs);
        if (archiveTagTable != null && !archiveTagTable.isBlank()) {{
            ArchiveStore.bindTags(archiveTagTable, archiveItemTagTable);
        }}
        ArchiveStore.configureMultiCategory(multiCategoryEnabled);
        if (archiveItemCategoryTable != null && !archiveItemCategoryTable.isBlank()) {{
            ArchiveStore.bindItemCategories(archiveItemCategoryTable);
        }}

        LoyaltyStore.configure(
                walletEnabled,
                pointsEnabled,
                false,
                false,
                false,
                pointsEarnPerYuan,
                100,
                10);
        LoyaltyStore.configurePointsModes(
                pointsPayEnabled,
                false,
                AppPolicy.POINTS_CHECK_IN_ENABLED,
                Math.max(1, AppPolicy.POINTS_CHECK_IN_AMOUNT),
                false,
                "year",
                "all",
                "spend");

        if (orderCartTable != null && !orderCartTable.isBlank()) {{
            OrderStore.bind(orderCartTable, orderTable, orderLineTable, useQuota);
        }} else {{
            OrderStore.unbind();
        }}
        OrderReviewStore.configure(orderReviewEnabled);
        OrderStore.configureLineCustom(false, false, false);
        OrderStore.configureAfterSaleDays(afterSaleDays);
        OrderStore.configureFoodFees(0, 0, 0, 0);

        FavoriteStore.configure(favoritesEnabled);
        FavoriteStore.configureLike(false);
{browse_call}{seat_call}        PasswordHashes.bind(passwordHash);
        UserStore.ensureStaffColumns();
    }}
}}
"""


def write_lean_domain_binder(
    workspace: Path, domain: str, spec: dict[str, Any]
) -> str | None:
    """未挂单据且有订单线：整文件重写交易态 binder。其它包暂只瘦 AppPolicy。"""
    if _ticket_wanted(spec):
        return None
    caps = _caps(spec)
    if "order_lines" not in caps:
        return None
    from app.bake.java_package import java_package_of_file, resolve_student_config_java

    path = resolve_student_config_java(workspace, "DomainRuntimeBinder")
    if path is None:
        java_root = workspace / "backend" / "src" / "main" / "java"
        hits = list(java_root.rglob("DomainRuntimeBinder.java")) if java_root.is_dir() else []
        if not hits:
            return None
        path = hits[0]
    pkg = java_package_of_file(workspace, path)
    path.write_text(
        render_trade_domain_binder(
            pkg,
            browse_history="browse_history" in caps,
            seat_select="seat_select" in caps,
        ),
        encoding="utf-8",
    )
    return str(path.relative_to(workspace)).replace("\\", "/")


def lean_policy_surface(
    workspace: Path, spec: dict[str, Any] | None = None
) -> list[str]:
    """写 lean AppPolicy；交易包整文件重写 binder（禁止正则剜肉）。"""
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
    domain = _domain(spec) or "DOM-UNKNOWN"

    if write_lean_app_policy(workspace, domain, spec) is not None:
        notes.append("scrub:AppPolicy.lean")

    rel = write_lean_domain_binder(workspace, domain, spec)
    if rel:
        notes.append(f"scrub:binder.rewrite:{rel}")

    # 未挂单据：清掉单据资源 JSON，禁止 ZIP 里留 domain-ticket-*
    if not _ticket_wanted(spec):
        res = workspace / "backend" / "src" / "main" / "resources"
        for name in ("domain-ticket-columns.json", "domain-ticket-copy.json"):
            p = res / name
            if p.is_file():
                p.unlink()
                notes.append(f"scrub:purge:{name}")

    notes.extend(scrub_workbench_ticket_branding(workspace, spec))
    notes.extend(scrub_archive_foreign_markers(workspace, spec))
    notes.extend(scrub_archive_ticket_json_ref(workspace, spec))
    notes.extend(scrub_checkin_fallback_copy(workspace, spec))
    notes.extend(scrub_ai_foreign_category_hints(workspace, spec))
    notes.extend(scrub_login_factory_dom_pattern(workspace))

    # 先瘦 binder（异域/未挂单据字段），再按残余引用补常量；顺序反了会把异域常量又补回策略面
    java_root = workspace / "backend" / "src" / "main" / "java"
    if java_root.is_dir():
        lean_keep = set(lean_app_policy_values(domain, spec))
        trimmed = slim_domain_runtime_binder(
            workspace, keep_consts=lean_keep, keep_ticket=_ticket_wanted(spec)
        )
        if trimmed:
            notes.append(f"scrub:binder_slim:{trimmed}")

    # 补齐 binder/鉴权仍引用、但 collect 未写出的 AppPolicy 常量
    java_root = workspace / "backend" / "src" / "main" / "java"
    if java_root.is_dir():
        values = lean_app_policy_values(domain, spec)
        keep = set(values)
        refs = _scan_app_policy_refs(java_root)
        missing = refs - keep
        if missing:
            defaults = default_values()
            for name in missing:
                values[name] = defaults.get(name, False)
            values = align_enabled_flags_to_stores(workspace, values)
            from app.bake.java_package import (
                java_package_of_file,
                resolve_student_config_java,
            )
            from app.bake.runtime_policy import POLICY_CLASS, POLICY_PACKAGE

            path = resolve_student_config_java(workspace, POLICY_CLASS)
            if path is not None:
                text = render(values, lean=True)
                pkg = java_package_of_file(workspace, path)
                if pkg != POLICY_PACKAGE:
                    text = text.replace(
                        f"package {POLICY_PACKAGE};", f"package {pkg};", 1
                    )
                path.write_text(text, encoding="utf-8")
                notes.append("scrub:AppPolicy.lean_fill_refs")
    return notes


# ---------------------------------------------------------------------------
# 探针面：工作台 / Archive / AI / 登录（全包出厂必须过）
# ---------------------------------------------------------------------------

_FOREIGN_ARCHIVE_MARKERS = (
    "parkingMutex",
    "parking_mutex",
    "examPassMin",
    "exam_pass_min",
    "查寝",
)

_LIBRARY_HINT_NEEDLES = ("借阅", '"馆"', "contains(\"馆\")", "contains(\"借\")")
_REPAIR_HINT_NEEDLES = ("水电", "门禁", "事假")


def _strip_balanced_vue_template(text: str, open_pat: str) -> str:
    """删掉以 open_pat 开头的一层 <template>...</template>（含嵌套 template）。"""
    m = re.search(open_pat, text)
    if not m:
        return text
    start = m.start()
    i = m.end()
    depth = 1
    while i < len(text) and depth > 0:
        nxt_open = text.find("<template", i)
        nxt_close = text.find("</template>", i)
        if nxt_close < 0:
            break
        if nxt_open >= 0 and nxt_open < nxt_close:
            depth += 1
            i = nxt_open + len("<template")
        else:
            depth -= 1
            i = nxt_close + len("</template>")
    if depth != 0:
        return text
    return text[:start] + text[i:]


def scrub_workbench_ticket_branding(
    workspace: Path, spec: dict[str, Any]
) -> list[str]:
    """无单据包：工作台改名 AdminDashboard，并剃掉 ticket_flow 待办块。"""
    if _ticket_wanted(spec):
        return []
    notes: list[str] = []
    java_root = workspace / "backend" / "src" / "main" / "java"
    fe = workspace / "frontend" / "src"

    if java_root.is_dir():
        for old in list(java_root.rglob("TicketDashboardController.java")):
            raw = old.read_text(encoding="utf-8")
            new = raw.replace(
                "TicketDashboardController", "AdminDashboardController"
            )
            # 无单据时 TicketStore 已 prune；再清显式单据调用残留
            new = re.sub(
                r"(?ms)^\s*try\s*\{\s*TicketStore\.maybeNotifyWeekReports\([^;]*;\s*\}\s*catch\s*\([^)]*\)\s*\{\s*\}\s*",
                "",
                new,
            )
            new_path = old.with_name("AdminDashboardController.java")
            new_path.write_text(new, encoding="utf-8")
            if new_path.resolve() != old.resolve():
                old.unlink(missing_ok=True)
            notes.append("scrub:workbench:AdminDashboardController")

    if fe.is_dir():
        for old in list(fe.rglob("TicketDashboard.vue")):
            raw = old.read_text(encoding="utf-8")
            new = _strip_balanced_vue_template(
                raw,
                r'<template\s+v-else-if="caps\.includes\(\s*[\'\"]ticket_flow[\'\"]\s*\)"\s*>',
            )
            new = new.replace("TicketDashboard", "AdminDashboard")
            new_path = old.with_name("AdminDashboard.vue")
            new_path.write_text(new, encoding="utf-8")
            if new_path.resolve() != old.resolve():
                old.unlink(missing_ok=True)
            notes.append("scrub:workbench:AdminDashboard.vue")

        router = fe / "router" / "index.js"
        if router.is_file():
            rt = router.read_text(encoding="utf-8")
            nt = rt.replace(
                "views/admin/TicketDashboard.vue",
                "views/admin/AdminDashboard.vue",
            )
            if nt != rt:
                router.write_text(nt, encoding="utf-8")
                notes.append("scrub:workbench:router")
    return notes


def scrub_archive_foreign_markers(
    workspace: Path, spec: dict[str, Any]
) -> list[str]:
    """非停车/考试/宿舍域：剃 ArchiveStore 里 parking/exam/查寝 死映射与注释。"""
    domain = _domain(spec).upper()
    caps = _caps(spec)
    keep_parking = "PARKING" in domain or "carpass" in caps or "parking" in caps
    keep_exam = "EXAM" in domain or "exam" in caps
    keep_dorm = "DORM" in domain or "CHECKIN" in domain or "dorm" in domain.lower()
    if keep_parking and keep_exam and keep_dorm:
        return []

    java_root = workspace / "backend" / "src" / "main" / "java"
    if not java_root.is_dir():
        return []
    notes: list[str] = []
    for path in java_root.rglob("ArchiveStore.java"):
        raw = path.read_text(encoding="utf-8")
        new = raw
        if not keep_parking:
            new = re.sub(
                r"(?m)^\s*patchOptInt\([^;]*parkingMutex[^;]*;\s*\n", "", new
            )
            new = re.sub(
                r"(?m)^\s*putOptInt\([^;]*parking_mutex[^;]*;\s*\n", "", new
            )
        if not keep_exam:
            new = re.sub(
                r"(?m)^\s*patchOptInt\([^;]*examPassMin[^;]*;\s*\n", "", new
            )
            new = re.sub(
                r"(?m)^\s*putOptInt\([^;]*exam_pass_min[^;]*;\s*\n", "", new
            )
        if not keep_dorm:
            new = new.replace("查寝窗等：", "有结束时间时：")
            new = new.replace("查寝窗等", "时段结束")
        if new != raw:
            path.write_text(new, encoding="utf-8")
            notes.append("scrub:archive:foreign_markers")
    return notes


_CHECKIN_DENY_OLD = "只能对本寝室的查寝场次登记归寝"
_CHECKIN_DENY_NEUTRAL = "资料与当前场次不匹配，无法登记"
_LOAD_STOCK_FROM_TICKET_RE = re.compile(
    r"(?ms)/\*\*[^*]*domain-ticket-copy\.json[^*]*\*/\s*"
    r"private\s+static\s+void\s+loadStockLabelFromResource\s*\(\s*\)\s*\{[^}]*\}"
)
_LOAD_STOCK_NOOP = (
    "/**\n"
    "     * 库存列默认叫「库存」；有单据时再改文案。\n"
    "     * 无单据包不读单据资源文件。\n"
    "     */\n"
    "    private static void loadStockLabelFromResource() {\n"
    "        // 库存标签走配置。\n"
    "    }"
)


def scrub_archive_ticket_json_ref(
    workspace: Path, spec: dict[str, Any]
) -> list[str]:
    """无单据：ArchiveStore 不得再 load domain-ticket-copy.json。"""
    if _ticket_wanted(spec):
        return []
    java_root = workspace / "backend" / "src" / "main" / "java"
    if not java_root.is_dir():
        return []
    notes: list[str] = []
    for path in java_root.rglob("ArchiveStore.java"):
        raw = path.read_text(encoding="utf-8")
        if "domain-ticket-" not in raw:
            continue
        new = _LOAD_STOCK_FROM_TICKET_RE.sub(_LOAD_STOCK_NOOP, raw)
        # 兜底：仍残留文件名则整段方法改空实现 + 去注释里的资源名
        if "domain-ticket-" in new:
            new = re.sub(
                r"(?ms)private\s+static\s+void\s+loadStockLabelFromResource\s*\(\s*\)\s*\{.*?\}",
                "private static void loadStockLabelFromResource() {\n"
                "        // 库存标签走配置。\n"
                "    }",
                new,
            )
            new = new.replace("domain-ticket-copy.json", "单据文案资源")
            new = new.replace("domain-ticket-columns.json", "单据列资源")
            new = new.replace("domain-ticket-", "domain-removed-")
        if new != raw:
            path.write_text(new, encoding="utf-8")
            notes.append("scrub:archive:ticket_json_ref")
    return notes


def scrub_checkin_fallback_copy(
    workspace: Path, spec: dict[str, Any]
) -> list[str]:
    """非查寝/宿舍域：剃查寝兜底文案与注释（ArchiveBrowse / profileRoomMatch 等）。"""
    domain = _domain(spec)
    dom_u = domain.upper()
    keep_dorm = "DORM" in dom_u or "CHECKIN" in dom_u or "dorm" in domain.lower()
    if keep_dorm:
        return []
    notes: list[str] = []
    roots: list[Path] = []
    java_root = workspace / "backend" / "src" / "main" / "java"
    fe_src = workspace / "frontend" / "src"
    if java_root.is_dir():
        roots.append(java_root)
    if fe_src.is_dir():
        roots.append(fe_src)

    replacements = (
        (_CHECKIN_DENY_OLD, _CHECKIN_DENY_NEUTRAL),
        ("查寝默认楼栋/房间；实习绑岗可配单位/岗位", "资料键↔档案列（楼栋/房间或单位/岗位）"),
        ("（查寝默认楼栋/房间；实习绑岗可配单位/岗位）", "（资料键↔档案列）"),
        ("只能对本寝室的查寝场次登记归寝", _CHECKIN_DENY_NEUTRAL),
        ("请选择查寝对象", "请选择登记对象"),
        ("查寝/办理窗口已结束", "办理窗口已结束"),
        ("查寝等：", "绑档校验："),
        ("查寝窗等：", "有结束时间时："),
        ("查寝窗等", "时段结束"),
        ("非借阅到期/SLA", "非到期/SLA"),
    )

    for root in roots:
        patterns = ("*.java", "*.js", "*.vue") if root == java_root else ("*.js", "*.vue")
        files: list[Path] = []
        for pat in patterns:
            files.extend(root.rglob(pat))
        for path in files:
            try:
                raw = path.read_text(encoding="utf-8")
            except OSError:
                continue
            if "查寝" not in raw and _CHECKIN_DENY_OLD not in raw:
                continue
            new = raw
            for old, rep in replacements:
                new = new.replace(old, rep)
            # 仍残留「查寝」：注释/字符串里硬擦成「登记」
            if "查寝" in new:
                new = new.replace("查寝", "登记")
            if new != raw:
                path.write_text(new, encoding="utf-8")
                notes.append(
                    f"scrub:checkin_copy:{path.relative_to(workspace).as_posix()}"
                )
    return notes


def scrub_ai_foreign_category_hints(
    workspace: Path, spec: dict[str, Any]
) -> list[str]:
    """按域剃 AI 图片品类映射里的异域返回值（借阅/水电/门禁等）。"""
    domain = _domain(spec).upper()
    caps = _caps(spec)
    keep_library = "LIBRARY" in domain or "BOOK" in domain or "borrow" in caps
    keep_repair = "REPAIR" in domain or "repair" in caps or "ticket_flow" in caps
    java_root = workspace / "backend" / "src" / "main" / "java"
    if not java_root.is_dir():
        return []
    notes: list[str] = []
    for path in java_root.rglob("AiAssistantStore.java"):
        raw = path.read_text(encoding="utf-8")
        new = raw
        if not keep_library:
            new = re.sub(
                r"(?ms)^\s*if\s*\(\s*f\.contains\(\"书\"\).*?return \"检索\";\s*\}\s*",
                "",
                new,
            )
            new = re.sub(
                r"(?ms)^\s*if\s*\(\s*f\.contains\(\"借\"\).*?return \"借阅\";\s*\}\s*",
                "",
                new,
            )
            new = re.sub(
                r"(?ms)^\s*if\s*\(\s*f\.contains\(\"教材\"\).*?return \"教材教辅\";\s*\}\s*",
                "",
                new,
            )
        if not keep_repair:
            new = re.sub(
                r"(?ms)^\s*if\s*\(\s*f\.contains\(\"修\"\).*?return \"水电\";\s*\}\s*",
                "",
                new,
            )
            new = re.sub(
                r"(?ms)^\s*if\s*\(\s*f\.contains\(\"门禁\"\).*?return \"门禁\";\s*\}\s*",
                "",
                new,
            )
            new = re.sub(
                r"(?ms)^\s*if\s*\(\s*f\.contains\(\"假\"\).*?return \"事假类\";\s*\}\s*",
                "",
                new,
            )
        # 交易/农产：补特产映射（若尚无）
        if (
            ("order_lines" in caps or "SHOP" in domain or "AGRI" in domain)
            and 'return "畜禽蛋奶"' not in new
            and 'return "特产"' not in new
        ):
            new = new.replace(
                '        if (f.contains("粮") || f.contains("油") || f.contains("米") || f.contains("面")) {\n'
                '            return "粮油";\n'
                "        }\n",
                '        if (f.contains("粮") || f.contains("油") || f.contains("米") || f.contains("面")) {\n'
                '            return "粮油";\n'
                "        }\n"
                '        if (f.contains("肉") || f.contains("禽") || f.contains("蛋") || f.contains("奶")) {\n'
                '            return "畜禽蛋奶";\n'
                "        }\n"
                '        if (f.contains("茶") || f.contains("菌") || f.contains("菇")) {\n'
                '            return "特产";\n'
                "        }\n",
            )
        if new != raw:
            path.write_text(new, encoding="utf-8")
            notes.append("scrub:ai:category_hints")
    return notes


_LOGIN_MATERIAL_IF = re.compile(
    r"[ \t]*//[^\n]*材料文件名[^\n]*\n"
    r"[ \t]*if\s*\(\s*/【材料[\s\S]*?\)\s*\{\s*"
    r"return '[^']*';\s*\}\s*\n"
)


def scrub_login_factory_dom_pattern(workspace: Path) -> list[str]:
    """登录页源码不留开题/DOM 字样。脏说明在写出配置时已经换成普通句子。"""
    fe = workspace / "frontend" / "src" / "views" / "Login.vue"
    if not fe.is_file():
        return []
    raw = fe.read_text(encoding="utf-8")
    new = _LOGIN_MATERIAL_IF.sub("", raw)
    new = new.replace(
        r"/【材料[:：]|开题报告|\d{1,2}-DOM-|DOM-[A-Z]{2,}|\.txt[】\]]|题目[:：]|毕业设计/",
        "",
    )
    new = new.replace(
        r"/【材料[:：]|开题报告|\.txt[】\]]|题目[:：]|毕业设计/",
        "",
    )
    if new != raw:
        fe.write_text(new, encoding="utf-8")
        return ["scrub:login:dom_pattern"]
    return []
