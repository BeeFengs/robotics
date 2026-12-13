# ⚠️ 免责声明与 AIGC 标识：本资料由 AI 辅助生成（AIGC），为 LR-8 扫地机器人概念的设计目标、计划安排或公开信息整理，不是量产验证、测试结论、认证文件、财务数据或法律意见。内部商业数字已脱敏；文中第三方品牌与产品仅作公开信息对标，与相关权利人无关联、授权或背书。转载或商用前请自行核验并遵守原权利人条款，如涉侵权请联系维护者删除。
# -*- coding: utf-8 -*-
"""集成与静态校验：端到端演示、三处 IDL 一致性、文档完整性"""
import sys
import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import lr8_idl as idl
from lr8_bus import MessageBus
from lr8_idl import new_header, ScanMsg, OtaStatusMsg, OtaPhase, TOPIC_OTA


class TestEndToEndDemo(unittest.TestCase):
    def test_main_runs_successfully(self):
        r = subprocess.run([sys.executable, "main.py"], cwd=str(ROOT),
                           capture_output=True, text=True, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_demo_covers_five_sections(self):
        r = subprocess.run([sys.executable, "main.py"], cwd=str(ROOT),
                           capture_output=True, text=True, timeout=30)
        for marker in ("正常清洁", "低置信度避障降级", "OTA A/B", "看门狗", "总线自检"):
            self.assertIn(marker, r.stdout)

    def test_demo_reports_all_passed(self):
        r = subprocess.run([sys.executable, "main.py"], cwd=str(ROOT),
                           capture_output=True, text=True, timeout=30)
        self.assertIn("全部演示完成", r.stdout)


class TestIdlConsistency(unittest.TestCase):
    """三处 IDL（proto / C++ 头 / Python）主题与版本一致性"""
    def setUp(self):
        self.proto = (ROOT / "idl" / "lr8_messages.proto").read_text(encoding="utf-8")
        self.hpp = (ROOT / "include" / "lr8_idl.h").read_text(encoding="utf-8")

    def test_all_eight_topics_in_three_places(self):
        topics = [
            "sensor.scan", "sensor.frame", "perception.obstacles",
            "localization.pose", "plan.cmd_vel", "app.map_data", "ota.status",
            "perception.obstacles.degraded",
        ]
        for t in topics:
            with self.subTest(topic=t):
                self.assertIn(t, self.proto)
                self.assertIn(t, self.hpp)
                self.assertIn(t, open(ROOT / "src" / "lr8_idl.py", encoding="utf-8").read())

    def test_obstacles_version_is_two_everywhere(self):
        self.assertIn("perception.obstacles · v2", self.proto)
        self.assertEqual(idl.TOPIC_VERSIONS["perception.obstacles"], 2)

    def test_ota_status_has_rollback_phase(self):
        self.assertIn("ROLLBACK", self.proto)
        self.assertIn("ROLLBACK", self.hpp)
        self.assertIn("ROLLBACK", open(ROOT / "src" / "lr8_idl.py", encoding="utf-8").read())

    def test_proto_has_unified_header(self):
        for f in ("topic", "version", "seq", "timestamp_ns", "source", "trace_id"):
            self.assertIn(f, self.proto)


class TestPrivacyAndCompliance(unittest.TestCase):
    def test_frame_no_real_image_stored(self):
        f = idl.FrameMsg(new_header("sensor.frame", 1, 1, "l1_hal"))
        self.assertEqual(f.rgb_jpeg, b"")   # 不落盘、不上云

    def test_map_export_has_no_image_field(self):
        from pathlib import Path
        src = (ROOT / "src" / "layers.py").read_text(encoding="utf-8")
        self.assertIn("脱敏", src)
        self.assertNotIn("rgb_jpeg=frame", src)

    def test_readme_has_disclaimer(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("免责声明", readme)
        self.assertIn("EN 18031", readme)


if __name__ == "__main__":
    unittest.main(verbosity=2)
