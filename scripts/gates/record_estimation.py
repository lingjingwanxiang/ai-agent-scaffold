#!/usr/bin/env python3
"""task 完成时记录估算 vs 实际，积累校准数据"""

import yaml
import subprocess
import datetime
import re
import sys
from pathlib import Path


def main():
    task_file = sys.argv[1]
    base_ref = sys.argv[2] if len(sys.argv) > 2 else "origin/main"

    contract = yaml.safe_load(Path(task_file).read_text())
    estimated = contract.get("estimated_size", {})

    # 实际值
    diff_stat = subprocess.run(
        ["git", "diff", "--stat", f"{base_ref}...HEAD"],
        capture_output=True, text=True,
    ).stdout

    # 统计变更文件数和行数
    lines = diff_stat.strip().split("\n")
    summary_line = lines[-1] if lines else ""

    file_match = re.search(r'(\d+) files? changed', summary_line)
    insert_match = re.search(r'(\d+) insertions?', summary_line)
    delete_match = re.search(r'(\d+) deletions?', summary_line)

    actual_files = int(file_match.group(1)) if file_match else 0
    actual_lines = (int(insert_match.group(1)) if insert_match else 0) + \
                   (int(delete_match.group(1)) if delete_match else 0)

    est_files = estimated.get("files", 0)
    est_lines = estimated.get("lines", 0)

    record = {
        "task_id": contract["task_id"],
        "date": datetime.datetime.now().isoformat(),
        "estimated_files": est_files,
        "actual_files": actual_files,
        "estimated_lines": est_lines,
        "actual_lines": actual_lines,
        "ratio_files": round(actual_files / est_files, 2) if est_files > 0 else None,
        "ratio_lines": round(actual_lines / est_lines, 2) if est_lines > 0 else None,
    }

    history_file = Path("metrics/estimation-history.yaml")
    history_file.parent.mkdir(exist_ok=True)

    if history_file.exists():
        history = yaml.safe_load(history_file.read_text()) or []
    else:
        history = []

    history.append(record)
    history_file.write_text(yaml.dump(history, allow_unicode=True, default_flow_style=False))

    rf = f"{record['ratio_files']}x" if record['ratio_files'] is not None else "N/A (未估算)"
    rl = f"{record['ratio_lines']}x" if record['ratio_lines'] is not None else "N/A (未估算)"
    print(f"估算偏差: files {rf}, lines {rl}")


if __name__ == "__main__":
    main()
