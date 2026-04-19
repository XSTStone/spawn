# Spawn 代码规范与模式库

## 代码风格

### 命名约定

- **模块**：`snake_case`（如 `port_manager.py`）
- **类**：`PascalCase`（如 `PortManager`）
- **函数/方法**：`snake_case`（如 `allocate_port()`）
- **常量**：`UPPER_SNAKE_CASE`（如 `MAX_PORT`）
- **私有成员**：前缀 `_`（如 `_internal_state`）

### 类型注解

所有公共函数必须有类型注解：

```python
def allocate_port(self, min_port: int = 50000, max_port: int = 60000) -> int:
    ...

def execute_tests(self, test_dir: Path, timeout: int = 120) -> TestReport:
    ...
```

### 文档字符串

使用 Google 风格 docstring：

```python
def generate_code(requirements: str) -> GeneratedCode:
    """生成满足需求的代码。

    Args:
        requirements: 用户需求的自然语言描述

    Returns:
        包含代码内容、依赖列表、入口点的 GeneratedCode 对象

    Raises:
        GenerationError: 当 LLM 无法生成有效代码时
    """
    ...
```

## 错误处理

### 异常层级

```python
class SpawnError(Exception):
    """所有 Spawn异常的基类"""
    pass

class LLMError(SpawnError):
    """LLM 调用相关错误"""
    pass

class GenerationError(SpawnError):
    """代码生成失败"""
    pass

class TestError(SpawnError):
    """测试执行失败"""
    pass

class ExecutionError(SpawnError):
    """代码执行失败"""
    pass
```

### 错误处理原则

- 公共函数必须处理异常或显式声明 `raises`
- 禁止 bare `except:`，必须指定异常类型
- 禁止 `except: pass`（静默忽略）

## 测试规范

### 测试文件命名

- 测试文件：`test_<module_name>.py`
- 测试类：`Test<ModuleName>`
- 测试函数：`test_<description>`

### 测试结构

```python
class TestPortManager:
    """PortManager 的测试"""

    def test_allocate_returns_port_in_range(self):
        """分配的端口在指定范围内"""
        ...

    def test_allocate_raises_when_no_ports_available(self):
        """无可用端口时抛出异常"""
        ...
```

## 配置管理

所有配置通过 `config.yaml` 管理：

```yaml
spawn:
  port_range: [50000, 60000]
  workspace_dir: ~/.spawn/workspace

testing:
  max_fix_attempts: 5
  test_timeout: 30
  total_test_timeout: 120

llm:
  provider: anthropic
  model: claude-sonnet-4-20250514
  max_retries: 3
```

## 日志规范

使用结构化日志：

```python
import structlog
logger = structlog.get_logger()

logger.info("service_started", port=50001, pid=12345)
logger.error("test_failed", test="test_basic", error="AssertionError")
```

## 依赖管理

- 使用 Poetry 管理依赖
- 生产依赖与开发依赖分离
- 禁止在代码中硬编码依赖版本范围外的版本

### 配置文件格式

**所有配置文件必须使用正确的格式**：
- `pyproject.toml` 必须符合标准 TOML 格式（不能用 JSON）
- `config.yaml` 必须符合标准 YAML 格式
- 提交前验证工具能正常解析配置文件

```bash
# 验证 pyproject.toml
poetry check

# 验证 config.yaml
python -c "import yaml; yaml.safe_load(open('config.yaml'))"
```

## 多模块开发策略（Phase 1+ 必修）

为保证模块增多后仍能快速定位问题，遵循以下策略：

### 1. 接口契约优先

- 每个模块定义 `Protocol` 或抽象基类，声明所需接口
- 接口设计优先于实现，接口稳定后实现可替换
- 禁止模块间隐式依赖，所有依赖显式注入（构造函数传参）

```python
class PortManager(Protocol):
    """端口管理器接口"""
    def allocate(self) -> int: ...
    def release(self, port: int) -> None: ...

class ProcessManager:
    def __init__(self, port_manager: PortManager):  # 显式注入
        self._port_manager = port_manager
```

### 2. 独立测试 + Mock 边界

每模块独立测试，Mock 所有外部依赖：

```
tests/
├── unit/
│   ├── test_port_manager.py      # 端口管理，Mock Registry
│   ├── test_process_manager.py   # 进程管理，Mock PortManager
│   └── test_registry.py          # 注册表，Mock 其他所有
└── integration/
    └── test_port_process_flow.py # 模块协作测试
```

```python
def test_port_manager_allocate(mocha):
    mock_registry = mocha.mock(Registry)  # 不需要真实实现
    pm = PortManager(registry=mock_registry)
    port = pm.allocate()
    assert 50000 <= port <= 60000
```

### 3. 增量集成，每步验证

不要等所有模块完成再集成：

```
Phase 1.1: PortManager 单独完成 + 测试
Phase 1.2: ProcessManager 单独完成 + 测试
Phase 1.3: 两者集成测试（端口分配给进程）
Phase 1.4: Registry 接入，三者集成
...
```

每完成一个模块，必须有：
- 单元测试覆盖
- 与已验证模块的集成测试

### 4. 追踪机制

所有关键路径记录 tracing ID，贯穿调用链：

```python
logger.info("port_allocated", trace_id=trace_id, port=port)
logger.info("process_started", trace_id=trace_id, pid=pid)
```

### 5. 回归感知

- CI 中 `pytest tests/unit/` 必须通过才能合并
- 模块新增后，同步新增 `tests/unit/test_<module>.py`
- 禁止绕过单元测试直接做集成测试

## 重构准则

重构前必须：
1. 有现有测试覆盖（或补充测试）
2. 在 DECISIONS/ 记录重构动机
3. 不改变公共 API 行为

重构后必须：
1. 所有测试通过
2. 更新相关文档
