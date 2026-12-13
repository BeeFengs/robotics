# ⚠️ 免责声明与 AIGC 标识：本资料由 AI 辅助生成（AIGC），为 LR-8 扫地机器人概念的设计目标、计划安排或公开信息整理，不是量产验证、测试结论、认证文件、财务数据或法律意见。内部商业数字已脱敏；文中第三方品牌与产品仅作公开信息对标，与相关权利人无关联、授权或背书。转载或商用前请自行核验并遵守原权利人条款，如涉侵权请联系维护者删除。
# -*- coding: utf-8 -*-
"""LR-8 模块接口端到端演示
运行：python main.py
演示四段数据流：①正常清洁 ②低置信度避障降级 ③OTA 灰度与回滚 ④看门狗防转圈
"""
import sys
import time

sys.path.insert(0, "src")

from lr8_bus import MessageBus
from layers import HalLayer, PerceptionLayer, LocalizationLayer, PlanningLayer, OtaService, InteractionLayer
from layers import STALE_CMD_MS
from lr8_idl import OtaPhase, VelMode


def separator(title):
    print("\n" + "=" * 62)
    print(title)
    print("=" * 62)


def main():
    bus = MessageBus()
    hal = HalLayer(bus)
    perception = PerceptionLayer(bus)
    loc = LocalizationLayer(bus)
    planning = PlanningLayer(bus)
    ota = OtaService(bus)
    app = InteractionLayer(bus)

    # ---------- ① 正常清洁循环 ----------
    separator("① 正常清洁：L1 传感器 → L2 感知 → L3 定位 → L4 规划 → L1 执行")
    # 用真实对象驱动一次（总线只存 header，演示中直接调用各层方法）
    scan, frame = hal.emit_sensor()
    loc.on_scan(scan)
    obs = perception.on_frame(frame)
    pose = loc.on_scan(scan)
    cmd = planning.emit_cmd()
    print(f"[L2] 障碍数={len(obs.obstacles)} degraded={obs.degraded} 定位置信度={obs.pose_confidence:.2f}")
    print(f"[L3] 位姿=({pose.x},{pose.y}) 楼层={pose.floor_id} 质量={pose.quality.name}")
    print(f"[L4] 指令: 速度={cmd.linear}m/s 角速度={cmd.angular} 模式={cmd.mode.name}")
    print(f"[L1] 执行模式={hal.applied_mode.name}")

    # ---------- ② 低置信度降级 ----------
    separator("② 低置信度避障降级：重定位态不停摆，回退纯几何避障")
    degraded = None
    for _ in range(3):
        s, f = hal.emit_sensor()
        loc.on_scan(s)
        degraded = perception.on_frame(f)
        if degraded.degraded:
            break
    planning.on_obstacles(degraded) if degraded else None
    print(f"[L2] degraded={degraded.degraded} 主题={degraded.header.topic}")
    print(f"[L2] 降级后障碍类别={[o.cls.name for o in degraded.obstacles]}")
    print(f"[L4] 状态={planning.state.name}（避障降级但未停止）")
    cmd2 = planning.emit_cmd()
    print(f"[L4] 降级后指令: 速度={cmd2.linear}m/s 模式={cmd2.mode.name}")

    # ---------- ③ OTA 灰度与A/B回滚 ----------
    separator("③ OTA A/B 分区 + 自动回滚（根治‘更新后变差’）")
    print(f"[L5] 当前: slot={ota.active_slot} version={ota.version} phase={ota.phase.name}")
    target = ota.start_update("v2.1.0")
    print(f"[L5] 下载+验签通过，暂存到 slot={target} phase={ota.phase.name}")
    ota.apply_staged()
    print(f"[L5] 切换启动指针: slot={ota.active_slot} version={ota.version} phase={ota.phase.name}")
    rb = ota.auto_rollback("看门狗连续复位3次")
    print(f"[L5] 触发回滚: slot={ota.active_slot} version={ota.version} rollback_count={rb.rollback_count}")
    print(f"[L4] 收到回滚事件: rollback_mode={planning.rollback_mode} 状态={planning.state.name}")
    print(f"[L6] App 事件={app.events[-1]}")

    # ---------- ④ 看门狗防转圈 ----------
    separator("④ 状态机看门狗：指令超时停机，防‘原地转圈’")
    hal.emit_sensor()
    cmd3 = planning.emit_cmd()
    print(f"[L4] 发出指令 mode={cmd3.mode.name} deadline_ns={cmd3.deadline_ns}")
    # 模拟指令过期：把 last_cmd_ns 回拨
    hal.last_cmd_ns = time.time_ns() - int(STALE_CMD_MS * 1e6) - 10_000_000
    hal.watchdog()
    print(f"[L1] 看门狗触发后执行模式={hal.applied_mode.name}（超时即停机）")

    # ---------- 总线自检 ----------
    separator("⑤ 总线自检：主题订阅与历史缓冲")
    print(f"订阅主题: {bus.topics()}")
    print(f"sensor.scan 历史消息数: {len(bus.history('sensor.scan'))}")
    print(f"ota.status 历史消息数: {len(bus.history('ota.status'))}")
    mp = app.export_map()
    print(f"[L6] 导出地图: floor={mp.floor_id} rooms={[r['label'] for r in mp.rooms]}（脱敏，无图像）")

    separator("✅ 全部演示完成：7 条契约 + 降级 + 回滚 + 看门狗均跑通")
    return 0


if __name__ == "__main__":
    sys.exit(main())
