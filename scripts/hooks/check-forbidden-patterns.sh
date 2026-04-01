#!/usr/bin/env bash
# check-forbidden-patterns.sh — PostToolUse hook
# Checks a single written file for forbidden patterns.
# Usage: Receives JSON on stdin with .tool_input.file_path

set -euo pipefail

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty' 2>/dev/null || true)

[ -z "$FILE_PATH" ] && exit 0

# Only check if file exists
[ -f "$FILE_PATH" ] || exit 0

# Only check code files
case "$FILE_PATH" in
  *.py|*.ts|*.tsx|*.js|*.jsx|*.go)
    ;;
  *)
    exit 0
    ;;
esac

PATTERNS='\bTODO\b|\bFIXME\b|\bHACK\b|\bXXX\b|\bplaceholder\b|\bstub\b|NotImplementedError|raise NotImplemented\b'

MATCHES=$(grep -nE "$PATTERNS" "$FILE_PATH" 2>/dev/null || true)

if [ -n "$MATCHES" ]; then
  echo "⚠️  Forbidden patterns found in $FILE_PATH:" >&2
  echo "$MATCHES" >&2
  exit 2
fi

exit 0
