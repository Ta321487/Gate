"""E-R 菱形联系动词资产台。"""

from __future__ import annotations

from app.services import er_rel_verbs as erv


def test_seed_resolves_shop_trade_verbs():
    erv.bootstrap_from_seed()
    assert erv.resolve_er_rel_verb("username", "cart_line")[0] == "拥有"
    assert erv.resolve_er_rel_verb("item_id", "cart_line")[0] == "加入"
    assert erv.resolve_er_rel_verb("username", "user_favorite")[0] == "收藏"
    assert erv.resolve_er_rel_verb("owner_username", "product")[0] == "上架"
    assert erv.resolve_er_rel_verb("reply_username", "sys_guestbook")[0] == "回复"
    assert erv.resolve_er_rel_verb("order_id", "order_review")[0] == "评价"
    seat_zh, seat_score = erv.resolve_er_rel_verb("username", "cinema_seat")
    assert seat_zh == "占座"
    assert erv.resolve_er_rel_verb("owner_username", "cinema_show")[0] == "主办"
    assert erv.resolve_er_rel_verb("order_id", "cinema_seat")[0] == "出票"
    assert seat_score >= erv.SPECIFIC_SCORE
    zh, score = erv.resolve_er_rel_verb("username", "cart_line")
    assert score >= erv.SPECIFIC_SCORE
    # 默认 username 低分，不压 verbs.apply
    _zh, low = erv.resolve_er_rel_verb("username", "biz_order")
    assert low < erv.SPECIFIC_SCORE
    assert _zh == "归属"


def test_gap_report_empty_after_seed_cache():
    erv.bootstrap_from_seed()
    rep = erv.gap_report()
    assert rep["gap_count"] == 0


def test_api_message_put_er_labels_includes_cards():
    """契约：产物页可只改联系类型。"""
    from app.schemas import ErLabelsUpdate

    body = ErLabelsUpdate(relation_cards={"x:y": {"card_left": "1", "card_right": "m"}})
    assert body.relation_cards["x:y"]["card_right"] == "m"
