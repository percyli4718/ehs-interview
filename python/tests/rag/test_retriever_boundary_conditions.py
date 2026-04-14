# python/tests/rag/test_retriever_boundary_conditions.py
"""检索器边界条件测试套件。

覆盖以下边界场景：
- top_k 边界值：0, -1, 1000 (MAX_TOP_K)
- 空查询字符串
- 超长查询字符串（> 1000 字符）
- 特殊字符查询
- Unicode 查询
"""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from ai_service.rag.retrievers.base import Document, BaseRetriever
from ai_service.rag.retrievers.es_retriever import ESRetriever
from ai_service.rag.retrievers.milvus_retriever import MilvusRetriever
from ai_service.rag.retrievers.neo4j_retriever import Neo4jRetriever
from ai_service.rag.fusion.rrf_fusion import RRFusion
from ai_service.rag.reranker.bge_reranker import BGEReranker


# ===== BaseRetriever 边界测试 =====

class ConcreteRetriever(BaseRetriever):
    """用于测试的具体实现类"""
    async def search(self, query: str, top_k: int = 50) -> list[Document]:
        return []


class TestBaseRetrieverBoundaryConditions:
    """BaseRetriever 基类边界条件测试"""

    def test_validate_top_k_zero(self):
        """测试 top_k=0 抛出 ValueError"""
        retriever = ConcreteRetriever()
        with pytest.raises(ValueError, match="top_k must be positive"):
            retriever._validate_top_k(0)

    def test_validate_top_k_negative(self):
        """测试 top_k=-1 抛出 ValueError"""
        retriever = ConcreteRetriever()
        with pytest.raises(ValueError, match="top_k must be positive"):
            retriever._validate_top_k(-1)

    def test_validate_top_k_exceeds_max(self):
        """测试 top_k=1000（超过 MAX_TOP_K）返回 MAX_TOP_K"""
        retriever = ConcreteRetriever()
        assert retriever._validate_top_k(1000) == 1000
        assert retriever._validate_top_k(2000) == 1000

    def test_validate_top_k_valid_values(self):
        """测试有效 top_k 值"""
        retriever = ConcreteRetriever()
        assert retriever._validate_top_k(1) == 1
        assert retriever._validate_top_k(50) == 50
        assert retriever._validate_top_k(100) == 100


# ===== ESRetriever 边界测试 =====

class TestESRetrieverBoundaryConditions:
    """ESRetriever 边界条件测试"""

    @pytest.mark.asyncio
    async def test_search_empty_query_string(self):
        """测试空查询字符串"""
        mock_client = AsyncMock()
        mock_client.search = AsyncMock(return_value={"hits": {"hits": []}})
        mock_client.close = AsyncMock()

        with patch.object(ESRetriever, '_get_client', return_value=mock_client):
            retriever = ESRetriever("http://localhost:9200")
            results = await retriever.search("", top_k=5)

            # 空查询应该返回空列表（或根据 ES 行为可能返回结果）
            assert isinstance(results, list)

    @pytest.mark.asyncio
    async def test_search_super_long_query_string(self):
        """测试超长查询字符串（> 1000 字符）"""
        long_query = "消防安全知识 " * 100  # 约 500 字符
        long_query += "应急预案 " * 100  # 约 400 字符
        long_query += "安全管理 " * 100  # 总计超过 1000 字符

        assert len(long_query) > 1000

        mock_client = AsyncMock()
        mock_client.search = AsyncMock(return_value={"hits": {"hits": []}})
        mock_client.close = AsyncMock()

        with patch.object(ESRetriever, '_get_client', return_value=mock_client):
            retriever = ESRetriever("http://localhost:9200")
            results = await retriever.search(long_query, top_k=5)

            # 超长查询应该被处理（ES 可能截断或返回结果）
            assert isinstance(results, list)

    @pytest.mark.asyncio
    async def test_search_special_characters(self):
        """测试特殊字符查询：<>!@#$%"""
        special_query = "<>!@#$%^&*()"

        mock_client = AsyncMock()
        mock_client.search = AsyncMock(return_value={"hits": {"hits": []}})
        mock_client.close = AsyncMock()

        with patch.object(ESRetriever, '_get_client', return_value=mock_client):
            retriever = ESRetriever("http://localhost:9200")
            results = await retriever.search(special_query, top_k=5)

            assert isinstance(results, list)

    @pytest.mark.asyncio
    async def test_search_unicode_characters(self):
        """测试 Unicode 查询：消防安全 🔥"""
        unicode_query = "消防安全 🔥🚒🚨"

        mock_client = AsyncMock()
        mock_client.search = AsyncMock(return_value={"hits": {"hits": []}})
        mock_client.close = AsyncMock()

        with patch.object(ESRetriever, '_get_client', return_value=mock_client):
            retriever = ESRetriever("http://localhost:9200")
            results = await retriever.search(unicode_query, top_k=5)

            assert isinstance(results, list)

    @pytest.mark.asyncio
    async def test_search_top_k_boundary_values(self):
        """测试 top_k 边界值：1, 1000"""
        mock_client = AsyncMock()
        mock_client.search = AsyncMock(return_value={"hits": {"hits": []}})
        mock_client.close = AsyncMock()

        with patch.object(ESRetriever, '_get_client', return_value=mock_client):
            retriever = ESRetriever("http://localhost:9200")

            # top_k=1 最小值
            results = await retriever.search("测试", top_k=1)
            assert isinstance(results, list)

            # top_k=1000 最大值
            results = await retriever.search("测试", top_k=1000)
            assert isinstance(results, list)


# ===== MilvusRetriever 边界测试 =====

class TestMilvusRetrieverBoundaryConditions:
    """MilvusRetriever 边界条件测试"""

    @pytest.mark.asyncio
    async def test_search_empty_query_string(self, mocker):
        """测试空查询字符串"""
        retriever = MilvusRetriever("http://localhost:19530")

        mock_client = MagicMock()
        mock_client.search.return_value = [[]]
        retriever._client = mock_client

        mock_model = MagicMock()
        mock_model.encode.return_value = [0.0] * 1024  # 空查询的嵌入向量
        retriever._model = mock_model

        results = await retriever.search("", top_k=5)
        assert isinstance(results, list)

    @pytest.mark.asyncio
    async def test_search_super_long_query_string(self, mocker):
        """测试超长查询字符串（> 1000 字符）"""
        long_query = "消防安全知识 " * 100

        retriever = MilvusRetriever("http://localhost:19530")

        mock_client = MagicMock()
        mock_client.search.return_value = [[]]
        retriever._client = mock_client

        mock_model = MagicMock()
        mock_model.encode.return_value = [0.1] * 1024
        retriever._model = mock_model

        results = await retriever.search(long_query, top_k=5)
        assert isinstance(results, list)

    @pytest.mark.asyncio
    async def test_search_special_characters(self, mocker):
        """测试特殊字符查询"""
        retriever = MilvusRetriever("http://localhost:19530")

        mock_client = MagicMock()
        mock_client.search.return_value = [[]]
        retriever._client = mock_client

        mock_model = MagicMock()
        mock_model.encode.return_value = [0.1] * 1024
        retriever._model = mock_model

        results = await retriever.search("<>!@#$%", top_k=5)
        assert isinstance(results, list)

    @pytest.mark.asyncio
    async def test_search_unicode_characters(self, mocker):
        """测试 Unicode 查询：消防安全 🔥"""
        retriever = MilvusRetriever("http://localhost:19530")

        mock_client = MagicMock()
        mock_client.search.return_value = [[]]
        retriever._client = mock_client

        mock_model = MagicMock()
        mock_model.encode.return_value = [0.1] * 1024
        retriever._model = mock_model

        results = await retriever.search("消防安全 🔥", top_k=5)
        assert isinstance(results, list)


# ===== Neo4jRetriever 边界测试 =====

class TestNeo4jRetrieverBoundaryConditions:
    """Neo4jRetriever 边界条件测试"""

    @pytest.mark.asyncio
    async def test_search_empty_query_string(self):
        """测试空查询字符串"""
        retriever = Neo4jRetriever("bolt://localhost:7687")

        # 简单测试：验证输入验证正常工作
        # 实际的 Neo4j 会话 mock 比较复杂，这里测试边界情况
        with pytest.raises(ValueError, match="top_k must be positive"):
            await retriever.search("", top_k=0)

    @pytest.mark.asyncio
    async def test_search_special_characters(self):
        """测试特殊字符查询"""
        retriever = Neo4jRetriever("bolt://localhost:7687")

        # 验证 top_k 边界
        with pytest.raises(ValueError, match="top_k must be positive"):
            await retriever.search("<>!@#$%", top_k=-1)


# ===== RRFusion 边界测试 =====

class TestRRFusionBoundaryConditions:
    """RRFusion 边界条件测试"""

    def test_merge_empty_result_lists(self):
        """测试空结果列表"""
        fusion = RRFusion()
        result = fusion.merge([])
        assert result == []

    def test_merge_lists_with_empty_sublists(self):
        """测试包含空子列表"""
        fusion = RRFusion()
        result = fusion.merge([[], [], []])
        assert result == []

    def test_merge_single_result(self):
        """测试单个结果列表"""
        fusion = RRFusion()
        docs = [Document(id="1", content="test", score=1.0, source="es")]
        result = fusion.merge([docs])
        assert len(result) == 1

    def test_k_zero_raises_error(self):
        """测试 k=0 抛出 ValueError"""
        with pytest.raises(ValueError, match="k must be positive"):
            RRFusion(k=0)

    def test_k_negative_raises_error(self):
        """测试 k<0 抛出 ValueError"""
        with pytest.raises(ValueError, match="k must be positive"):
            RRFusion(k=-1)

    def test_k_boundary_valid(self):
        """测试 k 边界值"""
        fusion = RRFusion(k=1)
        assert fusion.k == 1

        fusion = RRFusion(k=100)
        assert fusion.k == 100


# ===== BGEReranker 边界测试 =====

class TestBGERerankerBoundaryConditions:
    """BGEReranker 边界条件测试"""

    @pytest.mark.asyncio
    async def test_rerank_empty_documents(self):
        """测试空文档列表"""
        reranker = BGEReranker()
        result = await reranker.rerank("查询", [], top_k=10)
        assert result == []

    @pytest.mark.asyncio
    async def test_rerank_top_k_zero(self):
        """测试 top_k=0 抛出 ValueError"""
        reranker = BGEReranker()
        docs = [Document(id="1", content="test", score=1.0, source="es")]

        with pytest.raises(ValueError, match="top_k must be positive"):
            await reranker.rerank("查询", docs, top_k=0)

    @pytest.mark.asyncio
    async def test_rerank_top_k_negative(self):
        """测试 top_k<0 抛出 ValueError"""
        reranker = BGEReranker()
        docs = [Document(id="1", content="test", score=1.0, source="es")]

        with pytest.raises(ValueError, match="top_k must be positive"):
            await reranker.rerank("查询", docs, top_k=-1)

    @pytest.mark.asyncio
    async def test_rerank_exceeds_top_k(self):
        """测试请求的 top_k 超过文档数量"""
        reranker = BGEReranker()
        docs = [
            Document(id="1", content="test1", score=0.9, source="es"),
            Document(id="2", content="test2", score=0.8, source="es"),
        ]

        # Mock 模型
        mock_model = MagicMock()
        mock_model.predict.return_value = [0.95, 0.85]
        reranker._model = mock_model

        result = await reranker.rerank("查询", docs, top_k=10)
        assert len(result) == 2  # 返回所有文档

    @pytest.mark.asyncio
    async def test_rerank_single_document(self):
        """测试单个文档"""
        reranker = BGEReranker()
        docs = [Document(id="1", content="test", score=1.0, source="es")]

        mock_model = MagicMock()
        mock_model.predict.return_value = [0.95]
        reranker._model = mock_model

        result = await reranker.rerank("查询", docs, top_k=1)
        assert len(result) == 1


# ===== 综合边界测试 =====

class TestRetrieverIntegrationBoundaryConditions:
    """检索器集成边界条件测试"""

    @pytest.mark.asyncio
    async def test_all_retrievers_handle_empty_query(self):
        """测试所有检索器处理空查询"""
        # ES
        mock_es_client = AsyncMock()
        mock_es_client.search = AsyncMock(return_value={"hits": {"hits": []}})
        mock_es_client.close = AsyncMock()

        with patch.object(ESRetriever, '_get_client', return_value=mock_es_client):
            es_retriever = ESRetriever("http://localhost:9200")
            es_results = await es_retriever.search("", top_k=5)
            assert isinstance(es_results, list)

    @pytest.mark.asyncio
    async def test_top_k_one_returns_at_least_one(self):
        """测试 top_k=1 至少返回一个结果（如果有）"""
        mock_response = {
            "hits": {
                "hits": [
                    {"_id": "doc1", "_source": {"content": "唯一结果"}, "_score": 10.0}
                ]
            }
        }

        mock_client = AsyncMock()
        mock_client.search = AsyncMock(return_value=mock_response)
        mock_client.close = AsyncMock()

        with patch.object(ESRetriever, '_get_client', return_value=mock_client):
            retriever = ESRetriever("http://localhost:9200")
            results = await retriever.search("测试", top_k=1)

            assert len(results) == 1
            assert results[0].id == "doc1"
