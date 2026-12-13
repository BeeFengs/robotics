# ⚠️ 免责声明与 AIGC 标识：本资料由 AI 辅助生成（AIGC），为 LR-8 扫地机器人概念的设计目标、计划安排或公开信息整理，不是量产验证、测试结论、认证文件、财务数据或法律意见。内部商业数字已脱敏；文中第三方品牌与产品仅作公开信息对标，与相关权利人无关联、授权或背书。转载或商用前请自行核验并遵守原权利人条款，如涉侵权请联系维护者删除。
# -*- coding: utf-8 -*-
"""LR-8 IDL 数据类（与 idl/lr8_messages.proto 等价）
统一规则：所有消息带 header；字段只增不删、向后兼容。
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import IntEnum
import time


def _ts() -> int:
    return time.time_ns()


@dataclass
class Header:
    topic: str
    version: int
    seq: int
    timestamp_ns: int = field(default_factory=_ts)
    source: str = ""
    trace_id: str = ""  # 脱敏链路 ID，不含图像/人脸

    def to_dict(self):
        return {
            "topic": self.topic, "version": self.version, "seq": self.seq,
            "timestamp_ns": self.timestamp_ns, "source": self.source,
            "trace_id": self.trace_id,
        }


def new_header(topic: str, version: int, seq: int, source: str, trace_id: str = "") -> Header:
    return Header(topic=topic, version=version, seq=seq, source=source, trace_id=trace_id)


class ObstacleClass(IntEnum):
    UNKNOWN = 0
    CABLE = 1
    SHOE = 2
    PET_WASTE = 3
    FURNITURE = 4
    THIN_CARPET = 5  # 可跨越
    CLIFF = 6        # 禁止通行


class LocQuality(IntEnum):
    GOOD = 0
    DEGRADED = 1
    LOST = 2


class VelMode(IntEnum):
    AUTO = 0
    AVOID = 1
    RELOCATE = 2
    RECOVERY = 3
    STOP = 4


class OtaPhase(IntEnum):
    IDLE = 0
    DOWNLOADING = 1
    VERIFYING = 2
    STAGED = 3
    ROLLBACK = 4
    APPLIED = 5


@dataclass
class ScanMsg:
    header: Header
    ranges: list = field(default_factory=list)   # 极坐标距离 (m)
    angle_min: float = 0.0
    angle_increment: float = 0.0
    range_max: float = 8.0


@dataclass
class FrameMsg:
    header: Header
    width: int = 640
    height: int = 480
    rgb_jpeg: bytes = b""       # 端侧处理后即丢弃，禁止上云/落盘
    depth: bytes = b""
    capture_ts_ns: int = 0      # 硬件触发时间戳


@dataclass
class Obstacle:
    cls: ObstacleClass
    confidence: float
    distance_m: float
    bearing_rad: float
    crossable: bool
    cost: float                 # 注入规划器的软约束代价


@dataclass
class ObstaclesMsg:
    header: Header
    obstacles: list = field(default_factory=list)
    degraded: bool = False       # true=低置信度/重定位态，已回退纯几何避障
    pose_confidence: float = 1.0


@dataclass
class PoseMsg:
    header: Header
    x: float = 0.0
    y: float = 0.0
    theta: float = 0.0
    floor_id: int = 1
    quality: LocQuality = LocQuality.GOOD


@dataclass
class CmdVelMsg:
    header: Header
    linear: float = 0.0
    angular: float = 0.0
    mode: VelMode = VelMode.AUTO
    deadline_ns: int = 0         # 超时 L1 停机（防"原地转圈"）


@dataclass
class RoomInfo:
    id: int
    label: str
    floor_type: str
    no_mop: bool = False         # 地暖房禁水


@dataclass
class MapDataMsg:
    header: Header
    floor_id: int
    map_npz: bytes = b""         # 脱敏语义地图，不含原始图像/人脸
    rooms: list = field(default_factory=list)


@dataclass
class OtaStatusMsg:
    header: Header
    version: str = ""
    phase: OtaPhase = OtaPhase.IDLE
    slot: str = "A"              # 活动分区 A / B
    rollback_count: int = 0
    canary_ratio: float = 1.0    # 灰度 0.01–1.0


# ===== 主题常量（与 proto / C++ 头一致）=====
TOPIC_SCAN = "sensor.scan"
TOPIC_FRAME = "sensor.frame"
TOPIC_OBSTACLES = "perception.obstacles"
TOPIC_POSE = "localization.pose"
TOPIC_CMD_VEL = "plan.cmd_vel"
TOPIC_MAP = "app.map_data"
TOPIC_OTA = "ota.status"
TOPIC_OBSTACLES_DEGRADED = "perception.obstacles.degraded"  # 低置信度兜底

TOPIC_VERSIONS = {
    TOPIC_SCAN: 1, TOPIC_FRAME: 1, TOPIC_OBSTACLES: 2,
    TOPIC_POSE: 1, TOPIC_CMD_VEL: 1, TOPIC_MAP: 2, TOPIC_OTA: 1,
    TOPIC_OBSTACLES_DEGRADED: 2,
}
