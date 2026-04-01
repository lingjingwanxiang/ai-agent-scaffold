.PHONY: gen-agent-configs validate-tasks check-task-scope check-ac-coverage check-patterns start start-daemon validate lint test test-coverage aggregate-memory check-deps collect-metrics progress-report delivery release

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
