"""领域目录 — SHOP/FOOD。"""

from __future__ import annotations

from app.bake.gate_contracts import (
    gate_order_shell,
)

DOMAINS: dict = {
    "DOM-SHOP": {
        "label": "商城",
        # 词表预算 ≤24；网购/零售近义等长尾见 match_hint
        "keywords": [
            "商城", "商品", "购物车", "下单", "电商",
            "二手", "二手交易", "闲置交易", "转卖",
            "文印", "打印店",
            "农资", "特产", "鲜花", "农产品",
            "积分商城", "跑腿代买", "校园跑腿",
            "药店", "旧书回收",
        ],
        "match_hint": (
            "适用：商品浏览、购物车下单交易；校园二手/闲置/转卖、文印打印、农资/农产品/特产鲜花零售、"
            "药店/日用/汽配/宠物用品等社会零售、积分兑换商城、校园跑腿代买（订单向）亦挂本域。"
            "旧书回收、估价、上门回收后上架仍走本域，勿落图书借阅。"
            "多商家入驻/店铺审核仍挂本域（交易壳内附属审核，非独立单据域）。"
            "勿与点餐（食堂菜品）、客房预订、快递驿站取件（包裹核销）或旅行社线路报名混淆。"
        ),
        "entities": ["Product", "Category", "Order", "Cart", "Guestbook", "Notice"],
        "roles": ["user", "admin", "subadmin"],
        "flows": ["加购 → 下单 → 发货"],
        "features": [
            {"name": "用户登录", "status": "baseline"},
            {"name": "个人资料与头像", "status": "baseline"},
            {"name": "管理端工作台", "status": "module"},
            {"name": "商品浏览", "status": "domain"},
            {"name": "购物车下单", "status": "flow"},
            {"name": "订单管理", "status": "flow"},
            {"name": "用户管理", "status": "module"},
            {"name": "公告管理", "status": "module"},
            {"name": "访客留言", "status": "module"},
            {"name": "推荐算法", "status": "out_of_mvp"},
        ],
        "out_of_mvp": ["推荐算法"],
        "themes": [
            {"id": "shop-coral", "label": "促销珊瑚"},
            {"id": "shop-ocean", "label": "清仓海蓝"},
            {"id": "shop-lime", "label": "生鲜青绿"},
            {"id": "shop-gold", "label": "会员金"},
            {"id": "shop-night", "label": "夜间闪购"},
        ],
        "gate": gate_order_shell(
            archive_feature="商品浏览",
            cart_feature="购物车下单",
            orders_feature="订单管理",
        ),
        "runtime": {
            "enable_ticket": False,
            "register_role": "user",
            "archive_category_table": "category",
            "archive_item_table": "product",
            "order_cart_table": "cart_line",
            "order_table": "biz_order",
            "order_line_table": "order_line",
            "use_quota": True,
            # 首页轮播与商品封面同属演示画面；关则只剩空「欢迎使用」
            "portal_banners": True,
        },
    },
    "DOM-FOOD": {
        "label": "点餐",
        "keywords": [
            "点餐", "订餐", "食堂", "外卖", "菜品", "餐厅", "奶茶", "快餐",
            "食堂点餐", "档口", "咖啡厅", "烘焙",
        ],
        "synonyms": {
            "咖啡厅": ("咖啡",),
            "烘焙": ("蛋糕店",),
            "食堂": ("饭堂",),
        },
        "match_hint": (
            "适用：点餐/订餐下单；奶茶/档口/食堂/咖啡厅/烘焙场景均挂本域。"
            "餐饮食品安全排查、追溯上报选事件上报，不要选本域。"
            "校园跑腿代买若主写下单选商城，勿与驿站取件混淆。"
            "宠物咖啡馆到店预约选服务预约（DOM-SALON），勿因「咖啡」抢本域。"
        ),
        "entities": ["Dish", "Order", "Category", "Guestbook", "Notice"],
        "roles": ["user", "admin", "subadmin"],
        "flows": ["选菜 → 下单 → 堂食/自取"],
        "features": [
            {"name": "登录", "status": "baseline"},
            {"name": "个人资料与头像", "status": "baseline"},
            {"name": "管理端工作台", "status": "module"},
            {"name": "菜品浏览", "status": "domain"},
            {"name": "下单取餐", "status": "flow"},
            {"name": "订单管理", "status": "flow"},
            {"name": "用户管理", "status": "module"},
            {"name": "公告管理", "status": "module"},
            {"name": "访客留言", "status": "module"},
        ],
        "out_of_mvp": [],
        "themes": [
            {"id": "food-chili", "label": "食堂红"},
            {"id": "food-bamboo", "label": "清新竹绿"},
            {"id": "food-sesame", "label": "暖米褐"},
            {"id": "food-berry", "label": "果饮紫"},
            {"id": "food-night", "label": "夜宵档"},
        ],
        "gate": gate_order_shell(
            archive_feature="菜品浏览",
            cart_feature="下单取餐",
            orders_feature="订单管理",
        ),
        "runtime": {
            "enable_ticket": False,
            "register_role": "user",
            "archive_category_table": "category",
            "archive_item_table": "dish",
            "order_cart_table": "cart_line",
            "order_table": "biz_order",
            "order_line_table": "order_line",
            "use_quota": True,
            "portal_banners": True,
        },
    }
}
