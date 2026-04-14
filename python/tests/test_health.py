"""
健康检查模块测试
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestHealthCheck:
    """健康检查测试"""

    @pytest.mark.asyncio
    async def test_health_check_all_healthy(self):
        """测试所有服务健康"""
        with patch('ai_service.health.check_elasticsearch', new_callable=AsyncMock, return_value=True), \
             patch('ai_service.health.check_milvus', new_callable=AsyncMock, return_value=True), \
             patch('ai_service.health.check_neo4j', new_callable=AsyncMock, return_value=True):

            from ai_service.health import health_check

            result = await health_check()

            assert result["status"] == "healthy"
            assert result["version"] == "0.1.0"
            assert result["services"]["elasticsearch"] is True
            assert result["services"]["milvus"] is True
            assert result["services"]["neo4j"] is True

    @pytest.mark.asyncio
    async def test_health_check_degraded(self):
        """测试降级状态"""
        with patch('ai_service.health.check_elasticsearch', new_callable=AsyncMock, return_value=True), \
             patch('ai_service.health.check_milvus', new_callable=AsyncMock, return_value=False), \
             patch('ai_service.health.check_neo4j', new_callable=AsyncMock, return_value=True):

            from ai_service.health import health_check

            result = await health_check()

            assert result["status"] == "degraded"
            assert result["services"]["milvus"] is False

    @pytest.mark.asyncio
    async def test_health_check_all_unhealthy(self):
        """测试所有服务不健康"""
        with patch('ai_service.health.check_elasticsearch', new_callable=AsyncMock, return_value=False), \
             patch('ai_service.health.check_milvus', new_callable=AsyncMock, return_value=False), \
             patch('ai_service.health.check_neo4j', new_callable=AsyncMock, return_value=False):

            from ai_service.health import health_check

            result = await health_check()

            assert result["status"] == "degraded"
            assert all(v is False for v in result["services"].values())


class TestCheckElasticsearch:
    """Elasticsearch 检查测试"""

    @pytest.mark.asyncio
    async def test_check_elasticsearch_success(self):
        """测试 ES 检查成功"""
        mock_es = AsyncMock()
        mock_es.ping = AsyncMock(return_value=True)
        mock_es.close = AsyncMock()

        # mock 内部导入
        with patch('elasticsearch.AsyncElasticsearch', return_value=mock_es):
            from ai_service.health import check_elasticsearch

            result = await check_elasticsearch()
            assert result is True

    @pytest.mark.asyncio
    async def test_check_elasticsearch_failure(self):
        """测试 ES 检查失败"""
        with patch('elasticsearch.AsyncElasticsearch', side_effect=ConnectionError("Connection failed")):
            from ai_service.health import check_elasticsearch

            result = await check_elasticsearch()
            assert result is False


class TestCheckMilvus:
    """Milvus 检查测试"""

    @pytest.mark.asyncio
    async def test_check_milvus_success(self):
        """测试 Milvus 检查成功"""
        mock_client = MagicMock()
        mock_client.list_collections = MagicMock(return_value=[])
        mock_client.close = MagicMock()

        with patch('pymilvus.MilvusClient', return_value=mock_client):
            # Milvus 使用同步客户端
            with patch('asyncio.get_event_loop') as mock_loop:
                mock_executor = AsyncMock(return_value=[])
                mock_loop.return_value.run_in_executor = mock_executor

                from ai_service.health import check_milvus

                result = await check_milvus()
                assert result is True

    @pytest.mark.asyncio
    async def test_check_milvus_failure(self):
        """测试 Milvus 检查失败"""
        with patch('pymilvus.MilvusClient', side_effect=ConnectionError("Connection failed")):
            from ai_service.health import check_milvus

            result = await check_milvus()
            assert result is False


class TestCheckNeo4j:
    """Neo4j 检查测试"""

    @pytest.mark.asyncio
    async def test_check_neo4j_success(self):
        """测试 Neo4j 检查成功"""
        mock_driver = AsyncMock()
        mock_driver.verify_connectivity = AsyncMock(return_value=None)
        mock_driver.close = AsyncMock()

        with patch('neo4j.AsyncGraphDatabase.driver', return_value=mock_driver):
            from ai_service.health import check_neo4j

            result = await check_neo4j()
            assert result is True

    @pytest.mark.asyncio
    async def test_check_neo4j_failure(self):
        """测试 Neo4j 检查失败"""
        with patch('neo4j.AsyncGraphDatabase.driver', side_effect=ConnectionError("Connection failed")):
            from ai_service.health import check_neo4j

            result = await check_neo4j()
            assert result is False
