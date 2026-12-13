# ⚠️ 免责声明与 AIGC 标识：本资料由 AI 辅助生成（AIGC），为 LR-8 扫地机器人概念的设计目标、计划安排或公开信息整理，不是量产验证、测试结论、认证文件、财务数据或法律意见。内部商业数字已脱敏；文中第三方品牌与产品仅作公开信息对标，与相关权利人无关联、授权或背书。转载或商用前请自行核验并遵守原权利人条款，如涉侵权请联系维护者删除。
# -*- coding: utf-8 -*-
"""LR-8 三大机制测试：避障降级 / OTA 回滚 / 看门狗防转圈"""
import sys
import os
import time
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from lr8_bus import MessageBus
from lr8_idl import (
    new_header, FrameMsg, ObstaclesMsg, Obstacle, PoseMsg, CmdVelMsg,
    OtaStatusMsg, ObstacleClass, LocQuality, VelMode, OtaPhase,
)
from layers import (
    PerceptionLayer, PlanningLayer, HalLayer, OtaService,
    CONF_THRESHOLD, STALE_CMD_MS,
)


class TestPerceptionDegradation(unittest.TestCase):
    """机制1：低置信度/重定位态避障降级不关闭"""

    def setUp(self):
        self.bus = MessageBus()
        self.per = PerceptionLayer(self.bus)
        self.plan = PlanningLayer(self.bus)

    def _frame(self, seq):
        return FrameMsg(new_header("sensor.frame", 1, seq, "l1_hal"))

    def test_high_confidence_no_degrade(self):
        m = self.per.on_frame(self._frame(1))
        self.assertFalse(m.degraded)
        self.assertGreaterEqual(m.pose_confidence, CONF_THRESHOLD)

    def test_low_confidence_triggers_degrade(self):
        m = None
        for i in range(1, 5):
            m = self.per.on_frame(self._frame(i))
            if m.degraded:
                break
        self.assertTrue(m.degraded)
        self.assertLess(m.pose_confidence, CONF_THRESHOLD)

    def test_degrade_topic_is_fallback(self):
        m = None
        for i in range(1, 5):
            m = self.per.on_frame(self._frame(i))
            if m.degraded:
                break
        self.assertEqual(m.header.topic, "perception.obstacles.degraded")

    def test_degrade_keeps_only_geometric_obstacles(self):
        m = None
        for i in range(1, 5):
            m = self.per.on_frame(self._frame(i))
            if m.degraded:
                break
        allowed = (ObstacleClass.CLIFF, ObstacleClass.UNKNOWN)
        self.assertTrue(all(o.cls in allowed for o in m.obstacles))
        self.assertFalse(any(o.cls == ObstacleClass.THIN_CARPET for o in m.obstacles))

    def test_planning_switches_to_avoid_not_stop(self):
        msg = ObstaclesMsg(
            new_header("perception.obstacles.degraded", 2, 1, "l2_perception"),
            degraded=True, pose_confidence=0.4,
            obstacles=[Obstacle(ObstacleClass.UNKNOWN, 0.4, 0.6, 0.1, False, 5.0)],
        )
        self.plan.on_obstacles(msg)
        self.assertEqual(self.plan.state, VelMode.AVOID)
        self.assertNotEqual(self.plan.state, VelMode.STOP)

    def test_degraded_cmd_still_has_speed(self):
        msg = ObstaclesMsg(
            new_header("perception.obstacles.degraded", 2, 1, "l2_perception"),
            degraded=True, pose_confidence=0.4,
        )
        self.plan.on_obstacles(msg)
        cmd = self.plan.emit_cmd()
        self.assertGreater(cmd.linear, 0.0, "降级不等于停机")

    def test_pose_degraded_does_not_disable_avoidance(self):
        self.plan.state = VelMode.AVOID
        pose = PoseMsg(new_header("localization.pose", 1, 1, "l3_localization"),
                       quality=LocQuality.DEGRADED)
        self.plan.on_pose(pose)
        self.assertNotEqual(self.plan.state, VelMode.STOP)

    def test_pose_lost_triggers_relocate(self):
        pose = PoseMsg(new_header("localization.pose", 1, 1, "l3_localization"),
                       quality=LocQuality.LOST)
        self.plan.on_pose(pose)
        self.assertEqual(self.plan.state, VelMode.RELOCATE)


class TestOtaRollback(unittest.TestCase):
    """机制2：OTA A/B 分区 + 自动回滚"""

    def setUp(self):
        self.bus = MessageBus()
        self.ota = OtaService(self.bus)
        self.plan = PlanningLayer(self.bus)

    def test_initial_slot_is_a(self):
        self.assertEqual(self.ota.active_slot, "A")
        self.assertEqual(self.ota.phase, OtaPhase.IDLE)

    def test_update_targets_inactive_slot(self):
        target = self.ota.start_update("v2.1.0")
        self.assertEqual(target, "B")
        self.assertEqual(self.ota.phase, OtaPhase.STAGED)

    def test_apply_switches_slot(self):
        self.ota.start_update("v2.1.0")
        self.ota.apply_staged()
        self.assertEqual(self.ota.active_slot, "B")
        self.assertEqual(self.ota.phase, OtaPhase.APPLIED)

    def test_rollback_restores_stable_slot(self):
        self.ota.start_update("v2.1.0")
        self.ota.apply_staged()
        rb = self.ota.auto_rollback("看门狗复位")
        self.assertEqual(self.ota.active_slot, "A")
        self.assertEqual(rb.phase, OtaPhase.ROLLBACK)

    def test_rollback_count_increments(self):
        self.ota.auto_rollback("r1")
        self.ota.auto_rollback("r2")
        self.assertEqual(self.ota.rollback_count, 2)

    def test_rollback_version_is_stable(self):
        rb = self.ota.auto_rollback("r1")
        self.assertTrue(rb.version.endswith("stable"))

    def test_rollback_event_drives_planning_recovery(self):
        self.ota.auto_rollback("r1")
        self.assertTrue(self.plan.rollback_mode)
        self.assertEqual(self.plan.state, VelMode.RECOVERY)

    def test_rollback_mode_reduces_speed(self):
        normal = self.plan.emit_cmd()
        self.ota.auto_rollback("r1")
        degraded = self.plan.emit_cmd()
        self.assertLess(degraded.linear, normal.linear, "回滚后应降速保守")


class TestWatchdog(unittest.TestCase):
    """机制3：看门狗防转圈"""

    def setUp(self):
        self.bus = MessageBus()
        self.hal = HalLayer(self.bus)
        self.plan = PlanningLayer(self.bus)

    def test_fresh_cmd_no_estop(self):
        cmd = CmdVelMsg(new_header("plan.cmd_vel", 1, 1, "l4_planning"),
                        mode=VelMode.AUTO, deadline_ns=time.time_ns())
        self.hal.on_cmd(cmd)
        self.hal.watchdog()
        self.assertEqual(self.hal.applied_mode, VelMode.AUTO)

    def test_stale_cmd_triggers_estop(self):
        cmd = CmdVelMsg(new_header("plan.cmd_vel", 1, 1, "l4_planning"),
                        mode=VelMode.AUTO, deadline_ns=time.time_ns())
        self.hal.on_cmd(cmd)
        self.hal.last_cmd_ns = time.time_ns() - int(STALE_CMD_MS * 1e6) - 10_000_000
        self.hal.watchdog()
        self.assertEqual(self.hal.applied_mode, VelMode.STOP)

    def test_state_timeout_forces_recovery(self):
        self.plan.state = VelMode.AVOID
        self.plan.state_enter_ns = time.time_ns() - 4_000_000_000  # 4s 前
        self.plan.watchdog()
        self.assertEqual(self.plan.state, VelMode.RECOVERY)

    def test_stop_state_not_affected_by_watchdog(self):
        self.plan.state = VelMode.STOP
        self.plan.state_enter_ns = time.time_ns() - 10_000_000_000
        self.plan.watchdog()
        self.assertEqual(self.plan.state, VelMode.STOP)


if __name__ == "__main__":
    unittest.main(verbosity=2)
