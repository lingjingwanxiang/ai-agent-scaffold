# 系统规格目录

将项目的系统规格文档放在此目录下。

## 支持的格式

- `.md` Markdown 文件（推荐）
- 支持多个文件（如主规格 + 增量补丁）

## 使用方式

```bash
# 放入规格文档后
make plan
```

系统会自动分析规格并生成 Task Contracts。

## 注意事项

- 此目录下的文件为只读，spec-planner 不会修改它们
- 文件命名建议：`{项目名}-v{版本号}.md`（如 `system-spec-v6.0.md`）
- 增量补丁建议：`patch-v{版本号}.md`（如 `patch-v6.1.md`）
