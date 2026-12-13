# ⚠️ 免责声明与 AIGC 标识：本资料由 AI 辅助生成（AIGC），为 LR-8 扫地机器人概念的设计目标、计划安排或公开信息整理，不是量产验证、测试结论、认证文件、财务数据或法律意见。内部商业数字已脱敏；文中第三方品牌与产品仅作公开信息对标，与相关权利人无关联、授权或背书。转载或商用前请自行核验并遵守原权利人条款，如涉侵权请联系维护者删除。
# -*- coding: utf-8 -*-
"""LR-8 接口契约自检（unittest，无需第三方依赖）
运行：python -m unittest discover -s tests -v
"""
import sys
import os
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from lr8_bus import MessageBus
from lr8_idl import (
    new_header, TOPIC_SCAN, TOPIC_OBSTACLES, TOPIC_CMD_VEL, TOPIC_OTA,
    ScanMsg, ObstaclesMsg, CmdVelMsg, OtaStatusMsg, ObstacleClass,
    LocQuality, VelMode, OtaPhase, Obstacle,
)
from layers import PerceptionLayer, PlanningLayer, HalLayer, OtaService, CONF_THRESHOLD


class TestIDLContract(unittest.TestCase):
    def test_header_fields(self):
        h = new_header(TOPIC_SCAN, 1, 1, "l1_hal")
        d = h.to_dict()
        for k in ("topic", "version", "seq", "timestamp_ns", "source", "trace_id"):
            self.assertIn(k, d)

    def test_topic_versions(self):
        from lr8_idl import TOPIC_VERSIONS
        self.assertEqual(TOPIC_VERSIONS[TOPIC_OBSTACLES], 2)
        self.assertEqual(TOPIC_VERSIONS[TOPIC_CMD_VEL], 1)


class TestBus(unittest.TestCase):
    def test_publish_subscribe(self):
        bus = MessageBus()
        got = []
        bus.subscribe(TOPIC_SCAN, lambda m: got.append(m), version=1)
        m = ScanMsg(new_header(TOPIC_SCAN, 1, 1, "l1_hal"))
        n = bus.publish(m)
        self.assertEqual(n, 1)
        self.assertEqual(len(got), 1)

    def test_version_mismatch_skipped(self):
        bus = MessageBus()
        got = []
        bus.subscribe(TOPIC_SCAN, lambda m: got.append(m), version=1)
        m = ScanMsg(new_header(TOPIC_SCAN, 2, 1, "l1_hal"))  # v2 发布
        bus.publish(m)
        self.assertEqual(len(got), 0)  # 订阅 v1 的不收 v2

    def test_history_buffer(self):
        bus = MessageBus(history_size=4)
        for i in range(10):
            bus.publish(ScanMsg(new_header(TOPIC_SCAN, 1, i, "l1_hal")))
        self.assertEqual(len(bus.history(TOPIC_SCAN)), 4)  # 环形缓冲上限


class TestDegradedAvoidance(unittest.TestCase):
    """核心机制：低置信度/重定位态避障降级不关闭。"""
    def test_low_confidence_degrades(self):
        bus = MessageBus()
        per = PerceptionLayer(bus)
        degraded_msg = None
        for i in range(3):
            f = __import__("lr8_idl").FrameMsg(new_header("sensor.frame", 1, i, "l1_hal"))
            m = per.on_frame(f)
            if m.degraded:
                degraded_msg = m
                break
        self.assertIsNotNone(degraded_msg, "低置信度应触发 degraded")
        self.assertTrue(degraded_msg.degraded)
        # 降级主题上发布，且只保留几何障碍（CLIFF/UNKNOWN）
        for o in degraded_msg.obstacles:
            self.assertIn(o.cls, (ObstacleClass.CLIFF, ObstacleClass.UNKNOWN))

    def test_planning_never_stops_on_degraded(self):
        bus = MessageBus()
        plan = PlanningLayer(bus)
        msg = ObstaclesMsg(
            new_header("perception.obstacles.degraded", 2, 1, "l2_perception"),
            degraded=True, pose_confidence=0.4,
            obstacles=[Obstacle(ObstacleClass.UNKNOWN, 0.4, 0.6, 0.1, False, 5.0)],
        )
        plan.on_obstacles(msg)
        cmd = plan.emit_cmd()
        self.assertEqual(plan.state, VelMode.AVOID)
        self.assertNotEqual(plan.state, VelMode.STOP)  # 不停摆


class TestOtaRollback(unittest.TestCase):
    """核心机制：OTA A/B 分区 + 自动回滚。"""
    def test_ab_slot_switch_and_rollback(self):
        bus = MessageBus()
        ota = OtaService(bus)
        self.assertEqual(ota.active_slot, "A")
        target = ota.start_update("v2.1.0")
        self.assertEqual(target, "B")  # A 活动时写 B
        ota.apply_staged()
        self.assertEqual(ota.active_slot, "B")
        rb = ota.auto_rollback("看门狗复位")
        self.assertEqual(ota.active_slot, "A")  # 回滚到稳定分区
        self.assertEqual(rb.phase, OtaPhase.ROLLBACK)
        self.assertEqual(rb.rollback_count, 1)
        self.assertTrue(rb.version.endswith("stable"))

    def test_rollback_sets_planning_recovery(self):
        bus = MessageBus()
        ota = OtaService(bus)
        plan = PlanningLayer(bus)
        ota.auto_rollback("测试回滚")
        self.assertTrue(plan.rollback_mode)
        self.assertEqual(plan.state, VelMode.RECOVERY)


class TestWatchdog(unittest.TestCase):
    """核心机制：指令超时停机，防原地转圈。"""
    def test_stale_cmd_triggers_estop(self):
        bus = MessageBus()
        hal = HalLayer(bus)
        import time
        cmd = CmdVelMsg(new_header(TOPIC_CMD_VEL, 1, 1, "l4_planning"),
                        mode=VelMode.AUTO, deadline_ns=time.time_ns())
        hal.on_cmd(cmd)
        self.assertEqual(hal.applied_mode, VelMode.AUTO)
        # 回拨时间戳模拟超时
        hal.last_cmd_ns = time.time_ns() - 500_000_000
        hal.watchdog()
        self.assertEqual(hal.applied_mode, VelMode.STOP)


if __name__ == "__main__":
    unittest.main(verbosity=2)
