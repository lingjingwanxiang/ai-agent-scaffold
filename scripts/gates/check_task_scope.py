#!/usr/bin/env python3
"""Check that modified files are within task scope.

Usage:
    python scripts/gates/check_task_scope.py --task-file <path> --base-ref <ref> [--head-ref HEAD]

Validates that all files changed in the git diff are allowed by
the task contract's scope.allowed_paths and not in scope.forbidden_paths.
"""

import argparse
import fnmatch
import json
import subprocess
import sys

import yaml


def load_contract(path: str) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def get_changed_files(base_ref: str, head_ref: str) -> list:
    try:
        output = subprocess.check_output(
            ["git", "diff", "--name-only", "--diff-filter=ACMR", f"{base_ref}...{head_ref}"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        output = subprocess.check_output(
            ["git", "diff", "--name-only", "--diff-filter=ACMR", base_ref],
            text=True,
            stderr=subprocess.DEVNULL,
        )
    return [f.strip() for f in output.strip().splitlines() if f.strip()]


def matches_any(filepath: str, patterns: list) -> bool:
    for pattern in patterns:
        if fnmatch.fnmatchcase(filepath, pattern):
            return True
        # Also try with ** prefix for nested matches
        if "/" not in pattern and fnmatch.fnmatchcase(filepath, f"**/{pattern}"):
            return True
    return False


def main():
    parser = argparse.ArgumentParser(description="Check task scope compliance")
    parser.add_argument("--task-file", required=True, help="Path to task contract YAML")
    parser.add_argument("--base-ref", default="origin/main", help="Base git ref")
    parser.add_argument("--head-ref", default="HEAD", help="Head git ref")
    args = parser.parse_args()

    contract = load_contract(args.task_file)
    task_id = contract.get("task_id", "UNKNOWN")
    scope = contract.get("scope", {})
    allowed_paths = scope.get("allowed_paths", [])
    forbidden_paths = scope.get("forbidden_paths", [])

    # Implicit global whitelist: state file and memory file for this task
    state_pattern = f"tasks/state/{task_id}.state.yaml"
    global_allowed = [
        state_pattern,
        f"context/memory/{task_id}.memory.yaml",
        "progress.md",
    ]

    changed_files = get_changed_files(args.base_ref, args.head_ref)
    violations = []
    revert_files = []

    for f in changed_files:
        # Check if it's the contract itself
        if f == args.task_file or f == args.task_file.lstrip("./"):
            violations.append({"file": f, "reason": "IMMUTABLE_CONTRACT"})
            revert_files.append(f)
            continue

        # Check forbidden paths
        if matches_any(f, forbidden_paths):
            violations.append({"file": f, "reason": "FORBIDDEN"})
            revert_files.append(f)
            continue

        # Check implicit global whitelist (state, memory, progress)
        if f in global_allowed:
            continue

        # Check allowed paths
        if not matches_any(f, allowed_paths):
            violations.append({"file": f, "reason": "OUT_OF_SCOPE"})
            revert_files.append(f)

    revert_cmd = f"git checkout {args.base_ref} -- " + " ".join(revert_files) if revert_files else ""

    result = {
        "status": "fail" if violations else "pass",
        "violations": violations,
    }
    if revert_cmd:
        result["revert_command"] = revert_cmd

    print(json.dumps(result, indent=2, ensure_ascii=False))
    sys.exit(1 if violations else 0)


if __name__ == "__main__":
    main()
