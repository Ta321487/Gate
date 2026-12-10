"""同壳皮标签包：builder 眉标/字段来自 kind_label_packs，禁止 builder 内 kind 分支。"""

from __future__ import annotations

import unittest

from app.bake.schema.builders_archive import (
    _activity_schema,
    _equip_schema,
    _library_schema,
)
from app.bake.schema.builders_content import (
    _blog_schema,
    _forum_schema,
    _media_schema,
    _music_schema,
)
from app.bake.schema.builders_slot import _hospital_schema, _meeting_schema, _salon_schema
from app.bake.schema.builders_ticket import _it_schema, _property_schema
from app.bake.schema.kind_label_packs import (
    activity_label_pack,
    hospital_label_pack,
    it_ticket_pack,
    library_label_pack,
    meeting_label_pack,
    property_ticket_pack,
    salon_label_pack,
)


class KindLabelPackTests(unittest.TestCase):
    def test_salon_kinds_eyebrow(self) -> None:
        cases = [
            ("校园私教健身预约系统", "fitness", "健身预约"),
            ("心理咨询预约平台", "counsel", "心理咨询预约"),
            ("驾校练车预约", "drive", "练车预约"),
            ("美发门店预约", "salon", "服务预约"),
        ]
        for title, kind, brow in cases:
            with self.subTest(kind=kind):
                self.assertEqual(salon_label_pack(kind)["eyebrow"], brow)
                schema = _salon_schema(title, "")
                self.assertEqual(schema["labels"]["authEyebrow"], brow)

    def test_hospital_kinds_eyebrow_and_visit(self) -> None:
        cases = [
            ("宠物医院挂号预约", "pet", "宠物挂号", "病情简述"),
            ("疫苗接种预约系统", "vaccine", "疫苗预约", "接种备注"),
            ("校医院门诊挂号", "clinic", "门诊挂号", "症状简述"),
            ("政务大厅窗口取号", "window", "窗口取号", "办事说明"),
        ]
        for title, kind, brow, symptom in cases:
            with self.subTest(kind=kind):
                pack = hospital_label_pack(kind)
                self.assertEqual(pack["eyebrow"], brow)
                self.assertEqual(pack["symptom_lab"], symptom)
                self.assertTrue(pack["visit_opts"])
                schema = _hospital_schema(title, "")
                self.assertEqual(schema["labels"]["authEyebrow"], brow)
                resv = schema["entities"]["reservation"]
                self.assertEqual(resv["symptomNoteLabel"], symptom)
                self.assertEqual(resv["visitTypeOptions"], pack["visit_opts"])

    def test_meeting_kinds_noun(self) -> None:
        cases = [
            ("自习室预约管理系统", "study", "自习室"),
            ("琴房预约系统", "piano", "琴房"),
            ("会议室预约系统", "meeting", "会议室"),
        ]
        for title, kind, noun in cases:
            with self.subTest(kind=kind):
                self.assertEqual(meeting_label_pack(kind)["noun"], noun)
                schema = _meeting_schema(title, "")
                self.assertEqual(schema["labels"]["authEyebrow"], f"{noun}预约")

    def test_content_eyebrows(self) -> None:
        media = _media_schema("在线点播课视频平台", "")
        self.assertEqual(media["labels"]["authEyebrow"], "点播课")
        self.assertIn("课程库", media["menus"]["admin"][1]["label"])
        self.assertEqual(
            _music_schema("KTV 点歌台系统", "")["labels"]["authEyebrow"],
            "点歌台",
        )
        blog = _blog_schema("记者站稿件发布系统", "")
        self.assertEqual(blog["labels"]["authEyebrow"], "记者站稿件")
        self.assertEqual((blog.get("seeds") or {}).get("noticeTitle"), "投稿须知")
        self.assertEqual(
            _forum_schema("校园表白墙系统", "")["labels"]["authEyebrow"],
            "表白墙",
        )

    def test_library_archive_and_default(self) -> None:
        self.assertEqual(library_label_pack("archive")["brow"], "档案借阅")
        arch = _library_schema("档案馆卷宗借阅管理系统", "")
        self.assertEqual(arch["labels"]["authEyebrow"], "档案借阅")
        self.assertEqual(arch["entities"]["archive"]["label"], "卷宗")
        lib = _library_schema("图书借阅管理系统", "")
        self.assertEqual(lib["labels"]["authEyebrow"], "欢迎使用")

    def test_equip_costume_loan_word(self) -> None:
        schema = _equip_schema("演出服装道具租借系统", "")
        self.assertEqual(schema["labels"]["authEyebrow"], "演出道具")
        self.assertIn("租借", schema["labels"]["authLead"])

    def test_activity_cert_and_ticket(self) -> None:
        cert = activity_label_pack("cert", "证书报考培训")
        self.assertEqual(cert["eyebrow"], "证书报考")
        self.assertEqual(
            _activity_schema("证书报考培训管理系统", "")["labels"]["authEyebrow"],
            "证书报考",
        )
        tick = _activity_schema("歌剧票务领票报名", "")
        self.assertEqual(tick["labels"]["authEyebrow"], "歌剧票务")
        self.assertEqual(tick["entities"]["ticket"]["labelPlural"], "领票")

    def test_property_municipal_and_it_aftersales(self) -> None:
        muni = property_ticket_pack("municipal", campus=False)
        self.assertEqual(muni["auth_eyebrow"], "市政报修")
        self.assertEqual(
            _property_schema("市政设施报修平台", "")["labels"]["authEyebrow"],
            "市政报修",
        )
        after = it_ticket_pack("aftersales", enterprise=False)
        self.assertEqual(after["auth_eyebrow"], "客服售后")
        self.assertEqual(
            _it_schema("电商客服售后工单系统", "")["labels"]["authEyebrow"],
            "客服售后",
        )


if __name__ == "__main__":
    unittest.main()
