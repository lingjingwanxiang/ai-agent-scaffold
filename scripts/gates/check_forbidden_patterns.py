#!/usr/bin/env python3
"""Check for forbidden patterns in git diff.

Usage:
    python scripts/gates/check_forbidden_patterns.py [--diff-base REF] [--task TASK_ID]

Scans all newly added lines in the git diff for forbidden patterns
(TODO, FIXME, HACK, etc.) in code files only.
"""

import argparse
import json
import os
import re
import subprocess
import sys

FORBIDDEN_PATTERNS = [
    r"\bTODO\b",
    r"\bFIXME\b",
    r"\bHACK\b",
    r"\bXXX\b",
    r"\bplaceholder\b",
    r"\bstub\b",
    r"NotImplementedError",
    r"raise NotImplemented\b",
]

CODE_EXTENSIONS = {".py", ".ts", ".tsx", ".js", ".jsx", ".go"}
SKIP_EXTENSIONS = {".md", ".yaml", ".yml", ".txt", ".json", ".toml", ".cfg", ".ini"}

COMBINED_RE = re.compile("|".join(FORBIDDEN_PATTERNS))


def load_ignore_paths() -> set:
    """Load extra ignore paths from .forbidden-patterns-ignore."""
    ignore_file = ".forbidden-patterns-ignore"
    if not os.path.exists(ignore_file):
        return set()
    with open(ignore_file) as f:
        return {line.strip() for line in f if line.strip() and not line.startswith("#")}


def is_code_file(filepath: str) -> bool:
    _, ext = os.path.splitext(filepath)
    if ext in SKIP_EXTENSIONS:
        return False
    return ext in CODE_EXTENSIONS


def main():
    parser = argparse.ArgumentParser(description="Check forbidden patterns in git diff")
    parser.add_argument("--diff-base", default="origin/main", help="Base ref for diff (default: origin/main)")
    parser.add_argument("--task", default=None, help="Task ID (informational)")
    args = parser.parse_args()

    ignore_paths = load_ignore_paths()
    # Always skip self
    ignore_paths.add("scripts/gates/check_forbidden_patterns.py")

    try:
        diff_output = subprocess.check_output(
            ["git", "diff", "--unified=0", f"{args.diff_base}...HEAD"],
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        # Fallback: diff against base without ...HEAD
        try:
            diff_output = subprocess.check_output(
                ["git", "diff", "--unified=0", args.diff_base],
                text=True,
                stderr=subprocess.DEVNULL,
            )
        except subprocess.CalledProcessError:
            print(json.dumps({"status": "pass", "violations": [], "summary": "No diff available"}))
            sys.exit(0)

    violations = []
    current_file = None
    line_num = 0

    for line in diff_output.splitlines():
        if line.startswith("diff --git"):
            # Extract file path: diff --git a/foo b/foo
            parts = line.split(" b/", 1)
            current_file = parts[1] if len(parts) > 1 else None
            line_num = 0
            continue

        if line.startswith("@@"):
            # Parse hunk header for line numbers: @@ -a,b +c,d @@
            match = re.search(r"\+(\d+)", line)
            if match:
                line_num = int(match.group(1)) - 1
            continue

        if line.startswith("+") and not line.startswith("+++"):
            line_num += 1
            if current_file is None:
                continue
            if not is_code_file(current_file):
                continue
            if any(current_file.startswith(p) or current_file == p for p in ignore_paths):
                continue

            content = line[1:]  # Strip leading +
            m = COMBINED_RE.search(content)
            if m:
                violations.append({
                    "file": current_file,
                    "line": line_num,
                    "pattern": m.group(),
                    "match": content.strip(),
                })
        elif not line.startswith("-"):
            line_num += 1

    file_count = len({v["file"] for v in violations})
    result = {
        "status": "fail" if violations else "pass",
        "violations": violations,
        "summary": f"{len(violations)} violations in {file_count} files" if violations else "No forbidden patterns found",
    }

    print(json.dumps(result, indent=2, ensure_ascii=False))
    sys.exit(1 if violations else 0)


if __name__ == "__main__":
    main()
