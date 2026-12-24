"""开题 summarize：划分清单 / 散文顿号枚举 / 上限。"""

from __future__ import annotations

import unittest

from app.services.proposal import FEATURE_LINE_LIMIT, summarize_proposal


class SummarizeProposalFeatureLinesTests(unittest.TestCase):
    def test_identity_divide_keeps_all_modules(self) -> None:
        text = (
            "题目：农产品商城\n"
            "用户功能模块划分为：登录注册模块、个人中心模块、商品模块、"
            "购物车模块、订单模块、评价模块、售后模块、客服模块。\n"
            "商家功能模块划分为：登录注册模块、农产品管理模块、订单管理模块、"
            "活动管理模块、评价管理模块。\n"
            "管理员功能模块划分为：用户管理模块、商家管理模块、分类模块、"
            "订单管理模块、活动管理模块、公告模块。\n"
        )
        feats = summarize_proposal(text)["feature_lines"]
        blob = " ".join(feats)
        self.assertIn("商品模块", blob)
        self.assertIn("购物车模块", blob)
        self.assertIn("农产品管理模块", blob)
        self.assertIn("分类模块", blob)
        self.assertGreaterEqual(len(feats), 12)
        self.assertLessEqual(len(feats), FEATURE_LINE_LIMIT)

    def test_prose_impl_enum_splits_short_items(self) -> None:
        text = (
            "一、选题背景\n校园闲置教材流转。\n"
            "四、研究内容\n"
            "本系统实现了登录注册、商品浏览、购物车、订单管理、评价等功能。\n"
        )
        feats = summarize_proposal(text)["feature_lines"]
        self.assertTrue(all(len(x) <= 16 for x in feats), feats)
        self.assertIn("登录注册", feats)
        self.assertIn("商品浏览", feats)
        self.assertIn("购物车", feats)
        self.assertIn("订单管理", feats)
        self.assertFalse(any("实现了" in x and "、" in x for x in feats), feats)

    def test_numbered_feat_list_not_replaced_by_three_module_lines(self) -> None:
        text = (
            "一、选题背景\n见用户模块、管理员模块、读者模块说明。\n"
            "三、主要功能\n"
            "1. 图书分类与书目检索\n"
            "2. 借阅申请与审核\n"
            "3. 归还登记与逾期提醒\n"
            "4. 借阅记录查询\n"
        )
        feats = summarize_proposal(text)["feature_lines"]
        blob = " ".join(feats)
        self.assertIn("借阅申请", blob)
        self.assertIn("逾期提醒", blob)
        self.assertGreaterEqual(len(feats), 4)

    def test_paren_dunhao_does_not_split_details(self) -> None:
        text = (
            "三、主要功能\n"
            "1. 客户跟进记录提交（沟通方式、意向、下次计划）\n"
            "2. 客户档案分类录入与检索\n"
            "3. 主管审核跟进\n"
        )
        feats = summarize_proposal(text)["feature_lines"]
        self.assertNotIn("意向", feats)
        self.assertNotIn("下次计划", feats)
        self.assertTrue(any("跟进记录" in x for x in feats), feats)

    def test_numbered_feat_keeps_dunhao_detail(self) -> None:
        text = (
            "三、主要功能\n"
            "1. 用户注册登录、个人资料与读者证信息维护\n"
            "2. 图书分类与书目档案检索\n"
            "3. 借阅申请与审核\n"
        )
        feats = summarize_proposal(text)["feature_lines"]
        self.assertTrue(any("个人资料" in x for x in feats), feats)

    def test_feat_module_enum_bullet_splits(self) -> None:
        text = (
            "三、主要功能\n"
            "1. 登录注册模块、商品模块、订单模块、购物车模块\n"
        )
        feats = summarize_proposal(text)["feature_lines"]
        self.assertIn("商品模块", feats)
        self.assertIn("购物车模块", feats)

    def test_title_impl_without_enum_not_a_feature(self) -> None:
        text = (
            "选题意义\n"
            "设计并实现了高校图书借阅管理系统，完成工程实践。\n"
            "三、主要功能\n"
            "1. 馆藏检索\n"
            "2. 借阅申请\n"
            "3. 归还登记\n"
        )
        feats = summarize_proposal(text)["feature_lines"]
        self.assertNotIn("高校图书借阅管理系统", feats)


if __name__ == "__main__":
    unittest.main()
