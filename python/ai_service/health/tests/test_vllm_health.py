"""Tests for vLLM health check."""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from ai_service.health.vllm_health import vllm_health_check


@pytest.mark.asyncio
async def test_vllm_healthy():
    """vLLM returns healthy when generate succeeds."""
    with patch("ai_service.health.vllm_health.VLLMClient") as MockClient:
        mock_client = MagicMock()
        mock_client.generate = AsyncMock(return_value="ok")
        mock_client.close = AsyncMock()
        MockClient.return_value = mock_client

        result = await vllm_health_check()

        assert result["status"] == "healthy"
        assert result["service"] == "vllm"
        mock_client.generate.assert_awaited_once()
        mock_client.close.assert_awaited_once()


@pytest.mark.asyncio
async def test_vllm_unhealthy_on_error():
    """vLLM returns unhealthy when generate raises an exception."""
    with patch("ai_service.health.vllm_health.VLLMClient") as MockClient:
        mock_client = MagicMock()
        mock_client.generate = AsyncMock(side_effect=ConnectionError("refused"))
        mock_client.close = AsyncMock()
        MockClient.return_value = mock_client

        result = await vllm_health_check()

        assert result["status"] == "unhealthy"
        assert result["service"] == "vllm"
        assert "refused" in result["error"]


@pytest.mark.asyncio
async def test_vllm_unhealthy_timeout():
    """vLLM returns unhealthy on timeout."""
    with patch("ai_service.health.vllm_health.VLLMClient") as MockClient:
        mock_client = MagicMock()
        mock_client.generate = AsyncMock(side_effect=TimeoutError("timed out"))
        MockClient.return_value = mock_client

        result = await vllm_health_check()

        assert result["status"] == "unhealthy"
        assert "timed out" in result["error"]
