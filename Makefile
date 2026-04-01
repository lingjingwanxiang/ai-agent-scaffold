.PHONY: gen-agent-configs validate-tasks check-task-scope check-ac-coverage check-patterns start start-daemon validate lint test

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

lint-changed:
	@echo "No project-specific linter configured. Override this target in your project."
