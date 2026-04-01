#!/usr/bin/env python3
"""Check acceptance criteria test coverage.

Usage:
    python scripts/gates/check_ac_coverage.py --task <TASK_ID>

Verifies that each testable AC in the task contract has a corresponding
test that references the AC ID (e.g., AC-001) in test files.
"""

import argparse
import glob
import json
import os
import re
import sys

import yaml

TEST_SEARCH_PATHS = [
    "tests/**/*",
    "src/**/*.test.*",
    "src/**/*.spec.*",
    "e2e/**/*",
]

TESTABLE_VERIFY_TYPES = {"test:unit", "test:e2e"}


def find_test_files() -> list:
    files = []
    for pattern in TEST_SEARCH_PATHS:
        files.extend(glob.glob(pattern, recursive=True))
    return [f for f in files if os.path.isfile(f)]


def search_ac_in_files(ac_id: str, test_files: list) -> str | None:
    """Search for AC ID reference in test files. Returns file:line or None."""
    pattern = re.compile(re.escape(ac_id), re.IGNORECASE)
    for filepath in test_files:
        try:
            with open(filepath) as f:
                for i, line in enumerate(f, 1):
                    if pattern.search(line):
                        return f"{filepath}:{i}"
        except (OSError, UnicodeDecodeError):
            continue
    return None


def find_contract(task_id: str) -> str | None:
    """Find contract file for a task ID."""
    for f in glob.glob("tasks/TASK-*.yaml") + glob.glob("tasks/TASK-*.yml"):
        try:
            with open(f) as fh:
                data = yaml.safe_load(fh)
                if data and data.get("task_id") == task_id:
                    return f
        except (OSError, yaml.YAMLError):
            continue
    return None


def main():
    parser = argparse.ArgumentParser(description="Check AC test coverage")
    parser.add_argument("--task", required=True, help="Task ID (e.g., TASK-001)")
    args = parser.parse_args()

    contract_path = find_contract(args.task)
    if not contract_path:
        print(json.dumps({"status": "fail", "error": f"Contract not found for {args.task}"}))
        sys.exit(1)

    with open(contract_path) as f:
        contract = yaml.safe_load(f)

    criteria = contract.get("acceptance", {}).get("criteria", [])
    if not criteria:
        print(json.dumps({"status": "pass", "results": [], "missing": [], "summary": "No criteria defined"}))
        sys.exit(0)

    test_files = find_test_files()
    results = []
    missing = []
    testable_count = 0

    for ac in criteria:
        ac_id = ac.get("id", "")
        verify = ac.get("verify", "manual")

        if verify not in TESTABLE_VERIFY_TYPES:
            results.append({"ac_id": ac_id, "status": "skipped", "verify": verify})
            continue

        testable_count += 1
        found = search_ac_in_files(ac_id, test_files)
        if found:
            results.append({"ac_id": ac_id, "status": "pass", "found_in": found})
        else:
            results.append({
                "ac_id": ac_id,
                "status": "fail",
                "searched_paths": [p.split("*")[0] for p in TEST_SEARCH_PATHS],
            })
            missing.append(ac_id)

    covered = testable_count - len(missing)
    summary = f"{covered}/{testable_count} testable ACs covered" if testable_count > 0 else "No testable ACs"

    result = {
        "status": "fail" if missing else "pass",
        "results": results,
        "missing": missing,
        "summary": summary,
    }

    print(json.dumps(result, indent=2, ensure_ascii=False))
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
