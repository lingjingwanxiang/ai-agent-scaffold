---
name: check-progress
description: 生成项目进度报告
---

# Check Progress

生成当前项目的进度报告。

## 步骤

### 1. 收集数据
- 读取 `progress.md` 获取 Sprint 进度
- 读取所有 `tasks/state/*.state.yaml` 获取任务状态统计
- 运行 `git log --oneline -20` 获取最近活动
- 统计测试文件数量

### 2. 生成报告

```
## 进度报告 — <日期>

### Sprint 状态
- ✅ 完成: N 个
- 🔄 进行中: N 个
- ⏸️ 阻塞: N 个
- ⬜ 待办: N 个

### 最近活动
- <最近 5 条 commit>

### 测试覆盖
- 测试文件: N 个
- 最近测试运行: pass/fail

### 风险项
- <列出 blocked 的 task 和原因>
```

## 约束
- 只读操作，不修改任何文件
