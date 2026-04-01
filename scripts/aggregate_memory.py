#!/usr/bin/env python3
"""聚合所有 task memory 为一个时间线视图

Usage:
    python scripts/aggregate_memory.py [limit]                    # 最近 N 条（默认 5）
    python scripts/aggregate_memory.py --related-to TASK-003      # 只加载 TASK-003 的依赖链
    python scripts/aggregate_memory.py --compact                  # 紧凑格式（适合注入 prompt）
"""

import yaml
import sys
from pathlib import Path


def aggregate(limit=None):
    memory_dir = Path("context/memory")
    if not memory_dir.exists():
        return []

    entries = []
    for f in sorted(memory_dir.glob("TASK-*.memory.yaml")):
        entry = yaml.safe_load(f.read_text())
        if entry:
            entries.append(entry)

    entries.sort(key=lambda e: e.get("finished_at", ""))

    if limit:
        entries = entries[-limit:]

    return entries


def filter_related(entries, target_task_id):
    """过滤出与目标 task 有依赖关系的 memory 条目"""
    # 找出目标 task 的直接和间接依赖
    dep_map = {}
    for e in entries:
        for dep in e.get("dependencies_discovered", []):
            dep_map.setdefault(e["task_id"], []).append(dep.get("from", ""))

    related_ids = set()
    queue = [target_task_id]
    while queue:
        tid = queue.pop(0)
        if tid in related_ids:
            continue
        related_ids.add(tid)
        for dep in dep_map.get(tid, []):
            queue.append(dep)

    # 返回相关条目 + 最近 2 条作为全局上下文
    related = [e for e in entries if e["task_id"] in related_ids]
    recent = [e for e in entries if e["task_id"] not in related_ids][-2:]
    return related + recent


def format_compact(entries):
    """紧凑格式：每个 task 占 2-4 行，适合注入 agent prompt"""
    lines = ["## 项目记忆\n"]
    for e in entries:
        lines.append(f"**{e['task_id']}**: {e.get('summary', '')}")
        parts = []
        for d in e.get("decisions", []):
            parts.append(f"决策: {d['what']}")
        for p in e.get("pitfalls", []):
            parts.append(f"坑: {p['issue']} -> {p['fix']}")
        for p in e.get("new_patterns", []):
            parts.append(f"模式: {p['pattern']}")
        if parts:
            lines.append("  " + " | ".join(parts))
    return "\n".join(lines)


def format_full(entries):
    """完整格式：面向人类阅读"""
    lines = ["## 项目记忆（最近完成的 task）\n"]
    for e in entries:
        lines.append(f"### {e['task_id']}: {e.get('summary', '')}")

        if e.get("decisions"):
            lines.append("技术决策:")
            for d in e["decisions"]:
                lines.append(f"  - {d['what']}（{d['why']}）")

        if e.get("pitfalls"):
            lines.append("踩坑记录:")
            for p in e["pitfalls"]:
                lines.append(f"  - {p['issue']} -> {p['fix']}")

        if e.get("new_patterns"):
            lines.append("已建立的模式:")
            for p in e["new_patterns"]:
                lines.append(f"  - {p['pattern']}")

        lines.append("")

    return "\n".join(lines)


if __name__ == "__main__":
    compact = "--compact" in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith("--")]

    related_to = None
    if "--related-to" in sys.argv:
        idx = sys.argv.index("--related-to")
        if idx + 1 < len(sys.argv):
            related_to = sys.argv[idx + 1]

    limit = int(args[0]) if args and args[0].isdigit() else 5
    entries = aggregate(limit=None if related_to else limit)

    if related_to:
        entries = filter_related(entries, related_to)

    if compact:
        print(format_compact(entries))
    else:
        print(format_full(entries))
