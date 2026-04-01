---
name: onboard-task
description: 从 spec 文档生成 task contracts
---

# Onboard Task

从 spec 文档拆分并生成 task contracts。

## 步骤

### 1. 读取输入
- 读取指定的 spec 文档
- 读取 `context/architecture.md` 了解系统架构
- 读取 `context/modules/index.yaml` 了解模块划分

### 2. 拆分功能点
- 将 spec 拆分为独立的、可单独实现的功能点
- 每个功能点对应一个 task
- 确保每个 task 可在 1-2 小时内完成

### 3. 生成 Contract
对每个功能点：
1. 从 `templates/task-contract.yaml` 复制模板
2. 填写所有字段，`approval_status: draft`
3. 生成对应的 state 文件（`status: todo`）

### 4. 审查
- 对每个生成的 contract 调用 `@contract-reviewer`
- 通过审查的 → `approval_status: approved`
- 未通过的 → 保留 `draft`，记录 issues

### 5. 收尾
- 更新 `progress.md`：添加所有新 task
- 如果配置了 webhook → 发送通知
- 同步 GitHub Projects（如果配置了）
- 如果当前空闲且有 approved task → 启动执行

## 约束
- 每个 task 的 scope 必须不重叠
- AC 必须可验证
- 依赖关系必须明确
