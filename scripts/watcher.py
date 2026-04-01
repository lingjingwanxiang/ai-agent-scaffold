#!/usr/bin/env python3
"""Watcher — monitors GitHub Workflow status, auto-fixes failures, chains tasks.

Usage:
    python scripts/watcher.py \\
        --repo owner/repo \\
        --branch feature/TASK-001-xxx \\
        --claude-pane session:window.pane \\
        --max-retries 3 \\
        --interval 30 \\
        [--chain-mode] \\
        [--once]

State machine:
    WATCHING → (workflow running) → WATCHING
    WATCHING → (workflow passed + chain-mode) → CHAINING → WATCHING
    WATCHING → (workflow failed) → FIXING → WATCHING
    WATCHING → (claude exited + no workflow) → RECOVERING → WATCHING
    FIXING → (3 retries failed) → NEEDS_HUMAN → exit
    CHAINING → (no next task) → SPRINT_DONE → exit
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from enum import Enum

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML required. pip install pyyaml", file=sys.stderr)
    sys.exit(1)


class State(Enum):
    WATCHING = "watching"
    FIXING = "fixing"
    CHAINING = "chaining"
    RECOVERING = "recovering"
    NEEDS_HUMAN = "needs_human"
    SPRINT_DONE = "sprint_done"


def log(msg: str):
    ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
    print(f"[watcher {ts}] {msg}", flush=True)


# ---- Pane interaction ----

def check_pane_status(pane: str) -> str:
    """Check if Claude Code is running or shell is idle."""
    try:
        output = subprocess.check_output(
            ["tmux", "capture-pane", "-t", pane, "-p", "-l", "5"],
            text=True, stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        return "unknown"

    lines = [l.strip() for l in output.strip().splitlines() if l.strip()]
    if not lines:
        return "unknown"

    for line in reversed(lines):
        if line.startswith("❯") or line.startswith(">"):
            return "claude_running"
        if line.endswith("$") or line.endswith("%") or line.endswith("#"):
            return "shell_idle"

    return "unknown"


def send_to_claude(pane: str, prompt: str, task_id: str = "", retry: int = 0):
    """Send a prompt to Claude Code via tmux."""
    # Write prompt to temp file
    fname = f"/tmp/fix-{task_id}-r{retry}.md" if task_id else "/tmp/watcher-prompt.md"
    with open(fname, "w") as f:
        f.write(prompt)

    # Start claude if shell is idle
    status = check_pane_status(pane)
    if status == "shell_idle":
        subprocess.run(["tmux", "send-keys", "-t", pane, "claude", "Enter"], check=False)
        # Wait for Claude prompt
        for _ in range(30):
            time.sleep(1)
            if check_pane_status(pane) == "claude_running":
                break

    # Load and paste
    subprocess.run(["tmux", "load-buffer", fname], check=False)
    subprocess.run(["tmux", "paste-buffer", "-t", pane], check=False)
    subprocess.run(["tmux", "send-keys", "-t", pane, "", "Enter"], check=False)


# ---- GitHub API ----

def get_latest_workflow_run(repo: str, branch: str) -> dict | None:
    """Get the latest workflow run for a branch."""
    try:
        output = subprocess.check_output(
            ["gh", "api", f"repos/{repo}/actions/runs?branch={branch}&per_page=1"],
            text=True, stderr=subprocess.DEVNULL,
        )
        data = json.loads(output)
        runs = data.get("workflow_runs", [])
        if runs:
            run = runs[0]
            return {
                "id": run["id"],
                "status": run["status"],
                "conclusion": run.get("conclusion"),
                "name": run.get("name", ""),
                "url": run.get("html_url", ""),
            }
    except (subprocess.CalledProcessError, json.JSONDecodeError):
        pass
    return None


def get_failed_steps_log(repo: str, run_id: int) -> str:
    """Get failed step logs from a workflow run."""
    try:
        output = subprocess.check_output(
            ["gh", "run", "view", str(run_id), "--repo", repo, "--log-failed"],
            text=True, stderr=subprocess.DEVNULL,
        )
        return output[:5000]  # Truncate to avoid huge prompts
    except subprocess.CalledProcessError:
        return ""


# ---- Fix prompt builder ----

def build_fix_prompt(task_id: str, failed_log: str, retry_count: int, max_retries: int) -> str:
    """Build a fix prompt for Claude Code."""
    lines = [
        f"使用 task-executor 修复 {task_id} 的质量检查失败。第 {retry_count}/{max_retries} 轮。",
        "",
        "## 失败日志",
        "```",
        failed_log[:3000],
        "```",
        "",
        "## 要求",
        "1. 分析上面的失败日志，定位根本原因",
        "2. 修复代码，确保所有 quality gates 通过",
        "3. git commit && git push",
        "4. 如果是 scope 违规，revert 超出 scope 的文件",
        "5. 如果是 forbidden pattern，删除 TODO/FIXME/HACK 等标记",
    ]
    return "\n".join(lines)


# ---- Task chaining ----

def find_next_task(project_dir: str) -> tuple[str, str] | None:
    """Find next todo+approved task. Returns (task_id, contract_path) or None."""
    state_dir = os.path.join(project_dir, "tasks", "state")
    if not os.path.isdir(state_dir):
        return None

    for state_file in sorted(os.listdir(state_dir)):
        if not state_file.endswith(".state.yaml"):
            continue
        state_path = os.path.join(state_dir, state_file)
        with open(state_path) as f:
            state = yaml.safe_load(f)
        if state.get("status") != "todo":
            continue

        task_id = state.get("task_id", "")
        # Find contract and check approved
        import glob
        for contract_path in glob.glob(os.path.join(project_dir, "tasks", f"{task_id}*.yaml")):
            with open(contract_path) as f:
                contract = yaml.safe_load(f)
            if contract.get("approval_status") == "approved":
                return (task_id, contract_path)

    return None


def handle_chain_next(pane: str, project_dir: str, repo: str, quality_warning: str = "") -> State:
    """Chain to next task. Returns new state."""
    result = find_next_task(project_dir)
    if result is None:
        log("No more tasks to chain. Sprint done!")
        return State.SPRINT_DONE

    task_id, contract_path = result
    log(f"Chaining to {task_id}")

    # Create branch
    slug = os.path.basename(contract_path).replace(".yaml", "").replace(".yml", "")
    branch = f"feature/{slug}"

    subprocess.run(
        ["git", "-C", project_dir, "checkout", "main"],
        check=False, capture_output=True,
    )
    subprocess.run(
        ["git", "-C", project_dir, "pull"],
        check=False, capture_output=True,
    )
    subprocess.run(
        ["git", "-C", project_dir, "checkout", "-b", branch],
        check=False, capture_output=True,
    )

    # Update environment
    session = pane.split(":")[0] if ":" in pane else pane
    subprocess.run(
        ["tmux", "set-environment", "-t", session, "CURRENT_TASK_ID", task_id],
        check=False,
    )

    # Send execution instruction (with quality warning if any)
    prompt = ""
    if quality_warning:
        prompt += quality_warning + "\n\n---\n\n"
    prompt += f"使用 /implement-task 执行 {task_id}。读取 task contract，严格按照 scope 和 AC 实现。"
    send_to_claude(pane, prompt, task_id)

    # Webhook
    notify_webhook("chain", f"Chaining to {task_id}")

    return State.WATCHING


# ---- Rate limit handling ----

def handle_rate_limit(pane: str, max_attempts: int = 6) -> bool:
    """Handle rate limiting with exponential backoff. Returns True if recovered."""
    backoff_minutes = [5, 10, 20, 30, 30, 30]

    for attempt in range(max_attempts):
        wait = backoff_minutes[min(attempt, len(backoff_minutes) - 1)]
        log(f"Rate limited. Waiting {wait} minutes (attempt {attempt + 1}/{max_attempts})...")
        time.sleep(wait * 60)

        # Try to restart Claude
        status = check_pane_status(pane)
        if status == "shell_idle":
            subprocess.run(["tmux", "send-keys", "-t", pane, "claude", "Enter"], check=False)
            time.sleep(5)
            if check_pane_status(pane) == "claude_running":
                log("Recovered from rate limit")
                return True

    return False


# ---- Webhook ----

def notify_webhook(event: str, message: str):
    """Send webhook notification if configured."""
    url = os.environ.get("NOTIFY_WEBHOOK_URL", "")
    if not url:
        return
    payload = json.dumps({
        "event": event,
        "message": message,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })
    try:
        subprocess.run(
            ["curl", "-s", "-X", "POST", url,
             "-H", "Content-Type: application/json",
             "-d", payload],
            check=False, capture_output=True, timeout=10,
        )
    except Exception:
        pass


def check_quality_trend(project_dir: str) -> str | None:
    """检查质量趋势，返回预警信息或 None"""
    trend_file = os.path.join(project_dir, "metrics", "quality-trend.yaml")
    if not os.path.exists(trend_file):
        return None

    with open(trend_file) as f:
        trend = yaml.safe_load(f) or {}
    snapshots = trend.get("snapshots", [])

    if len(snapshots) < 3:
        return None

    recent = snapshots[-3:]
    warnings = []

    # 覆盖率连续下降
    covs = [s.get("test_coverage_pct", -1) for s in recent]
    covs = [c for c in covs if c >= 0]
    if len(covs) >= 3 and covs[0] > covs[1] > covs[2]:
        warnings.append(f"测试覆盖率连续下降: {covs[0]}% → {covs[2]}%")

    # Lint 警告连续增加
    lints = [s.get("lint_warnings", -1) for s in recent]
    lints = [l_val for l_val in lints if l_val >= 0]
    if len(lints) >= 3 and lints[0] < lints[1] < lints[2]:
        warnings.append(f"Lint 警告连续增加: {lints[0]} → {lints[2]}")

    # 代码增长但测试没跟上
    if len(recent) >= 2:
        loc_r = recent[-1].get("lines_of_code", 1) / max(recent[0].get("lines_of_code", 1), 1)
        test_r = recent[-1].get("test_count", 1) / max(recent[0].get("test_count", 1), 1)
        if loc_r > 1.3 and test_r < 1.1:
            warnings.append(f"代码增长 {loc_r:.1f}x 但测试只增长 {test_r:.1f}x")

    if warnings:
        prompt = "质量预警，请在继续新 task 前先修复：\n\n"
        prompt += "\n".join(f"- {w}" for w in warnings)
        prompt += "\n\n建议：补充测试用例、修复 lint 警告，然后运行 make test && make lint 确认。"
        return prompt

    return None


def mark_needs_human(repo: str, task_id: str, reason: str, project_dir: str):
    """Mark task as needing human intervention."""
    log(f"NEEDS HUMAN: {task_id} — {reason}")

    # Update state to blocked
    state_path = os.path.join(project_dir, "tasks", "state", f"{task_id}.state.yaml")
    if os.path.exists(state_path):
        with open(state_path) as f:
            state = yaml.safe_load(f)
        state["status"] = "blocked"
        state["notes"] = state.get("notes", []) or []
        state["notes"].append(f"Blocked by watcher: {reason}")
        with open(state_path, "w") as f:
            yaml.dump(state, f, default_flow_style=False, allow_unicode=True)

    # Try to add label to PR
    try:
        subprocess.run(
            ["gh", "pr", "edit", "--repo", repo, "--add-label", "needs-human"],
            check=False, capture_output=True,
        )
    except Exception:
        pass

    notify_webhook("needs_human", f"{task_id}: {reason}")


# ---- Main loop ----

def main():
    parser = argparse.ArgumentParser(description="Claude Agent Watcher")
    parser.add_argument("--repo", required=True, help="GitHub repo (owner/repo)")
    parser.add_argument("--branch", required=True, help="Git branch to watch")
    parser.add_argument("--claude-pane", required=True, help="tmux pane (session:window.pane)")
    parser.add_argument("--max-retries", type=int, default=3, help="Max fix retries before needs-human")
    parser.add_argument("--interval", type=int, default=30, help="Poll interval in seconds")
    parser.add_argument("--chain-mode", action="store_true", help="Chain to next task on success")
    parser.add_argument("--once", action="store_true", help="Check once and exit (debug)")
    args = parser.parse_args()

    state = State.WATCHING
    retry_count = 0
    task_id = re.search(r"(TASK-\d+)", args.branch)
    task_id = task_id.group(1) if task_id else ""
    project_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    log(f"Watching repo={args.repo} branch={args.branch} task={task_id} chain={args.chain_mode}")

    while True:
        try:
            if state == State.WATCHING:
                run = get_latest_workflow_run(args.repo, args.branch)
                pane_status = check_pane_status(args.claude_pane)

                if run and run["status"] == "completed":
                    if run["conclusion"] == "success":
                        log(f"✅ Workflow passed: {run['name']}")
                        retry_count = 0
                        # 质量趋势预警（合并到 chain prompt 中，避免时序问题）
                        quality_warning = check_quality_trend(project_dir) or ""
                        if quality_warning:
                            log("Quality trend warning detected, will inject into chain prompt")
                        if args.chain_mode:
                            state = handle_chain_next(args.claude_pane, project_dir, args.repo, quality_warning)
                        elif args.once:
                            break
                    elif run["conclusion"] == "failure":
                        log(f"❌ Workflow failed: {run['name']}")
                        state = State.FIXING
                        continue
                elif run and run["status"] in ("queued", "in_progress"):
                    log(f"⏳ Workflow {run['status']}: {run['name']}")
                elif pane_status == "shell_idle" and not run:
                    log("Claude exited, no workflow running")
                    state = State.RECOVERING

            elif state == State.FIXING:
                retry_count += 1
                if retry_count > args.max_retries:
                    mark_needs_human(args.repo, task_id, f"Failed after {args.max_retries} retries", project_dir)
                    state = State.NEEDS_HUMAN
                    continue

                run = get_latest_workflow_run(args.repo, args.branch)
                failed_log = ""
                if run:
                    failed_log = get_failed_steps_log(args.repo, run["id"])

                prompt = build_fix_prompt(task_id, failed_log, retry_count, args.max_retries)
                send_to_claude(args.claude_pane, prompt, task_id, retry_count)
                log(f"Sent fix prompt (retry {retry_count}/{args.max_retries})")
                state = State.WATCHING

            elif state == State.RECOVERING:
                log("Attempting recovery...")
                pane_status = check_pane_status(args.claude_pane)
                if pane_status == "shell_idle":
                    # Restart Claude
                    subprocess.run(
                        ["tmux", "send-keys", "-t", args.claude_pane, "claude", "Enter"],
                        check=False,
                    )
                    time.sleep(5)
                    if check_pane_status(args.claude_pane) == "claude_running":
                        log("Claude restarted")
                        state = State.WATCHING
                    else:
                        if not handle_rate_limit(args.claude_pane):
                            mark_needs_human(args.repo, task_id, "Cannot restart Claude", project_dir)
                            state = State.NEEDS_HUMAN
                        else:
                            state = State.WATCHING
                else:
                    state = State.WATCHING

            elif state == State.NEEDS_HUMAN:
                log("Exiting: needs human intervention")
                sys.exit(1)

            elif state == State.SPRINT_DONE:
                log("Sprint complete! All tasks done.")
                notify_webhook("sprint_done", "All tasks completed")
                sys.exit(0)

        except KeyboardInterrupt:
            log("Interrupted by user")
            sys.exit(0)
        except Exception as e:
            log(f"Error: {e}")

        if args.once:
            break

        time.sleep(args.interval)


if __name__ == "__main__":
    main()
