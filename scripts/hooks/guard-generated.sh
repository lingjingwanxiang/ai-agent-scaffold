#!/usr/bin/env bash
# guard-generated.sh — PreToolUse hook
# Prevents direct editing of generated files (CLAUDE.md, AGENTS.md).
# Edit context/constitution.md instead, then run: make gen-agent-configs
# Usage: Receives JSON on stdin with .tool_input.file_path

set -euo pipefail

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty' 2>/dev/null || true)

[ -z "$FILE_PATH" ] && exit 0

BASENAME=$(basename "$FILE_PATH")

case "$BASENAME" in
  CLAUDE.md|AGENTS.md)
    cat <<'EOF'
{
  "hookSpecificOutput": {
    "hookEventName": "PreToolUse",
    "permissionDecision": "deny",
    "permissionDecisionReason": "CLAUDE.md and AGENTS.md are auto-generated. Edit context/constitution.md instead, then run: make gen-agent-configs"
  }
}
EOF
    exit 0
    ;;
esac

exit 0
