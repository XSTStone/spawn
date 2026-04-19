# 2026-04-20: 修复 pyproject.toml 格式问题

## 日期
2026-04-20

## 决策类型
Bug 修复

## 问题

`pyproject.toml` 使用了 JSON 格式但声明为 TOML 格式，导致：
- `poetry check` 失败
- `ruff` 无法解析
- 所有依赖管理工具失效

## 修复

将 JSON 格式转换为标准 TOML 格式：

```toml
[project]
name = "spawn"
version = "0.1.0"
...

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    ...
]

[tool.poetry]
...

[tool.ruff]
target-version = "py311"
```

## 教训

提交前必须验证配置文件格式正确。已在 CONVENTIONS.md 中新增配置文件格式规范。

## 相关文档

- `.spawn/CONVENTIONS.md` — 新增「配置文件格式」章节
