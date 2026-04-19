# 2026-04-19: 多模块质量保障策略

## 日期
2026-04-19

## 决策类型
质量工程

## 背景

Phase 1 包含 5+ 模块（PortManager、ProcessManager、Registry、Sandbox、Metrics），模块间相互配合。传统做法是等所有模块完成后再集成测试，此时问题定位困难（不知道是 A 错、B 错、还是 A+B 配合错）。

## 决策内容

### 核心策略：接口契约 + 独立验证 + 增量集成

#### 1. 接口契约优先

每个模块定义 `Protocol` 声明接口，接口设计先于实现。所有依赖显式注入，禁止隐式耦合。

**理由**：接口稳定后，实现可替换，问题隔离简单。

#### 2. 单元测试 + Mock 边界

每个模块独立测试，Mock 所有外部依赖。测试粒度保持在模块级别。

**理由**：独立测试失败 = 问题在该模块内，无需追踪调用链。

#### 3. 增量集成

按 `PortManager → ProcessManager → Registry → Sandbox → Metrics` 顺序，每完成一个模块立即做集成测试，逐步扩大范围。

**理由**：最近一次变更最小，问题范围最小。

#### 4. 追踪机制

所有关键路径记录 `trace_id`，贯穿调用链。

**理由**：日志中同一 trace_id 的条目构成完整调用链，问题定位快。

## 目录结构约定

```
tests/
├── unit/                          # 模块独立测试
│   ├── test_port_manager.py
│   ├── test_process_manager.py
│   └── test_registry.py
└── integration/                   # 模块协作测试
    ├── test_port_process_flow.py
    └── test_full_pipeline.py
```

## 给后续开发者的提示

- 新模块必须有对应 `tests/unit/test_<module>.py`
- Mock 外部依赖，不启动真实服务
- 集成测试失败时，先确认单元测试全部通过
- `trace_id` 贯穿日志，方便追踪

## 相关文档

- `.spawn/CONVENTIONS.md` — 多模块开发策略章节
