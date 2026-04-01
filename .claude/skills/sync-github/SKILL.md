---
name: sync-github
description: 同步任务状态到 GitHub (PR, Projects, Issues)
disable-model-invocation: true
allowed-tools: Bash(gh *), Read
---

# Sync GitHub

将本地任务状态同步到 GitHub。

## 步骤

### 1. PR 管理
- 检查当前 branch 是否有 PR
  - 没有 → `gh pr create --title "feat(TASK-xxx): <title>" --body "..." --base main`
  - 已有 → `gh pr edit` 更新状态

### 2. GitHub Projects 同步
- 如果配置了 `GITHUB_PROJECT_ID` 环境变量：
  - 读取 task state
  - 更新 Projects 看板列：
    - `todo` → To Do
    - `in-progress` → In Progress
    - `blocked` → Blocked
    - `done` → Done
  - 使用 `gh project item-edit`

### 3. Issue Label 同步
- 如果 task 有关联的 issue：
  - `done` → 添加 `completed` label
  - `blocked` → 添加 `needs-human` label
  - `in-progress` → 添加 `in-progress` label

## 约束
- 不创建重复 PR
- PR body 使用 `.github/pull_request_template.md`
