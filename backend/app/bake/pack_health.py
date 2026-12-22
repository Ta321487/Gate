"""出包健康扫描：前端断引用、档案价筛拧了、Java 断 Store。

lean 闸与 prune 编排共用；禁止回指 pack_prune。
"""

from __future__ import annotations

import re
from pathlib import Path

from app.bake.pack_workspace import _fe_src, _java_root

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


