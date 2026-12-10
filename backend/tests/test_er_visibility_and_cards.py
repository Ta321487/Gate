"""E-R：可见实体才写联系名；联系基数推荐+手改。"""

from __future__ import annotations

import json
from pathlib import Path

from app.bake.schema.er_labels import (
    apply_er_label_patch,
    apply_relation_cards,
    sanitize_er_label_patch,
)
from app.bake.schema.er_model import apply_er_display_mode, schema_model
from app.services import er_rel_verbs as erv


def test_sample_display_rescrub_keeps_review_verb_when_entity_visible():
    """藏表短名不得误杀仍在画面上的「评价」联系词。"""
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
    CREATE TABLE IF NOT EXISTS weird_shell (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64)
    );
    """
    model = schema_model(sql, extra_table_zh={"order_review": "订单评价", "weird_shell": "评价"})
    model["sample_omit_tables"] = ["weird_shell"]
    from app.bake.schema.er_labels import scrub_relation_labels

    for r in model["relations"]:
        if r.get("via") == "order_id" and r.get("right") == "order_review":
            r["label"] = "评价"
    # 全量 scrub：藏表实体名「评价」进 banned → 联系词被打成弱默认
    scrub_relation_labels(model)
    full_lab = next(
        r["label"]
        for r in model["relations"]
        if r.get("via") == "order_id" and r.get("right") == "order_review"
    )
    assert full_lab != "评价"
    sample = apply_er_display_mode(model, "sample")
    names = {t["name"] for t in sample["tables"]}
    assert "order_review" in names
    assert "weird_shell" not in names
    by = {(r["via"], r["right"]): r["label"] for r in sample["relations"]}
    assert by[("order_id", "order_review")] == "评价"
    for r in sample["relations"]:
        assert r["left"] in names and r["right"] in names


def test_relation_cards_recommend_and_override():
    sql = """
    CREATE TABLE IF NOT EXISTS sys_user (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64)
    );
    CREATE TABLE IF NOT EXISTS biz_order (
      id BIGINT PRIMARY KEY,
      username VARCHAR(64)
    );
    """
    model = schema_model(sql)
    edge = next(r for r in model["relations"] if r["right"] == "biz_order")
    assert edge["card_left_suggested"] == edge["card_left"] == "1"
    assert edge["card_right_suggested"] == edge["card_right"] == "n"
    key = edge["name"]
    patched = apply_er_label_patch(
        model,
        {"relation_cards": {key: {"card_left": "1", "card_right": "m"}}},
    )
    edge2 = next(r for r in patched["relations"] if r["name"] == key)
    assert edge2["card_right"] == "m"
    assert edge2["card_right_suggested"] == "n"


def test_sanitize_rejects_bad_cards():
    clean = sanitize_er_label_patch(
        {"relation_cards": {"x": {"card_left": "0..1", "card_right": "n"}}}
    )
    assert clean["relation_cards"] == {"x": {"card_right": "n"}}


def test_weak_edge_gaps_only_on_visible_model():
    erv.bootstrap_from_seed()
    model = {
        "relations": [
            {"left": "sys_user", "right": "cart_line", "via": "username", "label": "加入"},
            {"left": "a", "right": "b", "via": "weird_fk", "label": "关联"},
        ]
    }
    rep = erv.weak_edge_gaps(model)
    vias = {g["via"] for g in rep["gaps"]}
    assert "weird_fk" in vias
    assert "username" not in vias
