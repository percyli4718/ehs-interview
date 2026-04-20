"""
Multimodal GraphRAG 集成测试
验证从 MultimodalContext 到最终检索结果的完整流程
"""
import pytest

from ai_service.rag.multimodal_enhancer import MultimodalEnhancer
from ai_service.multimodal.image_captioner import MultimodalContext
from ai_service.multimodal.audio_transcriber import AudioTranscriber


class TestMultimodalFlow:
    def test_fire_scenario_enhancement(self):
        """火灾场景：hazard 驱动增强"""
        ctx = MultimodalContext(
            objects=["fire extinguisher", "smoke", "fire"],
            actions=["evacuating"],
            hazards=["fire", "smoke"],
            timestamp="2026-04-20T10:00:00",
            source_type="image",
            summary="Fire emergency detected",
        )
        enhanced = MultimodalEnhancer.enhance("Warehouse B incident", ctx)

        assert "fire" in enhanced.neo4j_hazards
        assert "smoke" in enhanced.neo4j_hazards
        assert "fire" in enhanced.es_hazard_terms
        assert "fire extinguisher" in enhanced.es_object_terms
        assert "Fire emergency detected" in enhanced.milvus_enhanced_query

    @pytest.mark.asyncio
    async def test_audio_transcription_scenario(self):
        """语音场景增强"""
        transcriber = AudioTranscriber(use_mock=True)
        ctx = await transcriber.transcribe("fire_alert.wav")
        assert ctx.source_type == "audio"
        assert ctx.hazards != []
        enhanced = MultimodalEnhancer.enhance("Emergency", ctx)
        assert len(enhanced.neo4j_hazards) > 0
        assert "fire" in enhanced.neo4j_hazards

    def test_combined_multimodal_context(self):
        """图像 + 语音合并场景"""
        image_ctx = MultimodalContext(
            objects=["smoke", "building"],
            actions=["spreading"],
            hazards=["smoke"],
            timestamp="2026-04-20T10:00:00",
            source_type="image",
            summary="Smoke detected in building",
        )
        audio_ctx = MultimodalContext(
            objects=["fire alarm"],
            actions=["sounding"],
            hazards=["fire"],
            timestamp="2026-04-20T10:01:00",
            source_type="audio",
            summary="Fire alarm triggered",
        )

        combined = MultimodalContext(
            objects=[o for ctx in [image_ctx, audio_ctx] for o in ctx.objects],
            actions=[a for ctx in [image_ctx, audio_ctx] for a in ctx.actions],
            hazards=[h for ctx in [image_ctx, audio_ctx] for h in ctx.hazards],
            timestamp=audio_ctx.timestamp,
            source_type="multi",
            summary=". ".join(ctx.summary for ctx in [image_ctx, audio_ctx]),
        )

        enhanced = MultimodalEnhancer.enhance("Incident report", combined)
        assert "smoke" in enhanced.neo4j_hazards
        assert "fire" in enhanced.neo4j_hazards
        assert "smoke" in enhanced.es_object_terms
        assert "building" in enhanced.es_object_terms
        assert "fire alarm" in enhanced.es_object_terms
