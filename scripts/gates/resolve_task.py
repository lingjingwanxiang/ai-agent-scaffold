#!/usr/bin/env python3
"""Resolve task ID from PR body or branch name.

Usage:
    python scripts/gates/resolve_task.py --pr-body <text> --branch-name <name> [--shell]

Exit codes:
    0: Found task ID and contract file
    1: Found task ID but contract file doesn't exist
    2: No task ID found
"""

import argparse
import glob
import json
import re
import sys


def find_task_id(pr_body: str, branch_name: str) -> str | None:
    """Extract TASK-xxx from PR body or branch name."""
    # Search in PR body first
    if pr_body:
        match = re.search(r"(TASK-\d+)", pr_body)
        if match:
            return match.group(1)

    # Then in branch name
    if branch_name:
        match = re.search(r"(TASK-\d+)", branch_name)
        if match:
            return match.group(1)

    return None


def find_contract_file(task_id: str) -> str | None:
    """Find the contract YAML file for a task ID."""
    for f in glob.glob("tasks/TASK-*.yaml") + glob.glob("tasks/TASK-*.yml"):
        if task_id in f:
            return f
    return None


def main():
    parser = argparse.ArgumentParser(description="Resolve task ID from PR or branch")
    parser.add_argument("--pr-body", default="", help="PR body text")
    parser.add_argument("--branch-name", default="", help="Branch name")
    parser.add_argument("--shell", action="store_true", help="Output shell-eval format")
    args = parser.parse_args()

    task_id = find_task_id(args.pr_body, args.branch_name)

    if not task_id:
        if args.shell:
            print("TASK_ID=")
            print("TASK_FILE=")
        else:
            print(json.dumps({"status": "not_found", "task_id": None, "task_file": None}))
        sys.exit(2)

    contract_file = find_contract_file(task_id)

    if args.shell:
        print(f"TASK_ID={task_id}")
        print(f"TASK_FILE={contract_file or ''}")
    else:
        print(json.dumps({
            "status": "found" if contract_file else "missing_contract",
            "task_id": task_id,
            "task_file": contract_file,
        }, indent=2))

    sys.exit(0 if contract_file else 1)


if __name__ == "__main__":
    main()
