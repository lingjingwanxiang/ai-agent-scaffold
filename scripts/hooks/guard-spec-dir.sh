#!/usr/bin/env bash
# guard-spec-dir.sh — PreToolUse hook
# Prevents modification of system spec files under context/spec/.
# These files are read-only inputs for spec-planner.

set -euo pipefail

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty' 2>/dev/null || true)

[ -z "$FILE_PATH" ] && exit 0

FILE_PATH="${FILE_PATH#./}"

# Only check files under context/spec/ (but allow README.md)
case "$FILE_PATH" in
  context/spec/README.md)
    exit 0
    ;;
  context/spec/*)
    cat <<'EOF'
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "System spec files under context/spec/ are read-only. They are inputs for spec-planner and must not be modified."
  }
}
EOF
    exit 0
    ;;
  *)
    exit 0
    ;;
esac
