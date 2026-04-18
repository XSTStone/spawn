# Spawn 运营手册

## 项目概述

Spawn 是一个 AI 驱动的按需代码生成助手。用户输入自然语言需求，Spawn 自动生成可运行的程序，完成测试后暴露给用户使用。

## 开发节奏

### 日常开发

1. **开工前**
   - `git pull`
   - 阅读 `.spawn/DECISIONS/` 最新 3 条

2. **开发时**
   - 变更随时记录到 DECISIONS/
   - 保持文档与代码同步

3. **收工前**
   - `git add .spawn/`
   - `git commit -m "docs: update decisions"`

### 交接规范（多 Claude 协作关键）

当一个 Claude 完成阶段性工作，需要：

1. 在 DECISIONS/ 创建新条目：`YYYY-MM-DD-what-done.md`
2. 内容包含：
   - 完成了什么
   - 为什么这样做（决策依据）
   - 未解决的问题和风险
   - 给下一个开发者的提示/问题

3. 在 RETROSPECTIVES/ 记录当次工作的反思

## Claude 协作协议

当开始 Spawn 开发任务时：

1. **读取阶段**
   - 先读 `.spawn/MANIFEST.md`（核心思想）
   - 再读 `.spawn/PLAYBOOK.md`（工作方式）
   - 检查 `.spawn/DECISIONS/` 最新 3 条（最近进展）

2. **开发阶段**
   - 重大决策随时写入 DECISIONS/
   - 保持 `.spawn/ARCHITECTURE.md` 与代码同步
   - 变更测试、metrics 相关内容更新 CONVENTIONS.md

3. **交接阶段**
   - 完成工作时写 DECISIONS/YYYY-MM-DD-what-done.md
   - 明确标注：已完成/进行中/阻塞/风险
   - 下一个 Claude 应该能通过这些文档恢复上下文

### 冲突解决

当多个 Claude 同时修改同一文件：

- 优先级：DECISIONS/ > MANIFEST.md > 代码
- 代码冲突 → Git 合并 + 附加 DECISIONS/ 说明
- 文档冲突 → 后提交者负责整合，并注明"由 CLAUDE-XXX 整合"

## 需求处理流程

参见 ARCHITECTURE.md 的核心流程图，关键节点：
- 理解需求 → 生成代码 → **生成测试** → 执行测试 → **修复循环** → 发布

## 测试策略

每个生成的代码必须包含以下测试：

1. 基本功能测试（happy path）
2. 边界值测试（0、空、负数、极大值）
3. 异常输入测试
4. 用户场景模拟测试

修复循环最多 5 次，超过则标记 `manual_intervention`

## 性能监控

所有 metrics 记录到 `~/.spawn/metrics.db`

- 通过 `spawn stats` CLI 查看
- 异常 metric 应触发新的 DECISIONS/ 条目

## 安全红线检查清单

每次代码变更必须通过以下检查：

```bash
# 1. 安全扫描
bandit -r src/spawn/ -x src/spawn/experimental/

# 2. 代码检查
ruff check src/

# 3. 运行测试
pytest tests/

# 4. 检查改动范围
git diff --stat
```

## 提交信息格式

```
<type>(<scope>): <subject>

[optional body]

[optional footer]
```

类型：
- `feat` - 新功能
- `fix` - Bug 修复
- `docs` - 文档
- `refactor` - 重构
- `test` - 测试
- `chore` - 工具/构建
- `experimental` - 实验性代码

## PR 合并条件

- [ ] 所有 CI 检查通过
- [ ] 至少 1 个 Approve（来自其他 Claude 或人工）
- [ ] 无 unresolved conversations
- [ ] 关联的 DECISIONS/ 条目已创建/更新
