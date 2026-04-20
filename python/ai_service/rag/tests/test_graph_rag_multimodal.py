"""Tests for GraphRAGService.multimodal_retrieve()."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from ai_service.rag.graph_rag_service import GraphRAGService
from ai_service.rag.retrievers.base import Document
from ai_service.multimodal.image_captioner import MultimodalContext


class TestMultimodalRetrieve:
    @pytest.mark.asyncio
    async def test_multimodal_retrieve(self):
        """Multimodal retrieval with hazard context."""
        with patch("ai_service.rag.graph_rag_service.ESRetriever") as mock_es_cls, \
             patch("ai_service.rag.graph_rag_service.MilvusRetriever") as mock_milvus_cls, \
             patch("ai_service.rag.graph_rag_service.Neo4jRetriever") as mock_neo4j_cls, \
             patch("ai_service.rag.graph_rag_service.BGEReranker") as mock_reranker_cls:

            mock_es = AsyncMock()
            mock_es.search_with_boost = AsyncMock(return_value=[
                Document(id="d2", content="B", score=1.0, source="es")
            ])
            mock_es_cls.return_value = mock_es

            mock_milvus = AsyncMock()
            mock_milvus.search = AsyncMock(return_value=[
                Document(id="d3", content="C", score=1.0, source="milvus")
            ])
            mock_milvus_cls.return_value = mock_milvus

            mock_neo4j = AsyncMock()
            mock_neo4j.search = AsyncMock(return_value=[])
            mock_neo4j.search_hazards = AsyncMock(return_value=[
                Document(id="d4", content="D", score=1.0, source="neo4j")
            ])
            mock_neo4j_cls.return_value = mock_neo4j

            mock_reranker = MagicMock()
            mock_reranker.rerank_sync = MagicMock(return_value=[
                Document(id="d4", content="D", score=0.99, source="neo4j")
            ])
            mock_reranker_cls.return_value = mock_reranker

            service = GraphRAGService()

            ctx = MultimodalContext(
                objects=["fire extinguisher"],
                actions=["evacuating"],
                hazards=["fire"],
                timestamp="2026-04-20T10:00:00",
                source_type="image",
                summary="Fire detected",
            )

            docs = await service.multimodal_retrieve("Warehouse B", ctx, top_k=5)
            assert len(docs) >= 1

    @pytest.mark.asyncio
    async def test_multimodal_retrieve_no_hazards(self):
        """No hazards: Neo4j returns empty, other retrievers still work."""
        with patch("ai_service.rag.graph_rag_service.ESRetriever") as mock_es_cls, \
             patch("ai_service.rag.graph_rag_service.MilvusRetriever") as mock_milvus_cls, \
             patch("ai_service.rag.graph_rag_service.Neo4jRetriever") as mock_neo4j_cls, \
             patch("ai_service.rag.graph_rag_service.BGEReranker") as mock_reranker_cls:

            mock_es = AsyncMock()
            mock_es.search_with_boost = AsyncMock(return_value=[
                Document(id="d1", content="A", score=1.0, source="es")
            ])
            mock_es_cls.return_value = mock_es

            mock_milvus = AsyncMock()
            mock_milvus.search = AsyncMock(return_value=[
                Document(id="d2", content="B", score=1.0, source="milvus")
            ])
            mock_milvus_cls.return_value = mock_milvus

            mock_neo4j = AsyncMock()
            mock_neo4j.search = AsyncMock(return_value=[])
            mock_neo4j.search_hazards = AsyncMock(return_value=[])
            mock_neo4j_cls.return_value = mock_neo4j

            mock_reranker = MagicMock()
            mock_reranker.rerank_sync = MagicMock(return_value=[
                Document(id="d1", content="A", score=0.99, source="es")
            ])
            mock_reranker_cls.return_value = mock_reranker

            service = GraphRAGService()

            ctx = MultimodalContext(
                objects=[], actions=[], hazards=[],
                timestamp="2026-04-20T10:00:00",
                source_type="image",
                summary="No hazards",
            )

            docs = await service.multimodal_retrieve("safety check", ctx)
            assert len(docs) >= 1
