"""
vLLM 健康检查
"""
from typing import Dict, Any

from ..clients.vllm_client import VLLMClient


async def vllm_health_check() -> Dict[str, Any]:
    """检查 vLLM 服务是否可达"""
    try:
        client = VLLMClient()
        await client.generate("health check", max_tokens=1, temperature=0)
        await client.close()
        return {"status": "healthy", "service": "vllm"}
    except Exception as e:
        return {"status": "unhealthy", "service": "vllm", "error": str(e)}
