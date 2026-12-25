"""E-R 中文标签、角色展开与 LLM 补丁。

词表见 er_zh；本模块保留拼装与补丁逻辑。
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.bake.schema.er_zh import (  # noqa: F401
    _COL_SUFFIX_RULES,
    _COMMON_COL_ZH,
    _INFRA_TABLE_ZH,
    _STEM_ZH,
    _TABLE_PART_ZH,
)

_LATIN_RE = re.compile(r"[A-Za-z]")
# 中文短名里常见的技术缩写（AI知识 / FAQ条目）；剥掉后再查拉丁，避免自相矛盾
_ALLOWED_TECH_ACRONYM_RE = re.compile(
    r"(?<![A-Za-z])(?:AI|FAQ|API|ID|IP|URL|OCR|TTS|SMS|QR|JWT|SQL|PPT|LLM|SSE)(?![A-Za-z])",
    re.IGNORECASE,
)
_ER_LABELS_REL = Path("islands") / "er_labels.json"
# 联系基数：推断推荐 + 手改；仅允许论文常用记号
CARD_ALLOWED = frozenset({"1", "n", "m"})


def _camel_to_snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def _put_col(cols: dict[str, str], key: str, label: str) -> None:
    key = (key or "").strip()
    label = (label or "").strip()
    if not key or not label:
        return
    cols[key] = label
    snake = _camel_to_snake(key)
    if snake != key:
        cols[snake] = label


def _read_json_dict(path: Path | None) -> dict:
    if not path or not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return {}
    return data if isinstance(data, dict) else {}


def _labels_from_domain_schema(
    path: Path,
) -> tuple[dict[str, str], dict[str, str], dict[str, dict[str, str]], dict[str, str], dict[str, str]]:
    """从 domain.schema.json 抽：表名、公共列、按表列、联系名、FK 别名。

    联系名优先读 JSON 里的角色语义（verbs / roles），不要把连到用户的边都标成「用户」：
    - ticket.verbs.apply → 主单 username
    - ticket.verbs.approve → assignee_username（办理方角色动作）
    """
    tables: dict[str, str] = {}
    cols: dict[str, str] = {}
    by_table: dict[str, dict[str, str]] = {}
    rels: dict[str, str] = {}
    fk_aliases: dict[str, str] = {}
    data = _read_json_dict(path)
    if not data:
        return tables, cols, by_table, rels, fk_aliases

    labels = data.get("labels") if isinstance(data.get("labels"), dict) else {}
    # 论文 E-R 实体名固定用 er_zh「公告」；noticePageTitle 只给菜单/页面皮，不盖表名
    # entities.*.label 短名（评价/收藏）同理：不盖「订单评价」「收藏记录」

    # 列中文真源：词表 resolve(domain, skin)；labels 名词仅在皮维词条未迁入时兜底
    domain_id = str(data.get("domain") or "").strip()
    skin_id = ""
    try:
        from app.services.zh_lexicon import (
            column_zh_map,
            lexicon_skin_for_bake,
            resolve_zh,
        )

        skin_id = lexicon_skin_for_bake(domain=domain_id, schema=data)
        for ck, cz in column_zh_map(domain=domain_id, skin=skin_id).items():
            _put_col(cols, ck, cz)

        def _lex_skin_miss(col_key: str) -> bool:
            if not skin_id:
                return True
            scoped = resolve_zh(
                "column", col_key, domain=domain_id, skin=skin_id, for_bake=True
            )
            global_zh = resolve_zh("column", col_key, for_bake=True)
            return not scoped or scoped == global_zh

        hall_noun = str(labels.get("seatHallNoun") or "").strip()
        if hall_noun and _lex_skin_miss("hall_note"):
            _put_col(cols, "hall_note", f"{hall_noun}名称")
        org_noun = str(labels.get("seatOrgNoun") or "").strip()
        if org_noun and _lex_skin_miss("owner_username"):
            _put_col(cols, "owner_username", f"{org_noun}账号")
        pickup_lab = str(labels.get("pickupCodeLabel") or "").strip()
        if pickup_lab and _lex_skin_miss("pickup_code"):
            _put_col(cols, "pickup_code", pickup_lab)
        if (
            hall_noun or str(labels.get("cinemaSkin") or "").strip()
        ) and _lex_skin_miss("seller_note"):
            _put_col(cols, "seller_note", "场次说明")
    except Exception:  # noqa: BLE001
        hall_noun = str(labels.get("seatHallNoun") or "").strip()
        if hall_noun:
            _put_col(cols, "hall_note", f"{hall_noun}名称")
        org_noun = str(labels.get("seatOrgNoun") or "").strip()
        if org_noun:
            _put_col(cols, "owner_username", f"{org_noun}账号")
        pickup_lab = str(labels.get("pickupCodeLabel") or "").strip()
        if pickup_lab:
            _put_col(cols, "pickup_code", pickup_lab)
        if hall_noun or str(labels.get("cinemaSkin") or "").strip():
            _put_col(cols, "seller_note", "场次说明")

    menus = data.get("menus") if isinstance(data.get("menus"), dict) else {}
    for role_menus in menus.values():
        if not isinstance(role_menus, list):
            continue
        for item in role_menus:
            if not isinstance(item, dict):
                continue
            if item.get("key") == "category" and item.get("label"):
                lab = str(item["label"]).removesuffix("管理").strip() or str(item["label"])
                tables.setdefault("category", lab)

    for pf in data.get("profileFields") or []:
        if isinstance(pf, dict):
            _put_col(cols, str(pf.get("key") or ""), str(pf.get("label") or ""))

    # roles.*.label 区分门户角色；联系菱形用动词，避免再写实体名「用户」
    roles = data.get("roles") if isinstance(data.get("roles"), dict) else {}
    staff_lab = ""
    for rk in ("subadmin", "admin"):
        raw = roles.get(rk)
        if isinstance(raw, dict):
            staff_lab = _short_role_label(str(raw.get("label") or ""))
            if staff_lab:
                break

    entities = data.get("entities") or {}
    if not isinstance(entities, dict):
        return tables, cols, by_table, rels, fk_aliases

    archive_key = ""
    archive_label = ""
    for slot, ent in entities.items():
        if not isinstance(ent, dict):
            continue
        key = str(ent.get("key") or "").strip()
        label = str(ent.get("label") or "").strip()
        verbs = ent.get("verbs") if isinstance(ent.get("verbs"), dict) else {}
        apply = str(verbs.get("apply") or "").strip()
        approve = str(verbs.get("approve") or "").strip()
        # 表名可能是 key（repair）或 slot 别名（ticket）；联系/中文名两边都挂上
        name_aliases = {x for x in (key, slot if slot in ("ticket", "reservation") else "") if x}
        if key and label:
            base_lab = label.removesuffix("单") if label.endswith("单") else label
            for tname in name_aliases or {key}:
                infra_lab = str(_INFRA_TABLE_ZH.get(tname) or "").strip()
                # 开题槽位短名 ⊂ 词表实体名 → 留词表（评价 ↛ 盖 订单评价）
                if infra_lab and label != infra_lab and label in infra_lab:
                    er_lab = infra_lab
                else:
                    er_lab = label
                tables[tname] = er_lab
                stem = er_lab.removesuffix("单") if er_lab.endswith("单") else er_lab
                tables.setdefault(f"{tname}_log", f"{stem}日志")
                tables.setdefault(f"{tname}_attach", f"{stem}附件")
                tables.setdefault(f"{tname}_progress", f"{stem}进度")
        scoped = by_table.setdefault(key, {}) if key else {}
        for f in ent.get("fields") or []:
            if not isinstance(f, dict):
                continue
            fk = str(f.get("key") or "")
            fl = str(f.get("label") or "")
            if key:
                _put_col(scoped, fk, fl)
            if slot == "archive" and fk in ("category", "categoryId") and fl:
                tables.setdefault("category", fl)
        if apply:
            for tname in name_aliases:
                rels[tname] = apply
        if slot == "ticket" and approve:
            for tname in name_aliases:
                rels[f"{tname}::assignee_username"] = approve
                rels.setdefault("::assignee_username", approve)
        elif slot == "ticket" and staff_lab:
            for tname in name_aliases:
                rels.setdefault(f"{tname}::assignee_username", "办理")
                rels.setdefault("::assignee_username", "办理")
        if slot == "ticket":
            # followUp 皮：contactChannelLabel / nextFollowLabel → ER 列中文
            ch = str(ent.get("contactChannelLabel") or "").strip()
            if ch:
                _put_col(cols, "contact_channel", ch)
                if key:
                    _put_col(scoped, "contact_channel", ch)
            nf = str(ent.get("nextFollowLabel") or "").strip()
            if nf:
                _put_col(cols, "next_follow_at", nf)
                if key:
                    _put_col(scoped, "next_follow_at", nf)
        if slot == "archive" and key:
            archive_key, archive_label = key, label
            # 档案槽位「场馆名称/影厅名称」→ SQL hall_note；勿把「场馆类型」盖上去
            scoped = by_table.setdefault(key, {})
            for f in ent.get("fields") or []:
                if not isinstance(f, dict):
                    continue
                fl = str(f.get("label") or "").strip()
                if not fl:
                    continue
                if fl in ("场馆", "影厅") or fl.endswith("场馆名称") or fl.endswith("影厅名称"):
                    if "类型" in fl or "分类" in fl:
                        continue
                    _put_col(scoped, "hall_note", fl)
                    _put_col(cols, "hall_note", fl)

    # 单据表通用 FK：book_id / item_id → 档案实体编号
    if archive_key and archive_label:
        fk_aliases = {"archive": archive_key, "book": archive_key, "item": archive_key}
        for ticket_key, ent in entities.items():
            if ticket_key == "archive" or not isinstance(ent, dict):
                continue
            tk = str(ent.get("key") or "").strip()
            if not tk:
                continue
            scoped = by_table.setdefault(tk, {})
            for fk in ("book_id", "item_id", f"{archive_key}_id"):
                scoped.setdefault(fk, f"{archive_label}编号")
            # 日志表
            log_t = f"{tk}_log"
            tlab = tables.get(tk, tk)
            base_lab = tlab.removesuffix("单") if tlab.endswith("单") else tlab
            tables.setdefault(log_t, f"{base_lab}日志")
            by_table.setdefault(log_t, {})[f"{tk}_id"] = f"{tlab}编号"

    return tables, cols, by_table, rels, fk_aliases


def _short_role_label(lab: str) -> str:
    s = (lab or "").strip()
    if not s:
        return ""
    return re.split(r"[（(]", s, maxsplit=1)[0].strip() or s


def _domain_roles_bundle(
    path: Path | None,
) -> tuple[dict[str, str], bool, list[dict[str, str]]]:
    """角色中文名 + 任命开关 + worker 岗位列表 [{id,label}]。"""
    data = _read_json_dict(path)
    if not data:
        return {}, False, []
    roles = data.get("roles") if isinstance(data.get("roles"), dict) else {}
    out: dict[str, str] = {}
    for rid, raw in roles.items():
        if rid in ("staff_posts", "allowAppointFromUsers") or not isinstance(raw, dict):
            continue
        lab = _short_role_label(str(raw.get("label") or ""))
        if lab:
            out[str(rid)] = lab
    allow_appoint = bool(roles.get("allowAppointFromUsers"))
    posts = roles.get("staff_posts") if isinstance(roles.get("staff_posts"), list) else None
    if not posts:
        # 旧工作区 domain.schema 可能没落 staff_posts；从同目录 spec.json 取 domain 补作业岗
        domain = str(data.get("domain") or "").strip()
        archetype = data.get("archetype")
        arches = data.get("archetypes") if isinstance(data.get("archetypes"), list) else None
        if not domain and path is not None:
            spec = _read_json_dict(path.parent / "spec.json")
            domain = str(spec.get("domain") or "").strip()
            archetype = spec.get("archetype")
            arches = (
                spec.get("archetypes")
                if isinstance(spec.get("archetypes"), list)
                else None
            )
        if domain:
            try:
                from app.bake.staff_posts import staff_posts_for_domain

                posts = staff_posts_for_domain(domain, archetype, arches)
            except Exception:  # noqa: BLE001
                posts = []
            # 用岗位表校正子管文案（旧 JSON 可能把维修员误写进 subadmin）
            clerks = [p for p in (posts or []) if isinstance(p, dict) and p.get("kind") == "clerk"]
            if clerks and "subadmin" in out:
                clab = _short_role_label(str(clerks[0].get("label") or ""))
                if clab:
                    out["subadmin"] = clab
    workers: list[dict[str, str]] = []
    for p in posts or []:
        if not isinstance(p, dict) or p.get("kind") != "worker":
            continue
        pid = str(p.get("id") or "").strip()
        lab = _short_role_label(str(p.get("label") or ""))
        if pid and lab:
            workers.append({"id": pid, "label": lab})
    return out, allow_appoint, workers


def _via_to_role_id(via: str, roles: dict[str, str]) -> str:
    """外键列 → 门户角色：同一张 sys_user，总图拆成不同逻辑实体。"""
    via = via or ""
    staff = "subadmin" if "subadmin" in roles else ("admin" if "admin" in roles else "user")
    admin = "admin" if "admin" in roles else staff
    portal = "user" if "user" in roles else next(iter(roles), "user")
    if via in ("username", "uploaded_by", "uploader"):
        return portal
    if via in ("from_username", "to_username"):
        return portal
    if via == "operator":
        # 流水登记人多为管理侧
        return admin if "admin" in roles else staff
    if via in ("assignee_username", "handler_username"):
        return staff
    if via in ("publisher_username", "approver_username"):
        return admin
    if via.endswith("_username"):
        return staff
    return portal


def _appoint_or_govern(allow_appoint: bool) -> str:
    return "任命" if allow_appoint else "管辖"


def _role_hierarchy_relations(
    present: dict[str, str],
    *,
    allow_appoint: bool,
    worker_names: list[str] | None = None,
) -> list[dict]:
    """管理员↔岗位、管理员↔业务角色、作业岗派工（来自 roles/staff_posts）。"""
    out: list[dict] = []
    admin = present.get("admin")
    sub = present.get("subadmin")
    portal = present.get("user")
    workers = list(worker_names or [])
    govern = _appoint_or_govern(allow_appoint)
    if admin and sub:
        out.append(
            _rel_row_with_suggested(
                name=f"{admin}:staff",
                left=admin,
                right=sub,
                card_left="1",
                card_right="n",
                via="staff_post",
                label=govern,
            )
        )
    if admin and portal:
        out.append(
            _rel_row_with_suggested(
                name=f"{admin}:portal",
                left=admin,
                right=portal,
                card_left="1",
                card_right="n",
                via="role_manage",
                label="管理",
            )
        )
    for wname in workers:
        if admin:
            out.append(
                _rel_row_with_suggested(
                    name=f"{admin}:{wname}",
                    left=admin,
                    right=wname,
                    card_left="1",
                    card_right="n",
                    via="staff_kind_worker",
                    label=govern,
                )
            )
        if sub:
            out.append(
                _rel_row_with_suggested(
                    name=f"{sub}:{wname}",
                    left=sub,
                    right=wname,
                    card_left="1",
                    card_right="n",
                    via="dispatch_worker",
                    label="派工",
                )
            )
    return out


def _rel_row_with_suggested(
    *,
    name: str,
    left: str,
    right: str,
    card_left: str,
    card_right: str,
    via: str,
    label: str,
) -> dict:
    return {
        "name": name,
        "left": left,
        "right": right,
        "card_left": card_left,
        "card_right": card_right,
        "card_left_suggested": card_left,
        "card_right_suggested": card_right,
        "via": via,
        "label": label,
    }


def _norm_card(raw: Any) -> str:
    s = str(raw or "").strip().lower()
    return s if s in CARD_ALLOWED else ""


def relation_patch_key(r: dict) -> str:
    name = str(r.get("name") or "").strip()
    if name:
        return name
    return f"{r.get('left') or ''}|{r.get('right') or ''}|{r.get('via') or ''}"


def apply_relation_cards(model: dict, cards: dict[str, Any] | None) -> dict:
    """手改联系基数盖到 model；键=联系 name 或 left|right|via。"""
    if not isinstance(cards, dict) or not cards:
        return model
    for r in model.get("relations") or []:
        if not isinstance(r, dict):
            continue
        # 首次缺 suggested 时用当前推断垫上
        if not r.get("card_left_suggested"):
            r["card_left_suggested"] = str(r.get("card_left") or "1")
        if not r.get("card_right_suggested"):
            r["card_right_suggested"] = str(r.get("card_right") or "n")
        hit = cards.get(relation_patch_key(r)) or cards.get(str(r.get("name") or ""))
        if not isinstance(hit, dict):
            continue
        cl = _norm_card(hit.get("card_left"))
        cr = _norm_card(hit.get("card_right"))
        if cl:
            r["card_left"] = cl
        if cr:
            r["card_right"] = cr
    return model


def expand_user_role_entities(model: dict, domain_path: Path | None = None) -> dict:
    """总图用：按 JSON roles 拆逻辑实体，并补管理员↔岗位/业务角色/作业岗联系。"""
    roles, allow_appoint, workers = _domain_roles_bundle(domain_path)
    if not roles:
        return model
    tables = list(model.get("tables") or [])
    user = next((t for t in tables if isinstance(t, dict) and t.get("name") == "sys_user"), None)
    if not user:
        return model

    relations = [dict(r) for r in (model.get("relations") or []) if isinstance(r, dict)]
    needed: set[str] = set()
    for r in relations:
        for side in ("left", "right"):
            if str(r.get(side) or "") != "sys_user":
                continue
            rid = _via_to_role_id(str(r.get("via") or ""), roles)
            if rid not in roles:
                rid = next(iter(roles))
            needed.add(rid)
            r[side] = f"sys_user:{rid}"

    if not needed:
        return model

    # 有业务边时，把 JSON 里声明的门户/总管/子管都拉齐，才能画角色间联系
    for rid in ("user", "subadmin", "admin"):
        if rid in roles:
            needed.add(rid)

    order = {"user": 0, "subadmin": 1, "admin": 2}
    out_tables = [t for t in tables if not (isinstance(t, dict) and t.get("name") == "sys_user")]
    present: dict[str, str] = {}
    for rid in sorted(needed, key=lambda x: order.get(x, 9)):
        ent_name = f"sys_user:{rid}"
        present[rid] = ent_name
        out_tables.append(
            {
                "name": ent_name,
                "label": roles[rid],
                "role_of": "sys_user",
                "role_id": rid,
                "columns": list(user.get("columns") or []),
                "core_columns": list(user.get("core_columns") or []),
            }
        )
    worker_names: list[str] = []
    for w in workers:
        ent_name = f"sys_user:worker:{w['id']}"
        worker_names.append(ent_name)
        out_tables.append(
            {
                "name": ent_name,
                "label": w["label"],
                "role_of": "sys_user",
                "role_id": f"worker:{w['id']}",
                "staff_kind": "worker",
                "columns": list(user.get("columns") or []),
                "core_columns": list(user.get("core_columns") or []),
            }
        )
    # 物理表留给分图；总图无连线时会被滤掉
    out_tables.append(dict(user))
    relations.extend(
        _role_hierarchy_relations(
            present, allow_appoint=allow_appoint, worker_names=worker_names
        )
    )
    model = {**model, "tables": out_tables, "relations": relations}
    return scrub_relation_labels(model)

def _part_lab(part: str, tzh: dict[str, str]) -> str | None:
    return tzh.get(part) or _TABLE_PART_ZH.get(part)


def _table_zh(name: str, tzh: dict[str, str]) -> str:
    # tzh 已含 _INFRA_TABLE_ZH（见 schema_model）
    if name in tzh:
        return tzh[name]
    short = name.replace("sys_", "")
    if short != name and short in tzh:
        return tzh[short]
    for suffix, zh_suffix in (("_log", "日志"), ("_attach", "附件"), ("_progress", "进度")):
        if name.endswith(suffix):
            return f"{_table_zh(name[: -len(suffix)], tzh)}{zh_suffix}"
    if "_" in name:
        parts = name.split("_")
        labs = [_part_lab(p, tzh) for p in parts]
        if all(labs):
            return "".join(lab for lab in labs if lab)
    return short


def _stem_zh(stem: str, czh: dict[str, str]) -> str:
    return czh.get(stem) or _STEM_ZH.get(stem) or ""


def _col_zh(
    name: str,
    table: str,
    czh: dict[str, str],
    tcols: dict[str, dict[str, str]],
    tzh: dict[str, str],
) -> str:
    scoped = tcols.get(table) or {}
    if name in scoped:
        return scoped[name]
    if name in czh:
        return czh[name]
    if name.endswith("_id") and len(name) > 3:
        base = name[:-3]
        lab = _part_lab(base, tzh) or _stem_zh(base, czh)
        return f"{lab}编号" if lab else "关联编号"
    for suffix, default, fmt in _COL_SUFFIX_RULES:
        if name.endswith(suffix) and len(name) > len(suffix):
            stem = _stem_zh(name[: -len(suffix)], czh)
            return fmt.format(stem=stem) if stem else default
    if name.startswith("super_"):
        return "总管"
    if name.endswith("_editable"):
        return "可改资料"
    return name


def _rel_zh_from_via(via: str, right: str = "", left: str = "") -> str:
    """按外键列 + 子表定联系文案；动词真源=资产台 factory_er_rel_verb。"""
    from app.services.er_rel_verbs import resolve_er_rel_verb

    zh, _score = resolve_er_rel_verb(via or "", right or "", left or "")
    return zh or "关联"


def _apply_verb_label(verb: str, right_entity_label: str = "") -> str:
    """verbs.apply 作菱形名；与单据实体同名时加「提交」以免实体/联系撞名。"""
    verb = (verb or "").strip()
    if not verb:
        return ""
    right_lab = (right_entity_label or "").strip()
    if verb == right_lab or verb == right_lab.removesuffix("单"):
        if not verb.startswith("提交"):
            return f"提交{verb}"
    return verb


def _archive_ticket_rel_label(verb: str, right_entity_label: str = "") -> str:
    """档案→单据（book_id/item_id）：尽量用 apply 词干，撞名则用「对应」。"""
    verb = (verb or "").strip()
    right_lab = (right_entity_label or "").strip()
    stem = verb
    for prefix in ("提交", "申请"):
        if stem.startswith(prefix) and len(stem) > len(prefix):
            stem = stem[len(prefix) :]
            break
    if stem and stem not in {right_lab, right_lab.removesuffix("单")}:
        return stem
    return "对应"


def _rel_zh(
    name: str,
    via: str,
    left: str,
    right: str,
    tzh: dict[str, str],
    rzh: dict[str, str],
) -> str:
    """候选联系文案；domain.schema.json 的 verbs/角色列优先，撞实体名由 scrub 处理。"""
    _ = name
    _ = left
    via = via or ""
    right = right or ""
    right_lab = str(tzh.get(right) or "").strip()
    from app.services.er_rel_verbs import SPECIFIC_SCORE, resolve_er_rel_verb

    # 申请人：台内具体规则（加入/收藏）> verbs.apply > 实体名动作
    if via == "username":
        cat_zh, cat_score = resolve_er_rel_verb(via, right, left)
        if cat_zh and cat_score >= SPECIFIC_SCORE:
            return cat_zh
        if right == "cinema_seat":
            return "占座"
        if right in rzh:
            verb = _apply_verb_label(str(rzh[right] or ""), right_lab)
            if verb:
                return verb
        if right_lab and right not in {
            "sys_message",
            "sys_notice",
            "sys_guestbook",
            "sys_dm_message",
            "user_ledger",
            "cart_line",
            "user_favorite",
            "user_address",
        }:
            verb = _apply_verb_label(right_lab, right_lab)
            if verb:
                return verb
    # 办理方：材料 verbs.approve 优先于台内默认「办理」
    if via:
        for key in (f"{right}::{via}", f"::{via}"):
            verb = str(rzh.get(key) or "").strip()
            if verb:
                return verb
    # 档案→单据
    if via in ("book_id", "item_id") and right in rzh:
        return _archive_ticket_rel_label(str(rzh[right] or ""), right_lab)
    # 其余：上架/回复/进度…走资产台
    cat_zh, _cat_score = resolve_er_rel_verb(via, right, left)
    return cat_zh or "关联"


def _entity_label_set(model: dict, tzh: dict[str, str] | None = None) -> set[str]:
    """当前图里实体的中文名/表名。勿把词根词典整表塞进黑名单（会误杀「进度」等合法联系词）。"""
    out: set[str] = set()
    names: set[str] = set()
    for t in model.get("tables") or []:
        if not isinstance(t, dict):
            continue
        tname = str(t.get("name") or "").strip()
        if tname:
            names.add(tname)
            out.add(tname)
            short = tname.replace("sys_", "")
            if short:
                out.add(short)
        lab = str(t.get("label") or "").strip()
        if lab:
            out.add(lab)
    for k, v in (tzh or {}).items():
        if k in names:
            s = str(v or "").strip()
            if s:
                out.add(s)
    return out


_WEAK_REL_LABELS = frozenset({"", "关联", "归属"})


def scrub_relation_labels(
    model: dict,
    tzh: dict[str, str] | None = None,
    rzh: dict[str, str] | None = None,
    *,
    refresh_weak: bool = False,
) -> dict:
    """唯一闸门：把「实体名当联系名」打回按 via/子表生成的联系词。

    refresh_weak=True：裁切可见实体后调用——弱默认（关联/归属）按新 banned 重算，
    不覆盖人手写的非弱联系名。
    """
    tzh = dict(tzh or {})
    rzh = dict(rzh or {})
    # 模型当前实体标签优先（补丁后的「订单评价」盖过域槽位短名「评价」）
    for t in model.get("tables") or []:
        if isinstance(t, dict) and t.get("name") and t.get("label"):
            tzh[str(t["name"])] = str(t["label"])
    banned = _entity_label_set(model, tzh)
    for r in model.get("relations") or []:
        if not isinstance(r, dict):
            continue
        via = str(r.get("via") or "")
        left = str(r.get("left") or "")
        right = str(r.get("right") or "")
        name = str(r.get("name") or "")
        lab = str(r.get("label") or "").strip()
        need = (not lab) or (lab in banned) or (refresh_weak and lab in _WEAK_REL_LABELS)
        if not need:
            continue
        fixed = _rel_zh(name, via, left, right, tzh, rzh)
        if fixed in banned:
            fixed = _rel_zh_from_via(via, right, left)
        if fixed in banned:
            fixed = "关联"
        r["label"] = fixed
    return model


def looks_latin(text: str) -> bool:
    """展示文案仍含拉丁字母（英文漏网）。

    允许「AI知识」「FAQ条目」这类缩写+中文；整段英文 / Knowledge 仍算漏网。
    """
    stripped = _ALLOWED_TECH_ACRONYM_RE.sub("", text or "")
    return bool(_LATIN_RE.search(stripped))


def physical_table_name(name: str) -> str:
    """角色逻辑实体 → 物理表：sys_user:user / sys_user:worker:x → sys_user。"""
    s = (name or "").strip()
    if s.startswith("sys_user:"):
        return "sys_user"
    return s


def collect_english_gaps(model: dict) -> dict[str, list[dict[str, str]]]:
    """收集 E-R 模型里仍含英文的实体 / 属性 / 联系，供 ER Label Agent 补中文。"""
    tables: list[dict[str, str]] = []
    columns: list[dict[str, str]] = []
    relations: list[dict[str, str]] = []
    for t in model.get("tables") or []:
        if not isinstance(t, dict):
            continue
        tname = str(t.get("name") or "")
        tlab = str(t.get("label") or tname)
        if looks_latin(tlab):
            tables.append({"name": tname, "label": tlab})
        for c in t.get("columns") or []:
            if not isinstance(c, dict):
                continue
            cname = str(c.get("name") or "")
            clab = str(c.get("label") or cname)
            # 页面上没有这一列：留着英文，不送给补全去猜
            if c.get("page_missing"):
                continue
            if looks_latin(clab):
                columns.append({"table": tname, "name": cname, "label": clab})
    for r in model.get("relations") or []:
        if not isinstance(r, dict):
            continue
        rname = str(r.get("name") or "")
        rlab = str(r.get("label") or rname)
        if looks_latin(rlab):
            relations.append(
                {
                    "name": rname,
                    "label": rlab,
                    "left": str(r.get("left") or ""),
                    "right": str(r.get("right") or ""),
                    "via": str(r.get("via") or ""),
                }
            )
    return {"tables": tables, "columns": columns, "relations": relations}


def count_er_gaps(gaps: dict[str, list] | None) -> int:
    return sum(len((gaps or {}).get(k) or []) for k in ("tables", "columns", "relations"))


def count_er_patch_fills(patch: dict | None) -> int:
    p = patch or {}
    cards = p.get("relation_cards") or {}
    n_cards = sum(
        1
        for v in cards.values()
        if isinstance(v, dict) and (_norm_card(v.get("card_left")) or _norm_card(v.get("card_right")))
    )
    return (
        len(p.get("tables") or {})
        + sum(len(v) for v in (p.get("columns") or {}).values() if isinstance(v, dict))
        + len(p.get("relations") or {})
        + n_cards
    )


def _sanitize_zh_label(raw: str, *, fallback: str, max_len: int = 16) -> str:
    s = (raw or "").strip().replace("\n", "").replace("\r", "")
    s = re.sub(r"\s+", "", s)
    if not s or looks_latin(s):
        return fallback
    return s[:max_len]


def sanitize_er_label_patch(
    data: dict | None,
    gaps: dict[str, list[dict[str, str]]] | None = None,
) -> dict:
    """清洗补丁；若给 gaps 则只保留缺口内的键，且拒绝拉丁字母标签。

    列补丁：sys_user:user 等逻辑实体键归并到物理表 sys_user（同表同列）。
    表补丁：保留 sys_user:role，供展开后盖角色实体名。
    """
    data = data or {}
    allowed_tables = {g["name"] for g in (gaps or {}).get("tables") or []} if gaps else None
    allowed_cols = (
        {
            (physical_table_name(g["table"]), g["name"])
            for g in (gaps or {}).get("columns") or []
        }
        if gaps
        else None
    )
    allowed_rels = {g["name"] for g in (gaps or {}).get("relations") or []} if gaps else None

    tables_out: dict[str, str] = {}
    for k, v in (data.get("tables") or {}).items():
        key = str(k).strip()
        if not key or (allowed_tables is not None and key not in allowed_tables):
            continue
        lab = _sanitize_zh_label(str(v or ""), fallback="", max_len=16)
        if lab:
            tables_out[key] = lab

    columns_out: dict[str, dict[str, str]] = {}
    raw_cols = data.get("columns") or {}
    if isinstance(raw_cols, dict):
        for tk, cols in raw_cols.items():
            if not isinstance(cols, dict):
                continue
            tname = physical_table_name(str(tk).strip())
            if not tname:
                continue
            bucket = columns_out.setdefault(tname, {})
            for ck, lab in cols.items():
                cname = str(ck).strip()
                if not cname or (
                    allowed_cols is not None and (tname, cname) not in allowed_cols
                ):
                    continue
                text = _sanitize_zh_label(str(lab or ""), fallback="", max_len=16)
                if text:
                    bucket[cname] = text
            if not bucket:
                columns_out.pop(tname, None)

    relations_out: dict[str, str] = {}
    for k, v in (data.get("relations") or {}).items():
        key = str(k).strip()
        if not key or (allowed_rels is not None and key not in allowed_rels):
            continue
        lab = _sanitize_zh_label(str(v or ""), fallback="", max_len=12)
        if lab:
            relations_out[key] = lab

    cards_out: dict[str, dict[str, str]] = {}
    raw_cards = data.get("relation_cards") or {}
    if isinstance(raw_cards, dict):
        for k, v in raw_cards.items():
            key = str(k).strip()
            if not key or not isinstance(v, dict):
                continue
            if allowed_rels is not None and key not in allowed_rels:
                continue
            cl = _norm_card(v.get("card_left"))
            cr = _norm_card(v.get("card_right"))
            if not cl and not cr:
                continue
            row: dict[str, str] = {}
            if cl:
                row["card_left"] = cl
            if cr:
                row["card_right"] = cr
            cards_out[key] = row

    return {
        "tables": tables_out,
        "columns": columns_out,
        "relations": relations_out,
        "relation_cards": cards_out,
    }


def apply_er_label_patch(
    model: dict,
    patch: dict | None,
    *,
    col_zh_priority: dict[str, str] | None = None,
) -> dict:
    """把 {tables, columns, relations, relation_cards} 补丁盖到 schema model 上。

    列名优先级：col_zh_priority（词表 domain×skin 解析结果）> 工厂 COMMON > 手工/LLM 补丁。
    禁止 COMMON 全局默认盖掉皮维词条（如演艺皮 hall_note=场馆名称）。
    """
    clean = sanitize_er_label_patch(patch)
    if (
        not clean["tables"]
        and not clean["columns"]
        and not clean["relations"]
        and not clean.get("relation_cards")
    ):
        return scrub_relation_labels(model)
    tmap = clean["tables"]
    cmap = {
        (tk, ck): lab
        for tk, cols in clean["columns"].items()
        for ck, lab in cols.items()
    }
    rmap = clean["relations"]
    # 交付词盖 COMMON；无交付词时仍用 COMMON 压住坏补丁
    factory_cols = {**_COMMON_COL_ZH, **(col_zh_priority or {})}

    for t in model.get("tables") or []:
        if not isinstance(t, dict):
            continue
        tname = str(t.get("name") or "")
        if tname in tmap:
            t["label"] = tmap[tname]
        for bucket in ("columns", "core_columns", "own_columns"):
            for c in t.get(bucket) or []:
                if not isinstance(c, dict):
                    continue
                cname = str(c.get("name") or "")
                if cname in factory_cols:
                    c["label"] = factory_cols[cname]
                    continue
                key = (tname, cname)
                if key in cmap:
                    c["label"] = cmap[key]
    for r in model.get("relations") or []:
        if not isinstance(r, dict):
            continue
        rname = str(r.get("name") or "")
        via = str(r.get("via") or "")
        left = str(r.get("left") or "")
        right = str(r.get("right") or "")
        cand = rmap.get(rname) or rmap.get(f"{left}|{right}|{via}")
        if cand:
            r["label"] = cand
    apply_relation_cards(model, clean.get("relation_cards"))
    # 联系撞实体名统一在此打回，不在上面再拦一遍
    return scrub_relation_labels(model)


def merge_er_label_patch(*parts: dict | None, mode: str | None = None) -> dict:
    """按顺序合并多份补丁（后者覆盖同键）；只保留纯中文标签 / 合法基数。"""
    tables: dict[str, str] = {}
    columns: dict[str, dict[str, str]] = {}
    relations: dict[str, str] = {}
    relation_cards: dict[str, dict[str, str]] = {}
    last_mode = "llm"
    for part in parts:
        if not part:
            continue
        if part.get("mode"):
            last_mode = str(part["mode"])
        clean = sanitize_er_label_patch(part)
        tables.update(clean["tables"])
        for tk, cols in clean["columns"].items():
            columns.setdefault(str(tk), {}).update(cols)
        relations.update(clean["relations"])
        for rk, card in (clean.get("relation_cards") or {}).items():
            if isinstance(card, dict):
                relation_cards[str(rk)] = dict(card)
    return {
        "mode": mode or last_mode,
        "tables": tables,
        "columns": columns,
        "relations": relations,
        "relation_cards": relation_cards,
    }


def er_labels_path(workspace: Path) -> Path:
    return workspace / _ER_LABELS_REL


def load_er_label_patch(workspace: Path) -> dict:
    return _read_json_dict(er_labels_path(workspace))


def save_er_label_patch(workspace: Path, patch: dict) -> Path:
    path = er_labels_path(workspace)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "mode": patch.get("mode") or "llm",
        "tables": patch.get("tables") or {},
        "columns": patch.get("columns") or {},
        "relations": patch.get("relations") or {},
        "relation_cards": patch.get("relation_cards") or {},
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def apply_manual_er_labels(workspace: Path, incoming: dict | None) -> dict:
    """人工补/改中文名与联系基数：写入 islands/er_labels.json，列 COMMENT 回写 SQL。

    列名英文标识符不动。返回最新 schema 模型与缺口统计。
    联系名：两端实体须在当前模型表集合中（看得见才能写名）。
    """
    from app.bake.schema.er_model import build_schema_model
    from app.services.zh_lexicon import write_column_comment_in_sql

    incoming = incoming or {}
    clean = sanitize_er_label_patch(incoming)
    n_in = count_er_patch_fills(incoming if isinstance(incoming, dict) else {})
    n_ok = count_er_patch_fills(clean)
    if n_in > 0 and n_ok == 0:
        raise ValueError("中文名须为纯中文短名，基数仅允许 1/n/m")
    if n_ok == 0:
        raise ValueError("没有可保存的中文名或联系类型")

    # 先建一次模型，校验「联系名」对应边两端实体可见
    probe = build_schema_model(workspace, with_er_patch=True)
    if not probe:
        raise FileNotFoundError("未找到 sql/schema.sql")
    visible = {
        str(t.get("name") or "").strip()
        for t in (probe.get("tables") or [])
        if isinstance(t, dict) and t.get("name")
    }
    by_key = {
        relation_patch_key(r): r
        for r in (probe.get("relations") or [])
        if isinstance(r, dict)
    }
    for rkey in clean.get("relations") or {}:
        edge = by_key.get(rkey)
        if not edge:
            raise ValueError(f"联系「{rkey}」不在当前图，无法写名")
        left = str(edge.get("left") or "").strip()
        right = str(edge.get("right") or "").strip()
        if left not in visible or right not in visible:
            raise ValueError(f"联系「{rkey}」两端实体不可见，不能写名")
    for rkey in clean.get("relation_cards") or {}:
        edge = by_key.get(rkey)
        if not edge:
            raise ValueError(f"联系「{rkey}」不在当前图，无法改类型")
        left = str(edge.get("left") or "").strip()
        right = str(edge.get("right") or "").strip()
        if left not in visible or right not in visible:
            raise ValueError(f"联系「{rkey}」两端实体不可见，不能改类型")

    merged = merge_er_label_patch(
        load_er_label_patch(workspace),
        {**clean, "mode": "manual"},
        mode="manual",
    )
    save_er_label_patch(workspace, merged)

    # 列中文 → schema.sql COMMENT（老师可见）
    sql_path = workspace / "sql" / "schema.sql"
    if sql_path.is_file():
        sql = sql_path.read_text(encoding="utf-8", errors="ignore")
        cols_patch = clean.get("columns") if isinstance(clean.get("columns"), dict) else {}
        for table, cmap in cols_patch.items():
            if not isinstance(cmap, dict):
                continue
            for col, zh in cmap.items():
                if zh:
                    sql = write_column_comment_in_sql(
                        sql, table=str(table), column=str(col), zh=str(zh)
                    )
        sql_path.write_text(sql, encoding="utf-8")

    model = build_schema_model(workspace, with_er_patch=True)
    if not model:
        raise FileNotFoundError("未找到 sql/schema.sql")
    gaps = collect_english_gaps(model)
    return {
        "model": model,
        "patch": merged,
        "er_gap_count": count_er_gaps(gaps),
        "filled": count_er_patch_fills(merged),
    }
