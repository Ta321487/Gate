"""跨页状态脸：短/长标唯一真源 statusFace.js，禁止平行造词。"""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FACE = ROOT / "frontend" / "src" / "statusFace.js"
OPS = ROOT / "frontend" / "src" / "opsShared.js"
READY = ROOT / "frontend" / "src" / "deliveryReadiness.js"
STAGES = ROOT / "frontend" / "src" / "deliveryStages.js"
OPS_HOME = ROOT / "frontend" / "src" / "views" / "OpsHome.vue"
PROJECTS = ROOT / "frontend" / "src" / "views" / "Projects.vue"
ABSORB = ROOT / "frontend" / "src" / "views" / "ThesisAbsorb.vue"


class StatusFaceContractTest(unittest.TestCase):
    def test_status_face_is_single_source(self) -> None:
        self.assertTrue(FACE.is_file())
        face = FACE.read_text(encoding="utf-8")
        self.assertIn("待确认匹配", face)
        self.assertIn("门禁未过", face)
        self.assertIn("生成失败", face)
        self.assertIn("bakeFailBannerTitle", face)
        self.assertIn("出包收口未过", face)
        self.assertIn("布局未过", face)
        self.assertIn("控件未过", face)
        self.assertIn("库表未过", face)
        self.assertIn("构建未过", face)
        self.assertNotIn("生成失败 · 质检未过", face)
        self.assertNotIn("待匹配确认", face)

        ops = OPS.read_text(encoding="utf-8")
        self.assertIn("from './statusFace.js'", ops)
        self.assertIn("projectStatusShort", ops)
        self.assertIn("gateFaceLabel", ops)
        self.assertIn("formatTokenQuota", ops)

        ready = READY.read_text(encoding="utf-8")
        self.assertIn("statusFace.js", ready)
        self.assertNotIn("title: '待匹配确认'", ready)
        self.assertNotIn("title: '门禁失败'", ready)

        stages = STAGES.read_text(encoding="utf-8")
        self.assertIn("statusFace.js", stages)
        self.assertNotIn("'待匹配确认'", stages)

    def test_ops_projects_absorb_wire_shared_face(self) -> None:
        home = OPS_HOME.read_text(encoding="utf-8")
        self.assertIn("projectStatusShort", home)
        self.assertIn("formatTokenQuota", home)
        self.assertIn("gateFaceLabel", home)
        self.assertIn("门禁未过", home)
        self.assertNotIn("门禁失败", home)

        proj = PROJECTS.read_text(encoding="utf-8")
        self.assertIn("formatTokenQuota", proj)
        self.assertIn("STATUS_FACE", proj)
        self.assertNotIn("门禁失败", proj)

        absorb = ABSORB.read_text(encoding="utf-8")
        self.assertIn("absorb_llm_face", absorb)
        # 禁止前端再本地映射预算中文长句
        self.assertNotIn("Token 预算用尽", absorb)
        self.assertNotIn("上次因预算跳过，本月可重抽", absorb)


if __name__ == "__main__":
    unittest.main()
