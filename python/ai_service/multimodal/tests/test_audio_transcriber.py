"""Tests for AudioTranscriber — voice-to-MultimodalContext conversion."""
import pytest

from ai_service.multimodal.audio_transcriber import AudioTranscriber


class TestAudioTranscriberMock:
    def setup_method(self):
        self.transcriber = AudioTranscriber(use_mock=True)

    @pytest.mark.asyncio
    async def test_fire_keyword(self):
        ctx = await self.transcriber.transcribe("fire_alert.wav")
        assert ctx.hazards != []
        assert ctx.source_type == "audio"

    @pytest.mark.asyncio
    async def test_chemical_keyword(self):
        ctx = await self.transcriber.transcribe("chemical_leak.wav")
        assert "chemical" in " ".join(ctx.hazards).lower() or "leak" in " ".join(ctx.hazards).lower()

    @pytest.mark.asyncio
    async def test_no_keyword_match(self):
        ctx = await self.transcriber.transcribe("random_recording.wav")
        assert ctx.source_type == "audio"
