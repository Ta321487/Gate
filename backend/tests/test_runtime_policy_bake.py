# -*- coding: utf-8 -*-
"""非单据策略：AppPolicy 骨架↔渲染器一致；binder 无 sunk yml 占位。"""

from __future__ import annotations

from pathlib import Path

from app.bake.engine_bake import _patch_thesis_yml
from app.bake.runtime_policy import KEEP_YML_KEYS, SINK_YML_KEYS, collect, render


def test_skeleton_app_policy_matches_renderer():
    """三棵树骨架的 AppPolicy 必须与渲染器默认版逐字一致（防止手改漂移）。"""
    from app.bake.runtime_policy import POLICY_REL, render as render_app

    repo = Path(__file__).resolve().parents[2]
    expected = render_app({})
    for tag, tree in (
        ("baseline", "skeletons/baseline"),
        ("mybatis", "skeletons/overlays/persistence-mybatis"),
        ("jpa", "skeletons/overlays/persistence-jpa"),
    ):
        text = (repo / tree / POLICY_REL).read_text(encoding="utf-8")
        assert text == expected, f"{tag} 骨架 AppPolicy 与渲染器不一致"


def test_binder_reads_app_policy_not_yml():
    """binder 不再持有已下沉的 thesis.* 占位，改读 AppPolicy 常量。"""
    repo = Path(__file__).resolve().parents[2]
    rel = "backend/src/main/java/com/thesis/config/DomainRuntimeBinder.java"
    for tag, tree in (
        ("baseline", "skeletons/baseline"),
        ("mybatis", "skeletons/overlays/persistence-mybatis"),
        ("jpa", "skeletons/overlays/persistence-jpa"),
    ):
        text = (repo / tree / rel).read_text(encoding="utf-8")
        for key in SINK_YML_KEYS:
            assert f"thesis.{key}" not in text, f"{tag} still has thesis.{key}"
        assert "AppPolicy." in text, tag
        # 与 TicketPolicy 分工：单据键不得出现在 AppPolicy 引用侧误吞
        assert "TicketPolicy." in text, tag


def test_binder_app_policy_refs_subset_of_renderer():
    """binder 引用的 AppPolicy.X 必须都在 FIELDS/FLAG_KEYS 里，否则 bake 一写 AppPolicy 就 javac 红。"""
    import re

    from app.bake.runtime_policy import all_fields

    repo = Path(__file__).resolve().parents[2]
    known = {f[1] for f in all_fields()}
    rel = "backend/src/main/java/com/thesis/config/DomainRuntimeBinder.java"
    bad: list[str] = []
    for tag, tree in (
        ("baseline", "skeletons/baseline"),
        ("mybatis", "skeletons/overlays/persistence-mybatis"),
        ("jpa", "skeletons/overlays/persistence-jpa"),
    ):
        text = (repo / tree / rel).read_text(encoding="utf-8")
        refs = set(re.findall(r"AppPolicy\.(\w+)", text))
        miss = sorted(refs - known)
        if miss:
            bad.append(f"{tag}: {', '.join(miss)}")
    assert not bad, "binder 引用了渲染器没有的 AppPolicy 常量:\n" + "\n".join(bad)


def test_thesis_yml_no_longer_emits_sunk_keys():
    """下沉键不得再出现在 application.yml thesis 段。"""
    from app.bake.catalog import DOMAINS
    from app.bake.domains import DOMAIN_CAPABILITIES

    text = "thesis:\n  title: demo\n"
    for dom in (
        "DOM-LIBRARY",
        "DOM-SHOP",
        "DOM-EXAM",
        "DOM-CINEMA",
        "DOM-GRADE",
        "DOM-HOSPITAL",
        "DOM-PARKING",
        "DOM-MEETING",
        "DOM-SALON",
        "DOM-HOTEL",
    ):
        out = _patch_thesis_yml(
            text,
            dom,
            {
                "title": "demo",
                "capabilities": list(DOMAIN_CAPABILITIES.get(dom) or []),
                "runtime": dict((DOMAINS.get(dom) or {}).get("runtime") or {}),
                "schema": {},
            },
        )
        for key in SINK_YML_KEYS:
            assert f"{key}:" not in out, f"{dom} yml still has {key}"
        assert "title:" in out
        assert "register-role:" in out
        assert "password-hash:" in out
        assert "allow-appoint-from-users:" in out


def test_library_archive_tables_land_in_app_policy():
    spec = {
        "capabilities": ["archive", "ticket_flow", "quota"],
        "runtime": {
            "archive_category_table": "category",
            "archive_item_table": "book",
        },
        "schema": {"entities": {"archive": {}}},
    }
    policy = collect("DOM-LIBRARY", spec)
    assert policy["ARCHIVE_CATEGORY_TABLE"] == "category"
    assert policy["ARCHIVE_ITEM_TABLE"] == "book"
    java = render(policy)
    assert 'ARCHIVE_CATEGORY_TABLE = "category"' in java
    assert "class AppPolicy" in java


def test_marketplace_dm_forces_dm_shop_cs_even_without_flag():
    """多店 + dm：即使 schema 漏落 dmShopCs，AppPolicy 也须收窄店铺客服。"""
    policy = collect(
        "DOM-SHOP",
        {
            "capabilities": ["archive", "order_lines", "dm"],
            "runtime": {
                "archive_category_table": "category",
                "archive_item_table": "product",
            },
            "schema": {"shopMarketplace": True, "entities": {"archive": {}}},
        },
    )
    assert policy.get("DM_SHOP_CS") is True
    assert policy.get("SHOP_MARKETPLACE") is True


def test_app_policy_render_no_factory_tone_javadoc():
    """AppPolicy 类头不得再写「按本课题需求生成 / 业务口径」工厂腔。"""
    java = render(lean=False)
    assert "按本课题需求生成" not in java
    assert "业务口径" not in java
    assert "本课题业务规则" not in java
    assert "表名、数量上限和功能开关" in java
    assert "功能开关（按本课题启用）" not in java
    assert "表位" not in java
    assert "物理抹掉" not in java
    assert "空串表示" not in java


def test_lean_render_omits_foreign_flags_for_shop():
    """交付 lean：农产/商城不得再写出医院/文库等异域 false 开关。"""
    from app.bake.policy_lean import lean_app_policy_values

    spec = {
        "domain": "DOM-SHOP",
        "capabilities": [
            "archive",
            "order_lines",
            "wallet",
            "order_review",
            "favorites",
            "dm",
        ],
        "runtime": {
            "archive_category_table": "category",
            "archive_item_table": "product",
            "order_cart_table": "cart_line",
            "order_table": "biz_order",
            "order_line_table": "order_line",
        },
        "schema": {
            "shopMarketplace": True,
            "dmShopCs": True,
            "entities": {"archive": {"softDelete": True}},
        },
    }
    values = lean_app_policy_values("DOM-SHOP", spec)
    java = render(values, lean=True)
    assert "SHOP_MARKETPLACE = true" in java
    assert "DM_SHOP_CS = true" in java
    assert "HOSPITAL_WAITLIST_ENABLED" not in java
    assert "HOTEL_NOTICE_REQUIRED" not in java
    assert "DOCLIB_ENABLED" not in java
    assert "EXAM_ENABLED" not in java
    assert "AUTH_LOCK_MAX_ATTEMPTS" in java


def test_trade_binder_render_has_no_ticket_or_foreign_yml():
    from app.bake.policy_lean import render_trade_domain_binder

    out = render_trade_domain_binder("com.campus.agri_mall.config")
    assert "class DomainRuntimeBinder" in out
    assert "TicketPolicy" not in out
    assert "enableTicket" not in out
    assert "thesis.exam-" not in out
    assert "thesis.blind-box" not in out
    assert "thesis.no-casual-refund" not in out
    assert "thesis.line-custom" not in out
    assert "HOSPITAL" not in out
    assert "OrderStore.bind" in out
    assert "DmStore.configureShopCustomerService" in out
    assert "AppPolicy.WALLET_ENABLED" in out
    assert "AppPolicy.POINTS_CHECK_IN_ENABLED" in out
    assert "thesis.use-quota" in out
    assert "thesis.after-sale-days" in out
    assert "BrowseHistoryStore" not in out
    assert "SeatStore" not in out
    mounted = render_trade_domain_binder(
        "com.campus.agri_mall.config", browse_history=True
    )
    assert "BrowseHistoryStore.configure" in mounted
    seated = render_trade_domain_binder(
        "com.campus.perf_ticket_seat.config", seat_select=True
    )
    assert "SeatStore.configure(AppPolicy.SEAT_SELECT_ENABLED)" in seated
    assert "import com.campus.perf_ticket_seat.service.SeatStore;" in seated


def test_partial_runtime_uses_catalog_item_table_not_skeleton_default():
    """残缺 runtime 仍跟域目录表名：商城 product、点餐 dish、影院 cinema_show、图书才是 book。"""
    from app.bake.catalog import DOMAINS
    from app.bake.policy_lean import lean_app_policy_values, scan_policy_lean_leaks
    from app.bake.runtime_policy import collect

    cases = (
        ("DOM-SHOP", "product"),
        ("DOM-FOOD", "dish"),
        ("DOM-CINEMA", "cinema_show"),
        ("DOM-LIBRARY", "book"),
    )
    for domain, item in cases:
        cat = ((DOMAINS.get(domain) or {}).get("runtime") or {}).get(
            "archive_item_table"
        )
        assert cat == item, domain
        spec = {
            "domain": domain,
            "capabilities": ["archive"],
            "runtime": {"enable_ticket": False},
        }
        got = collect(domain, spec)
        assert got["ARCHIVE_ITEM_TABLE"] == item, domain
        lean = lean_app_policy_values(domain, spec)
        assert lean["ARCHIVE_ITEM_TABLE"] == item, domain
        java = render(lean, lean=True)
        assert f'ARCHIVE_ITEM_TABLE = "{item}"' in java, domain


def test_order_review_store_present_cannot_leave_flag_off(tmp_path: Path):
    from app.bake.policy_lean import (
        align_enabled_flags_to_stores,
        scan_policy_lean_leaks,
        write_lean_app_policy,
    )

    java = tmp_path / "backend/src/main/java/com/campus/demo"
    (java / "capability").mkdir(parents=True)
    (java / "config").mkdir(parents=True)
    (java / "controller").mkdir(parents=True)
    (java / "capability" / "OrderReviewStore.java").write_text(
        "class OrderReviewStore {}\n", encoding="utf-8"
    )
    (java / "config" / "AppPolicy.java").write_text(
        "package com.campus.demo.config;\npublic final class AppPolicy {}\n",
        encoding="utf-8",
    )
    spec = {
        "domain": "DOM-SHOP",
        "capabilities": ["archive", "order_lines"],
        "runtime": {"enable_ticket": False},
    }
    write_lean_app_policy(tmp_path, "DOM-SHOP", spec)
    text = (java / "config" / "AppPolicy.java").read_text(encoding="utf-8")
    assert "ORDER_REVIEW_ENABLED = true" in text
    assert not any(
        x.startswith("app_policy_flag_off:ORDER_REVIEW_ENABLED")
        for x in scan_policy_lean_leaks(tmp_path, spec)
    )
    (java / "config" / "AppPolicy.java").write_text(
        "public static final boolean ORDER_REVIEW_ENABLED = false;\n",
        encoding="utf-8",
    )
    leaks = scan_policy_lean_leaks(tmp_path, spec)
    assert "app_policy_flag_off:ORDER_REVIEW_ENABLED" in leaks
    vals = align_enabled_flags_to_stores(tmp_path, {"ORDER_REVIEW_ENABLED": False})
    assert vals["ORDER_REVIEW_ENABLED"] is True


def test_p3lean_flags_any_catalog_table_mismatch(tmp_path: Path):
    from app.bake.policy_lean import scan_policy_lean_leaks

    java = (
        tmp_path
        / "backend/src/main/java/com/campus/demo/config"
    )
    java.mkdir(parents=True)
    (java / "AppPolicy.java").write_text(
        'public static final String ARCHIVE_ITEM_TABLE = "dish";\n'
        'public static final String ARCHIVE_CATEGORY_TABLE = "category";\n',
        encoding="utf-8",
    )
    spec = {
        "domain": "DOM-CINEMA",
        "capabilities": ["archive", "order_lines"],
        "runtime": {"enable_ticket": False},
    }
    leaks = scan_policy_lean_leaks(tmp_path, spec)
    assert any(
        x.startswith("app_policy_table:ARCHIVE_ITEM_TABLE:dish!=cinema_show")
        for x in leaks
    ), leaks


def test_lean_order_pack_keeps_trade_binder_consts():
    from app.bake.policy_lean import lean_app_policy_values, scan_policy_lean_leaks

    spec = {
        "domain": "DOM-SHOP",
        "capabilities": ["order_lines", "archive", "wallet", "dm_shop_cs"],
        "runtime": {"enable_ticket": False},
    }
    vals = lean_app_policy_values("DOM-SHOP", spec)
    assert "ORDER_REVIEW_ENABLED" in vals
    assert "DM_SHOP_CS" in vals
    assert "SHOP_MARKETPLACE" in vals


def test_scrub_ticket_json_ref_and_checkin_copy(tmp_path: Path):
    from app.bake.policy_lean import (
        scrub_archive_ticket_json_ref,
        scrub_checkin_fallback_copy,
        scan_policy_lean_leaks,
    )

    java = tmp_path / "backend/src/main/java/com/campus/demo/capability"
    java.mkdir(parents=True)
    (java / "ArchiveStore.java").write_text(
        "/** 单据文案见 domain-ticket-copy.json；无单据域也会有 stockLabel */\n"
        "private static void loadStockLabelFromResource() {\n"
        "    Map root = DomainResourceJson.loadObjectMap(\"domain-ticket-copy.json\");\n"
        "}\n",
        encoding="utf-8",
    )
    fe = tmp_path / "frontend/src"
    (fe / "utils").mkdir(parents=True)
    (fe / "views/user").mkdir(parents=True)
    (fe / "utils/profileRoomMatch.js").write_text(
        " * matchProfileRoom 用（查寝默认楼栋/房间；实习绑岗可配单位/岗位）；\n",
        encoding="utf-8",
    )
    (fe / "views/user/ArchiveBrowse.setup.js").write_text(
        "() => ticket.matchProfileDenyMessage || '只能对本寝室的查寝场次登记归寝',\n",
        encoding="utf-8",
    )
    spec = {
        "domain": "DOM-SHOP",
        "capabilities": ["order_lines", "archive"],
        "runtime": {"enable_ticket": False},
    }
    assert scrub_archive_ticket_json_ref(tmp_path, spec)
    assert scrub_checkin_fallback_copy(tmp_path, spec)
    arch = (java / "ArchiveStore.java").read_text(encoding="utf-8")
    assert "domain-ticket-" not in arch
    assert "loadObjectMap" not in arch or "domain-ticket" not in arch
    setup = (fe / "views/user/ArchiveBrowse.setup.js").read_text(encoding="utf-8")
    assert "查寝" not in setup
    assert "资料与当前场次不匹配" in setup
    prof = (fe / "utils/profileRoomMatch.js").read_text(encoding="utf-8")
    assert "查寝" not in prof
    leaks = scan_policy_lean_leaks(tmp_path, spec)
    assert not any("ticket_json" in x or "checkin_copy" in x for x in leaks), leaks


def test_scrub_archive_and_login(tmp_path: Path):
    from app.bake.policy_lean import (
        scrub_archive_foreign_markers,
        scrub_login_factory_dom_pattern,
        scan_policy_lean_leaks,
    )

    java = tmp_path / "backend/src/main/java/com/campus/demo/capability"
    java.mkdir(parents=True)
    (java / "ArchiveStore.java").write_text(
        "patchOptInt(id, patch, \"parkingMutex\", \"parking_mutex\");\n"
        "patchOptInt(id, patch, \"examPassMin\", \"exam_pass_min\");\n"
        "// 查寝窗等：结束前仍可浏览\n"
        "putOptInt(m, rs, \"parking_mutex\", \"parkingMutex\");\n"
        "putOptInt(m, rs, \"exam_pass_min\", \"examPassMin\");\n",
        encoding="utf-8",
    )
    fe = tmp_path / "frontend/src/views"
    fe.mkdir(parents=True)
    (fe / "Login.vue").write_text(
        r"/【材料[:：]|开题报告|\d{1,2}-DOM-|DOM-[A-Z]{2,}|\.txt[】\]]|题目[:：]|毕业设计/.test(raw)",
        encoding="utf-8",
    )
    spec = {
        "domain": "DOM-SHOP",
        "capabilities": ["order_lines"],
        "runtime": {"enable_ticket": False},
    }
    assert scrub_archive_foreign_markers(tmp_path, spec)
    assert scrub_login_factory_dom_pattern(tmp_path)
    arch = (java / "ArchiveStore.java").read_text(encoding="utf-8")
    assert "parking_mutex" not in arch
    assert "exam_pass_min" not in arch
    assert "查寝" not in arch
    login = (fe / "Login.vue").read_text(encoding="utf-8")
    assert "DOM-[A-Z]{2,}" not in login
    assert "开题报告" not in login
    leaks = scan_policy_lean_leaks(tmp_path, spec)
    assert not any(x.startswith("archive_foreign:") for x in leaks)
    assert "login_factory:DOM_pattern" not in leaks


def test_scrub_workbench_renames_ticket_dashboard(tmp_path: Path):
    from app.bake.policy_lean import scrub_workbench_ticket_branding

    java = (
        tmp_path
        / "backend/src/main/java/com/campus/demo/controller"
    )
    java.mkdir(parents=True)
    (java / "TicketDashboardController.java").write_text(
        "package com.campus.demo.controller;\n"
        "public class TicketDashboardController {}\n",
        encoding="utf-8",
    )
    fe = tmp_path / "frontend/src/views/admin"
    fe.mkdir(parents=True)
    (fe / "TicketDashboard.vue").write_text(
        '<template>\n'
        '  <template v-else-if="caps.includes(\'ticket_flow\')">\n'
        "    <div>借阅待办</div>\n"
        "  </template>\n"
        "  <div>订单</div>\n"
        "</template>\n",
        encoding="utf-8",
    )
    router = tmp_path / "frontend/src/router"
    router.mkdir(parents=True)
    (router / "index.js").write_text(
        "import('../views/admin/TicketDashboard.vue')\n", encoding="utf-8"
    )
    notes = scrub_workbench_ticket_branding(
        tmp_path,
        {"domain": "DOM-SHOP", "capabilities": ["order_lines"], "runtime": {"enable_ticket": False}},
    )
    assert notes
    assert (java / "AdminDashboardController.java").is_file()
    assert not (java / "TicketDashboardController.java").is_file()
    assert (fe / "AdminDashboard.vue").is_file()
    vue = (fe / "AdminDashboard.vue").read_text(encoding="utf-8")
    assert "ticket_flow" not in vue
    assert "借阅待办" not in vue
    assert "TicketDashboard" not in (router / "index.js").read_text(encoding="utf-8")


def test_gate_files_accept_renamed_workbench(tmp_path: Path):
    """契约仍写 TicketDashboard 时，收口改名后的 AdminDashboard 算文件在。"""
    from app.bake.gates.evaluate import _has_files

    java = tmp_path / "backend/src/main/java/com/campus/demo/controller"
    java.mkdir(parents=True)
    (java / "AdminDashboardController.java").write_text(
        "package com.campus.demo.controller;\npublic class AdminDashboardController {}\n",
        encoding="utf-8",
    )
    fe = tmp_path / "frontend/src/views/admin"
    fe.mkdir(parents=True)
    (fe / "AdminDashboard.vue").write_text("<template><div>台</div></template>\n", encoding="utf-8")
    ok, missing = _has_files(
        tmp_path,
        [
            "backend/src/main/java/com/thesis/controller/TicketDashboardController.java",
            "frontend/src/views/admin/TicketDashboard.vue",
        ],
    )
    assert ok, missing
