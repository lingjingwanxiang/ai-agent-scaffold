#!/usr/bin/env python3
"""检查代码是否兼容客户环境声明"""

import yaml
import subprocess
import json
import sys
from pathlib import Path


def grep_source(pattern):
    """在源码中搜索模式，返回匹配的文件:行号列表"""
    try:
        result = subprocess.run(
            ["grep", "-rnE", pattern, "src/"],
            capture_output=True, text=True, timeout=30,
        )
        return [line.strip() for line in result.stdout.strip().split("\n") if line.strip()]
    except Exception:
        return []


def main():
    project_file = Path(".project.yaml")
    if not project_file.exists():
        print(json.dumps({"status": "skip", "message": "无 .project.yaml"}))
        sys.exit(0)

    project = yaml.safe_load(project_file.read_text())
    env = project.get("environment", {})

    if not env:
        print(json.dumps({"status": "skip", "message": "无环境声明"}))
        sys.exit(0)

    issues = []

    # 无外网环境检查
    if env.get("network", {}).get("outbound_restricted"):
        hits = grep_source(r'https?://(?!localhost|127\.0\.0\.1|10\.|172\.|192\.168\.)')
        if hits:
            issues.append({
                "type": "NETWORK",
                "severity": "warning",
                "message": "客户环境无外网，但代码中有外部 URL 引用",
                "files": hits[:10],
                "note": "如果是构建时依赖（非运行时）可忽略，添加到 .env-check-ignore",
            })

    # 数据驻留检查
    residency = env.get("compliance", {}).get("data_residency")
    if residency == "china":
        hits = grep_source(r'cdn\.(jsdelivr|cloudflare|unpkg|fastly)')
        if hits:
            issues.append({
                "type": "COMPLIANCE",
                "severity": "blocker",
                "message": "数据驻留要求中国境内，但引用了海外 CDN",
                "files": hits[:10],
            })

    # 豁免机制
    ignore_file = Path(".env-check-ignore")
    if ignore_file.exists():
        ignores = set(ignore_file.read_text().strip().split("\n"))
        issues = [i for i in issues if not any(
            ig in f for f in i.get("files", []) for ig in ignores
        )]

    blockers = [i for i in issues if i.get("severity") == "blocker"]

    result = {
        "status": "fail" if blockers else ("warn" if issues else "pass"),
        "issues": issues,
        "summary": f"{len(blockers)} blockers, {len(issues) - len(blockers)} warnings",
    }

    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(1 if blockers else 0)


if __name__ == "__main__":
    main()
