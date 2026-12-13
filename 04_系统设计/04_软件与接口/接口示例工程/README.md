> **⚠️ 免责声明与 AIGC 标识：本资料由 AI 辅助生成（AIGC），为 LR-8 扫地机器人概念的设计目标、计划安排或公开信息整理，不是量产验证、测试结论、认证文件、财务数据或法律意见。内部商业数字已脱敏；文中第三方品牌与产品仅作公开信息对标，与相关权利人无关联、授权或背书。转载或商用前请自行核验并遵守原权利人条款，如涉侵权请联系维护者删除。**

# LR-8 模块接口示例工程（可直接运行）

> 对应《LR-8软件设计说明.md》§10 接口契约。7 条 IDL 主题、发布订阅总线、六层模块 stub，重点演示三大机制：**低置信度避障降级不关闭 / OTA A/B 自动回滚 / 状态机看门狗防转圈**。

## 一、目录结构

```
LR-8_模块接口示例工程/
├── README.md                 ← 本文件
├── main.py                   ← 端到端演示（直接运行）
├── idl/
│   └── lr8_messages.proto    ← 规范 IDL（proto3，嵌入式/多语言对接用）
├── include/
│   └── lr8_idl.h             ← 等价 C++ 头（无 protobuf 时的嵌入式对接）
├── src/
│   ├── lr8_idl.py            ← Python 数据类（与 proto 等价）
│   ├── lr8_bus.py            ← 轻量发布订阅总线（含历史缓冲）
│   └── layers.py             ← 六层模块实现（降级/回滚/看门狗）
└── tests/
    ├── test_contracts.py     ← 契约与总线测试（10）
    ├── test_mechanisms.py    ← 三大机制测试（20）
    ├── test_integration.py   ← 集成与静态校验（10）
    ├── run_and_report.py     ← 运行全部用例并导出 test_results.json
    └── generate_docs.py      ← 从实测结果生成测试用例清单与报告
```

> 配套交付（在上一级 `04_系统方案设计/04_软件设计/`）：`LR-8_测试用例清单.md`、`LR-8_测试报告.md`、`test_results.json`。

## 二、快速开始（当前环境已验证）

```bash
# 1) 端到端演示
python main.py

# 2) 全部契约自检（40 项）
python -m unittest discover -s tests -v

# 3) 运行全部用例并导出结构化结果 test_results.json
python tests/run_and_report.py

# 4) 从实测结果生成测试用例清单与测试报告
python tests/generate_docs.py
```

预期：`Ran 40 tests ... OK`；`test_results.json` 显示 `passed=40, failed=0`。

预期：
- `main.py` 打印 5 段流程（正常清洁 → 避障降级 → OTA 回滚 → 看门狗 → 总线自检），结尾显示"全部演示完成"。
- 自检 `Ran 10 tests ... OK`。

无需第三方依赖，Python 3.10+ 即可（`X | None` 类型语法要求 3.10+）。

## 三、7 条接口契约（与 proto / C++ 头一致）

| 主题 | 版本 | 频率 | 生产者→消费者 |
|---|---|---|---|
| `sensor.scan` | v1 | 10–20Hz | L1 → L2/L3 |
| `sensor.frame` | v1 | 30Hz | L1 → L2 |
| `perception.obstacles` | v2 | 10Hz | L2 → L4 |
| `perception.obstacles.degraded` | v2 | 事件 | L2 → L4（低置信度兜底） |
| `localization.pose` | v1 | 100Hz | L3 → L4/L6 |
| `plan.cmd_vel` | v1 | 50Hz | L4 → L1 |
| `app.map_data` | v2 | 按需 | L3 → L6（脱敏） |
| `ota.status` | v1 | 事件 | L5 → L4/L6 |

统一消息头：`topic / version / seq / timestamp_ns / source / trace_id`。字段只增不删，向后兼容。

## 四、三大机制在代码里的位置

1. **低置信度避障降级不关闭**
   - `layers.py / PerceptionLayer.on_frame`：`pose_confidence < 0.6` 时把消息转到 `perception.obstacles.degraded` 主题，丢弃语义标签、只保留几何障碍（CLIFF/UNKNOWN）。
   - `layers.py / PlanningLayer.on_obstacles`：收到 degraded 消息切 `AVOID`（**不是 STOP**）——根治"重定位时避障基本不工作"。
   - 自检：`TestDegradedAvoidance`。

2. **OTA A/B 分区 + 自动回滚**
   - `layers.py / OtaService`：A 活动时写入 B 分区，验签通过才切启动指针；`auto_rollback()` 切回稳定分区并广播 `ota.status{phase=ROLLBACK}`。
   - `layers.py / PlanningLayer.on_ota`：收到 ROLLBACK 切 `RECOVERY` + 降速的保守策略——根治"更新后变差"。
   - 自检：`TestOtaRollback`。

3. **状态机看门狗防转圈**
   - `layers.py / PlanningLayer.watchdog`：AVOID/RELOCATE 状态超 3s 强制转 RECOVERY。
   - `layers.py / HalLayer.watchdog`：`cmd_vel` 超 200ms 未更新即停机。
   - 自检：`TestWatchdog`。

## 五、从示例到量产要替换什么

| 示例里的桩 | 量产要替换为 |
|---|---|
| `HalLayer.emit_sensor` 的模拟 ranges/frame | 真实 dToF/双目/IMU 驱动（走 `include/lr8_idl.h`） |
| `PerceptionLayer._simulate_obstacles` | 端侧 VLM 推理（NPU INT8）+ 几何/语义后融合 |
| `LocalizationLayer.on_scan` 的位姿推进 | 因子图紧耦合 SLAM（雷达+轮速+IMU） |
| `PlanningLayer` 的简化速度策略 | DWA/TEB 局部规划 + 语义代价地图 |
| `OtaService` 的验签注释处 | RSA/ECDSA 验签 + Secure Boot + 灰度发布平台 |
| `MessageBus` 的进程内 dict | 跨进程共享内存/ROS2 DDS/MQTT（保留 IDL 与版本规则） |

## 六、合规与安全提示

- **隐私默认**：`FrameMsg.rgb_jpeg` 在示例中不赋真实图像、不落盘、不上云；量产须保证端侧处理即丢弃（对应 EN 18031 3(3)(e) + GDPR）。
- **安全更新**：`OtaService` 演示了 A/B 与回滚流程，量产必须补齐签名验签、安全启动、灰度比例控制（EN 18031 / CRA）。
- **免责声明**：本工程为 AI 辅助生成的示例/参考实现，非量产代码；接口定义基于公开调研与 LR-8 方案的推断性设计，不构成法律意见。商用前需完成 FTO、安全审计与认证机构复核。侵权联系删除。

## 七、许可说明

- 本示例工程作为本项目的一部分，与全部文档一致，采用仓库根目录 [LICENSE](../../LICENSE) 的 **CC BY-NC-SA 4.0**（署名-非商业性使用-相同方式共享）。
- 说明：Creative Commons 官方**不建议**将 CC 许可用于软件。此处仅作为学习/参考示例，与文档同许可发布；若你希望代码被更广泛复用（含商业场景），建议另行改为 MIT / Apache-2.0 并对该目录单独声明——但这会与本项目"非商用"的整体意图冲突，需你自行权衡。
- 代码为 AI 辅助生成的**参考实现**，非量产代码，不含任何真实设备凭据、密钥或私有协议。
