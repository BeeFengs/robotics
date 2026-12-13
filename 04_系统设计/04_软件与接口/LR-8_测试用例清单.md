> **⚠️ 免责声明与 AIGC 标识：本资料由 AI 辅助生成（AIGC），为 LR-8 扫地机器人概念的设计目标、计划安排或公开信息整理，不是量产验证、测试结论、认证文件、财务数据或法律意见。内部商业数字已脱敏；文中第三方品牌与产品仅作公开信息对标，与相关权利人无关联、授权或背书。转载或商用前请自行核验并遵守原权利人条款，如涉侵权请联系维护者删除。**

# LR-8 模块接口 · 测试用例清单

> 生成时间：2026-12-12T21:21:33+08:00　|　用例总数：**40**　|　全部来自 `test_results.json` 实测结果

## 一、用例概览

| 分组 | 用例数 | 通过 | 失败 |
|---|---:|---:|---:|
| 消息总线 | 3 | 3 | 0 |
| 其他 | 4 | 4 | 0 |
| IDL契约 | 2 | 2 | 0 |
| 机制3-看门狗 | 5 | 5 | 0 |
| 机制2-OTA回滚 | 8 | 8 | 0 |
| 机制1-避障降级 | 8 | 8 | 0 |
| 集成与静态 | 10 | 10 | 0 |

## 二、逐条用例

| # | 用例ID | 分组 | 用例名称 | 验证点 | 实测结果 | 耗时(ms) |
|---:|---|---|---|---|---|---:|
| 1 | `test_history_buffer` | 消息总线 | 环形历史缓冲 | 发布 10 条后历史只保留上限 4 条 | ✅ 通过 | 0.064 |
| 2 | `test_publish_subscribe` | 消息总线 | 单订阅者投递 | 发布 scan 后订阅者收到 1 条 | ✅ 通过 | 0.022 |
| 3 | `test_version_mismatch_skipped` | 消息总线 | 版本不匹配跳过 | 订阅 v1 的消费者不收 v2 消息 | ✅ 通过 | 0.014 |
| 4 | `test_low_confidence_degrades` | 其他 | test_low_confidence_degrades | — | ✅ 通过 | 0.034 |
| 5 | `test_planning_never_stops_on_degraded` | 其他 | test_planning_never_stops_on_degraded | — | ✅ 通过 | 0.022 |
| 6 | `test_header_fields` | IDL契约 | 消息头六字段完整 | Header 含 topic/version/seq/timestamp_ns/source/trace_id | ✅ 通过 | 0.010 |
| 7 | `test_topic_versions` | IDL契约 | 主题版本号正确 | obstacles=v2、cmd_vel=v1 与契约一致 | ✅ 通过 | 0.008 |
| 8 | `test_ab_slot_switch_and_rollback` | 其他 | test_ab_slot_switch_and_rollback | — | ✅ 通过 | 0.032 |
| 9 | `test_rollback_sets_planning_recovery` | 其他 | test_rollback_sets_planning_recovery | — | ✅ 通过 | 0.016 |
| 10 | `test_stale_cmd_triggers_estop` | 机制3-看门狗 | 指令超时停机 | cmd_vel 超 200ms 后 applied_mode=STOP | ✅ 通过 | 0.016 |
| 11 | `test_apply_switches_slot` | 机制2-OTA回滚 | 应用切换启动指针 | apply 后 active_slot=B、phase=APPLIED | ✅ 通过 | 0.024 |
| 12 | `test_initial_slot_is_a` | 机制2-OTA回滚 | 初始分区 A | 启动时 active_slot=A、phase=IDLE | ✅ 通过 | 0.012 |
| 13 | `test_rollback_count_increments` | 机制2-OTA回滚 | 回滚计数递增 | 两次回滚后 rollback_count=2 | ✅ 通过 | 0.016 |
| 14 | `test_rollback_event_drives_planning_recovery` | 机制2-OTA回滚 | 回滚事件驱动规划器 | 规划器收 ROLLBACK 切 RECOVERY | ✅ 通过 | 0.013 |
| 15 | `test_rollback_mode_reduces_speed` | 机制2-OTA回滚 | 回滚后降速保守 | rollback 后 cmd.linear 小于正常值 | ✅ 通过 | 0.021 |
| 16 | `test_rollback_restores_stable_slot` | 机制2-OTA回滚 | 回滚恢复稳定分区 | 回滚后 active_slot=A、phase=ROLLBACK | ✅ 通过 | 0.020 |
| 17 | `test_rollback_version_is_stable` | 机制2-OTA回滚 | 回滚版本为稳定版 | 回滚后版本后缀 stable | ✅ 通过 | 0.012 |
| 18 | `test_update_targets_inactive_slot` | 机制2-OTA回滚 | 更新写非活动分区 | start_update 目标=B，phase=STAGED | ✅ 通过 | 0.015 |
| 19 | `test_degrade_keeps_only_geometric_obstacles` | 机制1-避障降级 | 降级只留几何障碍 | 降级后仅保留 CLIFF/UNKNOWN，去掉 THIN_CARPET | ✅ 通过 | 0.032 |
| 20 | `test_degrade_topic_is_fallback` | 机制1-避障降级 | 降级走兜底主题 | 降级消息转到 perception.obstacles.degraded | ✅ 通过 | 0.024 |
| 21 | `test_degraded_cmd_still_has_speed` | 机制1-避障降级 | 降级仍有速度输出 | 降级后 cmd.linear>0，证明避障未停 | ✅ 通过 | 0.015 |
| 22 | `test_high_confidence_no_degrade` | 机制1-避障降级 | 高置信度不降级 | pose_conf≥0.6 时 degraded=False | ✅ 通过 | 0.015 |
| 23 | `test_low_confidence_triggers_degrade` | 机制1-避障降级 | 低置信度触发降级 | 出现 pose_conf<0.6 时 degraded=True | ✅ 通过 | 0.020 |
| 24 | `test_planning_switches_to_avoid_not_stop` | 机制1-避障降级 | 降级切 AVOID 非 STOP | 收到降级消息规划器切 AVOID，不停摆 | ✅ 通过 | 0.012 |
| 25 | `test_pose_degraded_does_not_disable_avoidance` | 机制1-避障降级 | 定位降级不关闭避障 | pose=DEGRADED 时状态不为 STOP | ✅ 通过 | 0.011 |
| 26 | `test_pose_lost_triggers_relocate` | 机制1-避障降级 | 定位丢失转重定位 | pose=LOST 时状态=RELOCATE | ✅ 通过 | 0.010 |
| 27 | `test_fresh_cmd_no_estop` | 机制3-看门狗 | 新指令不误停机 | watchdog 检查后仍为 AUTO | ✅ 通过 | 0.016 |
| 28 | `test_stale_cmd_triggers_estop` | 机制3-看门狗 | 指令超时停机 | cmd_vel 超 200ms 后 applied_mode=STOP | ✅ 通过 | 0.013 |
| 29 | `test_state_timeout_forces_recovery` | 机制3-看门狗 | 状态超时转恢复 | AVOID 停留>3s 强制 RECOVERY | ✅ 通过 | 0.010 |
| 30 | `test_stop_state_not_affected_by_watchdog` | 机制3-看门狗 | STOP 态不受看门狗影响 | STOP 超时不被重复触发 | ✅ 通过 | 0.009 |
| 31 | `test_demo_covers_five_sections` | 集成与静态 | 演示覆盖五段流程 | 正常清洁/降级/OTA/看门狗/自检均在输出中 | ✅ 通过 | 127.250 |
| 32 | `test_demo_reports_all_passed` | 集成与静态 | 演示结尾成功标记 | 输出含'全部演示完成' | ✅ 通过 | 117.378 |
| 33 | `test_main_runs_successfully` | 集成与静态 | 主程序零退出码 | main.py 运行 returncode=0 | ✅ 通过 | 118.874 |
| 34 | `test_all_eight_topics_in_three_places` | 集成与静态 | 三处 IDL 主题一致 | proto/C++/Python 均含 8 主题 | ✅ 通过 | 1.122 |
| 35 | `test_obstacles_version_is_two_everywhere` | 集成与静态 | obstacles 版本一致 | proto 与 Python 均为 v2 | ✅ 通过 | 0.181 |
| 36 | `test_ota_status_has_rollback_phase` | 集成与静态 | OTA 回滚态三处齐备 | ROLLBACK 在 proto/C++/Python 均存在 | ✅ 通过 | 0.264 |
| 37 | `test_proto_has_unified_header` | 集成与静态 | proto 统一消息头 | 六字段全部在 proto 中定义 | ✅ 通过 | 0.173 |
| 38 | `test_frame_no_real_image_stored` | 集成与静态 | 图像不落盘 | FrameMsg.rgb_jpeg 默认为空 | ✅ 通过 | 0.018 |
| 39 | `test_map_export_has_no_image_field` | 集成与静态 | 地图导出脱敏 | layers.py 无图像字段直接导出 | ✅ 通过 | 0.115 |
| 40 | `test_readme_has_disclaimer` | 集成与静态 | README 合规声明 | 含免责声明与 EN 18031 | ✅ 通过 | 0.110 |

## 三、测试环境与执行方式

- Python：3.13.14
- 平台：Windows-10-10.0.19045-SP0
- 工作目录：`【内部工作目录·已移除】`
- 执行：`python tests/run_and_report.py`（自动运行全部用例并导出 `test_results.json`）
- 单模块复跑：`python -m unittest discover -s tests -v`

## 四、覆盖边界（重要）

本清单覆盖的是 **LR-8 接口示例工程**（可运行的 Python 参考实现）的接口契约、三大软件机制、端到端演示与静态一致性。
以下**未在本次测试中覆盖**，不能据此推断已验证：
- 硬件层：dToF/双目/IMU 真实驱动、7.9cm 结构、越障与防缠绕（需样机）
- 算法层：SLAM 精度、VLM 语义识别准确率、避障 ≥90% 指标（需真实场景数据）
- 认证层：EN 18031 / CRA / FCC / CE 合规（需认证机构与法务复核）
- BOM 与定价：供应商报价（当前为测算区间）

## 五、免责声明

本测试用例清单为 AI 辅助生成的示例工程测试记录，非量产验证报告。商用前需完成 FTO、安全审计、认证机构复核及真实样机测试。侵权联系删除。