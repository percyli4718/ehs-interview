"""
Tests for AutoResearchOptimizer — mutation, evaluation loop, keep/discard, convergence
"""
from __future__ import annotations

import asyncio
import tempfile
from typing import Any, Dict
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import yaml

from ai_service.prompts.optimizer import (
    AutoResearchOptimizer,
    OptimizationResult,
    OptimizationRound,
    PromptMutator,
    MUTATION_STRATEGIES,
)
from ai_service.prompts.registry import PromptRegistry


# ─── Fixtures ────────────────────────────────────────────────────────────

@pytest.fixture
def registry():
    return PromptRegistry()


@pytest.fixture
def sample_yaml():
    """Create a YAML template for risk_perception."""
    content = {
        "id": "risk_perception",
        "name": "Risk Perception Agent Prompt",
        "version": "v1.0.0",
        "content": (
            "你是一个风险感知Agent。\n"
            "请分析传感器数据：{sensor_data}\n"
            "并给出评估结果。"
        ),
        "metadata": {
            "agent": "risk_perception",
            "description": "Analyzes sensor data to detect risks",
        },
        "quality_score": 0.0,
    }
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".yaml", delete=False
    ) as f:
        yaml.dump(content, f)
        path = f.name
    yield path
    import os
    os.unlink(path)


class MockEvaluator:
    """Mock evaluator that returns controlled scores."""

    def __init__(self, scores=None):
        """
        Args:
            scores: List of scores to return per call, or a single score.
        """
        self.scores = scores if scores is not None else [0.5]
        self.call_count = 0
        self.call_args = []

    def evaluate(self, scenario_id, expected_output, actual_trace):
        self.call_count += 1
        self.call_args.append((scenario_id, expected_output, actual_trace))

        if isinstance(self.scores, list):
            idx = self.call_count - 1
            score = self.scores[idx] if idx < len(self.scores) else self.scores[-1]
        else:
            score = self.scores

        # Return a mock result with overall_score
        result = MagicMock()
        result.overall_score = score
        return result


@pytest.fixture
def mock_evaluator():
    return MockEvaluator(scores=[0.3, 0.5, 0.7, 0.6, 0.8, 0.75, 0.82])


# ─── Mutator Tests ──────────────────────────────────────────────────────

class TestPromptMutator:
    """Test individual mutation strategies."""

    def test_add_context_instructions(self):
        content = "Analyze the data."
        result = PromptMutator.add_context_instructions(content)
        assert "## 背景信息" in result
        assert "EHS 智能安保决策中台" in result
        assert content in result

    def test_add_output_format(self):
        content = "Give your analysis."
        result = PromptMutator.add_output_format(content)
        assert "## 输出格式" in result
        assert "JSON" in result
        assert content in result

    def test_add_examples(self):
        content = "Analyze temperature data."
        result = PromptMutator.add_examples(content)
        assert "## 示例" in result
        assert "温度=75°C" in result
        assert content in result

    def test_add_constraints(self):
        content = "Evaluate the risk."
        result = PromptMutator.add_constraints(content)
        assert "## 约束" in result
        assert "不可编造" in result
        assert content in result

    def test_simplify(self):
        content = "Line 1\n\n\nLine 2\n   \nLine 3"
        result = PromptMutator.simplify(content)
        assert result == "Line 1\nLine 2\nLine 3"
        assert "\n\n" not in result

    def test_add_role_definition(self):
        content = "Analyze data."
        result = PromptMutator.add_role_definition(content)
        assert "## 角色" in result
        assert "资深 EHS" in result
        assert content in result

    def test_all_strategies_in_registry(self):
        """Ensure all mutator methods are registered."""
        expected_keys = {
            "add_context", "add_output_format", "add_examples",
            "add_constraints", "simplify", "add_role",
        }
        assert set(MUTATION_STRATEGIES.keys()) == expected_keys


# ─── Optimizer Loop Tests ───────────────────────────────────────────────

class TestAutoResearchOptimizer:
    """Test the full optimization loop."""

    def test_optimizer_initialization(self, registry, mock_evaluator):
        optimizer = AutoResearchOptimizer(
            registry=registry,
            evaluator=mock_evaluator,
            max_rounds=10,
        )
        assert optimizer.max_rounds == 10
        assert optimizer.registry is registry
        assert optimizer.evaluator is mock_evaluator

    @pytest.mark.asyncio
    async def test_optimize_improving_scores(self, registry, sample_yaml, mock_evaluator):
        """Scores keep improving — optimizer should keep new versions."""
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        # Set initial score above 0 so improvement is measurable
        active = registry.get_active_version("risk_perception")
        active.quality_score = 0.0

        optimizer = AutoResearchOptimizer(
            registry=registry,
            evaluator=mock_evaluator,
            max_rounds=5,
            improvement_threshold=0.01,
        )

        result = await optimizer.optimize("risk_perception")

        assert result.prompt_id == "risk_perception"
        assert result.best_score > 0.0
        assert result.total_rounds > 0
        assert len(result.rounds) > 0

        # At least some rounds should have been kept
        kept_rounds = [r for r in result.rounds if r.kept]
        assert len(kept_rounds) > 0

    @pytest.mark.asyncio
    async def test_optimize_no_improvement(self, registry, sample_yaml):
        """Scores never improve — all rounds discarded."""
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        active = registry.get_active_version("risk_perception")
        active.quality_score = 0.9  # High initial score

        # Evaluator always returns low score
        evaluator = MockEvaluator(scores=[0.1] * 20)

        optimizer = AutoResearchOptimizer(
            registry=registry,
            evaluator=evaluator,
            max_rounds=7,  # Less than convergence window
            improvement_threshold=0.01,
        )

        result = await optimizer.optimize("risk_perception")

        # No rounds should be kept
        kept_rounds = [r for r in result.rounds if r.kept]
        assert len(kept_rounds) == 0
        assert result.best_score == 0.9
        assert result.best_version == "v1.0.0"

    @pytest.mark.asyncio
    async def test_optimize_convergence(self, registry, sample_yaml):
        """Scores improve then plateau — should converge."""
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        active = registry.get_active_version("risk_perception")
        active.quality_score = 0.0

        # Scores: improve once then plateau
        evaluator = MockEvaluator(scores=[0.5, 0.3, 0.3, 0.3, 0.3, 0.3, 0.3])

        optimizer = AutoResearchOptimizer(
            registry=registry,
            evaluator=evaluator,
            max_rounds=20,
            improvement_threshold=0.01,
        )

        result = await optimizer.optimize("risk_perception")

        # Should converge early (5 rounds with no improvement)
        assert result.total_rounds <= 7  # 1 kept + 5 window + 1
        assert result.best_score >= 0.5

    @pytest.mark.asyncio
    async def test_optimize_no_active_version(self, registry):
        """Should raise error when no active version exists."""
        evaluator = MockEvaluator()
        optimizer = AutoResearchOptimizer(registry=registry, evaluator=evaluator)

        with pytest.raises(ValueError, match="No active version"):
            await optimizer.optimize("nonexistent")

    @pytest.mark.asyncio
    async def test_optimize_creates_new_versions(self, registry, sample_yaml, mock_evaluator):
        """Successful rounds should create new prompt versions."""
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        active = registry.get_active_version("risk_perception")
        active.quality_score = 0.0

        optimizer = AutoResearchOptimizer(
            registry=registry,
            evaluator=mock_evaluator,
            max_rounds=5,
            improvement_threshold=0.01,
        )

        await optimizer.optimize("risk_perception")

        # Should have more than just v1.0.0
        versions = registry.list_versions("risk_perception")
        assert len(versions) > 1
        # New versions should have higher version numbers
        version_strs = [v.version for v in versions]
        assert "v1.0.0" in version_strs

    @pytest.mark.asyncio
    async def test_optimize_records_round_details(self, registry, sample_yaml, mock_evaluator):
        """Each round should record mutations and scores."""
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        active = registry.get_active_version("risk_perception")
        active.quality_score = 0.0

        optimizer = AutoResearchOptimizer(
            registry=registry,
            evaluator=mock_evaluator,
            max_rounds=3,
            improvement_threshold=0.01,
        )

        result = await optimizer.optimize("risk_perception")

        for round_record in result.rounds:
            assert isinstance(round_record, OptimizationRound)
            assert isinstance(round_record.score, float)
            assert isinstance(round_record.mutations, list)
            assert len(round_record.mutations) > 0
            assert round_record.candidate_content  # Non-empty content

    @pytest.mark.asyncio
    async def test_optimize_result_serialization(self, registry, sample_yaml, mock_evaluator):
        """Result should be serializable to dict."""
        registry.register("risk_perception", sample_yaml, "v1.0.0")
        active = registry.get_active_version("risk_perception")
        active.quality_score = 0.0

        optimizer = AutoResearchOptimizer(
            registry=registry,
            evaluator=mock_evaluator,
            max_rounds=3,
            improvement_threshold=0.01,
        )

        result = await optimizer.optimize("risk_perception")
        d = result.to_dict()

        assert "prompt_id" in d
        assert "best_score" in d
        assert "best_version" in d
        assert "total_rounds" in d
        assert "rounds" in d
        assert isinstance(d["rounds"], list)


# ─── Convergence Tests ──────────────────────────────────────────────────

class TestConvergence:
    """Test convergence detection logic."""

    def test_not_converged_few_rounds(self):
        history = [
            OptimizationRound(round_number=0, candidate_content="", score=0.5, kept=False),
            OptimizationRound(round_number=1, candidate_content="", score=0.6, kept=True),
        ]
        assert AutoResearchOptimizer._has_converged(history, window=5) is False

    def test_converged_no_recent_improvements(self):
        history = [
            OptimizationRound(round_number=i, candidate_content="", score=0.5, kept=False)
            for i in range(6)
        ]
        assert AutoResearchOptimizer._has_converged(history, window=5) is True

    def test_not_converged_recent_improvement(self):
        history = [
            OptimizationRound(round_number=i, candidate_content="", score=0.5, kept=False)
            for i in range(5)
        ]
        history.append(OptimizationRound(round_number=5, candidate_content="", score=0.8, kept=True))
        assert AutoResearchOptimizer._has_converged(history, window=5) is False


# ─── Version Computation Tests ──────────────────────────────────────────

class TestVersionComputation:
    """Test next version computation."""

    def test_compute_next_version(self):
        assert AutoResearchOptimizer._compute_next_version("v1.0.0") == "v1.1.0"
        assert AutoResearchOptimizer._compute_next_version("v1.1.0") == "v1.2.0"
        assert AutoResearchOptimizer._compute_next_version("v2.5.3") == "v2.6.0"
        assert AutoResearchOptimizer._compute_next_version("v0.0.0") == "v0.1.0"


# ─── Evaluation Tests ───────────────────────────────────────────────────

class TestEvaluation:
    """Test the evaluation integration."""

    @pytest.mark.asyncio
    async def test_evaluate_with_mock_evaluator(self, registry, sample_yaml):
        """Evaluator returning overall_score should work."""
        registry.register("risk_perception", sample_yaml, "v1.0.0")

        evaluator = MockEvaluator(scores=[0.75])
        optimizer = AutoResearchOptimizer(registry=registry, evaluator=evaluator)

        score = await optimizer._evaluate("risk_perception", "test content", "test_scenario")
        assert score == 0.75
        assert evaluator.call_count == 1

    @pytest.mark.asyncio
    async def test_evaluate_with_dict_result(self, registry, sample_yaml):
        """Evaluator returning dict with score should work."""
        registry.register("risk_perception", sample_yaml, "v1.0.0")

        class DictEvaluator:
            def evaluate(self, **kwargs):
                return {"score": 0.65}

        optimizer = AutoResearchOptimizer(registry=registry, evaluator=DictEvaluator())
        score = await optimizer._evaluate("risk_perception", "test", "s1")
        assert score == 0.65

    @pytest.mark.asyncio
    async def test_evaluate_with_float_result(self, registry, sample_yaml):
        """Evaluator returning bare float should work."""
        registry.register("risk_perception", sample_yaml, "v1.0.0")

        class FloatEvaluator:
            def evaluate(self, **kwargs):
                return 0.88

        optimizer = AutoResearchOptimizer(registry=registry, evaluator=FloatEvaluator())
        score = await optimizer._evaluate("risk_perception", "test", "s1")
        assert score == 0.88

    @pytest.mark.asyncio
    async def test_evaluate_error_returns_zero(self, registry, sample_yaml):
        """Evaluator raising exception should return 0.0."""
        registry.register("risk_perception", sample_yaml, "v1.0.0")

        class BrokenEvaluator:
            def evaluate(self, **kwargs):
                raise RuntimeError("eval failed")

        optimizer = AutoResearchOptimizer(registry=registry, evaluator=BrokenEvaluator())
        score = await optimizer._evaluate("risk_perception", "test", "s1")
        assert score == 0.0
