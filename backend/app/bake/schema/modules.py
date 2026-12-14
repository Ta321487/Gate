"""论文功能模块图（与 E-R 同口径）。

默认「按身份」：按交付 roles 分枝、menus 出叶子；开题「{身份}功能模块划分为…」
只辅助身份框名与叶子中文命名，**未交付的开题模块一律丢掉**（禁止图上有、包里无）。
丢掉项写入 ``delivery_gap``（对内弱提醒 / 施工清单，**不红** label_gate、不挡导出）。
无开题枚举时回落 menus（界面小字提示，字不进 SVG）。
「按业务」：menus 按业务家族归类（对照用）。
细节开关：【】（）内子项默认不进图；展开后挂在一级模块下。
身份名不写死：材料命中则用材料称呼；否则用 schema.roles 动态 label。
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path
from typing import Any

from app.bake.schema.diagram_style import FONT_CN
from app.bake.schema.diagram_svg_util import fmt1, read_json_dict, svg_esc, text_w_cjk
from app.bake.schema.shell_menus import THESIS_DIAGRAM_SHELL_KEYS as _THESIS_SHELL_MENU_KEYS

_esc = svg_esc
_f = fmt1
_text_w = text_w_cjk


def _read_json(path):
    return read_json_dict(path, missing={}) or {}


_MODULE_LABELS_REL = Path("islands") / "module_labels.json"

# home / dashboard = 门户首页与管理端落地页，不是论文功能模块叶子
_SKIP_MENU_KEYS = frozenset({"home", "dashboard"})

# identity=按登录身份（默认）；biz=按业务；side 兼容旧参 → identity
MODULE_LAYOUTS = ("identity", "biz")
DEFAULT_MODULE_LAYOUT = "identity"

_SCHEMA_LEAF_NOTE = "以下模块名由交付菜单推断，非开题原文，仅供参考"
_ALIGNED_LEAF_NOTE = "已按交付菜单过滤开题枚举；未交付模块不进图"
_MATERIAL_WEAK_NOTE = "模块图枚举解析偏弱，部分命名已用菜单兜底（交付菜单仍为真源）"
_DELIVERY_GAP_NOTE = "开题对账：有未进图项（弱提醒，不挡导出；见图上方施工清单）"

# 材料枚举：{身份}功能模块划分为：… / {身份}功能模块划分：… / 分为|包括|包含…
# 冒号可缺：任务书常写「划分为登录注册模块、…」无「：」
# 长词在前，避免「划分为」被「划分」先吃掉留下「为」
_IDENTITY_SECTION_RE = re.compile(
    r"(?P<label>"
    r"[^\s：:，,。；;\n]{1,16}?"
    r")"
    r"(?:端)?"
    r"(?:"
    r"功能模块划分为|"
    r"功能模块划分|"
    r"功能模块(?:主要)?(?:包括|包含|如下|分为|为)|"
    r"功能(?:主要)?(?:包括|包含|如下|划分为|分为|为)|"
    r"模块划分为|"
    r"模块分为|"
    r"主要功能(?:模块)?(?:包括|包含|如下|分为|为)|"
    r"主要(?:包括|包含|含有)"
    r")"
    r"[：:]?\s*",
)

# 前台/后台是叙述口径，框上改成身份名（有 schema 则用 roles）
_END_JARGON_USER = frozenset({"前台", "前台功能", "前台模块", "门户", "客户端", "顾客端"})
_END_JARGON_ADMIN = frozenset({"后台", "后台功能", "后台管理", "后台模块", "管理端"})

# 仅「key → 业务家族」薄归类；叶子文案 / 组是否出现 / 组顺序均来自交付 menus。
# 未知 key 进 extra，不在这里发明中文名。
# 分类管理归管理员（教材「系统管理」口径）；收藏审批流按文案进收藏族。
_USER_KEYS = frozenset({"profile", "messages"})
_ARCHIVE_KEYS = frozenset({"archive", "browse_history", "my_archive", "archive_logs"})
_FAVORITE_KEYS = frozenset({"favorites"})
_CART_KEYS = frozenset({"cart"})
_ORDER_KEYS = frozenset({
    "my_orders",
    "orders",
    "coupons",
    "blind_pools",
    "group_campaigns",
    "delivery_slots",
    "price_spans",
    "purchase_permits",
    "my_permits",
    "line_specs",
    "consigns",
    "my_consigns",
    "loss_claims",
    "my_loss",
})
# 评价 / 地址与订单分家：否则用例图「管理订单」会 include 评价与地址
_REVIEW_KEYS = frozenset({"order_reviews"})
_ADDRESS_KEYS = frozenset({"addresses"})
_TICKET_KEYS = frozenset({
    "my_tickets",
    "ticket_pending",
    "ticket_records",
    "week_calendar",
    "lost_clues",
})
_SLOT_KEYS = frozenset({
    "slots",
    "my_reservations",
    "reservations",
    "care_options",
    "stay_logs",
    "my_stay",
    "shoot_bundles",
    "shoot_files",
    "my_shots",
})
_CONTENT_KEYS = frozenset({"content"})
_GUESTBOOK_KEYS = frozenset({"guestbook"})
_EXAM_KEYS = frozenset(
    {
        "exam_papers",
        "exam_attempts",
        "exam_practice",
        "exam_rank",
        "exam_wrongbook",
        "exam_questions",
        "exam_mark",
    }
)
_SURVEY_KEYS = frozenset(
    {
        "survey_forms",
        "survey_fill",
        "survey_mine",
        "survey_stats",
    }
)
_VOTE_KEYS = frozenset(
    {
        "vote_campaigns",
        "vote_cast",
        "vote_mine",
        "vote_candidates",
        "vote_results",
    }
)
_TIMEBANK_KEYS = frozenset(
    {
        "tb_account",
        "tb_ledger",
        "tb_accounts",
        "tb_ledger_admin",
    }
)
_SEAT_SELECT_KEYS = frozenset(
    {
        "seat_shows",
        "seat_map",
    }
)
_STOCK_IO_KEYS = frozenset(
    {
        "stock_moves",
        "stock_ledger",
    }
)
_E_SIGN_KEYS = frozenset(
    {
        "e_sign_mine",
        "e_sign_admin",
    }
)
_DOCLIB_KEYS = frozenset(
    {
        "doc_browse",
        "doc_mine",
        "doc_files",
        "doc_logs",
    }
)
_DM_KEYS = frozenset({"dm"})
_AI_KEYS = frozenset({"ai_assistant", "ai_knowledge"})
_ADMIN_KEYS = frozenset({"dashboard", "users", "category", "lookup_site", "lookup_type", "deadline"})

# 从子菜单文案抽组名时用的词根（命中多数叶子才采用）
_BIZ_CORES: dict[str, tuple[str, ...]] = {
    "order": ("订单", "购物", "收货"),
    "review": ("评价", "评论"),
    "address": ("地址", "收货地址"),
    "ticket": ("申请", "报修", "工单", "待办", "跟进", "回复", "认领", "报名", "选课", "借阅", "申领"),
    "favorite": ("收藏",),
    "ai": ("AI",),
    "slot": ("预订", "预约", "时段", "挂号"),
    "content": ("公告", "资讯"),
    "guestbook": ("留言",),
    "exam": ("考试", "题库", "试卷", "成绩", "刷题", "错题"),
    "survey": ("问卷", "调研", "答卷", "回收"),
    "vote": ("投票", "评选", "选票", "计票", "十佳"),
    "dm": ("私信", "聊天"),
    "archive_log": ("打卡", "随访", "监测", "晨检"),
    "cart": ("购物车", "购物"),
}

_LABEL_NOISE = ("我的", "管理", "浏览", "待办", "办理", "时段", "催办", "字典")




def looks_latin(text: str) -> bool:
    """与 er_labels.looks_latin 同口径：允许 AI/FAQ 等缩写混中文。"""
    from app.bake.schema.er_labels import looks_latin as _er_looks_latin

    return _er_looks_latin(text)



def module_labels_path(workspace: Path) -> Path:
    return workspace / _MODULE_LABELS_REL


def load_module_label_patch(workspace: Path) -> dict[str, Any]:
    return _read_json(module_labels_path(workspace))


def save_module_label_patch(workspace: Path, patch: dict[str, Any]) -> None:
    path = module_labels_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(patch, ensure_ascii=False, indent=2), encoding="utf-8")


def _menu_label(item: dict[str, Any]) -> str:
    """叶子名以交付 label 为准；拉丁文留给 module_labels 补丁，不在此硬编码中文表。"""
    lab = str(item.get("label") or "").strip()
    key = str(item.get("key") or "").strip()
    # 待办菜单「××确认」在论文里写成「××审核」更顺
    if key == "ticket_pending" and lab.endswith("确认"):
        lab = lab[:-2] + "审核"
    if lab and not looks_latin(lab):
        return lab
    return lab or key or "模块"


def _biz_id_for_item(key: str, label: str = "") -> str:
    """按菜单 key 归家族；收藏类审批流看文案，避免进泛化工单块。"""
    k = str(key or "").strip()
    lab = str(label or "")
    if not k:
        return "extra"
    if k in _USER_KEYS:
        return "user"
    if k in _FAVORITE_KEYS or (k in _TICKET_KEYS and "收藏" in lab):
        return "favorite"
    if k in _ARCHIVE_KEYS:
        return "archive"
    if k in _CART_KEYS:
        return "cart"
    if k in _REVIEW_KEYS or k.endswith("_reviews") or "review" in k:
        return "review"
    if k in _ADDRESS_KEYS:
        return "address"
    # order_* 不含 review（已上收）；避免 order_reviews 再进订单桶
    if k in _ORDER_KEYS or (k.startswith("order_") and "review" not in k):
        return "order"
    if k in _TICKET_KEYS or "ticket" in k:
        return "ticket"
    if k in _SLOT_KEYS or "reserv" in k:
        return "slot"
    if k in _CONTENT_KEYS:
        return "content"
    if k in _GUESTBOOK_KEYS:
        return "guestbook"
    if k in _EXAM_KEYS or k.startswith("exam_"):
        return "exam"
    if k in _SURVEY_KEYS or k.startswith("survey_"):
        return "survey"
    if k in _VOTE_KEYS or k.startswith("vote_"):
        return "vote"
    if k in _DOCLIB_KEYS or k.startswith("doc_"):
        return "doclib"
    if k in _TIMEBANK_KEYS or k.startswith("tb_"):
        return "timebank"
    if k in _SEAT_SELECT_KEYS or k.startswith("seat_"):
        return "seat_select"
    if k in _STOCK_IO_KEYS or k.startswith("stock_"):
        return "stock_io"
    if k in _E_SIGN_KEYS or k.startswith("e_sign"):
        return "e_sign"
    if k in _DM_KEYS:
        return "dm"
    if k in _AI_KEYS:
        return "ai"
    if k in _ADMIN_KEYS or k.startswith("lookup_"):
        return "admin"
    return "extra"


def _biz_id_for_key(key: str) -> str:
    return _biz_id_for_item(key, "")


def _node(nid: str, label: str, *, source: str, children: list[dict] | None = None) -> dict:
    out: dict[str, Any] = {"id": nid, "label": label, "source": source}
    if children:
        out["children"] = children
    return out


def _menus_for_thesis_modules(
    menus: list[Any] | None,
    *,
    proposal_text: str = "",
) -> list[Any]:
    """过滤运维壳菜单；开题正文点到该菜单名/键语义才保留。"""
    items = [m for m in (menus or []) if isinstance(m, dict)]
    if not items:
        return []
    blob = proposal_text or ""
    out: list[Any] = []
    for it in items:
        key = str(it.get("key") or "").strip()
        if key not in _THESIS_SHELL_MENU_KEYS:
            out.append(it)
            continue
        if blob and _menu_keys_for_module_text(blob, [it]):
            out.append(it)
    return out


def _menu_nodes(menus: list[Any], *, side: str) -> list[dict]:
    out: list[dict] = []
    seen: set[str] = set()
    for raw in menus or []:
        if not isinstance(raw, dict):
            continue
        key = str(raw.get("key") or "").strip()
        if not key or key in _SKIP_MENU_KEYS or key in seen:
            continue
        seen.add(key)
        out.append(_node(f"{side}:{key}", _menu_label(raw), source=f"menu:{side}"))
    return out


def _role_slot_label(roles: dict[str, Any], slot: str, fallback: str) -> str:
    """交付 roles 槽位显示名 → 身份框短名（不去「端」以外的硬编码业务词）。"""
    role = roles.get(slot) if isinstance(roles.get(slot), dict) else {}
    lab = str(role.get("label") or "").strip()
    if lab and not looks_latin(lab):
        lab = re.sub(r"[（(][^）)]*[）)]", "", lab).strip()
        if lab.endswith("端"):
            lab = lab[:-1]
        # 过长岗位名收成身份：含「管理」→ 管理员
        if len(lab) > 6 and ("管理" in lab or "主管" in lab or "总管" in lab):
            return "管理员"
        return lab or fallback
    return fallback


def _branch_label(roles: dict[str, Any], side: str) -> str:
    """兼容旧按端命名；按身份回落改用 _identity_label_from_slot。"""
    if side == "user":
        return _role_slot_label(roles, "user", "用户")
    return _role_slot_label(roles, "admin", "管理员")


def _identity_label_from_slot(roles: dict[str, Any], slot: str) -> str:
    if slot == "user":
        return _role_slot_label(roles, "user", "用户")
    if slot == "admin":
        return _role_slot_label(roles, "admin", "管理员")
    return _role_slot_label(roles, slot, slot)


def normalize_module_layout(layout: str | None) -> str:
    raw = str(layout or DEFAULT_MODULE_LAYOUT).strip().lower()
    if raw == "side":
        return "identity"
    return raw if raw in MODULE_LAYOUTS else DEFAULT_MODULE_LAYOUT


def _strip_identity_head(raw: str) -> str:
    """剥系统口吻与章头粘连（去空白后「（二）主要功能读者」→「读者」）。"""
    lab = (raw or "").strip()
    lab = re.sub(r"^(?:本系统|系统的|系统|本)", "", lab)
    for _ in range(4):
        nxt = re.sub(r"^[（(][一二三四五六七八九十百零〇\d]+[）)]", "", lab)
        nxt = re.sub(r"^[一二三四五六七八九十]+、", "", nxt)
        nxt = re.sub(r"^\d+[.\．、]", "", nxt)
        nxt = re.sub(
            r"^(?:研究内容与拟实现功能|拟实现功能|研究内容|主要功能)",
            "",
            nxt,
        )
        nxt = nxt.strip("的之 \t")
        if nxt == lab:
            break
        lab = nxt
    for suf in ("功能模块", "功能", "模块", "端"):
        if lab.endswith(suf) and len(lab) > len(suf):
            lab = lab[: -len(suf)]
    lab = lab.strip("的之 \t")
    # 章头没剥净的不进身份框
    if any(t in lab for t in ("主要功能", "研究内容", "拟实现")):
        return ""
    return lab or (raw or "").strip()


def _remap_end_jargon(label: str, schema: dict[str, Any] | None) -> str:
    """光杆「前台/后台」映射到交付角色；「主办方商家后台」只剥尾缀，禁止并进 admin。

    旧逻辑 ``endswith("后台")`` 会把「主办方商家后台」与「平台管理员后台」都映射成
    同一 admin 名，后段被 ``seen_lab`` 丢弃，商家枚举整段串到平台管理员——多端票务/
    多商家开题必中。只认 jargon 全集；带角色前缀的仅剥「前台/后台」尾。
    """
    lab = (label or "").strip()
    roles = (
        schema.get("roles")
        if isinstance(schema, dict) and isinstance(schema.get("roles"), dict)
        else {}
    )
    if lab in _END_JARGON_USER:
        return _identity_label_from_slot(roles, "user")
    if lab in _END_JARGON_ADMIN:
        return _identity_label_from_slot(roles, "admin")
    for suf in ("前台", "后台"):
        if lab.endswith(suf) and len(lab) > len(suf):
            stem = lab[: -len(suf)].strip("的之 \t")
            if stem:
                return stem
            return _identity_label_from_slot(
                roles, "user" if suf == "前台" else "admin"
            )
    return lab


_BRACKET_OPEN = "【（("
_BRACKET_CLOSE = "】）)"
_BRACKET_PAIR = {"】": "【", "）": "（", ")": "("}


def _split_detail_items(detail: str) -> list[str]:
    """括号内顿号不切；顶层顿号/分号才切开。"""
    text = (detail or "").strip().strip("，,。；;、")
    if not text:
        return []
    out: list[str] = []
    buf: list[str] = []
    depth = 0

    def flush() -> None:
        nonlocal buf
        p = "".join(buf).strip().strip("。．.")
        buf = []
        if p and p not in out:
            out.append(p[:24])

    for ch in text:
        if ch in _BRACKET_OPEN:
            depth += 1
            buf.append(ch)
            continue
        if ch in _BRACKET_CLOSE and depth > 0:
            depth -= 1
            buf.append(ch)
            continue
        if depth == 0 and ch in "、；;，,\n":
            flush()
            continue
        buf.append(ch)
    flush()
    return out


def _peel_module_brackets(raw: str) -> tuple[str, list[str]]:
    """深度配对剥【】（）()；嵌套括号不误切。半角/全角闭括号可混用。"""
    text = (raw or "").strip().strip("，,。；;")
    if not text:
        return "", []
    details: list[str] = []
    name_chars: list[str] = []
    i = 0
    n = len(text)

    def _closes(opener: str, ch: str) -> bool:
        if opener == "【":
            return ch == "】"
        # （ 与 ( 互通
        return ch in "）)"

    while i < n:
        ch = text[i]
        if ch not in _BRACKET_OPEN:
            name_chars.append(ch)
            i += 1
            continue
        stack = [ch]
        j = i + 1
        while j < n and stack:
            c = text[j]
            if c in _BRACKET_OPEN:
                stack.append(c)
            elif _closes(stack[-1], c):
                stack.pop()
            elif c in _BRACKET_CLOSE and stack:
                # 开题常写「（…)」混用；任意闭括号弹出一层
                stack.pop()
            j += 1
        if not stack:
            inner = text[i + 1 : j - 1]
            details.extend(_split_detail_items(inner))
            i = j
        else:
            name_chars.append(ch)
            i += 1
    name = "".join(name_chars).strip().strip("，,。；;")
    return name, details


_MAX_MODULE_LABEL_LEN = 18  # 一级模块名；更长多半是吃进了后文章节


def _truncate_module_enum_body(body: str) -> str:
    """枚举句在首个顶层句号结束；避免末段身份吞掉后文「2.1.2 文献研究法…」。"""
    text = body or ""
    if not text:
        return ""
    depth = 0
    for i, ch in enumerate(text):
        if ch in _BRACKET_OPEN:
            depth += 1
            continue
        if ch in _BRACKET_CLOSE and depth > 0:
            depth -= 1
            continue
        if depth != 0:
            continue
        if ch in "。．":
            return text[:i]
        # 无句号时：章节号 + 研究/章节 起头也截断
        if ch.isdigit() and i + 2 < len(text) and text[i + 1] == ".":
            j = i
            while j < len(text) and (text[j].isdigit() or text[j] == "."):
                j += 1
            tail = text[j : j + 8]
            if j > i + 1 and any(k in tail for k in ("研究", "章", "节", "方法", "技术")):
                return text[:i]
    m = re.search(r"(?:模块|管理|分析|购物车|申请售后)[）】)]?[。．]?(\d+\.\d+)", text)
    if m:
        return text[: m.start(1)]
    return text


def _is_leaked_section_module_label(name: str) -> bool:
    """下一段「…功能模块划分(为)…」未切开时会整句进叶子；一律丢掉。"""
    s = name or ""
    return any(
        t in s
        for t in (
            "功能模块划分为",
            "功能模块划分",
            "模块划分为",
            "模块分为",
            "功能模块包括",
            "功能主要包括",
            "主要功能包括",
            "端功能涉及",
            "功能涉及",
        )
    )


def _is_prose_module_label(name: str) -> bool:
    """叙述句/开题散文冒充一级模块名 → 不进图。"""
    s = (name or "").strip().rstrip("等")
    if not s:
        return True
    if any(
        t in (name or "")
        for t in (
            "涉及",
            "端功能",
            "具备",
            "支持",
            "涵盖",
            "从而",
            "进行",
            "实现了",
            "旨在",
            "全方位",
            "深度契合",
            "紧扣",
            "立足",
            "不仅",
            "有效",
            "切实",
        )
    ):
        return True
    if (name or "").count("的") >= 2:
        return True
    # 过长且含顿号腔/多连接 → 多半是没切开的枚举残段
    if len(s) > 14:
        return True
    return False


# 一级枚举硬分隔（括号外）；含中英文逗号——任务书常写「A模块，B模块」
_HARD_MODULE_SEPS = frozenset("、；;，,")
# 「××模块」之后的软接驳（不穷举文风；未写「模块」的词组不靠这些切开，避免「购物车与在线支付模块」误伤）
_SOFT_MODULE_CONJ = ("以及", "及", "和", "与", "还有", "并")


def _match_soft_module_conj(text: str, i: int) -> int:
    for conj in _SOFT_MODULE_CONJ:
        if text.startswith(conj, i):
            return len(conj)
    return 0


def _buf_ends_module_unit(buf: list[str]) -> bool:
    """当前缓冲是否已是完整一级单元：…模块 或 …模块【/（细节）。"""
    s = "".join(buf)
    if not s:
        return False
    if s.endswith("模块"):
        return True
    if s[-1] in _BRACKET_CLOSE:
        name, _ = _peel_module_brackets(s)
        return bool(name) and name.endswith("模块")
    return False


def _split_top_modules(body: str) -> list[tuple[str, list[str]]]:
    """一级模块名 + 括号细节；括号内不拆成并列一级。

    切分口径（换说法仍稳）：
    - 硬分隔：顿号/分号/逗号（括号外一律切）
    - 软接驳：仅当上一单元已以「模块」收束时，才吃掉「以及/及/和/与/…」
    - 括号内「库存以及预警」等叙述不切
    """
    text = re.sub(r"\s+", "", _truncate_module_enum_body(body or ""))
    text = text.rstrip("。．.;；")
    if not text:
        return []
    items: list[tuple[str, list[str]]] = []
    buf: list[str] = []
    depth = 0

    def flush() -> None:
        nonlocal buf
        raw = "".join(buf).strip().strip("，,。；;")
        buf = []
        if not raw:
            return
        name, details = _peel_module_brackets(raw)
        if not name:
            return
        # 过长名 = 枚举越界吃进正文，丢弃
        if len(name) > _MAX_MODULE_LABEL_LEN:
            return
        # 下一段身份头 / 开题散文粘进本段叶子
        if _is_leaked_section_module_label(name) or _is_prose_module_label(name):
            return
        items.append((name, details))

    def try_sep_at(i: int) -> int | None:
        """若此处应切开，返回应跳过的分隔长度；否则 None。"""
        if depth != 0:
            return None
        ch = text[i]
        if ch in _HARD_MODULE_SEPS:
            return 1
        if _buf_ends_module_unit(buf):
            n = _match_soft_module_conj(text, i)
            if n:
                return n
        return None

    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in _BRACKET_OPEN:
            depth += 1
            buf.append(ch)
            i += 1
            continue
        if ch in _BRACKET_CLOSE and depth > 0:
            depth -= 1
            buf.append(ch)
            i += 1
            # …模块【细节】之后若直接「以及/和」下一模块，立刻切
            sep_n = try_sep_at(i) if i < n else None
            if sep_n is not None:
                flush()
                i += sep_n
            continue
        sep_n = try_sep_at(i)
        if sep_n is not None:
            flush()
            i += sep_n
            continue
        buf.append(ch)
        i += 1
    flush()
    return items


def parse_identity_modules(
    text: str,
    *,
    schema: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """从材料正文抽「身份 → 一级模块」；身份名不写死业务词表。"""
    raw = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    if not raw.strip():
        return []
    # 换行常打断词，枚举段内去空白便于切分；匹配仍用去空白副本定位
    flat = re.sub(r"[ \t]+", "", raw)
    flat_one = re.sub(r"\n+", "", flat)
    matches = list(_IDENTITY_SECTION_RE.finditer(flat_one))
    if not matches:
        return []

    sections: list[dict[str, Any]] = []
    seen_lab: set[str] = set()
    for i, m in enumerate(matches):
        head = _strip_identity_head(m.group("label") or "")
        if not head or len(head) > 12:
            continue
        # 排除「系统功能模块划分为」这类无身份头
        if head in ("系统", "本系统", "总体", "整体"):
            continue
        label = _remap_end_jargon(head, schema)
        if not label or label in seen_lab:
            continue
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(flat_one)
        # 截到句号段末（下一段身份已由 matches 切开；末段另截后文）
        body = _truncate_module_enum_body(flat_one[start:end])
        mods = _split_top_modules(body)
        if not mods:
            continue
        seen_lab.add(label)
        sections.append(
            {
                "label": label,
                "modules": [{"label": n, "details": d} for n, d in mods],
            }
        )
    return sections


def apply_proposal_hints(model: dict[str, Any], proposal_text: str = "") -> dict[str, Any]:
    """用开题词微调「按业务」一级分支称呼（不增删节点；不改按身份框名）。"""
    if str(model.get("layout") or "") == "identity":
        return model
    text = proposal_text or ""
    root = model.get("root") if isinstance(model.get("root"), dict) else {}
    roots = root.get("children") or []
    if not isinstance(roots, list):
        return model
    for r in roots:
        if not isinstance(r, dict):
            continue
        rid = str(r.get("id") or "")
        if rid == "biz:user":
            if re.search(r"用户模块|注册登录", text):
                r["label"] = "用户模块"
        elif rid == "biz:admin":
            if re.search(r"管理员模块|系统管理", text):
                r["label"] = "管理员模块"
        elif rid == "biz:extra":
            if re.search(r"扩展功能|辅助功能", text):
                r["label"] = "扩展功能"
    return model


def _index_menu_items(menus: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
    """menu key → 各端出现的叶子（同 key 不同 label 都保留，如浏览/管理）。"""
    indexed: dict[str, list[dict[str, Any]]] = {}
    seen_pair: set[tuple[str, str]] = set()
    for side in ("user", "admin"):
        for raw in menus.get(side) or []:
            if not isinstance(raw, dict):
                continue
            key = str(raw.get("key") or "").strip()
            if not key or key in _SKIP_MENU_KEYS:
                continue
            lab = _menu_label(raw)
            pair = (key, lab)
            if pair in seen_pair:
                continue
            seen_pair.add(pair)
            indexed.setdefault(key, []).append(
                _node(f"{side}:{key}", lab, source=f"menu:{side}")
            )
    return indexed


def _archive_biz_label(schema: dict[str, Any]) -> str:
    entities = schema.get("entities") if isinstance(schema.get("entities"), dict) else {}
    ent = entities.get("archive") if isinstance(entities.get("archive"), dict) else {}
    lab = str(ent.get("label") or "").strip()
    if lab and not looks_latin(lab):
        return lab if lab.endswith("模块") else f"{lab}模块"
    return "业务模块"


def _strip_label_noise(lab: str) -> str:
    out = lab
    for a in _LABEL_NOISE:
        out = out.replace(a, "")
    return out.strip() or lab


def _infer_biz_label(biz_id: str, kids: list[dict], schema: dict[str, Any]) -> str:
    """组名：档案跟实体；用户/管理员固定；其余从交付子菜单文案推断。"""
    if biz_id == "archive":
        return _archive_biz_label(schema)
    if biz_id == "user":
        return "用户模块"
    if biz_id == "admin":
        return "管理员模块"
    if biz_id == "favorite":
        return "收藏模块"
    if biz_id == "extra":
        return "其它功能"

    non_auth = [c for c in kids if str(c.get("source") or "") != "auth"]
    labs = [str(c.get("label") or "").strip() for c in non_auth]
    labs = [x for x in labs if x]
    if not labs:
        return "功能模块"
    if len(labs) == 1:
        return labs[0]

    cores = _BIZ_CORES.get(biz_id) or ()
    need = max(1, (len(labs) + 1) // 2)
    for core in cores:
        if sum(1 for lab in labs if core in lab) >= need:
            return core if core.endswith("模块") else f"{core}模块"

    stems = [_strip_label_noise(x) for x in labs]
    # 最短且出现在全部原文中的词干
    for stem in sorted({s for s in stems if s}, key=len):
        if all(stem in lab for lab in labs):
            return stem if stem.endswith("模块") else f"{stem}模块"

    stem0 = stems[0] if stems else labs[0]
    return stem0 if stem0.endswith("模块") else f"{stem0}模块"


def _merge_slot_order_buckets(
    buckets: dict[str, list[dict]],
    biz_order: list[str],
) -> None:
    """酒店等同时有号源预订与订单壳时，合并为一支，避免预订+订单并立。"""
    if "slot" not in buckets or "order" not in buckets:
        return
    buckets["slot"].extend(buckets.pop("order"))
    if "order" in biz_order:
        biz_order.remove("order")


def _auth_nodes() -> list[dict]:
    return [
        _node("auth:register", "注册", source="auth"),
        _node("auth:login", "登录", source="auth"),
    ]


def _menu_keys_in_order(menus: dict[str, Any]) -> list[str]:
    """用户端 → 管理端出现顺序，决定业务块先后。"""
    out: list[str] = []
    seen: set[str] = set()
    for side in ("user", "admin"):
        for raw in menus.get(side) or []:
            if not isinstance(raw, dict):
                continue
            key = str(raw.get("key") or "").strip()
            if not key or key in _SKIP_MENU_KEYS or key in seen:
                continue
            seen.add(key)
            out.append(key)
    return out


def _reorder_biz_ids(biz_ids: list[str]) -> list[str]:
    """用户靠前、管理员与其它靠后；中间保持菜单首现顺序。"""
    head = [b for b in biz_ids if b == "user"]
    mid = [b for b in biz_ids if b not in ("user", "admin", "extra")]
    tail = [b for b in biz_ids if b == "admin"]
    extra = [b for b in biz_ids if b == "extra"]
    return head + mid + tail + extra


def _model_by_side(schema: dict[str, Any], *, title: str) -> dict[str, Any]:
    """兼容旧调用：等价于按身份的 schema 回落。"""
    return _model_by_identity_from_schema(schema, title=title)


def _module_leaf_nodes(
    modules: list[dict[str, Any]],
    *,
    branch_id: str,
    source: str,
    expand_details: bool,
) -> list[dict]:
    out: list[dict] = []
    for i, mod in enumerate(modules):
        if not isinstance(mod, dict):
            continue
        lab = str(mod.get("label") or "").strip()
        if not lab:
            continue
        mid = f"{branch_id}:m{i}"
        raw_details = [str(d).strip() for d in (mod.get("details") or []) if str(d).strip()]
        # 同父下细节短签去重
        details: list[str] = []
        seen_detail: set[str] = set()
        for d in raw_details:
            key = _clean_module_leaf_label(d) or d
            if key in seen_detail:
                continue
            seen_detail.add(key)
            details.append(d)
        if expand_details and details:
            kids = [
                _node(f"{mid}:d{j}", d, source=f"{source}:detail")
                for j, d in enumerate(details)
            ]
            for k in kids:
                k["orient"] = "v"
            node = _node(mid, lab, source=source, children=kids)
            # 有子层时一级模块横排，细节竖排
        else:
            node = _node(mid, lab, source=source)
            node["orient"] = "v"
        out.append(node)
    return out


def _side_menu_items(menus: list[Any]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw in menus or []:
        if not isinstance(raw, dict):
            continue
        key = str(raw.get("key") or "").strip()
        if not key or key in _SKIP_MENU_KEYS or key in seen:
            continue
        seen.add(key)
        out.append(raw)
    return out


def _menu_keys_for_module_text(text: str, menu_items: list[dict[str, Any]]) -> list[str]:
    """开题模块名/细节 → 交付 menu key；无命中则该模块不进按身份图。"""
    blob = text or ""
    hits: list[str] = []
    for it in menu_items:
        lab = str(it.get("label") or "")
        key = str(it.get("key") or "")
        if not key:
            continue
        stem = (
            lab.replace("管理", "")
            .replace("我的", "")
            .replace("浏览", "")
            .replace("记录", "")
        )
        if stem and len(stem) >= 2 and stem in blob:
            hits.append(key)
        elif lab and lab in blob:
            hits.append(key)
        elif key == "cart" and "购物车" in blob:
            hits.append(key)
        elif key in ("orders", "my_orders") and "订单" in blob:
            hits.append(key)
        elif key == "guestbook" and any(t in blob for t in ("留言", "反馈")):
            hits.append(key)
        elif key == "item_comments" and "评论" in blob and "留言" not in blob:
            hits.append(key)
        elif key == "content" and any(t in blob for t in ("活动", "公告", "促销", "资讯")):
            hits.append(key)
        elif key in ("archive", "my_archive") and any(
            t in blob for t in ("商品", "农产品", "档案", "视频", "文章", "曲目", "图书")
        ):
            hits.append(key)
        elif key == "profile" and any(t in blob for t in ("个人", "资料", "中心")):
            hits.append(key)
        elif key == "addresses" and "地址" in blob:
            hits.append(key)
        elif key == "favorites" and "收藏" in blob:
            hits.append(key)
        elif key == "category" and "分类" in blob:
            hits.append(key)
        elif key == "users" and "用户" in blob:
            hits.append(key)
        elif key == "dm" and any(t in blob for t in ("客服", "私信", "在线沟通")):
            hits.append(key)
        elif key in ("order_reviews",) and "评价" in blob:
            hits.append(key)
        elif key.startswith("ticket") and any(
            t in blob for t in ("售后", "报修", "申请", "工单", "审批")
        ):
            hits.append(key)
        elif key in ("slots", "my_reservations", "reservations") and any(
            t in blob for t in ("预约", "预订", "挂号")
        ):
            hits.append(key)
        elif key == "banners" and any(
            t in blob for t in ("广告位", "轮播", "横幅", "Banner", "banner")
        ):
            hits.append(key)
        elif key in ("schedule_jobs", "scheduled_tasks", "jobs", "cron") and any(
            t in blob for t in ("定时任务", "定时", "调度")
        ):
            hits.append(key)
        elif key == "online_sessions" and any(
            t in blob for t in ("在线用户", "在线会话", "在线人数")
        ):
            hits.append(key)
    out: list[str] = []
    seen: set[str] = set()
    for k in hits:
        if k not in seen:
            seen.add(k)
            out.append(k)
    return out


def _cover_stem(lab: str) -> str:
    s = (lab or "").strip()
    for w in ("模块", "功能", "管理", "我的", "浏览", "记录"):
        s = s.replace(w, "")
    return s.strip()


def _labels_share_cover_stem(a: str, b: str, *, min_len: int = 2) -> bool:
    """开题短签与菜单名共享足够长前缀 → 视为已覆盖（不维护异名词表）。"""
    sa, sb = _cover_stem(a), _cover_stem(b)
    if len(sa) < min_len or len(sb) < min_len:
        return False
    n = 0
    for x, y in zip(sa, sb):
        if x != y:
            break
        n += 1
    return n >= min_len


def _detail_texts_cover_menu(
    details_pool: list[str],
    *,
    menu_lab: str,
    menu_key: str,
) -> bool:
    """开题已点名的菜单能力 → 勿再 menu_pad 成并列叶子。"""
    ml = (menu_lab or "").strip()
    stem = _cover_stem(ml)
    for d in details_pool:
        ds = str(d).strip()
        if not ds:
            continue
        if ml and (ml == ds or ml in ds or ds in ml):
            return True
        if stem and len(stem) >= 2 and stem in ds:
            return True
        if _labels_share_cover_stem(ml, ds):
            return True
        if _menu_keys_for_module_text(ds, [{"key": menu_key, "label": ml}]):
            return True
    return False


_AUTH_LABEL_EXACT = frozenset(
    {
        "登录",
        "注册",
        "登录注册",
        "注册登录",
        "用户登录",
        "用户注册",
        "管理员登录",
        "商家登录",
        "商户登录",
    }
)


def _is_auth_module_label(lab: str) -> bool:
    """仅短认证名；禁止「…系统后台登录」这类散文因含「登录」混进认证叶子。"""
    s = (lab or "").strip()
    if not s or _is_prose_module_label(s):
        return False
    for suf in ("模块", "功能"):
        if s.endswith(suf) and len(s) > len(suf):
            s = s[: -len(suf)].strip()
    if s in _AUTH_LABEL_EXACT:
        return True
    return bool(
        re.fullmatch(
            r"(?:用户|管理员|商家|商户|学员|患者)?(?:登录注册|注册登录|登录|注册)",
            s,
        )
    )


def _score_identity_section(sec_lab: str, *, slot: str, role_lab: str) -> int:
    """材料身份段 → 交付 user/admin/staff 槽；未交付岗位不得挂枝。"""
    s = (sec_lab or "").strip()
    if not s:
        return 0
    sc = 0
    rl = (role_lab or "").strip()
    if rl and (rl in s or s in rl):
        sc += 10
    if slot == "user" and any(
        t in s for t in ("用户", "买家", "读者", "学生", "住客", "顾客", "会员", "患者")
    ):
        sc += 8
    if slot == "admin" and any(t in s for t in ("管理员", "平台", "总管", "馆长", "主管")):
        sc += 8
    if slot == "staff" and any(
        t in s
        for t in ("商家", "商户", "店家", "馆员", "骑手", "店员", "前台", "楼管", "主办方")
    ):
        sc += 8
    # 商家/馆员/主办方等非 user/admin 槽：挂 user/admin 时打低分，避免误占总管枝
    if slot in ("user", "admin") and any(
        t in s for t in ("商家", "商户", "店家", "馆员", "骑手", "主办方")
    ):
        # 「平台管理员」含「管理」但不应因误伤；仅当段头像商家/主办方时扣分
        if not any(t in s for t in ("管理员", "总管", "馆长", "主管")):
            sc -= 20
    if slot == "user" and any(t in s for t in ("管理", "后台")):
        sc -= 6
    if slot == "admin" and any(t in s for t in ("用户", "买家", "学生")) and "管理" not in s:
        sc -= 6
    return sc


def _delivered_staff_posts(schema: dict[str, Any]) -> list[dict[str, Any]]:
    roles = schema.get("roles") if isinstance(schema.get("roles"), dict) else {}
    posts = roles.get("staff_posts")
    if not isinstance(posts, list):
        return []
    return [p for p in posts if isinstance(p, dict) and p.get("id")]


def _staff_menu_items(schema: dict[str, Any], post: dict[str, Any]) -> list[dict[str, Any]]:
    """岗位可见管理菜单：非 superOnly ∩ 岗位 pack。"""
    from app.bake.staff_posts import PACK_ADMIN_MENUS

    packs = post.get("packs") if isinstance(post.get("packs"), list) else []
    allowed: set[str] = set()
    for pk in packs:
        base = PACK_ADMIN_MENUS.get(str(pk))
        if base:
            allowed |= set(base)
    admin = (schema.get("menus") or {}).get("admin") or []
    out: list[dict[str, Any]] = []
    for m in admin:
        if not isinstance(m, dict) or not m.get("key"):
            continue
        if m.get("superOnly"):
            continue
        key = str(m.get("key"))
        if allowed and key not in allowed and key != "messages":
            continue
        out.append(m)
    return out


def _pick_material_section(
    sections: list[dict[str, Any]],
    *,
    slot: str,
    role_lab: str,
    used: set[int],
) -> dict[str, Any] | None:
    ranked: list[tuple[int, int, dict[str, Any]]] = []
    for i, sec in enumerate(sections):
        if i in used:
            continue
        sc = _score_identity_section(str(sec.get("label") or ""), slot=slot, role_lab=role_lab)
        if sc > 0:
            ranked.append((sc, i, sec))
    if not ranked:
        return None
    ranked.sort(key=lambda x: (-x[0], x[1]))
    _sc, idx, sec = ranked[0]
    used.add(idx)
    return sec


def _format_menu_module_label(lab: str) -> str:
    """菜单叶子进图前的底稿名；短签化由 `_clean_module_leaf_label` 统一收。"""
    return (lab or "").strip()


def _role_prefix_candidates(role_lab: str) -> list[str]:
    """子节点可剥的角色前缀（最长优先）；父框已写身份则叶子不重复。"""
    lab = (role_lab or "").strip()
    if not lab:
        return []
    cands: list[str] = [lab]
    if lab.startswith("平台") and len(lab) > 2:
        cands.append(lab[2:])
    if "管理员" in lab:
        cands.append("管理员")
    if any(t in lab for t in ("买家", "用户", "顾客", "会员", "读者", "学生")):
        cands.extend(["用户", "买家", "顾客", "会员"])
    if any(t in lab for t in ("商家", "商户", "店家")):
        cands.extend(["商家", "商户", "店家", "店铺"])
    # 去重、最长优先，避免短前缀先吃掉
    uniq: list[str] = []
    seen: set[str] = set()
    for p in sorted(cands, key=len, reverse=True):
        p = p.strip()
        if p and p not in seen:
            seen.add(p)
            uniq.append(p)
    return uniq


_LEAF_SUFFIXES = ("子模块", "功能模块", "模块", "功能")
_LEAF_HEAD_NOISE = ("全局", "全平台", "整个平台")
# 超过此字数或含「与/和/及」并列 → 优先换成菜单短名（不砍字加「等」）
_LEAF_SHORT_PREFER = 6


def _clean_module_leaf_label(lab: str, *, role_lab: str = "") -> str:
    """图面短签：去角色前缀、去「模块/功能」尾、去全局腔/「等」；不截断加「等」。"""
    original = (lab or "").strip()
    if not original:
        return ""
    s = original.rstrip("等").strip()
    for pref in _role_prefix_candidates(role_lab):
        if s.startswith(pref) and len(s) > len(pref):
            rest = s[len(pref) :].lstrip("的之 \t")
            if rest:
                s = rest
                break
    for suf in _LEAF_SUFFIXES:
        if s.endswith(suf) and len(s) > len(suf):
            s = s[: -len(suf)]
            break
    s = s.strip("的之 \t").rstrip("等").strip()
    for noise in _LEAF_HEAD_NOISE:
        if s.startswith(noise) and len(s) > len(noise):
            s = s[len(noise) :].lstrip("的之 \t")
            break
    # 并列长称（购物车与在线支付 / 用户与商家账号管理）不在此手拆，交给菜单短名替换
    return s.strip() or original.rstrip("等").strip() or original


def _menu_alt_shorts(
    *,
    role_lab: str,
    menu_items: list[dict[str, Any]],
    keys: list[str],
) -> list[str]:
    by_key = {
        str(it.get("key") or ""): it
        for it in menu_items
        if isinstance(it, dict) and it.get("key")
    }
    alts: list[str] = []
    for k in keys:
        it = by_key.get(k)
        if not it:
            continue
        alt = _clean_module_leaf_label(_menu_label(it), role_lab=role_lab)
        if alt:
            alts.append(alt)
    return alts


def _prefer_short_leaf_label(
    lab: str,
    *,
    role_lab: str,
    menu_items: list[dict[str, Any]] | None = None,
    keys: list[str] | None = None,
) -> str:
    cleaned = _clean_module_leaf_label(lab, role_lab=role_lab)
    if not cleaned:
        return lab
    need_menu = len(cleaned) > _LEAF_SHORT_PREFER or any(
        c in cleaned for c in ("与", "和", "及")
    )
    if not need_menu:
        return cleaned
    if not menu_items or not keys:
        return cleaned
    alts = _menu_alt_shorts(role_lab=role_lab, menu_items=menu_items, keys=keys)
    if not alts:
        return cleaned
    # 并列/超长：直接换最短菜单名（避免「用户与商家账号管理」手拆成光杆「用户」）
    return min(alts, key=lambda a: (len(a), a))


# 商城开题常写「促销提报/审批」；交付只有活动公告 + 活动价窗口，无审批流。
_PROMO_APPROVAL_RE = re.compile(r"促销.{0,10}审批|活动.{0,10}审批|促销审批")
_PROMO_SUBMIT_RE = re.compile(
    r"促销.{0,10}提报|活动.{0,10}提报|促销活动发布|发布促销|促销发布|添加促销"
)


def honest_shop_promo_material_text(text: str) -> str:
    """把未交付的促销审批/提报腔收成已交付说法（模块图/用例图共用）。"""
    s = str(text or "").strip()
    if not s:
        return s
    if _PROMO_APPROVAL_RE.search(s):
        if "模块" in s or s.endswith("等"):
            return "活动管理模块"
        return "活动内容"
    if _PROMO_SUBMIT_RE.search(s) or ("促销" in s and "发布" in s):
        if "模块" in s or s.endswith("等"):
            return "活动管理模块"
        # 商家维护价窗；管理员侧同收成活动内容，避免再冒「审批」
        if any(t in s for t in ("提报", "发布", "添加")):
            return "活动价窗口"
        return "活动内容"
    return s


_OP_VERBS = (
    "查看",
    "打开",
    "查询",
    "浏览",
    "添加",
    "新增",
    "修改",
    "删除",
    "提交",
    "办理",
    "审核",
    "发布",
)


def _clip_operation_label(text: str, module_lab: str) -> str:
    """操作框要短：能进竖排，且不超过叶子闸。"""
    s = re.sub(r"\s+", "", str(text or ""))
    lab = str(module_lab or "").strip()
    if lab and lab in s and len(s) > _LEAF_GATE_MAX_LEN:
        s = s.replace(lab, "", 1)
    s = s.strip("的了")
    if not s:
        return ""
    if len(s) <= _LEAF_GATE_MAX_LEN:
        return s
    for verb in _OP_VERBS:
        if s.startswith(verb):
            return verb
    return s[:_LEAF_GATE_MAX_LEN]


def _operations_for_menu(
    *,
    key: str,
    label: str,
    side: str,
    schema: dict[str, Any] | None,
) -> list[str]:
    """操作名与用例图 include 同一流程台，不另写一套动词。"""
    try:
        from app.bake.schema.usecase_descriptions import _case_kind
        from app.services.usecase_flows import diagram_phrases
    except Exception:  # noqa: BLE001
        return ["查看", "办理" if side == "user" else "维护"]
    kind = ""
    if key:
        kind = _case_kind(key, "user" if side == "user" else "admin")
    ph = diagram_phrases(kind or "open", label=label or "功能", schema=schema)
    if not ph:
        ph = diagram_phrases("open", label=label or "功能")
    out: list[str] = []
    for raw in (ph or {}).get("includes") or []:
        s = _clip_operation_label(str(raw), label)
        if s and s not in out and s != label:
            out.append(s)
        if len(out) >= 2:
            break
    fallback = ("查看", "办理") if side == "user" else ("查看", "维护")
    for extra in fallback:
        if len(out) >= 2:
            break
        if extra not in out:
            out.append(extra)
    return out[:2]


def _attach_operation_details(
    mods: list[dict[str, Any]],
    *,
    side: str,
    menu_items: list[dict[str, Any]],
    schema: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    """材料没写操作时，用已交付菜单的流程台补两笔，供功能结构图第三层。"""
    for mod in mods:
        if not isinstance(mod, dict):
            continue
        if any(str(d).strip() for d in (mod.get("details") or [])):
            continue
        lab = str(mod.get("label") or "").strip()
        if not lab:
            continue
        if _is_auth_module_label(lab):
            mod["details"] = ["登录", "注册"] if "注册" in lab else ["登录"]
            continue
        keys = _menu_keys_for_module_text(lab, menu_items) if menu_items else []
        key = keys[0] if keys else ""
        mod["details"] = _operations_for_menu(
            key=key, label=lab, side=side, schema=schema
        )
    return mods


def _polish_identity_modules(
    mods: list[dict[str, Any]],
    *,
    role_lab: str,
    menu_items: list[dict[str, Any]] | None = None,
    side: str = "",
    schema: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """对齐/回落之后统一短签；丢散文；全选题同一过滤器。"""
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for mod in mods:
        if not isinstance(mod, dict):
            continue
        lab = honest_shop_promo_material_text(str(mod.get("label") or "").strip())
        if not lab or _is_prose_module_label(lab) or _is_leaked_section_module_label(lab):
            continue
        details = [
            honest_shop_promo_material_text(str(d).strip())
            for d in (mod.get("details") or [])
            if str(d).strip()
        ]
        details = [d for d in details if d]
        keys = (
            _menu_keys_for_module_text(lab, menu_items)
            if menu_items
            else []
        )
        short = _prefer_short_leaf_label(
            lab, role_lab=role_lab, menu_items=menu_items, keys=keys or None
        )
        short = honest_shop_promo_material_text(short) if short else short
        if not short or _is_prose_module_label(short):
            continue
        if short in seen:
            continue
        seen.add(short)
        out.append({"label": short, "details": details})
    return _attach_operation_details(
        out, side=side, menu_items=list(menu_items or []), schema=schema
    )


def _align_material_modules_to_menus(
    material_mods: list[dict[str, Any]],
    *,
    side: str,
    menus: list[Any],
    role_lab: str = "",
) -> list[dict[str, Any]]:
    """开题一级模块 ∩ 交付 menus；命名跟开题，缺的用菜单补上；出列表前短签化。"""
    aligned, _stats = _align_material_modules_to_menus_with_stats(
        material_mods, side=side, menus=menus, role_lab=role_lab
    )
    return aligned


def _align_material_modules_to_menus_with_stats(
    material_mods: list[dict[str, Any]],
    *,
    side: str,
    menus: list[Any],
    role_lab: str = "",
    schema: dict[str, Any] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """同 :func:`_align_material_modules_to_menus`，并返回材料对齐覆盖统计。

    stats 含 ``dropped``（开题有、菜单对不上）/ ``padded``（菜单有、开题未点名）标签列表，
    供 ``delivery_gap`` 施工清单；不决定图上是否假画未交付模块。
    """
    menu_items = _side_menu_items(menus)
    covered: set[str] = set()
    out: list[dict[str, Any]] = []
    eligible = 0
    kept = 0
    details_pool: list[str] = []
    dropped_labs: list[str] = []
    padded_labs: list[str] = []

    for mod in material_mods:
        if not isinstance(mod, dict):
            continue
        lab = str(mod.get("label") or "").strip()
        if not lab:
            continue
        # 散文/泄漏段头：绝不当认证、不对齐进图（也不进施工清单）
        if _is_leaked_section_module_label(lab) or _is_prose_module_label(lab):
            continue
        details = [str(d).strip() for d in (mod.get("details") or []) if str(d).strip()]
        if _is_auth_module_label(lab):
            out.append({"label": lab, "details": details})
            details_pool.extend(details)
            kept += 1
            eligible += 1
            continue
        eligible += 1
        # 只按一级模块名对齐交付；细节里的词不得决定「是否保留」一级模块（防幽灵）
        keys = _menu_keys_for_module_text(lab, menu_items)
        if not keys:
            # 开题单独写了支付、菜单没有支付页：并进购物车细节，不要丢掉
            if side == "user" and "支付" in lab:
                for row in out:
                    if "购物车" in str(row.get("label") or ""):
                        dets = [str(d) for d in (row.get("details") or [])]
                        if not any("支付" in d for d in dets):
                            dets.append("在线支付")
                        row["details"] = dets
                        break
            dropped_labs.append(lab)
            continue
        covered.update(keys)
        out.append({"label": lab, "details": details})
        details_pool.extend(details)
        kept += 1

    if side == "user" and not any(_is_auth_module_label(str(m.get("label") or "")) for m in out):
        out.insert(0, {"label": "登录注册模块", "details": []})
    elif side == "admin" and not any(_is_auth_module_label(str(m.get("label") or "")) for m in out):
        out.insert(0, {"label": "登录模块", "details": []})

    # 已保留的一级短签也参与「勿 pad」，避免细节/近义短签已覆盖后菜单再挂一支
    label_pool = list(details_pool)
    for m in out:
        lab = str(m.get("label") or "").strip()
        if lab:
            label_pool.append(lab)

    menu_pad = 0
    for raw in menu_items:
        key = str(raw.get("key") or "").strip()
        if not key or key in covered:
            continue
        menu_lab = _menu_label(raw)
        if _detail_texts_cover_menu(label_pool, menu_lab=menu_lab, menu_key=key):
            covered.add(key)
            continue
        covered.add(key)
        menu_pad += 1
        pad_lab = _format_menu_module_label(menu_lab)
        padded_labs.append(pad_lab)
        out.append({"label": pad_lab, "details": []})
    polished = _polish_identity_modules(
        out, role_lab=role_lab, menu_items=menu_items, side=side, schema=schema
    )
    return polished, {
        "eligible": eligible,
        "kept": kept,
        "menu_pad": menu_pad,
        "dropped": dropped_labs,
        "padded": padded_labs,
    }


def _empty_align_stats() -> dict[str, Any]:
    return {
        "eligible": 0,
        "kept": 0,
        "menu_pad": 0,
        "dropped": [],
        "padded": [],
    }


def _gap_rows_from_stats(
    stats: dict[str, Any],
    *,
    branch: str,
    side: str,
) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    br = (branch or "").strip()
    dropped = [
        {"kind": "dropped", "branch": br, "side": side, "label": str(lab).strip()}
        for lab in (stats.get("dropped") or [])
        if str(lab).strip()
    ]
    padded = [
        {"kind": "padded", "branch": br, "side": side, "label": str(lab).strip()}
        for lab in (stats.get("padded") or [])
        if str(lab).strip()
    ]
    return dropped, padded


def _attach_delivery_gap(
    model: dict[str, Any],
    *,
    dropped: list[dict[str, str]],
    padded: list[dict[str, str]],
) -> dict[str, Any]:
    """开题 ∩ 交付差账：弱提醒挂 model，不红 label_gate、不挡导出。"""
    dropped_rows = list(dropped or [])
    padded_rows = list(padded or [])
    has_drop = bool(dropped_rows)
    model["delivery_gap"] = {
        "severity": "warn" if has_drop else "ok",
        "blocks_export": False,
        "dropped": dropped_rows,
        "padded": padded_rows,
        "dropped_count": len(dropped_rows),
        "padded_count": len(padded_rows),
        "note": (
            "开题点名但未挂上交付菜单的模块不进图；当作施工清单补匹配/能力后重 bake。"
            "弱提醒，不挡导出。"
            if has_drop
            else "开题枚举与交付菜单对齐，无未进图项。"
        ),
    }
    if has_drop:
        prev = str(model.get("leaf_source_note") or "").strip()
        note = _DELIVERY_GAP_NOTE
        if _DELIVERY_GAP_NOTE not in prev:
            model["leaf_source_note"] = f"{prev}；{note}" if prev else note
    return model


def _proposal_looks_like_identity_enum(text: str) -> bool:
    """正文是否像「身份→模块枚举」段（用同一套段头正则）。"""
    if not (text or "").strip():
        return False
    flat = re.sub(r"\s+", "", text)
    return _IDENTITY_SECTION_RE.search(flat) is not None


def _attach_material_parse_warnings(
    model: dict[str, Any],
    warnings: list[dict[str, str]],
) -> dict[str, Any]:
    """解析偏弱 → warning（不红 label_gate）；写入 parse_warnings + 提示注。"""
    if not warnings:
        return model
    model["parse_warnings"] = list(warnings)
    prev = str(model.get("leaf_source_note") or "").strip()
    note = _MATERIAL_WEAK_NOTE
    model["leaf_source_note"] = f"{prev}；{note}" if prev else note
    return model


def _model_from_parsed_identities(
    sections: list[dict[str, Any]],
    *,
    title: str,
    expand_details: bool,
    leaf_source: str,
) -> dict[str, Any]:
    roots: list[dict] = []
    for i, sec in enumerate(sections):
        lab = str(sec.get("label") or "").strip()
        if not lab:
            continue
        bid = f"identity:{i}"
        kids = _module_leaf_nodes(
            list(sec.get("modules") or []),
            branch_id=bid,
            source=leaf_source,
            expand_details=expand_details,
        )
        if not kids:
            continue
        roots.append(_node(bid, lab, source="identity", children=kids))
    if leaf_source == "schema":
        note = _SCHEMA_LEAF_NOTE
    elif leaf_source == "materials":
        note = _ALIGNED_LEAF_NOTE
    else:
        note = ""
    try:
        from app.services.diagram_titles import resolve_figure_title

        fig_title = resolve_figure_title("modules", name=title or "系统")
    except Exception:  # noqa: BLE001
        fig_title = f"{title}功能模块图" if title else "功能模块图"
    return {
        "title": title,
        "figure_title": fig_title,
        "layout": "identity",
        "leaf_source": leaf_source,
        "leaf_source_note": note,
        "expand_details": bool(expand_details),
        "root": _node("root", title, source="system", children=roots),
    }


def _menu_as_identity_modules(
    menus: list[Any],
    *,
    side: str,
    role_lab: str = "",
    schema: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """menus → 一级模块；登录注册合成一项以贴近论文口径；出列表前短签化。"""
    nodes = _menu_nodes(menus, side=side)
    menu_items = _side_menu_items(menus)
    mods: list[dict[str, Any]] = []
    if side == "user" and nodes:
        mods.append({"label": "登录注册模块", "details": []})
    elif side == "admin" and nodes:
        mods.append({"label": "登录模块", "details": []})
    for n in nodes:
        lab = str(n.get("label") or "").strip()
        if not lab:
            continue
        mods.append({"label": _format_menu_module_label(lab), "details": []})
    return _polish_identity_modules(
        mods, role_lab=role_lab, menu_items=menu_items, side=side, schema=schema
    )


def _staff_identity_section(
    schema: dict[str, Any],
    post: dict[str, Any],
    *,
    material_sec: dict[str, Any] | None = None,
    proposal_text: str = "",
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """已交付岗位 → 身份枝；有材料段则用开题命名并对齐 menus，否则回落岗位 menus。

    返回 ``(section|None, align_stats)``；无材料对齐时 stats 为空。
    """
    empty = _empty_align_stats()
    post_lab = str(post.get("label") or post.get("id") or "").strip()
    if not post_lab:
        return None, empty
    staff_menus = _menus_for_thesis_modules(
        _staff_menu_items(schema, post), proposal_text=proposal_text
    )
    if not staff_menus:
        return None, empty
    branch_lab = (
        str(material_sec.get("label") or post_lab).strip() or post_lab
        if material_sec
        else post_lab
    )
    if material_sec:
        mods, stats = _align_material_modules_to_menus_with_stats(
            list(material_sec.get("modules") or []),
            side="admin",
            menus=staff_menus,
            role_lab=branch_lab,
            schema=schema,
        )
        return {"label": branch_lab, "modules": mods}, stats
    return (
        {
            "label": post_lab,
            "modules": _menu_as_identity_modules(
                staff_menus, side="admin", role_lab=post_lab, schema=schema
            ),
        },
        empty,
    )


def _model_by_identity_from_schema(
    schema: dict[str, Any],
    *,
    title: str,
    expand_details: bool = True,
    proposal_text: str = "",
) -> dict[str, Any]:
    roles = schema.get("roles") if isinstance(schema.get("roles"), dict) else {}
    menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
    caps = {str(c) for c in (schema.get("capabilities") or [])}
    user_menus = _menus_for_thesis_modules(
        menus.get("user") or [], proposal_text=proposal_text
    )
    admin_menus = _menus_for_thesis_modules(
        menus.get("admin") or [], proposal_text=proposal_text
    )
    has_user = bool(user_menus) or "org_users" in caps

    # 顺序对齐用例图/架构图：用户 → 岗位（商家等）→ 管理员
    sections: list[dict[str, Any]] = []
    if has_user:
        user_lab = _identity_label_from_slot(roles, "user")
        sections.append(
            {
                "label": user_lab,
                "modules": _menu_as_identity_modules(
                    user_menus, side="user", role_lab=user_lab, schema=schema
                ),
            }
        )
    for post in _delivered_staff_posts(schema):
        sec, _stats = _staff_identity_section(
            schema, post, proposal_text=proposal_text
        )
        if sec:
            sections.append(sec)
    if admin_menus:
        admin_lab = _identity_label_from_slot(roles, "admin")
        sections.append(
            {
                "label": admin_lab,
                "modules": _menu_as_identity_modules(
                    admin_menus, side="admin", role_lab=admin_lab, schema=schema
                ),
            }
        )

    model = _model_from_parsed_identities(
        sections,
        title=title,
        expand_details=expand_details,
        leaf_source="schema",
    )
    model["capabilities"] = list(schema.get("capabilities") or [])
    return model


def _model_by_identity(
    schema: dict[str, Any],
    *,
    title: str,
    proposal_text: str = "",
    expand_details: bool = True,
) -> dict[str, Any]:
    """按身份：交付 menus 为真源；开题枚举只辅助命名，未交付模块丢弃。"""
    base = _model_by_identity_from_schema(
        schema,
        title=title,
        expand_details=expand_details,
        proposal_text=proposal_text,
    )
    sections = parse_identity_modules(proposal_text, schema=schema)
    parse_warnings: list[dict[str, str]] = []
    looks_enum = _proposal_looks_like_identity_enum(proposal_text)
    if not sections:
        if looks_enum:
            parse_warnings.append(
                {
                    "kind": "parse_empty",
                    "detail": "开题含身份模块枚举段头，但未抽出可用一级模块，已用菜单兜底",
                }
            )
            return _attach_material_parse_warnings(base, parse_warnings)
        return base

    roles = schema.get("roles") if isinstance(schema.get("roles"), dict) else {}
    menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
    caps = {str(c) for c in (schema.get("capabilities") or [])}
    user_menus = _menus_for_thesis_modules(
        menus.get("user") or [], proposal_text=proposal_text
    )
    admin_menus = _menus_for_thesis_modules(
        menus.get("admin") or [], proposal_text=proposal_text
    )
    has_user = bool(user_menus) or "org_users" in caps

    used: set[int] = set()
    aligned: list[dict[str, Any]] = []
    weak_cover = False
    gap_dropped: list[dict[str, str]] = []
    gap_padded: list[dict[str, str]] = []

    if has_user:
        role_lab = _identity_label_from_slot(roles, "user")
        sec = _pick_material_section(
            sections, slot="user", role_lab=role_lab, used=used
        )
        if sec:
            branch_lab = str(sec.get("label") or role_lab).strip() or role_lab
            mods, stats = _align_material_modules_to_menus_with_stats(
                list(sec.get("modules") or []),
                side="user",
                menus=user_menus,
                role_lab=branch_lab,
                schema=schema,
            )
            if stats["eligible"] >= 4 and stats["kept"] * 2 < stats["eligible"]:
                weak_cover = True
            drows, prows = _gap_rows_from_stats(
                stats, branch=branch_lab, side="user"
            )
            gap_dropped.extend(drows)
            gap_padded.extend(prows)
            aligned.append({"label": branch_lab, "modules": mods})
        else:
            weak_cover = True
            aligned.append(
                {
                    "label": role_lab,
                    "modules": _menu_as_identity_modules(
                        user_menus, side="user", role_lab=role_lab, schema=schema
                    ),
                }
            )

    # 已交付岗位必出枝（与用例图同口径）；材料有对应段则用开题命名，无则回落 menus。
    # 未交付岗位仍不进图（禁止图上有、包里无）。
    for post in _delivered_staff_posts(schema):
        post_lab = str(post.get("label") or post.get("id") or "").strip()
        if not post_lab:
            continue
        mat = _pick_material_section(
            sections, slot="staff", role_lab=post_lab, used=used
        )
        sec, stats = _staff_identity_section(
            schema, post, material_sec=mat, proposal_text=proposal_text
        )
        if sec:
            branch_lab = str(sec.get("label") or post_lab).strip() or post_lab
            drows, prows = _gap_rows_from_stats(
                stats, branch=branch_lab, side="staff"
            )
            gap_dropped.extend(drows)
            gap_padded.extend(prows)
            aligned.append(sec)

    if admin_menus:
        role_lab = _identity_label_from_slot(roles, "admin")
        sec = _pick_material_section(
            sections, slot="admin", role_lab=role_lab, used=used
        )
        if sec:
            branch_lab = str(sec.get("label") or role_lab).strip() or role_lab
            mods, stats = _align_material_modules_to_menus_with_stats(
                list(sec.get("modules") or []),
                side="admin",
                menus=admin_menus,
                role_lab=branch_lab,
                schema=schema,
            )
            if stats["eligible"] >= 4 and stats["kept"] * 2 < stats["eligible"]:
                weak_cover = True
            drows, prows = _gap_rows_from_stats(
                stats, branch=branch_lab, side="admin"
            )
            gap_dropped.extend(drows)
            gap_padded.extend(prows)
            aligned.append({"label": branch_lab, "modules": mods})
        else:
            weak_cover = True
            aligned.append(
                {
                    "label": role_lab,
                    "modules": _menu_as_identity_modules(
                        admin_menus, side="admin", role_lab=role_lab, schema=schema
                    ),
                }
            )

    if not aligned:
        if looks_enum:
            parse_warnings.append(
                {
                    "kind": "align_empty",
                    "detail": "开题枚举未能对齐到交付身份枝，已用菜单兜底",
                }
            )
            return _attach_material_parse_warnings(base, parse_warnings)
        return base

    if weak_cover:
        parse_warnings.append(
            {
                "kind": "weak_cover",
                "detail": "开题枚举对齐交付菜单偏少，缺项已用菜单名补齐",
            }
        )

    model = _model_from_parsed_identities(
        aligned,
        title=title,
        expand_details=expand_details,
        leaf_source="materials",
    )
    model["capabilities"] = list(schema.get("capabilities") or [])
    model = _attach_material_parse_warnings(model, parse_warnings)
    return _attach_delivery_gap(model, dropped=gap_dropped, padded=gap_padded)


def _model_by_biz(schema: dict[str, Any], *, title: str) -> dict[str, Any]:
    menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
    caps = {str(c) for c in (schema.get("capabilities") or [])}
    indexed = _index_menu_items(menus)
    has_user_surface = bool(menus.get("user")) or "org_users" in caps

    buckets: dict[str, list[dict]] = {}
    biz_order: list[str] = []

    def _ensure(biz_id: str) -> list[dict]:
        if biz_id not in buckets:
            buckets[biz_id] = []
            biz_order.append(biz_id)
        return buckets[biz_id]

    if has_user_surface:
        _ensure("user").extend(_auth_nodes())

    for key in _menu_keys_in_order(menus):
        for item in indexed.get(key) or []:
            lab = str(item.get("label") or "")
            short_item = dict(item)
            short_item["label"] = _clean_module_leaf_label(lab)
            _ensure(_biz_id_for_item(key, lab)).append(short_item)

    _merge_slot_order_buckets(buckets, biz_order)

    roots: list[dict] = []
    for biz_id in _reorder_biz_ids(biz_order):
        kids = buckets.get(biz_id) or []
        if not kids:
            continue
        group_lab = _clean_module_leaf_label(_infer_biz_label(biz_id, kids, schema))
        if len(kids) == 1 and str(kids[0].get("label") or "") == group_lab:
            leaf = dict(kids[0])
            leaf["id"] = f"biz:{biz_id}"
            leaf["source"] = "biz"
            roots.append(leaf)
        else:
            roots.append(_node(f"biz:{biz_id}", group_lab, source="biz", children=kids))

    try:
        from app.services.diagram_titles import figure_title_from_schema

        fig_title = figure_title_from_schema(
            schema, "modules", name=title or "系统"
        )
    except Exception:  # noqa: BLE001
        fig_title = f"{title}功能模块图" if title else "功能模块图"
    return {
        "title": title,
        "figure_title": fig_title,
        "layout": "biz",
        "leaf_source": "schema",
        "leaf_source_note": "",
        "expand_details": False,
        "root": _node("root", title, source="system", children=roots),
        "capabilities": list(schema.get("capabilities") or []),
    }


# 图面叶子硬闸：超过则记 findings（全选题同一标准，禁止靠人盯 SVG）
_LEAF_GATE_MAX_LEN = 8


def _branch_is_identity_role(lab: str) -> bool:
    """身份枝才查「复读角色前缀」；业务枝「商品→商品浏览」是正常菜单名。"""
    s = (lab or "").strip()
    if not s:
        return False
    return any(
        t in s
        for t in (
            "用户",
            "买家",
            "顾客",
            "会员",
            "患者",
            "学生",
            "管理员",
            "平台",
            "商家",
            "商户",
            "店家",
            "馆员",
            "骑手",
            "店员",
        )
    )


def audit_module_model(
    model: dict[str, Any] | None,
    *,
    override_ids: set[str] | frozenset[str] | None = None,
) -> list[dict[str, str]]:
    """机器闸：身份/业务枝下的一级叶子不得散文、不得带「模块」、不得复读角色前缀。

    ``override_ids``：生效字来自手调/补丁的 node id；findings 增 ``source`` /
    ``override_key``（pack-overrides §6.6），不另起闸。
    """
    if not isinstance(model, dict):
        return []
    root = model.get("root") if isinstance(model.get("root"), dict) else {}
    findings: list[dict[str, str]] = []
    ov = override_ids if override_ids is not None else None

    def add(kind: str, branch: str, label: str, detail: str, nid: str = "") -> None:
        row: dict[str, str] = {
            "kind": kind,
            "branch": branch,
            "label": label,
            "detail": detail,
        }
        if ov is not None:
            if nid and nid in ov:
                row["source"] = "override"
                row["override_key"] = f"module_labels.{nid}"
            else:
                row["source"] = "machine"
        findings.append(row)

    def audit_leaf(lab: str, role_lab: str, nid: str = "") -> None:
        if not lab:
            add("empty", role_lab, lab, "空叶子", nid)
            return
        if _is_leaked_section_module_label(lab) or _is_prose_module_label(lab):
            add("prose", role_lab, lab, "散文/泄漏段头进图", nid)
        if "模块" in lab or lab.endswith("子模块") or lab.endswith("功能"):
            add("suffix", role_lab, lab, "叶子仍带「模块/功能」尾", nid)
        if lab.endswith("等"):
            add("etc", role_lab, lab, "叶子以「等」收尾", nid)
        if "以及" in lab or "划分为" in lab or "功能模块划分" in lab:
            add("glue", role_lab, lab, "并列/段头未切开", nid)
        if role_lab and _branch_is_identity_role(role_lab):
            for pref in _role_prefix_candidates(role_lab):
                if pref and lab.startswith(pref) and lab != pref:
                    add("role_prefix", role_lab, lab, f"复读角色前缀「{pref}」", nid)
                    break
        if len(lab) > _LEAF_GATE_MAX_LEN:
            add("too_long", role_lab, lab, f"超过 {_LEAF_GATE_MAX_LEN} 字", nid)

    for branch in root.get("children") or []:
        if not isinstance(branch, dict):
            continue
        role_lab = str(branch.get("label") or "").strip()
        branch_id = str(branch.get("id") or "").strip()
        kids = [c for c in (branch.get("children") or []) if isinstance(c, dict)]
        if not kids:
            # 按业务单叶提升到根下：自身即叶子
            audit_leaf(role_lab, "", branch_id)
            continue
        for leaf in kids:
            if str(leaf.get("source") or "").endswith(":detail"):
                continue
            audit_leaf(
                str(leaf.get("label") or "").strip(),
                role_lab,
                str(leaf.get("id") or "").strip(),
            )
    return findings


def attach_module_label_gate(
    model: dict[str, Any],
    *,
    override_ids: set[str] | frozenset[str] | None = None,
) -> dict[str, Any]:
    """给模型挂 label_gate；红则写入 leaf_source_note，导出卡可直接红。"""
    findings = audit_module_model(model, override_ids=override_ids)
    ok = not findings
    note = "" if ok else f"模块图叶子文案检查红 {len(findings)} 处（散文/超长/带模块尾/角色前缀等）"
    model["label_gate"] = {
        "ok": ok,
        "findings": findings[:30],
        "note": note,
    }
    if note:
        prev = str(model.get("leaf_source_note") or "").strip()
        model["leaf_source_note"] = f"{prev}；{note}" if prev else note
    return model


def module_model(
    schema: dict[str, Any] | None,
    *,
    proposal_text: str = "",
    title_fallback: str = "管理系统",
    layout: str = DEFAULT_MODULE_LAYOUT,
    expand_details: bool = True,
) -> dict[str, Any]:
    schema = schema if isinstance(schema, dict) else {}
    labels = schema.get("labels") if isinstance(schema.get("labels"), dict) else {}
    title = (
        str(labels.get("appName") or "").strip()
        or str(schema.get("title") or "").strip()
        or title_fallback
    )
    layout_n = normalize_module_layout(layout)
    if layout_n == "identity":
        model = _model_by_identity(
            schema,
            title=title,
            proposal_text=proposal_text,
            expand_details=expand_details,
        )
    else:
        model = _model_by_biz(schema, title=title)
    model = apply_proposal_hints(model, proposal_text)
    return attach_module_label_gate(model)


def apply_module_hide(
    model: dict[str, Any], hide_ids: set[str] | frozenset[str] | list[str] | None
) -> dict[str, Any]:
    """从图面树去掉指定 id（含子树）；不改 menus / 包内路由。根节点不可藏。"""
    hide = {str(x).strip() for x in (hide_ids or []) if str(x).strip()}
    hide.discard("root")
    if not hide or not isinstance(model, dict):
        return model

    def prune(n: dict[str, Any] | None) -> dict[str, Any] | None:
        if not isinstance(n, dict):
            return None
        nid = str(n.get("id") or "").strip()
        if nid and nid in hide:
            return None
        kids_in = n.get("children") or []
        kids_out: list[dict[str, Any]] = []
        for c in kids_in:
            kept = prune(c if isinstance(c, dict) else None)
            if kept is not None:
                kids_out.append(kept)
        out = dict(n)
        if kids_out:
            out["children"] = kids_out
        elif "children" in out:
            out.pop("children", None)
        return out

    root = model.get("root")
    if isinstance(root, dict):
        pruned = prune(root)
        if pruned is not None:
            model = dict(model)
            model["root"] = pruned
            model["module_hide"] = sorted(hide)
    return model


def build_module_model(
    workspace: Path,
    *,
    with_label_patch: bool = True,
    apply_hide: bool = True,
    proposal_text: str = "",
    layout: str = DEFAULT_MODULE_LAYOUT,
    expand_details: bool = True,
) -> dict[str, Any] | None:
    schema = _read_json(workspace / "domain.schema.json")
    if not schema:
        return None
    spec = _read_json(workspace / "spec.json")
    title_fb = str(spec.get("title") or "管理系统")
    model = module_model(
        schema,
        proposal_text=proposal_text,
        title_fallback=title_fb,
        layout=layout,
        expand_details=expand_details,
    )
    if with_label_patch:
        raw_patch = load_module_label_patch(workspace)
        clean_patch = sanitize_module_label_patch(raw_patch)
        override_ids = set((clean_patch.get("nodes") or {}).keys())
        model = apply_module_label_patch(model, clean_patch)
        # 人工补丁也可能写回「模块」/散文 → 再跑闸；findings 标 source
        # 闸在剪枝前跑：隐藏不得用来消文案红
        model = attach_module_label_gate(model, override_ids=override_ids)
    if apply_hide:
        try:
            from app.bake.overrides import load_overrides_mirror

            mirror = load_overrides_mirror(workspace)
            hide = (mirror or {}).get("module_hide") if isinstance(mirror, dict) else None
            if hide:
                model = apply_module_hide(model, hide)
        except Exception:  # noqa: BLE001
            pass
    return model


def load_module_model(
    workspace: Path,
    *,
    proposal_text: str = "",
    layout: str = DEFAULT_MODULE_LAYOUT,
    expand_details: bool = True,
) -> dict[str, Any] | None:
    return build_module_model(
        workspace,
        with_label_patch=True,
        apply_hide=True,
        proposal_text=proposal_text,
        layout=layout,
        expand_details=expand_details,
    )


def iter_nodes(model: dict[str, Any] | None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def walk(n: dict | None) -> None:
        if not isinstance(n, dict):
            return
        out.append(n)
        for c in n.get("children") or []:
            if isinstance(c, dict):
                walk(c)

    if isinstance(model, dict):
        walk(model.get("root") if isinstance(model.get("root"), dict) else None)
    return out


def collect_module_label_gaps(model: dict[str, Any] | None) -> list[dict[str, str]]:
    gaps: list[dict[str, str]] = []
    for n in iter_nodes(model):
        lab = str(n.get("label") or "")
        if looks_latin(lab):
            gaps.append(
                {
                    "id": str(n.get("id") or ""),
                    "label": lab,
                    "source": str(n.get("source") or ""),
                }
            )
    return gaps


def sanitize_module_label_patch(
    data: dict | None,
    gaps: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    data = data or {}
    allowed = {g["id"] for g in (gaps or [])} if gaps is not None else None
    raw_nodes = data.get("nodes")
    if isinstance(raw_nodes, dict):
        items = raw_nodes
    else:
        items = {k: v for k, v in data.items() if k not in ("mode", "nodes")}
    nodes_out: dict[str, str] = {}
    for k, v in items.items():
        key = str(k).strip()
        if not key or (allowed is not None and key not in allowed):
            continue
        lab = str(v or "").strip().replace("\n", "")
        lab = re.sub(r"\s+", "", lab)
        if not lab or looks_latin(lab):
            continue
        nodes_out[key] = lab[:16]
    return {"nodes": nodes_out}


def apply_module_label_patch(model: dict[str, Any], patch: dict | None) -> dict[str, Any]:
    clean = sanitize_module_label_patch(patch)
    nmap = clean.get("nodes") or {}
    if not nmap:
        return model

    def walk(n: dict) -> None:
        nid = str(n.get("id") or "")
        if nid in nmap:
            n["label"] = nmap[nid]
        for c in n.get("children") or []:
            if isinstance(c, dict):
                walk(c)

    root = model.get("root")
    if isinstance(root, dict):
        walk(root)
        model["title"] = str(root.get("label") or model.get("title") or "")
    return model


# —— SVG 树形功能模块图 ——

_BOX_H = 34.0
_VBOX_W = 30.0
_GAP_X = 14.0
_GAP_Y = 52.0
_PAD = 28.0
# 身份枝下叶子超过该数则多行排布（语义不变，只控横向宽度）
_MAX_KIDS_PER_ROW = 8
# 按业务：根下业务组禁止折行——折行后第二排组框会落在第一排叶子正下方，连线像串枝
_BIZ_ROOT_MAX_KIDS_PER_ROW = 32


def _box_w(label: str, *, orient: str = "h") -> float:
    if orient == "v":
        return _VBOX_W
    return max(72.0, _text_w(label, 12) + 28)


def _box_h(label: str, *, orient: str = "h") -> float:
    if orient == "v":
        n = max(1, len(label or ""))
        return max(56.0, n * 14.0 + 20.0)
    return _BOX_H


def _node_orient(node: dict) -> str:
    return "v" if str(node.get("orient") or "") == "v" else "h"


def _child_rows(kids: list[dict], *, per: int | None = None) -> list[list[dict]]:
    if not kids:
        return []
    limit = int(per) if per is not None else _MAX_KIDS_PER_ROW
    if limit < 1:
        limit = _MAX_KIDS_PER_ROW
    if len(kids) <= limit:
        return [kids]
    # 多行均分，末行不落单（9 个 → 5+4，而不是 8+1 掉下一行）
    rows = int(math.ceil(len(kids) / limit))
    base, extra = divmod(len(kids), rows)
    out: list[list[dict]] = []
    idx = 0
    for r in range(rows):
        k = base + (1 if r < extra else 0)
        out.append(kids[idx : idx + k])
        idx += k
    return out


def _row_per_for_node(node: dict, *, layout: str) -> int:
    nid = str(node.get("id") or "")
    if layout == "biz" and nid == "root":
        return _BIZ_ROOT_MAX_KIDS_PER_ROW
    return _MAX_KIDS_PER_ROW


def _subtree_width(node: dict, *, layout: str = "") -> float:
    kids = [c for c in (node.get("children") or []) if isinstance(c, dict)]
    self_w = _box_w(str(node.get("label") or ""), orient=_node_orient(node))
    if not kids:
        return self_w
    row_ws: list[float] = []
    for row in _child_rows(kids, per=_row_per_for_node(node, layout=layout)):
        row_ws.append(
            sum(_subtree_width(c, layout=layout) for c in row)
            + _GAP_X * max(0, len(row) - 1)
        )
    return max(self_w, max(row_ws) if row_ws else self_w)


def _subtree_height(node: dict, *, layout: str = "") -> float:
    """含多行子节点的子树高度（用于折行后的下一行起点）。"""
    label = str(node.get("label") or "")
    orient = _node_orient(node)
    h = _box_h(label, orient=orient)
    kids = [c for c in (node.get("children") or []) if isinstance(c, dict)]
    if not kids:
        return h
    total = h
    rows = _child_rows(kids, per=_row_per_for_node(node, layout=layout))
    for i, row in enumerate(rows):
        total += _GAP_Y + max(_subtree_height(c, layout=layout) for c in row)
    return total


def _layout(
    node: dict,
    cx: float,
    top: float,
    positions: dict[str, dict],
    *,
    layout: str = "",
) -> None:
    label = str(node.get("label") or "")
    nid = str(node.get("id") or "")
    orient = _node_orient(node)
    w = _box_w(label, orient=orient)
    h = _box_h(label, orient=orient)
    positions[nid] = {
        "id": nid,
        "label": label,
        "orient": orient,
        "x": cx - w / 2,
        "y": top,
        "w": w,
        "h": h,
        "cx": cx,
        "cy": top + h / 2,
        "source": str(node.get("source") or ""),
    }
    kids = [c for c in (node.get("children") or []) if isinstance(c, dict)]
    if not kids:
        return
    child_top = top + h + _GAP_Y
    for row in _child_rows(kids, per=_row_per_for_node(node, layout=layout)):
        widths = [_subtree_width(c, layout=layout) for c in row]
        total = sum(widths) + _GAP_X * max(0, len(row) - 1)
        x = cx - total / 2
        row_h = 0.0
        for c, cw in zip(row, widths):
            child_cx = x + cw / 2
            _layout(c, child_cx, child_top, positions, layout=layout)
            row_h = max(row_h, _subtree_height(c, layout=layout))
            x += cw + _GAP_X
        child_top += row_h + _GAP_Y


def _edges(node: dict) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    nid = str(node.get("id") or "")
    for c in node.get("children") or []:
        if not isinstance(c, dict):
            continue
        cid = str(c.get("id") or "")
        if nid and cid:
            out.append((nid, cid))
        out.extend(_edges(c))
    return out


def _vtext(label: str, cx: float, y0: float, h: float) -> str:
    """竖排：逐字自上而下。"""
    chars = list(label or "")
    if not chars:
        return ""
    step = (h - 16.0) / max(1, len(chars))
    start = y0 + 10.0 + step * 0.55
    parts = []
    for i, ch in enumerate(chars):
        parts.append(
            f'<text x="{_f(cx)}" y="{_f(start + i * step)}" text-anchor="middle" '
            f'font-size="12" font-family="{FONT_CN}" '
            f'fill="#000">{_esc(ch)}</text>'
        )
    return "".join(parts)


def _presentation_tree(
    node: dict, depth: int = 0, *, layout: str = ""
) -> dict[str, Any]:
    """出图姿态。

    - 按身份：根横、身份枝/叶子竖（样例模块图）
    - 按业务：业务组横条、叶子竖；根下业务组单行排布（见 ``_BIZ_ROOT_MAX_KIDS_PER_ROW``）
    """
    out = dict(node)
    if layout == "biz":
        if depth >= 2:
            out["orient"] = "v"
        elif depth == 1:
            out["orient"] = "h"
    elif layout == "identity_page":
        # 论文功能结构图：身份横、模块横、操作竖
        out["orient"] = "v" if depth >= 2 else "h"
    elif depth >= 1:
        out["orient"] = "v"
    kids = [c for c in (node.get("children") or []) if isinstance(c, dict)]
    out["children"] = [
        _presentation_tree(c, depth + 1, layout=layout) for c in kids
    ]
    return out


def _render_tree_svg(root: dict[str, Any], layout_tag: str) -> str:
    """把一棵模块树画成一张图。identity_page 时 root 就是该身份。"""
    root = _presentation_tree(root, layout=layout_tag)
    positions: dict[str, dict] = {}
    tree_w = _subtree_width(root, layout=layout_tag)
    _layout(root, tree_w / 2 + _PAD, _PAD, positions, layout=layout_tag)

    max_r = 0.0
    max_b = 0.0
    for p in positions.values():
        max_r = max(max_r, p["x"] + p["w"])
        max_b = max(max_b, p["y"] + p["h"])
    W = int(max_r + _PAD)
    H = int(max_b + _PAD)

    edge_parts: list[str] = []
    for a, b in _edges(root):
        pa, pb = positions.get(a), positions.get(b)
        if not pa or not pb:
            continue
        x1, y1 = pa["cx"], pa["y"] + pa["h"]
        x2, y2 = pb["cx"], pb["y"]
        # 分线紧贴父框下方 16px：横段落在「父框底 → 子框顶」的空档里，
        # 不会穿过任何同级子框（原先取中点，长文案竖框会把中点吃进框内）
        mid_y = y1 + 16
        if mid_y > y2 - 1:
            mid_y = (y1 + y2) / 2
        edge_parts.append(
            f'<path class="mod-edge" d="M {_f(x1)} {_f(y1)} V {_f(mid_y)} H {_f(x2)} V {_f(y2)}" '
            f'fill="none" stroke="#000" stroke-width="1"/>'
        )

    node_parts: list[str] = []
    for p in positions.values():
        is_root = p["id"] == "root" or str(p.get("source") or "") == "identity"
        sw = "1.5" if is_root else "1"
        if p.get("orient") == "v":
            text = _vtext(str(p["label"]), p["cx"], p["y"], p["h"])
        else:
            text = (
                f'<text x="{_f(p["cx"])}" y="{_f(p["cy"] + 4)}" text-anchor="middle" '
                f'font-size="12" font-family="{FONT_CN}" '
                f'fill="#000">{_esc(p["label"])}</text>'
            )
        node_parts.append(
            f'<g class="mod-node er-node" data-id="{_esc(p["id"])}" data-kind="module" '
            f'transform="translate(0,0)">'
            f'<rect x="{_f(p["x"])}" y="{_f(p["y"])}" width="{_f(p["w"])}" height="{_f(p["h"])}" '
            f'rx="0" ry="0" fill="#fff" stroke="#000" stroke-width="{sw}"/>'
            f"{text}</g>"
        )

    inner = (
        '<g class="mod-edges er-edges">'
        + "".join(edge_parts)
        + "</g>"
        + '<g class="mod-nodes er-nodes">'
        + "".join(node_parts)
        + "</g>"
    )
    return _svg_wrap(W, H, inner, layout=layout_tag)


def module_figures(model: dict[str, Any] | None) -> list[dict[str, Any]]:
    """论文功能结构图：按身份一张。其它布局仍一张。"""
    layout_tag = str((model or {}).get("layout") or "")
    root = (model or {}).get("root") if isinstance((model or {}).get("root"), dict) else None
    if not root:
        return [
            {
                "id": "empty",
                "label": "",
                "figure_title": "功能结构图",
                "svg": _svg_wrap(
                    320,
                    120,
                    '<text x="24" y="64" fill="#000">暂无模块数据</text>',
                    layout=layout_tag,
                ),
            }
        ]
    if layout_tag == "identity":
        kids = [c for c in (root.get("children") or []) if isinstance(c, dict)]
        pages: list[dict[str, Any]] = []
        for i, child in enumerate(kids):
            lab = str(child.get("label") or f"身份{i + 1}").strip() or f"身份{i + 1}"
            pages.append(
                {
                    "id": str(child.get("id") or f"identity:{i}"),
                    "label": lab,
                    "figure_title": f"{lab}功能结构图",
                    "svg": _render_tree_svg(child, "identity_page"),
                }
            )
        if pages:
            return pages
    title = str((model or {}).get("figure_title") or (model or {}).get("title") or "功能结构图")
    return [
        {
            "id": "root",
            "label": str(root.get("label") or ""),
            "figure_title": title,
            "svg": _render_tree_svg(root, layout_tag),
        }
    ]


def render_module_overview_svg(model: dict[str, Any] | None) -> str:
    """对照：全部身份仍画在同一棵树上，不作为论文插图。"""
    layout_tag = str((model or {}).get("layout") or "")
    root = (model or {}).get("root") if isinstance((model or {}).get("root"), dict) else None
    if not root:
        return module_figures(model)[0]["svg"]
    return _render_tree_svg(root, layout_tag if layout_tag != "identity_page" else "identity")


def render_module_svg(model: dict[str, Any] | None) -> str:
    figs = module_figures(model)
    return str(figs[0]["svg"]) if figs else ""


def _svg_wrap(w: int, h: int, inner: str, *, layout: str = "") -> str:
    layout_attr = f' data-gf-layout="{_esc(layout)}"' if layout else ""
    return (
        f'<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" class="module-diagram"{layout_attr}>'
        f'<rect class="er-paper" width="100%" height="100%" fill="#fff"/>'
        f"{inner}</svg>\n"
    )
