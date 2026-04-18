# Spawn 项目入门

## 我是什么

Spawn 是一个 AI 助手，把用户的自然语言需求变成可运行的程序。
用户不需要自己写代码，只需要描述要什么，Spawn 帮你生成、测试、部署。

## 核心流程

```
用户需求 → 理解意图 → 生成代码 → 生成测试 → 执行测试
        → [修复循环] → 发布服务 → 生命周期管理
```

## 三条核心原则（必须记住）

1. **测试即门槛** — 生成的所有代码必须测试通过才能发布
2. **服务是公民** — 每个生成的服务有端口、有进程、有生命周期
3. **数据驱动** — 所有操作都有 metrics，为迭代提供依据

## 团队协作方式

- 代码用 Git 同步
- 决策用 `.spawn/DECISIONS/` 记录
- 每次交接通过 DECISIONS/YYYY-MM-DD-*.md 传递上下文

## 开发节奏

1. 开工：`git pull` + 阅读最近 3 条 DECISIONS/
2. 开发：变更随时写 DECISIONS/
3. 收工：`git add .spawn/ && git commit`

## 安全红线（绝对不能碰）

- 禁止硬编码凭据（password、api_key、token）
- 禁止 eval()
- 禁止 shell=True（subprocess）
- 禁止 bare except

## 创新保护

- `src/experimental/` 下自由探索
- 分支名含 `proto/` 可完全自由
- 只要有测试+文档，创新被鼓励

## 想深入了解？

- 想了解架构 → ARCHITECTURE.md
- 想了解代码规范 → CONVENTIONS.md
- 想了解工作方式 → PLAYBOOK.md
- 想了解为什么这样设计 → DECISIONS/
