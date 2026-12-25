"""功能图·洗名字并对上菜单。

收成整棵树在 module_figure_tree。
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from app.bake.schema.module_materials import (
    DEFAULT_MODULE_LAYOUT,
    _ALIGNED_LEAF_NOTE,
    _BIZ_CORES,
    _COMPOUND_SPLIT,
    _IDENTITY_SECTION_RE,
    _LABEL_NOISE,
    _MATERIAL_WEAK_NOTE,
    _SCHEMA_LEAF_NOTE,
    _SKIP_MENU_KEYS,
    _biz_id_for_item,
    _display_module_name,
    _identity_label_from_slot,
    _is_leaked_section_module_label,
    _is_prose_module_label,
    _menu_label,
    _menu_nodes,
    _menus_for_thesis_modules,
    _module_stem,
    _node,
    _read_json,
    _same_function_name,
    compound_task_needs_two_boxes,
    function_list_links_for_merge,
    load_module_label_patch,
    looks_latin,
    normalize_module_layout,
    resolve_material_function_sections,
)

_LEAF_GATE_MAX_LEN = 8

# ── 身份词唯一真源（打分 / 剥前缀 / 用例合并分桶都从这里取）──
# 改词表只改此处；子集保持与历史行为一致，避免剥前缀/合并误伤。
_IDENTITY_USER_TOKENS: tuple[str, ...] = (
    "用户",
    "买家",
    "读者",
    "学生",
    "住客",
    "顾客",
    "会员",
    "患者",
)
_IDENTITY_ADMIN_TOKENS: tuple[str, ...] = (
    "管理员",
    "平台",
    "总管",
    "馆长",
    "主管",
)
# 岗位词误挂 admin 时豁免扣分的职称（历史不含「平台」单字豁免）
_IDENTITY_ADMIN_TITLE_TOKENS: tuple[str, ...] = tuple(
    t for t in _IDENTITY_ADMIN_TOKENS if t != "平台"
)
_IDENTITY_STAFF_TOKENS: tuple[str, ...] = (
    "商家",
    "商户",
    "店家",
    "馆员",
    "骑手",
    "店员",
    "前台",
    "楼管",
    "主办方",
)
# 挂 user/admin 槽时扣分用（历史不含店员/前台/楼管）
_IDENTITY_STAFF_BLOCK_ADMIN: tuple[str, ...] = (
    "商家",
    "商户",
    "店家",
    "馆员",
    "骑手",
    "主办方",
)
# 叶子可剥前缀（历史集合；店铺仅剥前缀用）
_ROLE_STRIP_USER: tuple[str, ...] = ("用户", "买家", "顾客", "会员")
_ROLE_STRIP_STAFF: tuple[str, ...] = ("商家", "商户", "店家", "店铺")
_ROLE_STRIP_STAFF_DETECT: tuple[str, ...] = ("商家", "商户", "店家")
# 用例一级合并跨桶标记（历史仅「用户」/「商家|商户」）
_MERGE_MARK_USER: tuple[str, ...] = ("用户",)
_MERGE_MARK_STAFF: tuple[str, ...] = ("商家", "商户")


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
    """开题模块名/细节 → 交付 menu key；无命中则该模块不进按身份图。

    先泛化：同功能名 / 共享词干对上菜单**实际 label**（不堆异名词表）。
    """
    blob = text or ""
    hits: list[str] = []
    for it in menu_items:
        lab = str(it.get("label") or "")
        key = str(it.get("key") or "")
        if not key:
            continue
        if lab and (
            _same_function_name(blob, lab)
            or _labels_share_cover_stem(blob, lab, min_len=2)
        ):
            hits.append(key)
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
            t in blob
            for t in ("商品", "农产品", "档案", "视频", "文章", "曲目", "图书", "场次", "座位")
        ):
            hits.append(key)
        elif key == "profile" and any(t in blob for t in ("个人", "资料", "中心")):
            hits.append(key)
        elif key == "addresses" and "地址" in blob:
            hits.append(key)
        elif key == "favorites" and "收藏" in blob:
            hits.append(key)
        elif key == "category" and any(t in blob for t in ("分类", "类别")):
            hits.append(key)
        elif key == "users" and "用户" in blob:
            # 「商家/主办方管理」仅多商家宿主绑定，不在此冒充用户菜单已覆盖
            hits.append(key)
        elif key == "dm" and any(t in blob for t in ("客服", "私信", "在线沟通")):
            hits.append(key)
        elif key in ("order_reviews",) and "评价" in blob:
            hits.append(key)
        elif key in ("orders", "my_orders") and any(
            t in blob for t in ("售后", "退货", "退票")
        ):
            # 交易域售后/退票挂订单；勿与单据域「售后工单」抢 ticket
            hits.append(key)
        elif key.startswith("ticket") and any(
            t in blob for t in ("报修", "工单", "审批")
        ):
            hits.append(key)
        elif key.startswith("ticket") and "售后" in blob:
            # 纯「售后」且本侧无订单菜单 → 单据域售后工单
            has_orders = any(
                str(it.get("key") or "").strip() in ("orders", "my_orders")
                for it in menu_items
            )
            if not has_orders:
                hits.append(key)
        elif key.startswith("ticket") and "申请" in blob and "售后" not in blob:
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
        elif key == "dashboard" and any(
            t in blob for t in ("数据分析", "数据统计", "工作台", "统计汇总", "可视化")
        ):
            hits.append(key)
        elif key == "home" and any(t in blob for t in ("首页", "门户首页", "网站首页")):
            hits.append(key)
    out: list[str] = []
    seen: set[str] = set()
    for k in hits:
        if k not in seen:
            seen.add(k)
            out.append(k)
    pref = _preferred_menu_key(blob, out)
    if pref and pref in out and pref != out[0]:
        out.remove(pref)
        out.insert(0, pref)
    return out


def _preferred_menu_key(blob: str, keys: list[str]) -> str:
    """多菜单同时命中时，分类/轮播/评价/售后优先于商品、订单、公告。"""
    if not keys:
        return ""
    have = set(keys)

    def pick(*cands: str) -> str:
        for c in cands:
            if c in have:
                return c
        return ""

    if any(t in blob for t in ("座位", "场次")) and not any(
        t in blob for t in ("分类", "类别")
    ):
        hit = pick("archive", "my_archive")
        if hit:
            return hit
    if any(t in blob for t in ("分类", "类别")):
        hit = pick("category")
        if hit:
            return hit
    if any(t in blob for t in ("轮播", "广告位", "广告")):
        hit = pick("banners")
        if hit:
            return hit
    if "评价" in blob:
        hit = pick("order_reviews")
        if hit:
            return hit
    tickets = [k for k in keys if str(k).startswith("ticket")]
    if tickets and any(t in blob for t in ("售后", "退货", "退票", "工单")):
        return tickets[0]
    return keys[0]


def _impl_side_menu_items(
    schema: dict[str, Any] | None, side: str
) -> list[dict[str, Any]]:
    """系统实现绑 path：本侧菜单 + 顶栏 chrome（dashboard/home/profile）。

    功能图叶子仍走 `_SKIP_MENU_KEYS`；此处只给 `_menu_keys_for_module_text` 候选，
    不另开第二套中文→key 词表。
    """
    from app.bake.menu_routes import menu_path_for_key

    menus = schema.get("menus") if isinstance(schema, dict) else None
    side_n = str(side or "").strip().lower() or "user"
    raw: list[Any] = []
    if isinstance(menus, dict):
        if side_n in ("staff", "special"):
            raw = list(menus.get("staff") or []) or list(menus.get("admin") or [])
        elif side_n == "admin":
            raw = list(menus.get("admin") or [])
        else:
            raw = list(menus.get("user") or [])
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        key = str(item.get("key") or "").strip()
        if not key or key in seen:
            continue
        seen.add(key)
        out.append(item)
    # 顶栏/工作台常不进侧栏叶子：补候选，匹配仍走 `_menu_keys_for_module_text`
    chrome: list[tuple[str, str]] = []
    if side_n in ("admin", "staff", "special"):
        chrome.extend((("dashboard", "工作台"), ("profile", "个人资料")))
    else:
        chrome.extend((("home", "首页"), ("profile", "个人中心")))
    for key, lab in chrome:
        if key in seen:
            continue
        if not menu_path_for_key(side_n, key):
            continue
        seen.add(key)
        out.append({"key": key, "label": lab})
    return out


def _impl_host_menu_key(
    name: str,
    side: str,
    *,
    items: list[dict[str, Any]],
    schema: dict[str, Any] | None = None,
) -> tuple[str, str]:
    """材料独立框、交付无专页：挂已有宿主菜单。（menu_key, host_label）

    与功能图「支付并进购物车细节」同口径；此处只解决采图 path，不复制 chrome 词表。
    售后/商家：按域族分流——交易挂订单；单据挂工单；多商家挂用户页商家页签。
    """
    from app.bake.menu_routes import menu_path_for_key

    blob = str(name or "").strip()
    side_n = str(side or "").strip().lower() or "user"
    if not blob:
        return "", ""
    available = {
        str(it.get("key") or "").strip() for it in items if str(it.get("key") or "").strip()
    }
    label_of = {
        str(it.get("key") or "").strip(): str(it.get("label") or it.get("title") or "").strip()
        for it in items
        if str(it.get("key") or "").strip()
    }
    sch = schema if isinstance(schema, dict) else {}
    caps = {
        str(c).strip()
        for c in (sch.get("capabilities") or [])
        if str(c).strip()
    }
    domain = str(sch.get("domain") or "").strip().upper()
    trade_aftersale = domain in ("DOM-SHOP", "DOM-FOOD", "DOM-CINEMA") or (
        "order_lines" in caps and "ticket_flow" not in caps
    )

    def pick(key: str, fallback_lab: str) -> tuple[str, str]:
        """有菜单项，或路由表有 path（支付/购物车等壳页）。"""
        if key not in available and not menu_path_for_key(side_n, key):
            return "", ""
        return key, label_of.get(key) or fallback_lab

    def pick_menu(key: str, fallback_lab: str) -> tuple[str, str]:
        """须本侧菜单已挂该 key，禁止只凭路由表冒充已交付。"""
        if key not in available:
            return "", ""
        return key, label_of.get(key) or fallback_lab

    def has_ticket_menus() -> bool:
        return any(
            k.startswith("ticket") or k in ("my_tickets", "peer_tickets") for k in available
        )

    # 与 align「支付→并进购物车」同一判断入口
    if side_n == "user" and "支付" in blob and "购物车" not in blob and "订单" not in blob:
        hit = pick("cart", "购物车")
        if hit[0]:
            return hit
        return pick("my_orders", "我的订单")
    if side_n == "user" and any(t in blob for t in ("申请售后", "售后申请", "申请退票")):
        if not has_ticket_menus():
            hit = pick_menu("my_orders", "我的订单")
            if hit[0]:
                return hit
            return pick("my_orders", "我的订单")
    # 管理/岗位：售后·退货·退票 → 订单；工单/报修腔或无订单 → 工单
    if side_n in ("admin", "staff", "special") and any(
        t in blob for t in ("售后", "退货", "退票")
    ):
        ticketish = any(t in blob for t in ("工单", "报修"))
        has_orders = "orders" in available
        # 单据域工单腔，或无交易订单：挂 ticket
        prefer_ticket = has_ticket_menus() and (
            ticketish or not has_orders or (not trade_aftersale and "order_lines" not in caps)
        )
        if prefer_ticket:
            for k, lab in (
                ("ticket_pending", "待办工单"),
                ("ticket_records", "工单记录"),
                ("my_tickets", "我的工单"),
            ):
                hit = pick_menu(k, lab)
                if hit[0]:
                    return hit
        if has_orders and not ticketish:
            hit = pick_menu("orders", "订单管理")
            if hit[0]:
                return hit
    # 管理端：多商家/多主办方「商家管理」→ 用户管理页（页签深链另拼）
    if side_n == "admin" and any(
        t in blob
        for t in ("商家管理", "商户管理", "主办方商家管理", "主办方管理")
    ):
        if sch.get("shopMarketplace"):
            hit = pick_menu("users", "用户管理")
            if hit[0]:
                host = "主办方商家管理" if "主办方" in blob else "商家管理"
                return hit[0], host
    return "", ""


def resolve_impl_capture_binding(
    *,
    name: str,
    side: str,
    menu_key: str = "",
    schema: dict[str, Any] | None = None,
) -> dict[str, str]:
    """系统实现图位 → 可采 path。

    已有 key → `_menu_keys_for_module_text`（含 chrome 候选）→ 宿主回落；
    仍无 → 空 path（没交付，标无页面）。
    """
    from app.bake.menu_routes import menu_path_for_key

    side_n = str(side or "").strip().lower() or "user"
    name_n = str(name or "").strip()
    mkey = str(menu_key or "").strip()
    host_label = ""
    bind_kind = "exact" if mkey else ""

    items = _impl_side_menu_items(schema, side_n)

    if not mkey and items:
        hits = _menu_keys_for_module_text(name_n, items)
        if hits:
            mkey = str(hits[0] or "").strip()
            bind_kind = "menu"
            matched_lab = ""
            for it in items:
                if str(it.get("key") or "").strip() == mkey:
                    matched_lab = str(it.get("label") or it.get("title") or "").strip()
                    break
            # 售后→订单、商家→用户：菜单命中但是宿主页，正文写「在××页面完成」
            if mkey == "users" and any(
                t in name_n for t in ("商家", "商户", "主办方")
            ):
                host_label = (
                    "主办方商家管理" if "主办方" in name_n else "商家管理"
                )
                bind_kind = "host"
            elif matched_lab and not (
                _same_function_name(name_n, matched_lab)
                or _labels_share_cover_stem(name_n, matched_lab, min_len=2)
            ):
                host_label = matched_lab
                bind_kind = "host"

    if not mkey:
        mkey, host_label = _impl_host_menu_key(
            name_n, side_n, items=items, schema=schema
        )
        if mkey:
            bind_kind = "host"

    path = menu_path_for_key(side_n, mkey) if mkey else ""
    if mkey and not path:
        mkey, host_label, bind_kind, path = "", "", "", ""

    if bind_kind == "host" and not host_label:
        for it in items:
            if str(it.get("key") or "").strip() == mkey:
                host_label = str(it.get("label") or it.get("title") or "").strip()
                break

    # 多商家：采图落到用户管理「商家/主办方」页签
    sch = schema if isinstance(schema, dict) else {}
    if (
        path
        and mkey == "users"
        and side_n == "admin"
        and sch.get("shopMarketplace")
        and any(t in name_n for t in ("商家", "商户", "主办方"))
        and "?" not in path
    ):
        path = f"{path}?scope=merchants"

    return {
        "menu_key": mkey,
        "path": path,
        "host_label": host_label,
        "bind_kind": bind_kind if path else "",
    }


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
    """材料身份段 → 交付 user/admin/staff 槽；未交付岗位不得挂枝。

    身份汉字只认本文件顶部 ``_IDENTITY_*_TOKENS``。
    """
    s = (sec_lab or "").strip()
    if not s:
        return 0
    sc = 0
    rl = (role_lab or "").strip()
    if rl and (rl in s or s in rl):
        sc += 10
    if slot == "user" and any(t in s for t in _IDENTITY_USER_TOKENS):
        sc += 8
    if slot == "admin" and any(t in s for t in _IDENTITY_ADMIN_TOKENS):
        sc += 8
    if slot == "staff" and any(t in s for t in _IDENTITY_STAFF_TOKENS):
        sc += 8
    # 岗位词挂 user/admin 槽打低分，避免误占总管枝
    if slot in ("user", "admin") and any(t in s for t in _IDENTITY_STAFF_BLOCK_ADMIN):
        # 「平台管理员」有职称词则不扣；仅段头像岗位时扣
        if not any(t in s for t in _IDENTITY_ADMIN_TITLE_TOKENS):
            sc -= 20
    if slot == "user" and any(t in s for t in ("管理", "后台")):
        sc -= 6
    if (
        slot == "admin"
        and any(t in s for t in ("用户", "买家", "学生"))
        and "管理" not in s
    ):
        sc -= 6
    return sc


def _delivered_staff_posts(schema: dict[str, Any]) -> list[dict[str, Any]]:
    roles = schema.get("roles") if isinstance(schema.get("roles"), dict) else {}
    posts = roles.get("staff_posts")
    if not isinstance(posts, list):
        return []
    return [p for p in posts if isinstance(p, dict) and p.get("id")]


def _match_staff_post(
    identity: str, schema: dict[str, Any] | None
) -> dict[str, Any] | None:
    """身份段 → 已交付岗位：只走 `_score_identity_section`，禁止旁路汉字词表。"""
    ident = str(identity or "").strip()
    if not ident or not isinstance(schema, dict):
        return None
    roles = schema.get("roles") if isinstance(schema.get("roles"), dict) else {}
    admin_lab = _identity_label_from_slot(roles, "admin")
    sa = _score_identity_section(ident, slot="admin", role_lab=admin_lab)
    best: dict[str, Any] | None = None
    best_sc = 0
    for post in _delivered_staff_posts(schema):
        pl = str(post.get("label") or post.get("id") or "").strip()
        sc = _score_identity_section(ident, slot="staff", role_lab=pl)
        if sc > best_sc:
            best_sc = sc
            best = post
    if best is None or best_sc <= 0 or sa > best_sc:
        return None
    return best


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


def _admin_menu_items(schema: dict[str, Any]) -> list[dict[str, Any]]:
    """平台总管可见管理菜单：非 clerkOnly（对偶 _staff_menu_items 跳过 superOnly）。"""
    admin = (schema.get("menus") or {}).get("admin") or []
    out: list[dict[str, Any]] = []
    for m in admin:
        if not isinstance(m, dict) or not m.get("key"):
            continue
        if m.get("clerkOnly"):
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
    """子节点可剥的角色前缀（最长优先）；父框已写身份则叶子不重复。

    探测/扩展词来自本文件 ``_IDENTITY_*`` / ``_ROLE_STRIP_*``，不另写汉字表。
    """
    lab = (role_lab or "").strip()
    if not lab:
        return []
    cands: list[str] = [lab]
    if lab.startswith("平台") and len(lab) > 2:
        cands.append(lab[2:])
    if any(t in lab for t in _IDENTITY_ADMIN_TITLE_TOKENS):
        cands.append("管理员")
    if any(t in lab for t in _IDENTITY_USER_TOKENS):
        cands.extend(_ROLE_STRIP_USER)
    if any(t in lab for t in _ROLE_STRIP_STAFF_DETECT):
        cands.extend(_ROLE_STRIP_STAFF)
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
        stripped = s.replace(lab, "", 1).strip("的了")
        if stripped and stripped not in (*_OP_VERBS, "管理", "维护", "进行", "保存"):
            s = stripped
        else:
            verb = next(
                (v for v in (*_OP_VERBS, "管理", "维护", "进行") if s.startswith(v)),
                "",
            )
            tail = lab
            for suf in ("子模块", "功能模块", "模块", "功能"):
                if tail.endswith(suf) and len(tail) > len(suf):
                    tail = tail[: -len(suf)]
                    break
            short = tail[-4:] if len(tail) > 4 else tail
            s = f"{verb}{short}" if verb and short and not short.startswith(verb) else (short or verb)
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
    try:
        from app.bake.schema.usecase_build import settle_operation_leaves
    except Exception:  # noqa: BLE001
        settle_operation_leaves = None  # type: ignore[assignment]
    raws = list((ph or {}).get("includes") or [])
    parts_all = settle_operation_leaves(raws) if settle_operation_leaves else [str(x) for x in raws]
    for part in parts_all:
        s = _clip_operation_label(part, label)
        if s and s not in out and s != label:
            out.append(s)
        if len(out) >= 4:
            break
    if not out:
        fallback = ("查看", "办理") if side == "user" else ("查看", "维护")
        for extra in fallback:
            if extra not in out:
                out.append(extra)
    return out[:4]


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
        from app.bake.schema.usecase_build import settle_operation_leaves

        raw_bits = []
        for raw in mod.get("details") or []:
            bit = honest_shop_promo_material_text(str(raw).strip())
            if bit:
                raw_bits.append(bit)
        details = settle_operation_leaves(raw_bits)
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
        # 保留已有 menu_key；否则用短签/原名对菜单猜一次
        mkey = str(mod.get("menu_key") or "").strip()
        if not mkey and keys:
            mkey = str(keys[0] or "").strip()
        if not mkey and menu_items:
            keys2 = _menu_keys_for_module_text(short, menu_items)
            if keys2:
                mkey = str(keys2[0] or "").strip()
        out.append({"label": short, "details": details, "menu_key": mkey})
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

    stats 含 ``dropped``（材料有、菜单对不上）/ ``padded``（菜单有、材料未点名）。
    功能图不读这份统计。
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
            out.append({"label": lab, "details": details, "menu_key": ""})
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
        out.append(
            {
                "label": lab,
                "details": details,
                "menu_key": str(keys[0] or "").strip(),
            }
        )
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
        out.append({"label": pad_lab, "details": [], "menu_key": key})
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


