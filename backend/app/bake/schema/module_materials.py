"""功能图·解析：开题和任务书里的功能清单。

出框在 module_figure，画图在 module_svg。默认「按身份」：任务书 / 开题的功能清单决定框和顺序
（见 docs/material-function-diagram.md）。两种句式都进 ``parse_identity_modules``。
抽不到清单时不拿域菜单顶上。用例图仍调用同一解析；按菜单补框只留给用例图溯源。
「按业务」：menus 按业务家族归类（对照用，不是论文功能结构图）。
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
_ALIGNED_LEAF_NOTE = "功能图按材料功能清单；不补材料没写的菜单，不另画材料没写的岗位"
_MATERIAL_WEAK_NOTE = "材料没有可用的功能清单，不画功能结构图"
_CANNOT_BUILD_NOTE = "材料写了，工厂做不了"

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
    r"功能(?:主要)?(?:包括|包含|涵盖|涉及|如下|划分为|分为|为)|"
    r"模块划分为|"
    r"模块分为|"
    r"主要功能(?:模块)?(?:包括|包含|如下|分为|为)|"
    r"主要(?:包括|包含|含有)"
    r")"
    r"[：:]?\s*",
)

# 「患者：登录注册、查看公告、…」没有「功能模块划分为」。身份紧贴冒号，后面能切出短模块才算。
_COLON_IDENTITY_RE = re.compile(
    r"(?P<label>[\u4e00-\u9fff]{2,12})(?:端)?[：:]"
)
_COLON_LABEL_STOP = frozenset(
    {
        "系统",
        "本系统",
        "总体",
        "整体",
        "例如",
        "如下",
        "包括",
        "包含",
        "其中",
        "注意",
        "说明",
        "备注",
        "首先",
        "其次",
        "最后",
        "因此",
        "所以",
        "如果",
        "但是",
        "然后",
        "另外",
        "此外",
        "摘要",
        "关键词",
        "目录",
        "参考文献",
        "进度",
        "计划",
        "方法",
        "研究",
        "本文",
        "我们",
    }
)
_MATERIAL_DOC_RE = re.compile(r"【材料：(?P<name>[^】]+)】")
_CANNOT_BUILD_TOKENS = (
    "区块链",
    "卷积神经网络",
    "协同过滤",
    "向量数据库",
    "Redis",
    "redis",
    "大数据平台",
    "大数据分析",
)
# 只用于判断是不是同一个功能，不用于改框上的字
_STEM_TRAIL = ("交流区", "交流", "反馈", "记录", "管理", "信息", "功能")
_STEM_LEAD = ("查看", "浏览", "进行", "实现", "在线")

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
        if blob:
            from app.bake.schema.module_figure_match import _menu_keys_for_module_text

            if _menu_keys_for_module_text(blob, [it]):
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


def _bracket_inner_is_gloss(inner: str) -> bool:
    """括号是在举例（含材质、阻力等参数），不是一串操作。"""
    s = re.sub(r"\s+", "", inner or "")
    if not s:
        return True
    return s.startswith(("含", "如", "例如", "比如", "包括", "即"))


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
            if not _bracket_inner_is_gloss(inner):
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
            "功能涵盖",
            "功能包含",
        )
    )


# 整句叙述才丢。短模块名里的「支持」（客户支持）不是散文。
_PROSE_ALWAYS = (
    "端功能",
    "从而",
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
_PROSE_IF_LONG = ("涉及", "具备", "支持", "涵盖", "进行")


def _is_prose_module_label(name: str) -> bool:
    """叙述句/开题散文冒充一级模块名 → 不进图。短模块名保留。"""
    s = (name or "").strip().rstrip("等")
    if not s:
        return True
    if any(t in (name or "") for t in _PROSE_ALWAYS):
        return True
    # 「本平台支持多商家」是句子；「客户支持」是模块名
    if len(s) > 8 and any(t in (name or "") for t in _PROSE_IF_LONG):
        return True
    if (name or "").count("的") >= 2:
        return True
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


_COLON_HEAD_REJECT = (
    "可行性",
    "意见",
    "审查",
    "任务",
    "题目",
    "教研室",
    "指导",
    "创新",
    "视窗",
    "分析",
    "方法",
    "现状",
    "年月日",
)


def _colon_label_ok(label: str) -> bool:
    lab = (label or "").strip()
    if not lab or lab in _COLON_LABEL_STOP or len(lab) > 12:
        return False
    if "的" in lab:
        return False
    if any(t in lab for t in ("划分", "模块", "包括", "包含", "功能", "研究", "文献")):
        return False
    if any(t in lab for t in _COLON_HEAD_REJECT):
        return False
    return True


def _colon_body_is_module_list(body: str, mods: list[tuple[str, list[str]]]) -> bool:
    """冒号句只有后面真是功能短名才算身份清单。可行性、意见正文不算。"""
    if len(mods) < 2:
        return False
    raw = re.sub(r"\s+", "", _truncate_module_enum_body(body or ""))
    if "模块" in raw:
        return True
    return all(len(name) <= 8 for name, _details in mods)


def _identity_spans(
    flat_one: str, *, allow_colon: bool = True
) -> list[tuple[int, int, str]]:
    """(body_start, next_head_start, label)。两种句式按出现顺序。"""
    spans: list[tuple[int, int, int, str, str]] = []
    for m in _IDENTITY_SECTION_RE.finditer(flat_one):
        head = _strip_identity_head(m.group("label") or "")
        if not head or len(head) > 12:
            continue
        if head in ("系统", "本系统", "总体", "整体"):
            continue
        if any(t in head for t in ("文献", "综述", "进度", "参考文献", "计划安排")):
            continue
        spans.append((m.start(), m.end(), m.end(), head, "section"))
    occupied = [(a, b) for a, b, _, _, _ in spans]
    if not allow_colon:
        colon_iter: list = []
    else:
        colon_iter = list(_COLON_IDENTITY_RE.finditer(flat_one))
    for m in colon_iter:
        head = _strip_identity_head(m.group("label") or "")
        if not _colon_label_ok(head):
            continue
        if any(not (m.end() <= a or m.start() >= b) for a, b in occupied):
            continue
        spans.append((m.start(), m.end(), m.end(), head, "colon"))
        occupied.append((m.start(), m.end()))
    spans.sort(key=lambda x: x[0])
    out: list[tuple[int, int, str]] = []
    for i, (_s, _e, body_at, head, kind) in enumerate(spans):
        nxt = spans[i + 1][0] if i + 1 < len(spans) else len(flat_one)
        if kind == "colon":
            body = flat_one[body_at:nxt]
            if not _colon_body_is_module_list(body, _split_top_modules(body)):
                continue
        out.append((body_at, nxt, head))
    return out


def parse_identity_modules(
    text: str,
    *,
    schema: dict[str, Any] | None = None,
    allow_colon: bool = True,
) -> list[dict[str, Any]]:
    """从材料正文抽「身份 → 一级模块」；身份名不写死业务词表。

    「功能模块划分为」和「患者：…」抽完是同一份结构。抽不到就返回空列表。
    开题摘要用 allow_colon=False，避免「开题年份：」冒号句灌进功能行。
    """
    raw = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    if not raw.strip():
        return []
    flat = re.sub(r"[ \t]+", "", raw)
    flat_one = re.sub(r"\n+", "", flat)
    spans = _identity_spans(flat_one, allow_colon=allow_colon)
    if not spans:
        return []

    sections: list[dict[str, Any]] = []
    seen_lab: set[str] = set()
    for body_at, end, head in spans:
        label = _remap_end_jargon(head, schema)
        if not label or label in seen_lab:
            continue
        body = _truncate_module_enum_body(flat_one[body_at:end])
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


def _module_stem(name: str) -> str:
    """比较用主干。去掉「模块」、结尾套话和开头的查看/浏览。不改展示名。"""
    s = re.sub(r"\s+", "", str(name or "")).rstrip("等")
    s = s.replace("模块", "")
    changed = True
    while changed and s:
        changed = False
        for suf in _STEM_TRAIL:
            if s.endswith(suf) and len(s) > len(suf):
                s = s[: -len(suf)]
                changed = True
                break
    for lead in _STEM_LEAD:
        if s.startswith(lead) and len(s) > len(lead):
            s = s[len(lead) :]
            break
    s = s.strip()
    if s.endswith("注册登录"):
        s = s[: -4] + "登录注册"
    return s


# 前缀只允许多出来的是「注册」或套话。避免「商品」并进「商品分类」。
_PREFIX_REST = frozenset(
    {"注册", "信息", "管理", "功能", "反馈", "交流", "交流区", "记录", "展示", "汇总"}
)


def _same_function_name(a: str, b: str) -> bool:
    sa, sb = _module_stem(a), _module_stem(b)
    if not sa or not sb:
        return False
    if sa == sb:
        return True
    short, long = (sa, sb) if len(sa) <= len(sb) else (sb, sa)
    if len(short) < 2:
        return False
    if long.startswith(short) and long[len(short) :] in _PREFIX_REST:
        return True
    # 开题写「反馈」、任务书写「留言反馈」。比较用去「模块」后的原话，
    # 因为主干会把「留言反馈」收成「留言」。
    bare_a = re.sub(r"\s+", "", str(a or "")).rstrip("等").replace("模块", "")
    bare_b = re.sub(r"\s+", "", str(b or "")).rstrip("等").replace("模块", "")
    if bare_a and bare_b and bare_a != bare_b:
        bshort, blong = (bare_a, bare_b) if len(bare_a) <= len(bare_b) else (bare_b, bare_a)
        if blong.endswith(bshort) and blong[: -len(bshort)] == "留言":
            return True
    return False


def _display_module_name(name: str) -> str:
    """框上的字：材料原话去掉「模块」。查看/管理等留着，只在比较时去掉。"""
    s = re.sub(r"\s+", "", str(name or "")).rstrip("等")
    s = s.replace("模块", "")
    s = s.strip("的之")
    return s or str(name or "").strip()


def _prefer_module_display(primary: str, other: str) -> str:
    """开题说法优先。只有「登录」对上「登录注册」时，框上写登录注册。"""
    a = _display_module_name(primary)
    b = _display_module_name(other)
    raws = (a, b)
    stems = {_module_stem(a), _module_stem(b)}
    if "登录" in stems or "注册" in stems:
        for token in ("登录注册", "注册登录"):
            if token in raws:
                return token
    return a


def _cannot_build_module(name: str) -> bool:
    s = str(name or "")
    return any(tok in s for tok in _CANNOT_BUILD_TOKENS)


def _collapse_wording(mods: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """同一身份里只是措辞不同的，收成一个功能。"""
    kept: list[dict[str, Any]] = []
    for mod in mods:
        if not isinstance(mod, dict):
            continue
        lab = str(mod.get("label") or "").strip()
        if not lab:
            continue
        details = [str(d).strip() for d in (mod.get("details") or []) if str(d).strip()]
        hit: dict[str, Any] | None = None
        for row in kept:
            if _same_function_name(str(row.get("label") or ""), lab):
                hit = row
                break
        if hit is None:
            kept.append({"label": _display_module_name(lab), "details": details})
            continue
        hit["label"] = _prefer_module_display(str(hit.get("label") or ""), lab)
        seen = {str(d) for d in (hit.get("details") or [])}
        for d in details:
            if not any(_same_function_name(d, old) for old in seen):
                hit.setdefault("details", []).append(d)
                seen.add(d)
    return kept


def _split_material_docs(text: str) -> list[tuple[str, str]]:
    raw = text or ""
    matches = list(_MATERIAL_DOC_RE.finditer(raw))
    if not matches:
        return [("", raw)] if raw.strip() else []
    docs: list[tuple[str, str]] = []
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(raw)
        docs.append((m.group("name").strip(), raw[m.end() : end]))
    return docs


def _doc_kind(name: str) -> str:
    if "开题" in (name or ""):
        return "opening"
    if "任务书" in (name or ""):
        return "task"
    return "single"


def _identity_key(label: str) -> str:
    key = _strip_identity_head(label) or (label or "").strip()
    if key in ("超级管理员", "平台管理员"):
        return "管理员"
    return key


def _merge_detail_keep_opening(
    opening: list[str],
    task: list[str],
) -> tuple[list[str], list[str]]:
    """开题括号留下。任务书括号里对不上的接在后面。"""
    kept = [d for d in opening if d]
    extra: list[str] = []
    for d in task:
        if not d:
            continue
        if any(_same_function_name(d, old) for old in kept):
            continue
        extra.append(d)
        kept.append(d)
    return [d for d in opening if d], extra


_COMPOUND_SPLIT = re.compile(r"与|和|及")
_ALIGN_FILE = "function_list_align.json"


# 册子里写死的：这几对不是同一个页面
_NOT_SAME_PAGE = (
    ("投诉", "留言"),
    ("公告", "饮食"),
    ("公告", "健康知识"),
)


def not_same_page(a: str, b: str) -> bool:
    left = _display_module_name(a)
    right = _display_module_name(b)
    for x, y in _NOT_SAME_PAGE:
        if (x in left and y in right) or (y in left and x in right):
            return True
    return False


def compound_task_needs_two_boxes(label: str) -> bool:
    """一句话里用「与 / 和 / 及」连着两件事。只对上一个框时，整句仍单独留下。"""
    parts = [p for p in _COMPOUND_SPLIT.split(_display_module_name(label)) if len(p) >= 2]
    return len(parts) >= 2


def _separate_keys(separate: list[dict[str, str]] | None) -> set[tuple[str, str]]:
    out: set[tuple[str, str]] = set()
    for row in separate or []:
        if not isinstance(row, dict):
            continue
        ident = str(row.get("identity") or "").strip()
        task = _display_module_name(str(row.get("task") or ""))
        if ident and task:
            out.add((ident, task))
    return out


def _linked_opening_names(
    links: dict[str, dict[str, list[str]]] | None,
    branch: str,
    task_label: str,
    separate: set[tuple[str, str]],
    *,
    honor_operator_fold: bool = False,
) -> list[str] | None:
    """已存的对照：这条任务书说法落在该身份哪些开题框上。标明不是同一个则不用。

    模型把「与 / 和 / 及」只对上一个框时整句仍留下。人手点过「收进这个页面」的，按点的那个框收。
    """
    lab = _display_module_name(task_label)
    if (branch, lab) in separate:
        return None
    if not links:
        return None
    names = (links.get(branch) or {}).get(lab)
    if not names:
        return None
    kept = [str(n) for n in names if str(n).strip() and not not_same_page(lab, str(n))]
    if not kept:
        return None
    if (
        not honor_operator_fold
        and compound_task_needs_two_boxes(lab)
        and len(kept) < 2
    ):
        return None
    return kept


def _merge_opening_over_task(
    opening: list[dict[str, Any]],
    task: list[dict[str, Any]],
    *,
    links: dict[str, dict[str, list[str]]] | None = None,
    separate: list[dict[str, str]] | None = None,
    pending: list[dict[str, Any]] | None = None,
    honor_operator_fold: bool = False,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """两份都有清单：开题的顺序和用字在前。任务书对不上的功能接在后面。

    ``links`` 把换了说法的任务书条目收进已有框。标明不是同一个的，仍接在后面。
    ``pending`` 收集仍对不上的条目，供模型对照。
    ``honor_operator_fold`` 为真时，人手收进一个框的复合说法不再被「与」字挡下。
    """
    separated = _separate_keys(separate)
    task_by = {_identity_key(str(s.get("label") or "")): s for s in task}
    used: set[str] = set()
    out: list[dict[str, Any]] = []

    for sec in opening:
        branch = str(sec.get("label") or "").strip()
        key = _identity_key(branch)
        tsec = task_by.get(key)
        if tsec:
            used.add(key)
        rows = _collapse_wording(list(sec.get("modules") or []))
        opening_labels = [str(r.get("label") or "") for r in rows]
        task_mods = list((tsec or {}).get("modules") or [])
        matched_task: set[int] = set()
        for i, tm in enumerate(task_mods):
            tlab = str(tm.get("label") or "")
            hit = next(
                (row for row in rows if _same_function_name(str(row.get("label") or ""), tlab)),
                None,
            )
            if hit is None:
                linked = _linked_opening_names(
                    links,
                    branch,
                    tlab,
                    separated,
                    honor_operator_fold=honor_operator_fold,
                )
                if linked and all(
                    any(_same_function_name(name, old) for old in opening_labels) for name in linked
                ):
                    matched_task.add(i)
                continue
            matched_task.add(i)
            hit["label"] = _prefer_module_display(str(hit.get("label") or ""), tlab)
            kept, extra = _merge_detail_keep_opening(
                [str(d) for d in (hit.get("details") or [])],
                [str(d) for d in (tm.get("details") or [])],
            )
            hit["details"] = kept + extra
        for i, tm in enumerate(task_mods):
            if i in matched_task:
                continue
            lab = _display_module_name(str(tm.get("label") or ""))
            if not lab:
                continue
            if pending is not None and (branch, lab) not in separated:
                pending.append(
                    {"identity": branch, "task": lab, "opening": list(opening_labels)}
                )
            details = [str(d).strip() for d in (tm.get("details") or []) if str(d).strip()]
            rows.append({"label": lab, "details": details})
        out.append({"label": branch, "modules": _collapse_wording(rows)})

    for sec in task:
        key = _identity_key(str(sec.get("label") or ""))
        if key in used:
            continue
        branch = str(sec.get("label") or "").strip()
        rows = _collapse_wording(list(sec.get("modules") or []))
        if rows:
            out.append({"label": branch, "modules": rows})
    return out, []


def _drop_cannot_build(
    sections: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    kept_secs: list[dict[str, Any]] = []
    gaps: list[dict[str, str]] = []
    for sec in sections:
        branch = str(sec.get("label") or "").strip()
        mods: list[dict[str, Any]] = []
        for mod in sec.get("modules") or []:
            lab = str(mod.get("label") or "").strip()
            if _cannot_build_module(lab):
                gaps.append(
                    {
                        "kind": "cannot_build",
                        "branch": branch,
                        "side": "",
                        "label": lab,
                        "note": _CANNOT_BUILD_NOTE,
                    }
                )
                continue
            mods.append(mod)
        if mods:
            kept_secs.append({"label": branch, "modules": mods})
    return kept_secs, gaps


def resolve_material_function_sections(
    text: str,
    *,
    schema: dict[str, Any] | None = None,
    links: dict[str, dict[str, list[str]]] | None = None,
    separate: list[dict[str, str]] | None = None,
    pending: list[dict[str, Any]] | None = None,
    honor_operator_fold: bool = False,
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """材料 → 功能图用的身份和模块，以及做不了清单。

    只有一份清单（或分不清哪份是开题）就按这一份。两份都有则并集：开题的顺序和用字在前，任务书对不上的接在后面。已存的模型对照把换说法收进已有框。标明不是同一个的仍接在后面。技术栈词仍不进图。
    """
    docs = _split_material_docs(text)
    kinds = {_doc_kind(name) for name, _body in docs}
    if "opening" in kinds and "task" in kinds:
        opening: list[dict[str, Any]] = []
        task: list[dict[str, Any]] = []
        for name, body in docs:
            secs = parse_identity_modules(body, schema=schema)
            kind = _doc_kind(name)
            bucket = opening if kind == "opening" else task if kind == "task" else None
            if bucket is None:
                continue
            if not bucket:
                bucket.extend(secs)
            else:
                # 同一类多份：按第一份的顺序，不把后一份多出来的记成「任务书未做」
                merged, _ignored = _merge_opening_over_task(bucket, secs)
                bucket.clear()
                bucket.extend(merged)
        sections, omitted = _merge_opening_over_task(
            opening,
            task,
            links=links,
            separate=separate,
            pending=pending,
            honor_operator_fold=honor_operator_fold,
        )
    else:
        sections = parse_identity_modules(text, schema=schema)
        omitted = []
        sections = [
            {"label": str(s.get("label") or ""), "modules": _collapse_wording(list(s.get("modules") or []))}
            for s in sections
        ]
    sections, cannot = _drop_cannot_build(sections)
    return sections, omitted + cannot


def function_align_payload(
    text: str,
    *,
    schema: dict[str, Any] | None = None,
    separate: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """固定规则没对上、且该身份开题已有框的条目。给模型看的只有这一小份。"""
    pending: list[dict[str, Any]] = []
    resolve_material_function_sections(
        text, schema=schema, separate=separate, pending=pending
    )
    grouped: dict[str, dict[str, Any]] = {}
    for row in pending:
        ident = str(row.get("identity") or "")
        opening = [str(x) for x in (row.get("opening") or []) if str(x)]
        if not ident or not opening:
            continue
        slot = grouped.setdefault(
            ident, {"name": ident, "opening": opening, "task_unmatched": []}
        )
        task = str(row.get("task") or "")
        if task and task not in slot["task_unmatched"]:
            slot["task_unmatched"].append(task)
    return {"identities": [v for v in grouped.values() if v["task_unmatched"]]}


def _align_path(workspace: Path) -> Path:
    return workspace / "islands" / _ALIGN_FILE


def read_function_list_align(workspace: Path | None) -> dict[str, Any]:
    """读已存的对照。没有文件就当还没问过。"""
    if workspace is None:
        return {}
    path = _align_path(workspace)
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return raw if isinstance(raw, dict) else {}


def _save_function_list_align(
    workspace: Path,
    *,
    sha: str,
    ok: bool,
    links: list[Any],
    separate: list[Any],
    folded: list[Any],
) -> None:
    path = _align_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {"sha": sha, "ok": ok, "links": links, "separate": separate, "folded": folded},
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def write_function_list_align(
    workspace: Path,
    *,
    sha: str,
    ok: bool,
    links: list[dict[str, Any]],
) -> None:
    """写下模型答案。人工标明分开或收进的条目留着，不让新答案盖掉。"""
    old = read_function_list_align(workspace)
    separate = old.get("separate") if isinstance(old.get("separate"), list) else []
    folded = old.get("folded") if isinstance(old.get("folded"), list) else []
    _save_function_list_align(
        workspace, sha=sha, ok=ok, links=links, separate=separate, folded=folded
    )


def _opening_names(row: dict[str, Any]) -> list[str]:
    boxes = row.get("opening")
    if isinstance(boxes, str):
        boxes = [boxes]
    return [str(b).strip() for b in (boxes or []) if str(b).strip()]


def function_list_links_for_merge(
    workspace: Path | None,
) -> tuple[dict[str, dict[str, list[str]]], list[dict[str, str]], list[dict[str, Any]]]:
    """出图用的对照、标明分开的条目、以及界面上可点「不是同一个」的行。"""
    raw = read_function_list_align(workspace)
    separate = [row for row in (raw.get("separate") or []) if isinstance(row, dict)]
    separated = _separate_keys(separate)
    links: dict[str, dict[str, list[str]]] = {}
    shown: list[dict[str, Any]] = []

    def take(row: dict[str, Any], *, allow_one_of_compound: bool) -> None:
        ident = str(row.get("identity") or "").strip()
        task = _display_module_name(str(row.get("task") or ""))
        names = _opening_names(row)
        if not ident or not task or not names:
            return
        if (ident, task) in separated:
            return
        if (
            not allow_one_of_compound
            and compound_task_needs_two_boxes(task)
            and len(names) < 2
        ):
            return
        links.setdefault(ident, {})[task] = names
        shown[:] = [item for item in shown if not (item["identity"] == ident and item["task"] == task)]
        shown.append({"identity": ident, "task": task, "opening": names})

    for row in raw.get("links") or []:
        if isinstance(row, dict):
            take(row, allow_one_of_compound=False)
    for row in raw.get("folded") or []:
        if isinstance(row, dict):
            take(row, allow_one_of_compound=True)
    return links, separate, shown


def separate_function_link(workspace: Path, identity: str, task: str) -> None:
    """标明这两个不是同一个。这条任务书功能下次出图接回这一排最后。"""
    ident = str(identity or "").strip()
    lab = _display_module_name(task)
    if not ident or not lab:
        raise ValueError("缺少身份或功能名")
    raw = read_function_list_align(workspace)
    separate = [row for row in (raw.get("separate") or []) if isinstance(row, dict)]
    if not any(
        str(row.get("identity") or "").strip() == ident
        and _display_module_name(str(row.get("task") or "")) == lab
        for row in separate
    ):
        separate.append({"identity": ident, "task": lab})
    links = []
    for row in raw.get("links") or []:
        if not isinstance(row, dict):
            continue
        if (
            str(row.get("identity") or "").strip() == ident
            and _display_module_name(str(row.get("task") or "")) == lab
        ):
            continue
        links.append(row)
    folded = []
    for row in raw.get("folded") or []:
        if not isinstance(row, dict):
            continue
        if (
            str(row.get("identity") or "").strip() == ident
            and _display_module_name(str(row.get("task") or "")) == lab
        ):
            continue
        folded.append(row)
    _save_function_list_align(
        workspace,
        sha=str(raw.get("sha") or ""),
        ok=bool(raw.get("ok")),
        links=links,
        separate=separate,
        folded=folded,
    )


def fold_function_link(
    workspace: Path,
    identity: str,
    task: str,
    opening: list[str],
) -> None:
    """把漏掉的任务书说法收进开题已有的页面。不再问模型。"""
    ident = str(identity or "").strip()
    lab = _display_module_name(task)
    names: list[str] = []
    for name in opening:
        text = str(name or "").strip()
        if text and text not in names:
            names.append(text)
    if not ident or not lab or not names:
        raise ValueError("缺少身份、功能名或要收进的页面")
    raw = read_function_list_align(workspace)
    separate = [
        row
        for row in (raw.get("separate") or [])
        if isinstance(row, dict)
        and not (
            str(row.get("identity") or "").strip() == ident
            and _display_module_name(str(row.get("task") or "")) == lab
        )
    ]
    folded = [
        row
        for row in (raw.get("folded") or [])
        if isinstance(row, dict)
        and not (
            str(row.get("identity") or "").strip() == ident
            and _display_module_name(str(row.get("task") or "")) == lab
        )
    ]
    folded.append({"identity": ident, "task": lab, "opening": names})
    _save_function_list_align(
        workspace,
        sha=str(raw.get("sha") or ""),
        ok=bool(raw.get("ok")),
        links=[row for row in (raw.get("links") or []) if isinstance(row, dict)],
        separate=separate,
        folded=folded,
    )

