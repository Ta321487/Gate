"""一对一私信（dm）：短轮询会话，非站内信、非留言板、非 WebSocket。

默认挂 DOM-DATING；论坛等域开题写「私信/私聊」等再扫入。
商城/点餐：开题写「客服」即挂（单店=平台客服选人；写明商家/多店才收窄为店铺客服）。
纯「智能客服」走 AI 岛，不由此挂私信。
"""

from __future__ import annotations

import re
from typing import Any

from app.bake.proposal_lexicon import pattern_mentioned

DM_CAP = "dm"

DM_PEER_ALL = "all"
DM_PEER_MERCHANT = "merchant"

_TRADE_CS_DOMAINS = frozenset({"DOM-SHOP", "DOM-FOOD"})

_DM_SIGNALS = re.compile(
    r"(?:实时|即时)?私信|一对一(?:私信|聊天|私聊)|私聊|在线聊天|站内聊天|private\s*chat|\bDM\b",
    re.IGNORECASE,
)

# 留言模块里写「与管理员/用户沟通」：交易壳要一对一会话，不只留言板回复
_ADMIN_CHAT_SIGNALS = re.compile(
    r"与管理员沟通|和管理员沟通|向管理员沟通|与用户沟通|和用户沟通"
)

_DM_MERCHANT_PEER_SIGNALS = re.compile(
    r"(?:与|跟|向)商家(?:在线)?(?:沟通|咨询|联系|聊天|私信)|"
    r"商家(?:在线)?(?:客服|沟通|咨询)|"
    r"店铺客服|店家客服|商家客服|"
    r"客服(?:模块|功能)?[（(]?[^）)\n]{0,24}商家|"
    r"联系(?:店铺|商家|店家)|"
    r"在线(?:咨询|沟通)商家",
    re.IGNORECASE,
)

# 去掉 AI 岛说法后仍含「客服」→ 交易壳挂私信客服（对齐 opening_align 的「客服」）
_AI_CS_PHRASES = re.compile(
    r"智能客服|AI(?:智能)?客服|大模型客服|机器人客服",
    re.IGNORECASE,
)

_USER_PEER_CHAT = re.compile(
    r"用户(?:之间|互)?(?:私信|私聊|互聊)|站内私信|会员互聊",
)

_DEFAULT_DOMAINS = frozenset({"DOM-DATING"})

_DM_OOS_NAMES = frozenset({"实时私信", "即时私信", "一对一私信", "私信"})


def scan_dm(text: str) -> bool:
    return pattern_mentioned(text or "", _DM_SIGNALS, ignore_contrast=True)


def scan_dm_merchant_peers(text: str) -> bool:
    return pattern_mentioned(text or "", _DM_MERCHANT_PEER_SIGNALS, ignore_contrast=True)


def scan_admin_dialogue(text: str) -> bool:
    """留言里点名和总管或用户沟通，交易壳挂一对一会话。"""
    return pattern_mentioned(text or "", _ADMIN_CHAT_SIGNALS, ignore_contrast=True)


def scan_trade_customer_service(text: str) -> bool:
    """交易壳开题是否点名人工/平台客服（不含纯智能客服）。"""
    raw = text or ""
    if "客服" not in raw:
        return False
    stripped = _AI_CS_PHRASES.sub("", raw)
    return "客服" in stripped


def _user_peer_chat_mentioned(text: str) -> bool:
    return bool(_USER_PEER_CHAT.search(text or ""))


def resolve_dm_peer_mode(
    proposal_text: str = "",
    *,
    domain: str | None = None,
) -> str:
    if scan_dm_merchant_peers(proposal_text):
        return DM_PEER_MERCHANT
    # 多店商城：开题写「客服」且未写用户互聊/站内私信 → 默认店铺客服
    if (domain or "") == "DOM-SHOP":
        from app.bake.scene_scan import scan_shop_marketplace

        blob = proposal_text or ""
        if scan_shop_marketplace("", blob) or scan_shop_marketplace(blob, blob):
            if scan_trade_customer_service(blob) and not _user_peer_chat_mentioned(blob):
                return DM_PEER_MERCHANT
    return DM_PEER_ALL


def want_dm_cs_labels(
    proposal_text: str = "",
    *,
    domain: str | None = None,
    peer_mode: str = DM_PEER_ALL,
) -> bool:
    """菜单/页眉用「客服」而非「私信」：店铺客服，或交易壳点名客服且非用户互聊。"""
    if peer_mode == DM_PEER_MERCHANT:
        return True
    if (domain or "") in _TRADE_CS_DOMAINS and scan_trade_customer_service(proposal_text):
        return not _user_peer_chat_mentioned(proposal_text)
    if (domain or "") in _TRADE_CS_DOMAINS and scan_admin_dialogue(proposal_text):
        return not _user_peer_chat_mentioned(proposal_text)
    return False


def dm_wanted(
    *,
    domain: str | None,
    capabilities: list[str] | None = None,
    proposal_text: str = "",
) -> bool:
    caps = list(capabilities or [])
    if DM_CAP in caps:
        return True
    domain = domain or ""
    if domain in _DEFAULT_DOMAINS:
        return True
    if domain in _TRADE_CS_DOMAINS:
        from app.bake.scene_scan import scan_shop_marketplace

        if domain == "DOM-SHOP" and scan_shop_marketplace(proposal_text, proposal_text):
            return True
        if scan_dm_merchant_peers(proposal_text):
            return True
        if scan_trade_customer_service(proposal_text):
            return True
        if scan_admin_dialogue(proposal_text):
            return True
    return scan_dm(proposal_text)


def merge_dm_capabilities(
    caps: list[str],
    proposal_text: str = "",
    *,
    domain: str | None = None,
    force: bool = False,
) -> list[str]:
    out = list(caps or [])
    want = force or dm_wanted(
        domain=domain,
        capabilities=out,
        proposal_text=proposal_text,
    )
    if want and DM_CAP not in out:
        out.append(DM_CAP)
    return out


def _strip_dm_oos(spec: dict[str, Any]) -> None:
    oos = [x for x in (spec.get("out_of_mvp") or []) if str(x) not in _DM_OOS_NAMES]
    spec["out_of_mvp"] = oos
    keep = []
    for f in spec.get("features") or []:
        if not isinstance(f, dict):
            keep.append(f)
            continue
        if f.get("status") == "out_of_mvp" and str(f.get("name") or "").split("（")[0] in _DM_OOS_NAMES:
            continue
        keep.append(f)
    spec["features"] = keep


def _dm_label_bundle(*, merchant: bool, use_cs: bool) -> dict[str, str]:
    if merchant:
        return {
            "dmPageTitle": "客服",
            "dmPageLead": "与店铺商家一对一沟通，打开会话后自动刷新新消息。",
            "dmNewTitle": "联系商家客服",
            "dmPeerPlaceholder": "选择店铺商家",
            "dmEmptyPeers": "暂无会话，点「新建」选店铺商家。",
            "dmEmptyChat": "选择左侧会话，或新建联系商家。",
            "dmMerchantPageLead": "回复买家咨询，打开会话后自动刷新新消息。",
            "dmMerchantNewTitle": "联系买家",
            "dmMerchantPeerPlaceholder": "选择买家账号",
            "dmMerchantEmptyPeers": "暂无会话，买家发起咨询后会出现在这里；也可点「新建」选买家。",
            "dmMerchantEmptyChat": "选择左侧会话，或新建联系买家。",
            "dmPlatformPageLead": "查看与回复用户、商家咨询，打开会话后自动刷新新消息。",
            "dmPlatformNewTitle": "联系用户或商家",
            "dmPlatformPeerPlaceholder": "选择用户或商家账号",
            "dmPlatformEmptyPeers": "暂无会话，用户或商家发起咨询后会出现在这里；也可点「新建」选人。",
            "dmPlatformEmptyChat": "选择左侧会话，或新建联系用户/商家。",
        }
    if use_cs:
        return {
            "dmPageTitle": "客服",
            "dmPageLead": "与平台客服一对一沟通，打开会话后自动刷新新消息。",
            "dmNewTitle": "联系客服",
            "dmPeerPlaceholder": "选择客服账号",
            "dmEmptyPeers": "暂无会话，点「新建」选客服开聊。",
            "dmEmptyChat": "选择左侧会话，或新建联系客服。",
            "dmMerchantPageLead": "回复用户咨询，打开会话后自动刷新新消息。",
            "dmMerchantNewTitle": "联系用户",
            "dmMerchantPeerPlaceholder": "选择用户账号",
            "dmMerchantEmptyPeers": "暂无会话，用户发起咨询后会出现在这里；也可点「新建」选用户。",
            "dmMerchantEmptyChat": "选择左侧会话，或新建联系用户。",
            "dmPlatformPageLead": "查看与回复用户、商家咨询，打开会话后自动刷新新消息。",
            "dmPlatformNewTitle": "联系用户或商家",
            "dmPlatformPeerPlaceholder": "选择用户或商家账号",
            "dmPlatformEmptyPeers": "暂无会话，用户或商家发起咨询后会出现在这里；也可点「新建」选对方。",
            "dmPlatformEmptyChat": "选择左侧会话，或新建联系用户/商家。",
        }
    return {
        "dmPageTitle": "私信",
        "dmPageLead": "与其他用户一对一沟通，打开会话后自动刷新新消息。",
        "dmNewTitle": "新建私信",
        "dmPeerPlaceholder": "选择对方账号",
        "dmEmptyPeers": "暂无会话，点「新建」选人开聊。",
        "dmEmptyChat": "选择左侧会话，或新建私信。",
        "dmMerchantPageLead": "与用户一对一沟通，打开会话后自动刷新新消息。",
        "dmMerchantNewTitle": "联系用户",
        "dmMerchantPeerPlaceholder": "选择用户账号",
        "dmMerchantEmptyPeers": "暂无会话，点「新建」选用户开聊。",
        "dmMerchantEmptyChat": "选择左侧会话，或新建联系用户。",
        "dmPlatformPageLead": "查看与回复用户、商家咨询，打开会话后自动刷新新消息。",
        "dmPlatformNewTitle": "联系用户或商家",
        "dmPlatformPeerPlaceholder": "选择用户或商家账号",
        "dmPlatformEmptyPeers": "暂无会话，用户或商家发起咨询后会出现在这里；也可点「新建」选对方。",
        "dmPlatformEmptyChat": "选择左侧会话，或新建联系用户/商家。",
    }


def _ensure_dm_menu_entries(
    schema: dict[str, Any],
    *,
    use_cs: bool,
    clerk_only: bool = False,
) -> None:
    """挂 user + admin 的 dm 菜单。

    clerk_only：店铺客服（多店买卖家通道）——管理端入口只给商家岗，
    平台总管不挂客服（材料：管理员走留言反馈）。菜单项仍留在 admin 列表，
    供 merchant_ops 岗包装载；前端用 clerkOnly 对超管隐藏。
    """
    from app.bake.schema.menu_utils import ensure_menu

    menus = schema.setdefault("menus", {})
    user = menus.setdefault("user", [])
    admin = menus.setdefault("admin", [])
    item = {"key": "dm", "label": "客服" if use_cs else "私信"}
    if not any(m.get("key") == "dm" for m in user):
        placed = False
        for before in ("messages", "profile", "content"):
            if any(m.get("key") == before for m in user):
                ensure_menu(user, "dm", item, before_key=before)
                placed = True
                break
        if not placed:
            user.append(item)
    else:
        for m in user:
            if isinstance(m, dict) and m.get("key") == "dm" and use_cs:
                m["label"] = "客服"
    admin_item = {
        "key": "dm",
        "label": "客服" if use_cs else "私信",
        "superOnly": False,
        "clerkOnly": bool(clerk_only),
    }
    if not any(isinstance(m, dict) and m.get("key") == "dm" for m in admin):
        placed = False
        for before in ("guestbook", "orders", "order_reviews", "content", "users"):
            if any(isinstance(m, dict) and m.get("key") == before for m in admin):
                ensure_menu(admin, "dm", admin_item, before_key=before)
                placed = True
                break
        if not placed:
            admin.append(admin_item)
    else:
        for m in admin:
            if isinstance(m, dict) and m.get("key") == "dm":
                m["label"] = "客服" if use_cs else "私信"
                m["superOnly"] = False
                m["clerkOnly"] = bool(clerk_only)
    ents = schema.setdefault("entities", {})
    if "dm" not in ents:
        ents["dm"] = {
            "key": "dm",
            "label": "客服" if use_cs else "私信",
            "labelPlural": "客服" if use_cs else "私信",
        }


def attach_dm_menus(
    schema: dict[str, Any],
    *,
    peer_mode: str = DM_PEER_ALL,
    cs_labels: bool = False,
) -> None:
    merchant = peer_mode == DM_PEER_MERCHANT
    use_cs = merchant or cs_labels
    # 店铺客服：总管无客服菜单；商家岗仍见（对齐开题/任务书双轨）
    _ensure_dm_menu_entries(schema, use_cs=use_cs, clerk_only=merchant)
    labels = schema.setdefault("labels", {})
    labels.update(_dm_label_bundle(merchant=merchant, use_cs=use_cs))


def sync_dm_surface_from_caps(schema: dict[str, Any]) -> None:
    """收束：dm 已开则菜单/店铺客服旗标齐；皮文案只补缺省（不覆盖 opening_align）。"""
    if not isinstance(schema, dict):
        return
    if DM_CAP not in set(schema.get("capabilities") or []):
        return
    # 多店商城有 dm 但未落 dmShopCs 时，按店铺客服收口（与 resolve_dm_peer_mode 默认同向）
    if not schema.get("dmShopCs") and schema.get("shopMarketplace"):
        schema["dmShopCs"] = True
    merchant = bool(schema.get("dmShopCs"))
    labels = schema.setdefault("labels", {})
    cs_labels = (not merchant) and str(labels.get("dmPageTitle") or "") == "客服"
    use_cs = merchant or cs_labels
    _ensure_dm_menu_entries(schema, use_cs=use_cs, clerk_only=merchant)
    for k, v in _dm_label_bundle(merchant=merchant, use_cs=use_cs).items():
        labels.setdefault(k, v)


def apply_dm_to_spec(spec: dict[str, Any], proposal_text: str = "") -> dict[str, Any]:
    domain = spec.get("domain")
    caps = merge_dm_capabilities(
        list(spec.get("capabilities") or []),
        proposal_text,
        domain=domain,
    )
    spec = {**spec, "capabilities": caps}
    schema = dict(spec.get("schema") or {})
    schema["capabilities"] = caps
    peer_mode = resolve_dm_peer_mode(proposal_text, domain=domain)
    cs_labels = want_dm_cs_labels(
        proposal_text, domain=domain, peer_mode=peer_mode
    )

    if DM_CAP in caps:
        # 学生包只认业务布尔：店铺客服选人（多店）；单店客服仍 peer=all，仅文案为客服
        schema["dmShopCs"] = peer_mode == DM_PEER_MERCHANT
        schema.pop("dmPeerMode", None)
        attach_dm_menus(schema, peer_mode=peer_mode, cs_labels=cs_labels)
        from app.bake.gate_contracts import merge_dm_gate

        gate = dict(spec.get("gate") or {})
        spec["gate"] = merge_dm_gate(gate, caps)

        _strip_dm_oos(spec)

        features = list(spec.get("features") or [])
        names = {f.get("name") for f in features if isinstance(f, dict)}
        if peer_mode == DM_PEER_MERCHANT:
            feat_name = "商家客服"
        elif cs_labels:
            feat_name = "平台客服"
        else:
            feat_name = "一对一私信"
        if (
            feat_name not in names
            and "一对一私信" not in names
            and "商家客服" not in names
            and "商家客服私信" not in names
            and "平台客服" not in names
        ):
            features.append({"name": feat_name, "status": "module"})
        spec["features"] = features

        ents = list(spec.get("entities") or [])
        if "Dm" not in ents:
            if "Notice" in ents:
                ents.insert(ents.index("Notice"), "Dm")
            else:
                ents.append("Dm")
            spec["entities"] = ents
    else:
        schema.pop("dmShopCs", None)
        schema.pop("dmPeerMode", None)

    spec["schema"] = schema
    return spec


# --- SQL ensure (moved from fragments.py) ---

_DM_DDL = """
CREATE TABLE IF NOT EXISTS sys_dm_message (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  from_username VARCHAR(64) NOT NULL,
  to_username VARCHAR(64) NOT NULL,
  body VARCHAR(500) NOT NULL,
  read_at DATETIME NULL,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
  KEY idx_dm_from (from_username, id),
  KEY idx_dm_to (to_username, id),
  KEY idx_dm_pair (from_username, to_username, id),
  KEY idx_dm_unread (to_username, read_at, id)
);
"""

_DM_SEED = """
INSERT INTO sys_user (username, password, role, nickname, phone, profile_json, super_admin, profile_editable, enabled)
SELECT 'user2', 'user123', 'user', '用户乙', '13800000003', '{}', 0, 1, 1
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM sys_user WHERE username='user2');
INSERT INTO sys_dm_message (from_username, to_username, body, created_at)
SELECT 'user', 'user2', '你好，方便私信问下帖子细节吗？', DATE_SUB(NOW(), INTERVAL 10 MINUTE)
FROM DUAL
WHERE EXISTS (SELECT 1 FROM sys_user WHERE username='user')
  AND EXISTS (SELECT 1 FROM sys_user WHERE username='user2')
  AND NOT EXISTS (SELECT 1 FROM sys_dm_message LIMIT 1);
INSERT INTO sys_dm_message (from_username, to_username, body, created_at)
SELECT 'user2', 'user', '可以，你说。', DATE_SUB(NOW(), INTERVAL 8 MINUTE)
FROM DUAL
WHERE EXISTS (SELECT 1 FROM sys_user WHERE username='user')
  AND EXISTS (SELECT 1 FROM sys_user WHERE username='user2')
  AND (SELECT COUNT(*) FROM sys_dm_message) < 2;
INSERT INTO sys_dm_message (from_username, to_username, body, created_at)
SELECT 'user', 'user2', '谢谢，本期用两个浏览器窗口就能互发。', DATE_SUB(NOW(), INTERVAL 5 MINUTE)
FROM DUAL
WHERE EXISTS (SELECT 1 FROM sys_user WHERE username='user')
  AND EXISTS (SELECT 1 FROM sys_user WHERE username='user2')
  AND (SELECT COUNT(*) FROM sys_dm_message) < 3;
"""

def ensure_dm_sql(sql: str, *, enabled: bool) -> str:
    """能力开启时幂等补私信表与演示种子；未开启不注入。"""
    if not enabled:
        return sql
    out = sql
    if not re.search(r"(?i)CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+`?sys_dm_message`?\b", out):
        out = out.rstrip() + "\n" + _DM_DDL
    if "sys_dm_message" in out and "用户乙" not in out:
        out = out.rstrip() + "\n" + _DM_SEED
    return out
