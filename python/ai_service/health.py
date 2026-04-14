"""
健康检查模块
检查各依赖服务的健康状态
"""
import asyncio
from typing import Dict, Any


async def check_elasticsearch() -> bool:
    """检查 Elasticsearch 连接"""
    try:
        from elasticsearch import AsyncElasticsearch
        from ai_service.config import es_config

        es = AsyncElasticsearch(es_config.url)
        try:
            await es.ping()
            return True
        finally:
            await es.close()
    except Exception:
        return False


async def check_milvus() -> bool:
    """检查 Milvus 连接"""
    try:
        from pymilvus import MilvusClient
        from ai_service.config import milvus_config

        client = MilvusClient(milvus_config.uri)
        try:
            # 尝试列出集合
            await asyncio.get_event_loop().run_in_executor(
                None, lambda: client.list_collections()
            )
            return True
        finally:
            client.close()
    except Exception:
        return False


async def check_neo4j() -> bool:
    """检查 Neo4j 连接"""
    try:
        from neo4j import AsyncGraphDatabase
        from ai_service.config import neo4j_config

        driver = AsyncGraphDatabase.driver(
            neo4j_config.uri,
            auth=(neo4j_config.user, neo4j_config.password)
        )
        try:
            await driver.verify_connectivity()
            return True
        finally:
            await driver.close()
    except Exception:
        return False


async def health_check() -> Dict[str, Any]:
    """
    执行健康检查

    Returns:
        包含各服务健康状态的字典
    """
    services = {
        "elasticsearch": False,
        "milvus": False,
        "neo4j": False,
    }

    # 并发检查所有服务
    results = await asyncio.gather(
        check_elasticsearch(),
        check_milvus(),
        check_neo4j(),
        return_exceptions=True
    )

    services["elasticsearch"] = results[0] is True
    services["milvus"] = results[1] is True
    services["neo4j"] = results[2] is True

    all_healthy = all(services.values())

    return {
        "status": "healthy" if all_healthy else "degraded",
        "version": "0.1.0",
        "services": services,
    }
