"""
LLMOps 评估指标定义
"""
from dataclasses import dataclass
from typing import List, Optional
from enum import Enum


class MetricType(str, Enum):
    """评估指标类型"""
    # --- RAG metrics (used by RagasEvaluator) ---
    FAITHFULNESS = "faithfulness"      # 忠实度
    RECALL = "recall"                  # 召回率
    ANSWER_RELEVANCE = "answer_relevance"  # 答案相关性
    CONTEXT_PRECISION = "context_precision"  # 上下文精确度
    CONTEXT_RECALL = "context_recall"      # 上下文召回率

    # --- Agent workflow metrics (used by AgentEvaluator) ---
    TOOL_CALL_ACCURACY = "tool_call_accuracy"        # 工具调用准确度
    WORKFLOW_COMPLETENESS = "workflow_completeness"  # 工作流完整度
    RESPONSE_RELEVANCE = "response_relevance"        # 响应相关度


@dataclass
class EvalResult:
    """
    评估结果

    Attributes:
        metric_name: 指标名称
        score: 得分 (0-1)
        reason: 评分理由（可选）
        feedback: 改进建议（可选）
    """
    metric_name: str
    score: float
    reason: Optional[str] = None
    feedback: Optional[str] = None

    def __post_init__(self):
        if not 0 <= self.score <= 1:
            raise ValueError(f"Score must be between 0 and 1, got {self.score}")

    def to_dict(self) -> dict:
        """转换为字典格式"""
        return {
            "metric": self.metric_name,
            "score": self.score,
            "reason": self.reason,
            "feedback": self.feedback
        }


@dataclass
class EvalBatchResult:
    """
    批量评估结果

    Attributes:
        results: 单个评估结果列表
        avg_scores: 各指标平均分
        pass_rate: 通过率
    """
    results: List[EvalResult]
    avg_scores: dict[str, float]
    pass_rate: float

    def to_dict(self) -> dict:
        return {
            "results": [r.to_dict() for r in self.results],
            "avg_scores": self.avg_scores,
            "pass_rate": self.pass_rate
        }
