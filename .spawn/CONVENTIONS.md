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

## 重构准则

重构前必须：
1. 有现有测试覆盖（或补充测试）
2. 在 DECISIONS/ 记录重构动机
3. 不改变公共 API 行为

重构后必须：
1. 所有测试通过
2. 更新相关文档
