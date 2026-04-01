#!/usr/bin/env python3
"""聚合所有 task memory 为一个时间线视图"""

import yaml
from pathlib import Path


def aggregate(limit=None):
    memory_dir = Path("context/memory")
    if not memory_dir.exists():
        return []

    entries = []
    for f in sorted(memory_dir.glob("TASK-*.memory.yaml")):
        entry = yaml.safe_load(f.read_text())
        entries.append(entry)

    # 按完成时间排序
    entries.sort(key=lambda e: e.get("finished_at", ""))

    if limit:
        entries = entries[-limit:]

    return entries


def format_for_prompt(entries):
    """格式化为 Agent 可读的上下文摘要"""
    lines = ["## 项目记忆（最近完成的 task）\n"]
    for e in entries:
        lines.append(f"### {e['task_id']}: {e['summary']}")

        if e.get("decisions"):
            lines.append("技术决策:")
            for d in e["decisions"]:
                lines.append(f"  - {d['what']}（{d['why']}）")

        if e.get("pitfalls"):
            lines.append("踩坑记录:")
            for p in e["pitfalls"]:
                lines.append(f"  - {p['issue']} → {p['fix']}")

        if e.get("new_patterns"):
            lines.append("已建立的模式:")
            for p in e["new_patterns"]:
                lines.append(f"  - {p['pattern']}")

        lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    import sys
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    entries = aggregate(limit)
    print(format_for_prompt(entries))
