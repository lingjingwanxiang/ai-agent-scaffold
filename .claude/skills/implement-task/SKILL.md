---
name: implement-task
description: 按照 task contract 实现一个开发任务
---

# Implement Task

按照 task contract 严格实现一个任务。

## 步骤

### 1. 读取 Contract
- 读取 `tasks/TASK-xxx.yaml`
- 确认 `approval_status: approved`
- 读取所有 `context_files`

### 2. 读取依赖
- 检查 `interfaces.depends_on` 中的文件/接口是否存在
- 如果依赖缺失 → 标记 blocked，停止执行

### 3. 逐条实现 AC
对每条 acceptance criteria：
1. **先写测试**：在测试描述中标注 AC 编号（如 `# AC-001: ...`）
2. **运行测试**：确认测试失败（红灯）
3. **实现代码**：最小实现使测试通过
4. **运行测试**：确认测试通过（绿灯）
5. 更新 state 的 `completed_criteria`
6. **增量记录记忆草稿**：如果本 AC 过程中做了关键技术决策或踩了坑，立即追加到 state 的 `memory_draft` 对应字段（decisions / pitfalls / new_patterns / dependencies_discovered）。这样即使后续中断，信息也不丢失。

### 4. 运行验收
- 执行 `acceptance.command_ids` 对应的命令（如 `make test`）
- 记录结果到 state 的 `last_acceptance_run`

### 5. 收尾
- 更新 state：`status: done`，`finished_at`
- 更新 `progress.md`：标记 ✅
- `git add . && git commit -m "feat(TASK-xxx): <title>" && git push origin HEAD`

## 完成后：生成项目记忆

所有 AC 通过且 acceptance command 成功后：

1. 从 state 文件读取 `memory_draft`（已在实现过程中增量填充）
2. 创建 `context/memory/TASK-{id}.memory.yaml`，包含：
   - version: 1
   - task_id, finished_at
   - summary: 一句话概括做了什么（不超过 30 字）
   - decisions: 从 memory_draft.decisions 提取（补充遗漏的）
   - pitfalls: 从 memory_draft.pitfalls 提取
   - new_patterns: 从 memory_draft.new_patterns 提取
   - dependencies_discovered: 从 memory_draft.dependencies_discovered 提取
   - key_files: created 和 modified 的关键文件列表
3. 如果某字段无内容，写空列表 []
4. git add context/memory/ && git commit

## 约束
- 只修改 `scope.allowed_paths` 内的文件
- 不修改 task contract
- 不使用 TODO/FIXME/HACK/placeholder/stub
- 信息不足时标 blocked，不猜测
