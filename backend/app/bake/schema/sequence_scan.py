"""论文「系统序列图」：固定 3 张，画法对齐六条规则。

真源：bake workspace 的 domain.schema.json（交付 menus/roles/entities）
     + 可选 bake 包 *Controller.java / Vue 按钮文案。
禁止：kind 中文句库、长句槽位模板、示例「自习室」题材。
左侧角色名取交付岗位；页面/控制器/数据库为四槽位层名。
"""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from app.bake.schema.diagram_style import FONT_CN
from app.bake.schema.diagram_svg_util import fmt1, read_json_dict, svg_esc
from app.bake.schema.shell_menus import SHELL_OPEN_MENU_KEYS as _SEQUENCE_DEMOTE_OPEN_MENUS
from app.bake.schema.testcases import _entity_label, _role_label
from app.bake.schema.usecase_descriptions import (
    build_usecase_description_candidates,
)

_esc = svg_esc
_f = fmt1


def _read_json(path):
    return read_json_dict(path)


logger = logging.getLogger("app.bake.schema.sequence")

SEQUENCE_COUNT = 3

# 序列图默认选题：每张业务图已内嵌登录，不再单占一席画「纯登录」
_SEQUENCE_SKIP_KINDS = frozenset({"auth_login", "auth_register"})
# 壳/辅助菜单：有主路径时让位
_SEQUENCE_DEMOTE_KINDS = frozenset(
    {
        "users",
        "profile",
        "messages",
        "banners",
        "online_sessions",
        "schedule_jobs",
        "site_stat",
        # open：业务主入口也常标 open，改由 _SEQUENCE_DEMOTE_OPEN_MENUS 按菜单 demote
        "content_user",
        "content_admin",
        "addresses",
        "lookup",
    }
)
# 答辩主链路加分（跨域：单据/交易/预约/评价）
_SEQUENCE_CORE_BOOST: dict[str, int] = {
    "ai_assistant": 44,
    "ai_knowledge": 30,
    "cart": 42,
    "my_orders": 40,
    "orders": 34,
    "my_tickets": 40,
    "ticket_pending": 36,
    "ticket_records": 24,
    "reserve_user": 38,
    "reservations": 32,
    "order_reviews_user": 30,
    "order_reviews_admin": 22,
    "order_reviews": 28,
    "archive_user": 18,
    "archive_admin": 16,
    "guestbook_user": 14,
    "favorites": 12,
    "dm": 10,
    "category": 8,
}
# kind 常为 open 的业务主入口：按菜单 key 加分（选座/浏览/AI），避免纯登录/资料占席
_SEQUENCE_CORE_MENU_BOOST: dict[str, int] = {
    "ai_assistant": 44,
    "ai_knowledge": 30,
    "seat_shows": 40,
    "seat_map": 36,
    "archive": 22,
    "browse": 20,
}
_PARTICIPANTS = ("actor", "page", "controller", "db")
_PARTICIPANT_LABELS = {
    "page": "页面",
    "controller": "控制器",
    "db": "数据库",
}

# 英文方法名 → 中文动词（词级映射，不拼整句模板）
_METHOD_VERB_ZH: dict[str, str] = {
    "login": "验证",
    "register": "注册",
    "list": "查询",
    "page": "分页查询",
    "get": "查询",
    "detail": "查询详情",
    "find": "查询",
    "ask": "提问匹配",
    "save": "保存",
    "create": "保存",
    "add": "新增",
    "insert": "保存",
    "update": "更新",
    "edit": "更新",
    "send": "发送",
    "reply": "回复",
    "delete": "删除",
    "remove": "删除",
    "approve": "审核通过",
    "reject": "驳回",
    "confirm": "确认",
    "confirmreceive": "确认收货",
    "cancel": "取消",
    "submit": "提交",
    "complete": "办结",
    "ship": "发货",
}

_OP_SUMMARY_RE = re.compile(
    r'@Operation\s*\(\s*(?:[^)]*?summary\s*=\s*"([^"]+)"|summary\s*=\s*"([^"]+)")',
    re.S,
)
_MAPPING_RE = re.compile(
    r'@(?:Get|Post|Put|Delete|Patch|Request)Mapping\b[^;{]*?\b(?:public|protected)\s+\S+\s+(\w+)\s*\(',
    re.S,
)
_METHOD_PUBLIC_RE = re.compile(
    r'(?:public|protected)\s+(?:static\s+)?[\w.<>,\s\[\]]+\s+(\w+)\s*\([^;{]*\)\s*(?:throws\s+[^{]+)?\{',
)
_VUE_BTN_RE = re.compile(
    r">\s*([^<>{%]{2,24})\s*(?:<span\b[^>]*>.*?</span>\s*)?</(?:el-button|button|n-button|a)\b",
    re.I | re.S,
)
# 按钮文案走 {{ labelVar }} 时：从图侧按 schema.labels / verbs 解析，禁止写死域词进 Vue
# 后缀放宽到 48：兼容「{{ batchHireLabel }}（{{ selectedIds.length }}）」一类数量徽标
_VUE_MUSTACHE_BTN_RE = re.compile(
    r">\s*\{\{\s*([\w.$]+)\s*\}\}([^<]{0,48})</(?:el-button|button|n-button|a)\b",
    re.I,
)
# mustache 变量 → (labels键, verbs键, 无配置时的图面兜底；兜底仅扫图用，界面仍跟 labels)
_VUE_MUSTACHE_BTN_RESOLVE: dict[str, tuple[str, str, str]] = {
    "batchHireLabel": ("batchHireLabel", "", "批量录用"),
    "batchRejectLabel": ("batchRejectLabel", "", "批量淘汰"),
    "renewVerb": ("renewVerb", "renew", "续借"),
    "fineWaiveLabel": ("fineWaiveLabel", "", "罚款减免"),
    "lostVerb": ("bookLostVerb", "reportLost", "申报丢失"),
    "claimHoldVerb": ("bookHoldClaimVerb", "claimHold", "确认借阅"),
}
_SKIP_METHODS = {
    "toString",
    "hashCode",
    "equals",
    "builder",
    "main",
    "init",
    "afterPropertiesSet",
}





def _short_role(label: str, *, side: str) -> str:
    lab = re.sub(r"[（(][^）)]*[）)]", "", str(label or "")).strip()
    if lab:
        return lab
    return "用户" if side == "user" else "管理员"


def candidate_id(case: dict[str, Any]) -> str:
    side = str(case.get("side") or "user")
    key = str(case.get("menu_key") or "")
    kind = str(case.get("kind") or "")
    return f"{side}::{key}::{kind}"


def primary_user_menu_keys(schema: dict[str, Any] | None) -> set[str]:
    """用户端主入口 menu_key：跟 labels.userHomePath 对齐（跨域，不绑题名）。

    例：/seats/shows → seat_shows；/browse → archive；路径片段命中交付菜单 key。
    """
    if not isinstance(schema, dict):
        return set()
    labels = schema.get("labels") if isinstance(schema.get("labels"), dict) else {}
    home = str(labels.get("userHomePath") or "").strip().lower().replace("\\", "/")
    menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
    user = menus.get("user") if isinstance(menus.get("user"), list) else []
    keys = [
        str(m.get("key") or "").strip()
        for m in user
        if isinstance(m, dict) and str(m.get("key") or "").strip()
    ]
    if not home or not keys:
        return set()
    hit: set[str] = set()
    home_compact = home.strip("/")
    for key in keys:
        slug = key.replace("_", "/")
        parts = [p for p in key.split("_") if p]
        if key in home or slug in home_compact or home_compact.endswith(slug):
            hit.add(key)
            continue
        if parts and all(p in home for p in parts):
            hit.add(key)
            continue
        if parts and parts[-1] in home and any(p in home for p in parts[:-1]):
            hit.add(key)
    return hit


def list_sequence_candidates(
    schema: dict[str, Any],
    *,
    proposal_text: str = "",
) -> list[dict[str, Any]]:
    raw = build_usecase_description_candidates(schema, proposal_text=proposal_text)
    primary = primary_user_menu_keys(schema)
    out: list[dict[str, Any]] = []
    for c in raw:
        if not isinstance(c, dict):
            continue
        cid = candidate_id(c)
        side = str(c.get("side") or "user")
        actor = _short_role(str(c.get("actor") or ""), side=side)
        menu_key = str(c.get("menu_key") or "")
        out.append(
            {
                "id": cid,
                "side": side,
                "menu_key": menu_key,
                "kind": str(c.get("kind") or ""),
                "label": str(c.get("label") or ""),
                "name": str(c.get("name") or ""),
                "actor": actor,
                "score": int(c.get("score") or 0),
                "primary": menu_key in primary and side == "user",
            }
        )
    return out


def default_sequence_selection(candidates: list[dict[str, Any]]) -> list[str]:
    """序列图默认 3 席：主链路优先，跳过纯登录（业务图已带登录序幕）。

    家路径菜单（candidate.primary）抬分；kind=open 仅对壳菜单 demote。
    家路径不是购物车时，购物车让位（选座保留购物车等辅路径通例）。
    """
    has_primary = any(
        isinstance(c, dict) and c.get("primary") for c in candidates
    )
    ranked: list[tuple[int, dict[str, Any]]] = []
    for c in candidates:
        if not isinstance(c, dict):
            continue
        kind = str(c.get("kind") or "").strip()
        menu_key = str(c.get("menu_key") or "").strip()
        if kind in _SEQUENCE_SKIP_KINDS:
            continue
        score = int(c.get("score") or 0) + int(_SEQUENCE_CORE_BOOST.get(kind, 0))
        score += int(_SEQUENCE_CORE_MENU_BOOST.get(menu_key, 0))
        if c.get("primary"):
            score += 100
        demote = False
        if kind in _SEQUENCE_DEMOTE_KINDS and kind != "open":
            demote = True
        elif kind == "open" and menu_key in _SEQUENCE_DEMOTE_OPEN_MENUS:
            demote = True
        if demote:
            score -= 45
        if has_primary and kind == "cart" and not c.get("primary"):
            score -= 40
        ranked.append((score, c))
    ranked.sort(
        key=lambda x: (
            -x[0],
            0 if str(x[1].get("side") or "") == "user" else 1,
            str(x[1].get("menu_key") or ""),
        )
    )

    picked: list[dict[str, Any]] = []
    used_keys: set[tuple[str, str]] = set()
    used_kinds: set[str] = set()

    def _try(c: dict[str, Any]) -> bool:
        if len(picked) >= SEQUENCE_COUNT:
            return False
        side = str(c.get("side") or "")
        key = str(c.get("menu_key") or "")
        kind = str(c.get("kind") or "")
        dedupe = (side, key)
        if dedupe in used_keys or kind in used_kinds:
            return False
        used_keys.add(dedupe)
        used_kinds.add(kind)
        picked.append(c)
        return True

    for _sc, c in ranked:
        _try(c)
        if len(picked) >= SEQUENCE_COUNT:
            break

    # 若三席全是同一端，尝试用另一端高分候选换掉末席
    if len(picked) == SEQUENCE_COUNT:
        sides = {str(c.get("side") or "") for c in picked}
        if len(sides) == 1:
            want = "admin" if "user" in sides else "user"
            for _sc, c in ranked:
                if str(c.get("side") or "") != want:
                    continue
                kind = str(c.get("kind") or "")
                if kind in used_kinds:
                    continue
                dedupe = (str(c.get("side") or ""), str(c.get("menu_key") or ""))
                if dedupe in used_keys:
                    continue
                # 换掉得分最低的一席（列表末）
                drop = picked[-1]
                used_keys.discard(
                    (str(drop.get("side") or ""), str(drop.get("menu_key") or ""))
                )
                used_kinds.discard(str(drop.get("kind") or ""))
                picked[-1] = c
                used_keys.add(dedupe)
                used_kinds.add(kind)
                break

    if len(picked) < SEQUENCE_COUNT:
        # 候选不足时回补（含曾跳过的），避免打不开
        for c in candidates:
            if not isinstance(c, dict):
                continue
            _try(c)
            if len(picked) >= SEQUENCE_COUNT:
                break

    return [candidate_id(c) for c in picked[:SEQUENCE_COUNT]]


def selection_from_function_figure(
    schema: dict[str, Any],
    proposal_text: str,
    candidates: list[dict[str, Any]],
    workspace: Path | None = None,
) -> tuple[list[str], list[dict[str, Any]], dict[str, str]] | None:
    """有功能清单时，3 张序列图从功能图从左到右取。没有清单则返回 None，沿用得分选题。

    返回 (selected_ids, candidates_with_figure_rows, id→共用题目)。
    题目是功能图上的模块名；序列图、活动图、小节标题用同一个字符串。
    """
    from app.bake.schema.modules import (
        _same_function_name,
        function_figure_sequence_picks,
        function_list_links_for_merge,
        resolve_material_function_sections,
    )

    links, separate, _shown = function_list_links_for_merge(workspace)
    sections, _omitted = resolve_material_function_sections(
        proposal_text,
        schema=schema,
        links=links,
        separate=separate,
        honor_operator_fold=True,
    )
    if not sections:
        return None
    picks = function_figure_sequence_picks(sections)
    menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
    from app.bake.schema.module_figure_match import (
        _impl_host_menu_key,
        _menu_keys_for_module_text,
    )
    from app.bake.schema.module_figure_tree import (
        _menu_items_for_identity,
        _sequence_shell_label,
        _side_for_identity,
        is_login_module_label,
    )

    def _bind(lab: str, identity: str, used_ids: set[str]) -> dict[str, Any] | None:
        named = next(
            (
                c
                for c in candidates
                if isinstance(c, dict)
                and str(c.get("id") or "") not in used_ids
                and _same_function_name(str(c.get("label") or c.get("name") or ""), lab)
            ),
            None,
        )
        if named:
            return named
        side = _side_for_identity(identity, schema)
        items = _menu_items_for_identity(identity, side, schema, menus)
        keys = list(_menu_keys_for_module_text(lab, items))
        host, _host_lab = _impl_host_menu_key(lab, side, items=items, schema=schema)
        if host and host not in keys:
            keys.append(host)
        for key in keys:
            hit = next(
                (
                    c
                    for c in candidates
                    if isinstance(c, dict)
                    and str(c.get("id") or "") not in used_ids
                    and str(c.get("menu_key") or "") == key
                    and str(c.get("side") or "") == side
                    and str(c.get("kind") or "") != "open"
                ),
                None,
            )
            if hit:
                return hit
        return None

    pool: list[tuple[str, str]] = []
    seen_labs: set[str] = set()
    for pick in picks:
        lab = str(pick.get("label") or "").strip()
        ident = str(pick.get("identity") or "").strip()
        if lab and (ident, lab) not in pool:
            pool.append((ident, lab))
            seen_labs.add(lab)
    for sec in sections:
        ident = str(sec.get("label") or "").strip()
        for mod in sec.get("modules") or []:
            lab = str(mod.get("label") or "").strip()
            if not lab or lab in seen_labs:
                continue
            pool.append((ident, lab))
            seen_labs.add(lab)

    selected: list[str] = []
    titles: dict[str, str] = {}
    used_ids: set[str] = set()
    for ident, lab in pool:
        if len(selected) >= 3:
            break
        if is_login_module_label(lab) or _sequence_shell_label(lab):
            continue
        match = _bind(lab, ident, used_ids)
        if not match:
            continue
        mid = str(match.get("id") or "")
        if not mid:
            continue
        used_ids.add(mid)
        selected.append(mid)
        titles[mid] = lab
    if len(selected) < 3:
        for cid in default_sequence_selection(candidates):
            if cid in used_ids:
                continue
            selected.append(cid)
            used_ids.add(cid)
            if len(selected) >= 3:
                break
    if len(selected) < 3:
        return None
    return selected, list(candidates), titles


def parse_selection_ids(raw: str | list[str] | None) -> list[str] | None:
    if raw is None:
        return None
    if isinstance(raw, list):
        ids = [str(x).strip() for x in raw if str(x).strip()]
    else:
        ids = [x.strip() for x in str(raw).split(",") if x.strip()]
    return ids or None


def _validate_selection(ids: list[str], candidates: list[dict[str, Any]]) -> list[str]:
    if len(ids) != SEQUENCE_COUNT:
        raise ValueError(f"序列图须恰好选择 {SEQUENCE_COUNT} 个交付功能，当前 {len(ids)} 个")
    known = {str(c["id"]) for c in candidates}
    bad = [i for i in ids if i not in known]
    if bad:
        raise ValueError(f"未知功能 id：{', '.join(bad)}")
    if len(set(ids)) != SEQUENCE_COUNT:
        raise ValueError("所选功能不可重复")
    return ids


def _method_verb(name: str) -> str:
    n = str(name or "").strip()
    low = n.lower()
    for key, verb in _METHOD_VERB_ZH.items():
        if low == key or low.startswith(key):
            return verb
    # camelCase 首段
    m = re.match(r"^([A-Za-z]+)", n)
    if m:
        head = m.group(1).lower()
        if head in _METHOD_VERB_ZH:
            return _METHOD_VERB_ZH[head]
    return ""


def _scan_controllers(workspace: Path) -> list[dict[str, Any]]:
    root = workspace / "backend" / "src" / "main" / "java"
    if not root.is_dir():
        return []
    out: list[dict[str, Any]] = []
    for path in root.rglob("*Controller.java"):
        try:
            src = path.read_text(encoding="utf-8")
        except Exception:
            continue
        class_m = re.search(r"\bclass\s+(\w+Controller)\b", src)
        cname = class_m.group(1) if class_m else path.stem
        ops: list[dict[str, str]] = []
        # @Operation 紧邻的方法
        for m in re.finditer(
            r'@Operation\s*\((.*?)\)\s*(?:@[A-Za-z][\w.]*\s*(?:\([^)]*\))?\s*)*'
            r'(?:public|protected)\s+[\w.<>,\s\[\]]+\s+(\w+)\s*\(',
            src,
            re.S,
        ):
            args, meth = m.group(1), m.group(2)
            if meth in _SKIP_METHODS:
                continue
            sm = re.search(r'summary\s*=\s*"([^"]+)"', args)
            summary = (sm.group(1).strip() if sm else "") or ""
            verb = _method_verb(meth)
            ops.append(
                {
                    "method": meth,
                    "summary": summary,
                    "verb": verb,
                    "source": "controller",
                }
            )
        if not ops:
            for m in _MAPPING_RE.finditer(src):
                meth = m.group(1)
                if meth in _SKIP_METHODS:
                    continue
                ops.append(
                    {
                        "method": meth,
                        "summary": "",
                        "verb": _method_verb(meth),
                        "source": "controller",
                    }
                )
        if not ops:
            for m in _METHOD_PUBLIC_RE.finditer(src):
                meth = m.group(1)
                if meth in _SKIP_METHODS or meth[0].isupper():
                    continue
                verb = _method_verb(meth)
                if not verb:
                    continue
                ops.append(
                    {
                        "method": meth,
                        "summary": "",
                        "verb": verb,
                        "source": "controller",
                    }
                )
        out.append({"class": cname, "path": str(path), "ops": ops, "src_lower": src.lower()})
    return out


# 菜单 kind → 优先扫描的 Vue 文件名片段（正匹配；无匹配则不用 Vue 按钮）
_VUE_FILE_HINTS: dict[str, tuple[str, ...]] = {
    "auth_login": ("Login", "Auth"),
    "auth_register": ("Register", "Auth"),
    "archive_user": ("ArchiveBrowse", "Archive"),
    "archive_admin": ("ArchiveAdmin", "ArchiveManage", "Archive"),
    "cart": ("Cart",),
    "my_orders": ("MyOrders", "Order"),
    "orders": ("OrderAdmin", "Orders", "Order"),
    "addresses": ("Address",),
    "profile": ("Profile",),
    "messages": ("Message",),
    "content_user": ("Notice", "Content"),
    "content_admin": ("NoticeAdmin", "ContentAdmin", "Notice"),
    "my_tickets": ("Ticket", "MyTicket"),
    "ticket_pending": ("TicketPending", "TicketAdmin", "Ticket"),
    "ticket_records": ("TicketRecord", "Ticket"),
    "reserve_user": ("Reserv", "Booking"),
    "reservations": ("Reserv", "Booking"),
    "guestbook_user": ("Guestbook",),
    "guestbook_admin": ("Guestbook",),
    "favorites": ("Favorite",),
    "users": ("UserAdmin", "Users"),
    "category": ("Category",),
    "dm": ("Dm", "Chat"),
    "ai_assistant": ("AiAssistant", "AiKnowledge", "Ai"),
    "ai_knowledge": ("AiKnowledge", "AiAssistant", "Ai"),
    "order_reviews_user": ("OrderReview", "Review", "MyReview"),
    "order_reviews_admin": ("OrderReview", "ReviewAdmin", "Review"),
}

# 仅当所在 Vue 文件已命中本功能时，才允许这些短操作词入选
_SHORT_ACTION_BTNS = frozenset(
    {
        "保存",
        "提交",
        "确认",
        "新增",
        "编辑",
        "删除",
        "查询",
        "登录",
        "注册",
        "发布",
        "通过",
        "驳回",
        "导出清单",
        "复制清单",
        "取消收藏",
        "发送",
    }
)


def _schema_labels(schema: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(schema, dict):
        return {}
    labels = schema.get("labels")
    return labels if isinstance(labels, dict) else {}


def _schema_verbs(schema: dict[str, Any] | None) -> dict[str, Any]:
    if not isinstance(schema, dict):
        return {}
    verbs = schema.get("verbs")
    if isinstance(verbs, dict):
        return verbs
    labels = _schema_labels(schema)
    nested = labels.get("verbs")
    return nested if isinstance(nested, dict) else {}


def _resolve_mustache_btn(var_name: str, schema: dict[str, Any] | None) -> str:
    """把 Vue {{ batchHireLabel }} 解成当前域文案（优先 schema，再 verbs，最后图面兜底）。"""
    key = str(var_name or "").split(".")[-1].strip()
    spec = _VUE_MUSTACHE_BTN_RESOLVE.get(key)
    if not spec:
        return ""
    lab_key, verb_key, fallback = spec
    labels = _schema_labels(schema)
    verbs = _schema_verbs(schema)
    if lab_key:
        got = str(labels.get(lab_key) or "").strip()
        if got:
            return got
    if verb_key:
        got = str(verbs.get(verb_key) or "").strip()
        if got:
            return got
    return fallback


def _schema_demo_actions(schema: dict[str, Any] | None) -> dict[str, str]:
    """当前域演示动作文案（供 prefer_submit，跟 labels 走）。"""
    return {
        "batch_hire": _resolve_mustache_btn("batchHireLabel", schema),
        "batch_reject": _resolve_mustache_btn("batchRejectLabel", schema),
        "renew": _resolve_mustache_btn("renewVerb", schema),
        "fine_waive": _resolve_mustache_btn("fineWaiveLabel", schema),
        "lost": _resolve_mustache_btn("lostVerb", schema),
        "claim_hold": _resolve_mustache_btn("claimHoldVerb", schema),
    }


def _vue_path_score(path: Path, *, menu_key: str, kind: str, menu_label: str) -> int:
    """按文件名/路径与 kind、menu 的正相关性打分；无关页自然为 0，不采。"""
    name = path.stem
    blob = str(path).replace("\\", "/")
    score = 0
    hints = list(_VUE_FILE_HINTS.get(kind) or ())
    if menu_key:
        camel = "".join(p.capitalize() for p in menu_key.split("_") if p)
        if camel:
            hints.append(camel)
        hints.append(menu_key.replace("_", ""))
    for h in hints:
        if h and h.lower() in name.lower():
            score += 20
        if h and h.lower() in blob.lower():
            score += 8
    if menu_label and menu_label in name:
        score += 15
    return score


def _btn_fits_feature(
    lab: str,
    *,
    menu_label: str,
    entity: str,
    kind: str = "",
    extra_short: frozenset[str] | set[str] | None = None,
) -> bool:
    """按钮是否属于当前勾选功能：含本菜单/实体名，或为本功能页上的短操作词。

    不含菜单/实体的长复合按钮（任意其它能力页上的「提交xxx」）一律不收——
    不靠领域黑名单堵串台。
    """
    del kind  # 保留形参与调用方一致；归属靠文案与菜单/实体对齐
    lab = str(lab or "").strip()
    if not lab:
        return False
    menu_label = str(menu_label or "").strip()
    entity = str(entity or "").strip()
    shorts = set(_SHORT_ACTION_BTNS)
    if extra_short:
        shorts |= {str(x).strip() for x in extra_short if str(x).strip()}
    if lab in shorts:
        return True
    if menu_label and menu_label in lab:
        return True
    if entity and entity in lab:
        return True
    return False


def _scan_vue_buttons(
    workspace: Path,
    menu_label: str,
    *,
    menu_key: str = "",
    kind: str = "",
    entity: str = "",
    schema: dict[str, Any] | None = None,
) -> list[str]:
    """只从文件名已命中本功能的 Vue 页取按钮；扫不到则空列表（退回 schema 文案）。"""
    fe = workspace / "frontend" / "src"
    if not fe.is_dir():
        return []
    needle = (menu_label or "").strip()
    entity = (entity or "").strip()
    demo = _schema_demo_actions(schema)
    extra_short = {v for v in demo.values() if v}
    ranked: list[tuple[int, Path]] = []
    for path in fe.rglob("*.vue"):
        if "views" not in str(path).replace("\\", "/"):
            continue
        sc = _vue_path_score(path, menu_key=menu_key, kind=kind, menu_label=needle)
        # 必须靠 kind/menu 文件名命中；禁止仅因正文偶尔出现实体词就收整页按钮
        if sc < 20:
            continue
        if needle:
            try:
                head = path.read_text(encoding="utf-8")[:4000]
            except Exception:
                head = ""
            if needle in head:
                sc += 12
            if entity and entity in head:
                sc += 6
        ranked.append((sc, path))
    ranked.sort(key=lambda x: (-x[0], str(x[1])))
    hits: list[str] = []
    seen: set[str] = set()

    def _push(lab: str) -> bool:
        lab = re.sub(r"\s+", "", str(lab or "").strip())
        # 截掉数量后缀：xxx（3）→ xxx
        lab = re.sub(r"[（(]\d+[）)]$", "", lab)
        if not lab or lab in seen or len(lab) > 20:
            return False
        if any(x in lab for x in ("{{", "v-", "el-", "n-", "http")):
            return False
        if not _btn_fits_feature(
            lab,
            menu_label=needle,
            entity=entity,
            kind=kind,
            extra_short=extra_short,
        ):
            return False
        seen.add(lab)
        hits.append(lab)
        return len(hits) >= 6

    for _sc, path in ranked[:6]:
        try:
            text = path.read_text(encoding="utf-8")
        except Exception:
            continue
        # 先收 schema 解析的 mustache（域演示动作），再收字面按钮，避免「通过/提交」占满 6 格
        for m in _VUE_MUSTACHE_BTN_RE.finditer(text):
            key = str(m.group(1) or "").strip().split(".")[-1]
            zh = _resolve_mustache_btn(key, schema)
            if not zh:
                continue
            if _push(zh):
                return hits
        for m in _VUE_BTN_RE.finditer(text):
            if _push(m.group(1)):
                return hits
    return hits


# 仅浏览、默认不画写路径的 kind（与 _build_business_phase.need_write 黑名单对齐）
BROWSE_SEQUENCE_KINDS = frozenset(
    {
        "archive_user",
        "content_user",
        "messages",
        # my_orders 含确认收货/支付写路径，不进纯浏览
        "ticket_records",
        "favorites",
        "browse_history",
    }
)


def _ent_label(entities: dict[str, Any], key: str) -> str:
    e = entities.get(key)
    if isinstance(e, dict):
        return str(e.get("label") or "").strip()
    return ""




def _shorten_flow_action(line: str, *, menu_label: str = "") -> str:
    """从用例描述长句抽短操作，供序列自调用/提交用。"""
    s = str(line or "").strip()
    if not s:
        return ""
    # 去掉角色前缀「买家/管理员…」
    s = re.sub(r"^\{[^}]+\}", "", s)
    s = re.sub(r"^(买家|商家|管理员|平台管理员|读者|用户|馆员|经办员|员工)", "", s)
    s = s.strip(" ，,。；;")
    ml = (menu_label or "").strip()
    if ml:
        s = s.replace(f"「{ml}」", "").replace(ml, "")
    # 常见长句压缩
    for pat, repl in (
        (r".*核对(商品与数量|商品).*", "核对商品与数量"),
        (r".*选择可预约项或时段.*", "选择可预约项或时段"),
        (r".*填写申请表单.*", "填写申请表单"),
        (r".*填写评分与评价.*", "填写评价内容"),
        (r".*执行通过/?同意或驳回.*", "审核通过或驳回"),
        (r".*执行确认、发货.*", "办理发货"),
        (r".*新增或编辑.*并填写必填项.*", "填写或编辑必填项"),
        (r".*选择或新建会话.*发送私信.*", "发送私信"),
        (r".*填写留言正文并提交.*", "填写留言内容"),
        (r".*打开一条待办.*", "选择待办单据"),
        (r".*打开待处理订单.*", "选择待处理订单"),
        (r".*点击保存.*", "点击保存"),
        (r".*点击提交.*", "点击提交"),
        (r".*点击发布或保存.*", "发布或保存"),
    ):
        m = re.match(pat, s)
        if m:
            return repl if isinstance(repl, str) else (m.group(1) if m.lastindex else s)
    # 截到约 16 字，避免长叙述进序列框
    s = re.sub(r"^(在|进入|打开|点击)", "", s).strip()
    if len(s) > 16:
        for sep in ("并", "，", ",", "后", "，"):
            if sep in s:
                left = s.split(sep, 1)[0].strip()
                if 4 <= len(left) <= 16:
                    s = left
                    break
        if len(s) > 16:
            s = s[:16]
    return s


def _kind_write_fallbacks(
    kind: str,
    *,
    stem: str,
    menu_label: str,
    menu_key: str = "",
    side: str = "user",
    vue_btns: list[str] | None = None,
    schema: dict[str, Any] | None = None,
) -> dict[str, str]:
    """无可用 Vue/Controller 文案时的写路径措辞。

    优先级：材料词（entities.verbs/states → diagram_verbs.material_phases）→ 中性骨架。
    业务句只来自材料/工厂动作词表；不得借别域硬编码句。
    """
    del side, vue_btns  # 保留形参兼容旧调用；措辞不再按端/按钮分叉
    k = (kind or "").strip().lower()
    ml = (menu_label or "").strip()
    mk = (menu_key or "").strip()
    st = (stem or ml or "记录").strip()
    if k in ("ai_assistant", "ai_knowledge"):
        from app.services.usecase_flows import diagram_phrases

        ph = diagram_phrases(k, label=ml or st)
        phases = (ph or {}).get("phases") if isinstance(ph, dict) else None
        if isinstance(phases, dict) and phases.get("select"):
            return {
                "select": str(phases["select"]),
                "confirm": str(phases["confirm"]),
                "submit": str(phases["submit"]),
                "save": str(phases["save"]),
                "ok": str(phases["ok"]),
            }

    # 材料优先：词源表/项目 schema 有该 kind 的实体与动作 → 直接拼句
    if isinstance(schema, dict):
        try:
            from app.services import diagram_verbs as _dv

            material = _dv.material_phases(
                k,
                schema,
                domain=str(schema.get("domain") or ""),
                menu_key=mk,
                menu_label=ml,
            )
            if material:
                return material
        except Exception as e:  # noqa: BLE001
            logger.warning("diagram_verbs material_phases failed kind=%s: %s", k, e)

    # 无材料实体名时的中性兜底：只用菜单名 + 技术动词，不借用任何域的业务句
    fallback = ml or st or "记录"
    return {
        "select": f"查看{fallback}",
        "confirm": f"查看{fallback}详情",
        "submit": "提交变更",
        "save": f"更新{fallback}状态",
        "ok": f"{fallback}操作成功",
    }


# 菜单是页面动作（职位浏览、资料检索），库箭头仍用实体名，避免「返回职位浏览列表」。
_PAGE_ACTION_SUFFIXES = ("浏览", "检索", "查阅", "大厅", "目录", "说明")


def _visible_noun(entity: str, menu_label: str) -> str:
    """图上只用一个名词。

    菜单名和实体名互不包含、且菜单不是页面动作时跟菜单，避免「已选菜品」和「购物车」出现在同一张图。
    """
    e = (entity or "").strip()
    m = (menu_label or "").strip()
    if e and m and (e in m or m in e):
        return e
    if e and m.endswith(_PAGE_ACTION_SUFFIXES):
        return e
    if e and m:
        return m
    return e or m


def _is_container_template_phrase(text: str, *, stem: str, menu_label: str = "") -> bool:
    """识别「选择购物车 / 确认我的订单 / 新增购物车信息」一类套话。"""
    t = str(text or "").strip()
    if not t:
        return False
    nouns = [n for n in ((stem or "").strip(), (menu_label or "").strip()) if n]
    for noun in nouns:
        for verb in ("选择", "确认", "新增", "提交", "保存"):
            if t == f"{verb}{noun}" or t == f"{verb}{noun}信息":
                return True
    return False


def _feature_entity(schema: dict[str, Any], *, kind: str, menu_label: str = "") -> str:
    """按功能 kind 解析本图应用的业务实体中文名，禁止无脑用全局 archive 串台。

    例：favorites → 收藏；my_tickets → 报名单/借阅单；archive_* 才用影片/图书等。
    """
    entities = schema.get("entities") if isinstance(schema.get("entities"), dict) else {}
    menu_label = str(menu_label or "").strip()
    archive = _entity_label(schema)

    if kind.startswith("auth_"):
        return ""

    # 须先于 order 子串：order_reviews_* 含 "order"，否则整图文案变成「订单」
    if "review" in kind or kind.endswith("_reviews"):
        return _ent_label(entities, "review") or "评价"

    if (
        ("order" in kind and "review" not in kind)
        or kind in ("cart", "my_orders", "orders")
    ):
        if kind == "cart":
            return _ent_label(entities, "cart") or "购物车"
        return _ent_label(entities, "order") or menu_label or archive

    if "reserve" in kind or kind == "reservations":
        return _ent_label(entities, "reservation") or menu_label or archive

    if kind in ("my_tickets", "ticket_pending", "ticket_records") or "ticket" in kind:
        return _ent_label(entities, "ticket") or menu_label or archive

    if kind == "favorites":
        return _ent_label(entities, "favorites") or "收藏"

    if kind in ("ai_assistant", "ai_knowledge"):
        return _ent_label(entities, "ai_knowledge") or "知识条目"

    if kind in ("content_user", "content_admin"):
        return _ent_label(entities, "content") or "公告"

    if kind == "messages":
        return "消息"

    if kind in ("guestbook_user", "guestbook_admin"):
        return _ent_label(entities, "guestbook") or "留言"

    if kind == "addresses":
        return "地址"

    if kind == "profile":
        return "资料"

    if kind == "users":
        return "用户"

    if kind == "category":
        return _ent_label(entities, "category") or "分类"

    if kind == "dm":
        return "私信"

    if "archive" in kind:
        return archive

    # 未知 kind：优先菜单名，最后才 archive（避免收藏类功能落到片单/点播）
    return menu_label or archive


def _pick_controller(
    controllers: list[dict[str, Any]],
    *,
    kind: str,
    menu_key: str,
    menu_label: str,
    entity: str,
) -> dict[str, Any] | None:
    if not controllers:
        return None
    # order_reviews* 不得吃到 OrderController（"order" 子串误匹配）
    is_review = "review" in (kind or "").lower() or "review" in (menu_key or "").lower()
    keys = [
        menu_key.lower().replace("_", ""),
        re.sub(r"[^a-z0-9]", "", menu_label.lower()) if menu_label.isascii() else "",
        "auth" if kind.startswith("auth_") else "",
        "review" if is_review else "",
        "orderreview" if is_review else "",
        (
            "order"
            if (not is_review and ("order" in kind or "cart" in kind))
            else ""
        ),
        "reserv" if "reserve" in kind else "",
        "ticket" if "ticket" in kind else "",
        "favorite" if kind == "favorites" else "",
        "aiassistant" if kind in ("ai_assistant", "ai_knowledge") else "",
        "aiknowledge" if kind == "ai_knowledge" else "",
        "user" if kind == "users" else "",
        "product" if "archive" in kind else "",
        "archive" if "archive" in kind else "",
        "notice" if "content" in kind else "",
        "message" if kind == "messages" else "",
    ]
    keys = [k for k in keys if k]
    file_hints = [h.lower() for h in (_VUE_FILE_HINTS.get(kind) or ()) if h]

    def score(c: dict[str, Any]) -> int:
        blob = (c["class"] + c.get("src_lower", "")).lower()
        cname = str(c.get("class") or "").lower()
        s = 0
        for k in keys:
            if k and k in blob:
                s += 10
        for h in file_hints:
            if h and h in cname:
                s += 18
            if h and h in blob:
                s += 8
        if entity and entity in c.get("src_lower", ""):
            s += 5
        if kind.startswith("auth_") and "auth" in cname:
            s += 20
        return s

    ranked = sorted(controllers, key=lambda c: (-score(c), c["class"]))
    best = ranked[0]
    # 零分禁止回落到无关 Controller（曾导致收藏图吃到 ArchiveController）
    if score(best) <= 0 and not kind.startswith("auth_"):
        return None
    return best


def _collapse_dup_zh(text: str) -> str:
    """折叠「登录登录」「查询查询」等连续重复词（2～6 字）。"""
    t = str(text or "").strip()
    if not t:
        return t
    prev = None
    while prev != t:
        prev = t
        t = re.sub(r"([\u4e00-\u9fff]{2,6})\1+", r"\1", t)
    return t


# 交付菜单/图面允许的短拉丁产品词（如 AI助手）；禁的是方法名/驼峰，不是这两个字母本身
_ALLOWED_DIAGRAM_LATIN = frozenset({"AI", "FAQ", "OK", "VIP", "ID"})


def _leaks_code_ident(text: str) -> bool:
    """文案是否夹带英文标识符（方法名/驼峰），论文序列/活动图禁止出现。

    「AI助手」「AI知识库」等交付中文名含 AI，不得当代码泄漏整段抹掉
    """
    t = str(text or "")
    if not t:
        return False
    for tok in _ALLOWED_DIAGRAM_LATIN:
        t = re.sub(re.escape(tok), "", t, flags=re.I)
    return bool(re.search(r"[A-Za-z]{2,}", t))


def _join_verb_noun(verb: str, noun: str) -> str:
    """动词 + 名词，避免叠词；任一段含代码标识则整段不可用。"""
    v = str(verb or "").strip()
    n = str(noun or "").strip()
    if _leaks_code_ident(v) or _leaks_code_ident(n):
        # 名词侧若是交付中文可保留；动词侧是代码名则丢掉动词
        if _leaks_code_ident(v):
            v = ""
        if _leaks_code_ident(n):
            n = ""
    if not v:
        return _collapse_dup_zh(n)
    if not n:
        return _collapse_dup_zh(v)
    if n in v or v.endswith(n):
        return _collapse_dup_zh(v)
    if v in n:
        return _collapse_dup_zh(n)
    return _collapse_dup_zh(f"{v}{n}")


def _op_text(op: dict[str, str], *, entity: str, menu_label: str) -> str:
    """Controller 操作 → 中文短句。无中文摘要且方法名无法映射为中文动词时返回空，由调用方用菜单/实体兜底。

    禁止把 suggest/getList 等英文方法名直接拼进图（如 suggest图书）。
    """
    noun = (entity or menu_label or "").strip()
    if _leaks_code_ident(noun):
        noun = (menu_label or entity or "").strip()
        if _leaks_code_ident(noun):
            noun = ""

    summary = str(op.get("summary") or "").strip().rstrip("()（）")
    if summary and not _leaks_code_ident(summary):
        return _collapse_dup_zh(summary)

    verb = str(op.get("verb") or "").strip()
    # verb 只来自词表映射，应是中文；再防一手
    if verb and not _leaks_code_ident(verb):
        out = _join_verb_noun(verb, noun) if noun else verb
        if out and not _leaks_code_ident(out):
            return _collapse_dup_zh(out)

    # 不再用 raw method 名拼文案
    return ""


def _msg(
    *,
    seq: int,
    frm: str,
    to: str,
    direction: str,
    text: str,
    phase: str,
    text_source: str,
) -> dict[str, Any]:
    return {
        "seq": seq,
        "from": frm,
        "to": to,
        "dir": direction,  # request | response | self
        "text": text,
        "phase": phase,
        "text_source": text_source,
    }


def _ensure_request_parens_display(text: str, *, is_request: bool) -> str:
    t = str(text or "").strip()
    if not is_request:
        return t.rstrip("()（）").strip()
    if t.endswith("()") or t.endswith("（）"):
        return t
    return f"{t}()"


