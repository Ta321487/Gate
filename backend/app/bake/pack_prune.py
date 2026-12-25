"""学生包胖骨架裁剪：按本题 capabilities 删除未挂岛源码，并改写残留引用。

P0：ZIP/工作区不得再堆盲盒/考试/选座等本题未开岛的 Store/Controller/Vue。
删类后须同步改写 OrderStore / DomainRuntimeBinder / router 等硬引用，否则 mvn/vite 红。

分家（DAG，分册不回指本文件）：
- ``pack_workspace`` — fe/java 路径
- ``pack_islands`` — Island 表 / 工作台豁免 / invite
- ``pack_source_rewrite`` — Java/路由剥离助手
- ``pack_health`` — 前端断引用 / 价筛拧了 / 断 Store
- ``pack_factory_notes`` — 工厂注记 / 异域注释 / 品牌
- ``pack_schema_gate`` — schema/thicken 闸
- ``pack_lean_gate`` — p3lean / 壳 chrome
本文件：常驻登记、``prune_student_pack`` 编排、表面 reseal；对外再导出。
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path
from typing import Any

from app.services.project_disk import remove_tree_reliable
from app.bake.pack_workspace import _fe_src, _java_root
from app.bake.pack_health import (
    _fe_import_rels,
    _fe_norm_import_path,
    _fe_reachable_and_missing,
    _fe_seed_rels,
    scan_archive_price_filter_fe_be_mismatch,
    scan_dangling_java_store_refs,
    scan_missing_frontend_imports,
    scan_missing_frontend_named_exports,
)
from app.bake.pack_islands import (
    Island,
    _INVITE_JAVA_RELS,
    _INVITE_VUE_RELS,
    _ISLANDS,
    _WORKBENCH_KEEP_JAVA,
    _WORKBENCH_KEEP_VUE,
    _caps,
    _domain,
    _invite_wanted,
    _is_workbench_keep,
    _should_keep,
)
from app.bake.pack_source_rewrite import (
    _cleanup_router_holes,
    collapse_unused_route_shells,
    _collapse_and_false_guards,
    _passthrough_enricher,
    _remove_balanced_if_false,
    _remove_getschema_if_blocks,
    _remove_if_null_stmts,
    _remove_unreferenced_private_static_methods,
    _replace_type_calls,
    _scrub_frontend_killed_refs,
    _scrub_killed_imports_in_text,
    _scrub_router_vue_imports,
    _skip_balanced,
    _skip_js_braces,
    _skip_stmt_end,
    _strip_router_enrichers,
    _strip_ticket_policy,
    _strip_type_usages,
)
# 工厂注记 / 异域注释 / 品牌
from app.bake.pack_factory_notes import (
    scan_baseline_factory_notes,
    scan_factory_notes_leaks,
    scan_foreign_domain_comment_leaks,
    scan_pack_branding_leaks,
    scan_skeleton_factory_notes,
    scrub_factory_notes_from_source,
    scrub_factory_notes_in_workspace,
    scrub_foreign_domain_comments_from_source,
    scrub_foreign_domain_comments_in_workspace,
    scrub_pack_branding,
    scrub_pack_hygiene,
)
# schema/thicken 闸
from app.bake.pack_schema_gate import (
    SchemaGate,
    _PARKING_PASS_JAVA_RELS,
    _PARKING_PASS_VUE_RELS,
    _SCHEMA_GATES,
    _parking_pass_wanted,
    _prune_schema_gate,
    _schema_gate_wanted,
    _scrub_schema_gate_java,
    _spec_schema,
    _spec_thicken,
)
# p3lean / 壳件（不回指本文件）
from app.bake.pack_lean_gate import (
    _prune_portal_side_rail,
    evaluate_pack_lean_gate,
    prune_shell_chrome_in_workspace,
    scan_forbidden_island_files,
    scan_shell_chrome_leaks,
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






def _delete_rel(root: Path, rel: str, deleted: list[str]) -> None:
    path = root / rel.replace("\\", "/")
    if path.is_file() or path.is_dir():
        # 与整树删除同口径：Windows 短锁重试（project_disk.remove_tree_reliable）
        remove_tree_reliable(path)
        deleted.append(rel)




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


def _page_companions(vue_rel: str) -> list[str]:
    """与页面同目录的拆分文件。删了 .vue 不带上它们，盘上就剩孤儿。"""
    rel = vue_rel.replace("\\", "/")
    if not rel.endswith(".vue"):
        return []
    stem = rel[: -len(".vue")]
    return [stem + ".setup.js", stem + ".css"]


def _sweep_unreachable_frontend(fe: Path) -> list[str]:
    """删掉 router 与存活页面都引用不到的 views/components（交源码观感）。"""
    if not (fe / "router" / "index.js").is_file():
        return []
    reachable, _missing = _fe_reachable_and_missing(fe)

    deleted: list[str] = []

    def _drop(path: Path) -> None:
        rel = path.relative_to(fe).as_posix()
        if rel in reachable or _is_workbench_keep(rel, kind="vue"):
            return
        remove_tree_reliable(path)
        deleted.append(rel)

    for folder in ("views", "components"):
        root = fe / folder
        if not root.is_dir():
            continue
        for p in sorted(root.rglob("*.vue")):
            _drop(p)
    # 页面删掉之后同名 setup/css 才不可达，须重算再扫
    reachable, _missing = _fe_reachable_and_missing(fe)
    for folder in ("views", "components"):
        root = fe / folder
        if not root.is_dir():
            continue
        for p in sorted(root.rglob("*")):
            if not p.is_file():
                continue
            name = p.name
            if not (name.endswith(".setup.js") or name.endswith(".css")):
                continue
            _drop(p)
    return deleted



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
    # lean 会整文件重写 Binder，必须在那之后再抹注记，否则「空串表示未启用」一类句子重新进包。
    from app.bake.policy_lean import lean_policy_surface

    notes.extend(lean_policy_surface(workspace, spec))
    # 本函数最后一步必须是洁净抹除。lean 及以后禁止再写学生源码。
    notes.extend(scrub_pack_hygiene(workspace, spec))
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
    # 断引用、字幕都写完之后再抹一次。这是进 p3lean 前的最后一次写学生源码。
    for rel in scrub_pack_hygiene(Path(workspace), spec):
        reseal.setdefault("surface_notes", []).append(f"hygiene-last:{rel}")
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
                for comp in _page_companions(rel_n):
                    cp = fe / comp
                    if cp.is_file():
                        remove_tree_reliable(cp)
                        deleted.append(f"vue-companion:{comp}")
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
        if router.is_file():
            from app.bake.menu_routes import shell_kind

            rt = router.read_text(encoding="utf-8")
            nt = collapse_unused_route_shells(rt, shell_kind(sorted(caps)))
            if nt != rt:
                router.write_text(nt, encoding="utf-8")
                deleted.append(f"router-shell:{shell_kind(sorted(caps))}")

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


