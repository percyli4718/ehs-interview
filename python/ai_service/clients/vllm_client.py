"""
vLLM 高性能推理客户端
提供基于 vLLM OpenAI 兼容 API 的异步推理能力，支持 PageAttention 优化。
"""
import os
import logging
from dataclasses import dataclass, field
from typing import AsyncGenerator, Optional, Dict, Any

from openai import AsyncOpenAI

logger = logging.getLogger(__name__)


# ============ Prometheus 指标定义 ============
# 定义在本地以避免与 server.py 的循环导入
try:
    from prometheus_client import Counter

    _VLLM_CALLS = Counter(
        "ai_vllm_calls_total",
        "vLLM API call count",
        labelnames=["model", "status"],
    )
    _VLLM_TOKEN_USAGE = Counter(
        "ai_vllm_tokens_total",
        "vLLM token usage",
        labelnames=["model", "type"],
    )
    _METRICS_AVAILABLE = True
except ImportError:
    _VLLM_CALLS = None
    _VLLM_TOKEN_USAGE = None
    _METRICS_AVAILABLE = False


@dataclass
class VLLMConfig:
    """vLLM 客户端配置"""

    _base_url: str = field(default="", init=False)
    _model: str = field(default="", init=False)
    _api_key: str = field(default="", init=False)
    _max_tokens: int = field(default=0, init=False)
    _temperature: float = field(default=0.0, init=False)

    def __post_init__(self):
        self._base_url = os.getenv("VLLM_BASE_URL", "http://localhost:8001/v1")
        self._model = os.getenv("VLLM_MODEL", "Qwen/Qwen2.5-7B-Instruct")
        self._api_key = os.getenv("VLLM_API_KEY", "empty")
        self._max_tokens = int(os.getenv("VLLM_MAX_TOKENS", "2048"))
        self._temperature = float(os.getenv("VLLM_TEMPERATURE", "0.7"))

    @property
    def base_url(self) -> str:
        return self._base_url

    @property
    def model(self) -> str:
        return self._model

    @property
    def api_key(self) -> str:
        return self._api_key

    @property
    def max_tokens(self) -> int:
        return self._max_tokens

    @property
    def temperature(self) -> float:
        return self._temperature


def get_vllm_config() -> VLLMConfig:
    """获取 vLLM 配置单例"""
    return VLLMConfig()


# 模块级单例
vllm_config = get_vllm_config()


class VLLMClient:
    """
    vLLM 高性能推理客户端

    使用 OpenAI 异步客户端与 vLLM 服务器通信，
    支持流式输出和 Prometheus 指标采集。
    """

    def __init__(self, config: Optional[VLLMConfig] = None):
        self._config = config or get_vllm_config()
        self._client = AsyncOpenAI(
            base_url=self._config.base_url,
            api_key=self._config.api_key,
        )

    @property
    def config(self) -> VLLMConfig:
        return self._config

    def _build_params(self, prompt: str, **kwargs: Any) -> Dict[str, Any]:
        """构建 vLLM 推理请求参数"""
        params: Dict[str, Any] = {
            "model": self._config.model,
            "prompt": prompt,
            "max_tokens": kwargs.get("max_tokens", self._config.max_tokens),
            "temperature": kwargs.get("temperature", self._config.temperature),
        }
        # 合并额外参数
        params.update(kwargs)
        return params

    def _record_metrics(self, model: str, status: str, usage: Optional[Dict[str, int]] = None):
        """记录 Prometheus 指标"""
        if not _METRICS_AVAILABLE:
            return
        _VLLM_CALLS.labels(model=model, status=status).inc()
        if usage:
            prompt_tokens = usage.get("prompt_tokens", 0)
            completion_tokens = usage.get("completion_tokens", 0)
            _VLLM_TOKEN_USAGE.labels(model=model, type="prompt").inc(prompt_tokens)
            _VLLM_TOKEN_USAGE.labels(model=model, type="completion").inc(completion_tokens)

    async def generate(self, prompt: str, **kwargs: Any) -> str:
        """
        非流式生成：发送 prompt，返回完整响应文本。

        Args:
            prompt: 推理提示词
            **kwargs: 覆盖默认参数 (max_tokens, temperature 等)

        Returns:
            生成的文本响应

        Raises:
            Exception: vLLM 服务调用失败时抛出原始异常
        """
        params = self._build_params(prompt, **kwargs)
        model = params["model"]

        try:
            response = await self._client.completions.create(**params)
            self._record_metrics(
                model=model,
                status="success",
                usage=response.usage.model_dump() if response.usage else None,
            )
            return response.choices[0].text
        except Exception as e:
            self._record_metrics(model=model, status="error")
            logger.error(f"vLLM generate failed: {e}")
            raise

    async def generate_stream(
        self, prompt: str, **kwargs: Any
    ) -> AsyncGenerator[str, None]:
        """
        流式生成：异步生成器，逐块返回响应文本。

        Args:
            prompt: 推理提示词
            **kwargs: 覆盖默认参数 (max_tokens, temperature 等)

        Yields:
            生成的文本块

        Raises:
            Exception: vLLM 服务调用失败时抛出原始异常
        """
        params = self._build_params(prompt, **kwargs)
        params["stream"] = True
        model = params["model"]

        total_usage = {"prompt_tokens": 0, "completion_tokens": 0}
        status = "success"

        try:
            stream = await self._client.completions.create(**params)
            async for chunk in stream:
                # 累积 token 用量
                if chunk.usage:
                    total_usage["prompt_tokens"] = chunk.usage.prompt_tokens or 0
                    total_usage["completion_tokens"] = (
                        chunk.usage.completion_tokens or 0
                    )
                # 提取文本块
                if chunk.choices and len(chunk.choices) > 0:
                    text = chunk.choices[0].text
                    if text:
                        yield text
        except Exception as e:
            status = "error"
            logger.error(f"vLLM generate_stream failed: {e}")
            raise
        finally:
            self._record_metrics(
                model=model, status=status, usage=total_usage
            )

    async def close(self):
        """关闭底层 HTTP 连接"""
        await self._client.close()
