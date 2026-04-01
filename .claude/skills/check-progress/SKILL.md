---
name: check-progress
description: 生成项目进度和质量报告
tools: Read, Write, Bash, Glob, Grep
---

# Check Progress

生成当前项目的进度和质量报告。

## 步骤

### 1. 收集数据
- 读取 `progress.md` 获取 Sprint 进度，统计完成/总数
- 读取所有 `tasks/state/*.state.yaml` 获取任务状态统计
- 读取 `metrics/quality-trend.yaml`，提取最近 5 个快照
- 读取 `metrics/estimation-history.yaml`，计算平均偏差
- 读取 `context/memory/` 最近 3 条，提取风险信号

### 2. 生成报告

```
## Sprint 进度报告

### 进度
- 完成: N/M tasks (X%)
- 当前: TASK-xxx (in-progress)
- 阻塞: TASK-yyy (原因)

### 速度
- 本周完成: N tasks
- 按当前速度预计剩余: X 天

### 质量趋势
- 测试数量: A → B → C
- 覆盖率: A% → B% → C%
- Lint 警告: A → B → C

### 估算校准
- 平均偏差: X.Xx（实际/预估）
- 建议:（如果偏差 > 1.3x，建议后续上调）

### 风险
-（从 memory pitfalls 和 blocked tasks 中提取）
```

### 3. 输出
- 输出到 `metrics/latest-report.md`
- 同时更新 `progress.md` 末尾的时间戳

## 约束
- 只读操作（除了写 metrics/latest-report.md 和更新 progress.md 时间戳）
