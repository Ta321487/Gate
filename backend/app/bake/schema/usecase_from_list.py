"""用例图·按功能清单收成椭圆。"""

from __future__ import annotations

from app.bake.schema.usecase_build import (
    _MAT_AFFINITY,
    _UC_H,
    _UC_W,
    _VERB_PREFIX_RE,
    _actor_label,
    _ai_usecase_voice,
    _bucket_items,
    _build_l2_for_bucket,
    _dedupe_verb_noun_tail,
    _description_paragraph,
    _finalize_includes,
    _infer_biz_from_module_name,
    _l1_label_for_biz,
    _label_from_material_seed,
    _label_has_hollow_fluff,
    _mint_distinct_l2,
    _normalize_actor_id,
    _normalize_l1_buckets,
    _polish_usecase_label,
    _resolve_actor_items,
    _scrub_material_seed,
    _semantic_l2_pair,
    _side_has_portal,
    _strip_module_word,
    ensure_verb_prefix,
    l1_count_bounds,
    re,
    resolve_usecase_style,
    style_public_view,
)

def _mat_affinity(a: str, b: str) -> int:
    sa, sb = _strip_module_word(a), _strip_module_word(b)
    if sa == sb:
        return 0
    for group in _MAT_AFFINITY:
        hit_a = any(t in sa for t in group)
        hit_b = any(t in sb for t in group)
        if hit_a and hit_b:
            return 1
    return 5


def _mat_label_priority(name: str) -> int:
    """越小越适合保留为一级圈名（合并时跟主业务，禁止改成综合*）。"""
    sa = _strip_module_word(name)
    # 登录类尽量不当整桶标题（除非只剩登录）
    if any(t in sa for t in ("登录", "注册")):
        return 90
    ranks: tuple[tuple[str, int], ...] = (
        ("订单", 0),
        ("购物车", 1),
        ("支付", 2),
        ("商品", 3),
        ("农产品", 3),
        ("预约", 4),
        ("售后", 5),
        ("退货", 5),
        ("评价", 6),
        ("活动", 7),
        ("公告", 7),
        ("促销", 7),
        ("客服", 8),
        ("留言", 9),
        ("用户管理", 10),
        ("商家管理", 10),
        ("分类", 11),
        ("数据分析", 12),
        ("个人中心", 20),
        ("个人信息", 20),
    )
    for token, rank in ranks:
        if token in sa:
            return rank
    return 40


def _mat_pick_keep_label(a: str, b: str) -> str:
    """合并后一级名：跟优先级更高的那块，绝不改成综合业务；分类不吞用户/商品。"""
    sa, sb = _strip_module_word(a), _strip_module_word(b)
    weak = ("分类", "类目", "数据分析")
    strong = ("用户", "商家", "商户", "商品", "农产品", "订单", "售后", "评价", "活动")
    if any(t in sa for t in weak) and any(t in sb for t in strong):
        return sb or sa
    if any(t in sb for t in weak) and any(t in sa for t in strong):
        return sa or sb
    pa, pb = _mat_label_priority(a), _mat_label_priority(b)
    if pb < pa:
        return sb or b
    if pa < pb:
        return sa or a
    # 同级：保留更具体（更长）的业务名，避免「分类」吞「用户管理」
    if len(sb) > len(sa):
        return sb or sa
    return sa or sb


def _l1_label_from_material(name: str, *, side: str, archive_noun: str = "") -> str:
    raw = _strip_module_word(name)
    voice = _ai_usecase_voice(raw, side=side)
    if voice:
        return voice[0]
    if not raw:
        return "查看其它业务" if side == "user" else "管理其它业务"
    if raw in ("登录注册", "登录", "注册") or ("登录" in raw and "注册" in raw):
        return "登录注册" if side == "user" else "登录系统"
    if raw in ("注册",) and side == "user":
        return "注册"
    # 历史兜底名若仍流入，按主业务语义拆掉（断言也会拦）
    if any(t in raw for t in ("综合业务", "综合功能")):
        return "管理订单" if side == "admin" else "查看订单"
    if any(t in raw for t in ("购物车",)):
        return "管理购物车"
    if any(t in raw for t in ("支付",)):
        return "进行支付"
    # 须在「订单」之前：店铺订单统计不是订单核销。
    if any(t in raw for t in ("数据分析", "统计")):
        return "查看数据分析"
    if any(t in raw for t in ("订单",)):
        return "管理订单" if side == "admin" else "查看订单"
    if any(t in raw for t in ("售后", "退货")):
        return "申请售后" if side == "user" else "管理售后"
    if any(t in raw for t in ("留言",)):
        return "提交留言" if side == "user" else "管理留言反馈"
    if any(t in raw for t in ("客服",)):
        return "联系客服" if side == "user" else "管理客服"
    if any(t in raw for t in ("评价",)):
        return "管理评价" if side == "admin" else ("查看评价" if side == "user" else "管理评价")
    if any(t in raw for t in ("选座", "购票")):
        return "选座购票" if side == "user" else "管理场次选座"
    # 公告与活动不是同一个圈。促销仍跟活动（商城「活动管理」）。
    if "公告" in raw and "活动" not in raw:
        return "管理公告" if side == "admin" else "查看公告"
    if any(t in raw for t in ("活动", "促销")):
        return "管理活动" if side == "admin" else "查看活动"
    if any(t in raw for t in ("分类",)):
        return "管理分类"
    # 开题常把裸「用户模块」挂在用户功能枚举 = 账号/资料，禁止收成「查看用户」（像管用户列表）
    if side == "user" and raw in ("用户", "用户信息", "用户中心", "会员", "会员中心"):
        return "查看个人资料"
    if raw in ("用户", "用户信息") and side != "user":
        return "管理用户"
    if any(t in raw for t in ("用户管理", "商家管理")):
        return ensure_verb_prefix(raw, default_verb="管理")
    if any(t in raw for t in ("商品", "农产品")):
        # 剧目商品不能收成「商品」；裸「商品 / 商品信息」仍是商品。
        if raw.endswith("商品") and raw != "商品" and "农产品" not in raw:
            noun = raw
        else:
            noun = (archive_noun or "").strip() or ("农产品" if "农产品" in raw else "商品")
        return f"浏览{noun}" if side == "user" else f"管理{noun}"
    if any(t in raw for t in ("个人中心", "个人信息", "个人")):
        return "查看个人资料" if side == "user" else "管理个人中心"
    if _VERB_PREFIX_RE.match(raw):
        return _polish_usecase_label(_dedupe_verb_noun_tail(raw))
    return _polish_usecase_label(
        ensure_verb_prefix(raw, default_verb="管理" if side == "admin" else "查看")
    )


def _match_section_for_actor(
    sections: list[dict[str, Any]],
    *,
    actor_id: str,
    actor_lab: str,
) -> dict[str, Any] | None:
    if not sections:
        return None
    aid = _normalize_actor_id(actor_id)
    lab = (actor_lab or "").strip()

    def score(sec_lab: str) -> int:
        s = _strip_module_word(sec_lab)
        sc = 0
        if lab and (lab in s or s in lab):
            sc += 10
        if aid == "user" and any(
            t in s for t in ("用户", "买家", "读者", "学生", "住客", "顾客", "会员")
        ):
            sc += 8
        if aid == "admin" and any(
            t in s for t in ("管理员", "平台", "总管", "馆长", "主管")
        ):
            sc += 8
        if aid.startswith("staff:") or aid == "subadmin":
            if any(
                t in s
                for t in (
                    "商家",
                    "商户",
                    "店家",
                    "馆员",
                    "前台",
                    "店员",
                    "骑手",
                    "专员",
                    "主办方",
                )
            ):
                sc += 8
            if lab and any(t in s for t in (lab,)):
                sc += 6
        # 与 modules._score_identity_section 同口径：商家/主办方段不得被 admin 抢走
        if aid == "admin" and any(
            t in s for t in ("商家", "商户", "店家", "骑手", "主办方")
        ):
            if not any(t in s for t in ("管理员", "总管", "馆长", "主管")):
                sc -= 20
        return sc

    ranked = sorted(sections, key=lambda sec: -score(str(sec.get("label") or "")))
    best = ranked[0]
    if score(str(best.get("label") or "")) <= 0:
        # 回落：user→首段非管理/商家；admin→含管理；staff→含商家等
        for sec in sections:
            s = str(sec.get("label") or "")
            if aid == "user" and not any(t in s for t in ("管理", "商家")):
                return sec
            if aid == "admin" and "管理" in s:
                return sec
            if (aid.startswith("staff:") or aid == "subadmin") and any(
                t in s for t in ("商家", "商户", lab)
            ):
                return sec
        return None
    return best


def _normalize_material_modules(
    modules: list[dict[str, Any]],
    *,
    side: str,
    style: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """开题一级模块 → 落在 [min,max]；区间内原样保留，禁止为凑 preferred 吞掉业务名。"""
    mn, mx, _pref = l1_count_bounds(style)
    cur: list[dict[str, Any]] = []
    for m in modules:
        if not isinstance(m, dict):
            continue
        name = _strip_module_word(str(m.get("label") or ""))
        if not name:
            continue
        details = [str(d).strip() for d in (m.get("details") or []) if str(d).strip()]
        cur.append({"label": name, "details": details, "merged_from": [name]})

    guard = 0
    # 仅当超出 max 才合并；优先并亲和组（客服+留言），避免农产品并进订单
    while len(cur) > mx and guard < 40:
        guard += 1
        best = None
        for i in range(len(cur)):
            for j in range(i + 1, len(cur)):
                aff = _mat_affinity(cur[i]["label"], cur[j]["label"])
                pen = 0
                if any(t in cur[i]["label"] for t in ("登录", "注册")) or any(
                    t in cur[j]["label"] for t in ("登录", "注册")
                ):
                    pen = 3
                # 跨业务主桶额外惩罚：用户/商家/分类/商品互不吞并
                cross_pen = 0
                labs = cur[i]["label"] + cur[j]["label"]
                buckets_hit = [
                    any(t in labs for t in ("用户",)),
                    any(t in labs for t in ("商家", "商户")),
                    any(t in labs for t in ("分类", "类目")),
                    any(t in labs for t in ("农产品", "商品", "图书")),
                    any(t in labs for t in ("订单",)),
                    any(t in labs for t in ("售后", "退货")),
                    any(t in labs for t in ("客服", "留言", "沟通")),
                    any(t in labs for t in ("活动", "公告")),
                    any(t in labs for t in ("数据", "分析")),
                    any(t in labs for t in ("评价",)),
                ]
                if sum(1 for x in buckets_hit if x) >= 2:
                    cross_pen = 5
                elif aff >= 5 and any(t in labs for t in ("个人", "中心", "店铺")) and any(
                    t in labs for t in ("农产品", "商品", "订单", "活动", "数据", "评价")
                ):
                    cross_pen = 5
                elif aff >= 5 and any(t in labs for t in ("农产品", "商品", "图书")) and any(
                    t in labs for t in ("订单", "售后", "活动", "数据", "用户", "商家")
                ):
                    cross_pen = 4
                key = (
                    aff + pen + cross_pen,
                    -len(cur[i]["details"]) - len(cur[j]["details"]),
                    i,
                    j,
                )
                if best is None or key < best[0]:
                    best = (key, aff, i, j)
        if not best:
            break
        _key, _aff, i, j = best
        a, b = cur[i], cur[j]
        keep_label = _mat_pick_keep_label(a["label"], b["label"])
        sa = _strip_module_word(a["label"])
        sb = _strip_module_word(b["label"])
        if keep_label in (sa, a["label"]):
            keep, drop = a, b
        elif keep_label in (sb, b["label"]):
            keep, drop = b, a
        elif _mat_label_priority(a["label"]) <= _mat_label_priority(b["label"]):
            keep, drop = a, b
        else:
            keep, drop = b, a
        drop_lab = str(drop["label"] or "").strip()
        details = list(keep.get("details") or [])
        if drop_lab and drop_lab not in details and drop_lab != keep_label:
            details.append(drop_lab)
        details.extend(list(drop.get("details") or []))
        keep = {
            "label": keep_label,
            "details": details,
            "merged_from": list(keep.get("merged_from") or [keep["label"]])
            + list(drop.get("merged_from") or [drop["label"]]),
        }
        cur = [x for k, x in enumerate(cur) if k not in (i, j)]
        cur.insert(min(i, j), keep)

    # 仅当少于 min 才拆；不要为了凑到 preferred=5 而拆碎
    while len(cur) < mn and guard < 80:
        guard += 1
        multi = [(i, len(m.get("details") or [])) for i, m in enumerate(cur)]
        multi = [x for x in multi if x[1] > 0]
        if not multi:
            multi2 = [
                (i, len(m.get("merged_from") or []))
                for i, m in enumerate(cur)
                if len(m.get("merged_from") or []) > 1
            ]
            if not multi2:
                break
            i, _ = max(multi2, key=lambda x: x[1])
            m = cur[i]
            names = list(m["merged_from"])
            left, right = names[0], names[-1]
            cur[i] = {"label": left, "details": [], "merged_from": [left]}
            cur.insert(i + 1, {"label": right, "details": [], "merged_from": [right]})
            continue
        i, _ = max(multi, key=lambda x: x[1])
        m = cur[i]
        details = list(m["details"])
        leaf = details.pop()
        cur[i] = {**m, "details": details}
        cur.insert(
            i + 1,
            {"label": _strip_module_word(leaf)[:12] or leaf, "details": [], "merged_from": [leaf]},
        )

    if not (mn <= len(cur) <= mx):
        raise ValueError(
            f"usecase:materials: 一级个数须在 {mn}–{mx}（当前 {len(cur)}）"
        )
    return cur


def _menu_keys_matching(text: str, menu_items: list[dict[str, Any]]) -> list[str]:
    blob = text or ""
    hits: list[str] = []
    for it in menu_items:
        lab = str(it.get("label") or "")
        key = str(it.get("key") or "")
        if not key:
            continue
        stem = lab.replace("管理", "").replace("我的", "").replace("浏览", "")
        if stem and stem in blob:
            hits.append(key)
        elif lab and lab in blob:
            hits.append(key)
        elif key in ("cart",) and "购物车" in blob:
            hits.append(key)
        elif key in ("orders", "my_orders") and "订单" in blob:
            hits.append(key)
        elif key in ("guestbook",) and "留言" in blob:
            hits.append(key)
        elif key in ("content",) and any(t in blob for t in ("活动", "公告", "促销")):
            hits.append(key)
        elif key in ("archive",) and any(t in blob for t in ("商品", "农产品", "档案")):
            hits.append(key)
        elif key in ("profile",) and "个人" in blob:
            hits.append(key)
        elif key in ("addresses",) and "地址" in blob:
            hits.append(key)
        elif key in ("category",) and "分类" in blob:
            hits.append(key)
        elif key in ("users",) and "用户" in blob:
            hits.append(key)
    # 去重保序
    out: list[str] = []
    seen: set[str] = set()
    for k in hits:
        if k not in seen:
            seen.add(k)
            out.append(k)
    return out


def _l2_from_material_module(
    mod: dict[str, Any],
    *,
    side: str,
    l1_id: str,
    menu_items: list[dict[str, Any]],
    schema: dict[str, Any] | None = None,
    archive_noun: str = "",
) -> list[dict[str, Any]]:
    name = str(mod.get("label") or "")
    details = [str(d).strip() for d in (mod.get("details") or []) if str(d).strip()]
    voice = _ai_usecase_voice(name, side=side)
    useful = [
        d
        for d in details
        if d and "列表" not in d and "详情" not in d and d not in ("AI助手", "AI知识库")
    ]
    if voice and not useful:
        keys = _menu_keys_matching(name, menu_items)
        return [
            {
                "id": f"{l1_id}:0",
                "label": voice[1],
                "relation": "include",
                "menu_keys": keys[:1],
                "source": "materials" if not keys else f"menu:{side}",
            },
            {
                "id": f"{l1_id}:1",
                "label": voice[2],
                "relation": "include",
                "menu_keys": keys[:1],
                "source": "materials" if not keys else f"menu:{side}",
            },
        ]
    merged = [str(x) for x in (mod.get("merged_from") or []) if str(x).strip()]
    kids: list[dict[str, Any]] = []

    # 认证
    if any(t in name for t in ("登录", "注册")):
        if side == "user":
            if "注册" in name and "登录" in name:
                kids.append(
                    {"id": f"{l1_id}:login", "label": "登录", "relation": "include", "menu_keys": [], "source": "auth"}
                )
                kids.append(
                    {"id": f"{l1_id}:register", "label": "注册", "relation": "include", "menu_keys": [], "source": "auth"}
                )
            elif "注册" in name:
                kids.append(
                    {"id": f"{l1_id}:register", "label": "注册", "relation": "include", "menu_keys": [], "source": "auth"}
                )
            else:
                kids.append(
                    {"id": f"{l1_id}:login", "label": "登录", "relation": "include", "menu_keys": [], "source": "auth"}
                )
        else:
            kids.append(
                {"id": f"{l1_id}:login", "label": "登录", "relation": "include", "menu_keys": [], "source": "auth"}
            )
            # dashboard 在 _side_menu_items 会被 skip，这里按 admin 菜单原文判断
            has_dash = any(str(it.get("key") or "") == "dashboard" for it in menu_items)
            if not has_dash and side == "admin":
                has_dash = True  # 管理端登录后默认进工作台（交付必有 dashboard）
            if has_dash:
                kids.append(
                    {
                        "id": f"{l1_id}:dash",
                        "label": "查看工作台",
                        # 登录后可进可不进工作台 → extend，非必含 include
                        "relation": "extend",
                        "menu_keys": ["dashboard"],
                        "source": "menu:admin",
                    }
                )
        return kids

    # details / 被合并模块名 → L2
    seeds: list[str] = []
    for d in details:
        piece = _scrub_material_seed(d)
        if piece and piece not in seeds:
            seeds.append(piece)
    for m in merged:
        if m != name and m not in seeds:
            mm = _strip_module_word(m)
            if mm and mm not in seeds:
                seeds.append(mm)

    if not seeds:
        seeds = [_strip_module_word(name)]

    for idx, seed in enumerate(seeds[:6]):
        seed_raw = seed
        seed = _scrub_material_seed(seed) or _strip_module_word(seed)
        if not seed and not seed_raw:
            continue
        # 支付细节 → 用户侧挂 extend，不丢开题
        if any(t in (seed or seed_raw) for t in ("支付", "在线支付", "扫码支付")):
            if side == "user" and not any(k.get("label") == "进行支付" for k in kids):
                kids.append(
                    {
                        "id": f"{l1_id}:pay{idx}",
                        "label": "进行支付",
                        "relation": "extend",
                        "menu_keys": _menu_keys_matching(seed_raw + name, menu_items)[:1],
                        "source": "materials",
                    }
                )
            continue
        if not seed:
            continue
        lab = _label_from_material_seed(seed, side=side, parent=name)
        if lab.startswith("确认") and "浏览" in lab:
            lab = f"查看{lab[2:].replace('浏览', '')}" or "查看详情"
        if not _VERB_PREFIX_RE.match(lab):
            lab = ensure_verb_prefix(
                lab, default_verb="管理" if side == "admin" else "查看"
            )
        lab = _polish_usecase_label(_dedupe_verb_noun_tail(lab))
        keys = _menu_keys_matching(seed + name, menu_items)
        rel = "include"
        if lab == "进行支付":
            rel = "extend"
        elif side == "user" and any(t in seed for t in ("评价", "取消", "售后申请")):
            if not any(t in name for t in ("评价", "售后")):
                rel = "extend"
        kids.append(
            {
                "id": f"{l1_id}:{idx}",
                "label": lab,
                "relation": rel,
                "menu_keys": keys,
                "source": "materials" if not keys else f"menu:{side}",
            }
        )

    # 支付只挂在写了支付的细节，或订单模块上。购物车结算不是再来一次「进行支付」。
    pay_hint = any(t in name for t in ("支付", "订单")) or any(
        ("支付" in d) or ("扫码" in d) for d in details
    )
    if side == "user" and pay_hint:
        if not any(k.get("label") == "进行支付" for k in kids):
            pay_keys = _menu_keys_matching(name + " ".join(details), menu_items) or [
                str(it["key"])
                for it in menu_items
                if it.get("key") in ("cart", "my_orders", "orders")
            ][:1]
            kids.append(
                {
                    "id": f"{l1_id}:pay",
                    "label": "进行支付",
                    "relation": "extend",
                    "menu_keys": pay_keys[:1],
                    "source": f"menu:{side}",
                }
            )

    if not kids:
        keys = _menu_keys_matching(name, menu_items)
        kids.append(
            {
                "id": f"{l1_id}:0",
                "label": ensure_verb_prefix(name, default_verb="管理" if side == "admin" else "查看"),
                "relation": "include",
                "menu_keys": keys,
                "source": "materials",
            }
        )
    # 每个一级至少一条 include（校规虚线 <<include>>）
    if not any(k.get("relation") == "include" for k in kids):
        kids[0]["relation"] = "include"
    if len([k for k in kids if k.get("relation") == "include"]) == 1:
        only = next(k for k in kids if k.get("relation") == "include")
        key0 = ""
        mks = only.get("menu_keys") or []
        if mks:
            key0 = str(mks[0] or "")
        cur_lab = str(only.get("label") or "")
        used = {cur_lab, name}
        biz_nm = _infer_biz_from_module_name(name)
        # 购物车有结算说法，不再铸「查看购物车详情」
        if biz_nm == "cart" or "购物车" in name:
            menu_label = ""
            for it in menu_items:
                if str(it.get("key") or "") == (key0 or "cart"):
                    menu_label = str(it.get("label") or "")
                    break
            a, b = _semantic_l2_pair(
                side=side,
                lab_raw=menu_label or name or cur_lab,
                key=key0 or "cart",
                biz="cart",
                schema=schema,
                archive_noun=archive_noun,
                menu_label=menu_label,
            )
            had_pay = any(str(k.get("label") or "") == "进行支付" for k in kids)
            only["label"] = a
            kids.append(
                {
                    "id": f"{l1_id}:detail",
                    "label": b,
                    "relation": "include",
                    "menu_keys": list(mks),
                    "source": str(only.get("source") or "materials"),
                }
            )
            if had_pay and not any(str(k.get("label") or "") == "进行支付" for k in kids):
                kids.append(
                    {
                        "id": f"{l1_id}:pay",
                        "label": "进行支付",
                        "relation": "extend",
                        "menu_keys": list(mks),
                        "source": str(only.get("source") or "materials"),
                    }
                )
            if not any(k.get("relation") == "include" for k in kids):
                kids[0]["relation"] = "include"
            return kids
        # 材料已给出清楚动宾：只补第二步；虚词/营销腔/个人中心/评价桶不算「清楚」，改走语义对
        blob_nm = f"{name}|{cur_lab}"
        specific = bool(
            cur_lab
            and _VERB_PREFIX_RE.match(cur_lab)
            and "业务" not in cur_lab
            and not re.match(r"^查看.+列表$", cur_lab)
            and not _label_has_hollow_fluff(cur_lab)
            and not _label_has_hollow_fluff(name)
            and not any(t in blob_nm for t in ("个人", "中心", "资料", "评价", "选座", "购票"))
        )
        if specific:
            # 补第二步时跟当前圈名词干，禁止用开题生模块名再拼出「互动评价详情」
            second = _mint_distinct_l2(cur_lab or name, used)
            kids.append(
                {
                    "id": f"{l1_id}:detail",
                    "label": second,
                    "relation": "include",
                    "menu_keys": list(mks),
                    "source": str(only.get("source") or "materials"),
                }
            )
        else:
            menu_label = ""
            for it in menu_items:
                if str(it.get("key") or "") == key0:
                    menu_label = str(it.get("label") or "")
                    break
            a, b = _semantic_l2_pair(
                side=side,
                lab_raw=menu_label or name or cur_lab,
                key=key0,
                biz=_infer_biz_from_module_name(name),
                schema=schema,
                archive_noun=archive_noun,
                menu_label=menu_label,
            )
            only["label"] = a
            kids.append(
                {
                    "id": f"{l1_id}:detail",
                    "label": b,
                    "relation": "include",
                    "menu_keys": list(mks),
                    "source": str(only.get("source") or "materials"),
                }
            )
    return kids


def list_usecase_actors(schema: dict[str, Any]) -> list[dict[str, str]]:
    """门户 user/admin + staff_posts（馆员/前台/骑手等）；subadmin 仅在无岗位表时兼容列出。"""
    out: list[dict[str, str]] = []
    for side in ("user", "admin"):
        if _side_has_portal(schema, side):
            out.append({"id": side, "label": _actor_label(schema, side)})
    roles = schema.get("roles") if isinstance(schema.get("roles"), dict) else {}
    posts = roles.get("staff_posts") if isinstance(roles.get("staff_posts"), list) else []
    seen_ids = {a["id"] for a in out}
    for post in posts:
        if not isinstance(post, dict):
            continue
        pid = str(post.get("id") or "").strip()
        if not pid:
            continue
        aid = f"staff:{pid}"
        if aid in seen_ids:
            continue
        lab = str(post.get("label") or pid).strip() or pid
        out.append({"id": aid, "label": lab})
        seen_ids.add(aid)
    # 无岗位表时才单独挂 subadmin，避免与 clerk 重复
    if not posts:
        sub = roles.get("subadmin") if isinstance(roles.get("subadmin"), dict) else None
        if sub and str(sub.get("label") or "").strip() and "subadmin" not in seen_ids:
            out.append({"id": "subadmin", "label": _actor_label(schema, "subadmin")})
    return out


def _kids_from_figure_details(
    label: str,
    details: list[str],
    *,
    side: str,
    l1_id: str,
) -> list[dict[str, Any]]:
    """功能图第三层已经是操作句时，直接当二级，不再另起一套动词。"""
    kids: list[dict[str, Any]] = []
    seen: set[str] = set()
    for raw in details:
        lab = str(raw or "").strip()
        if not lab or lab == label or lab in seen:
            continue
        if not _VERB_PREFIX_RE.match(lab):
            lab = _label_from_material_seed(lab, side=side, parent=label)
            if not _VERB_PREFIX_RE.match(lab):
                lab = ensure_verb_prefix(
                    lab, default_verb="管理" if side == "admin" else "查看"
                )
        if not lab or lab == label or lab in seen or _label_has_hollow_fluff(lab) or "等" in lab:
            continue
        seen.add(lab)
        kids.append(
            {
                "id": f"{l1_id}:{len(kids)}",
                "label": lab,
                "relation": "include",
                "menu_keys": [],
                "source": "function_figure",
            }
        )
    return kids


def _level1_from_function_figure(
    section: dict[str, Any],
    *,
    side: str,
    actor_id: str,
    menu_items: list[dict[str, Any]],
    archive_noun: str = "",
) -> list[dict[str, Any]]:
    """一级圈名 = 功能结构图上的模块名，一个模块一圈，不按菜单删补。"""
    from app.bake.schema.modules import _display_module_name

    level1: list[dict[str, Any]] = []
    for i, mod in enumerate(section.get("modules") or []):
        if not isinstance(mod, dict):
            continue
        label = _display_module_name(str(mod.get("label") or ""))
        if not label:
            continue
        l1_id = f"{actor_id}:uc{i+1}".replace(":", "_")
        details = [str(d).strip() for d in (mod.get("details") or []) if str(d).strip()]
        voice = _ai_usecase_voice(label, side=side)
        if voice:
            kids = [
                {
                    "id": f"{l1_id}:0",
                    "label": voice[1],
                    "relation": "include",
                    "menu_keys": [],
                    "source": "function_figure",
                },
                {
                    "id": f"{l1_id}:1",
                    "label": voice[2],
                    "relation": "include",
                    "menu_keys": [],
                    "source": "function_figure",
                },
            ]
        elif any(t in label for t in ("登录", "注册")):
            kids = _l2_from_material_module(
                {"label": label, "details": details},
                side=side,
                l1_id=l1_id,
                menu_items=menu_items,
                archive_noun=archive_noun,
            )
        else:
            kids = _kids_from_figure_details(label, details, side=side, l1_id=l1_id)
            if not kids:
                kids = _l2_from_material_module(
                    {"label": label, "details": details},
                    side=side,
                    l1_id=l1_id,
                    menu_items=menu_items,
                    archive_noun=archive_noun,
                )
        kids = _finalize_includes(label, kids)
        level1.append(
            {
                "id": l1_id,
                "label": label,
                "menu_keys": [],
                "source": "function_figure",
                "includes": kids,
            }
        )
    return level1


def usecase_model(
    schema: dict[str, Any],
    *,
    actor: str = "user",
    proposal_text: str = "",
    title_fallback: str = "管理系统",
    style: dict[str, Any] | None = None,
    style_id: str | None = None,
    spec: dict[str, Any] | None = None,
    workspace: Path | None = None,
) -> dict[str, Any]:
    """生成单角色用例图模型；失败抛 ValueError。

    画法由 usecase_style 决定（现客户硬约束为默认）；换校时改 profile / spec.usecase_style。
    """
    from app.bake.schema.usecase_draw import assert_usecase_invariants

    st = style or resolve_usecase_style(style_id, spec=spec)
    aid = _normalize_actor_id(actor)
    if not isinstance(schema, dict) or not schema:
        raise ValueError("usecase: 缺少 schema")

    known = {a["id"] for a in list_usecase_actors(schema)}
    if aid not in known:
        raise ValueError(f"usecase: 角色 {actor} 不在交付角色集中")

    side_verb, actor_lab, items = _resolve_actor_items(schema, aid)
    source_note = "由交付菜单/岗位 pack 归纳；身份名来自 roles / staff_posts"
    level1: list[dict[str, Any]] | None = None

    # 有功能清单时与功能结构图同一份模块名。不按菜单删，也不按菜单补。
    prop = proposal_text or ""
    if prop.strip():
        try:
            from app.bake.schema.modules import (
                _with_figure_operations,
                function_list_links_for_merge,
                resolve_material_function_sections,
            )

            links: dict[str, dict[str, list[str]]] | None = None
            separate: list[dict[str, str]] | None = None
            honor = False
            if workspace is not None:
                links, separate, _shown = function_list_links_for_merge(workspace)
                honor = True
            sections, _omitted = resolve_material_function_sections(
                prop,
                schema=schema,
                links=links,
                separate=separate,
                honor_operator_fold=honor,
            )
            drawn = _with_figure_operations(sections, schema)
            sec = _match_section_for_actor(drawn, actor_id=aid, actor_lab=actor_lab)
            if sec and (sec.get("modules") or []):
                arch = (schema.get("entities") or {}).get("archive") if isinstance(schema.get("entities"), dict) else None
                archive_noun = str(arch.get("label") or "").strip() if isinstance(arch, dict) else ""
                level1 = _level1_from_function_figure(
                    sec,
                    side=side_verb,
                    actor_id=aid,
                    menu_items=items,
                    archive_noun=archive_noun,
                )
                source_note = (
                    f"一级与功能结构图同一份（{sec.get('label')}）；"
                    "二级是该模块下的操作"
                )
        except ValueError:
            level1 = None

    if level1 is not None:
        # 材料路径与菜单回落同一条：同名一级合并 include（支付并名购物车/订单等）
        level1 = _dedupe_level1(level1)
        labels = schema.get("labels") if isinstance(schema.get("labels"), dict) else {}
        title = str(labels.get("appName") or "").strip() or title_fallback
        model = {
            "title": title,
            "actor": {"id": aid, "label": actor_lab},
            "level1": level1,
            "description": _description_paragraph(actor_lab, level1),
            "source_note": source_note,
            "l1_source": "function_figure",
            "style": style_public_view(st),
            "capabilities": {"include": True, "extend": True, "staruml_mdj": True},
        }
        assert_usecase_invariants(model, schema=schema, actor=aid, style=st)
        return model

    buckets: list[tuple[str, list[dict[str, Any]]]] = []
    if side_verb == "user":
        buckets.append(("auth", [{"key": "", "label": "登录注册", "biz": "auth"}]))
    else:
        buckets.append(("auth", [{"key": "", "label": "登录", "biz": "auth"}]))

    if items:
        buckets.extend(_bucket_items(items))
    else:
        raise ValueError(f"usecase:{aid}: 跳过门户后无业务菜单，无法归纳用例")

    buckets = _normalize_l1_buckets(buckets, side=side_verb, style=st)

    level1 = []
    for i, (biz, b_items) in enumerate(buckets):
        l1_id = f"{aid}:uc{i+1}".replace(":", "_")
        auth_part = ""
        if b_items and b_items[0].get("_auth_part"):
            auth_part = str(b_items[0].get("_auth_part") or "")
        if biz == "auth" or str(biz).startswith("auth:"):
            if auth_part == "login":
                label = "进行登录"
            elif auth_part == "register":
                label = "进行注册"
            elif auth_part == "enter":
                label = "进入管理系统"
            else:
                label = "登录注册" if side_verb == "user" else "登录系统"
        else:
            root = biz.split(":")[0]
            if biz.startswith("leaf:"):
                root = "extra"
            label = _l1_label_for_biz(root, b_items, side_verb)
            if not _VERB_PREFIX_RE.match(label) and label not in ("登录注册", "登录系统"):
                label = ensure_verb_prefix(label)
        menu_keys = [str(x["key"]) for x in b_items if x.get("key")]
        if biz.startswith("leaf:"):
            biz_for_l2 = "extra"
        elif str(biz).startswith("auth"):
            biz_for_l2 = "auth"
        else:
            biz_for_l2 = biz.split(":")[0]
        kids = _build_l2_for_bucket(
            biz_for_l2, b_items, side=side_verb, l1_id=l1_id, schema=schema
        )
        if auth_part == "enter" and side_verb == "admin":
            menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
            has_dash = any(
                isinstance(x, dict) and str(x.get("key") or "") == "dashboard"
                for x in (menus.get("admin") or [])
            )
            # 岗位允许 dashboard 时才挂
            if has_dash and (
                aid == "admin"
                or "dashboard" in menu_keys
                or any(k.get("key") == "dashboard" for k in items)
            ):
                kids.append(
                    {
                        "id": f"{l1_id}:dash",
                        "label": "查看工作台",
                        "relation": "extend",
                        "menu_keys": ["dashboard"],
                        "source": "menu:admin",
                    }
                )
        if (biz == "auth" or str(biz).startswith("auth")) and side_verb == "admin" and not auth_part:
            kids = [
                {
                    "id": f"{l1_id}:login",
                    "label": "登录",
                    "relation": "include",
                    "menu_keys": [],
                    "source": "auth",
                }
            ]
            menus = schema.get("menus") if isinstance(schema.get("menus"), dict) else {}
            has_dash = any(
                isinstance(x, dict) and str(x.get("key") or "") == "dashboard"
                for x in (menus.get("admin") or [])
            )
            staff_allows_dash = aid == "admin" or any(
                str(it.get("key") or "") == "dashboard" for it in items
            )
            if has_dash and staff_allows_dash:
                kids.append(
                    {
                        "id": f"{l1_id}:dash",
                        "label": "查看工作台",
                        "relation": "extend",
                        "menu_keys": ["dashboard"],
                        "source": "menu:admin",
                    }
                )
            else:
                kids.append(
                    {
                        "id": f"{l1_id}:enter",
                        "label": "进入管理系统",
                        "relation": "include",
                        "menu_keys": [],
                        "source": "auth",
                    }
                )
        if not kids:
            raise ValueError(f"usecase: {label} 缺少二级用例")
        kids = _finalize_includes(label, kids)
        level1.append(
            {
                "id": l1_id,
                "label": label,
                "menu_keys": menu_keys,
                "source": "auth" if str(biz).startswith("auth") else f"menu:{aid}",
                "includes": kids,
            }
        )

    labels = schema.get("labels") if isinstance(schema.get("labels"), dict) else {}
    title = str(labels.get("appName") or "").strip() or title_fallback
    level1 = _dedupe_level1(level1)
    desc = _description_paragraph(actor_lab, level1)
    model = {
        "title": title,
        "actor": {"id": aid, "label": actor_lab},
        "level1": level1,
        "description": desc,
        "source_note": source_note,
        "style": style_public_view(st),
        "capabilities": {"include": True, "extend": True, "staruml_mdj": True},
    }
    assert_usecase_invariants(model, schema=schema, actor=aid, style=st)
    return model


# ----- 几何 / SVG / MDJ -----
# 椭圆宽高取客户样式；布局函数内再读一次以防测试 monkeypatch style
# _UC_W / _UC_H 已在模块顶由 resolve_usecase_style 初始化
_PAD_X = 36.0
_PAD_Y = 28.0
_ACTOR_X = 70.0
_L1_CX = 280.0
_L2_CX = 520.0
_ROW_GAP = 72.0
# 样例：二级用例椭圆比一级小一号（约 0.76/0.72），行距也更紧
_UC_L2_W = _UC_W * 0.76
_UC_L2_H = _UC_H * 0.72
_ROW_GAP_L2 = 54.0
# 双列（样例用例图）：Actor 居中在底，一级用例分左右两列、二级朝外侧展开
_COL_L1L2_GAP = 108.0
_COL_CENTER_GAP = 150.0


def _dedupe_level1(level1: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """同名一级用例只留一个（两个菜单桶撞同一中文名时合并 include，禁止画两遍）。"""
    out: list[dict[str, Any]] = []
    by_label: dict[str, dict[str, Any]] = {}
    for uc in level1:
        if not isinstance(uc, dict):
            continue
        lab = str(uc.get("label") or "").strip()
        if lab and lab in by_label:
            base = by_label[lab]
            seen = {str(k.get("label") or "") for k in (base.get("includes") or [])}
            for kid in uc.get("includes") or []:
                kl = str(kid.get("label") or "")
                if kl and kl in seen:
                    continue
                seen.add(kl)
                base.setdefault("includes", []).append(kid)
            continue
        out.append(uc)
        if lab:
            by_label[lab] = uc
    return out


