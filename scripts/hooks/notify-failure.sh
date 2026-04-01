#!/usr/bin/env bash
# notify-failure.sh — StopFailure hook (async)
# Notifies when Claude exits abnormally. Records in progress.md and sends webhook.

cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0

INPUT=$(cat 2>/dev/null || true)
ERROR_TYPE=$(echo "$INPUT" | jq -r '.error_type // "unknown"' 2>/dev/null || echo "unknown")
ERROR_MSG=$(echo "$INPUT" | jq -r '.error_message // "No details"' 2>/dev/null || echo "No details")

# Record in progress.md
if [ -f progress.md ]; then
  echo -e "\n---\n⚠️ Agent interrupted at $(date -u +%Y-%m-%dT%H:%M:%SZ)\nError: ${ERROR_TYPE} — ${ERROR_MSG}" >> progress.md
  git add progress.md && \
    git commit -m "chore: record agent interruption" --no-verify && \
    git push origin HEAD || true
fi

# Webhook notification
if [ -n "${NOTIFY_WEBHOOK_URL:-}" ]; then
  curl -s -X POST "$NOTIFY_WEBHOOK_URL" \
    -H "Content-Type: application/json" \
    -d "{\"event\":\"failure\",\"error_type\":\"${ERROR_TYPE}\",\"error_message\":\"$(echo "$ERROR_MSG" | sed 's/"/\\"/g')\",\"timestamp\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\"}" || true
fi

exit 0
