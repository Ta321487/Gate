"""论文图 Draw.io 同源导出：结构 ⊆ model，属性图不含 FK。"""

from __future__ import annotations

import pytest

from app.bake.schema.diagram_drawio import (
    architecture_model_to_drawio,
    class_model_to_drawio,
    er_model_to_drawio,
    er_parts_bundle_to_drawio,
    expected_architecture_vertex_ids,
    expected_class_vertex_ids,
    expected_er_vertex_ids,
    expected_usecase_vertex_ids,
    module_model_to_drawio,
    usecase_model_to_drawio,
)
from app.bake.schema.diagram_export import (
    DRAWIO_M1_KINDS,
    EXPORT_KINDS,
    assert_drawio_ids_subset,
    er_own_column_names,
    parse_drawio_vertex_ids,
    stable_cell_id,
)


def test_export_kind_contract():
    assert "er" in EXPORT_KINDS
    assert set(DRAWIO_M1_KINDS) <= set(EXPORT_KINDS)


def test_er_total_drawio_homology_skips_assoc_link():
    model = {
        "title": "测试E-R",
        "tables": [
            {"name": "users", "label": "用户"},
            {"name": "orders", "label": "订单"},
            {"name": "order_item", "label": "订单项", "assoc_link": True},
        ],
        "relations": [
            {
                "name": "place",
                "left": "users",
                "right": "orders",
                "label": "下单",
                "card_left": "1",
                "card_right": "N",
            }
        ],
    }
    xml = er_model_to_drawio(model, mode="total")
    assert "mxfile" in xml
    assert "diagrams.net" in xml or 'host="app.diagrams.net"' in xml
    assert_drawio_ids_subset(
        xml, expected_vertex_ids=expected_er_vertex_ids(model, mode="total")
    )
    verts = parse_drawio_vertex_ids(xml)
    assert stable_cell_id("er", "order_item") not in verts
    assert stable_cell_id("er", "users") in verts
    assert "下单" in xml


def test_er_part_drawio_excludes_fk_column_names():
    model = {
        "er_entity": "orders",
        "tables": [
            {
                "name": "orders",
                "label": "订单",
                "own_columns": [
                    {"name": "id", "label": "编号"},
                    {"name": "amount", "label": "金额"},
                ],
                "columns": [
                    {"name": "id", "label": "编号"},
                    {"name": "user_id", "label": "用户编号", "fk": True},
                    {"name": "amount", "label": "金额"},
                ],
            }
        ],
    }
    assert er_own_column_names(model["tables"][0]) == ["id", "amount"]
    xml = er_model_to_drawio(model, mode="part", entity="orders")
    assert_drawio_ids_subset(
        xml,
        expected_vertex_ids=expected_er_vertex_ids(
            model, mode="part", entity="orders"
        ),
    )
    assert "user_id" not in xml
    assert "用户编号" not in xml
    assert "金额" in xml
    # 陈氏：实体单框 + 属性椭圆，禁止「表名&#xa;属性」糊成一格
    assert "ellipse;" in xml
    assert xml.count("ellipse;") >= 2
    assert "订单&#xa;" not in xml
    assert stable_cell_id("era", "orders.id") in parse_drawio_vertex_ids(xml)
    assert stable_cell_id("era", "orders.amount") in parse_drawio_vertex_ids(xml)


def test_er_parts_bundle_drawio_multipage():
    users = {
        "er_entity": "users",
        "tables": [
            {
                "name": "users",
                "label": "用户",
                "own_columns": [
                    {"name": "id", "label": "编号"},
                    {"name": "username", "label": "用户名"},
                ],
                "columns": [
                    {"name": "id", "label": "编号"},
                    {"name": "username", "label": "用户名"},
                ],
            }
        ],
    }
    orders = {
        "er_entity": "orders",
        "tables": [
            {
                "name": "orders",
                "label": "订单",
                "own_columns": [
                    {"name": "id", "label": "编号"},
                    {"name": "amount", "label": "金额"},
                ],
                "columns": [
                    {"name": "id", "label": "编号"},
                    {"name": "user_id", "label": "用户编号", "fk": True},
                    {"name": "amount", "label": "金额"},
                ],
            }
        ],
    }
    xml = er_parts_bundle_to_drawio([users, orders])
    assert xml.count("<diagram ") == 2
    assert "用户-实体属性" in xml
    assert "订单-实体属性" in xml
    assert "金额" in xml
    assert "user_id" not in xml
    assert xml.count("</mxfile>") == 1


def test_class_drawio_homology():
    model = {
        "title": "类图",
        "classes": [
            {
                "id": "users",
                "name": "User",
                "attributes": [{"name": "id", "display": "+ id: Long"}],
                "methods": [{"name": "save", "display": "+ save()"}],
            },
            {
                "id": "orders",
                "name": "Order",
                "attributes": [],
                "methods": [],
            },
        ],
        "associations": [
            {
                "from": "orders",
                "to": "users",
                "kind": "association",
                "label": "归属",
            }
        ],
    }
    xml = class_model_to_drawio(model)
    assert_drawio_ids_subset(
        xml, expected_vertex_ids=expected_class_vertex_ids(model)
    )
    assert "User" in xml
    assert stable_cell_id("cls", "orders") in parse_drawio_vertex_ids(xml)


def test_module_drawio_homology():
    model = {
        "title": "模块",
        "root": {
            "id": "root",
            "label": "系统",
            "depth": 0,
            "children": [
                {
                    "id": "user",
                    "label": "买家",
                    "depth": 1,
                    "children": [
                        {"id": "user_orders", "label": "我的订单", "depth": 2, "children": []}
                    ],
                }
            ],
        },
    }
    xml = module_model_to_drawio(model)
    verts = parse_drawio_vertex_ids(xml)
    assert stable_cell_id("mod", "root") in verts
    assert stable_cell_id("mod", "user_orders") in verts
    assert "我的订单" in xml


def test_usecase_drawio_skips_hidden_includes():
    model = {
        "title": "用例",
        "actor": {"id": "user", "label": "买家"},
        "level1": [
            {
                "id": "user_uc1",
                "label": "登录注册",
                "includes": [
                    {"id": "user_uc1:login", "label": "登录", "relation": "include"},
                    {
                        "id": "user_uc1:ghost",
                        "label": "幽灵",
                        "relation": "include",
                        "hidden": True,
                    },
                ],
            }
        ],
    }
    xml = usecase_model_to_drawio(model)
    assert_drawio_ids_subset(
        xml, expected_vertex_ids=expected_usecase_vertex_ids(model)
    )
    verts = parse_drawio_vertex_ids(xml)
    assert stable_cell_id("ucu", "user_uc1:ghost") not in verts
    assert "幽灵" not in xml
    assert "登录" in xml


def test_usecase_drawio_extend_arrow_points_to_base():
    """UML：<<extend>> 须从扩展用例指向基用例，禁止一级→支付这种反画。"""
    model = {
        "title": "用例",
        "actor": {"id": "user", "label": "买家"},
        "level1": [
            {
                "id": "user_uc_order",
                "label": "查看订单",
                "includes": [
                    {
                        "id": "user_uc_order:list",
                        "label": "浏览订单列表",
                        "relation": "include",
                    },
                    {
                        "id": "user_uc_order:pay",
                        "label": "进行支付",
                        "relation": "extend",
                    },
                ],
            }
        ],
    }
    xml = usecase_model_to_drawio(model)
    l1 = stable_cell_id("ucu", "user_uc_order")
    pay = stable_cell_id("ucu", "user_uc_order:pay")
    lst = stable_cell_id("ucu", "user_uc_order:list")
    assert "<<extend>>" in xml or "&lt;&lt;extend&gt;&gt;" in xml
    assert "<<include>>" in xml or "&lt;&lt;include&gt;&gt;" in xml
    # extend：支付 → 查看订单
    assert f'source="{pay}"' in xml and f'target="{l1}"' in xml
    assert f'source="{l1}" target="{pay}"' not in xml
    # include：查看订单 → 列表
    assert f'source="{l1}"' in xml and f'target="{lst}"' in xml


def test_architecture_drawio_homology():
    model = {
        "figure_title": "系统逻辑架构图",
        "roles": [
            {"id": "user", "label": "买家"},
            {"id": "admin", "label": "管理员"},
        ],
    }
    xml = architecture_model_to_drawio(model)
    assert_drawio_ids_subset(
        xml, expected_vertex_ids=expected_architecture_vertex_ids(model)
    )
    assert "买家" in xml
    assert "SpringBoot" in xml
    assert "MySQL" in xml


def test_er_drawio_uses_hand_tuned_svg_geometry():
    """厂内手调 SVG（data-cx + translate）须写进 .drawio 坐标，禁止回退栅格。"""
    svg = """<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600">
  <g class="er-node" data-kind="entity" data-id="entity:users" data-shape="rect"
     data-cx="100" data-cy="200" data-hw="50" data-hh="22"
     transform="translate(20, 10)">
    <rect/><text>用户</text>
  </g>
  <g class="er-node" data-kind="entity" data-id="entity:orders" data-shape="rect"
     data-cx="400" data-cy="200" data-hw="50" data-hh="22">
    <rect/><text>订单</text>
  </g>
  <g class="er-node" data-kind="rel" data-id="rel:0" data-shape="diamond"
     data-left="entity:users" data-right="entity:orders"
     data-cx="260" data-cy="180" data-hw="36" data-hh="22">
    <polygon/><text>下单</text>
  </g>
</svg>
"""
    model = {
        "title": "手调E-R",
        "svg": svg,
        "er_view": "user",
        "tables": [
            {"name": "users", "label": "用户"},
            {"name": "orders", "label": "订单"},
        ],
        "relations": [
            {
                "name": "place",
                "left": "users",
                "right": "orders",
                "label": "下单",
                "card_left": "1",
                "card_right": "n",
            }
        ],
    }
    xml = er_model_to_drawio(model, mode="total")
    assert_drawio_ids_subset(
        xml, expected_vertex_ids=expected_er_vertex_ids(model, mode="total")
    )
    # users: cx=120 cy=210 → top-left (70, 188) w=100 h=44
    assert 'x="70.0" y="188.0" width="100.0" height="44.0"' in xml
    # orders: cx=400 cy=200 → (350, 178)
    assert 'x="350.0" y="178.0" width="100.0" height="44.0"' in xml
    # diamond 下单: cx=260 cy=180 → (224, 158) w=72 h=44
    assert 'x="224.0" y="158.0" width="72.0" height="44.0"' in xml


def test_class_drawio_uses_model_layout():
    model = {
        "title": "类图",
        "layout": {
            "users": {"x": 55.0, "y": 77.0, "w": 160.0, "h": 90.0},
            "orders": {"x": 300.0, "y": 120.0, "w": 180.0, "h": 80.0},
        },
        "classes": [
            {
                "id": "users",
                "name": "User",
                "attributes": [{"name": "id", "display": "+ id"}],
                "methods": [],
            },
            {"id": "orders", "name": "Order", "attributes": [], "methods": []},
        ],
        "associations": [],
    }
    xml = class_model_to_drawio(model)
    assert 'x="55.0" y="77.0" width="160.0" height="90.0"' in xml
    assert 'x="300.0" y="120.0" width="180.0" height="80.0"' in xml
