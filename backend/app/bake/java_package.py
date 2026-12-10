"""学生端 Java 包名：按领域区分，避免交付物全是 com.thesis。"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

# domain → (java package, Application 类名, Maven artifactId)
_DOMAIN_JAVA: dict[str, tuple[str, str, str]] = {
    "DOM-LIBRARY": ("com.campus.library", "LibraryApplication", "library-app"),
    "DOM-EQUIP": ("com.campus.equipment", "EquipmentApplication", "equipment-app"),
    "DOM-ASSET": ("com.campus.asset", "AssetApplication", "asset-app"),
    "DOM-CRM": ("com.biz.crm", "CrmApplication", "crm-app"),
    "DOM-EVENT": ("com.campus.event", "EventApplication", "event-app"),
    "DOM-ATTEND": ("com.campus.attend", "AttendApplication", "attend-app"),
    "DOM-FUND": ("com.campus.fund", "FundApplication", "fund-app"),
    "DOM-LABSAFE": ("com.campus.labsafe", "LabsafeApplication", "labsafe-app"),
    "DOM-RECRUIT": ("com.campus.recruit", "RecruitApplication", "recruit-app"),
    "DOM-DATING": ("com.campus.dating", "DatingApplication", "dating-app"),
    "DOM-GRADE": ("com.campus.grade", "GradeApplication", "grade-app"),
    "DOM-INTERN": ("com.campus.intern", "InternApplication", "intern-app"),
    "DOM-PARCEL": ("com.campus.parcel", "ParcelApplication", "parcel-app"),
    "DOM-SEAL": ("com.campus.seal", "SealApplication", "seal-app"),
    "DOM-FLEET": ("com.campus.fleet", "FleetApplication", "fleet-app"),
    "DOM-CERT": ("com.campus.cert", "CertApplication", "cert-app"),
    "DOM-PROMO": ("com.campus.promo", "PromoApplication", "promo-app"),
    "DOM-FITOUT": ("com.campus.fitout", "FitoutApplication", "fitout-app"),
    "DOM-ACAD": ("com.campus.acad", "AcadApplication", "acad-app"),
    "DOM-TRIP": ("com.campus.trip", "TripApplication", "trip-app"),
    "DOM-EXPENSE": ("com.campus.expense", "ExpenseApplication", "expense-app"),
    "DOM-CREDIT": ("com.campus.credit", "CreditApplication", "credit-app"),
    "DOM-LABOR": ("com.campus.labor", "LaborApplication", "labor-app"),
    "DOM-EVAL": ("com.campus.eval", "EvalApplication", "eval-app"),
    "DOM-MORAL": ("com.campus.moral", "MoralApplication", "moral-app"),
    "DOM-AWARD": ("com.campus.award", "AwardApplication", "award-app"),
    "DOM-BED": ("com.campus.bed", "BedApplication", "bed-app"),
    "DOM-CHECKIN": ("com.campus.checkin", "CheckinApplication", "checkin-app"),
    "DOM-MUTUAL-TUTOR": ("com.campus.tutor", "TutorApplication", "tutor-app"),
    "DOM-MUTUAL-TOPIC": ("com.campus.topic", "TopicApplication", "topic-app"),
    "DOM-MUTUAL-TEAM": ("com.campus.team", "TeamApplication", "team-app"),
    "DOM-VISITOR": ("com.campus.visitor", "VisitorApplication", "visitor-app"),
    "DOM-CARPASS": ("com.campus.carpass", "CarpassApplication", "carpass-app"),
    "DOM-LISTING": ("com.campus.listing", "ListingApplication", "listing-app"),
    "DOM-PROCURE": ("com.campus.procure", "ProcureApplication", "procure-app"),
    "DOM-CLUB": ("com.campus.club", "ClubApplication", "club-app"),
    "DOM-PROJ": ("com.campus.proj", "ProjApplication", "proj-app"),
    "DOM-ETHIC": ("com.campus.ethic", "EthicApplication", "ethic-app"),
    "DOM-PARTY": ("com.campus.party", "PartyApplication", "party-app"),
    "DOM-CONTRACT": ("com.campus.contract", "ContractApplication", "contract-app"),
    "DOM-INSTRUMENT": ("com.campus.instrument", "InstrumentApplication", "instrument-app"),
    "DOM-EXAM": ("com.campus.exam", "ExamApplication", "exam-app"),
    "DOM-SURVEY": ("com.campus.survey", "SurveyApplication", "survey-app"),
    "DOM-VOTE": ("com.campus.vote", "VoteApplication", "vote-app"),
    "DOM-DOCLIB": ("com.campus.doclib", "DoclibApplication", "doclib-app"),
    "DOM-CARPOOL": ("com.campus.carpool", "CarpoolApplication", "carpool-app"),
    "DOM-TOUR": ("com.campus.tour", "TourApplication", "tour-app"),
    "DOM-TIMEBANK": ("com.campus.timebank", "TimebankApplication", "timebank-app"),
    "DOM-CINEMA": ("com.campus.cinema", "CinemaApplication", "cinema-app"),
    "DOM-DORM": ("com.campus.dorm", "DormApplication", "dorm-app"),
    "DOM-PROPERTY": ("com.campus.property", "PropertyApplication", "property-app"),
    "DOM-IT": ("com.campus.ithelp", "ItHelpApplication", "ithelp-app"),
    "DOM-ACTIVITY": ("com.campus.activity", "ActivityApplication", "activity-app"),
    "DOM-LOST": ("com.campus.lostfound", "LostFoundApplication", "lostfound-app"),
    "DOM-COURSE": ("com.campus.course", "CourseApplication", "course-app"),
    "DOM-SHOP": ("com.campus.shop", "ShopApplication", "shop-app"),
    "DOM-FOOD": ("com.campus.food", "FoodApplication", "food-app"),
    "DOM-HOSPITAL": ("com.campus.hospital", "HospitalApplication", "hospital-app"),
    "DOM-PARKING": ("com.campus.parking", "ParkingApplication", "parking-app"),
    "DOM-MEETING": ("com.campus.meeting", "MeetingApplication", "meeting-app"),
    "DOM-SALON": ("com.campus.salon", "SalonApplication", "salon-app"),
    "DOM-HOTEL": ("com.campus.hotel", "HotelApplication", "hotel-app"),
    "DOM-CARRENT": ("com.campus.carrent", "CarrentApplication", "carrent-app"),
    "DOM-MEDIA": ("com.campus.media", "MediaApplication", "media-app"),
    "DOM-MUSIC": ("com.campus.music", "MusicApplication", "music-app"),
    "DOM-FORUM": ("com.campus.forum", "ForumApplication", "forum-app"),
    "DOM-BLOG": ("com.campus.blog", "BlogApplication", "blog-app"),
    "DOM-GENERIC": ("com.campus.app", "AppApplication", "campus-app"),
}

_OLD_PKG = "com.thesis"
_OLD_APP = "ThesisApplication"


def java_coords_for_domain(domain: str) -> tuple[str, str, str]:
    """返回 (package, ApplicationClass, artifactId)。"""
    return _DOMAIN_JAVA.get(domain) or _DOMAIN_JAVA["DOM-GENERIC"]


def java_coords_for_delivery(
    domain: str, slug: str | None = None, project_id: str = ""
) -> tuple[str, str, str]:
    """题目语义 → 包坐标（像普通毕设）；project_id 仅兼容调用方，不进包名。"""
    from app.bake.naming import java_coords_from_slug, sanitize_delivery_slug

    _ = project_id
    s = sanitize_delivery_slug((slug or "").strip() or None, domain=domain)
    domain_only = sanitize_delivery_slug(None, domain=domain)
    use_catalog = not (slug or "").strip() or s == domain_only

    if use_catalog:
        return java_coords_for_domain(domain)

    return java_coords_from_slug(s)


def find_java_package_root(workspace: Path) -> Path:
    """含 controller/ 的包根目录（…/java/com/campus/library）。"""
    java = workspace / "backend" / "src" / "main" / "java"
    if not java.is_dir():
        return java / "com" / "thesis"
    controllers = sorted(p for p in java.rglob("controller") if p.is_dir())
    if controllers:
        return controllers[0].parent
    # 兜底：任意 *Application.java 所在目录
    apps = sorted(java.rglob("*Application.java"))
    if apps:
        return apps[0].parent
    return java / "com" / "thesis"


def resolve_student_config_java(workspace: Path, class_name: str) -> Path | None:
    """定位交付包内 ``config/{Class}.java``（兼容包名 remap 前后）。

    bake 先写 ``com.thesis``，remap 后落到 ``com.campus.*``；填岛 / sync yml
    若仍写死 thesis 路径会静默跳过，造成 schema 开关与 AppPolicy 分叉。
    """
    workspace = Path(workspace)
    java_root = workspace / "backend" / "src" / "main" / "java"
    if not java_root.is_dir():
        return None
    name = class_name if class_name.endswith(".java") else f"{class_name}.java"
    root = find_java_package_root(workspace)
    candidate = root / "config" / name
    if candidate.is_file() or candidate.parent.is_dir():
        return candidate
    thesis = java_root / "com" / "thesis" / "config" / name
    if thesis.is_file() or thesis.parent.is_dir():
        return thesis
    hits = sorted(java_root.rglob(name))
    return hits[0] if hits else None


def java_package_of_file(workspace: Path, java_file: Path) -> str:
    """由 ``…/java/com/foo/bar/Baz.java`` 反推 ``com.foo.bar``。"""
    java_root = Path(workspace) / "backend" / "src" / "main" / "java"
    rel = Path(java_file).resolve().parent.relative_to(java_root.resolve())
    return rel.as_posix().replace("/", ".")


def rewrite_gate_file_paths(files: list[str], new_package: str) -> list[str]:
    """把契约里的 com/thesis 路径改成新包路径。"""
    old_slash = _OLD_PKG.replace(".", "/")
    new_slash = new_package.replace(".", "/")
    out: list[str] = []
    for f in files:
        s = str(f).replace("\\", "/")
        if f"/{old_slash}/" in f"/{s}" or s.endswith(f"/{old_slash}") or f"/{old_slash}/" in s:
            s = s.replace(old_slash, new_slash)
        out.append(s)
    return out


def remap_student_java_package(
    workspace: Path,
    domain: str,
    slug: str | None = None,
    project_id: str = "",
) -> str:
    """将骨架 com.thesis 重映射为领域/题目包名；返回新 package。"""
    new_pkg, app_class, artifact = java_coords_for_delivery(domain, slug, project_id)
    if new_pkg == _OLD_PKG:
        return new_pkg

    java_root = workspace / "backend" / "src" / "main" / "java"
    old_dir = java_root.joinpath(*_OLD_PKG.split("."))
    if not old_dir.is_dir():
        # 可能已是别的包：仍清残留 target，并补写 mainClass
        pkg = find_java_package_root(workspace).relative_to(java_root).as_posix().replace("/", ".")
        apps = sorted((java_root / pkg.replace(".", "/")).glob("*Application.java"))
        if apps:
            app_class = apps[0].stem
            pom = workspace / "backend" / "pom.xml"
            if pom.is_file():
                pom.write_text(
                    _ensure_spring_boot_main_class(pom.read_text(encoding="utf-8"), f"{pkg}.{app_class}"),
                    encoding="utf-8",
                )
        purge_stale_thesis_classes(workspace / "backend")
        return pkg

    # 1) 改源码内容（仍在旧目录）
    for path in old_dir.rglob("*.java"):
        # utf-8-sig：剥掉骨架/叠层偶发的 BOM，避免 javac「非法字符 \ufeff」
        text = path.read_text(encoding="utf-8-sig")
        text = text.replace(f"package {_OLD_PKG}.", f"package {new_pkg}.")
        text = text.replace(f"package {_OLD_PKG};", f"package {new_pkg};")
        text = text.replace(f"import {_OLD_PKG}.", f"import {new_pkg}.")
        text = text.replace(f"import {_OLD_PKG};", f"import {new_pkg};")
        # @MapperScan("com.thesis.mapper") 等字符串字面量
        text = text.replace(f'"{_OLD_PKG}.', f'"{new_pkg}.')
        # 全限定名残留（如 com.thesis.service.ExamStore.xxx）
        text = text.replace(f"{_OLD_PKG}.", f"{new_pkg}.")
        if path.name == f"{_OLD_APP}.java":
            text = text.replace(_OLD_APP, app_class)
        path.write_text(text, encoding="utf-8")

    # 2) 挪目录
    new_dir = java_root.joinpath(*new_pkg.split("."))
    if new_dir.exists():
        shutil.rmtree(new_dir)
    new_dir.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(old_dir), str(new_dir))

    # 清理空的 com/thesis 祖先
    for orphan in (java_root / "com" / "thesis", java_root / "com"):
        if orphan.is_dir() and not any(orphan.rglob("*")):
            try:
                orphan.rmdir()
            except OSError:
                pass

    # 3) 启动类文件名
    old_app = new_dir / f"{_OLD_APP}.java"
    new_app = new_dir / f"{app_class}.java"
    if old_app.is_file() and old_app != new_app:
        old_app.rename(new_app)

    # 4) pom.xml（含显式 mainClass，避免 target 残留双启动类）
    pom = workspace / "backend" / "pom.xml"
    if pom.is_file():
        pom_text = pom.read_text(encoding="utf-8")
        pom_text = re.sub(
            r"<groupId>com\.thesis</groupId>",
            f"<groupId>{new_pkg}</groupId>",
            pom_text,
            count=1,
        )
        pom_text = re.sub(
            r"<artifactId>thesis-app</artifactId>",
            f"<artifactId>{artifact}</artifactId>",
            pom_text,
            count=1,
        )
        pom_text = re.sub(
            r"<name>thesis-app</name>",
            f"<name>{artifact}</name>",
            pom_text,
            count=1,
        )
        pom_text = _ensure_spring_boot_main_class(pom_text, f"{new_pkg}.{app_class}")
        pom.write_text(pom_text, encoding="utf-8")

    # 5) application.yml spring.application.name
    yml = workspace / "backend" / "src" / "main" / "resources" / "application.yml"
    if yml.is_file():
        yml_text = yml.read_text(encoding="utf-8")
        yml_text = re.sub(
            r"(?m)^(\s*name:\s*)thesis-app\s*$",
            rf"\g<1>{artifact}",
            yml_text,
            count=1,
        )
        # mybatis type-aliases-package / MapperScan 包名
        yml_text = yml_text.replace(f"type-aliases-package: {_OLD_PKG}", f"type-aliases-package: {new_pkg}")
        yml_text = yml_text.replace(f"type-aliases-package: {_OLD_PKG}.", f"type-aliases-package: {new_pkg}.")
        yml.write_text(yml_text, encoding="utf-8")

    # 5b) MyBatis mapper XML namespace
    mapper_dir = workspace / "backend" / "src" / "main" / "resources" / "mapper"
    if mapper_dir.is_dir():
        for path in mapper_dir.rglob("*.xml"):
            text = path.read_text(encoding="utf-8")
            text = text.replace(f"namespace=\"{_OLD_PKG}.", f"namespace=\"{new_pkg}.")
            text = text.replace(f"namespace='{_OLD_PKG}.", f"namespace='{new_pkg}.")
            path.write_text(text, encoding="utf-8")

    # 6) 学生 README 包路径
    readme = workspace / "README.md"
    if readme.is_file():
        rd = readme.read_text(encoding="utf-8")
        rd = rd.replace("com/thesis/", new_pkg.replace(".", "/") + "/")
        rd = rd.replace("com.thesis", new_pkg)
        rd = rd.replace(_OLD_APP, app_class)
        readme.write_text(rd, encoding="utf-8")

    # 7) 清掉旧编译产物，否则 spring-boot:run 会扫到 ThesisApplication + 新启动类
    _purge_backend_target(workspace / "backend")

    # 8) 脏工作区/半截改名：删掉与目标包并列的其它 *Application 包树
    purge_sibling_java_packages(workspace, new_pkg)

    return new_pkg


def purge_sibling_java_packages(workspace: Path, keep_package: str) -> list[str]:
    """只保留 keep_package 这一棵；同 java 根下其它带 *Application.java 的包目录删掉。"""
    java_root = Path(workspace) / "backend" / "src" / "main" / "java"
    if not java_root.is_dir() or not (keep_package or "").strip():
        return []
    keep_dir = java_root.joinpath(*keep_package.split("."))
    removed: list[str] = []
    for app in list(java_root.rglob("*Application.java")):
        if not app.is_file():
            continue
        pkg_dir = app.parent
        try:
            pkg_dir.resolve().relative_to(keep_dir.resolve())
            continue  # 目标包内
        except ValueError:
            pass
        # 只删「包根」（含 controller 或本启动类所在目录）
        rel = pkg_dir.relative_to(java_root).as_posix()
        if pkg_dir.exists():
            shutil.rmtree(pkg_dir, ignore_errors=True)
            removed.append(rel)
        # 清理空祖先
        parent = pkg_dir.parent
        while parent != java_root and parent.is_dir() and not any(parent.iterdir()):
            try:
                parent.rmdir()
            except OSError:
                break
            parent = parent.parent
    return removed


def _ensure_spring_boot_main_class(pom_text: str, main_class: str) -> str:
    """在 spring-boot-maven-plugin 上写入 / 覆盖 mainClass。"""
    plugin_pat = re.compile(
        r"(<plugin>\s*<groupId>org\.springframework\.boot</groupId>\s*"
        r"<artifactId>spring-boot-maven-plugin</artifactId>)(.*?)(</plugin>)",
        re.DOTALL,
    )
    m = plugin_pat.search(pom_text)
    if not m:
        return pom_text
    body = m.group(2)
    if re.search(r"<mainClass>.*?</mainClass>", body):
        body = re.sub(r"<mainClass>.*?</mainClass>", f"<mainClass>{main_class}</mainClass>", body, count=1)
    elif re.search(r"<configuration\b", body):
        body = re.sub(
            r"(<configuration[^>]*>)",
            rf"\1\n        <mainClass>{main_class}</mainClass>",
            body,
            count=1,
        )
    else:
        body = f"\n      <configuration>\n        <mainClass>{main_class}</mainClass>\n      </configuration>\n    "
    return pom_text[: m.start()] + m.group(1) + body + m.group(3) + pom_text[m.end() :]


def _purge_backend_target(backend: Path) -> None:
    target = backend / "target"
    if target.exists():
        shutil.rmtree(target, ignore_errors=True)


def purge_stale_thesis_classes(backend: Path) -> None:
    """启动前：若源码已不在 com.thesis，清掉 target 里残留的旧启动类。"""
    java = backend / "src" / "main" / "java"
    old_src = java.joinpath(*_OLD_PKG.split("."))
    if old_src.is_dir():
        return
    stale = backend / "target" / "classes" / "com" / "thesis"
    if stale.exists():
        shutil.rmtree(stale, ignore_errors=True)
    # 若仍有多个 *Application.class，整目录清掉让 Maven 重编
    apps = list((backend / "target" / "classes").rglob("*Application.class")) if (backend / "target" / "classes").is_dir() else []
    if len(apps) > 1:
        _purge_backend_target(backend)
