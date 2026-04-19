"""
PromptConfig - Prompt 管理配置

遵循 ai_service/config.py 的 @dataclass + __post_init__ 模式：
- 使用 __post_init__ 延迟计算默认值
- 私有字段 + @property 只读访问
"""
import os
from dataclasses import dataclass, field


@dataclass
class PromptConfig:
    """Prompt 版本管理配置

    注意：配置类使用 __post_init__ 来延迟设置默认值，
    遵循与 ai_service/config.py 相同的模式。

    Attributes:
        prompts_dir: prompt YAML 模板目录路径
    """
    _prompts_dir: str = field(default="", init=False)

    def __post_init__(self):
        self._prompts_dir = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            "prompts",
            "templates"
        )

    @property
    def prompts_dir(self) -> str:
        return self._prompts_dir


def get_prompt_config() -> PromptConfig:
    """获取 PromptConfig 单例实例"""
    return PromptConfig()


# 模块级单例
prompt_config = get_prompt_config()
