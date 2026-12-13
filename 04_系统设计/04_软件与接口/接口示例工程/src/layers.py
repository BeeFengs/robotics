# ⚠️ 免责声明与 AIGC 标识：本资料由 AI 辅助生成（AIGC），为 LR-8 扫地机器人概念的设计目标、计划安排或公开信息整理，不是量产验证、测试结论、认证文件、财务数据或法律意见。内部商业数字已脱敏；文中第三方品牌与产品仅作公开信息对标，与相关权利人无关联、授权或背书。转载或商用前请自行核验并遵守原权利人条款，如涉侵权请联系维护者删除。
# -*- coding: utf-8 -*-
"""LR-8 六层模块样例实现
重点演示三个设计机制：
1) L2 低置信度/重定位态 → 避障降级不关闭（根治 RTINGS 指出的"重定位避障失效"）
2) L5 OTA A/B 分区 + 自动回滚（根治石头/追觅"更新后变差"）
3) L4 状态机带超时看门狗（防"原地转圈"无限循环）
"""
from __future__ import annotations
import time
import math
from lr8_idl import (
    new_header, TOPIC_SCAN, TOPIC_FRAME, TOPIC_OBSTACLES,
    TOPIC_OBSTACLES_DEGRADED, TOPIC_POSE, TOPIC_CMD_VEL, TOPIC_MAP, TOPIC_OTA,
    ScanMsg, FrameMsg, Obstacle, ObstaclesMsg, PoseMsg, CmdVelMsg,
    MapDataMsg, OtaStatusMsg, ObstacleClass, LocQuality, VelMode, OtaPhase,
)
from lr8_bus import MessageBus

CONF_THRESHOLD = 0.6          # VLM 置信度阈值，低于此降级
STALE_CMD_MS = 200            # 指令超时，超时 L1 停机


# ============ L1 硬件抽象层 ============
class HalLayer:
    """发布 scan/frame；订阅 cmd_vel 并做超时停机保护。"""
    def __init__(self, bus: MessageBus):
        self.bus = bus
        self.seq = 0
        self.last_cmd_ns = 0
        self.applied_mode = VelMode.STOP
        bus.subscribe(TOPIC_CMD_VEL, self.on_cmd)

    def on_cmd(self, msg: CmdVelMsg):
        self.last_cmd_ns = msg.header.timestamp_ns
        self.applied_mode = msg.mode
        if msg.mode == VelMode.STOP:
            self._estop("收到停机指令")

    def _estop(self, reason: str):
        self.applied_mode = VelMode.STOP

    def watchdog(self, now_ns: int | None = None):
        """指令看门狗：超时未收到新指令 → 停机，防原地转圈。"""
        now = now_ns or time.time_ns()
        if self.applied_mode != VelMode.STOP and (now - self.last_cmd_ns) / 1e6 > STALE_CMD_MS:
            self._estop("cmd_vel 超时")

    def emit_sensor(self):
        self.seq += 1
        ranges = [round(0.5 + 2.0 * abs(math.sin(i * 0.1)), 3) for i in range(36)]
        scan = ScanMsg(new_header(TOPIC_SCAN, 1, self.seq, "l1_hal"),
                       ranges=ranges, angle_min=-math.pi, angle_increment=math.pi / 18, range_max=8.0)
        frame = FrameMsg(new_header(TOPIC_FRAME, 1, self.seq, "l1_hal"),
                         capture_ts_ns=scan.header.timestamp_ns)
        # 隐私：rgb_jpeg 仅端侧存活，这里不赋真实图像、不落盘
        self.bus.publish(scan)
        self.bus.publish(frame)
        return scan, frame


# ============ L2 感知融合层（★差异化核心）============
class PerceptionLayer:
    """订阅 frame；发布 obstacles。低置信度/重定位态 → 发布 degraded 兜底主题。"""
    def __init__(self, bus: MessageBus):
        self.bus = bus
        self.seq = 0
        self.degraded_count = 0
        bus.subscribe(TOPIC_FRAME, self.on_frame, version=1)

    def on_frame(self, frame: FrameMsg):
        self.seq += 1
        # 模拟：交替产生高/低置信度，演示降级路径
        high_conf = (self.seq % 3 != 0)
        pose_conf = 0.92 if high_conf else 0.45  # 低置信度模拟重定位态
        obstacles = self._simulate_obstacles(high_conf)
        degraded = (pose_conf < CONF_THRESHOLD)

        msg = ObstaclesMsg(
            new_header(TOPIC_OBSTACLES, 2, self.seq, "l2_perception"),
            obstacles=obstacles, degraded=degraded, pose_confidence=pose_conf,
        )
        if degraded:
            self.degraded_count += 1
            msg.header.topic = TOPIC_OBSTACLES_DEGRADED  # 兜底主题
            # 降级：丢弃语义标签，仅保留几何最近障碍（保守膨胀）
            msg.obstacles = [o for o in obstacles if o.cls in (ObstacleClass.CLIFF, ObstacleClass.UNKNOWN)]
        self.bus.publish(msg)
        return msg

    def _simulate_obstacles(self, high_conf: bool):
        if high_conf:
            return [
                Obstacle(ObstacleClass.CABLE, 0.91, 0.8, 0.2, False, 3.0),
                Obstacle(ObstacleClass.THIN_CARPET, 0.88, 1.2, -0.4, True, 0.1),
            ]
        return [Obstacle(ObstacleClass.UNKNOWN, 0.41, 0.6, 0.1, False, 5.0)]


# ============ L3 定位建图层 ============
class LocalizationLayer:
    """订阅 scan；发布 pose。低质量定位时标注 DEGRADED 供 L4 感知。"""
    def __init__(self, bus: MessageBus):
        self.bus = bus
        self.seq = 0
        self.x = self.y = self.theta = 0.0
        bus.subscribe(TOPIC_SCAN, self.on_scan, version=1)

    def on_scan(self, scan: ScanMsg):
        self.seq += 1
        # 模拟位姿推进与质量波动
        self.x += 0.03
        self.theta += 0.01
        quality = LocQuality.GOOD if self.seq % 3 != 0 else LocQuality.DEGRADED
        pose = PoseMsg(
            new_header(TOPIC_POSE, 1, self.seq, "l3_localization"),
            x=round(self.x, 3), y=self.y, theta=round(self.theta, 3),
            floor_id=1, quality=quality,
        )
        self.bus.publish(pose)
        return pose


# ============ L4 决策规划层（★差异化核心）============
class PlanningLayer:
    """订阅 obstacles/pose/ota.status；发布 cmd_vel。
    状态机带超时看门狗；OTA ROLLBACK 时切保守策略。"""
    def __init__(self, bus: MessageBus):
        self.bus = bus
        self.seq = 0
        self.state = VelMode.AUTO
        self.state_enter_ns = time.time_ns()
        self.rollback_mode = False
        bus.subscribe(TOPIC_OBSTACLES, self.on_obstacles, version=2)
        bus.subscribe(TOPIC_OBSTACLES_DEGRADED, self.on_obstacles, version=2)
        bus.subscribe(TOPIC_POSE, self.on_pose, version=1)
        bus.subscribe(TOPIC_OTA, self.on_ota, version=1)

    def _transition(self, new_state: VelMode, reason: str):
        if new_state != self.state:
            self.state = new_state
            self.state_enter_ns = time.time_ns()

    def on_obstacles(self, msg: ObstaclesMsg):
        if msg.degraded:
            self._transition(VelMode.AVOID, "低置信度降级：纯几何避障")
        elif any(o.cls in (ObstacleClass.CABLE, ObstacleClass.CLIFF) and not o.crossable for o in msg.obstacles):
            self._transition(VelMode.AVOID, "语义避障：线缆/悬崖")
        else:
            self._transition(VelMode.AUTO, "路径通畅")

    def on_pose(self, msg: PoseMsg):
        if msg.quality == LocQuality.LOST:
            self._transition(VelMode.RELOCATE, "定位丢失，重定位")
        # DEGRADED 时不关闭避障，仅降速（关键：不因重定位而停止避障）

    def on_ota(self, msg: OtaStatusMsg):
        if msg.phase == OtaPhase.ROLLBACK:
            self.rollback_mode = True
            self._transition(VelMode.RECOVERY, "OTA 回滚：切稳定版保守策略")

    def watchdog(self):
        """状态停留超时 → 强制 RECOVERY，防原地转圈。"""
        if self.state in (VelMode.AVOID, VelMode.RELOCATE):
            if (time.time_ns() - self.state_enter_ns) / 1e6 > 3000:
                self._transition(VelMode.RECOVERY, "状态超时看门狗")

    def emit_cmd(self):
        self.seq += 1
        speed = 0.12 if self.rollback_mode else 0.20
        linear = 0.0 if self.state in (VelMode.STOP, VelMode.RECOVERY) else speed
        angular = 0.3 if self.state == VelMode.RELOCATE else (0.15 if self.state == VelMode.AVOID else 0.0)
        cmd = CmdVelMsg(
            new_header(TOPIC_CMD_VEL, 1, self.seq, "l4_planning"),
            linear=round(linear, 2), angular=round(angular, 2), mode=self.state,
            deadline_ns=time.time_ns() + STALE_CMD_MS * 1_000_000,
        )
        self.bus.publish(cmd)
        return cmd


# ============ L5 应用服务层：OTA A/B + 回滚 ============
class OtaService:
    """A/B 分区 + 灰度 + 自动回滚；发布 ota.status。"""
    def __init__(self, bus: MessageBus):
        self.bus = bus
        self.seq = 0
        self.active_slot = "A"
        self.version = "v1.0.0"
        self.rollback_count = 0
        self.phase = OtaPhase.IDLE
        self.canary_ratio = 1.0

    def _emit(self):
        self.seq += 1
        msg = OtaStatusMsg(
            new_header(TOPIC_OTA, 1, self.seq, "l5_ota"),
            version=self.version, phase=self.phase, slot=self.active_slot,
            rollback_count=self.rollback_count, canary_ratio=self.canary_ratio,
        )
        self.bus.publish(msg)
        return msg

    def start_update(self, new_version: str):
        target = "B" if self.active_slot == "A" else "A"
        self.phase = OtaPhase.DOWNLOADING
        self._emit()
        # 验签通过才切换启动指针（伪代码：此处省略 RSA/ECDSA 验签）
        self.phase = OtaPhase.VERIFYING
        self._emit()
        self.phase = OtaPhase.STAGED
        self.version = new_version
        self.target_slot = target
        self._emit()
        return target

    def apply_staged(self):
        """切换启动指针到目标分区。"""
        self.active_slot = getattr(self, "target_slot", self.active_slot)
        self.phase = OtaPhase.APPLIED
        return self._emit()

    def auto_rollback(self, reason: str):
        """连续崩溃/看门狗复位/关键传感器异常 → 回退稳定版。"""
        self.rollback_count += 1
        self.phase = OtaPhase.ROLLBACK
        self.active_slot = "B" if self.active_slot == "A" else "A"
        self.version = "v1.0.0-stable"
        return self._emit()


# ============ L6 交互与安全层 ============
class InteractionLayer:
    """订阅 pose/ota.status；导出脱敏地图与安全状态。"""
    def __init__(self, bus: MessageBus):
        self.bus = bus
        bus.subscribe(TOPIC_POSE, self.on_pose, version=1)
        bus.subscribe(TOPIC_OTA, self.on_ota, version=1)
        self.events = []
        bus.subscribe(TOPIC_OBSTACLES_DEGRADED, lambda m: self.events.append("degraded"))

    def on_pose(self, msg: PoseMsg):
        pass  # App 展示用；位姿为脱敏坐标，非图像

    def on_ota(self, msg: OtaStatusMsg):
        self.events.append(f"ota:{msg.phase.name}:{msg.version}:slot{msg.slot}")

    def export_map(self, floor_id=1):
        # 脱敏：只导出房间语义，无原始图像/人脸
        return MapDataMsg(
            new_header(TOPIC_MAP, 2, 1, "l6_app"),
            floor_id=floor_id,
            rooms=[{"id": 1, "label": "kitchen", "floor_type": "tile", "no_mop": False}],
        )
