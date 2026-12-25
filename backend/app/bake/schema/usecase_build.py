"""论文用例图（与模块图/测例同级必有交付物）。

有功能清单时，一级用例与功能结构图是同一份模块名（开题在前，任务书多出来的补上）。
二级是该模块下的操作。没有清单时才回落菜单归桶。

画法硬约束按客户样式卡死（见 usecase_style.py，默认可切换）：
1. 椭圆同尺寸；一/二级圆心各自共一条竖线
2. 一级↔二级虚线箭头 + <<include>>（条件扩展可用 <<extend>>，UML 方向）
3. 描述若写序号，须与图中一级用例一一对应（段落到（n）则一级圈为 n；不是写死 5）
4. 描述为段落形式；须引用图上全部一级/二级用例名；禁止空壳「完成相关操作」与凑数「确认×」
5. 全部二级用例动词开头；二级不得与一级同名
禁止菜单外 key；管理端/岗位不得挂「进行支付」。
一级名禁止「综合功能/综合业务」空壳：合并时保留主业务名；开题模块优先保留独立一级。
描述可经 LLM 润色目的语（见 agents_usecase），但圈名与序号以确定性模型为准。
明年换校：在 USECASE_STYLE_PROFILES 增 profile，或在 spec.usecase_style 指定。
"""

from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import Any

from app.bake.schema.diagram_style import FONT_CN
from app.bake.schema.diagram_svg_util import read_json_dict, svg_esc
from app.bake.schema.modules import (
    _SKIP_MENU_KEYS,
    _biz_id_for_item,
    _menu_label,
    _role_slot_label,
    honest_shop_promo_material_text,
    looks_latin,
)
from app.bake.schema.usecase_style import (
    l1_count_bounds,
    resolve_usecase_style,
    style_public_view,
)
from app.bake.staff_posts import PACK_ADMIN_MENUS, PACK_WORK_PAGES

_esc = svg_esc


def _read_json(path):
    return read_json_dict(path, missing={}) or {}


# 几何/数量默认取自当前客户样式（断言与布局以此为准）
_STYLE = resolve_usecase_style()
_L1_MIN, _L1_MAX, _L1_PREFERRED = l1_count_bounds(_STYLE)
# 兼容旧测试：preferred 作软默认，不再表示「必须恰好 N」
_LEVEL1_COUNT = _L1_PREFERRED
_UC_W = float(_STYLE["ellipse_w"])
_UC_H = float(_STYLE["ellipse_h"])

# 员工端页面 id → 可落到 admin 菜单的候选 key（不发明菜单外功能）
_WORK_PAGE_MENU_KEYS: dict[str, tuple[str, ...]] = {
    "tickets": ("ticket_pending", "ticket_records"),
    "orders": ("orders",),
    "slots": ("reservations", "slots"),
}

_WORK_PAGE_LABEL: dict[str, str] = {
    "tickets": "办理工单",
    "orders": "处理订单",
    "slots": "办理预约",
}

_VERB_PREFIX_RE = re.compile(
    r"^(查看|进行|编辑|提交|管理|选择|确认|登录|注册|充值|反馈|审核|"
    r"办理|预约|取消|支付|导出|催办|评价|驳回|通过|填写|检索|打开|结束|"
    r"切换|连接|打卡|签到|开门|补缴|申请|下单|收藏|浏览|进入|使用|参加|参与|收发|查阅|联系|发表|加入|"
    r"添加|修改|删除|回复|新增|新建|发布|干预|选购|选座|结算|输入|维护|保存|"
    r"发送|下架|上架|审批|仲裁|退票|核销)"
)

# 开题细节里常见的「动作尾巴」，作名词干时要剥掉
_ACTION_TAIL_RE = re.compile(
    r"(新增|添加|编辑|修改|删除|审核|发货|上下架|操作|预警|状态)$"
)
_MATERIAL_FILLER_RE = re.compile(r"(操作)?等$")

# 开题模块名里的虚尾/营销前缀：进用例圈名要剥，禁「个人中心汇总功能」「可视化选座购票」原样上图
_HOLLOW_NOUN_TAILS: tuple[str, ...] = (
    "汇总功能",
    "功能模块",
    "业务模块",
    "模块",
    "汇总",
    "功能",
    "子系统",
    "系统",
)
_DECOR_NOUN_PREFIXES: tuple[str, ...] = (
    "可视化",
    "智能化",
    "智慧化",
    "数字化",
    "信息化",
    "一站式",
    "全方位",
    "全流程",
    "个性化",
    "自动化",
    "在线式",
)
# 近义修饰：同一一级下「互动评价」与「评价」不得拆成两条详情
_EVAL_DECOR_PREFIXES: tuple[str, ...] = ("互动", "在线", "用户", "商品", "订单")


def _scrub_usecase_noun(name: str) -> str:
    """剥开题模块虚尾与营销前缀，得到可上图的业务名词（跨域通用，禁题名专线）。"""
    s = re.sub(r"\s+", "", str(name or "").strip())
    if not s:
        return ""
    for _ in range(4):
        hit = False
        for suf in _HOLLOW_NOUN_TAILS:
            if s.endswith(suf) and len(s) > len(suf):
                s = s[: -len(suf)]
                hit = True
                break
        if not hit:
            break
    for _ in range(3):
        hit = False
        for pre in _DECOR_NOUN_PREFIXES:
            if s.startswith(pre) and len(s) > len(pre) + 1:
                s = s[len(pre) :]
                hit = True
                break
        if not hit:
            break
    # 「互动评价」→「评价」：修饰+业务核，核仍是评价类
    for pre in _EVAL_DECOR_PREFIXES:
        if s.startswith(pre) and s.endswith("评价") and len(s) >= len(pre) + 2:
            s = s[len(pre) :]
            break
    return s.strip("的之与和") or ""


def _label_has_hollow_fluff(lab: str) -> bool:
    """圈名仍带开题虚词/营销腔 → 须再洗或改走语义对。"""
    s = str(lab or "")
    if any(t in s for t in ("汇总功能", "汇总详情", "可视化", "智能化", "一站式", "全方位")):
        return True
    if re.search(r"(查看|浏览|管理|编辑).+(功能)$", s):
        return True
    return False

_EXTEND_KEY_HINTS = frozenset(
    {
        "coupons",
        "order_reviews",
    }
)
_EXTEND_LABEL_RE = re.compile(
    r"充值|补缴|取消|催办|导出|驳回|退款|优惠券|催收|投诉"
)

# 开题一级模块归并亲和（凑满 5 个时同组优先合并）
_MAT_AFFINITY: tuple[tuple[str, ...], ...] = (
    ("登录", "注册"),
    ("个人中心", "个人信息", "店铺信息", "修改密码", "头像"),
    ("商品", "农产品", "浏览", "库存"),
    ("购物车", "支付", "订单", "售后", "退货"),
    ("留言", "客服", "沟通"),
    ("评价",),
    ("活动", "公告", "促销", "资讯"),
    # 用户/商家/分类分属不同域，禁止同组硬并（否则出现「管理分类」吞用户）
    ("用户管理", "用户"),
    ("商家管理", "商家", "商户"),
    ("分类", "类目"),
    ("数据分析", "统计", "报表"),
)

# menus 回落合并优先级：越靠后越先被并入
_MERGE_TAIL_ORDER = (
    "extra",
    "admin",
    "e_sign",
    "stock_io",
    "timebank",
    "doclib",
    "dm",
    "guestbook",
    "content",
    "favorite",
    "cart",
    "address",
    "review",
    "seat_select",
    "vote",
    "survey",
    "exam",
    "archive",
    "ticket",
    "order",
    "slot",
    "messages",
    "profile",
)

_BIZ_L1_TEMPLATE: dict[str, str] = {
    "auth": "登录注册",
    "profile": "管理个人中心",
    "messages": "查看通知",
    "slot": "进行预约",
    "order": "管理订单",
    "review": "管理评价",
    "address": "管理收货地址",
    "ticket": "办理申请",
    "archive": "浏览业务资料",
    "cart": "管理购物车",
    "favorite": "管理收藏",
    "exam": "参加考试",
    "survey": "填写问卷",
    "vote": "参与投票",
    "content": "查看公告",
    "guestbook": "提交留言",
    "doclib": "查阅文档",
    "timebank": "管理时间账户",
    "seat_select": "选择座位",
    "stock_io": "办理出入库",
    "e_sign": "办理电子签",
    "dm": "收发私信",
    "admin": "管理系统配置",
    "extra": "查看其它业务",
    "user": "管理个人中心",
}


def _new_id(prefix: str = "id") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:10]}"


def ensure_verb_prefix(label: str, *, default_verb: str = "进行") -> str:
    lab = re.sub(r"\s+", "", str(label or "").strip())
    if not lab:
        return f"{default_verb}操作"
    for suf in ("功能模块", "模块"):
        if lab.endswith(suf) and len(lab) > len(suf):
            lab = lab[: -len(suf)]
    if _VERB_PREFIX_RE.match(lab):
        # 「评价管理」「售后管理」等：名义以管理收尾，统一成「管理评价」
        if default_verb == "管理" and lab.endswith("管理") and not lab.startswith("管理"):
            stem = lab[:-2]
            if stem:
                return f"管理{stem}"
        return _dedupe_verb_noun_tail(lab, default_verb)
    if default_verb and lab.startswith(default_verb):
        return _dedupe_verb_noun_tail(lab, default_verb)
    # 「农产品浏览」+查看 →「浏览农产品」；「确认」+「农产品管理」→「确认农产品」
    if lab.endswith("浏览") and len(lab) > 2 and default_verb in ("查看", "浏览", "进行"):
        return f"浏览{lab[:-2]}"
    if default_verb == "确认" and lab.endswith("管理") and len(lab) > 2:
        return f"确认{lab[:-2]}"
    noun_suffixes = ("管理", "列表", "中心", "记录", "信息", "浏览")
    if default_verb and any(lab.endswith(suf) and len(lab) > len(suf) for suf in noun_suffixes):
        for suf in noun_suffixes:
            if lab.endswith(suf) and len(lab) > len(suf):
                stem = lab[: -len(suf)]
                if suf == "管理" and default_verb == "管理":
                    return f"{default_verb}{stem}"
                if suf == "浏览" and default_verb in ("查看", "浏览"):
                    return f"浏览{stem}"
                break
    return _dedupe_verb_noun_tail(f"{default_verb}{lab}", default_verb)


def _dedupe_verb_noun_tail(lab: str, verb: str = "") -> str:
    """去掉「管理xxx管理」「查看xxx查看」叠字，以及「管理添加/管理编辑」类叠动词。"""
    s = lab or ""
    for v in (verb, "管理", "查看", "提交", "办理", "确认", "编辑", "添加", "新增", "修改"):
        if not v or len(s) <= len(v) * 2:
            continue
        if s.startswith(v) and s.endswith(v):
            mid = s[len(v) : -len(v)]
            if mid:
                return f"{v}{mid}"
    # 「管理添加促销信息」「管理编辑店铺」→ 去掉外层管理，保留内层动作
    m = re.match(
        r"^管理(新增|添加|编辑|修改|删除|审核|查看|回复|办理|发送|上下架)(.+)$",
        s,
    )
    if m:
        return f"{m.group(1)}{m.group(2)}"
    return s


def _is_extend(key: str, label: str, *, side: str = "user") -> bool:
    """可选扩展：用户侧的支付/评价等；管理侧的驳回/导出等。禁止给管理端挂「支付」。"""
    k = str(key or "").strip()
    lab = str(label or "")
    if side != "user":
        # 管理/岗位：仅次要办理分支
        if k.endswith("_reviews") or "export" in k:
            return True
        if re.search(r"驳回|导出|催办|评价", lab):
            return True
        return False
    if k in _EXTEND_KEY_HINTS:
        return True
    if k.endswith("_reviews") or "cancel" in k or "refund" in k:
        return True
    if _EXTEND_LABEL_RE.search(lab):
        return True
    return False


def _bucket_primary_biz(items: list[dict[str, Any]], fallback: str = "extra") -> str:
    counts: dict[str, int] = {}
    for it in items:
        b = str(it.get("biz") or "extra").split(":")[0]
        if b.startswith("leaf"):
            b = "extra"
        counts[b] = counts.get(b, 0) + 1
    if not counts:
        return fallback.split(":")[0] if fallback else "extra"
    return max(counts.items(), key=lambda x: (x[1], -_biz_merge_rank(x[0])))[0]


def _should_attach_pay_extend(*, side: str, items: list[dict[str, Any]]) -> bool:
    """仅用户门户订单桶挂「进行支付」；不挂购物车（避免双挂），不因 order_reviews 误触发。"""
    if side != "user":
        return False
    primary = _bucket_primary_biz(items)
    if primary != "order":
        return False
    keys = [str(x.get("key") or "") for x in items]
    return any(k in ("my_orders", "orders") for k in keys)

def _actor_label(schema: dict[str, Any], side: str) -> str:
    roles = schema.get("roles") if isinstance(schema.get("roles"), dict) else {}
    if side == "user":
        return _role_slot_label(roles, "user", "用户")
    if side == "admin":
        return _role_slot_label(roles, "admin", "管理员")
    if side == "subadmin":
        return _role_slot_label(roles, "subadmin", "经办员")
    if side.startswith("staff:"):
        pid = side.split(":", 1)[1]
        posts = roles.get("staff_posts") if isinstance(roles.get("staff_posts"), list) else []
        for p in posts:
            if isinstance(p, dict) and str(p.get("id") or "") == pid:
                lab = str(p.get("label") or pid).strip()
                return lab or pid
        return pid
    return side


def _normalize_actor_id(actor: str) -> str:
    raw = str(actor or "user").strip()
    low = raw.lower()
    if low in ("user", "admin", "subadmin"):
        return low
    if low.startswith("staff:"):
        return f"staff:{raw.split(':', 1)[1].strip()}"
    return raw


def _find_staff_post(schema: dict[str, Any], actor_id: str) -> dict[str, Any] | None:
    if not actor_id.startswith("staff:"):
        return None
    pid = actor_id.split(":", 1)[1]
    roles = schema.get("roles") if isinstance(schema.get("roles"), dict) else {}
    posts = roles.get("staff_posts") if isinstance(roles.get("staff_posts"), list) else []
    for p in posts:
        if isinstance(p, dict) and str(p.get("id") or "") == pid:
            return p
    return None


def _pack_allowed_keys(packs: list[Any]) -> set[str]:
    allowed: set[str] = set()
    for pk in packs or []:
        if not isinstance(pk, str) or not pk.strip():
            continue
        p = pk.strip()
        if p in PACK_ADMIN_MENUS:
            allowed |= set(PACK_ADMIN_MENUS[p])
        if p in PACK_WORK_PAGES:
            for page in PACK_WORK_PAGES[p]:
                for mk in _WORK_PAGE_MENU_KEYS.get(page, (page,)):
                    allowed.add(mk)
                allowed.add(page)
    return allowed


def _admin_menu_by_key(schema: dict[str, Any]) -> dict[str, dict[str, Any]]:
    menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
    out: dict[str, dict[str, Any]] = {}
    for raw in menus.get("admin") or []:
        if not isinstance(raw, dict):
            continue
        key = str(raw.get("key") or "").strip()
        if key:
            out[key] = raw
    return out


def _staff_menu_items(schema: dict[str, Any], post: dict[str, Any]) -> list[dict[str, Any]]:
    """按岗位 packs 裁剪 admin 菜单 / 映射员工页，不发明菜单外 key。"""
    packs = list(post.get("packs") or [])
    allowed = _pack_allowed_keys(packs)
    admin_map = _admin_menu_by_key(schema)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()

    # 1) 办理岗：按 pack 允许的 admin 菜单（含 dashboard）
    for key in sorted(allowed):
        if key in _SKIP_MENU_KEYS and key != "dashboard":
            continue
        raw = admin_map.get(key)
        if not raw:
            continue
        if key in seen:
            continue
        seen.add(key)
        lab = _menu_label(raw)
        biz = _biz_id_for_item(key, lab)
        if biz == "user":
            biz = "profile"
        out.append({"key": key, "label": lab, "biz": biz})

    # 2) 作业岗页面：admin 无对应 key 时，若页面能映射到已有 admin 菜单则补上
    for pk in packs:
        if not isinstance(pk, str) or pk not in PACK_WORK_PAGES:
            continue
        for page in PACK_WORK_PAGES[pk]:
            mapped = _WORK_PAGE_MENU_KEYS.get(page, ())
            hit = False
            for mk in mapped:
                if mk in seen:
                    hit = True
                    break
                raw = admin_map.get(mk)
                if raw:
                    seen.add(mk)
                    lab = _menu_label(raw)
                    biz = _biz_id_for_item(mk, lab)
                    out.append({"key": mk, "label": lab, "biz": biz})
                    hit = True
                    break
            if not hit and page not in seen:
                # 仅当 schema.staffPackPages 声明了该页，用页标签；menu_keys 仍用 mapped 中存在于 admin 的，否则空+用 page 仅当 admin 有同名
                if page in admin_map:
                    seen.add(page)
                    lab = _menu_label(admin_map[page])
                    out.append({"key": page, "label": lab, "biz": _biz_id_for_item(page, lab)})
                elif any(m in admin_map for m in mapped):
                    continue
                else:
                    # 员工页存在于交付 staffPackPages，标签固定；key 取 mapped 首选且必须之后 invariants 放行 page
                    # 为可验证：只在 schema 的 staffPackPages 含该 page 时使用 page 作 key，并加入 allowed 集
                    lab = _WORK_PAGE_LABEL.get(page, page)
                    seen.add(page)
                    out.append({"key": page, "label": lab, "biz": "extra"})
    return out


def _subadmin_menu_items(schema: dict[str, Any]) -> list[dict[str, Any]]:
    """无 staff_posts 时的兼容：子管用 roles.subadmin.staffPostId 或整表 admin 精简。"""
    roles = schema.get("roles") if isinstance(schema.get("roles"), dict) else {}
    sub = roles.get("subadmin") if isinstance(roles.get("subadmin"), dict) else {}
    spid = str(sub.get("staffPostId") or "").strip()
    posts = roles.get("staff_posts") if isinstance(roles.get("staff_posts"), list) else []
    for p in posts:
        if isinstance(p, dict) and str(p.get("id") or "") == spid:
            return _staff_menu_items(schema, p)
    # 回落：ticket_ops ∪ order_ops ∪ slot_ops 与 admin 交集
    fake = {"id": "subadmin", "kind": "clerk", "packs": ["ticket_ops", "order_ops", "slot_ops"]}
    items = _staff_menu_items(schema, fake)
    if items:
        return items
    return _side_menu_items(schema, "admin")


def _side_menu_items(schema: dict[str, Any], side: str) -> list[dict[str, Any]]:
    from app.bake.schema.module_figure_match import _admin_menu_items

    menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
    raw_list = (
        _admin_menu_items(schema) if side == "admin" else (menus.get(side) or [])
    )
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw in raw_list:
        if not isinstance(raw, dict):
            continue
        key = str(raw.get("key") or "").strip()
        if not key or key in _SKIP_MENU_KEYS or key in seen:
            continue
        seen.add(key)
        lab = _menu_label(raw)
        biz = _biz_id_for_item(key, lab)
        # 个人中心与消息拆开，便于凑满一级用例
        if biz == "user":
            biz = "messages" if key == "messages" else "profile"
        out.append({"key": key, "label": lab, "biz": biz})
    return out


def _side_has_portal(schema: dict[str, Any], side: str) -> bool:
    menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
    raw_list = menus.get(side) or []
    return any(isinstance(x, dict) and str(x.get("key") or "").strip() for x in raw_list)


def _resolve_actor_items(
    schema: dict[str, Any], actor_id: str
) -> tuple[str, str, list[dict[str, Any]]]:
    """返回 (portal_side_for_verbs, actor_label, menu_items)。portal_side: user|admin。"""
    aid = _normalize_actor_id(actor_id)
    if aid == "user":
        return "user", _actor_label(schema, "user"), _side_menu_items(schema, "user")
    if aid == "admin":
        return "admin", _actor_label(schema, "admin"), _side_menu_items(schema, "admin")
    if aid == "subadmin":
        return "admin", _actor_label(schema, "subadmin"), _subadmin_menu_items(schema)
    post = _find_staff_post(schema, aid)
    if post:
        lab = str(post.get("label") or aid).strip() or aid
        return "admin", lab, _staff_menu_items(schema, post)
    raise ValueError(f"usecase: 未知角色 {actor_id}")


def _l1_label_for_biz(biz: str, items: list[dict[str, Any]], side: str) -> str:
    bizs = {
        str(it.get("biz") or "extra").split(":")[0]
        for it in items
        if not str(it.get("biz") or "").startswith("auth")
    }
    bizs = {b for b in bizs if b and not b.startswith("leaf")}
    # 跨业务合并桶：跟主业务命名，禁止「综合功能」空壳
    if len(bizs) > 1:
        root = _bucket_primary_biz(items, next(iter(bizs)))
    else:
        root = (biz or "extra").split(":")[0]
        if root.startswith("leaf"):
            root = _bucket_primary_biz(items, "extra")

    if len(items) == 1:
        leaf = str(items[0].get("label") or "").strip()
        key0 = str(items[0].get("key") or "")
        voice = _ai_usecase_voice(f"{leaf}|{key0}", side=side)
        if voice:
            return voice[0]
    if root in _BIZ_L1_TEMPLATE:
        base = _BIZ_L1_TEMPLATE[root]
        if root == "auth":
            return base
        if len(items) == 1:
            leaf = str(items[0].get("label") or "").strip()
            if leaf and not looks_latin(leaf):
                key0 = str(items[0].get("key") or "")
                voice = _ai_usecase_voice(f"{leaf}|{key0}", side=side)
                if voice:
                    return voice[0]
                if side == "admin":
                    return ensure_verb_prefix(leaf, default_verb="管理")
                return _user_l1_from_leaf(leaf, root)
        # 多叶同桶：用模板业务名（如管理订单），勿用首叶「留言」带飞
        return base if _VERB_PREFIX_RE.match(base) else ensure_verb_prefix(
            base, default_verb="管理" if side == "admin" else "查看"
        )
    if items:
        return ensure_verb_prefix(
            str(items[0].get("label") or "功能"),
            default_verb="管理" if side == "admin" else "查看",
        )
    return "查看其它功能" if side == "user" else "管理其它功能"


_AFFINITY_GROUPS: tuple[frozenset[str], ...] = (
    # cart / order / review / address 拆开，禁止「管理订单」吞评价与地址
    frozenset({"order", "favorite", "slot", "seat_select"}),
    frozenset({"cart"}),
    frozenset({"review"}),
    frozenset({"address"}),
    frozenset({"content", "guestbook", "dm", "doclib"}),
    frozenset({"exam", "survey", "vote"}),
    frozenset({"ticket", "archive", "admin", "stock_io", "e_sign", "timebank"}),
    frozenset({"profile", "messages", "user"}),
)


def _biz_root(biz: str) -> str:
    r = str(biz or "extra").split(":")[0]
    return "extra" if r.startswith("leaf") else r


def _merge_affinity(a: str, b: str) -> int:
    """越小越优先合并；同族 0，同亲和组 1，其它 5。cart/order/review/address 故意疏远。"""
    ra, rb = _biz_root(a), _biz_root(b)
    if ra == rb:
        return 0
    if {ra, rb} in (
        {"order", "cart"},
        {"order", "review"},
        {"order", "address"},
        {"cart", "review"},
        {"cart", "address"},
        {"review", "address"},
    ):
        return 9
    for g in _AFFINITY_GROUPS:
        if ra in g and rb in g:
            return 1
    return 5


def _bucket_items(items: list[dict[str, Any]]) -> list[tuple[str, list[dict[str, Any]]]]:
    """保持菜单出现顺序的业务桶。"""
    order: list[str] = []
    buckets: dict[str, list[dict[str, Any]]] = {}
    for it in items:
        biz = str(it.get("biz") or "extra")
        if biz not in buckets:
            buckets[biz] = []
            order.append(biz)
        buckets[biz].append(it)
    return [(b, buckets[b]) for b in order]


def _biz_merge_rank(biz: str) -> int:
    root = str(biz or "extra").split(":")[0]
    if root.startswith("leaf"):
        root = "extra"
    try:
        return _MERGE_TAIL_ORDER.index(root)
    except ValueError:
        return len(_MERGE_TAIL_ORDER)


def _merge_buckets(
    buckets: list[tuple[str, list[dict[str, Any]]]],
    *,
    target: int,
) -> list[tuple[str, list[dict[str, Any]]]]:
    cur = list(buckets)
    while len(cur) > target:
        idxs = [i for i, (biz, _) in enumerate(cur) if not str(biz).startswith("auth")]
        if not idxs:
            break

        victim_i = max(idxs, key=lambda i: (_biz_merge_rank(cur[i][0]), i))
        dest_candidates = [
            i for i in range(len(cur)) if i != victim_i and not str(cur[i][0]).startswith("auth")
        ]
        if not dest_candidates:
            break
        # 优先同亲和组，再比邻接距离
        dest_i = min(
            dest_candidates,
            key=lambda i: (
                _merge_affinity(cur[victim_i][0], cur[i][0]),
                abs(i - victim_i),
                i,
            ),
        )
        _vb, vitems = cur.pop(victim_i)
        if victim_i < dest_i:
            dest_i -= 1
        db, ditems = cur[dest_i]
        # 合并后桶名跟主业务，避免 guestbook 名带飞订单
        merged = ditems + vitems
        primary = _bucket_primary_biz(merged, db)
        cur[dest_i] = (primary, merged)
    return cur


# 阶段拆分禁止用空壳「确认」；须是可落在同一菜单上的真实动作语义
_SPLIT_STAGE_VERBS_USER = ("查看", "选择", "提交", "浏览", "办理")
_SPLIT_STAGE_VERBS_ADMIN = ("查看", "管理", "审核", "编辑", "导出")


def _strip_leading_verb(lab: str) -> str:
    s = re.sub(r"\s+", "", str(lab or "").strip())
    m = _VERB_PREFIX_RE.match(s)
    if not m:
        return s
    rest = s[m.end() :]
    # 整词既是动词又是业务名（预约/评价/收藏/登录…）时保留，禁止掏空成「业务」
    if not rest:
        return s
    return rest


def _noun_stem(lab: str) -> str:
    """去掉动词前缀与常见后缀/动作尾，得到业务名词干。"""
    s = _scrub_usecase_noun(_strip_module_word(lab)) or _strip_module_word(lab)
    # 「评价管理」「用户管理」：先去尾「管理」，避免「评价」被当成动词前缀掏空
    if s.endswith("管理") and len(s) > 2:
        head = s[:-2]
        if head and head not in ("查看", "进行", "编辑"):
            s = head
    raw_keep = s
    stem = _strip_leading_verb(s)
    stem = _scrub_usecase_noun(stem) or stem
    for _ in range(3):
        m = _ACTION_TAIL_RE.search(stem)
        if not m or len(stem) <= len(m.group(1)):
            break
        stem = stem[: -len(m.group(1))]
    # 多轮剥后缀：个人中心汇总 → 剥汇总后再剥中心
    for _ in range(4):
        hit = False
        for suf in ("功能", "管理", "列表", "中心", "信息", "记录", "模块", "浏览", "检索", "查询", "汇总"):
            if stem.endswith(suf) and len(stem) > len(suf):
                stem = stem[: -len(suf)]
                hit = True
                break
        if not hit:
            break
    stem = stem.replace("我的", "") or stem
    if not stem or stem in ("管理", "查看", "进行", "编辑", "办理"):
        # 回落业务名本身（预约/评价），勿统一成「业务」
        if raw_keep and raw_keep not in ("管理", "查看", "进行", "编辑", "办理"):
            return raw_keep
        return "业务"
    return stem


def _drop_proposal_etc(s: str) -> str:
    """开题「举例等类别」去掉语气词「等」。不碰等待/等级/等于。"""
    s = re.sub(r"等$", "", s)
    m = re.search(r"等(?![待级于额同价])", s)
    if not m:
        return s
    head, tail = s[: m.start()], s[m.end() :]
    if not tail:
        return head
    verb_m = _VERB_PREFIX_RE.match(head)
    if verb_m and not _VERB_PREFIX_RE.match(tail):
        return verb_m.group(0) + tail
    return tail


def _scrub_material_seed(seed: str) -> str:
    """开题括号细节清洗：去权限腔/CRUD/等，收束以及/或。"""
    s = re.sub(r"\s+", "", str(seed or "").strip())
    if not s:
        return ""
    s = s.split("（")[0].split("(")[0].strip()
    # 促销审批/提报 → 活动内容/活动价窗口（无审批流）
    s = honest_shop_promo_material_text(s)
    s = _MATERIAL_FILLER_RE.sub("", s)
    # 权限/属性腔 → 不是用例动作
    s = re.sub(r"拥有最高权限|最高权限|全局", "", s)
    s = re.sub(r"增删改查|增删改|CRUD", "", s)
    s = s.replace("分别", "")
    # 「长期或短期座位预约」→ 整段预约语义，勿被「或」拆碎
    if re.search(r"(长期|短期).{0,8}预约", s) or re.search(r"座位预约", s):
        s = "座位预约"
    # 「库存以及库存预警」→ 取更具体的后段
    elif "以及" in s or re.search(r"(?<!以)及(?!其)", s):
        parts = [p for p in re.split(r"以及|(?<!以)及(?!其)", s) if p]
        if len(parts) >= 2:
            s = max(parts, key=lambda p: (len(p), p))
    # 「修改或查看订单状态」→ 优先「动词+宾语」完整段
    if "或" in s and "预约" not in s:
        parts = [p for p in s.split("或") if p]
        if len(parts) >= 2:
            scored: list[tuple[int, int, str]] = []
            for p in parts:
                has_verb = bool(_VERB_PREFIX_RE.match(p))
                has_obj = len(_strip_leading_verb(p)) >= 2 and _strip_leading_verb(p) != p
                rank = 0 if has_verb and has_obj else (1 if has_verb else 2)
                scored.append((rank, -len(p), p))
            scored.sort()
            s = scored[0][2]
    s = _drop_proposal_etc(s)
    return s.strip("的之与和，,") or ""


def _polish_usecase_label(lab: str) -> str:
    """二级/细节标签终洗：禁 CRUD 堆砌、禁权限腔残留、禁开题虚尾/营销前缀。"""
    s = re.sub(r"\s+", "", str(lab or "").strip())
    if not s:
        return s
    # 先收促销审批假宣称，再剥动词前缀洗宾语
    s = honest_shop_promo_material_text(s)
    if s in ("活动内容", "活动价窗口"):
        s = f"管理{s}"
    s = re.sub(r"拥有最高权限|最高权限|全局", "", s)
    s = re.sub(r"增删改查|增删改|CRUD", "", s)
    s = s.replace("分别", "")
    s = _drop_proposal_etc(s)
    s = _dedupe_verb_noun_tail(s)
    # 动宾：保留动词，只洗宾语里的虚词/营销腔
    m = _VERB_PREFIX_RE.match(s)
    if m:
        verb, rest = m.group(0), s[m.end() :]
        rest2 = _scrub_usecase_noun(rest) or rest
        if rest2 != rest:
            s = f"{verb}{rest2}" if rest2 else verb
    else:
        s = _scrub_usecase_noun(s) or s
    if not s:
        return "管理业务"
    if s in ("管理", "查看", "进行"):
        return s
    # 「管理商品信息」已够，勿再叠「信息信息」
    s = s.replace("信息信息", "信息")
    return s


def _infer_biz_from_module_name(name: str) -> str:
    n = _strip_module_word(name)
    if any(t in n for t in ("个人", "店铺", "中心", "资料")):
        return "profile"
    if "购物车" in n:
        return "cart"
    if any(t in n for t in ("订单", "发货")):
        return "order"
    if any(t in n for t in ("公告", "活动", "资讯", "促销")):
        return "content"
    if any(t in n for t in ("客服", "沟通")):
        return "dm"
    if any(t in n for t in ("评价",)):
        return "extra"
    if any(t in n for t in ("用户",)):
        return "user"
    if any(t in n for t in ("农产品", "商品", "图书", "档案")):
        return "archive"
    if any(t in n for t in ("售后", "工单", "借阅", "申请")):
        return "ticket"
    if any(t in n for t in ("预约", "挂号", "选座")):
        return "slot"
    return "extra"


def _as_view_if_noun_phrase(s: str) -> str | None:
    """「预约记录」「评价信息」等：前缀碰巧是动词，实为名词短语 → 查看…"""
    m = _VERB_PREFIX_RE.match(s)
    if not m:
        return None
    rest = s[m.end() :]
    if not rest:
        return None
    if s.startswith(
        (
            "查看",
            "浏览",
            "管理",
            "编辑",
            "提交",
            "填写",
            "进行",
            "办理",
            "添加",
            "修改",
            "删除",
            "新增",
            "选购",
            "回复",
            "审核",
            "导出",
            "发送",
        )
    ):
        return None
    if rest in ("记录", "信息", "通知", "列表", "详情", "消息", "动态", "内容") or rest.endswith(
        ("记录", "通知", "列表", "消息")
    ):
        return f"查看{s}"
    return None


def _label_from_material_seed(seed: str, *, side: str, parent: str = "") -> str:
    """开题细节 → 可读的二级用例名（禁止权限腔/CRUD 堆砌/叠动词）。"""
    raw_seed = str(seed or "")
    s = _scrub_material_seed(seed)
    parent_stem = _noun_stem(parent) if parent else "业务"
    parent_blob = parent or ""

    # 洗空后的权限-only 细节：按父模块落成真正动作
    if not s:
        if "订单" in parent_blob or "订单" in raw_seed:
            return "干预订单状态"
        if any(t in parent_blob for t in ("商品", "农产品")):
            return "管理商品信息"
        return "查看详情" if side == "user" else "管理业务"

    if "沟通" in s or (s.startswith("与") and "商家" in s):
        return "联系用户与商家"
    if "审核" in s and any(t in s + parent_blob for t in ("商品", "图片", "内容", "农产品")):
        # 「最高权限审核商品内容与图片」→ 审核商品内容与图片
        tail = re.sub(r"^.*?审核", "审核", s)
        if not tail.startswith("审核"):
            tail = f"审核{s}"
        return _polish_usecase_label(tail)
    if s in ("权限", "信息") or s.endswith("权限"):
        if "订单" in parent_blob:
            return "干预订单状态"
        return f"管理{parent_stem}" if parent_stem != "业务" else "管理业务"

    # 名词短语误命中动词前缀（预约记录）须先改写
    nounish = _as_view_if_noun_phrase(s)
    if nounish:
        return _polish_usecase_label(nounish)

    # 已是动宾
    if _VERB_PREFIX_RE.match(s):
        return _polish_usecase_label(_dedupe_verb_noun_tail(s))

    # 纯动作词 / 常见开题动宾碎片
    if s in ("上下架",):
        return "办理上下架"
    if s in ("发货", "发货操作"):
        return "办理发货"
    if "库存" in s:
        return "查看库存预警" if "预警" in s else "查看库存"
    if "支付" in s or "扫码支付" in s:
        return "进行支付"
    if s.endswith("充值") or s == "充值" or "余额充值" in s:
        return "进行充值"
    if "补缴" in s:
        return "进行补缴"
    if s.startswith("选购") or "选购" in s:
        stem = s.replace("选购", "", 1) if s.startswith("选购") else re.sub(r"^.*选购", "", s)
        stem = stem or "套餐"
        return _polish_usecase_label(f"选购{stem}")
    if "座位预约" in s or (s.endswith("预约") and "预约" in parent_blob):
        return "进行预约"
    if s.endswith("预约") and len(s) > 2:
        return _polish_usecase_label(f"进行{s}" if not s.startswith("进行") else s)

    # 「名词+动作」倒装：农产品商品新增 / 信息编辑 / 退货审核 / 店铺信息编辑
    m = re.match(
        r"^(.+?)(新增|添加|编辑|修改|删除|审核|发货|上下架)$",
        s,
    )
    if m:
        noun, act = m.group(1), m.group(2)
        noun = noun.replace("商品商品", "商品")
        if act == "上下架":
            return "办理上下架"
        if act == "发货":
            return "办理发货"
        if act in ("新增", "添加"):
            if noun.endswith("商品") and len(noun) > 2:
                noun = noun[:-2] or noun
            noun = noun or parent_stem
            return _polish_usecase_label(f"{act}{noun}")
        if act == "编辑":
            if not noun or noun in ("信息",) or noun.endswith("信息"):
                stem = parent_stem if parent_stem != "业务" else _noun_stem(noun) or "信息"
                if stem.endswith("信息"):
                    return _polish_usecase_label(f"编辑{stem}")
                return _polish_usecase_label(f"编辑{stem}信息")
            return _polish_usecase_label(f"编辑{noun}")
        if act == "审核":
            return _polish_usecase_label(f"审核{noun}" if noun else "审核申请")
        if act == "修改":
            return _polish_usecase_label(f"修改{noun}" if noun else "修改信息")
        if act == "删除":
            return _polish_usecase_label(f"删除{noun}" if noun else "删除记录")

    if "回复" in s and "评价" in s:
        return "回复用户评价"
    if "评价" in s:
        return "管理评价" if side != "user" else "查看评价"
    # 「商品信息」类名词：管理端写管理×，勿再拼 CRUD
    if any(t in s for t in ("商品信息", "商品", "农产品")) and side != "user":
        stem = _noun_stem(s) or "商品"
        return _polish_usecase_label(f"管理{stem}信息" if "信息" not in stem else f"管理{stem}")

    default_verb = "管理" if side == "admin" else "查看"
    return _polish_usecase_label(ensure_verb_prefix(s, default_verb=default_verb))


def _user_l1_from_leaf(leaf: str, root: str) -> str:
    """用户端一级名：避免「查看图书检索」类叠义，优先动宾清楚。"""
    raw = _strip_module_word(leaf)
    voice = _ai_usecase_voice(raw, side="user")
    if voice:
        return voice[0]
    if not raw:
        tpl = _BIZ_L1_TEMPLATE.get(root)
        return tpl if tpl and _VERB_PREFIX_RE.match(tpl) else "查看其它业务"
    if _VERB_PREFIX_RE.match(raw):
        return _dedupe_verb_noun_tail(raw)
    if raw.endswith("检索") and len(raw) > 2:
        return f"检索{raw[:-2]}"
    if raw.endswith("查询") and len(raw) > 2:
        return f"查询{raw[:-2]}"
    if "选医生" in raw or (raw.startswith("选") and "医" in raw):
        return "选择医生"
    if raw.endswith("浏览") and len(raw) > 2:
        return f"浏览{raw[:-2]}"
    if any(t in raw for t in ("公告", "资讯", "通知")):
        return "查看公告"
    if any(t in raw for t in ("个人", "资料", "中心", "画像")):
        return "查看个人资料"
    if raw.startswith("我的"):
        return f"查看{raw}"
    if root in ("slot", "ticket") or any(t in raw for t in ("预约", "借阅", "申请", "挂号")):
        return ensure_verb_prefix(raw, default_verb="进行")
    if root in _BIZ_L1_TEMPLATE and root not in ("extra", "auth", "user"):
        tpl = _BIZ_L1_TEMPLATE[root]
        if _VERB_PREFIX_RE.match(tpl) or tpl in ("登录注册", "登录系统"):
            # 单叶且叶子比模板更贴菜单时，用叶子动宾
            if len(raw) >= 2 and raw not in tpl:
                return ensure_verb_prefix(
                    raw, default_verb="进行" if root in ("slot", "ticket") else "查看"
                )
            return tpl if _VERB_PREFIX_RE.match(tpl) else ensure_verb_prefix(tpl, default_verb="查看")
    return ensure_verb_prefix(raw, default_verb="查看")


def _ai_flow_phrase(blob: str, *, side: str) -> dict[str, Any] | None:
    """圈名只取用例流程台。菜单名填进台里的 {label}，不另写问答说法。"""
    from app.services.usecase_flows import diagram_phrases

    s = str(blob or "")
    knowledge = "ai_knowledge" in s or "AI知识" in s
    dialog = any(t in s for t in ("ai_assistant", "AI助手", "智能导购", "助手问答"))
    if not knowledge and not dialog:
        return None
    if side != "user" or (knowledge and not dialog):
        kind = "ai_knowledge"
        label = "AI知识库"
    elif "智能导购" in s and "AI助手" not in s and "ai_assistant" not in s:
        kind = "ai_assistant"
        label = "智能导购"
    else:
        kind = "ai_assistant"
        label = "AI助手"
    return diagram_phrases(kind, label=label)


def _ai_usecase_voice(blob: str, *, side: str) -> tuple[str, str, str] | None:
    """AI 问答 / 知识库不是档案。返回 (一级, include, include)，句子来自用例流程台。"""
    ph = _ai_flow_phrase(blob, side=side)
    if not ph:
        return None
    inc = ph.get("includes") or []
    if len(inc) < 2:
        return None
    return (str(ph.get("name") or ""), str(inc[0]), str(inc[1]))


def _semantic_l2_pair(
    *,
    side: str,
    lab_raw: str,
    key: str,
    biz: str,
    schema: dict[str, Any] | None = None,
    archive_noun: str = "",
    menu_label: str = "",
) -> tuple[str, str]:
    """单菜单桶的两个 include。短句只读用例流程台 beats。"""
    blob = f"{lab_raw}|{key}|{biz}"
    voice = _ai_usecase_voice(blob, side=side)
    if voice:
        return voice[1], voice[2]
    from app.bake.schema.usecase_descriptions import _case_kind, _reservation_stem, _ticket_stem
    from app.services.usecase_flows import diagram_phrases

    kind = _case_kind(key, "user" if side == "user" else "admin") if key else ""
    shown = (menu_label or lab_raw or "功能").strip()
    ph = diagram_phrases(
        kind or "open",
        label=shown,
        entity=archive_noun or _noun_stem(shown),
        ticket_stem=_ticket_stem(shown),
        reserve_stem=_reservation_stem(schema or {}, shown),
        schema=schema,
    )
    if ph and len(ph.get("includes") or []) >= 2:
        a, b = ph["includes"][0], ph["includes"][1]
        if a and b and a != b:
            return a, b
    opened = diagram_phrases("open", label=shown, entity=shown)
    if opened and len(opened.get("includes") or []) >= 2:
        return opened["includes"][0], opened["includes"][1]
    return shown, shown


def _mint_distinct_l2(l1_label: str, used: set[str]) -> str:
    stem = _noun_stem(l1_label)
    s = str(l1_label or "")
    preferred: tuple[str, ...] = ()
    if "登录" in s and "注册" not in s:
        preferred = ("提交登录信息", "填写账号密码")
    elif "注册" in s:
        preferred = ("填写注册信息", "提交注册申请")
    for cand in preferred + (
        f"查看{stem}详情",
        f"浏览{stem}列表",
        f"编辑{stem}信息",
        f"提交{stem}",
        f"办理{stem}",
        f"管理{stem}",
    ):
        lab = cand if _VERB_PREFIX_RE.match(cand) else ensure_verb_prefix(cand, default_verb="查看")
        if lab not in used and lab != l1_label:
            return lab
    return ensure_verb_prefix(f"{stem}补充", default_verb="查看")


def expand_manage_operation(label: str) -> list[str]:
    """叶子终洗：打开删掉；管理后再带动词则去掉管理；新增或编辑拆成添加和修改；保存并进修改。

    以「管理」开头且流程台已定名的圈名保持不动。光杆「管理＋名词」不在这里拆，交给带流程台原文的调用方。
    """
    s = re.sub(r"\s+", "", str(label or ""))
    if not s:
        return []
    from app.services.usecase_flows import flow_named_leaves

    if s.startswith("管理") and s in flow_named_leaves():
        return [s]
    if s.startswith("打开"):
        return []
    for verb in ("新建", "发布", "添加", "修改", "删除", "查看", "发送"):
        if s.startswith("管理" + verb):
            return [s[len("管理") :]]
    if s.startswith("新增或编辑"):
        noun = s[len("新增或编辑") :]
        return [f"添加{noun}", f"修改{noun}"]
    if s.startswith("保存"):
        return [s]
    if s.startswith("查询"):
        noun = s[len("查询") :]
        return [f"查看{noun}"] if noun else ["查看"]
    return [s]


def settle_operation_leaves(raws: list[Any]) -> list[str]:
    """叶子终洗的列表版：逐条展开，已有「修改」时不再单留「保存」。"""
    out: list[str] = []
    for raw in raws:
        for piece in expand_manage_operation(str(raw)):
            if piece and piece not in out:
                out.append(piece)
    if any(p.startswith("修改") for p in out):
        out = [p for p in out if not p.startswith("保存")]
    return out


def _flow_leaf_labels(menu_keys: list[Any] | None, noun: str) -> list[str]:
    """已有流程台的短圈名。未知菜单不猜。"""
    keys = [str(k or "").strip() for k in (menu_keys or []) if str(k or "").strip()]
    if not keys:
        return []
    try:
        from app.bake.schema.usecase_descriptions import _case_kind
        from app.services.usecase_flows import diagram_phrases
    except Exception:  # noqa: BLE001
        return []
    key = keys[0]
    kind = ""
    for side in ("admin", "user"):
        got = _case_kind(key, side)
        if got and got != "open":
            kind = got
            break
    if not kind:
        return []
    shown = str(noun or "").strip()
    ph = diagram_phrases(kind, label=shown, entity=shown)
    if not isinstance(ph, dict):
        return []
    raws = [str(x) for x in (ph.get("includes") or []) if str(x).strip()]
    leaves = settle_operation_leaves(raws)
    try:
        from app.bake.schema.module_figure_tree import _retarget_users_ops_for_merchant
    except Exception:  # noqa: BLE001
        return leaves
    return _retarget_users_ops_for_merchant(shown, key, leaves)


_GENERIC_TICKET_LEAVES = frozenset({"查看待办列表", "办理待办"})
_PARENT_VERBS = ("下架", "审批", "审核", "回复", "仲裁", "退票", "发布", "上架", "核销")


def leaf_echoes_parent(leaf: str, parent: str) -> bool:
    """「查看／管理 + 父级名」是空叶子。功能图与用例图共用这一条。"""
    d = str(leaf or "").strip()
    name = str(parent or "").strip()
    if not d or not name:
        return False
    if d in (name, f"查看{name}", f"管理{name}"):
        return True
    stem = name[:-2] if name.endswith("管理") else name
    return bool(stem) and d in (f"查看{stem}", f"管理{stem}", f"查看{stem}管理")


def _business_object(parent: str) -> str:
    """从一级口号里取出业务对象。口号修饰剥掉，动作尾剥掉，不把整句模块名粘进叶子。"""
    from app.bake.schema.module_figure_match import _LEAF_HEAD_NOISE

    s = _noun_stem(parent)
    decor = tuple(_LEAF_HEAD_NOISE) + (
        "最高",
        "强制",
        "双向",
        "双维度",
        "双维",
        "多维",
        "实时",
        "在线",
        "模拟",
        "违规",
        "动态",
    )
    tails = _PARENT_VERBS + (
        "处理",
        "维护",
        "管控",
        "监管",
        "监督",
        "监控",
        "跟踪",
        "统计",
        "浏览",
        "检索",
        "筛选",
        "查看",
        "咨询",
        "接待",
        "申请",
        "互动",
        "预警",
        "图表",
        "详情",
        "信息",
        "提报",
        "商品",
    )
    for _ in range(8):
        hit = False
        for noise in sorted(decor, key=len, reverse=True):
            if noise and noise in s and len(s) - len(noise) >= 2:
                s = s.replace(noise, "", 1)
                hit = True
                break
        if hit:
            continue
        for tail in sorted(tails, key=len, reverse=True):
            if tail and s.endswith(tail) and len(s) - len(tail) >= 2:
                s = s[: -len(tail)]
                hit = True
                break
        if not hit:
            break
    s = s.strip("的与和及")
    return s or _noun_stem(parent)


def _content_leaf(parent: str, used: set[str]) -> str:
    """叶子写父级的业务对象，不写待办壳，也不写「查看＋父级全名」。"""
    stem = _business_object(parent)
    honest = honest_shop_promo_material_text(parent)
    if honest in ("活动内容", "活动价窗口"):
        # 开题写审批/提报，交付只有活动内容或活动价窗口。
        stem = honest
        verb = ""
    else:
        verb = next((v for v in _PARENT_VERBS if v in str(parent or "")), "")
    parent_s = str(parent or "").strip()
    candidates = []
    # 购物车的下一步已是结算。空叶子「查看购物车」写成加入，不再铸「查看购物车详情」。
    if "购物车" in parent_s:
        candidates.append("加入购物车")
    if parent_s == "支付" or (stem == "支付" and "票" not in parent_s):
        candidates.append("进行支付")
    if verb and stem and verb not in stem:
        candidates.append(f"{verb}{stem}")
    if stem:
        candidates.extend((f"查看{stem}详情", f"办理{stem}", f"浏览{stem}列表"))
    for lab in candidates:
        if (
            lab
            and lab not in used
            and lab != parent
            and lab not in (f"查看{parent_s}", f"浏览{parent_s}")
            and not ("购物车" in parent_s and lab == "查看购物车详情")
            and not leaf_echoes_parent(lab, parent)
            and lab not in _GENERIC_TICKET_LEAVES
        ):
            return lab
    return _mint_distinct_l2(parent, used)


def _view_copies_parent(leaf: str, parent: str) -> bool:
    """叶子把父级整句再念一遍。长短模块名同一条。光杆「管理＋名词」不在这里改。"""
    d = str(leaf or "").strip()
    name = str(parent or "").strip()
    if not d or not name:
        return False
    if d in (f"查看{name}", f"浏览{name}"):
        return True
    if name.endswith("管理") and d == f"查看{name[:-2]}管理":
        return True
    return False


def bind_leaf_to_parent(leaf: str, parent: str, used: set[str] | None = None) -> str:
    """待办壳、或「查看＋父级全名」，改写成父级业务上的动宾。"""
    lab = str(leaf or "").strip()
    parent_s = str(parent or "").strip()
    taken = set(used or ())
    taken.add(parent_s)
    if not lab:
        return lab
    if lab in _GENERIC_TICKET_LEAVES or _view_copies_parent(lab, parent_s):
        return _content_leaf(parent_s, taken)
    return lab


def unbind_shared_leaves(level1: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """同一张图里，一个叶子名只属于一个一级。"""
    seen: dict[str, str] = {}
    for l1 in level1:
        if not isinstance(l1, dict):
            continue
        parent = str(l1.get("label") or "").strip()
        used = {parent}
        kids = [k for k in (l1.get("includes") or []) if isinstance(k, dict)]
        for kid in kids:
            used.add(str(kid.get("label") or "").strip())
        for kid in kids:
            lab = str(kid.get("label") or "").strip()
            if not lab:
                continue
            prev = seen.get(lab)
            if prev and prev != parent:
                lab = _content_leaf(parent, used)
                kid["label"] = lab
            seen[lab] = parent
            used.add(lab)
    return level1


def _finalize_includes(l1_label: str, kids: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """禁止 L2 与 L1 同名、禁止桶内 L2 互撞；必要时改写标签（不改 menu_keys）。"""
    used: set[str] = {str(l1_label or "").strip()}
    out: list[dict[str, Any]] = []
    expanded: list[dict[str, Any]] = []
    for kid in kids:
        if not isinstance(kid, dict):
            continue
        lab0 = str(kid.get("label") or "").strip()
        pieces = expand_manage_operation(lab0)
        if (
            len(pieces) == 1
            and pieces[0].startswith("管理")
            and not pieces[0].startswith("管理评价")
            and pieces[0] == lab0
        ):
            noun = lab0[2:] if lab0.startswith("管理") else lab0
            flowed = _flow_leaf_labels(kid.get("menu_keys"), noun)
            if flowed:
                pieces = flowed
        for piece in pieces:
            row = dict(kid)
            row["label"] = piece
            expanded.append(row)
    for kid in expanded:
        row = dict(kid)
        lab = str(row.get("label") or "").strip()
        nounish = _as_view_if_noun_phrase(lab)
        if nounish:
            lab = nounish
        if not lab or lab in used:
            lab = _mint_distinct_l2(l1_label, used)
        lab = bind_leaf_to_parent(lab, l1_label, used)
        if not _VERB_PREFIX_RE.match(lab):
            lab = ensure_verb_prefix(lab, default_verb="查看")
        if lab in _GENERIC_TICKET_LEAVES or _view_copies_parent(lab, l1_label):
            lab = _content_leaf(l1_label, used)
        if lab in used or lab == l1_label:
            lab = _mint_distinct_l2(l1_label, used)
        lab = _polish_usecase_label(lab)
        if _label_has_hollow_fluff(lab):
            lab = _mint_distinct_l2(l1_label, used)
        if not lab or lab in used or lab == l1_label:
            lab = _mint_distinct_l2(l1_label, used)
        # 仅拦近义「…详情」对撞（互动评价详情 vs 评价详情）；列表/发表同干不重铸
        if lab.endswith("详情"):
            stem_now = _noun_stem(lab)
            if any(
                u.endswith("详情") and _noun_stem(u) == stem_now and u != lab
                for u in used
                if u != l1_label
            ):
                lab = _mint_distinct_l2(l1_label, used)
        row["label"] = lab
        used.add(lab)
        out.append(row)
    return out


def _purpose_clause(lab: str) -> str:
    """一级用例的目的短句（接在「可通过「L1」」之后，不再写空壳「完成相关操作」）。"""
    s = str(lab or "").strip()
    if s in ("登录注册",) or ("登录" in s and "注册" in s):
        return "完成身份认证"
    if s in ("登录系统", "进行登录", "登录") or (s.endswith("登录") and "注册" not in s):
        return "完成系统登录"
    if "注册" in s and "登录" not in s:
        return "完成账号注册"
    if s.startswith("进入"):
        return "进入系统开展后续管理"
    if any(t in s for t in ("个人", "资料", "中心", "店铺")):
        return "维护账号与资料信息"
    ph = _ai_flow_phrase(s, side="admin" if ("AI知识" in s and "AI助手" not in s) else "user")
    if ph and ph.get("summary"):
        return str(ph["summary"])
    if s.startswith("管理") or s.startswith("办理"):
        stem = _noun_stem(s)
        return f"完成{stem}管理"
    if any(t in s for t in ("图书", "馆藏")) and any(t in s for t in ("检索", "查询", "浏览")):
        return "查询馆藏信息"
    if any(t in s for t in ("检索", "查询", "浏览")) and not any(
        t in s for t in ("公告", "个人", "资料")
    ):
        return "查询业务资料"
    if "借阅" in s:
        return "办理借阅业务"
    if any(t in s for t in ("预约", "挂号", "申请")):
        return "办理相关业务"
    if any(t in s for t in ("公告", "资讯", "通知")):
        return "了解最新通知"
    if any(t in s for t in ("订单", "购物车", "支付")):
        return "完成交易相关操作"
    if any(t in s for t in ("评价", "留言", "收藏")):
        return "完成互动反馈"
    if "选择" in s or "选医" in s:
        return "选择业务对象"
    if any(t in s for t in ("数据", "分析", "统计")):
        return "查看经营数据"
    stem = _noun_stem(s)
    return f"完成{stem}相关业务"


def _join_usecase_quotes(names: list[str]) -> str:
    """「A」与「B」；三项及以上用顿号，末项用与。"""
    cleaned = [str(n).strip() for n in names if str(n).strip()]
    if not cleaned:
        return ""
    if len(cleaned) == 1:
        return f"「{cleaned[0]}」"
    if len(cleaned) == 2:
        return f"「{cleaned[0]}」与「{cleaned[1]}」"
    head = "、".join(f"「{n}」" for n in cleaned[:-1])
    return f"{head}与「{cleaned[-1]}」"


def _split_buckets(
    buckets: list[tuple[str, list[dict[str, Any]]]],
    *,
    target: int,
    side: str,
) -> list[tuple[str, list[dict[str, Any]]]]:
    cur = list(buckets)
    guard = 0
    verbs = _SPLIT_STAGE_VERBS_ADMIN if side == "admin" else _SPLIT_STAGE_VERBS_USER
    while len(cur) < target and guard < 60:
        guard += 1
        # 0) 用户端把认证拆成登录 / 注册两个一级
        auth_idxs = [i for i, (biz, _) in enumerate(cur) if biz == "auth"]
        if auth_idxs and side == "user":
            i = auth_idxs[0]
            cur[i] = (
                "auth:login",
                [{"key": "", "label": "登录", "biz": "auth", "_auth_part": "login"}],
            )
            cur.insert(
                i + 1,
                (
                    "auth:register",
                    [{"key": "", "label": "注册", "biz": "auth", "_auth_part": "register"}],
                ),
            )
            continue
        if auth_idxs and side == "admin" and len(cur) < target:
            i = auth_idxs[0]
            cur[i] = (
                "auth:login",
                [{"key": "", "label": "登录", "biz": "auth", "_auth_part": "login"}],
            )
            cur.insert(
                i + 1,
                (
                    "auth:enter",
                    [{"key": "", "label": "进入系统", "biz": "auth", "_auth_part": "enter"}],
                ),
            )
            continue

        # 1) 拆多叶桶
        multi = [
            (i, len(items))
            for i, (biz, items) in enumerate(cur)
            if not str(biz).startswith("auth") and len(items) > 1
        ]
        if multi:
            i, _ = max(multi, key=lambda x: x[1])
            biz, items = cur[i]
            leaf = items[-1]
            cur[i] = (biz, items[:-1])
            cur.insert(i + 1, (f"leaf:{leaf['key']}", [leaf]))
            continue

        # 2) 单叶按阶段动词拆（同源 menu key，不发明功能）
        stageable = [
            i
            for i, (biz, items) in enumerate(cur)
            if not str(biz).startswith("auth")
            and len(items) == 1
            and int(items[0].get("_stage") or 0) < len(verbs) - 1
        ]
        if not stageable:
            break
        i = stageable[0]
        biz, items = cur[i]
        it = dict(items[0])
        stage = int(it.get("_stage") or 0)
        left = {**it, "_split": "stage", "_stage": stage, "_verb": verbs[stage]}
        right = {
            **it,
            "_split": "stage",
            "_stage": stage + 1,
            "_verb": verbs[stage + 1],
        }
        cur[i] = (f"{biz}:s{stage}", [left])
        cur.insert(i + 1, (f"{biz}:s{stage+1}", [right]))
    return cur


def _normalize_l1_buckets(
    buckets: list[tuple[str, list[dict[str, Any]]]],
    *,
    side: str,
    style: dict[str, Any] | None = None,
) -> list[tuple[str, list[dict[str, Any]]]]:
    """菜单回落：一级个数落在 [min,max]；已在区间内则不硬凑 preferred。"""
    mn, mx, pref = l1_count_bounds(style)
    cur = list(buckets)
    if len(cur) > mx:
        cur = _merge_buckets(cur, target=mx)
    if len(cur) < mn:
        cur = _split_buckets(cur, target=mn, side=side)
    # 仍少于 min：再朝 preferred 拆（可读性）
    if len(cur) < mn:
        cur = _split_buckets(cur, target=pref, side=side)
    if not (mn <= len(cur) <= mx):
        raise ValueError(
            f"usecase:{side}: 一级用例个数须在 {mn}–{mx}（当前 {len(cur)}）"
        )
    return cur


def _normalize_five(
    buckets: list[tuple[str, list[dict[str, Any]]]],
    *,
    side: str,
) -> list[tuple[str, list[dict[str, Any]]]]:
    """兼容旧名：等价于 _normalize_l1_buckets。"""
    return _normalize_l1_buckets(buckets, side=side)


def _build_l2_for_bucket(
    biz: str,
    items: list[dict[str, Any]],
    *,
    side: str,
    l1_id: str,
    schema: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    includes: list[dict[str, Any]] = []

    # 认证拆分后的一级：L2 须与 L1 异名（L1 多为「进行登录/进行注册」）
    if items and items[0].get("_auth_part"):
        part = str(items[0].get("_auth_part") or "")
        label_map = {
            "login": "提交登录信息",
            "register": "填写注册信息",
            "enter": "进入管理系统",
        }
        includes.append(
            {
                "id": f"{l1_id}:{part or 'auth'}",
                "label": label_map.get(part, "提交登录信息"),
                "relation": "include",
                "menu_keys": [],
                "source": "auth",
            }
        )
        return includes

    if biz == "auth" or (items and items[0].get("biz") == "auth" and not items[0].get("_auth_part")):
        if side == "user":
            includes.append(
                {
                    "id": f"{l1_id}:login",
                    "label": "登录",
                    "relation": "include",
                    "menu_keys": [],
                    "source": "auth",
                }
            )
            includes.append(
                {
                    "id": f"{l1_id}:register",
                    "label": "注册",
                    "relation": "include",
                    "menu_keys": [],
                    "source": "auth",
                }
            )
        else:
            includes.append(
                {
                    "id": f"{l1_id}:login",
                    "label": "登录",
                    "relation": "include",
                    "menu_keys": [],
                    "source": "auth",
                }
            )
        return includes

    # 拆分叶：用 _verb（单独占一级时允许仅 1 个 include，禁止再挂空壳「确认」）
    if len(items) == 1 and items[0].get("_split"):
        it = items[0]
        verb = str(it.get("_verb") or "查看")
        raw_lab = str(it.get("label") or "功能")
        lab = ensure_verb_prefix(raw_lab, default_verb=verb)
        rel = "extend" if _is_extend(str(it.get("key") or ""), str(it.get("label") or ""), side=side) else "include"
        includes.append(
            {
                "id": f"{l1_id}:0",
                "label": lab,
                "relation": rel,
                "menu_keys": [str(it["key"])] if it.get("key") else [],
                "source": f"menu:{side}",
            }
        )
        return includes

    if not items:
        raise ValueError(f"usecase: 空桶 {biz}")

    # 单菜单桶：一对有语义的 include，禁止「查看X + 确认X」
    if len(items) == 1:
        it = items[0]
        key = str(it.get("key") or "")
        lab_raw = str(it.get("label") or key or "功能")
        a, b = _semantic_l2_pair(
            side=side, lab_raw=lab_raw, key=key, biz=biz, schema=schema, menu_label=lab_raw
        )
        includes.append(
            {
                "id": f"{l1_id}:0",
                "label": a,
                "relation": "include",
                "menu_keys": [key] if key else [],
                "source": f"menu:{side}",
            }
        )
        includes.append(
            {
                "id": f"{l1_id}:1",
                "label": b,
                "relation": "include",
                "menu_keys": [key] if key else [],
                "source": f"menu:{side}",
            }
        )
        if _should_attach_pay_extend(side=side, items=items):
            includes.append(
                {
                    "id": f"{l1_id}:pay",
                    "label": "进行支付",
                    "relation": "extend",
                    "menu_keys": [key] if key else [],
                    "source": f"menu:{side}",
                }
            )
        return includes

    for idx, it in enumerate(items):
        key = str(it.get("key") or "")
        lab_raw = str(it.get("label") or key or "功能")
        default_verb = "管理" if side == "admin" else "查看"
        voice = _ai_usecase_voice(f"{lab_raw}|{key}", side=side)
        lab = voice[0] if voice else ensure_verb_prefix(lab_raw, default_verb=default_verb)
        rel = "extend" if _is_extend(key, lab_raw, side=side) else "include"
        includes.append(
            {
                "id": f"{l1_id}:{idx}",
                "label": lab,
                "relation": rel,
                "menu_keys": [key] if key else [],
                "source": f"menu:{side}",
            }
        )

    if _should_attach_pay_extend(side=side, items=items) and not any(
        x.get("label") == "进行支付" for x in includes
    ):
        keys = [str(x.get("key") or "") for x in items if x.get("key")]
        includes.append(
            {
                "id": f"{l1_id}:pay",
                "label": "进行支付",
                "relation": "extend",
                "menu_keys": keys[:1],
                "source": f"menu:{side}",
            }
        )

    if not includes:
        raise ValueError(f"usecase: L1 {biz} 无二级用例")
    return includes


def _description_paragraph(actor: str, level1: list[dict[str, Any]]) -> str:
    """客户要求：段落形式；序号与一级个数严格一致；引用图上真实 L1/L2 名。"""
    parts: list[str] = []
    for i, uc in enumerate(level1, start=1):
        lab = str(uc.get("label") or "")
        kids = [k for k in (uc.get("includes") or []) if isinstance(k, dict)]
        includes = [k for k in kids if k.get("relation") == "include"]
        extends = [k for k in kids if k.get("relation") == "extend"]
        purpose = _purpose_clause(lab)
        bit = f"（{i}）{actor}可通过「{lab}」{purpose}"
        if includes:
            names = [str(k.get("label") or "") for k in includes]
            bit += f"，其中包含{_join_usecase_quotes(names)}"
        if extends:
            enames = [str(k.get("label") or "") for k in extends]
            bit += f"，并可扩展{_join_usecase_quotes(enames)}"
        bit += "。"
        parts.append(bit)
    from app.bake.schema.zh_copy import squeeze_cjk_alnum_spaces

    return squeeze_cjk_alnum_spaces("".join(parts))


def _strip_module_word(name: str) -> str:
    lab = re.sub(r"\s+", "", str(name or "").strip())
    for suf in ("功能模块", "模块"):
        if lab.endswith(suf) and len(lab) > len(suf):
            lab = lab[: -len(suf)]
    lab = _scrub_usecase_noun(lab) or lab
    return lab.strip("的之") or str(name or "").strip()


