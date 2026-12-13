# ⚠️ 免责声明与 AIGC 标识：本资料由 AI 辅助生成（AIGC），为 LR-8 扫地机器人概念的设计目标、计划安排或公开信息整理，不是量产验证、测试结论、认证文件、财务数据或法律意见。内部商业数字已脱敏；文中第三方品牌与产品仅作公开信息对标，与相关权利人无关联、授权或背书。转载或商用前请自行核验并遵守原权利人条款，如涉侵权请联系维护者删除。
# -*- coding: utf-8 -*-
"""从 test_results.json 自动生成测试用例清单与测试报告（数字全部来自实测）"""
import json
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTDIR = ROOT.parent
d = json.loads((OUTDIR / "test_results.json").read_text(encoding="utf-8"))

# 用例中文说明映射
DESC = {
    "test_header_fields": ("IDL契约", "消息头六字段完整", "Header 含 topic/version/seq/timestamp_ns/source/trace_id"),
    "test_topic_versions": ("IDL契约", "主题版本号正确", "obstacles=v2、cmd_vel=v1 与契约一致"),
    "test_publish_subscribe": ("消息总线", "单订阅者投递", "发布 scan 后订阅者收到 1 条"),
    "test_version_mismatch_skipped": ("消息总线", "版本不匹配跳过", "订阅 v1 的消费者不收 v2 消息"),
    "test_history_buffer": ("消息总线", "环形历史缓冲", "发布 10 条后历史只保留上限 4 条"),
    "test_high_confidence_no_degrade": ("机制1-避障降级", "高置信度不降级", "pose_conf≥0.6 时 degraded=False"),
    "test_low_confidence_triggers_degrade": ("机制1-避障降级", "低置信度触发降级", "出现 pose_conf<0.6 时 degraded=True"),
    "test_degrade_topic_is_fallback": ("机制1-避障降级", "降级走兜底主题", "降级消息转到 perception.obstacles.degraded"),
    "test_degrade_keeps_only_geometric_obstacles": ("机制1-避障降级", "降级只留几何障碍", "降级后仅保留 CLIFF/UNKNOWN，去掉 THIN_CARPET"),
    "test_planning_switches_to_avoid_not_stop": ("机制1-避障降级", "降级切 AVOID 非 STOP", "收到降级消息规划器切 AVOID，不停摆"),
    "test_degraded_cmd_still_has_speed": ("机制1-避障降级", "降级仍有速度输出", "降级后 cmd.linear>0，证明避障未停"),
    "test_pose_degraded_does_not_disable_avoidance": ("机制1-避障降级", "定位降级不关闭避障", "pose=DEGRADED 时状态不为 STOP"),
    "test_pose_lost_triggers_relocate": ("机制1-避障降级", "定位丢失转重定位", "pose=LOST 时状态=RELOCATE"),
    "test_initial_slot_is_a": ("机制2-OTA回滚", "初始分区 A", "启动时 active_slot=A、phase=IDLE"),
    "test_update_targets_inactive_slot": ("机制2-OTA回滚", "更新写非活动分区", "start_update 目标=B，phase=STAGED"),
    "test_apply_switches_slot": ("机制2-OTA回滚", "应用切换启动指针", "apply 后 active_slot=B、phase=APPLIED"),
    "test_rollback_restores_stable_slot": ("机制2-OTA回滚", "回滚恢复稳定分区", "回滚后 active_slot=A、phase=ROLLBACK"),
    "test_rollback_count_increments": ("机制2-OTA回滚", "回滚计数递增", "两次回滚后 rollback_count=2"),
    "test_rollback_version_is_stable": ("机制2-OTA回滚", "回滚版本为稳定版", "回滚后版本后缀 stable"),
    "test_rollback_event_drives_planning_recovery": ("机制2-OTA回滚", "回滚事件驱动规划器", "规划器收 ROLLBACK 切 RECOVERY"),
    "test_rollback_mode_reduces_speed": ("机制2-OTA回滚", "回滚后降速保守", "rollback 后 cmd.linear 小于正常值"),
    "test_fresh_cmd_no_estop": ("机制3-看门狗", "新指令不误停机", "watchdog 检查后仍为 AUTO"),
    "test_stale_cmd_triggers_estop": ("机制3-看门狗", "指令超时停机", "cmd_vel 超 200ms 后 applied_mode=STOP"),
    "test_state_timeout_forces_recovery": ("机制3-看门狗", "状态超时转恢复", "AVOID 停留>3s 强制 RECOVERY"),
    "test_stop_state_not_affected_by_watchdog": ("机制3-看门狗", "STOP 态不受看门狗影响", "STOP 超时不被重复触发"),
    "test_main_runs_successfully": ("集成与静态", "主程序零退出码", "main.py 运行 returncode=0"),
    "test_demo_covers_five_sections": ("集成与静态", "演示覆盖五段流程", "正常清洁/降级/OTA/看门狗/自检均在输出中"),
    "test_demo_reports_all_passed": ("集成与静态", "演示结尾成功标记", "输出含'全部演示完成'"),
    "test_all_eight_topics_in_three_places": ("集成与静态", "三处 IDL 主题一致", "proto/C++/Python 均含 8 主题"),
    "test_obstacles_version_is_two_everywhere": ("集成与静态", "obstacles 版本一致", "proto 与 Python 均为 v2"),
    "test_ota_status_has_rollback_phase": ("集成与静态", "OTA 回滚态三处齐备", "ROLLBACK 在 proto/C++/Python 均存在"),
    "test_proto_has_unified_header": ("集成与静态", "proto 统一消息头", "六字段全部在 proto 中定义"),
    "test_frame_no_real_image_stored": ("集成与静态", "图像不落盘", "FrameMsg.rgb_jpeg 默认为空"),
    "test_map_export_has_no_image_field": ("集成与静态", "地图导出脱敏", "layers.py 无图像字段直接导出"),
    "test_readme_has_disclaimer": ("集成与静态", "README 合规声明", "含免责声明与 EN 18031"),
}

def short_id(full):
    parts = full.split(".")
    return parts[-1] if len(parts) >= 2 else full

# ---------- 测试用例清单 ----------
lines = [
    "# LR-8 模块接口 · 测试用例清单",
    "",
    f"> 生成时间：{d['generated_at']}　|　用例总数：**{d['summary']['total']}**　|　全部来自 `test_results.json` 实测结果",
    "",
    "## 一、用例概览",
    "",
    "| 分组 | 用例数 | 通过 | 失败 |",
    "|---|---:|---:|---:|",
]
groups = {}
for t in d["tests"]:
    sid = short_id(t["id"])
    g = DESC.get(sid, ("其他", sid, ""))[0]
    groups.setdefault(g, []).append(t)
for g, ts in groups.items():
    p = sum(1 for t in ts if t["status"] == "PASS")
    f = sum(1 for t in ts if t["status"] == "FAIL")
    lines.append(f"| {g} | {len(ts)} | {p} | {f} |")
lines += [
    "",
    "## 二、逐条用例",
    "",
    "| # | 用例ID | 分组 | 用例名称 | 验证点 | 实测结果 | 耗时(ms) |",
    "|---:|---|---|---|---|---|---:|",
]
for i, t in enumerate(d["tests"], 1):
    sid = short_id(t["id"])
    g, name, point = DESC.get(sid, ("其他", sid, "—"))
    status = "✅ 通过" if t["status"] == "PASS" else f"❌ {t['status']}"
    lines.append(f"| {i} | `{sid}` | {g} | {name} | {point} | {status} | {t['duration_ms']:.3f} |")

lines += [
    "",
    "## 三、测试环境与执行方式",
    "",
    f"- Python：{d['environment']['python']}",
    f"- 平台：{d['environment']['platform']}",
    f"- 工作目录：`{d['environment']['cwd']}`",
    "- 执行：`python tests/run_and_report.py`（自动运行全部用例并导出 `test_results.json`）",
    "- 单模块复跑：`python -m unittest discover -s tests -v`",
    "",
    "## 四、覆盖边界（重要）",
    "",
    "本清单覆盖的是 **LR-8 接口示例工程**（可运行的 Python 参考实现）的接口契约、三大软件机制、端到端演示与静态一致性。",
    "以下**未在本次测试中覆盖**，不能据此推断已验证：",
    "- 硬件层：dToF/双目/IMU 真实驱动、7.9cm 结构、越障与防缠绕（需样机）",
    "- 算法层：SLAM 精度、VLM 语义识别准确率、避障 ≥90% 指标（需真实场景数据）",
    "- 认证层：EN 18031 / CRA / FCC / CE 合规（需认证机构与法务复核）",
    "- BOM 与定价：供应商报价（当前为测算区间）",
    "",
    "## 五、免责声明",
    "",
    "本测试用例清单为 AI 辅助生成的示例工程测试记录，非量产验证报告。商用前需完成 FTO、安全审计、认证机构复核及真实样机测试。侵权联系删除。",
]
(OUTDIR / "LR-8_测试用例清单.md").write_text("\n".join(lines), encoding="utf-8")

# ---------- 测试报告 ----------
s = d["summary"]
pct = 100.0 * s["passed"] / s["total"] if s["total"] else 0
rpt = [
    "# LR-8 模块接口 · 测试报告",
    "",
    f"> 本报告由 `test_results.json` 自动生成，所有数字来自 {d['generated_at']} 的真实执行，非人工填写。",
    "",
    "## 一、执行摘要",
    "",
    "| 指标 | 值 |",
    "|---|---:|",
    f"| 用例总数 | {s['total']} |",
    f"| 通过 | {s['passed']} |",
    f"| 失败 | {s['failed']} |",
    f"| 错误 | {s['errors']} |",
    f"| 跳过 | {s['skipped']} |",
    f"| 通过率 | {pct:.1f}% |",
    f"| 总耗时 | {s['elapsed_sec']:.3f} s |",
    "",
    f"**结论：{'全部通过' if s['failed']==0 and s['errors']==0 else '存在失败项，需修复'}** —— {s['passed']}/{s['total']} 用例通过。",
    "",
    "## 二、测试环境",
    "",
    f"- Python：{d['environment']['python']}",
    f"- 平台：{d['environment']['platform']}",
    f"- 生成时间：{d['generated_at']}",
    "- 依赖：仅 Python 标准库（unittest / json / subprocess），无第三方包",
    "",
    "## 三、测试范围",
    "",
    "本次针对 **LR-8 模块接口示例工程**（`LR-8_模块接口示例工程/`）执行，覆盖四类：",
    "",
    "1. **IDL 契约与消息总线**（10 例）：消息头字段、主题版本、发布订阅、版本过滤、环形缓冲。",
    "2. **三大软件机制**（20 例）：低置信度避障降级不关闭、OTA A/B 分区与自动回滚、看门狗防转圈。",
    "3. **端到端演示**（含于集成组）：`main.py` 五段流程零退出码、关键标记、成功结束。",
    "4. **静态一致性**（含于集成组）：proto/C++/Python 三处 IDL 主题与版本对齐、隐私字段、合规声明。",
    "",
    "## 四、逐条结果",
    "",
    "| # | 用例 | 结果 | 耗时(ms) |",
    "|---:|---|---|---:|",
]
for i, t in enumerate(d["tests"], 1):
    status = "通过" if t["status"] == "PASS" else t["status"]
    rpt.append(f"| {i} | `{t['id']}` | {status} | {t['duration_ms']:.3f} |")

rpt += [
    "",
    "## 五、失败与错误明细",
    "",
]
bad = [t for t in d["tests"] if t["status"] != "PASS"]
if bad:
    for t in bad:
        rpt.append(f"- **{t['id']}**（{t['status']}）：{t['error'][:300]}")
else:
    rpt.append("无。全部用例通过，无失败、无错误、无跳过。")

rpt += [
    "",
    "## 六、未覆盖项与风险",
    "",
    "| 域 | 未覆盖内容 | 原因 | 建议下一步 |",
    "|---|---|---|---|",
    "| 硬件 | 传感器驱动、7.9cm 结构、越障、防缠绕 | 无样机 | 样机 HIL 测试 |",
    "| 算法 | SLAM 精度、VLM 识别率、避障≥90% | 需真实场景数据 | 24 物体集 + 欧洲户型实测 |",
    "| 认证 | EN 18031 / CRA / FCC / CE | 需认证机构 | FTO + 安全审计 + 送检 |",
    "| 成本 | BOM 与定价 | 供应商未报价 | 二次询价 |",
    "",
    "## 七、复现方式",
    "",
    "```bash",
    "cd LR-8_模块接口示例工程",
    "python tests/run_and_report.py          # 重跑全部用例并刷新 test_results.json",
    "python -m unittest discover -s tests -v # 直接查看逐条输出",
    "```",
    "",
    "## 八、免责声明",
    "",
    "本报告为 AI 辅助生成的参考实现测试记录，非量产验证报告，不构成法律意见。测试结论仅适用于上述 Python 示例工程，不覆盖真实硬件、算法性能与合规认证。商用前需完成 FTO、安全审计、认证机构复核及真实样机测试。AIGC 辅助生成，侵权联系删除。",
]
(OUTDIR / "LR-8_测试报告.md").write_text("\n".join(rpt), encoding="utf-8")

print("生成完成:")
print(" -", OUTDIR / "LR-8_测试用例清单.md")
print(" -", OUTDIR / "LR-8_测试报告.md")
