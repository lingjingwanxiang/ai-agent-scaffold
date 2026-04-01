#!/usr/bin/env bash
# start.sh — Universal tmux launch script for Claude Agent
#
# Usage:
#   ./scripts/start.sh <project-name> [--daemon]
#
# Interactive mode (default): Creates/attaches a tmux session with:
#   - Window 0 "main": Claude Code pane + watcher pane
#   - Window 1 "progress": watch progress.md
#   - Window 2 "git": watch git log
#
# Daemon mode (--daemon): Starts everything in background with --chain-mode.

set -euo pipefail

PROJECT="${1:?Usage: $0 <project-name> [--daemon]}"
DAEMON=false
[ "${2:-}" = "--daemon" ] && DAEMON=true

SESSION="$PROJECT"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

# --- Resolve TASK ID ---
resolve_task_id() {
    local task_id=""

    # 1. From current branch name
    local branch
    branch=$(git -C "$PROJECT_DIR" rev-parse --abbrev-ref HEAD 2>/dev/null || true)
    if [ -n "$branch" ]; then
        task_id=$(echo "$branch" | grep -oP 'TASK-\d+' || true)
    fi

    # 2. From state files: in-progress first
    if [ -z "$task_id" ] && [ -d "$PROJECT_DIR/tasks/state" ]; then
        for state_file in "$PROJECT_DIR"/tasks/state/*.state.yaml; do
            [ -f "$state_file" ] || continue
            if grep -q 'status: in-progress' "$state_file" 2>/dev/null; then
                task_id=$(grep 'task_id:' "$state_file" | head -1 | awk '{print $2}')
                break
            fi
        done
    fi

    # 3. First todo + approved task
    if [ -z "$task_id" ] && [ -d "$PROJECT_DIR/tasks/state" ]; then
        for state_file in "$PROJECT_DIR"/tasks/state/*.state.yaml; do
            [ -f "$state_file" ] || continue
            if grep -q 'status: todo' "$state_file" 2>/dev/null; then
                local sid
                sid=$(grep 'task_id:' "$state_file" | head -1 | awk '{print $2}')
                # Check if contract is approved
                for contract in "$PROJECT_DIR"/tasks/${sid}*.yaml; do
                    [ -f "$contract" ] || continue
                    if grep -q 'approval_status: approved' "$contract" 2>/dev/null; then
                        task_id="$sid"
                        break 2
                    fi
                done
            fi
        done
    fi

    echo "$task_id"
}

TASK_ID=$(resolve_task_id)

# --- Check existing session ---
if tmux has-session -t "$SESSION" 2>/dev/null; then
    if [ "$DAEMON" = false ]; then
        echo "Session '$SESSION' already exists. Attaching..."
        exec tmux attach-session -t "$SESSION"
    else
        echo "Session '$SESSION' already exists in daemon mode."
        exit 0
    fi
fi

# --- Create session ---
echo "Creating tmux session '$SESSION'..."

# Window 0: main (Claude Code + watcher)
tmux new-session -d -s "$SESSION" -n "main" -c "$PROJECT_DIR"

# Set task ID environment
if [ -n "$TASK_ID" ]; then
    tmux set-environment -t "$SESSION" CURRENT_TASK_ID "$TASK_ID"
    echo "Task: $TASK_ID"
fi

# Split: left=Claude, right=watcher
tmux split-window -h -t "$SESSION:main" -c "$PROJECT_DIR"

# Pane 0: Claude Code placeholder
tmux select-pane -t "$SESSION:main.0"

# Pane 1: watcher command (pre-filled, not executed in interactive mode)
REPO_SLUG=$(git -C "$PROJECT_DIR" remote get-url origin 2>/dev/null | sed 's|.*github.com[:/]||;s|\.git$||' || echo "owner/repo")
BRANCH=$(git -C "$PROJECT_DIR" rev-parse --abbrev-ref HEAD 2>/dev/null || echo "main")
WATCHER_CMD="python3 scripts/watcher.py --repo $REPO_SLUG --branch $BRANCH --claude-pane $SESSION:main.0 --max-retries 3 --interval 30"

if [ "$DAEMON" = false ]; then
    # Pre-fill the watcher command but don't execute
    tmux send-keys -t "$SESSION:main.1" "$WATCHER_CMD" ""
fi

# Window 1: progress
tmux new-window -t "$SESSION" -n "progress" -c "$PROJECT_DIR"
tmux send-keys -t "$SESSION:progress" "watch -n 30 cat progress.md" Enter

# Window 2: git
tmux new-window -t "$SESSION" -n "git" -c "$PROJECT_DIR"
tmux send-keys -t "$SESSION:git" "watch -n 60 git log --oneline -15" Enter

# Back to main window
tmux select-window -t "$SESSION:main"

# --- Daemon mode ---
if [ "$DAEMON" = true ]; then
    echo "Starting daemon mode..."

    # Switch to task branch if needed
    if [ -n "$TASK_ID" ]; then
        TASK_BRANCH=$(git -C "$PROJECT_DIR" branch -a 2>/dev/null | grep -oP "feature/${TASK_ID}[^ ]+" | head -1 || true)
        if [ -n "$TASK_BRANCH" ]; then
            tmux send-keys -t "$SESSION:main.0" "git checkout $TASK_BRANCH" Enter
        fi
    fi

    # Start Claude Code
    tmux send-keys -t "$SESSION:main.0" "claude" Enter

    # Wait a moment for Claude to start
    sleep 3

    # Send execution instruction if we have a task
    if [ -n "$TASK_ID" ]; then
        PROMPT="使用 /implement-task 执行 ${TASK_ID}。读取 task contract，严格按照 scope 和 AC 实现。"
        tmux send-keys -t "$SESSION:main.0" "$PROMPT" Enter
    fi

    # Start watcher with chain mode
    tmux send-keys -t "$SESSION:main.1" "${WATCHER_CMD} --chain-mode" Enter

    echo "Daemon started. Session: $SESSION"
    echo "Attach with: tmux attach -t $SESSION"
else
    # Interactive: attach
    exec tmux attach-session -t "$SESSION"
fi
