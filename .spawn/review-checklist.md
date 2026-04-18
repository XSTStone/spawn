# Spawn Code Review 清单

## 红线检查（每次提交前必须通过）

### 安全检查

- [ ] **SEC-001**: 无硬编码凭据（password、api_key、secret、token）
- [ ] **SEC-002**: 无 `eval()` 使用
- [ ] **SEC-003**: 无 `shell=True`（subprocess）
- [ ] **SEC-004**: 无 SQL 拼接（使用参数化查询）

### 正确性检查

- [ ] **COR-001**: 无 bare `except:`
- [ ] **COR-002**: 无异常后静默 `pass`

## 架构与设计审查

- [ ] 这次改动是否引入新的核心概念？若是，是否更新了 ARCHITECTURE.md？
- [ ] 是否有任何公共 API 签名变更？若是，是否更新了调用方？
- [ ] 新增的模块是否在 CONVENTIONS.md 的模式库中有对应模式？
- [ ] 改动是否影响 metrics？若是，是否更新了 recorder？

## 代码质量审查

- [ ] 新函数是否超过 50 行？若是，考虑拆分
- [ ] 是否有重复代码块 (>3行相同)？若有，抽取为公共函数
- [ ] 命名是否清晰自解释？新参与开发者能通过名字理解用途吗？
- [ ] 是否有适当的类型注解？

## 测试审查

- [ ] 新功能是否有对应的测试？
- [ ] 测试是否覆盖边界情况？
- [ ] 是否有破坏现有测试的风险？

## 文档审查

- [ ] 新增组件是否在 CONVENTIONS.md 有记录？
- [ ] 重大决策是否在 DECISIONS/ 有记录？
- [ ] CLAUDE.md 是否需要更新？

## 创新空间评估

以下情况可以接受架构上的"过度设计"或"实验性尝试"：

- [ ] 变化被标记为 `experimental:` 前缀
- [ ] 变更有测试保护
- [ ] 变更有文档说明动机
- [ ] 变更在 DECISIONS/ 有记录

## 提交前自动化检查

```bash
# 按顺序执行，全部通过才能提交

# 1. 安全扫描
bandit -r src/spawn/ -x src/spawn/experimental/

# 2. 代码检查
ruff check src/

# 3. 测试
pytest tests/

# 4. 改动概览
git diff --stat
```
