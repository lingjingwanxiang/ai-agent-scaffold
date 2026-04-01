#!/usr/bin/env python3
"""从项目数据自动生成交付包"""

import yaml
import subprocess
import datetime
import re
import argparse
from pathlib import Path


def generate_changelog(version):
    """从 task memory 生成变更日志"""
    memory_dir = Path("context/memory")
    entries = []

    if memory_dir.exists():
        for f in sorted(memory_dir.glob("TASK-*.memory.yaml")):
            entry = yaml.safe_load(f.read_text())
            entries.append(entry)

    lines = [
        f"# 变更日志",
        f"",
        f"## v{version} ({datetime.date.today().isoformat()})",
        f"",
    ]

    for e in entries:
        lines.append(f"- [{e['task_id']}] {e['summary']}")
        if e.get("new_patterns"):
            for p in e["new_patterns"]:
                lines.append(f"  - 新模式: {p['pattern']}")

    return "\n".join(lines)


def generate_rollback_guide(version):
    """生成回滚指南，从 Alembic 和 git 信息推导"""
    lines = [
        f"# 回滚指南 v{version}",
        f"",
        f"## 代码回滚",
        f"",
        f"```bash",
        f"# 回滚到上一个版本",
        f"git revert --no-commit HEAD~N  # N = 本版本的 commit 数",
        f"# 或直接回退到上一个 tag",
        f"git checkout v{{previous_version}}",
        f"```",
        f"",
        f"## 数据库回滚",
        f"",
    ]

    # 从 Alembic 提取迁移历史
    try:
        result = subprocess.run(
            ["alembic", "history", "-r", "head:-5", "--verbose"],
            capture_output=True, text=True, timeout=30,
        )
        if result.returncode == 0 and result.stdout.strip():
            lines.append("最近 5 个迁移（从新到旧）:")
            lines.append("")
            lines.append("```")
            lines.append(result.stdout.strip())
            lines.append("```")
            lines.append("")
            lines.append("回滚命令:")
            lines.append("")
            lines.append("```bash")
            lines.append("# 回退一个迁移")
            lines.append("alembic downgrade -1")
            lines.append("# 回退到指定版本")
            lines.append("alembic downgrade <revision_id>")
            lines.append("```")
        else:
            lines.append("未检测到 Alembic 迁移，跳过数据库回滚。")
    except FileNotFoundError:
        lines.append("未安装 Alembic，跳过数据库回滚。")

    lines.extend([
        "",
        "## 不可逆操作",
        "",
        "以下操作执行后无法自动回滚，部署前请确认已备份：",
        "",
    ])

    # 扫描迁移文件中的不可逆操作
    migration_dir = Path("alembic/versions") if Path("alembic/versions").exists() else Path("migrations/versions")
    if migration_dir.exists():
        irreversible = []
        for mf in migration_dir.glob("*.py"):
            content = mf.read_text()
            if "op.drop_table" in content:
                irreversible.append(f"- {mf.name}: 删除表操作")
            if "op.drop_column" in content:
                irreversible.append(f"- {mf.name}: 删除列操作")
            if "def downgrade" in content and "pass" in content.split("def downgrade")[1][:100]:
                irreversible.append(f"- {mf.name}: downgrade 为空（不可逆）")

        if irreversible:
            lines.extend(irreversible)
        else:
            lines.append("- 未检测到不可逆操作")
    else:
        lines.append("- 未检测到迁移目录")

    # 边缘部署回滚（如果有 Pack 配置）
    project_file = Path(".project.yaml")
    if project_file.exists():
        project = yaml.safe_load(project_file.read_text())
        packs = [p["id"] if isinstance(p, dict) else p for p in project.get("packs", [])]

        has_edge = False
        for pack_id in packs:
            pack_yaml = Path(f"packs/{pack_id}/pack.yaml")
            if pack_yaml.exists():
                pack = yaml.safe_load(pack_yaml.read_text())
                if pack.get("edge_required"):
                    has_edge = True

        if has_edge:
            lines.extend([
                "",
                "## 边缘设备回滚",
                "",
                "边缘设备回滚需要特殊处理：",
                "",
                "1. 如果设备在线：通过云端下发回滚指令，设备切换到上一版本部署包",
                "2. 如果设备离线：设备会在下次联网时自动同步。",
                "   **在此期间设备运行旧版本，本地规则和 fallback 模型继续生效。**",
                "3. 如果需要立即回滚且设备离线：需现场 USB 刷写上一版本部署包",
                "",
                "边缘部署包保留最近 3 个版本，自动清理更旧的版本。",
            ])

    return "\n".join(lines)


def generate_release_notes(version):
    """面向客户的版本说明，非技术语言"""
    memory_dir = Path("context/memory")
    features = []
    fixes = []

    if memory_dir.exists():
        for f in sorted(memory_dir.glob("TASK-*.memory.yaml")):
            entry = yaml.safe_load(f.read_text())
            # 简单分类：summary 里有"修复"/"fix"的归 fixes，其余归 features
            summary = entry.get("summary", "")
            if any(kw in summary.lower() for kw in ["修复", "fix", "bug", "问题"]):
                fixes.append(summary)
            else:
                features.append(summary)

    lines = [
        f"# 版本说明 v{version}",
        f"",
        f"发布日期: {datetime.date.today().isoformat()}",
        f"",
    ]

    if features:
        lines.append("## 新功能")
        lines.append("")
        for feat in features:
            lines.append(f"- {feat}")
        lines.append("")

    if fixes:
        lines.append("## 问题修复")
        lines.append("")
        for fix in fixes:
            lines.append(f"- {fix}")
        lines.append("")

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    args = parser.parse_args()

    delivery_dir = Path("delivery")
    delivery_dir.mkdir(exist_ok=True)

    # 变更日志
    changelog = generate_changelog(args.version)
    (delivery_dir / "CHANGELOG.md").write_text(changelog)
    print("delivery/CHANGELOG.md")

    # 回滚指南
    rollback = generate_rollback_guide(args.version)
    (delivery_dir / "ROLLBACK.md").write_text(rollback)
    print("delivery/ROLLBACK.md")

    # 版本说明（面向客户）
    release_notes = generate_release_notes(args.version)
    (delivery_dir / "RELEASE-NOTES.md").write_text(release_notes)
    print("delivery/RELEASE-NOTES.md")

    print(f"\n交付包 v{args.version} 生成完成")


if __name__ == "__main__":
    main()
