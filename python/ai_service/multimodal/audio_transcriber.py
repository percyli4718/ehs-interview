"""
AudioTranscriber — voice-to-MultimodalContext conversion.

Supports two modes:
1. Mock mode: matches audio filename keywords to preset EHS scenarios
2. VLM mode: calls Whisper or Qwen-Audio (reserved)
"""
import copy
import logging
import os
from datetime import datetime
from typing import Optional

from .image_captioner import MultimodalContext

logger = logging.getLogger(__name__)

_AUDIO_SCENARIOS = {
    "fire": {
        "objects": ["fire alarm", "smoke", "emergency broadcast"],
        "actions": ["evacuating", "alarm sounding"],
        "hazards": ["fire", "smoke", "panic"],
        "summary": "Fire alarm triggered. Emergency evacuation announced via voice.",
    },
    "chemical": {
        "objects": ["chemical drum", "leak", "warning sign"],
        "actions": ["leaking", "evacuating"],
        "hazards": ["chemical leak", "toxic gas"],
        "summary": "Chemical leak reported. Evacuation advised.",
    },
    "water": {
        "objects": ["water", "pipe", "flood"],
        "actions": ["leaking", "flooding"],
        "hazards": ["water leak", "slip hazard", "electrical hazard"],
        "summary": "Water leak detected. Flooding and slip hazard reported.",
    },
    "evacuation": {
        "objects": ["emergency exit", "assembly point", "personnel"],
        "actions": ["evacuating", "gathering"],
        "hazards": ["emergency"],
        "summary": "Emergency evacuation in progress. Personnel gathering at assembly point.",
    },
}

_DEFAULT_AUDIO_SCENARIO = {
    "objects": [],
    "actions": [],
    "hazards": [],
    "summary": "Voice input received. No specific EHS scenario detected.",
}


def _match_audio_scenario(text: str) -> dict:
    text_lower = text.lower()
    for keyword, scenario in _AUDIO_SCENARIOS.items():
        if keyword in text_lower:
            return copy.deepcopy(scenario)
    return copy.deepcopy(_DEFAULT_AUDIO_SCENARIO)


class AudioTranscriber:
    """Voice-to-MultimodalContext converter."""

    def __init__(
        self,
        whisper_model: Optional[str] = None,
        use_mock: Optional[bool] = None,
    ):
        self._use_mock = use_mock if use_mock is not None else True
        self._model = whisper_model or os.getenv("WHISPER_MODEL", "openai/whisper-base")

    async def transcribe(self, audio_input: str) -> MultimodalContext:
        """
        Convert audio to MultimodalContext.

        Args:
            audio_input: audio file path or base64 encoded data

        Returns:
            MultimodalContext structured context
        """
        if self._use_mock:
            return self._mock_transcribe(audio_input)
        return await self._vlm_transcribe(audio_input)

    def _mock_transcribe(self, audio_input: str) -> MultimodalContext:
        """Mock mode: match scenario by filename keywords."""
        basename = os.path.basename(audio_input).lower()
        scenario = _match_audio_scenario(basename)
        logger.info(f"Mock audio transcribe: {audio_input} -> {scenario['summary']}")

        return MultimodalContext(
            objects=scenario["objects"],
            actions=scenario["actions"],
            hazards=scenario["hazards"],
            timestamp=datetime.now().isoformat(),
            source_type="audio",
            summary=scenario["summary"],
        )

    async def _vlm_transcribe(self, audio_input: str) -> MultimodalContext:
        """VLM mode: call Whisper model for transcription."""
        # TODO: Implement Whisper / Qwen-Audio integration
        logger.warning("VLM audio mode not yet implemented, falling back to mock")
        return self._mock_transcribe(audio_input)
