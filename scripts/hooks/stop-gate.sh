#!/usr/bin/env bash
# stop-gate.sh — Stop hook
# Full quality check before Claude is allowed to stop.
# Checks: tests, forbidden patterns in diff, task scope.

set -euo pipefail

cd "${CLAUDE_PROJECT_DIR:-.}"

FAILURES=""

# --- Test check ---
if [ -d tests ] && find tests -name '*.py' -o -name '*.test.*' -o -name '*.spec.*' 2>/dev/null | head -1 | grep -q .; then
  if ! make test 2>&1; then
    FAILURES="${FAILURES}\n❌ Tests failed."
  fi
fi

# --- Forbidden patterns in git diff (code files only) ---
BASE_REF="${BASE_REF:-origin/main}"
if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  DIFF_LINES=$(git diff --unified=0 "$BASE_REF" 2>/dev/null | \
    awk '/^diff --git/ { file=$NF; sub(/^b\//, "", file) } /^\+[^+]/ { print file ":" $0 }' | \
    grep -E '\.(py|ts|tsx|js|jsx|go):' || true)

  if [ -n "$DIFF_LINES" ]; then
    PATTERN_HITS=$(echo "$DIFF_LINES" | grep -E '\bTODO\b|\bFIXME\b|\bHACK\b|\bXXX\b|\bplaceholder\b|\bstub\b|NotImplementedError|raise NotImplemented\b' || true)
    if [ -n "$PATTERN_HITS" ]; then
      FAILURES="${FAILURES}\n❌ Forbidden patterns in diff:\n${PATTERN_HITS}"
    fi
  fi
fi

# --- Task scope check ---
if [ -n "${CURRENT_TASK_ID:-}" ]; then
  TASK_FILE=$(find tasks -maxdepth 1 -name "${CURRENT_TASK_ID}*.yaml" -o -name "${CURRENT_TASK_ID}*.yml" 2>/dev/null | head -1)
  if [ -n "$TASK_FILE" ]; then
    SCOPE_RESULT=$(python3 scripts/gates/check_task_scope.py --task-file "$TASK_FILE" --base-ref "$BASE_REF" 2>&1) || true
    SCOPE_STATUS=$(echo "$SCOPE_RESULT" | python3 -c "import sys,json; print(json.load(sys.stdin).get('status',''))" 2>/dev/null || true)
    if [ "$SCOPE_STATUS" = "fail" ]; then
      FAILURES="${FAILURES}\n❌ Scope violation:\n${SCOPE_RESULT}"
    fi
  fi
fi

# --- Phase-aware checks ---
if [ -f ".project.yaml" ]; then
  PHASE=$(python3 -c "
import yaml
p = yaml.safe_load(open('.project.yaml'))
print(p.get('phase', 'development'))
" 2>/dev/null || echo "development")

  case "$PHASE" in
    maintenance)
      # 维护期：跑全量回归
      if [ -f "scripts/generate_regression_index.py" ]; then
        REGR=$(make regression 2>&1) || FAILURES="${FAILURES}\n--- Regression ---\n${REGR}"
      fi
      ;;

    stabilization)
      # 稳定期：禁止新增文件
      NEW_FILES=$(git diff --name-only --diff-filter=A ${BASE_REF:-origin/main} 2>/dev/null | grep -v 'tasks/\|metrics/\|context/memory/' || true)
      if [ -n "$NEW_FILES" ]; then
        FAILURES="${FAILURES}\n--- Stabilization ---\n稳定期禁止新增源码文件:\n${NEW_FILES}"
      fi
      ;;
  esac
fi

# --- Decision ---
if [ -n "$FAILURES" ]; then
  printf '{"decision":"block","reason":"%s"}' "$(echo -e "$FAILURES" | sed 's/"/\\"/g' | tr '\n' ' ')"
  exit 1
fi

exit 0
