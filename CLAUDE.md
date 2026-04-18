# Spawn - AI 驱动的按需代码生成助手

## 快速概览

**Spawn** 将用户需求自动转化为可测试、可运行的服务程序。
用户描述需求 → Spawn 生成代码 → 完整测试 → 服务暴露 → 生命周期管理

## 项目名称

**Spawn** — 孕育、催生。寓意把需求"催生"成可运行的程序。

## 团队规范

### 必须阅读（按顺序）

1. [`.spawn/FORGE.md`](.spawn/FORGE.md) — 项目一页纸介绍
2. [`.spawn/MANIFEST.md`](.spawn/MANIFEST.md) — 核心思想与不可妥协的原则
3. [`.spawn/PLAYBOOK.md`](.spawn/PLAYBOOK.md) — 如何开发和协作

### 开发时参考

- [`.spawn/CONVENTIONS.md`](.spawn/CONVENTIONS.md) — 代码规范与模式库
- [`.spawn/ARCHITECTURE.md`](.spawn/ARCHITECTURE.md) — 架构决策
- [`.spawn/review-checklist.md`](.spawn/review-checklist.md) — Code review 清单
- [`.spawn/DECISIONS/`](.spawn/DECISIONS/) — 所有历史决策

## 当前项目状态

- **阶段**: Phase 0 (初始化)
- **最后更新**: 2026-04-19
- **活跃分支**: develop
- **阻塞问题**: 无

## 协作准则

1. 每次提交必须附带 DECISIONS/ 记录
2. 测试是强制门槛，无例外
3. 创新受保护（见 MANIFEST.md）
4. 安全红线不可逾越

## 常用命令

```bash
# 查看项目状态
spawn status

# 查看统计
spawn stats

# 运行测试
pytest tests/

# 代码检查
bandit -r src/spawn/
ruff check src/
```

## 新设备初始化

在新设备上，只需阅读：
1. `CLAUDE.md`（本文件）
2. `.spawn/FORGE.md`

即可快速了解项目全貌。
