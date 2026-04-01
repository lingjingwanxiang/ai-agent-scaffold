# Project Constitution

> **这是项目规范的唯一信息源。** 修改此文件后运行 `make gen-agent-configs` 重新生成 CLAUDE.md / AGENTS.md。

## 项目概述

<!-- TODO: 替换为你的项目描述 -->
**项目名称**: My Project
**目标**: 描述你的项目目标。
**核心价值**: 描述项目的核心价值主张。

## 技术栈

<!-- TODO: 替换为你的实际技术栈 -->
- **语言**: Python 3.11+ / TypeScript 5.x
- **框架**: FastAPI / Next.js
- **数据库**: PostgreSQL
- **部署**: Docker + Kubernetes

## 编码规范

### 通用规则
- 所有代码必须有类型注解（Python: type hints, TS: strict mode）
- 函数不超过 50 行，文件不超过 300 行
- 禁止 TODO / FIXME / HACK / XXX / placeholder / stub 提交到主分支
- 错误处理: 不吞异常，不用空 catch
- 日志: 使用结构化日志，包含 trace_id

### 命名规范
- Python: snake_case（变量/函数），PascalCase（类）
- TypeScript: camelCase（变量/函数），PascalCase（类/接口/类型）
- 文件名: kebab-case
- 数据库: snake_case

### 测试约定
- 单元测试与源码同目录或 tests/ 目录
- 测试文件命名: `test_*.py` 或 `*.test.ts`
- 每个 AC 在测试描述中标注 AC 编号，如 `# AC-001: ...`
- 覆盖率目标: 80%+

## 命令列表

| 命令 | 说明 |
|------|------|
| `make gen-agent-configs` | 从 constitution 生成 CLAUDE.md / AGENTS.md |
| `make validate-tasks` | 校验所有 task contract |
| `make check-task-scope TASK=xxx BASE_REF=origin/main` | 检查修改是否在 task scope 内 |
| `make check-ac-coverage TASK=xxx` | 检查 AC 测试覆盖 |
| `make check-patterns` | 检查禁止 pattern |
| `make lint` | 运行 linter |
| `make test` | 运行测试 |
| `make validate` | 完整验证（gen-agent-configs + validate-tasks） |
| `make plan` | 从系统规格自动生成开发计划 |
| `make approve-plan` | 批准所有生成的 task contracts |
| `make approve TASK=xxx` | 批准单个 task |
| `make plan-status` | 查看规划状态 |
| `make start` | 启动 tmux 工作环境 |
| `make start-daemon` | 后台启动 agent |

## Agent 执行规则

### 交付标准
- **零 TODO**: 提交的代码不包含任何 TODO、FIXME、HACK、placeholder、stub
- **完整实现**: 所有 AC 必须有对应的测试和实现
- **类型安全**: 无 `any` 类型（TS），完整 type hints（Python）
- **错误路径**: 每个可能失败的操作都有错误处理

### Scope 约束
- 只修改 task contract 中 `scope.allowed_paths` 指定的文件
- 不修改 `scope.forbidden_paths` 中的文件
- 不修改 task contract 本身（只读）
- 执行状态写入 `tasks/state/TASK-xxx.state.yaml`

### 信息不足处理
- 如果缺少接口定义 → 在 state 中标注 `blocked`，说明缺少什么
- 如果依赖模块未实现 → 标注 blocked，不用 mock/placeholder 替代
- 绝不猜测未定义的行为

## 质量 Gates

### P0（阻塞合并）
- 禁止 pattern 检查通过
- Lint 通过
- 测试通过

### P1（阻塞 approved 但可 override）
- Task contract 校验通过
- Scope 边界检查通过
- AC 覆盖率检查通过
- 生成文件无 drift

### P2（建议修复）
- 代码复杂度
- 文档覆盖率

## Branch / PR Policy

### Branch 命名
- 功能: `feature/TASK-xxx-short-description`
- 修复: `fix/TASK-xxx-short-description`
- 杂项: `chore/description`

### PR 要求
- 标题包含 TASK ID
- 描述使用 PR template
- 所有 P0 gates 通过
- 至少一个 reviewer approve
