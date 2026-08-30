"""APIGen 统一异常定义。所有模块的异常都从 BaseApigenError 派生。"""

class BaseApigenError(Exception):
    """所有 APIGen 异常的基类。"""


class SpecLoadError(BaseApigenError):
    """Spec 加载失败：URL 不可达、文件不存在、格式无法识别。"""


class SchemaParseError(BaseApigenError):
    """Schema 解析失败：OpenAPI 格式错误、不支持的版本、严格模式下的非标准字段。"""


class CircularRefError(BaseApigenError):
    """检测到循环 $ref 引用。"""


class RefDepthExceededError(BaseApigenError):
    """$ref 嵌套深度超过限制。"""


class GenerationError(BaseApigenError):
    """用例生成失败。"""


class DSLValidationError(BaseApigenError):
    """YAML DSL 校验失败。"""


class ExecutionError(BaseApigenError):
    """用例执行失败（网络错误、断言失败等）。"""


class VariableExtractError(BaseApigenError):
    """JSONPath 变量提取失败。"""


class DiffError(BaseApigenError):
    """差异分析失败。"""