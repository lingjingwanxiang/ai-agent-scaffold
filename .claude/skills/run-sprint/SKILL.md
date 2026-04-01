---
name: run-sprint
description: 链式执行 Sprint 中的所有待办 task
disable-model-invocation: true
---

# Run Sprint

链式执行当前 Sprint 的所有待办任务。

## 步骤

### 1. 读取进度
- 读取 `progress.md` 找到所有未完成的 task（`- [ ]`）
- 按 TASK ID 排序

### 2. 逐个执行
对每个未完成 task：
1. 确认 contract `approval_status: approved`
2. 委托 `@task-executor` 执行
3. 更新 `progress.md`

### 3. 失败处理
- 单个 task 失败两次 → 标记 ❌ → 跳过，继续下一个
- 更新 state 为 `blocked`

### 4. 完成
- 全部 task 处理完毕后 `git push`
- 调用 `/sync-github` 同步状态

## 约束
- 不跳过 approved 的 task（除非 blocked）
- 每个 task 最多重试 2 次
