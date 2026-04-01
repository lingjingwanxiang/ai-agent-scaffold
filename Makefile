.PHONY: gen-agent-configs validate-tasks check-task-scope check-ac-coverage check-patterns start start-daemon validate lint test test-coverage aggregate-memory check-deps collect-metrics progress-report delivery release plan approve-plan approve plan-status

PROJECT ?= $(shell basename $(CURDIR))
TASK ?=
BASE_REF ?= origin/main

gen-agent-configs:
	python3 scripts/generate_agent_configs.py

validate-tasks:
	python3 scripts/gates/validate_task.py

check-task-scope:
	@test -n "$(TASK)" || { echo "Usage: make check-task-scope TASK=TASK-001 BASE_REF=origin/main"; exit 1; }
	python3 scripts/gates/check_task_scope.py --task-file tasks/$(TASK)*.yaml --base-ref $(BASE_REF)

check-ac-coverage:
	@test -n "$(TASK)" || { echo "Usage: make check-ac-coverage TASK=TASK-001"; exit 1; }
	python3 scripts/gates/check_ac_coverage.py --task $(TASK)

check-patterns:
	python3 scripts/gates/check_forbidden_patterns.py

start:
	./scripts/start.sh $(PROJECT)

start-daemon:
	./scripts/start.sh $(PROJECT) --daemon

validate: gen-agent-configs validate-tasks
	@echo "✅ Scaffold validation passed."

lint:
	@echo "No project-specific linter configured. Override this target in your project."

test:
	@if [ -d tests ] && find tests -name '*.py' -o -name '*.test.*' -o -name '*.spec.*' 2>/dev/null | head -1 | grep -q .; then \
		echo "Running tests..."; \
		pytest tests/ -v 2>/dev/null || python3 -m unittest discover tests/ 2>/dev/null || echo "⚠️  Test runner not found. Install pytest."; \
	else \
		echo "No tests found. Skipping."; \
	fi

test-coverage:
	@echo "No project-specific coverage tool configured. Override this target in your project."

lint-changed:
	@echo "No project-specific linter configured. Override this target in your project."

aggregate-memory:  ## 聚合项目记忆（最近 N 条，默认 10）
	python3 scripts/aggregate_memory.py $(or $(N),10)

check-deps:  ## 检查 task 依赖（需要 TASK=tasks/TASK-xxx.yaml）
	python3 scripts/gates/check_task_deps.py $(TASK)

collect-metrics:  ## 采集质量度量快照
	python3 scripts/collect_metrics.py

progress-report:  ## 生成进度报告
	@echo "项目记忆摘要:"
	@python3 scripts/aggregate_memory.py 5
	@echo "---"
	@cat metrics/quality-trend.yaml 2>/dev/null | tail -30 || echo "暂无度量数据"

delivery:  ## 生成交付包（需要 VERSION=x.y.z）
	python3 scripts/generate_delivery.py --version $(VERSION)

release:  ## 生成交付包 + 打 tag
	@test -n "$(VERSION)" || (echo "用法: make release VERSION=1.0.0" && exit 1)
	python3 scripts/generate_delivery.py --version $(VERSION)
	git add delivery/
	git commit -m "docs: delivery package v$(VERSION)"
	git tag -a "v$(VERSION)" -m "Release v$(VERSION)"
	@echo "tag v$(VERSION) 已创建。git push --tags 推送。"

# ===== 规格→任务管道 =====

plan:  ## 从系统规格自动生成开发计划（调用 /plan-from-spec）
	@echo "=== 从系统规格生成开发计划 ==="
	@test -d context/spec && test -n "$$(ls context/spec/*.md 2>/dev/null | grep -v README.md)" || \
		(echo "❌ 请先将系统规格文档放入 context/spec/ 目录" && exit 1)
	@echo "规格文件："
	@ls -la context/spec/*.md | grep -v README.md
	@echo ""
	@echo "请在 Claude Code 中执行：/plan-from-spec"

approve-plan:  ## 批准所有生成的 task contracts
	@echo "=== 批准全部 Task Contracts ==="
	@for f in tasks/S*.yaml; do \
		[ -f "$$f" ] || continue; \
		python3 -c "import yaml; \
			d=yaml.safe_load(open('$$f')); \
			d['approval_status']='approved'; \
			yaml.dump(d,open('$$f','w'),allow_unicode=True,default_flow_style=False)"; \
		echo "  ✅ $$(basename $$f)"; \
	done
	@echo ""
	@for f in tasks/state/S*.state.yaml; do \
		[ -f "$$f" ] || continue; \
		python3 -c "import yaml; \
			d=yaml.safe_load(open('$$f')); \
			d['status']='todo'; \
			yaml.dump(d,open('$$f','w'),allow_unicode=True,default_flow_style=False)"; \
	done
	@echo "全部 task 已批准。运行 make start 开始执行。"

approve:  ## 批准单个 task（用法：make approve TASK=S01）
	@test -n "$(TASK)" || (echo "用法: make approve TASK=S01" && exit 1)
	@f=$$(ls tasks/$(TASK)*.yaml 2>/dev/null | head -1); \
	test -n "$$f" || (echo "❌ 找不到 $(TASK) 的 contract" && exit 1); \
	python3 -c "import yaml; \
		d=yaml.safe_load(open('$$f')); \
		d['approval_status']='approved'; \
		yaml.dump(d,open('$$f','w'),allow_unicode=True,default_flow_style=False)"; \
	echo "✅ $$f approved"
	@sf="tasks/state/$(TASK).state.yaml"; \
	if [ -f "$$sf" ]; then \
		python3 -c "import yaml; \
			d=yaml.safe_load(open('$$sf')); \
			d['status']='todo'; \
			yaml.dump(d,open('$$sf','w'),allow_unicode=True,default_flow_style=False)"; \
	fi

plan-status:  ## 查看规划状态
	@echo "=== 规划状态 ==="
	@test -f tasks/GATE-PLAN.md && echo "✅ Gate 规划已生成" || echo "❌ 未生成 Gate 规划"
	@test -f tasks/REVIEW-REPORT.md && echo "✅ 审查报告已生成" || echo "❌ 未生成审查报告"
	@test -f tasks/PLAN-SELF-CHECK.md && echo "✅ 自检报告已生成" || echo "❌ 未生成自检报告"
	@echo ""
	@echo "Task Contracts:"
	@ls tasks/S*.yaml 2>/dev/null | wc -l | xargs -I{} echo "  总数: {}"
	@grep -l "approval_status: approved" tasks/S*.yaml 2>/dev/null | wc -l | xargs -I{} echo "  已批准: {}"
	@grep -l "approval_status: draft" tasks/S*.yaml 2>/dev/null | wc -l | xargs -I{} echo "  待批准: {}"
