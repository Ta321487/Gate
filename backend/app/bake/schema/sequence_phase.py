"""序列图·排消息。"""

from __future__ import annotations

from app.bake.schema.sequence_scan import (
    BROWSE_SEQUENCE_KINDS,
    _SHORT_ACTION_BTNS,
    _btn_fits_feature,
    _collapse_dup_zh,
    _feature_entity,
    _is_container_template_phrase,
    _kind_write_fallbacks,
    _msg,
    _op_text,
    _pick_controller,
    _read_json,
    _role_label,
    _scan_controllers,
    _scan_vue_buttons,
    _schema_demo_actions,
    _short_role,
    _validate_selection,
    _visible_noun,
    candidate_id,
    default_sequence_selection,
    list_sequence_candidates,
    logger,
    selection_from_function_figure,
)

def _build_login_phase(
    *,
    seq0: int,
    actor: str,
    auth_ops: list[dict[str, str]],
    vue_btns: list[str],
    brief: bool = False,
) -> list[dict[str, Any]]:
    """登录阶段。业务图只留登录和登录成功；登录图本身才查账号。"""
    msgs: list[dict[str, Any]] = []
    seq = seq0
    phase = "login"

    if brief:
        # 业务图登录段只留这两句，不采用按钮上的「用户登录 / 商家登录」。
        user_act = "登录"
        src = "schema_label"
    else:
        enter = next((b for b in vue_btns if "登录" in b or "登陆" in b), "")
        if enter:
            user_act = enter
            src = "vue"
        else:
            user_act = f"{actor}登录"
            src = "schema_label"
    seq += 1
    msgs.append(_msg(seq=seq, frm="actor", to="page", direction="request", text=user_act, phase=phase, text_source=src))
    if brief:
        seq += 1
        msgs.append(
            _msg(
                seq=seq,
                frm="page",
                to="actor",
                direction="response",
                text="登录成功",
                phase=phase,
                text_source="schema_label",
            )
        )
        return msgs

    verify = ""
    verify_src = "schema_label"
    for op in auth_ops:
        t = _op_text(op, entity="", menu_label="登录")
        if t:
            verify = t
            verify_src = "controller" if op.get("summary") or op.get("method") else "schema_label"
            break
    if not verify:
        verify = "验证账号密码"
        verify_src = "schema_label"
    verify = _collapse_dup_zh(verify)
    seq += 1
    msgs.append(_msg(seq=seq, frm="page", to="controller", direction="request", text=verify, phase=phase, text_source=verify_src))

    seq += 1
    msgs.append(_msg(seq=seq, frm="controller", to="db", direction="request", text=f"查询{actor}账号", phase=phase, text_source="schema_label"))
    seq += 1
    msgs.append(_msg(seq=seq, frm="db", to="controller", direction="response", text=f"返回{actor}资料", phase=phase, text_source="schema_label"))
    seq += 1
    msgs.append(_msg(seq=seq, frm="page", to="actor", direction="response", text="登录成功", phase=phase, text_source="schema_label"))
    return msgs


_WRITE_OP_MARKERS = (
    "保存",
    "新增",
    "更新",
    "删除",
    "提交",
    "审核",
    "驳回",
    "确认",
    "发货",
    "发送",
    "回复",
    "save",
    "create",
    "add",
    "update",
    "delete",
    "remove",
    "submit",
    "approve",
    "send",
    "reply",
)
_DELETE_OP_MARKERS = ("删除", "delete", "remove")


def _op_blob(op: dict[str, str]) -> str:
    return f"{op.get('verb') or ''} {op.get('method') or ''} {op.get('summary') or ''}".lower()


def _is_delete_op(op: dict[str, str]) -> bool:
    blob = _op_blob(op)
    return any(x in blob for x in _DELETE_OP_MARKERS)


def _classify_ops(ops: list[dict[str, str]]) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    reads: list[dict[str, str]] = []
    writes: list[dict[str, str]] = []
    for op in ops:
        verb = (op.get("verb") or "").lower()
        meth = (op.get("method") or "").lower()
        summary = (op.get("summary") or "")
        is_write = any(
            x in verb or x in meth or x in summary for x in _WRITE_OP_MARKERS
        )
        is_read = any(
            x in verb or x in meth or x in summary
            for x in ("查询", "分页", "详情", "list", "page", "get", "detail", "find")
        )
        if is_write:
            writes.append(op)
        elif is_read:
            reads.append(op)
        else:
            reads.append(op)
    return reads, writes


def _ordered_write_ops(writes: list[dict[str, str]]) -> list[dict[str, str]]:
    """主路径写操作优先：有发送/保存时不先吃删除会话。"""
    primary = [op for op in writes if not _is_delete_op(op)]
    deletes = [op for op in writes if _is_delete_op(op)]
    return primary + deletes


def _pick_vue_btn(
    vue_btns: list[str],
    *,
    menu_label: str,
    entity: str,
    kind: str,
    prefer_substrings: tuple[str, ...],
    extra_short: frozenset[str] | set[str] | None = None,
) -> str:
    for b in vue_btns:
        if not _btn_fits_feature(
            b,
            menu_label=menu_label,
            entity=entity,
            kind=kind,
            extra_short=extra_short,
        ):
            continue
        if any(x in b for x in prefer_substrings if x):
            return b
    return ""


def _phases_from_menu_words(menu_label: str) -> dict[str, str] | None:
    """菜单名自己写了动作时，用这个动作画写路径。

    没动作词的中性骨架不会画进图。选座、购票、下单、预约、核销留在菜单名里，
    就不能只剩「查询列表」。
    """
    ml = (menu_label or "").strip()
    if not ml:
        return None
    if "选座" in ml and any(t in ml for t in ("购票", "下单")):
        return {
            "select": "选择座位",
            "confirm": "确认购票",
            "submit": "提交订单",
            "save": "保存订单",
            "ok": "购票成功",
        }
    if "选座" in ml:
        return {
            "select": "选择座位",
            "confirm": "确认选座",
            "submit": "提交选座",
            "save": "保存选座",
            "ok": "选座成功",
        }
    if any(t in ml for t in ("购票", "下单")):
        return {
            "select": "确认购票",
            "confirm": "确认购票",
            "submit": "提交订单",
            "save": "保存订单",
            "ok": "购票成功",
        }
    if "预约" in ml:
        # 禁止「选择预约 / 选择座位预约」容器套话（见 test_cart_and_review_no_container…）
        return {
            "select": "填写预约信息",
            "confirm": "确认预约",
            "submit": "提交预约",
            "save": "保存预约",
            "ok": "预约成功",
        }
    if "核销" in ml:
        return {
            "select": "选择待核销订单",
            "confirm": "确认核销",
            "submit": "提交核销",
            "save": "保存核销结果",
            "ok": "核销成功",
        }
    noun = _managed_noun(ml)
    if noun and "处理" in ml:
        return {
            "select": f"选择待处理{noun}",
            "confirm": f"办理{noun}",
            "submit": f"提交{noun}处理",
            "save": f"保存{noun}处理结果",
            "ok": "处理成功",
        }
    if noun and any(t in ml for t in ("管理", "维护")):
        return {
            "select": f"选择{noun}",
            "confirm": f"编辑{noun}",
            "submit": f"保存{noun}",
            "save": f"保存{noun}",
            "ok": "保存成功",
        }
    return None


def _managed_noun(label: str) -> str:
    """「管理场次 / 场次管理 / 处理订单」里的业务名。"""
    s = (label or "").strip()
    for lead in ("平台管理员", "主办方商家", "管理员", "用户"):
        if s.startswith(lead) and len(s) > len(lead):
            s = s[len(lead) :]
            break
    for word in ("维护", "管理", "处理", "办理"):
        if s.startswith(word) and len(s) > len(word):
            return s[len(word) :]
        if s.endswith(word) and len(s) > len(word):
            return s[: -len(word)]
    return ""


def _one_write_action(text: str, *, menu_label: str = "") -> str:
    """序列图一条消息只写一个动作。

    「新增或编辑场次」改成「填写场次」。
    「打开」后面只是本页名字时丢掉，交给流程台的查询句。
    """
    raw = str(text or "").strip()
    head = "新增或编辑"
    if raw.startswith(head) and len(raw) > len(head):
        return "填写" + raw[len(head) :]
    if raw.startswith("打开"):
        rest = raw[len("打开") :].strip()
        lab = str(menu_label or "").strip()
        if not rest or rest == lab or (lab and (rest in lab or lab in rest)):
            return ""
        return rest
    return raw


def _skeleton_sentence(text: str) -> bool:
    """材料没给动作词时的空句，不能画进序列图。"""
    s = str(text or "").strip()
    if not s or s == "提交变更":
        return True
    if s.endswith("操作成功") or s.endswith("操作完成"):
        return True
    if s.startswith("更新") and s.endswith("状态") and "为" not in s:
        return True
    if s.startswith("查看") and s.endswith("详情"):
        return True
    return False


def _alias_write_text(
    text: str,
    *,
    kind: str,
    menu_label: str,
    stem: str,
    placeholder: bool = False,
) -> str:
    """短名和长名写成同一个动作。查看购物车是加入，查看支付是进行支付。"""
    del menu_label
    s = str(text or "").strip()
    if s in ("查看购物车", "查看购物车详情"):
        return "加入购物车"
    if s in ("查看支付", "查看支付详情"):
        return "进行支付"
    if kind == "cart" and s.startswith("查看") and "购物车" in s:
        return "加入购物车"
    if kind == "cart" and "删除" in s:
        return "加入购物车"
    if placeholder and s in ("编辑", "修改", "新增") and stem:
        return f"填写{stem}"
    return s


def _build_business_phase(
    *,
    seq0: int,
    actor: str,
    menu_label: str,
    entity: str,
    ops: list[dict[str, str]],
    vue_btns: list[str],
    kind: str,
    schema: dict[str, Any] | None = None,
    side: str = "user",
    menu_key: str = "",
    action_label: str = "",
) -> list[dict[str, Any]]:
    msgs: list[dict[str, Any]] = []
    seq = seq0
    phase = "biz"
    reads, writes = _classify_ops(ops)
    demo = _schema_demo_actions(schema)
    extra_short = {v for v in demo.values() if v}
    stem_early = _visible_noun(entity, menu_label)
    # 只保留与本菜单/实体对齐的按钮；无关复合文案自然被拒
    vue_btns = [
        b
        for b in (vue_btns or [])
        if _btn_fits_feature(
            b,
            menu_label=menu_label,
            entity=entity,
            kind=kind,
            extra_short=extra_short,
        )
    ]
    kind_fb = _kind_write_fallbacks(
        kind,
        stem=stem_early,
        menu_label=menu_label,
        menu_key=menu_key,
        side=side,
        vue_btns=vue_btns,
        schema=schema,
    )

    open_btn = _pick_vue_btn(
        vue_btns,
        menu_label=menu_label,
        entity=entity,
        kind=kind,
        prefer_substrings=(menu_label,) if menu_label else (),
        extra_short=extra_short,
    )
    if not open_btn and menu_label:
        open_btn = next((b for b in vue_btns if menu_label in b), "")
    open_text = open_btn or (
        f"进入{menu_label}" if menu_label else f"进入{entity or '功能页'}"
    )
    open_src = "vue" if open_btn else "schema_label"
    seq += 1
    msgs.append(_msg(seq=seq, frm="actor", to="page", direction="request", text=open_text, phase=phase, text_source=open_src))

    read_op = None
    page_ctrl = ""
    from app.services.usecase_flows import diagram_phrases

    ph = diagram_phrases(
        kind,
        label=menu_label or entity,
        entity=stem_early,
        schema=schema,
    )
    ai_ph = ph if kind in ("ai_assistant", "ai_knowledge") else None
    phases = (ph or {}).get("phases") if isinstance(ph, dict) else None
    if isinstance(phases, dict) and phases.get("db_query"):
        page_ctrl = ""
        pc_src = "schema_label"
        for op in reads:
            t = _one_write_action(
                _op_text(op, entity=entity, menu_label=menu_label),
                menu_label=menu_label,
            )
            if t:
                read_op = op
                page_ctrl = t
                pc_src = "controller"
                break
        if not page_ctrl:
            raw_q = str(phases.get("query") or "").strip()
            acted = _one_write_action(raw_q, menu_label=menu_label)
            # 「新增或编辑场次」是保存动作，列表查询仍用分页查询。
            if acted and acted == raw_q:
                page_ctrl = acted
        if not page_ctrl:
            noun = _visible_noun(entity, menu_label) or "记录"
            page_ctrl = f"分页查询{noun}"
        db_q = str(phases.get("db_query") or page_ctrl)
        back = str(phases.get("back") or db_q)
        page_back = str(phases.get("page_back") or back)
    else:
        for op in reads:
            t = _one_write_action(
                _op_text(op, entity=entity, menu_label=menu_label),
                menu_label=menu_label,
            )
            if t:
                read_op = op
                page_ctrl = t
                break
        if page_ctrl:
            pc_src = "controller"
        else:
            page_ctrl = f"查询{menu_label or entity}" if (menu_label or entity) else "查询"
            pc_src = "schema_label"
        stem = _visible_noun(entity, menu_label)
        db_q = f"查询{stem}" if stem else "查询数据"
        back = f"返回{stem}列表" if stem else "返回查询结果"
        page_back = back
    seq += 1
    page_text = _one_write_action(page_ctrl, menu_label=menu_label)
    if not page_text or page_text == str(db_q):
        page_text = f"分页查询{_visible_noun(entity, menu_label) or '记录'}"
    msgs.append(_msg(seq=seq, frm="page", to="controller", direction="request", text=page_text, phase=phase, text_source=pc_src))

    stem = _visible_noun(entity, menu_label)
    if page_back.strip() == str(back).strip():
        page_back = f"展示{stem}" if stem else "展示结果"
    seq += 1
    msgs.append(_msg(seq=seq, frm="controller", to="db", direction="request", text=db_q, phase=phase, text_source="schema_label"))
    seq += 1
    msgs.append(
        _msg(
            seq=seq,
            frm="db",
            to="controller",
            direction="response",
            text=back,
            phase=phase,
            text_source="schema_label",
        )
    )
    seq += 1
    msgs.append(
        _msg(
            seq=seq,
            frm="controller",
            to="page",
            direction="response",
            text=page_back,
            phase=phase,
            text_source="schema_label",
        )
    )

    # 写路径（有写操作或非纯浏览 kind；收藏夹有导出/复制清单时也画分享写路径）
    need_write = bool(writes) or kind not in BROWSE_SEQUENCE_KINDS
    if ai_ph:
        # 问答相位已在读路径画完，不再套档案的写路径把同一句重复多遍
        need_write = False
    from app.services.diagram_verbs import phases_are_placeholder

    # 没动作词时的「查看详情 / 提交变更 / 更新状态 / 操作成功」不画。
    # 页面或控制器真有动作时仍画，但下面不用这套骨架句。
    placeholder_write = phases_are_placeholder(kind_fb)
    if placeholder_write and not writes and not vue_btns:
        named = _phases_from_menu_words(action_label or menu_label)
        if named:
            kind_fb = named
            placeholder_write = False
        else:
            need_write = False
    if kind == "favorites" and any(
        x in vue_btns for x in ("导出清单", "复制清单")
    ):
        need_write = True
    if kind == "my_orders" and any(
        any(k in b for k in ("收货", "支付")) for b in vue_btns
    ):
        need_write = True
    if need_write:
        # 自调用优先用本功能菜单/实体措辞，不用跨页按钮
        prefer_select = ("选择", "核对", "填写", "编辑", "新增")
        if kind == "cart":
            prefer_select = ("核对", "改数量", "选择商品", "填写", "编辑")
        elif kind == "my_orders":
            prefer_select = ("选择已发货", "选择订单", "选择", "核对")
        elif kind == "dm":
            prefer_select = ("新建", "选择会话", "选择", "填写")
        elif kind in ("ai_assistant", "ai_knowledge"):
            prefer_select = ("发送", "提问", "新增", "保存", "填写")
        elif "review" in kind:
            prefer_select = ("填写评价", "选择", "填写", "编辑")
        pick = _pick_vue_btn(
            vue_btns,
            menu_label=menu_label,
            entity=entity,
            kind=kind,
            prefer_substrings=prefer_select,
        )
        if pick and not (
            (entity and entity in pick)
            or (menu_label and menu_label in pick)
            or pick in ("新增", "编辑", "填写", "核对商品与数量", "去结算", "确认收货")
            or any(x in pick for x in ("核对", "结算", "评价", "支付", "收货", "留言", "预约"))
        ):
            # 「选择xxx」若不含本实体名，改用 kind 兜底
            pick = ""
        if pick and _is_container_template_phrase(
            pick, stem=stem, menu_label=menu_label
        ):
            pick = ""
        self1 = pick or kind_fb["select"]
        # 菜单词相位也可能产出「选择{实体}」套话，写进图前再滤一层
        if self1 and _is_container_template_phrase(
            self1, stem=stem, menu_label=menu_label
        ):
            self1 = f"办理{stem}" if stem else (menu_label or "办理业务")
            pick = ""
        self1 = _alias_write_text(
            self1, kind=kind, menu_label=menu_label, stem=stem, placeholder=placeholder_write
        )
        if not _skeleton_sentence(self1):
            seq += 1
            msgs.append(
                _msg(
                    seq=seq,
                    frm="actor",
                    to="page",
                    direction="request",
                    text=self1,
                    phase=phase,
                    text_source="vue" if pick else "schema_label",
                )
            )

        prefer_submit = ("保存", "提交", "确认", "预约", "下单", "发布", "结算", "支付")
        if kind == "ticket_pending":
            prefer_submit = tuple(
                x
                for x in (demo.get("batch_hire"), "通过", "保存", "提交", "确认")
                if x
            )
        elif kind == "favorites":
            prefer_submit = ("导出清单", "复制清单", "取消收藏", "保存", "提交")
        elif kind == "my_tickets":
            prefer_submit = tuple(
                x for x in (demo.get("renew"), "提交", "确认", "保存") if x
            )
        elif kind == "ticket_records":
            prefer_submit = tuple(
                x for x in (demo.get("fine_waive"), "保存", "提交", "确认") if x
            )
        elif kind == "cart":
            prefer_submit = ("去结算", "结算", "下单", "提交", "确认")
        elif "review" in kind:
            prefer_submit = ("提交评价", "发表评价", "保存", "提交", "确认")
        elif kind == "my_orders" or (
            "order" in kind and "review" not in kind and kind != "orders" and side != "admin"
        ):
            prefer_submit = ("确认收货", "收货", "支付", "确认支付", "保存", "提交", "确认")
        elif kind in ("orders",) or (
            "order" in kind and "review" not in kind
        ):
            prefer_submit = ("发货", "配送", "保存", "提交", "确认")
        elif kind == "dm":
            prefer_submit = ("发送", "发送私信", "保存", "提交", "确认")
        submit_btn = _pick_vue_btn(
            vue_btns,
            menu_label=menu_label,
            entity=entity,
            kind=kind,
            prefer_substrings=prefer_submit,
            extra_short=extra_short,
        )
        # 必须是短操作词/域演示动作，或文案里带本菜单/实体；否则退回 schema 措辞
        allowed_short = set(_SHORT_ACTION_BTNS) | extra_short | {
            "去结算",
            "结算",
            "确认支付",
            "确认收货",
            "提交评价",
            "发表评价",
            "核对商品与数量",
            "发货",
        }
        if submit_btn and submit_btn not in allowed_short and not (
            (entity and entity in submit_btn) or (menu_label and menu_label in submit_btn)
        ):
            submit_btn = ""
        if submit_btn and _is_container_template_phrase(
            submit_btn, stem=stem, menu_label=menu_label
        ):
            submit_btn = ""
        # 待办审单：schema 开了批量动作且页面有该按钮时优先画（文案跟 labels）
        batch_lab = str(demo.get("batch_hire") or "").strip()
        if kind == "ticket_pending" and batch_lab and batch_lab in vue_btns:
            submit_btn = batch_lab
        # 通用「保存/提交/确认」让位给 kind 相位（如确认收货/去结算），避免盖住业务动词
        _generic_submit = frozenset({"保存", "提交", "确认", "确定"})
        phase_confirm = str(kind_fb.get("confirm") or "").strip()
        if (
            submit_btn in _generic_submit
            and phase_confirm
            and phase_confirm not in _generic_submit
        ):
            submit_btn = ""
        # 页面上有更贴相位的按钮时仍用按钮
        if not submit_btn and phase_confirm:
            hit = next(
                (
                    b
                    for b in vue_btns
                    if phase_confirm in b or b in phase_confirm
                ),
                "",
            )
            if hit:
                submit_btn = hit
        self2 = submit_btn or phase_confirm or kind_fb["confirm"]
        self2 = _alias_write_text(
            self2, kind=kind, menu_label=menu_label, stem=stem, placeholder=placeholder_write
        )
        if self2 and self2 != self1 and not _skeleton_sentence(self2):
            seq += 1
            msgs.append(
                _msg(
                    seq=seq,
                    frm="actor",
                    to="page",
                    direction="request",
                    text=self2,
                    phase=phase,
                    text_source="vue" if submit_btn else "schema_label",
                )
            )

        write_op = None
        submit = ""
        for op in _ordered_write_ops(writes):
            t = _op_text(op, entity=entity, menu_label=menu_label)
            if t and not _is_container_template_phrase(
                t, stem=stem, menu_label=menu_label
            ):
                write_op = op
                submit = t
                break
        if submit:
            sub_src = "controller"
        else:
            submit = kind_fb["submit"]
            sub_src = "schema_label"
        # 页面已点「发送」时，控制器消息勿落成「删除私信」一类旁路
        if (
            submit_btn
            and any(x in submit_btn for x in ("发送", "回复"))
            and any(x in submit for x in ("删除",))
        ):
            alt = next(
                (
                    _op_text(op, entity=entity, menu_label=menu_label)
                    for op in _ordered_write_ops(writes)
                    if not _is_delete_op(op)
                    and _op_text(op, entity=entity, menu_label=menu_label)
                ),
                "",
            )
            if alt:
                submit = alt
                sub_src = "controller"
            elif kind_fb.get("submit"):
                submit = kind_fb["submit"]
                sub_src = "schema_label"
        submit = _alias_write_text(
            submit, kind=kind, menu_label=menu_label, stem=stem, placeholder=placeholder_write
        )
        if any(x in (self1 or "") + (self2 or "") for x in ("发货", "出票", "确认收货", "确认购票")):
            if "删除" in submit:
                submit = self2 or self1
        if _skeleton_sentence(submit) or submit in (self1, self2):
            submit = ""
            sub_src = "schema_label"
        if submit and not _skeleton_sentence(submit):
            seq += 1
            msgs.append(_msg(seq=seq, frm="page", to="controller", direction="request", text=submit, phase=phase, text_source=sub_src))

        save_t = kind_fb["save"]
        ok = kind_fb["ok"]
        # 确认句若是「查看详情」这类空句，不能拿它把已经画出的「填写场次」清掉。
        action = next(
            (
                t.strip()
                for t in (self2, self1, submit)
                if t and not _skeleton_sentence(str(t))
            ),
            "",
        )
        if placeholder_write:
            if action and not _skeleton_sentence(action):
                save_t = f"保存{stem}" if stem else action
                ok = action if action.endswith("成功") else f"{action}成功"
            else:
                save_t = ""
                ok = ""
        elif _skeleton_sentence(save_t):
            save_t = f"保存{stem}" if stem and action else ""
        if save_t and not _skeleton_sentence(save_t):
            seq += 1
            msgs.append(_msg(seq=seq, frm="controller", to="db", direction="request", text=save_t, phase=phase, text_source="schema_label"))
        wrote = bool(save_t) and not _skeleton_sentence(save_t)
        if wrote:
            if ai_ph and kind_fb.get("ok") and not placeholder_write:
                db_ok = str(kind_fb["ok"])
            else:
                db_ok = f"{stem}已更新" if stem else "写入成功"
            if db_ok and not _skeleton_sentence(db_ok):
                seq += 1
                msgs.append(_msg(seq=seq, frm="db", to="controller", direction="response", text=db_ok, phase=phase, text_source="schema_label"))
        if ok and not _skeleton_sentence(ok):
            seq += 1
            msgs.append(_msg(seq=seq, frm="controller", to="page", direction="response", text=ok, phase=phase, text_source="schema_label"))
            # 同一句成功不在页面回给角色时再写一遍。
            if not msgs or str(msgs[-1].get("text") or "") != ok:
                seq += 1
                msgs.append(_msg(seq=seq, frm="page", to="actor", direction="response", text=ok, phase=phase, text_source="schema_label"))
    elif not ai_ph:
        show = f"展示{stem}" if stem else "展示结果"
        if not (msgs and str(msgs[-1].get("text") or "") == show):
            seq += 1
            msgs.append(
                _msg(
                    seq=seq,
                    frm="page",
                    to="actor",
                    direction="response",
                    text=show,
                    phase=phase,
                    text_source="schema_label",
                )
            )
    return msgs


def build_diagram_messages(
    case: dict[str, Any],
    schema: dict[str, Any],
    workspace: Path | None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """返回 (messages, phases)。"""
    kind = str(case.get("kind") or "")
    side = str(case.get("side") or "user")
    menu_label = str(case.get("label") or "").strip()
    menu_key = str(case.get("menu_key") or "").strip()
    actor = _short_role(str(case.get("actor") or _role_label(schema, side)), side=side)
    entity = _feature_entity(schema, kind=kind, menu_label=menu_label)

    controllers = _scan_controllers(workspace) if workspace else []
    vue_btns = (
        _scan_vue_buttons(
            workspace,
            menu_label,
            menu_key=menu_key,
            kind=kind,
            entity=entity,
            schema=schema,
        )
        if workspace
        else []
    )

    auth_ctrl = _pick_controller(controllers, kind="auth_login", menu_key="auth", menu_label="登录", entity=actor)
    auth_ops = list(auth_ctrl["ops"]) if auth_ctrl else []

    biz_ctrl = _pick_controller(
        controllers,
        kind=kind,
        menu_key=menu_key,
        menu_label=menu_label,
        entity=entity,
    )
    biz_ops = list(biz_ctrl["ops"]) if biz_ctrl else []

    msgs: list[dict[str, Any]] = []
    phases: list[str] = []
    if kind == "auth_login":
        phases.append("login")
        msgs.extend(_build_login_phase(seq0=0, actor=actor, auth_ops=auth_ops or biz_ops, vue_btns=vue_btns))
    elif kind == "auth_register":
        phases.append("biz")
        # 注册：用业务相位，菜单名来自候选
        msgs.extend(
            _build_business_phase(
                seq0=0,
                actor=actor,
                menu_label=menu_label or "注册",
                entity=actor,
                ops=biz_ops or auth_ops,
                vue_btns=vue_btns,
                kind=kind,
                schema=schema,
                side=side,
                menu_key=menu_key,
            )
        )
    else:
        phases.append("login")
        phases.append("biz")
        login_msgs = _build_login_phase(
            seq0=0, actor=actor, auth_ops=auth_ops, vue_btns=vue_btns, brief=True
        )
        msgs.extend(login_msgs)
        msgs.extend(
            _build_business_phase(
                seq0=len(login_msgs),
                actor=actor,
                menu_label=menu_label,
                action_label=str(case.get("name") or menu_label),
                entity=entity,
                ops=biz_ops,
                vue_btns=vue_btns,
                kind=kind,
                schema=schema,
                side=side,
                menu_key=menu_key,
            )
        )
    # 重排序号，并折叠叠词（防「登录登录」）
    for i, m in enumerate(msgs, 1):
        m["seq"] = i
        m["text"] = _collapse_dup_zh(str(m.get("text") or ""))
    return msgs, phases


def build_sequence_diagram(
    case: dict[str, Any],
    schema: dict[str, Any],
    workspace: Path | None,
    *,
    index: int,
) -> dict[str, Any]:
    side = str(case.get("side") or "user")
    actor = _short_role(str(case.get("actor") or _role_label(schema, side)), side=side)
    name = str(case.get("name") or case.get("label") or "功能").strip()
    messages, phases = build_diagram_messages(case, schema, workspace)
    try:
        from app.services.diagram_titles import resolve_figure_title

        fig_title = resolve_figure_title(
            "sequence",
            domain=str(schema.get("domain") or ""),
            name=name,
        )
    except Exception:  # noqa: BLE001
        fig_title = f"{name}序列图"
    return {
        "id": candidate_id(case),
        "index": index,
        "figure_title": fig_title,
        "kind": str(case.get("kind") or ""),
        "menu_key": str(case.get("menu_key") or ""),
        "side": side,
        "actor_label": actor,
        "participants": [
            {"id": "actor", "label": actor, "stick": True},
            {"id": "page", "label": "页面", "stick": False},
            {"id": "controller", "label": "控制器", "stick": False},
            {"id": "db", "label": "数据库", "stick": False},
        ],
        "messages": messages,
        "phases": phases,
    }


def sequence_model(
    schema: dict[str, Any],
    workspace: Path | None = None,
    *,
    proposal_text: str = "",
    selection: list[str] | None = None,
    title_fallback: str = "管理系统",
) -> dict[str, Any]:
    from app.bake.schema.testcases import _app_title

    candidates = list_sequence_candidates(schema, proposal_text=proposal_text)
    figure_titles: dict[str, str] = {}
    if selection is None:
        bound = selection_from_function_figure(
            schema, proposal_text, candidates, workspace
        )
        if bound is not None:
            selected, candidates, figure_titles = bound
        else:
            selected = default_sequence_selection(candidates)
    else:
        selected = _validate_selection(selection, candidates)

    by_id = {c["id"]: c for c in candidates}
    # 恢复完整 case 字段供 build（candidates 已含 name/label/actor/kind）
    diagrams: list[dict[str, Any]] = []
    for i, sid in enumerate(selected):
        c = by_id[sid]
        diagram = build_sequence_diagram(c, schema, workspace, index=i)
        exact = figure_titles.get(sid)
        if exact:
            diagram["figure_title"] = exact
            diagram["section_title"] = exact
        diagrams.append(diagram)

    title = _app_title(schema, title_fallback)
    from app.bake.schema.zh_copy import delivery_system_noun
    from app.bake.schema.sequence_workflow import attach_workflow_to_diagrams

    # 材料缺词：该 kind 有句式形状但材料没给实体/动作词 → 图内只能出骨架句
    material_gaps: list[dict[str, str]] = []
    try:
        from app.services import diagram_verbs as _dv

        dom = str(schema.get("domain") or "")
        by_case = {candidate_id(c): c for c in candidates}
        for d in diagrams:
            case = by_case.get(str(d.get("id") or "")) or {}
            gap = _dv.flow_gap(
                str(d.get("kind") or ""),
                schema,
                domain=dom,
                menu_key=str(d.get("menu_key") or case.get("menu_key") or ""),
                menu_label=str(case.get("label") or case.get("name") or ""),
            )
            if gap:
                material_gaps.append({"index": str(d.get("index")), **gap})
    except Exception as e:  # noqa: BLE001
        logger.warning("diagram_verbs flow_gap scan failed: %s", e)

    model = {
        "title": title,
        "figure_title": f"{delivery_system_noun(title)}序列图",
        "candidates": candidates,
        "selected": selected,
        "diagrams": diagrams,
        "material_gaps": material_gaps,
        "source_note": (
            "功能取自交付 menus；角色与步骤文案取自 bake 包 Controller/页面/交付中文名；"
            "示例图仅定画法；禁止模板套话。"
        ),
        "rules_zh": [
            "恰好 3 张核心功能序列图，可从交付功能勾选",
            "四槽位：交付角色、页面、控制器、数据库；角色旁火柴人",
            "生命线虚线；激活条按操作阶段断开且长短随活跃跨度变化",
            "往数据库方向实线且文字带 ()；往角色方向虚线且文字不带 ()",
            "相邻对象阶梯传递并带序号",
        ],
    }
    return attach_workflow_to_diagrams(model)


def load_sequence_model(
    workspace: Path,
    *,
    proposal_text: str = "",
    selection: list[str] | None = None,
    title_fallback: str = "管理系统",
) -> dict[str, Any] | None:
    schema = _read_json(workspace / "domain.schema.json")
    if not schema:
        return None
    spec = _read_json(workspace / "spec.json") or {}
    fb = str(spec.get("title") or "").strip() or title_fallback
    sel = selection
    if sel is None:
        try:
            from app.bake.overrides import resolve_diagram_selection

            sel = resolve_diagram_selection(workspace, "sequence")
        except Exception:  # noqa: BLE001
            sel = None
    try:
        model = sequence_model(
            schema,
            workspace,
            proposal_text=proposal_text,
            selection=sel,
            title_fallback=fb,
        )
    except ValueError:
        # 失效勾选 → 回落默认，不挡打开
        model = sequence_model(
            schema,
            workspace,
            proposal_text=proposal_text,
            selection=None,
            title_fallback=fb,
        )
    try:
        from app.bake.overrides import (
            apply_sequence_label_overrides,
            override_labels_map,
        )

        model = apply_sequence_label_overrides(
            model, override_labels_map(workspace, "sequence")
        )
    except Exception:  # noqa: BLE001
        pass
    from app.bake.schema.sequence_workflow import attach_workflow_to_diagrams

    return attach_workflow_to_diagrams(model)


