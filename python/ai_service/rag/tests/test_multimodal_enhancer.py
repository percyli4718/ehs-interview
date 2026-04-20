"""Tests for MultimodalEnhancer — converts MultimodalContext to structured query params."""
import pytest

from ai_service.rag.multimodal_enhancer import MultimodalEnhancedQuery, MultimodalEnhancer
from ai_service.multimodal.image_captioner import MultimodalContext


class TestMultimodalEnhancer:
    def test_empty_context(self):
        """Empty context: enhance returns original query only."""
        ctx = MultimodalContext(
            objects=[],
            actions=[],
            hazards=[],
            timestamp="2026-04-20T10:00:00",
            source_type="image",
            summary="",
        )
        result = MultimodalEnhancer.enhance("消防安全检查", ctx)
        assert isinstance(result, MultimodalEnhancedQuery)
        assert result.neo4j_hazards_zh == []
        assert result.es_user_query == "消防安全检查"
        assert result.es_hazard_terms_zh == []
        assert result.es_object_terms_zh == []
        assert result.milvus_enhanced_query == "消防安全检查"

    def test_full_context(self):
        """Full hazard + objects context."""
        ctx = MultimodalContext(
            objects=["fire extinguisher", "smoke", "alarm"],
            actions=["evacuating", "sounding"],
            hazards=["fire", "smoke"],
            timestamp="2026-04-20T10:00:00",
            source_type="image",
            summary="检测到火灾紧急情况，有烟雾和警报",
        )
        result = MultimodalEnhancer.enhance("Warehouse B incident", ctx)
        assert "火灾" in result.neo4j_hazards_zh
        assert "烟雾" in result.neo4j_hazards_zh
        # 中文翻译后的关键词
        assert "火灾" in result.es_hazard_terms_zh
        assert "烟雾" in result.es_hazard_terms_zh
        assert "灭火器" in result.es_object_terms_zh
        # Milvus 使用中文摘要
        assert "火灾" in result.milvus_enhanced_query

    def test_dedup_hazards(self):
        """Hazards are deduplicated while preserving order."""
        ctx = MultimodalContext(
            objects=["fire"],
            actions=[],
            hazards=["fire", "fire", "smoke"],
            timestamp="2026-04-20T10:00:00",
            source_type="image",
            summary="fire and smoke",
        )
        result = MultimodalEnhancer.enhance("test", ctx)
        assert len(result.neo4j_hazards_zh) == len(set(result.neo4j_hazards_zh))
        assert result.neo4j_hazards_zh == ["火灾", "烟雾"]
