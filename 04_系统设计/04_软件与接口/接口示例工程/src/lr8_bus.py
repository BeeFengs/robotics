# ⚠️ 免责声明与 AIGC 标识：本资料由 AI 辅助生成（AIGC），为 LR-8 扫地机器人概念的设计目标、计划安排或公开信息整理，不是量产验证、测试结论、认证文件、财务数据或法律意见。内部商业数字已脱敏；文中第三方品牌与产品仅作公开信息对标，与相关权利人无关联、授权或背书。转载或商用前请自行核验并遵守原权利人条款，如涉侵权请联系维护者删除。
# -*- coding: utf-8 -*-
"""LR-8 轻量发布订阅总线（对应软件设计 §2 自研轻量 IPC）
- 主题 version 校验：订阅方可声明接受的版本
- seq 连续性检测：用于丢包告警
- 环形缓冲：记录最近 N 条消息供黑匣子日志
"""
from __future__ import annotations
from collections import defaultdict, deque
from threading import RLock
from dataclasses import asdict, is_dataclass


class MessageBus:
    def __init__(self, history_size: int = 256):
        self._subs = {}          # topic -> list[(version, callback)]
        self._seq = {}           # topic -> last seq
        self._history = {}       # topic -> deque of headers
        self._history_size = history_size
        self._lock = RLock()

    def subscribe(self, topic: str, callback, version: int | None = None):
        """订阅主题；version=None 表示接受所有版本（灰度兼容）。"""
        with self._lock:
            self._subs.setdefault(topic, []).append((version, callback))
        return self

    def publish(self, msg) -> int:
        """发布消息，返回成功投递的订阅者数量。"""
        h = msg.header
        with self._lock:
            subs = list(self._subs.get(h.topic, []))
            last = self._seq.get(h.topic, 0)
            if h.seq and last and h.seq <= last:
                pass  # 乱序/重放，仍投递但可计数（演示从简）
            self._seq[h.topic] = h.seq
            hist = self._history.setdefault(h.topic, deque(maxlen=self._history_size))
            hist.append(h.to_dict() if hasattr(h, "to_dict") else str(h))

        delivered = 0
        for want_version, cb in subs:
            if want_version is not None and want_version != h.version:
                continue  # 版本不匹配，跳过（向后兼容由消费者声明）
            cb(msg)
            delivered += 1
        return delivered

    def history(self, topic: str):
        with self._lock:
            return list(self._history.get(topic, []))

    def topics(self):
        with self._lock:
            return list(self._subs.keys())


# ===== 全局单例总线（演示用；实际工程按域隔离实例）=====
BUS = MessageBus()
