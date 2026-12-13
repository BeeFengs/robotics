> **⚠️ 免责声明与 AIGC 标识：本资料由 AI 辅助生成（AIGC），为 LR-8 扫地机器人概念的设计目标、计划安排或公开信息整理，不是量产验证、测试结论、认证文件、财务数据或法律意见。内部商业数字已脱敏；文中第三方品牌与产品仅作公开信息对标，与相关权利人无关联、授权或背书。转载或商用前请自行核验并遵守原权利人条款，如涉侵权请联系维护者删除。**

# LR-8 模块接口 · 测试报告

> 本报告由 `test_results.json` 自动生成，所有数字来自 2026-12-12T21:21:33+08:00 的真实执行，非人工填写。

## 一、执行摘要

| 指标 | 值 |
|---|---:|
| 用例总数 | 40 |
| 通过 | 40 |
| 失败 | 0 |
| 错误 | 0 |
| 跳过 | 0 |
| 通过率 | 100.0% |
| 总耗时 | 0.366 s |

**结论：全部通过** —— 40/40 用例通过。

## 二、测试环境

- Python：3.13.14
- 平台：Windows-10-10.0.19045-SP0
- 生成时间：2026-12-12T21:21:33+08:00
- 依赖：仅 Python 标准库（unittest / json / subprocess），无第三方包

## 三、测试范围

本次针对 **LR-8 模块接口示例工程**（`LR-8_模块接口示例工程/`）执行，覆盖四类：

1. **IDL 契约与消息总线**（10 例）：消息头字段、主题版本、发布订阅、版本过滤、环形缓冲。
2. **三大软件机制**（20 例）：低置信度避障降级不关闭、OTA A/B 分区与自动回滚、看门狗防转圈。
3. **端到端演示**（含于集成组）：`main.py` 五段流程零退出码、关键标记、成功结束。
4. **静态一致性**（含于集成组）：proto/C++/Python 三处 IDL 主题与版本对齐、隐私字段、合规声明。

## 四、逐条结果

| # | 用例 | 结果 | 耗时(ms) |
|---:|---|---|---:|
| 1 | `test_contracts.TestBus.test_history_buffer` | 通过 | 0.064 |
| 2 | `test_contracts.TestBus.test_publish_subscribe` | 通过 | 0.022 |
| 3 | `test_contracts.TestBus.test_version_mismatch_skipped` | 通过 | 0.014 |
| 4 | `test_contracts.TestDegradedAvoidance.test_low_confidence_degrades` | 通过 | 0.034 |
| 5 | `test_contracts.TestDegradedAvoidance.test_planning_never_stops_on_degraded` | 通过 | 0.022 |
| 6 | `test_contracts.TestIDLContract.test_header_fields` | 通过 | 0.010 |
| 7 | `test_contracts.TestIDLContract.test_topic_versions` | 通过 | 0.008 |
| 8 | `test_contracts.TestOtaRollback.test_ab_slot_switch_and_rollback` | 通过 | 0.032 |
| 9 | `test_contracts.TestOtaRollback.test_rollback_sets_planning_recovery` | 通过 | 0.016 |
| 10 | `test_contracts.TestWatchdog.test_stale_cmd_triggers_estop` | 通过 | 0.016 |
| 11 | `test_mechanisms.TestOtaRollback.test_apply_switches_slot` | 通过 | 0.024 |
| 12 | `test_mechanisms.TestOtaRollback.test_initial_slot_is_a` | 通过 | 0.012 |
| 13 | `test_mechanisms.TestOtaRollback.test_rollback_count_increments` | 通过 | 0.016 |
| 14 | `test_mechanisms.TestOtaRollback.test_rollback_event_drives_planning_recovery` | 通过 | 0.013 |
| 15 | `test_mechanisms.TestOtaRollback.test_rollback_mode_reduces_speed` | 通过 | 0.021 |
| 16 | `test_mechanisms.TestOtaRollback.test_rollback_restores_stable_slot` | 通过 | 0.020 |
| 17 | `test_mechanisms.TestOtaRollback.test_rollback_version_is_stable` | 通过 | 0.012 |
| 18 | `test_mechanisms.TestOtaRollback.test_update_targets_inactive_slot` | 通过 | 0.015 |
| 19 | `test_mechanisms.TestPerceptionDegradation.test_degrade_keeps_only_geometric_obstacles` | 通过 | 0.032 |
| 20 | `test_mechanisms.TestPerceptionDegradation.test_degrade_topic_is_fallback` | 通过 | 0.024 |
| 21 | `test_mechanisms.TestPerceptionDegradation.test_degraded_cmd_still_has_speed` | 通过 | 0.015 |
| 22 | `test_mechanisms.TestPerceptionDegradation.test_high_confidence_no_degrade` | 通过 | 0.015 |
| 23 | `test_mechanisms.TestPerceptionDegradation.test_low_confidence_triggers_degrade` | 通过 | 0.020 |
| 24 | `test_mechanisms.TestPerceptionDegradation.test_planning_switches_to_avoid_not_stop` | 通过 | 0.012 |
| 25 | `test_mechanisms.TestPerceptionDegradation.test_pose_degraded_does_not_disable_avoidance` | 通过 | 0.011 |
| 26 | `test_mechanisms.TestPerceptionDegradation.test_pose_lost_triggers_relocate` | 通过 | 0.010 |
| 27 | `test_mechanisms.TestWatchdog.test_fresh_cmd_no_estop` | 通过 | 0.016 |
| 28 | `test_mechanisms.TestWatchdog.test_stale_cmd_triggers_estop` | 通过 | 0.013 |
| 29 | `test_mechanisms.TestWatchdog.test_state_timeout_forces_recovery` | 通过 | 0.010 |
| 30 | `test_mechanisms.TestWatchdog.test_stop_state_not_affected_by_watchdog` | 通过 | 0.009 |
| 31 | `test_integration.TestEndToEndDemo.test_demo_covers_five_sections` | 通过 | 127.250 |
| 32 | `test_integration.TestEndToEndDemo.test_demo_reports_all_passed` | 通过 | 117.378 |
| 33 | `test_integration.TestEndToEndDemo.test_main_runs_successfully` | 通过 | 118.874 |
| 34 | `test_integration.TestIdlConsistency.test_all_eight_topics_in_three_places` | 通过 | 1.122 |
| 35 | `test_integration.TestIdlConsistency.test_obstacles_version_is_two_everywhere` | 通过 | 0.181 |
| 36 | `test_integration.TestIdlConsistency.test_ota_status_has_rollback_phase` | 通过 | 0.264 |
| 37 | `test_integration.TestIdlConsistency.test_proto_has_unified_header` | 通过 | 0.173 |
| 38 | `test_integration.TestPrivacyAndCompliance.test_frame_no_real_image_stored` | 通过 | 0.018 |
| 39 | `test_integration.TestPrivacyAndCompliance.test_map_export_has_no_image_field` | 通过 | 0.115 |
| 40 | `test_integration.TestPrivacyAndCompliance.test_readme_has_disclaimer` | 通过 | 0.110 |

## 五、失败与错误明细

无。全部用例通过，无失败、无错误、无跳过。

## 六、未覆盖项与风险

| 域 | 未覆盖内容 | 原因 | 建议下一步 |
|---|---|---|---|
| 硬件 | 传感器驱动、7.9cm 结构、越障、防缠绕 | 无样机 | 样机 HIL 测试 |
| 算法 | SLAM 精度、VLM 识别率、避障≥90% | 需真实场景数据 | 24 物体集 + 欧洲户型实测 |
| 认证 | EN 18031 / CRA / FCC / CE | 需认证机构 | FTO + 安全审计 + 送检 |
| 成本 | BOM 与定价 | 供应商未报价 | 二次询价 |

## 七、复现方式

```bash
cd LR-8_模块接口示例工程
python tests/run_and_report.py          # 重跑全部用例并刷新 test_results.json
python -m unittest discover -s tests -v # 直接查看逐条输出
```

## 八、免责声明

本报告为 AI 辅助生成的参考实现测试记录，非量产验证报告，不构成法律意见。测试结论仅适用于上述 Python 示例工程，不覆盖真实硬件、算法性能与合规认证。商用前需完成 FTO、安全审计、认证机构复核及真实样机测试。AIGC 辅助生成，侵权联系删除。