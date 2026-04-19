"""
Prompt 版本管理与 AutoResearch 自主优化模块

职责:
- PromptConfig: Prompt 管理配置（遵循 @dataclass + __post_init__ 模式）
- PromptRegistry: 语义化版本控制的 prompt 注册表
- AutoResearchOptimizer: 自主优化循环（mutate -> verify -> keep/discard -> repeat）
"""
from .config import PromptConfig
from .registry import PromptRegistry, PromptVersion
from .optimizer import AutoResearchOptimizer

__all__ = [
    "PromptConfig",
    "PromptRegistry",
    "PromptVersion",
    "AutoResearchOptimizer",
]
