#!/bin/bash
# scripts/hooks/guard-decisions.sh
# PreToolUse hook: 阻止 Agent 直接修改经验内核和 Pack 核心配置

INPUT=$(cat)
FILE_PATH=$(echo "$INPUT" | jq -r '.tool_input.file_path // empty')

if [ -z "$FILE_PATH" ]; then
  exit 0
fi

# Normalize: strip leading ./ and absolute project dir prefix
FILE_PATH="${FILE_PATH#./}"
if [ -n "$CLAUDE_PROJECT_DIR" ]; then
  FILE_PATH="${FILE_PATH#$CLAUDE_PROJECT_DIR/}"
fi

# .decisions/ 下的 principles, constraints, guardrails 受保护
if echo "$FILE_PATH" | grep -qE '^\.decisions/(principles|constraints|guardrails)/'; then
  echo '{
    "hookSpecificOutput": {
      "hookEventName": "PreToolUse",
      "permissionDecision": "deny",
      "permissionDecisionReason": "经验内核文件受保护。修改需通过人工 PR 流程。"
    }
  }'
  exit 0
fi

# Pack 的 pack.yaml 和 constraints/ 受保护
if echo "$FILE_PATH" | grep -qE '^packs/[^/]+/(pack\.yaml|constraints/)'; then
  echo '{
    "hookSpecificOutput": {
      "hookEventName": "PreToolUse",
      "permissionDecision": "deny",
      "permissionDecisionReason": "Pack 核心配置受保护。修改需联系 Pack owner。"
    }
  }'
  exit 0
fi

exit 0
