"""Tests for RRFusion.merge_with_multimodal_weights() — Neo4j score boost."""
import pytest

from ai_service.rag.retrievers.base import Document
from ai_service.rag.fusion.rrf_fusion import RRFusion


class TestRRFMultimodalWeights:
    def setup_method(self):
        self.fusion = RRFusion(k=60)

    def test_neo4j_boost(self):
        """Neo4j documents get ×2.0 weight boost."""
        es_docs = [
            Document(id="doc1", content="A", score=0.9, source="es"),
            Document(id="doc2", content="B", score=0.8, source="es"),
        ]
        neo4j_docs = [
            Document(id="doc1", content="A (graph)", score=1.0, source="neo4j"),
            Document(id="doc3", content="C (graph)", score=1.0, source="neo4j"),
        ]
        milvus_docs = [
            Document(id="doc4", content="D", score=0.7, source="milvus"),
        ]

        result = self.fusion.merge_with_multimodal_weights(
            [es_docs, neo4j_docs, milvus_docs],
            sources=["es", "neo4j", "milvus"],
            multimodal_boost=2.0,
        )

        # 5 fused IDs: es:doc1, es:doc2, neo4j:doc1, neo4j:doc3, milvus:doc4
        # (same doc_id with different sources = different fused IDs)
        assert len(result) == 5
        # neo4j:doc1 ranks first (RRF rank 1 × 2.0 boost > es:doc1 rank 1)
        assert result[0].id == "doc1"
        assert result[0].source == "neo4j"

    def test_empty_sources(self):
        """Without neo4j source, behaves like standard RRF."""
        es_docs = [Document(id="d1", content="A", score=1.0, source="es")]
        milvus_docs = [Document(id="d2", content="B", score=1.0, source="milvus")]

        result = self.fusion.merge_with_multimodal_weights(
            [es_docs, milvus_docs],
            sources=["es", "milvus"],
        )
        assert len(result) == 2

    def test_all_empty(self):
        """All empty sources return empty list."""
        result = self.fusion.merge_with_multimodal_weights(
            [[], [], []],
            sources=["es", "neo4j", "milvus"],
        )
        assert result == []

    def test_source_mismatch(self):
        """Source count mismatch falls back to standard merge."""
        docs = [Document(id="d1", content="A", score=1.0, source="es")]
        result = self.fusion.merge_with_multimodal_weights(
            [docs],
            sources=["es", "neo4j"],
        )
        assert len(result) == 1
