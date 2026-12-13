# ⚠️ 免责声明与 AIGC 标识：本资料由 AI 辅助生成（AIGC），为 LR-8 扫地机器人概念的设计目标、计划安排或公开信息整理，不是量产验证、测试结论、认证文件、财务数据或法律意见。内部商业数字已脱敏；文中第三方品牌与产品仅作公开信息对标，与相关权利人无关联、授权或背书。转载或商用前请自行核验并遵守原权利人条款，如涉侵权请联系维护者删除。
# -*- coding: utf-8 -*-
"""运行全部测试并导出结构化结果 JSON（测试报告由其生成）
运行：python tests/run_and_report.py
"""
import sys
import os
import json
import time
import platform
import unittest
import io
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import test_contracts
import test_mechanisms
import test_integration


class CollectingResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.records = []
        self._start = None

    def startTest(self, test):
        self._start = time.perf_counter()
        super().startTest(test)

    def _record(self, test, status, err=None):
        dur = (time.perf_counter() - self._start) * 1000 if self._start else 0.0
        self.records.append({
            "id": test.id(),
            "status": status,
            "duration_ms": round(dur, 3),
            "error": self._exc_info_to_string(err, test) if err else "",
        })

    def addSuccess(self, test):
        super().addSuccess(test)
        self._record(test, "PASS")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._record(test, "FAIL", err)

    def addError(self, test, err):
        super().addError(test, err)
        self._record(test, "ERROR", err)

    def addSkip(self, test, reason):
        super().addSkip(test, reason)
        self._record(test, "SKIP")


def main():
    modules = [test_contracts, test_mechanisms, test_integration]
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    for m in modules:
        suite.addTests(loader.loadTestsFromModule(m))

    stream = io.StringIO()
    runner = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=CollectingResult)
    t0 = time.perf_counter()
    result = runner.run(suite)
    elapsed = time.perf_counter() - t0

    by_status = {}
    for r in result.records:
        by_status[r["status"]] = by_status.get(r["status"], 0) + 1

    report = {
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "cwd": str(ROOT),
        },
        "summary": {
            "total": len(result.records),
            "passed": by_status.get("PASS", 0),
            "failed": by_status.get("FAIL", 0),
            "errors": by_status.get("ERROR", 0),
            "skipped": by_status.get("SKIP", 0),
            "elapsed_sec": round(elapsed, 3),
        },
        "tests": result.records,
        "raw_output": stream.getvalue(),
    }

    out = ROOT.parent / "test_results.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"测试完成: {report['summary']}")
    print(f"结果已写入: {out}")
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
