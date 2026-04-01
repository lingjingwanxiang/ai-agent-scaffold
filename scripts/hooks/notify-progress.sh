#!/usr/bin/env bash
# notify-progress.sh — Stop hook (async)
# Updates progress.md with timestamp and pushes. Sends webhook if configured.

cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0

if [ -f progress.md ]; then
  DONE_COUNT=$(grep -cE '^\s*-\s*\[x\]|✅' progress.md 2>/dev/null || echo 0)
  TOTAL_COUNT=$(grep -cE '^\s*-\s*\[[ x]\]|[✅⬜❌]' progress.md 2>/dev/null || echo 0)

  # Update timestamp
  if grep -q '^Last updated:' progress.md; then
    sed -i "s/^Last updated:.*/Last updated: $(date -u +%Y-%m-%dT%H:%M:%SZ) | Completed: ${DONE_COUNT}\/${TOTAL_COUNT}/" progress.md
  else
    echo -e "\n---\nLast updated: $(date -u +%Y-%m-%dT%H:%M:%SZ) | Completed: ${DONE_COUNT}/${TOTAL_COUNT}" >> progress.md
  fi

  # 采集质量度量
  python3 scripts/collect_metrics.py 2>/dev/null || true
  git add metrics/ 2>/dev/null || true

  # Commit and push
  git add progress.md && \
    git commit -m "chore: update progress" --no-verify && \
    git push origin HEAD || true
fi

# Webhook notification
if [ -n "${NOTIFY_WEBHOOK_URL:-}" ]; then
  curl -s -X POST "$NOTIFY_WEBHOOK_URL" \
    -H "Content-Type: application/json" \
    -d "{\"event\":\"progress\",\"completed\":${DONE_COUNT:-0},\"total\":${TOTAL_COUNT:-0},\"timestamp\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\"}" || true
fi

exit 0
