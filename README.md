# Spawn

[English](#english) | [中文](#中文)

---

## English

### What is Spawn?

**Spawn** is an AI-driven on-demand code generation assistant. Describe your needs in natural language, and Spawn will generate, test, and deploy a runnable program for you.

### Core Flow

```
User Requirement → Understand Intent → Generate Code → Generate Tests → Execute Tests
                → [Fix Loop if needed] → Deploy Service → Lifecycle Management
```

### Key Features

- **Natural Language Input** — Describe what you need, no code required
- **Automatic Testing** — Every generated program must pass complete test suites
- **Auto-Fix Loop** — Failed tests trigger automatic code fixes (up to 5 retries)
- **Service Lifecycle** — Each generated service has its own port, process, and health check
- **Performance Metrics** — All operations are tracked for iterative improvement

### Quick Start

```bash
# Install dependencies
pip install spawn

# Start the service
spawn start

# Or use CLI
spawn "calculate room area: length 5m, width 3m"
```

### Architecture

```
spawn/
├── src/spawn/          # Core modules
├── templates/          # Code templates
├── tests/              # Test suite
└── .spawn/             # Project wiki
    ├── FORGE.md        # Quick start guide
    ├── MANIFEST.md     # Core principles
    ├── PLAYBOOK.md     # Operations manual
    └── DECISIONS/      # Decision log
```

### Team Collaboration

Spawn uses a **Shared Context** approach for multi-device development:

- Code changes sync via Git
- Architectural decisions recorded in `.spawn/DECISIONS/`
- Every Claude instance can quickly understand project state via `.spawn/` wiki

### Safety

- All generated code requires passing tests before deployment
- Security red-lines enforced: no hardcoded credentials, no `eval()`, no `shell=True`
- Sandbox isolation for generated services

---

## 中文

### Spawn 是什么？

**Spawn** 是一个 AI 驱动的按需代码生成助手。用自然语言描述你的需求，Spawn 会帮你生成、测试并部署一个可运行的程序。

### 核心流程

```
用户需求 → 理解意图 → 生成代码 → 生成测试 → 执行测试
        → [必要时修复循环] → 发布服务 → 生命周期管理
```

### 核心特性

- **自然语言输入** — 描述你的需求，无需编写代码
- **自动测试** — 生成的每个程序必须通过完整的测试套件
- **自动修复循环** — 测试失败时自动修复代码（最多5次重试）
- **服务生命周期** — 每个生成的服务拥有独立端口、进程和健康检查
- **性能指标** — 所有操作都有记录，用于持续迭代改进

### 快速开始

```bash
# 安装依赖
pip install spawn

# 启动服务
spawn start

# 或使用 CLI
spawn "计算房间面积：长5米，宽3米"
```

### 项目结构

```
spawn/
├── src/spawn/          # 核心模块
├── templates/          # 代码模板
├── tests/              # 测试套件
└── .spawn/             # 项目知识库
    ├── FORGE.md        # 快速入门
    ├── MANIFEST.md      # 核心原则
    ├── PLAYBOOK.md      # 运营手册
    └── DECISIONS/       # 决策日志
```

### 团队协作

Spawn 采用**共享上下文**方式支持多设备开发：

- 代码变更通过 Git 同步
- 架构决策记录在 `.spawn/DECISIONS/`
- 每个 Claude 实例通过 `.spawn/` 知识库快速了解项目状态

### 安全保证

- 所有生成的代码必须通过测试才能部署
- 安全红线强制执行：禁止硬编码凭据、禁止 `eval()`、禁止 `shell=True`
- 生成的服务运行在沙箱隔离环境中

---

## License

MIT
