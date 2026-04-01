#!/usr/bin/env python3
"""检查 task 的前置依赖是否已完成"""

import yaml
import sys
import json
import glob
from pathlib import Path


def find_state(task_id):
    """查找 task 的 state 文件"""
    pattern = f"tasks/state/{task_id}*.state.yaml"
    matches = glob.glob(pattern)
    if matches:
        return matches[0]
    # 尝试不带后缀的精确匹配
    direct = Path(f"tasks/state/{task_id}.state.yaml")
    return str(direct) if direct.exists() else None


def main():
    if len(sys.argv) < 2:
        print("Usage: check_task_deps.py <task-contract-file>")
        sys.exit(2)

    task_file = sys.argv[1]
    contract = yaml.safe_load(Path(task_file).read_text())
    task_id = contract["task_id"]
    deps = contract.get("interfaces", {}).get("depends_on", [])

    if not deps:
        print(json.dumps({"status": "pass", "task_id": task_id, "message": "无前置依赖"}))
        sys.exit(0)

    issues = []
    for dep in deps:
        dep_task = dep.split("#")[0]  # "TASK-001#UserModel" → "TASK-001"
        state_file = find_state(dep_task)

        if not state_file:
            issues.append({"dep": dep_task, "reason": "state 文件不存在"})
            continue

        state = yaml.safe_load(Path(state_file).read_text())
        if state.get("status") != "done":
            issues.append({
                "dep": dep_task,
                "reason": f"状态为 {state.get('status')}，未完成",
            })

    if issues:
        result = {
            "status": "fail",
            "task_id": task_id,
            "unmet_dependencies": issues,
            "message": f"{len(issues)} 个前置依赖未满足",
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        sys.exit(1)
    else:
        result = {
            "status": "pass",
            "task_id": task_id,
            "message": f"所有 {len(deps)} 个前置依赖已完成",
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        sys.exit(0)


if __name__ == "__main__":
    main()
