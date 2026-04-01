#!/usr/bin/env bash
# guard-frozen-specs.sh — PreToolUse hook
# Prevents modification of spec files that have status: frozen.
# Usage: Receives JSON on stdin with .tool_input.file_path

set -euo pipefail

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty' 2>/dev/null || true)

[ -z "$FILE_PATH" ] && exit 0

FILE_PATH="${FILE_PATH#./}"

# Only check files under docs/specs/
case "$FILE_PATH" in
  docs/specs/*)
    ;;
  *)
    exit 0
    ;;
esac

# If the file exists and contains "status: frozen" → deny
if [ -f "$FILE_PATH" ] && grep -q '^status: frozen' "$FILE_PATH" 2>/dev/null; then
  cat <<'EOF'
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "This spec file is frozen and cannot be modified. Change status to 'draft' first."
  }
}
EOF
  exit 0
fi

exit 0
