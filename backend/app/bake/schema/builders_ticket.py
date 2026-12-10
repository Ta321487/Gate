"""独立工单域 builder（宿舍/物业/IT）。"""

from __future__ import annotations

from typing import Any

from app.bake.schema.shells import standalone_ticket_schema

def _dorm_schema(title: str, proposal_text: str = "") -> dict[str, Any]:
    """宿舍报修；proposal_text 预留给场景/身份双扫（与全域入口一致）。"""
    _ = proposal_text
    return standalone_ticket_schema(
        title,
        domain="DOM-DORM",
        user_role_id="student",
        user_label="学生",
        admin_label="宿管（总管）",
        subadmin_label="楼管",
        ticket_key="repair",
        ticket_label="报修单",
        ticket_plural="报修",
        verbs={
            "apply": "提交报修",
            "approve": "受理",
            "reject": "驳回",
            "return": "完成",
        },
        states={
            "pending": "待受理",
            "approved": "处理中",
            "rejected": "已驳回",
            "returned": "已完成",
        },
        site_menu="楼栋房间",
        type_menu="报修类型",
        users_menu="学生管理",
        auth_eyebrow="宿舍服务",
        auth_lead="验证码登录；学生可提交报修，宿管受理跟进。",
        auth_points=["验证码登录", "报修申请", "受理进度"],
        register_hint="注册后以学生身份提交报修",
        notice_title="报修须知",
        notice_body="请如实填写宿舍与故障描述并上传现场照片，宿管将尽快受理。",
        notice_page_title="宿舍公告",
        notice_page_lead="报修须知、宿舍安排与临时通知，点击条目阅读全文。",
        two_level_approve=True,
        require_attach=True,
        allow_rating=True,
    )

def _property_schema(title: str, proposal_text: str = "") -> dict[str, Any]:
    """物业报修默认；投诉 / 市政深皮；校园公寓走 campus。"""
    from app.bake.scene_scan import property_product_kind, scene_for
    from app.bake.schema.kind_label_packs import property_ticket_pack

    kind = property_product_kind(title, proposal_text)
    campus = scene_for("DOM-PROPERTY", title, proposal_text) == "campus"
    return standalone_ticket_schema(
        title, **property_ticket_pack(kind, campus=campus)
    )

def _it_schema(title: str, proposal_text: str = "") -> dict[str, Any]:
    """故障报修默认；售后 / 维保深皮；企业运维走 enterprise。"""
    from app.bake.scene_scan import it_product_kind, scene_for
    from app.bake.schema.kind_label_packs import it_ticket_pack

    kind = it_product_kind(title, proposal_text)
    enterprise = scene_for("DOM-IT", title, proposal_text) == "enterprise"
    return standalone_ticket_schema(
        title, **it_ticket_pack(kind, enterprise=enterprise)
    )
