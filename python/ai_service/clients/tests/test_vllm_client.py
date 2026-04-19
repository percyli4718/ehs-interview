"""
vLLM 客户端单元测试
"""
import os
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from ai_service.clients.vllm_client import (
    VLLMConfig,
    VLLMClient,
    get_vllm_config,
)


class TestVLLMConfig:
    """VLLMConfig 单元测试"""

    def test_default_values(self):
        """测试默认配置值（无环境变量时）"""
        # 清除可能存在的环境变量
        for key in ["VLLM_BASE_URL", "VLLM_MODEL", "VLLM_API_KEY", "VLLM_MAX_TOKENS", "VLLM_TEMPERATURE"]:
            if key in os.environ:
                del os.environ[key]

        config = VLLMConfig()
        assert config.base_url == "http://localhost:8001/v1"
        assert config.model == "Qwen/Qwen2.5-7B-Instruct"
        assert config.api_key == "empty"
        assert config.max_tokens == 2048
        assert config.temperature == 0.7

    def test_env_overrides(self):
        """测试环境变量覆盖"""
        env = {
            "VLLM_BASE_URL": "http://vllm-server:9000/v1",
            "VLLM_MODEL": "meta-llama/Llama-3-8B",
            "VLLM_API_KEY": "test-key-123",
            "VLLM_MAX_TOKENS": "4096",
            "VLLM_TEMPERATURE": "0.3",
        }
        with patch.dict(os.environ, env, clear=False):
            config = VLLMConfig()
            assert config.base_url == "http://vllm-server:9000/v1"
            assert config.model == "meta-llama/Llama-3-8B"
            assert config.api_key == "test-key-123"
            assert config.max_tokens == 4096
            assert config.temperature == 0.3

    def test_factory_returns_new_instances(self):
        """测试 get_vllm_config() 每次返回新实例（工厂模式，非单例）"""
        config1 = get_vllm_config()
        config2 = get_vllm_config()
        assert isinstance(config1, VLLMConfig)
        assert isinstance(config2, VLLMConfig)
        assert config1 is not config2  # factory, not singleton


class TestVLLMClient:
    """VLLMClient 单元测试"""

    def _make_client(self):
        """创建带 mock client 的 VLLMClient"""
        with patch.dict(os.environ, {
            "VLLM_BASE_URL": "http://test:8001/v1",
            "VLLM_MODEL": "test-model",
            "VLLM_API_KEY": "empty",
        }, clear=False):
            return VLLMClient()

    @patch("ai_service.clients.vllm_client.AsyncOpenAI")
    def test_init_with_default_config(self, mock_openai):
        """测试使用默认配置初始化"""
        for key in ["VLLM_BASE_URL", "VLLM_MODEL", "VLLM_API_KEY"]:
            if key in os.environ:
                del os.environ[key]
        client = VLLMClient()
        mock_openai.assert_called_once()
        call_kwargs = mock_openai.call_args[1]
        assert call_kwargs["base_url"] == "http://localhost:8001/v1"
        assert call_kwargs["api_key"] == "empty"
        assert client.config is not None

    @patch("ai_service.clients.vllm_client.AsyncOpenAI")
    def test_init_with_custom_config(self, mock_openai):
        """测试使用自定义配置初始化"""
        config = VLLMConfig()
        config._base_url = "http://custom:9000/v1"
        config._model = "custom-model"
        config._api_key = "custom-key"
        client = VLLMClient(config=config)
        assert client.config.base_url == "http://custom:9000/v1"
        assert client.config.model == "custom-model"

    @pytest.mark.asyncio
    async def test_generate_success(self):
        """测试 generate 方法成功返回"""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(text="Hello, world!")]
        mock_response.usage = MagicMock(
            prompt_tokens=10, completion_tokens=5
        )
        mock_response.usage.model_dump.return_value = {
            "prompt_tokens": 10, "completion_tokens": 5
        }

        with patch.dict(os.environ, {
            "VLLM_BASE_URL": "http://test:8001/v1",
            "VLLM_MODEL": "test-model",
            "VLLM_API_KEY": "empty",
        }, clear=False):
            client = VLLMClient()
            client._client.completions.create = AsyncMock(return_value=mock_response)

            result = await client.generate("Say hello")
            assert result == "Hello, world!"
            client._client.completions.create.assert_awaited_once()
            call_kwargs = client._client.completions.create.call_args[1]
            assert call_kwargs["model"] == "test-model"
            assert call_kwargs["prompt"] == "Say hello"
            assert call_kwargs["max_tokens"] == 2048
            assert call_kwargs["temperature"] == 0.7

    @pytest.mark.asyncio
    async def test_generate_with_overrides(self):
        """测试 generate 方法参数覆盖"""
        mock_response = MagicMock()
        mock_response.choices = [MagicMock(text="Short answer")]
        mock_response.usage = None

        with patch.dict(os.environ, {
            "VLLM_BASE_URL": "http://test:8001/v1",
            "VLLM_MODEL": "test-model",
            "VLLM_API_KEY": "empty",
        }, clear=False):
            client = VLLMClient()
            client._client.completions.create = AsyncMock(return_value=mock_response)

            result = await client.generate(
                "Quick answer", max_tokens=50, temperature=0.1, top_p=0.9
            )
            assert result == "Short answer"
            call_kwargs = client._client.completions.create.call_args[1]
            assert call_kwargs["max_tokens"] == 50
            assert call_kwargs["temperature"] == 0.1
            assert call_kwargs["top_p"] == 0.9

    @pytest.mark.asyncio
    async def test_generate_error_records_metrics(self):
        """测试 generate 失败时记录 error 指标"""
        with patch.dict(os.environ, {
            "VLLM_BASE_URL": "http://test:8001/v1",
            "VLLM_MODEL": "test-model",
            "VLLM_API_KEY": "empty",
        }, clear=False):
            client = VLLMClient()
            client._client.completions.create = AsyncMock(
                side_effect=Exception("Connection refused")
            )

            # Spy on _record_metrics
            recorded_metrics = []
            original_record = client._record_metrics

            def spy_record(model, status, usage=None):
                recorded_metrics.append((model, status, usage))
                original_record(model, status, usage)

            client._record_metrics = spy_record

            with pytest.raises(Exception, match="Connection refused"):
                await client.generate("fail")

            # Verify error metrics were recorded
            assert len(recorded_metrics) == 1
            assert recorded_metrics[0][0] == "test-model"
            assert recorded_metrics[0][1] == "error"

    @pytest.mark.asyncio
    async def test_generate_stream_yields_chunks(self):
        """测试 generate_stream 逐块返回文本"""

        async def mock_stream():
            chunk1 = MagicMock()
            chunk1.choices = [MagicMock(text="Hello")]
            chunk1.usage = MagicMock(prompt_tokens=5, completion_tokens=2)
            chunk2 = MagicMock()
            chunk2.choices = [MagicMock(text=", ")]
            chunk2.usage = None
            chunk3 = MagicMock()
            chunk3.choices = [MagicMock(text="world!")]
            chunk3.usage = MagicMock(prompt_tokens=5, completion_tokens=8)
            for c in [chunk1, chunk2, chunk3]:
                yield c

        with patch.dict(os.environ, {
            "VLLM_BASE_URL": "http://test:8001/v1",
            "VLLM_MODEL": "test-model",
            "VLLM_API_KEY": "empty",
        }, clear=False):
            client = VLLMClient()
            client._client.completions.create = AsyncMock(return_value=mock_stream())

            chunks = []
            async for chunk in client.generate_stream("Say hello"):
                chunks.append(chunk)

            assert chunks == ["Hello", ", ", "world!"]

    @pytest.mark.asyncio
    async def test_generate_stream_sets_stream_param(self):
        """测试 generate_stream 设置 stream=True"""
        async def empty_stream():
            return
            yield

        with patch.dict(os.environ, {
            "VLLM_BASE_URL": "http://test:8001/v1",
            "VLLM_MODEL": "test-model",
            "VLLM_API_KEY": "empty",
        }, clear=False):
            client = VLLMClient()
            client._client.completions.create = AsyncMock(return_value=empty_stream())

            async for _ in client.generate_stream("test"):
                pass

            call_kwargs = client._client.completions.create.call_args[1]
            assert call_kwargs["stream"] is True

    @pytest.mark.asyncio
    async def test_generate_stream_error(self):
        """测试 generate_stream 失败时抛出异常"""
        with patch.dict(os.environ, {
            "VLLM_BASE_URL": "http://test:8001/v1",
            "VLLM_MODEL": "test-model",
            "VLLM_API_KEY": "empty",
        }, clear=False):
            client = VLLMClient()
            client._client.completions.create = AsyncMock(
                side_effect=Exception("Stream error")
            )

            with pytest.raises(Exception, match="Stream error"):
                async for _ in client.generate_stream("fail"):
                    pass

    @pytest.mark.asyncio
    async def test_close(self):
        """测试 close 方法关闭连接"""
        with patch.dict(os.environ, {
            "VLLM_BASE_URL": "http://test:8001/v1",
            "VLLM_MODEL": "test-model",
            "VLLM_API_KEY": "empty",
        }, clear=False):
            client = VLLMClient()
            client._client.close = AsyncMock()
            await client.close()
            client._client.close.assert_awaited_once()
