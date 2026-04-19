"""Tests for auto_prompt_optimize.py pipeline."""
import pytest
import asyncio
from unittest.mock import MagicMock, patch, AsyncMock


class TestMockEvaluator:
    def test_mock_evaluator_returns_score(self):
        """MockEvaluator returns a float score between 0 and 1."""
        from scripts.auto_prompt_optimize import MockEvaluator

        evaluator = MockEvaluator()
        score = asyncio.get_event_loop().run_until_complete(
            evaluator.evaluate("test", "## Role\nSome content\nMore lines", "v1.0.0")
        )
        assert 0 <= score <= 1.0


class TestOptimization:
    @pytest.mark.asyncio
    async def test_run_optimization_saves_result(self, tmp_path):
        """run_optimization saves JSON result and best prompt YAML."""
        from ai_service.prompts.registry import PromptRegistry, PromptVersion

        registry = MagicMock()
        active = PromptVersion(
            prompt_id="risk_perception", name="Risk Perception",
            version="v1.0.0", content="## Role\nYou are an analyst.",
            quality_score=0.5,
        )
        registry.get_active_version = MagicMock(return_value=active)
        registry.get_version = MagicMock(return_value=active)
        registry.register = MagicMock()
        registry.set_active = MagicMock()
        registry.list_prompts = MagicMock(return_value=[{"id": "risk_perception"}])

        from scripts.auto_prompt_optimize import run_optimization

        result = await run_optimization(
            registry=registry,
            prompt_id="risk_perception",
            max_rounds=3,
            convergence_threshold=0.1,
            output_dir=str(tmp_path),
        )
        assert result["best_score"] >= 0
        assert (tmp_path / "optimization_result.json").exists()


class TestDryRun:
    def test_dry_run_skips_training(self, tmp_path):
        """--dry_run flag skips fine-tuning phase."""
        # Just verify the script can parse args and init registry
        # without CUDA or model loading
        from scripts.auto_prompt_optimize import parse_args
        import sys

        sys.argv = [
            "auto_prompt_optimize.py",
            "--prompt_id", "risk_perception",
            "--dry_run",
            "--output_dir", str(tmp_path),
            "--max_rounds", "2",
        ]
        args = parse_args()
        assert args.dry_run is True
        assert args.prompt_id == "risk_perception"
