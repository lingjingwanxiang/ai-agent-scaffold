#!/usr/bin/env python3
"""在 CI 通过或 task 完成时采集质量快照"""

import yaml
import subprocess
import os
import re
import datetime
from pathlib import Path


def count_tests():
    """统计测试用例数量"""
    count = 0
    for ext in ["test_*.py", "*_test.py", "*.test.ts", "*.spec.ts"]:
        for f in Path(".").rglob(ext):
            content = f.read_text(errors="ignore")
            count += len(re.findall(r'\b(def test_|it\(|test\(|describe\()', content))
    return count


def count_loc():
    """统计代码行数（排除测试和生成物）"""
    total = 0
    for ext in ["*.py", "*.ts", "*.tsx", "*.js", "*.jsx", "*.go"]:
        for f in Path("src").rglob(ext) if Path("src").exists() else []:
            total += len(f.read_text(errors="ignore").splitlines())
    return total


def count_lint_warnings():
    """运行 lint 并统计警告数"""
    try:
        result = subprocess.run(
            ["make", "lint"], capture_output=True, text=True, timeout=60
        )
        # 粗略统计输出中的 warning 行数
        return result.stdout.count("warning") + result.stderr.count("warning")
    except Exception:
        return -1  # 无法运行


def get_coverage():
    """获取测试覆盖率"""
    try:
        result = subprocess.run(
            ["make", "test-coverage"], capture_output=True, text=True, timeout=120
        )
        # 从输出中提取覆盖率百分比
        match = re.search(r'(\d+)%', result.stdout + result.stderr)
        return int(match.group(1)) if match else -1
    except Exception:
        return -1


def collect():
    snapshot = {
        "date": datetime.datetime.now().isoformat(),
        "task_id": os.environ.get("CURRENT_TASK_ID", "unknown"),
        "test_count": count_tests(),
        "test_coverage_pct": get_coverage(),
        "lint_warnings": count_lint_warnings(),
        "lines_of_code": count_loc(),
    }

    trend_file = Path("metrics/quality-trend.yaml")
    trend_file.parent.mkdir(exist_ok=True)

    if trend_file.exists():
        trend = yaml.safe_load(trend_file.read_text()) or {}
    else:
        trend = {}

    snapshots = trend.get("snapshots", [])
    snapshots.append(snapshot)
    trend["snapshots"] = snapshots

    trend_file.write_text(yaml.dump(trend, allow_unicode=True, default_flow_style=False))
    return snapshot


if __name__ == "__main__":
    s = collect()
    print(f"度量采集完成: {s['test_count']} tests, {s['lines_of_code']} LOC")
