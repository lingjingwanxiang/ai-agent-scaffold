#!/usr/bin/env bash
# guard-contract.sh — PreToolUse hook
# Prevents modification of task contract files. State files are allowed.
# Usage: Receives JSON on stdin with .tool_input.file_path

set -euo pipefail

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty' 2>/dev/null || true)

# No file path → allow
[ -z "$FILE_PATH" ] && exit 0

# Normalize: strip leading ./
FILE_PATH="${FILE_PATH#./}"

# Allow state files
case "$FILE_PATH" in
  tasks/state/*) exit 0 ;;
esac

# Block task contract files
case "$FILE_PATH" in
  tasks/TASK-*.yaml|tasks/TASK-*.yml)
    cat <<'EOF'
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "Task contracts are immutable. Only tasks/state/ is writable."
  }
}
EOF
    exit 0
    ;;
esac

exit 0
