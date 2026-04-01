# AI Agent Scaffold

> Clone 后只需修改 `context/constitution.md`，即可使用全套 AI agent 自动化开发体系。

---

## Part 1: 快速开始

### 前置条件

- Python 3.11+
- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) CLI
- [GitHub CLI](https://cli.github.com/) (`gh`)
- `jq`、`tmux`
- PyYAML: `pip install pyyaml`

### Step 1: 设置全局权限

```bash
mkdir -p ~/.claude
cp global/claude-settings.json ~/.claude/settings.json
```

这会授权 Claude Code 执行常用 shell 命令（git, make, pytest 等），同时禁止危险操作（rm -rf, sudo 等）。

### Step 2: Clone 到新项目

```bash
# 方式 A: 用作新项目模板
git clone https://github.com/BrunoGao/ai-agent-scaffold.git my-project
cd my-project
rm -rf .git && git init

# 方式 B: 合并到已有项目
git clone https://github.com/BrunoGao/ai-agent-scaffold.git /tmp/scaffold
cp -r /tmp/scaffold/{context,tasks,templates,scripts,.claude,.github,systemd,global,Makefile,requirements-dev.txt,progress.md,.gitignore} .
```

### Step 3: 修改 constitution.md

```bash
$EDITOR context/constitution.md
```

替换以下内容：
- 项目名称和描述
- 技术栈
- 根据需要调整编码规范

### Step 4: 生成 CLAUDE.md

```bash
make gen-agent-configs
```

这会从 `context/constitution.md` 生成 `CLAUDE.md` 和 `AGENTS.md`。

### Step 5: 创建第一个 Task

复制模板并编辑：

```bash
cp templates/task-contract.yaml tasks/TASK-002-my-feature.yaml
cp templates/task-state.yaml tasks/state/TASK-002.state.yaml
# 编辑 task contract，填写目标、scope、AC 等
$EDITOR tasks/TASK-002-my-feature.yaml
# 编辑 state，修改 task_id
sed -i 's/TASK-XXX/TASK-002/' tasks/state/TASK-002.state.yaml
```

### Step 6: 验证脚手架

```bash
make validate
```

### Step 7: 启动执行

```bash
# 交互模式
make start

# 或后台模式
make start-daemon
```

---

## Part 2: 完整手册

### 目录结构

```
ai-agent-scaffold/
├── README.md                           # 本文件
├── Makefile                            # 构建和验证命令
├── requirements-dev.txt                # Python 依赖（PyYAML）
│
├── context/                            # 项目规范（唯一信息源）
│   ├── constitution.md                 # 项目规范 → 生成 CLAUDE.md / AGENTS.md
│   ├── architecture.md                 # 架构说明
│   └── modules/                        # 模块级规则
│       ├── index.yaml                  # 模块索引
│       └── example.md                  # 模块规则示例
│
├── tasks/                              # Task contracts（只读）
│   ├── TASK-001-example.yaml           # 示例 contract
│   └── state/                          # Task 执行状态（可写）
│       └── TASK-001.state.yaml
│
├── templates/                          # 模板文件
│   ├── task-contract.yaml              # Contract 模板
│   └── task-state.yaml                 # State 模板
│
├── scripts/
│   ├── hooks/                          # Claude Code hooks（Bash）
│   │   ├── guard-contract.sh           # 阻止修改 task contract
│   │   ├── guard-frozen-specs.sh       # 阻止修改 frozen spec
│   │   ├── guard-generated.sh          # 阻止直接编辑生成文件
│   │   ├── check-forbidden-patterns.sh # 检查禁止 pattern（单文件）
│   │   ├── stop-gate.sh               # 停止前全量质量检查
│   │   ├── notify-progress.sh          # 更新进度并推送
│   │   └── notify-failure.sh           # 异常中断通知
│   │
│   ├── gates/                          # Quality gates（Python）
│   │   ├── check_forbidden_patterns.py # 扫描 diff 中的禁止 pattern
│   │   ├── check_task_scope.py         # 验证修改在 task scope 内
│   │   ├── check_ac_coverage.py        # 验证 AC 测试覆盖
│   │   ├── resolve_task.py             # 从 PR/branch 解析 TASK ID
│   │   └── validate_task.py            # 校验 contract 和 state 格式
│   │
│   ├── generate_agent_configs.py       # constitution → CLAUDE.md / AGENTS.md
│   ├── watcher.py                      # 轮询 + 自动修复 + 链式执行
│   └── start.sh                        # tmux 启动脚本
│
├── .claude/
│   ├── settings.json                   # 项目级 hooks 配置
│   ├── agents/                         # Subagent 定义
│   │   ├── task-executor.md            # 任务执行 agent
│   │   ├── code-reviewer.md            # 代码审查 agent
│   │   └── contract-reviewer.md        # Contract 审查 agent
│   └── skills/                         # Skill 定义
│       ├── implement-task/SKILL.md     # 实现 task
│       ├── run-sprint/SKILL.md         # 链式执行 Sprint
│       ├── onboard-task/SKILL.md       # 从 spec 生成 task
│       ├── sync-github/SKILL.md        # 同步 GitHub
│       └── check-progress/SKILL.md     # 进度报告
│
├── .github/
│   ├── pull_request_template.md
│   └── workflows/
│       └── quality-gates.yml           # CI quality gates
│
├── systemd/
│   └── claude-agent@.service           # systemd 服务模板
│
├── global/
│   └── claude-settings.json            # 全局权限模板
│
├── progress.md                         # Sprint 进度追踪
└── .gitignore
```

### Task 生命周期

```
draft → approved → todo → in-progress → done
                            ↓
                          blocked → (人工介入) → in-progress
```

1. **创建 Contract**: 从 `templates/task-contract.yaml` 复制，填写内容
2. **审查**: 使用 `@contract-reviewer` agent 审查，通过后改为 `approved`
3. **执行**: `@task-executor` 读取 contract，按 AC 逐条实现
4. **验证**: Quality gates 自动检查（scope、forbidden patterns、AC coverage）
5. **完成**: State 更新为 `done`，PR 合并

### Task Contract 字段说明

| 字段 | 说明 |
|------|------|
| `task_id` | 格式 `TASK-\d+`，全局唯一 |
| `approval_status` | `draft`（草稿）或 `approved`（已审批） |
| `scope.allowed_paths` | 允许修改的文件路径（glob） |
| `scope.forbidden_paths` | 禁止修改的文件路径（glob） |
| `acceptance.criteria` | 验收条件列表，每条有 `id`、`description`、`verify` |
| `verify` | `test:unit`、`test:e2e`、`screenshot`、`manual` |

### 链式执行

Watcher (`scripts/watcher.py`) 支持 `--chain-mode`：

1. 当前 task 完成 → Workflow 通过
2. 自动从 `tasks/state/` 找下一个 `todo` + `approved` 的 task
3. 切换 branch → 发送执行指令 → 继续监控
4. 连续失败 3 次 → 打 `needs-human` label → 停止

```bash
# 手动启动带链式的 watcher
python scripts/watcher.py \
  --repo owner/repo \
  --branch feature/TASK-001 \
  --claude-pane mysession:main.0 \
  --chain-mode
```

### 崩溃恢复与 systemd

```bash
# 安装 systemd 服务
sudo cp systemd/claude-agent@.service /etc/systemd/system/
sudo systemctl daemon-reload

# 启动
sudo systemctl start claude-agent@my-project

# 开机自启
sudo systemctl enable claude-agent@my-project

# 查看日志
journalctl -u claude-agent@my-project -f
```

服务会在崩溃后 60 秒自动重启。

### 新需求引入

1. 编写 spec 文档（放入 `docs/specs/`）
2. 运行 `/onboard-task`，自动拆分为 task contracts
3. 审查生成的 contracts
4. 更新 `progress.md`
5. 启动执行

### 手机监控

配置 `NOTIFY_WEBHOOK_URL` 环境变量，指向你的通知服务（Slack、飞书、Telegram bot 等）：

```bash
export NOTIFY_WEBHOOK_URL=https://hooks.slack.com/services/xxx
```

Webhook 会在以下事件触发：
- `progress`: 任务完成时
- `failure`: Claude 异常中断时
- `needs_human`: 需要人工介入时
- `chain`: 链式切换到下一个 task 时
- `sprint_done`: Sprint 全部完成时

### 多项目管理

每个项目独立的 tmux session：

```bash
# 项目 A
cd /home/deploy/projects/project-a
./scripts/start.sh project-a --daemon

# 项目 B
cd /home/deploy/projects/project-b
./scripts/start.sh project-b --daemon

# 查看所有 session
tmux list-sessions
```

或使用 systemd：

```bash
sudo systemctl start claude-agent@project-a
sudo systemctl start claude-agent@project-b
```

### Hooks 自定义

Hooks 配置在 `.claude/settings.json` 中。主要 hook 点：

| Hook | 时机 | 用途 |
|------|------|------|
| `PreToolUse` | 工具执行前 | 阻止不当修改（guard-*） |
| `PostToolUse` | 工具执行后 | 质量检查（check-*） |
| `Stop` | Claude 想停止时 | 全量质量检查 + 进度更新 |
| `StopFailure` | Claude 异常退出 | 通知 + 记录 |

添加自定义 hook：

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Write|Edit",
        "hooks": [
          {
            "type": "command",
            "command": "your-custom-check.sh"
          }
        ]
      }
    ]
  }
}
```

### 故障排除

**Q: `make validate` 报错 "constitution.md not found"**
A: 确保在项目根目录运行，且 `context/constitution.md` 存在。

**Q: Hook 脚本报 "jq: command not found"**
A: 安装 jq: `apt install jq` 或 `brew install jq`。

**Q: guard-contract.sh 不生效**
A: 确认 `.claude/settings.json` 中的 hook 配置正确，且脚本有执行权限 (`chmod +x`)。

**Q: Watcher 无法获取 workflow 状态**
A: 确认 `gh auth status` 已登录，且 repo 名称格式正确 (`owner/repo`)。

**Q: Task 一直 blocked**
A: 检查 `tasks/state/TASK-xxx.state.yaml` 中的 `notes` 和 `blocked_criteria`，了解缺失什么。

**Q: 生成的 CLAUDE.md 与 constitution.md 不同步**
A: 运行 `make gen-agent-configs`。CI 中的 "Generated drift" 检查会捕获此问题。

**Q: tmux session 创建失败**
A: 确认 tmux 已安装且没有同名 session: `tmux kill-session -t <name>` 后重试。

---

## 命令速查

```bash
make validate              # 验证脚手架完整性
make gen-agent-configs     # 重新生成 CLAUDE.md / AGENTS.md
make validate-tasks        # 校验所有 task contracts
make check-patterns        # 检查禁止 pattern
make start                 # 启动交互式 tmux
make start-daemon          # 后台启动 agent
```
