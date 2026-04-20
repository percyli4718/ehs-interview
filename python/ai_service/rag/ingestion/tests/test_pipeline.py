"""Tests for Ingestion Pipeline — chunking, NER, relations, resolution, pipeline."""
import pytest

from ai_service.rag.ingestion.pipeline import (
    Chunker,
    DocumentChunk,
    Embedder,
    EntityResolver,
    ExtractedEntity,
    ExtractedRelation,
    IngestionPipeline,
    IngestionResult,
    NERExtractor,
    RelationExtractor,
)
from ai_service.rag.ontology.ehs_ontology import EntityClass, RelationshipType


class TestChunker:
    def test_basic_split(self):
        """Text longer than chunk_size produces multiple chunks."""
        chunker = Chunker(chunk_size=50, chunk_overlap=10)
        text = "A" * 200
        chunks = chunker.split(text, "doc-001")
        assert len(chunks) > 1
        assert all(c.doc_id == "doc-001" for c in chunks)

    def test_short_text_single_chunk(self):
        """Text shorter than chunk_size produces single chunk."""
        chunker = Chunker(chunk_size=512, chunk_overlap=128)
        text = "这是一段很短的文本"
        chunks = chunker.split(text, "doc-002")
        assert len(chunks) == 1

    def test_chunk_index_incremental(self):
        """Chunk indices start from 0 and increment."""
        chunker = Chunker(chunk_size=50, chunk_overlap=0)
        text = "A" * 150
        chunks = chunker.split(text, "doc-003")
        assert [c.chunk_index for c in chunks] == [0, 1, 2]


class TestNERExtractor:
    def test_extract_known_keywords(self):
        """Spark NLP Mock extracts known hazard keywords."""
        extractor = NERExtractor()
        chunk = DocumentChunk(doc_id="d1", chunk_index=0, content="A栋发生火灾，配备灭火器")
        # Run sync extract method
        entities = extractor._spark_nlp_extract(chunk.content)
        hazard_entities = [e for e in entities if e.entity_type == EntityClass.HAZARD]
        assert len(hazard_entities) >= 1
        assert any(e.text == "火灾" for e in hazard_entities)

    def test_extract_equipment_keywords(self):
        """Spark NLP Mock extracts equipment keywords."""
        extractor = NERExtractor()
        entities = extractor._spark_nlp_extract("仓库配备灭火器和烟感器")
        equipment = [e for e in entities if e.entity_type == EntityClass.EQUIPMENT]
        assert len(equipment) >= 1


class TestEntityResolver:
    def test_dedup_similar_entities(self):
        """Similar entities are merged into one cluster."""
        resolver = EntityResolver()
        entities = [
            ExtractedEntity(text="A栋", entity_type=EntityClass.LOCATION),
            ExtractedEntity(text="A栋仓库", entity_type=EntityClass.LOCATION),
            ExtractedEntity(text="火灾", entity_type=EntityClass.HAZARD),
        ]
        clusters = resolver.resolve(entities)
        # A栋 and A栋仓库 should be in the same cluster
        assert len(clusters) <= 2  # At most 2 clusters (location + hazard)

    def test_different_types_not_merged(self):
        """Entities of different types are never merged."""
        resolver = EntityResolver()
        entities = [
            ExtractedEntity(text="火灾", entity_type=EntityClass.HAZARD),
            ExtractedEntity(text="灭火器", entity_type=EntityClass.EQUIPMENT),
        ]
        clusters = resolver.resolve(entities)
        assert len(clusters) == 2


class TestValidateRelation:
    def test_valid_has_risk(self):
        """Location → HAS_RISK → Hazard is valid."""
        from ai_service.rag.ontology.ehs_ontology import validate_relation
        valid, error = validate_relation(
            EntityClass.LOCATION,
            RelationshipType.HAS_RISK,
            EntityClass.HAZARD,
        )
        assert valid is True


class TestIngestionPipeline:
    def test_ingest_mock_document(self):
        """Pipeline runs with mock parser and returns result."""
        pipeline = IngestionPipeline()
        result = pipeline.ingest_sync("test_doc.pdf")
        assert isinstance(result, IngestionResult)
        assert result.chunks_count > 0
        assert result.entities_count > 0
        assert result.vectors_written > 0
        assert result.duration_ms > 0


class TestEmbedder:
    def test_embed_returns_correct_shape(self):
        """Embedder returns 1024-dim vectors."""
        embedder = Embedder()
        vectors = embedder.embed_sync(["测试文本", "另一段文本"])
        assert len(vectors) == 2
        assert len(vectors[0]) == 1024
        assert all(isinstance(v, float) for v in vectors[0])
