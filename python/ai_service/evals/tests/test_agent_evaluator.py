"""Tests for AgentEvaluator.

Covers:
- evaluate() returns correct metric names and float values in [0, 1]
- Missing expected fields yield partial (zero) scores
- Error handling for invalid inputs
- Perfect match scenario
- Partial match scenario
"""

import sys
import os
import unittest

# Ensure parent package is importable without installing
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent_evaluator import (
    AgentEvaluator,
    AgentEvaluationResult,
    EvaluationConfig,
    ToolCallSpec,
)
from metrics import MetricType


class TestAgentEvaluateHappyPath(unittest.TestCase):
    """evaluate() with complete inputs returns expected structure and [0,1] scores."""

    def setUp(self):
        self.evaluator = AgentEvaluator()

    def _make_expected(self):
        return {
            "tool_calls": [
                ToolCallSpec(
                    tool_name="camera_lookup",
                    expected_params={"zone": "A"},
                ),
                ToolCallSpec(
                    tool_name="dispatch_guard",
                    expected_params={"priority": "high"},
                ),
            ],
            "workflow_steps": ["detect", "analyze", "dispatch"],
            "response": "Fire detected in zone A, dispatching nearest guard unit.",
        }

    def _make_actual(self):
        return {
            "tool_calls": [
                {"tool_name": "camera_lookup", "params": {"zone": "A"}},
                {"tool_name": "dispatch_guard", "params": {"priority": "high"}},
            ],
            "workflow_steps": ["detect", "analyze", "dispatch"],
            "response": "Fire detected in zone A, dispatching nearest guard unit.",
        }

    def test_returns_agent_evaluation_result(self):
        result = self.evaluator.evaluate(
            scenario_id="fire-zone-A",
            expected_output=self._make_expected(),
            actual_trace=self._make_actual(),
        )
        self.assertIsInstance(result, AgentEvaluationResult)

    def test_scenario_id_preserved(self):
        result = self.evaluator.evaluate(
            scenario_id="test-123",
            expected_output=self._make_expected(),
            actual_trace=self._make_actual(),
        )
        self.assertEqual(result.scenario_id, "test-123")

    def test_all_scores_in_range(self):
        result = self.evaluator.evaluate(
            scenario_id="fire-zone-A",
            expected_output=self._make_expected(),
            actual_trace=self._make_actual(),
        )
        self.assertTrue(0 <= result.tool_call_accuracy.score <= 1)
        self.assertTrue(0 <= result.workflow_completeness.score <= 1)
        self.assertTrue(0 <= result.response_relevance.score <= 1)
        self.assertTrue(0 <= result.overall_score <= 1)

    def test_metric_names_match_enum(self):
        result = self.evaluator.evaluate(
            scenario_id="fire-zone-A",
            expected_output=self._make_expected(),
            actual_trace=self._make_actual(),
        )
        self.assertEqual(
            result.tool_call_accuracy.metric_name,
            MetricType.TOOL_CALL_ACCURACY.value,
        )
        self.assertEqual(
            result.workflow_completeness.metric_name,
            MetricType.WORKFLOW_COMPLETENESS.value,
        )
        self.assertEqual(
            result.response_relevance.metric_name,
            MetricType.RESPONSE_RELEVANCE.value,
        )

    def test_scores_are_float(self):
        result = self.evaluator.evaluate(
            scenario_id="fire-zone-A",
            expected_output=self._make_expected(),
            actual_trace=self._make_actual(),
        )
        self.assertIsInstance(result.tool_call_accuracy.score, float)
        self.assertIsInstance(result.workflow_completeness.score, float)
        self.assertIsInstance(result.response_relevance.score, float)
        self.assertIsInstance(result.overall_score, float)

    def test_to_dict_produces_expected_keys(self):
        result = self.evaluator.evaluate(
            scenario_id="fire-zone-A",
            expected_output=self._make_expected(),
            actual_trace=self._make_actual(),
        )
        d = result.to_dict()
        self.assertIn("scenario_id", d)
        self.assertIn("tool_call_accuracy", d)
        self.assertIn("workflow_completeness", d)
        self.assertIn("response_relevance", d)
        self.assertIn("overall_score", d)


class TestPerfectMatch(unittest.TestCase):
    """Perfect match between expected and actual yields score 1.0."""

    def setUp(self):
        self.evaluator = AgentEvaluator()

    def test_tool_call_accuracy_perfect(self):
        result = self.evaluator.evaluate(
            scenario_id="perfect",
            expected_output={
                "tool_calls": [
                    ToolCallSpec(tool_name="alert", expected_params={"level": "1"})
                ],
                "workflow_steps": ["detect"],
                "response": "alert level 1",
            },
            actual_trace={
                "tool_calls": [
                    {"tool_name": "alert", "params": {"level": "1"}}
                ],
                "workflow_steps": ["detect"],
                "response": "alert level 1",
            },
        )
        self.assertEqual(result.tool_call_accuracy.score, 1.0)
        self.assertEqual(result.workflow_completeness.score, 1.0)
        self.assertEqual(result.response_relevance.score, 1.0)
        self.assertEqual(result.overall_score, 1.0)


class TestPartialScores(unittest.TestCase):
    """Missing fields or mismatches yield partial (non-perfect) scores."""

    def setUp(self):
        self.evaluator = AgentEvaluator()

    def test_missing_expected_tool_calls_yields_zero(self):
        result = self.evaluator.evaluate(
            scenario_id="no-tool-calls",
            expected_output={"workflow_steps": ["detect"], "response": "ok"},
            actual_trace={
                "tool_calls": [{"tool_name": "alert"}],
                "workflow_steps": ["detect"],
                "response": "ok",
            },
        )
        self.assertEqual(result.tool_call_accuracy.score, 0.0)

    def test_missing_actual_tool_calls_yields_zero(self):
        result = self.evaluator.evaluate(
            scenario_id="no-actual",
            expected_output={
                "tool_calls": [ToolCallSpec(tool_name="alert")],
                "workflow_steps": ["detect"],
                "response": "ok",
            },
            actual_trace={
                "workflow_steps": ["detect"],
                "response": "ok",
            },
        )
        self.assertEqual(result.tool_call_accuracy.score, 0.0)

    def test_missing_workflow_steps_yields_zero(self):
        result = self.evaluator.evaluate(
            scenario_id="no-workflow",
            expected_output={
                "tool_calls": [],
                "response": "ok",
            },
            actual_trace={
                "tool_calls": [],
                "response": "ok",
            },
        )
        self.assertEqual(result.workflow_completeness.score, 0.0)

    def test_partial_workflow_match(self):
        result = self.evaluator.evaluate(
            scenario_id="partial-wf",
            expected_output={
                "tool_calls": [],
                "workflow_steps": ["detect", "analyze", "dispatch", "report"],
                "response": "ok",
            },
            actual_trace={
                "tool_calls": [],
                "workflow_steps": ["detect", "dispatch"],
                "response": "ok",
            },
        )
        # 2 of 4 steps matched → 0.5
        self.assertAlmostEqual(result.workflow_completeness.score, 0.5, places=2)

    def test_missing_response_yields_zero(self):
        result = self.evaluator.evaluate(
            scenario_id="no-response",
            expected_output={
                "tool_calls": [],
                "workflow_steps": ["detect"],
                "response": "fire detected",
            },
            actual_trace={
                "tool_calls": [],
                "workflow_steps": ["detect"],
            },
        )
        self.assertEqual(result.response_relevance.score, 0.0)

    def test_irrelevant_response_yields_low_score(self):
        result = self.evaluator.evaluate(
            scenario_id="irrelevant",
            expected_output={
                "tool_calls": [],
                "workflow_steps": ["detect"],
                "response": "fire in zone alpha evacuate immediately",
            },
            actual_trace={
                "tool_calls": [],
                "workflow_steps": ["detect"],
                "response": "the weather is sunny today",
            },
        )
        # Should be low but not necessarily 0 (some overlap unlikely)
        self.assertLess(result.response_relevance.score, 0.3)


class TestErrorHandling(unittest.TestCase):
    """Invalid inputs raise appropriate errors."""

    def setUp(self):
        self.evaluator = AgentEvaluator()

    def test_empty_scenario_id_raises(self):
        with self.assertRaises(ValueError) as ctx:
            self.evaluator.evaluate(
                scenario_id="",
                expected_output={},
                actual_trace={},
            )
        self.assertIn("non-empty", str(ctx.exception).lower())

    def test_none_scenario_id_raises(self):
        with self.assertRaises(ValueError):
            self.evaluator.evaluate(
                scenario_id=None,
                expected_output={},
                actual_trace={},
            )

    def test_non_dict_expected_raises_type_error(self):
        with self.assertRaises(TypeError):
            self.evaluator.evaluate(
                scenario_id="x",
                expected_output="not a dict",
                actual_trace={},
            )

    def test_non_dict_actual_raises_type_error(self):
        with self.assertRaises(TypeError):
            self.evaluator.evaluate(
                scenario_id="x",
                expected_output={},
                actual_trace="not a dict",
            )


class TestEvaluationConfig(unittest.TestCase):
    """Custom configuration affects scoring behavior."""

    def test_invalid_threshold_raises(self):
        with self.assertRaises(ValueError):
            EvaluationConfig(pass_threshold=1.5)

    def test_empty_workflow_steps_raises(self):
        with self.assertRaises(ValueError):
            EvaluationConfig(workflow_steps=[])

    def test_custom_threshold_affects_feedback(self):
        evaluator = AgentEvaluator(EvaluationConfig(pass_threshold=0.99))
        result = evaluator.evaluate(
            scenario_id="high-bar",
            expected_output={
                "tool_calls": [ToolCallSpec(tool_name="alert")],
                "workflow_steps": ["detect"],
                "response": "fire detected",
            },
            actual_trace={
                "tool_calls": [{"tool_name": "alert"}],
                "workflow_steps": ["detect"],
                "response": "fire detected zone A",
            },
        )
        # Tool and workflow = 1.0, but response won't be 1.0 (partial overlap)
        # Overall < 0.99, so feedback should be set on response
        self.assertIsNone(result.tool_call_accuracy.feedback)
        self.assertIsNone(result.workflow_completeness.feedback)


class TestToolCallParamPartialMatch(unittest.TestCase):
    """Partial param matches yield fractional scores."""

    def setUp(self):
        self.evaluator = AgentEvaluator()

    def test_partial_param_match(self):
        result = self.evaluator.evaluate(
            scenario_id="partial-params",
            expected_output={
                "tool_calls": [
                    ToolCallSpec(
                        tool_name="camera_lookup",
                        expected_params={"zone": "A", "type": "thermal"},
                    )
                ],
                "workflow_steps": ["detect"],
                "response": "ok",
            },
            actual_trace={
                "tool_calls": [
                    {
                        "tool_name": "camera_lookup",
                        "params": {"zone": "A", "type": "visible"},
                    }
                ],
                "workflow_steps": ["detect"],
                "response": "ok",
            },
        )
        # 1 of 2 params match → param_similarity=0.5
        # score = param_weight + (1-param_weight)*0.5 = 0.5+0.25=0.75
        # normalized by total=1
        self.assertAlmostEqual(result.tool_call_accuracy.score, 0.75, places=2)

    def test_wrong_tool_name_yields_zero(self):
        result = self.evaluator.evaluate(
            scenario_id="wrong-tool",
            expected_output={
                "tool_calls": [ToolCallSpec(tool_name="camera_lookup")],
                "workflow_steps": ["detect"],
                "response": "ok",
            },
            actual_trace={
                "tool_calls": [{"tool_name": "wrong_tool"}],
                "workflow_steps": ["detect"],
                "response": "ok",
            },
        )
        self.assertEqual(result.tool_call_accuracy.score, 0.0)


class TestWorkflowStepCaseInsensitive(unittest.TestCase):
    """Workflow step matching is case-insensitive."""

    def setUp(self):
        self.evaluator = AgentEvaluator()

    def test_case_insensitive_match(self):
        result = self.evaluator.evaluate(
            scenario_id="case-test",
            expected_output={
                "tool_calls": [],
                "workflow_steps": ["Detect", "ANALYZE", "dispatch"],
                "response": "ok",
            },
            actual_trace={
                "tool_calls": [],
                "workflow_steps": ["detect", "analyze", "DISPATCH"],
                "response": "ok",
            },
        )
        self.assertEqual(result.workflow_completeness.score, 1.0)


if __name__ == "__main__":
    unittest.main()
