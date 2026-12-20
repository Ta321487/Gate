"""E-R 中文标签：确定性映射 + 英文缺口补丁。"""

from __future__ import annotations

from app.bake.schema.er import (
    apply_er_label_patch,
    collect_english_gaps,
    looks_latin,
    schema_model,
    scrub_relation_labels,
)
from app.bake.sql.fragments import _USER_LEDGER_DDL


def test_user_ledger_fully_chinese():
    model = schema_model(_USER_LEDGER_DDL)
    ledger = next(t for t in model["tables"] if t["name"] == "user_ledger")
    assert ledger["label"] == "账户流水"
    by_name = {c["name"]: c["label"] for c in ledger["columns"]}
    assert by_name["id"] == "编号"
    assert by_name["username"] == "用户名"
    assert by_name["kind"] == "类型"
    assert by_name["delta"] == "变动额"
    assert by_name["balance_after"] == "变动后余额"
    assert by_name["reason"] == "事由"
    assert by_name["ref_type"] == "关联类型"
    assert by_name["ref_id"] == "关联编号"
    assert by_name["operator"] == "操作人"
    assert by_name["created_at"] == "创建时间"
    gaps = collect_english_gaps(model)
    assert gaps["tables"] == []
    assert gaps["columns"] == []


def test_sys_user_staff_cols_chinese():
    """骨架公共列：岗位字段进词表，不靠按域手补 / LLM。"""
    sql = """
    CREATE TABLE IF NOT EXISTS sys_user (
      id BIGINT PRIMARY KEY AUTO_INCREMENT,
      username VARCHAR(64) NOT NULL,
      staff_post VARCHAR(64) DEFAULT '',
      staff_kind VARCHAR(16) DEFAULT '',
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """
    model = schema_model(sql)
    user = next(t for t in model["tables"] if t["name"] == "sys_user")
    by_name = {c["name"]: c["label"] for c in user["columns"]}
    assert by_name["staff_post"] == "岗位"
    assert by_name["staff_kind"] == "岗位类型"
    gaps = collect_english_gaps(model)
    assert not any(c["name"] in ("staff_post", "staff_kind") for c in gaps["columns"])


def test_collect_english_gaps_and_patch():
    sql = """
    CREATE TABLE IF NOT EXISTS weird_widget (
      id BIGINT PRIMARY KEY AUTO_INCREMENT,
      frozzle VARCHAR(32) NOT NULL,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """
    model = schema_model(sql)
    gaps = collect_english_gaps(model)
    assert any(g["name"] == "weird_widget" for g in gaps["tables"])
    assert any(g["name"] == "frozzle" for g in gaps["columns"])
    patched = apply_er_label_patch(
        model,
        {
            "tables": {"weird_widget": "奇异部件"},
            "columns": {"weird_widget": {"frozzle": "异形码"}},
            "relations": {},
        },
    )
    w = next(t for t in patched["tables"] if t["name"] == "weird_widget")
    assert w["label"] == "奇异部件"
    assert {c["name"]: c["label"] for c in w["columns"]}["frozzle"] == "异形码"
    assert collect_english_gaps(patched)["tables"] == []
    assert collect_english_gaps(patched)["columns"] == []


def test_reject_latin_in_patch():
    model = {
        "tables": [{"name": "t1", "label": "t1", "columns": [{"name": "x", "label": "x"}]}],
        "relations": [],
    }
    patched = apply_er_label_patch(
        model,
        {"tables": {"t1": "stillEnglish"}, "columns": {"t1": {"x": "alsoEn"}}, "relations": {}},
    )
    assert looks_latin(patched["tables"][0]["label"])
    assert patched["tables"][0]["label"] == "t1"


def test_looks_latin_allows_ai_faq_with_chinese():
    assert not looks_latin("AI知识")
    assert not looks_latin("FAQ条目")
    assert not looks_latin("知识库")
    assert not looks_latin("IP地址")
    assert looks_latin("Knowledge")
    assert looks_latin("sys_user")
    assert looks_latin("AIknowledge")
    assert looks_latin("IPAddress")


def test_expand_user_roles_from_domain_json(tmp_path):
    """同一张 sys_user，总图按 roles JSON 拆成申领人 / 库管员，不再只显示「用户」。"""
    import json
    from app.bake.schema.er import expand_user_role_entities, schema_model

    sql = """
    CREATE TABLE IF NOT EXISTS sys_user (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS requisition (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64),
      assignee_username VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS sys_notice (
      id BIGINT PRIMARY KEY,
      publisher_username VARCHAR(64)
    );
    """
    model = schema_model(
        sql,
        extra_rel_zh={
            "requisition": "提交申领",
            "requisition::assignee_username": "通过出库",
            "::assignee_username": "通过出库",
        },
    )
    domain = tmp_path / "domain.schema.json"
    domain.write_text(
        json.dumps(
            {
                "roles": {
                    "user": {"id": "user", "label": "申领人"},
                    "admin": {"id": "admin", "label": "仓管主管（总管）"},
                    "subadmin": {"id": "subadmin", "label": "库管员"},
                    "allowAppointFromUsers": True,
                }
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    expanded = expand_user_role_entities(model, domain)
    labels = {t["name"]: t["label"] for t in expanded["tables"]}
    assert labels.get("sys_user:user") == "申领人"
    assert labels.get("sys_user:subadmin") == "库管员"
    assert labels.get("sys_user:admin") == "仓管主管"
    # 总图连通实体里不应再依赖笼统「用户」框（物理表仍保留给分图）
    assert labels.get("sys_user") == "用户"
    by = {(r["via"], r["left"]): r["label"] for r in expanded["relations"]}
    assert by[("username", "sys_user:user")] == "提交申领"
    assert by[("assignee_username", "sys_user:subadmin")] == "通过出库"
    assert by[("publisher_username", "sys_user:admin")] == "发布"
    # 角色间逻辑联系
    assert by[("staff_post", "sys_user:admin")] == "任命"
    assert by[("role_manage", "sys_user:admin")] == "管理"
    total_names = {
        t["label"]
        for t in expanded["tables"]
        if t["name"] != "sys_user"
        and any(
            r["left"] == t["name"] or r["right"] == t["name"] for r in expanded["relations"]
        )
    }
    assert "用户" not in total_names
    assert "申领人" in total_names
    assert "库管员" in total_names
    assert "仓管主管" in total_names


def test_reject_entity_name_as_relation():
    """联系菱形不得用「用户」「分类」等实体名；无角色字段时按子表判断。"""
    sql = """
    CREATE TABLE IF NOT EXISTS sys_user (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS category (
      id BIGINT PRIMARY KEY,
      name VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS biz_item (
      id BIGINT PRIMARY KEY,
      category_id BIGINT
    );
    CREATE TABLE IF NOT EXISTS sys_notice (
      id BIGINT PRIMARY KEY,
      publisher_username VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS sys_message (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS user_ledger (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS biz_ticket (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64),
      assignee_username VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS biz_ticket_progress (
      id BIGINT PRIMARY KEY,
      ticket_id BIGINT
    );
    """
    model = schema_model(
        sql,
        extra_table_zh={
            "biz_item": "物资",
            "biz_ticket": "申领",
            "sys_notice": "公告",
            "category": "分类",
        },
        extra_rel_zh={
            "biz_ticket": "提交申领",
            "biz_ticket::assignee_username": "通过出库",
            "::assignee_username": "通过出库",
        },
    )
    by_via = {(r["via"], r["right"]): r["label"] for r in model["relations"]}
    assert by_via[("category_id", "biz_item")] == "属于"
    assert by_via[("publisher_username", "sys_notice")] == "发布"
    assert by_via[("username", "sys_message")] == "接收"
    assert by_via[("username", "user_ledger")] == "归属"
    assert by_via[("assignee_username", "biz_ticket")] == "通过出库"
    assert by_via[("username", "biz_ticket")] == "提交申领"
    assert by_via[("ticket_id", "biz_ticket_progress")] == "进度"
    entity_names = {t["label"] for t in model["tables"]}
    assert all(r["label"] not in entity_names for r in model["relations"])

    # 脏数据：公告联系写成「用户」→ 打回「发布」（按子表，不依赖总图是否画出字段）
    dirty = dict(model)
    dirty["relations"] = [dict(r) for r in model["relations"]]
    for r in dirty["relations"]:
        if r["via"] == "publisher_username":
            r["label"] = "用户"
        if r["via"] == "category_id":
            r["label"] = "分类"
    scrub_relation_labels(dirty)
    by_via2 = {(r["via"], r["right"]): r["label"] for r in dirty["relations"]}
    assert by_via2[("publisher_username", "sys_notice")] == "发布"
    assert by_via2[("category_id", "biz_item")] == "属于"

    patched = apply_er_label_patch(
        model,
        {
            "relations": {
                next(r["name"] for r in model["relations"] if r["via"] == "category_id"): "分类",
                next(
                    r["name"] for r in model["relations"] if r["via"] == "publisher_username"
                ): "用户",
            }
        },
    )
    by_via3 = {(r["via"], r["right"]): r["label"] for r in patched["relations"]}
    assert by_via3[("category_id", "biz_item")] == "属于"
    assert by_via3[("publisher_username", "sys_notice")] == "发布"


def test_merge_and_manual_er_labels(tmp_path):
    from app.bake.schema.er import (
        apply_manual_er_labels,
        collect_english_gaps,
        load_er_label_patch,
        merge_er_label_patch,
    )

    sql = """
    CREATE TABLE IF NOT EXISTS weird_widget (
      id BIGINT PRIMARY KEY AUTO_INCREMENT,
      frozzle VARCHAR(32) NOT NULL,
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    """
    (tmp_path / "sql").mkdir()
    (tmp_path / "sql" / "schema.sql").write_text(sql, encoding="utf-8")

    merged = merge_er_label_patch(
        {"tables": {"weird_widget": "奇异部件"}, "mode": "llm"},
        {"columns": {"weird_widget": {"frozzle": "异形码"}}, "mode": "manual"},
        mode="manual",
    )
    assert merged["mode"] == "manual"
    assert merged["tables"]["weird_widget"] == "奇异部件"
    assert merged["columns"]["weird_widget"]["frozzle"] == "异形码"

    result = apply_manual_er_labels(
        tmp_path,
        {"tables": {"weird_widget": "奇异件"}, "columns": {"weird_widget": {"frozzle": "异码"}}},
    )
    assert result["er_gap_count"] == 0
    w = next(t for t in result["model"]["tables"] if t["name"] == "weird_widget")
    assert w["label"] == "奇异件"
    assert {c["name"]: c["label"] for c in w["columns"]}["frozzle"] == "异码"
    disk = load_er_label_patch(tmp_path)
    assert disk["mode"] == "manual"
    assert disk["tables"]["weird_widget"] == "奇异件"

    # 再次合并不丢已有键
    result2 = apply_manual_er_labels(tmp_path, {"tables": {"weird_widget": "部件"}})
    disk2 = load_er_label_patch(tmp_path)
    assert disk2["tables"]["weird_widget"] == "部件"
    assert disk2["columns"]["weird_widget"]["frozzle"] == "异码"
    assert collect_english_gaps(result2["model"])["tables"] == []


def test_manual_er_labels_reject_latin(tmp_path):
    from app.bake.schema.er import apply_manual_er_labels

    sql = """
    CREATE TABLE IF NOT EXISTS t1 (
      id BIGINT PRIMARY KEY AUTO_INCREMENT,
      x VARCHAR(8)
    );
    """
    (tmp_path / "sql").mkdir()
    (tmp_path / "sql" / "schema.sql").write_text(sql, encoding="utf-8")
    try:
        apply_manual_er_labels(tmp_path, {"tables": {"t1": "Widget"}})
        assert False, "expected ValueError"
    except ValueError as e:
        assert "中文" in str(e)


def test_manual_col_on_role_entity_maps_to_sys_user(tmp_path):
    """产物页改的是 sys_user:user 逻辑实体，列补丁须落到物理 sys_user。"""
    import json

    from app.bake.schema.er import (
        apply_manual_er_labels,
        load_er_label_patch,
        physical_table_name,
    )

    assert physical_table_name("sys_user:user") == "sys_user"
    assert physical_table_name("sys_user:worker:repair") == "sys_user"

    sql = """
    CREATE TABLE IF NOT EXISTS sys_user (
      id BIGINT PRIMARY KEY AUTO_INCREMENT,
      username VARCHAR(64) NOT NULL,
      frozzle VARCHAR(32),
      created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    );
    CREATE TABLE IF NOT EXISTS ticket (
      id BIGINT PRIMARY KEY AUTO_INCREMENT,
      username VARCHAR(64) NOT NULL,
      title VARCHAR(100)
    );
    """
    (tmp_path / "sql").mkdir()
    (tmp_path / "sql" / "schema.sql").write_text(sql, encoding="utf-8")
    (tmp_path / "domain.schema.json").write_text(
        json.dumps(
            {
                "roles": {
                    "user": {"id": "user", "label": "学生"},
                    "subadmin": {"id": "subadmin", "label": "宿管"},
                }
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    result = apply_manual_er_labels(
        tmp_path,
        {"columns": {"sys_user:user": {"frozzle": "异形码"}}},
    )
    disk = load_er_label_patch(tmp_path)
    assert "sys_user" in disk["columns"]
    assert "sys_user:user" not in disk["columns"]
    assert disk["columns"]["sys_user"]["frozzle"] == "异形码"

    role = next(t for t in result["model"]["tables"] if t["name"] == "sys_user:user")
    by_name = {c["name"]: c["label"] for c in role["columns"]}
    assert by_name["frozzle"] == "异形码"

    # 角色实体表名也可手改，展开后仍可见
    result2 = apply_manual_er_labels(tmp_path, {"tables": {"sys_user:user": "报修学生"}})
    role2 = next(t for t in result2["model"]["tables"] if t["name"] == "sys_user:user")
    assert role2["label"] == "报修学生"


def test_new_trade_tables_chinese_and_linked():
    """新交易表进论文 E-R：中文名，且外键连到真实父表。"""
    from pathlib import Path

    from app.bake.sql.fragments import (
        ensure_blind_box_sql,
        ensure_consign_sql,
        ensure_delivery_window_sql,
        ensure_group_buy_sql,
        ensure_order_line_custom_columns,
        ensure_purchase_gate_sql,
    )

    shop = (
        Path(__file__).resolve().parents[1] / "app/bake/sql/templates/DOM-SHOP.sql"
    ).read_text(encoding="utf-8")
    sql = ensure_order_line_custom_columns(shop, enabled=True, with_spec=True)
    sql = ensure_delivery_window_sql(sql, enabled=True)
    sql = ensure_purchase_gate_sql(sql, enabled=True, item_table="product")
    sql = ensure_group_buy_sql(sql, enabled=True)
    sql = ensure_blind_box_sql(sql, enabled=True, item_table="product")
    sql = ensure_consign_sql(sql, enabled=True, item_table="product")
    model = schema_model(sql, fk_aliases={"archive": "product", "item": "product"})
    by = {t["name"]: t for t in model["tables"]}
    assert by["blind_pool"]["label"] == "盲盒奖池"
    assert by["group_campaign"]["label"] == "拼团"
    assert by["delivery_slot"]["label"] == "配送时段"
    assert by["purchase_permit"]["label"] == "购买审核"
    assert by["line_spec_option"]["label"] == "规格选项"
    assert by["consign_item"]["label"] == "寄卖"
    assert by["order_line"]["label"] == "订单明细"
    assert by["cart_line"]["label"] == "购物车"
    assert by["user_address"]["label"] == "收货地址"
    assert by["biz_order"]["label"] == "订单"
    pool_fk = {c["name"]: c["fk_table"] for c in by["blind_pool"]["columns"] if c.get("fk")}
    assert pool_fk["box_id"] == "product"
    assert pool_fk["prize_id"] == "product"
    member_fk = {c["name"]: c["fk_table"] for c in by["group_member"]["columns"] if c.get("fk")}
    assert member_fk["campaign_id"] == "group_campaign"
    assert member_fk["order_id"] == "biz_order"
    order_fk = {c["name"]: c["fk_table"] for c in by["biz_order"]["columns"] if c.get("fk")}
    assert order_fk["slot_id"] == "delivery_slot"
    ledger_fk = {c["name"]: c["fk_table"] for c in by["consign_ledger"]["columns"] if c.get("fk")}
    assert ledger_fk["consign_id"] == "consign_item"
    gaps = collect_english_gaps(model)
    bad = [t["name"] for t in gaps["tables"] if t["name"] in by and t["name"] in {
        "blind_pool", "blind_pity", "group_campaign", "group_member",
        "delivery_slot", "price_span", "purchase_permit", "line_spec_option",
        "consign_item", "consign_ledger",
    }]
    assert bad == []


def test_notice_page_title_does_not_override_er_entity_name(tmp_path):
    """菜单皮「农产活动」不盖论文实体名「公告」。"""
    import json
    from pathlib import Path

    from app.bake.schema.er_labels import _labels_from_domain_schema

    domain = tmp_path / "domain.schema.json"
    domain.write_text(
        json.dumps(
            {
                "domain": "DOM-SHOP",
                "labels": {"noticePageTitle": "农产活动"},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    tzh, _czh, _tcols, _rzh, _fk = _labels_from_domain_schema(Path(domain))
    assert "sys_notice" not in tzh
    model = schema_model(
        "CREATE TABLE sys_notice (id INT PRIMARY KEY);",
        extra_table_zh=tzh,
    )
    notice = next(t for t in model["tables"] if t["name"] == "sys_notice")
    assert notice["label"] == "公告"


def test_domain_short_entity_label_does_not_scrub_review_verb(tmp_path):
    """域槽位「评价」不盖「订单评价」，订单→评价联系保留「评价」。"""
    import json
    from pathlib import Path

    from app.bake.schema.er_labels import _labels_from_domain_schema

    domain = tmp_path / "domain.schema.json"
    domain.write_text(
        json.dumps(
            {
                "domain": "DOM-SHOP",
                "entities": {
                    "orderReview": {"key": "order_review", "label": "评价"},
                    "archive": {"key": "product", "label": "农产品"},
                },
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    tzh, _czh, _tcols, rzh, fk = _labels_from_domain_schema(Path(domain))
    assert tzh.get("order_review") == "订单评价"
    sql = """
    CREATE TABLE IF NOT EXISTS sys_user (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS biz_order (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS order_review (
      id BIGINT PRIMARY KEY,
      order_id BIGINT,
      username VARCHAR(64),
      content VARCHAR(255)
    );
    """
    model = schema_model(sql, extra_table_zh=tzh, extra_rel_zh=rzh, fk_aliases=fk)
    review = next(t for t in model["tables"] if t["name"] == "order_review")
    assert review["label"] == "订单评价"
    by = {(r["via"], r["right"]): r["label"] for r in model["relations"]}
    assert by[("order_id", "order_review")] == "评价"


def test_shop_trade_relation_verbs_readable():
    """交易主路径联系名：加入/收藏/上架/回复，禁止「提交购物车」腔。"""
    sql = """
    CREATE TABLE IF NOT EXISTS sys_user (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS product (
      id BIGINT PRIMARY KEY,
      owner_username VARCHAR(64),
      category_id BIGINT
    );
    CREATE TABLE IF NOT EXISTS category (
      id BIGINT PRIMARY KEY
    );
    CREATE TABLE IF NOT EXISTS cart_line (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64),
      item_id BIGINT,
      qty INT
    );
    CREATE TABLE IF NOT EXISTS user_favorite (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64),
      item_id BIGINT
    );
    CREATE TABLE IF NOT EXISTS user_address (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS biz_order (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS order_line (
      id BIGINT PRIMARY KEY,
      order_id BIGINT,
      item_id BIGINT,
      title VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS order_review (
      id BIGINT PRIMARY KEY,
      order_id BIGINT,
      username VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS sys_guestbook (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64),
      reply_username VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS sys_notice (
      id BIGINT PRIMARY KEY,
      publisher_username VARCHAR(64),
      submitter_username VARCHAR(64)
    );
    """
    model = schema_model(sql, fk_aliases={"item": "product", "archive": "product"})
    by = {(r["via"], r["right"]): r["label"] for r in model["relations"]}
    assert by[("username", "cart_line")] == "加入"
    assert by[("username", "user_favorite")] == "收藏"
    assert by[("username", "user_address")] == "拥有"
    assert by[("owner_username", "product")] == "上架"
    assert by[("reply_username", "sys_guestbook")] == "回复"
    assert by[("submitter_username", "sys_notice")] == "提交"
    assert by[("item_id", "cart_line")] == "加入"
    assert by[("item_id", "order_line")] == "明细"
    assert by[("item_id", "user_favorite")] == "收藏"
    assert by[("order_id", "order_line")] == "包含"
    # order_review 塌成 N:M，via=表名
    assert by[("order_review", "sys_user")] == "评价"
    labels = {r["label"] for r in model["relations"]}
    assert "提交购物车" not in labels
    assert "提交收藏记录" not in labels


def test_thesis_safe_deadline_column_zh():
    """E-R 时间类属性须自解释，禁口语截断「…截止」（答辩粘贴口径）。"""
    from app.bake.schema.er_zh import _COMMON_COL_ZH, _STEM_ZH

    assert _COMMON_COL_ZH["hold_until"] == "占座到期时间"
    assert _COMMON_COL_ZH["hold_expire_at"] == "取书截止时间"
    assert _COMMON_COL_ZH["lock_until"] == "锁定截止时间"
    assert _COMMON_COL_ZH["seat_attr"] == "座位类型"
    # 词根 + _at 后缀拼「报名截止时间」，勿把词根写成已带「时间」
    assert _STEM_ZH["apply_deadline"] == "报名截止"
    sql = """
    CREATE TABLE IF NOT EXISTS cinema_seat (
      id BIGINT PRIMARY KEY AUTO_INCREMENT,
      hold_until DATETIME NULL,
      held_by VARCHAR(64) DEFAULT '',
      seat_attr VARCHAR(16) NOT NULL DEFAULT ''
    );
    CREATE TABLE IF NOT EXISTS activity (
      id BIGINT PRIMARY KEY AUTO_INCREMENT,
      apply_deadline_at DATETIME NULL
    );
    """
    model = schema_model(sql)
    seat = next(t for t in model["tables"] if t["name"] == "cinema_seat")
    by_name = {c["name"]: c["label"] for c in seat["columns"]}
    assert by_name["hold_until"] == "占座到期时间"
    assert by_name["held_by"] == "占座人"
    assert by_name["seat_attr"] == "座位类型"
    act = next(t for t in model["tables"] if t["name"] == "activity")
    act_by = {c["name"]: c["label"] for c in act["columns"]}
    assert act_by["apply_deadline_at"] == "报名截止时间"


def test_notice_guestbook_no_english_cols():
    """公告置顶、留言回复不得在论文材料露英文键。"""
    from app.bake.schema.er_zh import _COMMON_COL_ZH

    assert _COMMON_COL_ZH["pinned"] == "是否置顶"
    assert _COMMON_COL_ZH["reply"] == "回复内容"
    sql = """
    CREATE TABLE IF NOT EXISTS sys_notice (
      id BIGINT PRIMARY KEY AUTO_INCREMENT,
      title VARCHAR(128),
      pinned TINYINT NOT NULL DEFAULT 0
    );
    CREATE TABLE IF NOT EXISTS sys_guestbook (
      id BIGINT PRIMARY KEY AUTO_INCREMENT,
      body VARCHAR(512),
      reply VARCHAR(500) DEFAULT '',
      reply_at DATETIME NULL
    );
    """
    model = schema_model(sql)
    notice = next(t for t in model["tables"] if t["name"] == "sys_notice")
    gb = next(t for t in model["tables"] if t["name"] == "sys_guestbook")
    assert {c["name"]: c["label"] for c in notice["columns"]}["pinned"] == "是否置顶"
    by = {c["name"]: c["label"] for c in gb["columns"]}
    assert by["reply"] == "回复内容"
    assert by["reply_at"] == "回复时间"


def test_cinema_seat_cols_self_explanatory_zh():
    """座位图列：禁糊成「编码/时间/关联编号」。"""
    from app.bake.schema.er_zh import _COMMON_COL_ZH

    assert _COMMON_COL_ZH["seat_code"] == "座位编码"
    assert _COMMON_COL_ZH["sold_at"] == "售出时间"
    assert _COMMON_COL_ZH["show_id"] == "场次编号"
    sql = """
    CREATE TABLE IF NOT EXISTS cinema_seat (
      id BIGINT PRIMARY KEY AUTO_INCREMENT,
      show_id BIGINT NOT NULL,
      seat_code VARCHAR(16) NOT NULL,
      sold_at DATETIME NULL
    );
    """
    model = schema_model(sql)
    seat = next(t for t in model["tables"] if t["name"] == "cinema_seat")
    by = {c["name"]: c["label"] for c in seat["columns"]}
    assert by["seat_code"] == "座位编码"
    assert by["sold_at"] == "售出时间"
    assert by["show_id"] == "场次编号"
