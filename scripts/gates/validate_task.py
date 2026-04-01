#!/usr/bin/env python3
"""Validate task contracts and state files.

Usage:
    python scripts/gates/validate_task.py [--task-file <path>]

Without --task-file, scans all YAML files under tasks/.
"""

import argparse
import glob
import json
import os
import re
import sys

import yaml

REQUIRED_CONTRACT_FIELDS = [
    "version", "task_id", "title", "approval_status", "owner",
    "objective", "scope", "acceptance", "non_goals", "rollback",
]

VALID_APPROVAL_STATUSES = {"draft", "approved"}
VALID_STATE_STATUSES = {"todo", "in-progress", "blocked", "done"}
TASK_ID_RE = re.compile(r"^TASK-\d+$")


def validate_contract(filepath: str) -> list:
    """Validate a task contract file. Returns list of error strings."""
    errors = []
    try:
        with open(filepath) as f:
            data = yaml.safe_load(f)
    except Exception as e:
        return [f"Failed to parse {filepath}: {e}"]

    if not isinstance(data, dict):
        return [f"{filepath}: Not a valid YAML mapping"]

    # Required fields
    for field in REQUIRED_CONTRACT_FIELDS:
        if field not in data:
            errors.append(f"{filepath}: Missing required field '{field}'")

    task_id = data.get("task_id", "")

    # task_id format
    if task_id and not TASK_ID_RE.match(str(task_id)):
        errors.append(f"{filepath}: task_id '{task_id}' doesn't match TASK-\\d+ format")

    # Filename should contain task_id
    basename = os.path.basename(filepath)
    if task_id and str(task_id) not in basename:
        errors.append(f"{filepath}: Filename doesn't contain task_id '{task_id}'")

    # approval_status
    status = data.get("approval_status", "")
    if status and status not in VALID_APPROVAL_STATUSES:
        errors.append(f"{filepath}: Invalid approval_status '{status}'. Must be one of: {VALID_APPROVAL_STATUSES}")

    # scope must have allowed_paths and forbidden_paths
    scope = data.get("scope", {})
    if isinstance(scope, dict):
        if "allowed_paths" not in scope:
            errors.append(f"{filepath}: Missing scope.allowed_paths")
        if "forbidden_paths" not in scope:
            errors.append(f"{filepath}: Missing scope.forbidden_paths")

    # acceptance.criteria
    acceptance = data.get("acceptance", {})
    if isinstance(acceptance, dict):
        criteria = acceptance.get("criteria", [])
        if isinstance(criteria, list):
            for i, ac in enumerate(criteria):
                if not isinstance(ac, dict):
                    errors.append(f"{filepath}: acceptance.criteria[{i}] is not a mapping")
                    continue
                if "id" not in ac:
                    errors.append(f"{filepath}: acceptance.criteria[{i}] missing 'id'")
                if "description" not in ac:
                    errors.append(f"{filepath}: acceptance.criteria[{i}] missing 'description'")

    return errors


def validate_state(filepath: str) -> list:
    """Validate a task state file. Returns list of error strings."""
    errors = []
    try:
        with open(filepath) as f:
            data = yaml.safe_load(f)
    except Exception as e:
        return [f"Failed to parse {filepath}: {e}"]

    if not isinstance(data, dict):
        return [f"{filepath}: Not a valid YAML mapping"]

    required = ["version", "task_id", "status", "completed_criteria"]
    for field in required:
        if field not in data:
            errors.append(f"{filepath}: Missing required field '{field}'")

    # status validation
    status = data.get("status", "")
    if status and status not in VALID_STATE_STATUSES:
        errors.append(f"{filepath}: Invalid status '{status}'. Must be one of: {VALID_STATE_STATUSES}")

    # Check corresponding contract exists
    task_id = data.get("task_id", "")
    if task_id:
        contract_found = False
        for f in glob.glob("tasks/TASK-*.yaml") + glob.glob("tasks/TASK-*.yml"):
            if str(task_id) in os.path.basename(f):
                contract_found = True
                break
        if not contract_found:
            errors.append(f"{filepath}: No matching contract found for task_id '{task_id}'")

    return errors


def main():
    parser = argparse.ArgumentParser(description="Validate task contracts and state files")
    parser.add_argument("--task-file", default=None, help="Specific task file to validate")
    args = parser.parse_args()

    all_errors = []

    if args.task_file:
        files = [args.task_file]
    else:
        files = glob.glob("tasks/TASK-*.yaml") + glob.glob("tasks/TASK-*.yml")
        files += glob.glob("tasks/state/*.yaml") + glob.glob("tasks/state/*.yml")

    for filepath in sorted(set(files)):
        if not os.path.exists(filepath):
            all_errors.append(f"File not found: {filepath}")
            continue

        if "/state/" in filepath or "\\state\\" in filepath:
            all_errors.extend(validate_state(filepath))
        else:
            all_errors.extend(validate_contract(filepath))

    if all_errors:
        result = {"status": "fail", "errors": all_errors, "summary": f"{len(all_errors)} errors found"}
        print(json.dumps(result, indent=2, ensure_ascii=False))
        sys.exit(1)
    else:
        result = {"status": "pass", "summary": f"Validated {len(files)} files successfully"}
        print(json.dumps(result, indent=2, ensure_ascii=False))
        sys.exit(0)


if __name__ == "__main__":
    main()
