"""
AgentEvaluator - Agent workflow quality evaluation.

Evaluates agent decision quality for the EHS intelligent security platform.
Three core metrics:
- tool_call_accuracy: whether the agent called the right tools with correct params
- workflow_completeness: whether all required workflow steps were executed
- response_relevance: whether the agent's output matches the incident context

All evaluations run locally — no external API required.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

try:
    from .metrics import EvalResult, MetricType
except ImportError:
    from metrics import EvalResult, MetricType

logger = logging.getLogger(__name__)

# ─── Constants ───────────────────────────────────────────────────────────

DEFAULT_PASS_THRESHOLD: float = 0.7

# Default workflow steps for a typical EHS incident response
DEFAULT_WORKFLOW_STEPS: List[str] = [
    "detect",
    "analyze",
    "decide",
    "dispatch",
    "report",
]


# ─── Data structures ────────────────────────────────────────────────────

@dataclass
class ToolCallSpec:
    """Expected tool call specification."""
    tool_name: str
    expected_params: Optional[Dict[str, Any]] = None


@dataclass
class EvaluationConfig:
    """Configuration for a single agent evaluation run."""
    workflow_steps: List[str] = field(default_factory=lambda: list(DEFAULT_WORKFLOW_STEPS))
    pass_threshold: float = DEFAULT_PASS_THRESHOLD
    keyword_weight: float = 0.6   # weight for keyword overlap in relevance
    param_weight: float = 0.5     # weight for param match in tool accuracy

    def __post_init__(self) -> None:
        if not 0 <= self.pass_threshold <= 1:
            raise ValueError(
                f"pass_threshold must be 0-1, got {self.pass_threshold}"
            )
        if not self.workflow_steps:
            raise ValueError("workflow_steps must not be empty")


@dataclass
class AgentEvaluationResult:
    """Aggregate result for evaluating a single agent scenario."""
    scenario_id: str
    tool_call_accuracy: EvalResult
    workflow_completeness: EvalResult
    response_relevance: EvalResult
    overall_score: float = 0.0

    def __post_init__(self) -> None:
        self.overall_score = (
            self.tool_call_accuracy.score
            + self.workflow_completeness.score
            + self.response_relevance.score
        ) / 3.0

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to a flat dictionary."""
        return {
            "scenario_id": self.scenario_id,
            "tool_call_accuracy": self.tool_call_accuracy.to_dict(),
            "workflow_completeness": self.workflow_completeness.to_dict(),
            "response_relevance": self.response_relevance.to_dict(),
            "overall_score": round(self.overall_score, 4),
        }


# ─── Agent Evaluator ────────────────────────────────────────────────────

class AgentEvaluator:
    """Evaluates agent workflow quality for EHS incident-response scenarios.

    The evaluator works entirely locally. It compares an *actual trace*
    (the sequence of actions the agent took) against an *expected output*
    (what it should have done) and produces three scored metrics.

    Args:
        config: optional evaluation config; defaults are used when None.

    Example::

        evaluator = AgentEvaluator()
        result = evaluator.evaluate(
            scenario_id="fire-zone-A",
            expected_output={
                "tool_calls": [
                    ToolCallSpec(tool_name="camera_lookup",
                                 expected_params={"zone": "A"})
                ],
                "workflow_steps": ["detect", "analyze", "dispatch"],
                "response": "Fire detected in zone A, dispatching nearest guard.",
            },
            actual_trace={
                "tool_calls": [
                    {"tool_name": "camera_lookup", "params": {"zone": "A"}}
                ],
                "workflow_steps": ["detect", "analyze", "dispatch"],
                "response": "Fire in zone A. Guard dispatched.",
            },
        )
    """

    def __init__(self, config: Optional[EvaluationConfig] = None) -> None:
        self.config = config or EvaluationConfig()

    # ── public API ──────────────────────────────────────────────────────

    def evaluate(
        self,
        scenario_id: str,
        expected_output: Dict[str, Any],
        actual_trace: Dict[str, Any],
    ) -> AgentEvaluationResult:
        """Run evaluation and return scored results.

        Args:
            scenario_id: unique identifier for the scenario.
            expected_output: dict with keys ``tool_calls``, ``workflow_steps``,
                ``response``. Missing keys yield partial (zero) scores.
            actual_trace: dict with the same shape describing what the agent
                actually did.

        Returns:
            ``AgentEvaluationResult`` with three scored ``EvalResult``s and
            an overall composite score in [0, 1].
        """
        if not scenario_id or not isinstance(scenario_id, str):
            raise ValueError("scenario_id must be a non-empty string")
        if not isinstance(expected_output, dict):
            raise TypeError("expected_output must be a dict")
        if not isinstance(actual_trace, dict):
            raise TypeError("actual_trace must be a dict")

        tool_result = self._eval_tool_calls(
            expected_output.get("tool_calls"),
            actual_trace.get("tool_calls"),
        )
        workflow_result = self._eval_workflow(
            expected_output.get("workflow_steps"),
            actual_trace.get("workflow_steps"),
        )
        relevance_result = self._eval_response_relevance(
            expected_output.get("response", ""),
            actual_trace.get("response", ""),
        )

        return AgentEvaluationResult(
            scenario_id=scenario_id,
            tool_call_accuracy=tool_result,
            workflow_completeness=workflow_result,
            response_relevance=relevance_result,
        )

    # ── metric: tool call accuracy ──────────────────────────────────────

    def _eval_tool_calls(
        self,
        expected: Optional[List[Any]],
        actual: Optional[List[Any]],
    ) -> EvalResult:
        """Score tool call accuracy in [0, 1].

        Compares each expected ``ToolCallSpec`` against the actual trace
        entries (dicts with ``tool_name`` and optional ``params``).
        """
        if not expected:
            return EvalResult(
                metric_name=MetricType.TOOL_CALL_ACCURACY.value,
                score=0.0,
                reason="No expected tool calls provided",
                feedback="Provide expected tool_calls for accurate evaluation",
            )
        if not actual:
            return EvalResult(
                metric_name=MetricType.TOOL_CALL_ACCURACY.value,
                score=0.0,
                reason="No actual tool calls found in trace",
                feedback="Agent did not call any tools",
            )

        total = len(expected)
        matched = 0.0

        for exp in expected:
            tool_name = getattr(exp, "tool_name", None) or exp.get("tool_name")
            if tool_name is None:
                continue

            # Extract expected params — handle both dataclass and dict
            if hasattr(exp, "expected_params"):
                exp_params = exp.expected_params
            else:
                exp_params = exp.get("expected_params")

            for act in actual:
                act_name = act.get("tool_name") if isinstance(act, dict) else None
                if act_name != tool_name:
                    continue
                # Tool name matches — now check params
                if exp_params is None:
                    matched += 1
                    break
                act_params = act.get("params", {}) if isinstance(act, dict) else {}
                param_score = self._param_similarity(exp_params, act_params)
                matched += self.config.param_weight + (1 - self.config.param_weight) * param_score
                break

        score = matched / total if total else 0.0
        score = min(score, 1.0)

        passed = score >= self.config.pass_threshold
        return EvalResult(
            metric_name=MetricType.TOOL_CALL_ACCURACY.value,
            score=round(score, 4),
            reason=f"{matched:.2f} / {total} tool calls matched",
            feedback=(
                None
                if passed
                else "Agent called wrong tools or used incorrect parameters"
            ),
        )

    # ── metric: workflow completeness ───────────────────────────────────

    def _eval_workflow(
        self,
        expected: Optional[List[str]],
        actual: Optional[List[str]],
    ) -> EvalResult:
        """Score workflow completeness in [0, 1].

        Measures what fraction of the expected workflow steps appear in the
        actual trace (order-independent).
        """
        if not expected:
            return EvalResult(
                metric_name=MetricType.WORKFLOW_COMPLETENESS.value,
                score=0.0,
                reason="No expected workflow steps provided",
                feedback="Define expected workflow_steps for evaluation",
            )
        if not actual:
            return EvalResult(
                metric_name=MetricType.WORKFLOW_COMPLETENESS.value,
                score=0.0,
                reason="No actual workflow steps found in trace",
                feedback="Agent did not execute any workflow steps",
            )

        expected_set = set(s.lower() for s in expected)
        actual_set = set(s.lower() for s in actual)

        matched = len(expected_set & actual_set)
        total = len(expected_set)
        score = matched / total if total else 0.0

        passed = score >= self.config.pass_threshold
        missing = expected_set - actual_set
        return EvalResult(
            metric_name=MetricType.WORKFLOW_COMPLETENESS.value,
            score=round(score, 4),
            reason=f"{matched}/{total} steps present" + (
                f", missing: {sorted(missing)}" if missing else ""
            ),
            feedback=(
                None if passed
                else f"Workflow incomplete — missing steps: {sorted(missing)}"
            ),
        )

    # ── metric: response relevance ──────────────────────────────────────

    def _eval_response_relevance(
        self,
        expected: Optional[str],
        actual: Optional[str],
    ) -> EvalResult:
        """Score response relevance in [0, 1].

        Uses a combination of keyword overlap (Jaccard) and a simple
        containment check. Purely local — no LLM required.
        """
        if not expected or not isinstance(expected, str):
            return EvalResult(
                metric_name=MetricType.RESPONSE_RELEVANCE.value,
                score=0.0,
                reason="No expected response provided",
                feedback="Provide an expected response string for evaluation",
            )
        if not actual or not isinstance(actual, str):
            return EvalResult(
                metric_name=MetricType.RESPONSE_RELEVANCE.value,
                score=0.0,
                reason="No actual response found in trace",
                feedback="Agent did not produce a response",
            )

        jaccard = self._jaccard_similarity(expected, actual)
        containment = self._containment_score(expected, actual)

        w = self.config.keyword_weight
        score = w * jaccard + (1 - w) * containment
        score = round(min(score, 1.0), 4)

        passed = score >= self.config.pass_threshold
        return EvalResult(
            metric_name=MetricType.RESPONSE_RELEVANCE.value,
            score=score,
            reason=f"Jaccard={jaccard:.3f}, containment={containment:.3f}",
            feedback=(
                None
                if passed
                else "Agent response is not sufficiently relevant to expected output"
            ),
        )

    # ── helpers ─────────────────────────────────────────────────────────

    @staticmethod
    def _tokenize(text: str) -> set[str]:
        """Lowercase token set, stripping punctuation."""
        return set(text.lower().split())

    @classmethod
    def _jaccard_similarity(cls, text1: str, text2: str) -> float:
        """Jaccard index between two token sets."""
        s1 = cls._tokenize(text1)
        s2 = cls._tokenize(text2)
        if not s1 and not s2:
            return 1.0
        union = s1 | s2
        return len(s1 & s2) / len(union) if union else 0.0

    @classmethod
    def _containment_score(cls, expected: str, actual: str) -> float:
        """Fraction of expected tokens that appear in actual."""
        expected_tokens = cls._tokenize(expected)
        actual_tokens = cls._tokenize(actual)
        if not expected_tokens:
            return 1.0
        matched = len(expected_tokens & actual_tokens)
        return matched / len(expected_tokens)

    @staticmethod
    def _param_similarity(
        expected: Dict[str, Any], actual: Dict[str, Any]
    ) -> float:
        """Fraction of expected param key-value pairs that match actual."""
        if not expected:
            return 1.0
        matched = sum(
            1 for k, v in expected.items() if str(actual.get(k, "")).lower() == str(v).lower()
        )
        return matched / len(expected)
