#!/bin/bash
# scripts/project_init.sh
set -euo pipefail

echo "=== 项目初始化 ==="
echo ""

read -p "项目名称: " PROJECT_NAME
read -p "客户名称: " CLIENT_NAME

# Pack 选择
PACKS_DIR="packs"
if [ -d "$PACKS_DIR" ] && [ -f "$PACKS_DIR/_registry.yaml" ]; then
  echo ""
  echo "可选业务 Pack:"
  python3 -c "
import yaml
reg = yaml.safe_load(open('$PACKS_DIR/_registry.yaml'))
for p in reg.get('packs', []):
    deps = ', '.join(p.get('requires', [])) or '无'
    print(f\"  {p['id']:20s} {p.get('description',''):30s} 依赖: {deps}\")
"
  echo ""
  read -p "选择 Pack（逗号分隔，留空跳过）: " SELECTED_PACKS

  if [ -n "$SELECTED_PACKS" ]; then
    # 依赖补全
    FINAL_PACKS=$(python3 -c "
import yaml
reg = yaml.safe_load(open('$PACKS_DIR/_registry.yaml'))
selected = set('$SELECTED_PACKS'.split(','))
packs = {p['id']: p for p in reg.get('packs', [])}
added = True
while added:
    added = False
    for pid in list(selected):
        for dep in packs.get(pid, {}).get('requires', []):
            if dep not in selected:
                selected.add(dep)
                added = True
                print(f'  自动补全依赖: {dep}')
print('RESULT:' + ','.join(sorted(selected)))
" 2>&1)

    echo "$FINAL_PACKS" | grep -v '^RESULT:' || true
    PACKS=$(echo "$FINAL_PACKS" | grep '^RESULT:' | sed 's/^RESULT://')
  else
    PACKS=""
  fi
else
  PACKS=""
fi

# 生成 .project.yaml
python3 -c "
import yaml, datetime
packs_str = '$PACKS'
packs = [{'id': p.strip(), 'version': '0.1.0'} for p in packs_str.split(',') if p.strip()] if packs_str else []
project = {
    'project_id': '$PROJECT_NAME',
    'client': '$CLIENT_NAME',
    'created': datetime.date.today().isoformat(),
    'phase': 'development',
    'packs': packs,
}
with open('.project.yaml', 'w') as f:
    yaml.dump(project, f, allow_unicode=True, default_flow_style=False)
"
echo ".project.yaml"

# 初始化目录
mkdir -p context/memory metrics

# constitution.md 替换项目名
sed -i "s/\[项目名称\]/$PROJECT_NAME/g" context/constitution.md 2>/dev/null || \
  sed -i '' "s/\[项目名称\]/$PROJECT_NAME/g" context/constitution.md
echo "constitution.md"

# 生成 CLAUDE.md
python3 scripts/generate_agent_configs.py
echo "CLAUDE.md / AGENTS.md"

echo ""
echo "=== 初始化完成 ==="
echo "项目: $PROJECT_NAME"
echo "客户: $CLIENT_NAME"
[ -n "$PACKS" ] && echo "Pack: $PACKS"
echo ""
echo "下一步:"
echo "  1. 编辑 context/constitution.md 补充项目特有信息"
echo "  2. make gen-agent-configs"
echo "  3. 创建第一个 task contract"
echo "  4. ./scripts/start.sh $PROJECT_NAME"
