# python/ai_service/evals/ragas_evaluator.py
"""Ragas LLMOps 评估器模块 - RAG 系统质量评估。"""
from __future__ import annotations

import logging
from typing import List, Optional

from .metrics import EvalResult, EvalBatchResult, MetricType

logger = logging.getLogger(__name__)

# 常量定义
DEFAULT_PASS_THRESHOLD: float = 0.7
MAX_CONTEXT_LENGTH: int = 5


class RagasEvaluator:
    """Ragas 评估器。

    提供以下评估指标:
    - Faithfulness: 答案是否基于上下文（防幻觉）
    - Recall: 答案是否覆盖所有相关信息
    - Answer Relevance: 答案是否与问题相关
    - Context Precision: 上下文排序质量
    - Context Recall: 上下文检索质量

    Attributes:
        pass_threshold: 通过阈值 (0-1)

    Example:
        >>> evaluator = RagasEvaluator(pass_threshold=0.7)
        >>> result = await evaluator.evaluate_faithfulness(question, answer, contexts)
    """

    def __init__(self, pass_threshold: float = DEFAULT_PASS_THRESHOLD) -> None:
        """初始化 Ragas 评估器。

        Args:
            pass_threshold: 通过阈值，默认 0.7

        Raises:
            ValueError: 当 pass_threshold 不在 0-1 范围内时抛出
        """
        if not 0 <= pass_threshold <= 1:
            raise ValueError(f"pass_threshold must be 0-1, got {pass_threshold}")
        self.pass_threshold = pass_threshold

    async def evaluate_faithfulness(
        self,
        question: str,
        answer: str,
        contexts: List[str],
    ) -> EvalResult:
        """评估忠实度（防幻觉）。

        Faithfulness 衡量答案是否完全基于检索到的上下文，不含幻觉。

        Args:
            question: 用户问题
            answer: 生成的答案
            contexts: 检索到的上下文

        Returns:
            评估结果
        """
        try:
            # 输入验证
            if not contexts:
                return EvalResult(
                    metric_name=MetricType.FAITHFULNESS.value,
                    score=0.0,
                    reason="Empty contexts provided",
                    feedback="答案无法在没有上下文的情况下评估忠实度",
                )

            if not question or not answer:
                return EvalResult(
                    metric_name=MetricType.FAITHFULNESS.value,
                    score=0.0,
                    reason="Empty question or answer",
                    feedback="问题和答案都不能为空",
                )

            # 限制上下文数量
            limited_contexts = contexts[:MAX_CONTEXT_LENGTH]

            # 尝试使用 Ragas 进行评估
            try:
                from datasets import Dataset
                from ragas import evaluate as ragas_evaluate
                from ragas.metrics import faithfulness as ragas_faithfulness

                # 构建评估数据集
                dataset_dict = {
                    "question": [question],
                    "answer": [answer],
                    "contexts": [limited_contexts],
                }
                dataset = Dataset.from_dict(dataset_dict)

                # 执行评估
                result = ragas_evaluate(dataset, metrics=[ragas_faithfulness])
                score = result["faithfulness"].mean()

            except ImportError as e:
                # Ragas 未安装时使用简单启发式评估
                logger.warning(f"Ragas not installed, using heuristic evaluation: {e}")
                score = self._heuristic_faithfulness(question, answer, limited_contexts)

            # 判断是否通过
            passed = score >= self.pass_threshold
            reason = f"Score {score:.3f} vs threshold {self.pass_threshold}"

            return EvalResult(
                metric_name=MetricType.FAITHFULNESS.value,
                score=score,
                reason=reason,
                feedback=None if passed else "答案包含上下文中不存在的信息，可能产生幻觉",
            )

        except Exception as e:
            logger.error(f"Faithfulness evaluation failed: {e}")
            return EvalResult(
                metric_name=MetricType.FAITHFULNESS.value,
                score=0.0,
                reason=f"Evaluation error: {e}",
            )

    async def evaluate_recall(
        self,
        question: str,
        answer: str,
        contexts: List[str],
        ground_truth: Optional[str] = None,
    ) -> EvalResult:
        """评估召回率。

        Context Recall 衡量检索到的上下文与标准答案的相关性。
        Answer Relevance 衡量答案与问题的相关程度。

        Args:
            question: 用户问题
            answer: 生成的答案
            contexts: 检索到的上下文
            ground_truth: 标准答案（可选）

        Returns:
            评估结果
        """
        try:
            # 输入验证
            if not contexts:
                return EvalResult(
                    metric_name=MetricType.RECALL.value,
                    score=0.0,
                    reason="Empty contexts provided",
                )

            if not question or not answer:
                return EvalResult(
                    metric_name=MetricType.RECALL.value,
                    score=0.0,
                    reason="Empty question or answer",
                )

            limited_contexts = contexts[:MAX_CONTEXT_LENGTH]

            try:
                from datasets import Dataset
                from ragas import evaluate as ragas_evaluate

                dataset_dict = {
                    "question": [question],
                    "answer": [answer],
                    "contexts": [limited_contexts],
                }

                if ground_truth:
                    dataset_dict["ground_truth"] = [ground_truth]
                    # 使用 context_recall 需要 ground_truth
                    from ragas.metrics import context_recall as ragas_context_recall
                    metrics = [ragas_context_recall]
                    metric_name = MetricType.CONTEXT_RECALL.value
                else:
                    # 使用 answer_relevancy
                    from ragas.metrics import answer_relevancy as ragas_answer_relevancy
                    metrics = [ragas_answer_relevancy]
                    metric_name = MetricType.ANSWER_RELEVANCE.value

                dataset = Dataset.from_dict(dataset_dict)
                result = ragas_evaluate(dataset, metrics=metrics)
                score = result[metrics[0].name].mean()

            except ImportError as e:
                logger.warning(f"Ragas not installed, using heuristic evaluation: {e}")
                if ground_truth:
                    score = self._heuristic_context_recall(
                        question, answer, limited_contexts, ground_truth
                    )
                else:
                    score = self._heuristic_answer_relevance(
                        question, answer, limited_contexts
                    )
                metric_name = (
                    MetricType.CONTEXT_RECALL.value
                    if ground_truth
                    else MetricType.ANSWER_RELEVANCE.value
                )

            return EvalResult(
                metric_name=metric_name,
                score=score,
                reason=f"Score {score:.3f}",
            )

        except Exception as e:
            logger.error(f"Recall evaluation failed: {e}")
            return EvalResult(
                metric_name=MetricType.RECALL.value,
                score=0.0,
                reason=f"Evaluation error: {e}",
            )

    async def evaluate_answer_relevance(
        self,
        question: str,
        answer: str,
        contexts: Optional[List[str]] = None,
    ) -> EvalResult:
        """评估答案相关性。

        Args:
            question: 用户问题
            answer: 生成的答案
            contexts: 检索到的上下文（可选）

        Returns:
            评估结果
        """
        try:
            if not question or not answer:
                return EvalResult(
                    metric_name=MetricType.ANSWER_RELEVANCE.value,
                    score=0.0,
                    reason="Empty question or answer",
                )

            # 简单版本：检查答案是否包含问题中的关键词
            question_keywords = set(question.lower().split())
            answer_keywords = set(answer.lower().split())

            # 计算关键词重叠度
            overlap = len(question_keywords & answer_keywords)
            max_overlap = max(len(question_keywords), len(answer_keywords), 1)
            score = min(overlap / max_overlap * 2, 1.0)  # 放大倍数使分数更合理

            # 如果有上下文，额外检查答案是否基于上下文
            if contexts:
                context_score = self._heuristic_faithfulness(
                    question, answer, contexts[:MAX_CONTEXT_LENGTH]
                )
                score = (score + context_score) / 2

            return EvalResult(
                metric_name=MetricType.ANSWER_RELEVANCE.value,
                score=score,
                reason=f"Keyword overlap score: {score:.3f}",
            )

        except Exception as e:
            logger.error(f"Answer relevance evaluation failed: {e}")
            return EvalResult(
                metric_name=MetricType.ANSWER_RELEVANCE.value,
                score=0.0,
                reason=f"Evaluation error: {e}",
            )

    async def evaluate_context_precision(
        self,
        question: str,
        contexts: List[str],
        ground_truth: Optional[str] = None,
    ) -> EvalResult:
        """评估上下文精确度。

        衡量检索到的上下文排序质量，相关上下文是否排在前面。

        Args:
            question: 用户问题
            contexts: 检索到的上下文
            ground_truth: 标准答案（可选）

        Returns:
            评估结果
        """
        try:
            if not contexts:
                return EvalResult(
                    metric_name=MetricType.CONTEXT_PRECISION.value,
                    score=0.0,
                    reason="Empty contexts provided",
                )

            # 简单启发式：检查第一个上下文与问题的相关性
            first_context_similarity = self._heuristic_text_similarity(
                question, contexts[0]
            )

            # 如果有更多上下文，检查排序质量
            if len(contexts) > 1:
                similarities = [
                    self._heuristic_text_similarity(question, ctx) for ctx in contexts
                ]
                # 计算递减率（理想的排序应该是递减的）
                decreasing = sum(
                    1
                    for i in range(len(similarities) - 1)
                    if similarities[i] >= similarities[i + 1]
                )
                order_score = (
                    decreasing / (len(similarities) - 1) if len(similarities) > 1 else 1.0
                )
                score = (first_context_similarity + order_score) / 2
            else:
                score = first_context_similarity

            return EvalResult(
                metric_name=MetricType.CONTEXT_PRECISION.value,
                score=score,
                reason=f"Context precision score: {score:.3f}",
            )

        except Exception as e:
            logger.error(f"Context precision evaluation failed: {e}")
            return EvalResult(
                metric_name=MetricType.CONTEXT_PRECISION.value,
                score=0.0,
                reason=f"Evaluation error: {e}",
            )

    async def evaluate_context_recall(
        self,
        question: str,
        contexts: List[str],
        ground_truth: str,
    ) -> EvalResult:
        """评估上下文召回率。

        衡量检索到的上下文是否包含标准答案中的信息。

        Args:
            question: 用户问题
            contexts: 检索到的上下文
            ground_truth: 标准答案

        Returns:
            评估结果
        """
        try:
            if not contexts:
                return EvalResult(
                    metric_name=MetricType.CONTEXT_RECALL.value,
                    score=0.0,
                    reason="Empty contexts provided",
                )

            if not ground_truth:
                return EvalResult(
                    metric_name=MetricType.CONTEXT_RECALL.value,
                    score=0.0,
                    reason="Empty ground_truth provided",
                )

            # 检查 ground_truth 中的关键词是否在 contexts 中
            ground_truth_words = set(ground_truth.lower().split())
            context_text = " ".join(contexts).lower()

            matched = sum(1 for word in ground_truth_words if word in context_text)
            score = matched / len(ground_truth_words) if ground_truth_words else 0.0

            return EvalResult(
                metric_name=MetricType.CONTEXT_RECALL.value,
                score=min(score, 1.0),
                reason=f"Context recall score: {score:.3f}",
            )

        except Exception as e:
            logger.error(f"Context recall evaluation failed: {e}")
            return EvalResult(
                metric_name=MetricType.CONTEXT_RECALL.value,
                score=0.0,
                reason=f"Evaluation error: {e}",
            )

    async def evaluate_batch(
        self,
        questions: List[str],
        answers: List[str],
        contexts: List[List[str]],
        ground_truths: Optional[List[str]] = None,
    ) -> EvalBatchResult:
        """批量评估。

        Args:
            questions: 问题列表
            answers: 答案列表
            contexts: 上下文列表（每个元素是一个上下文列表）
            ground_truths: 标准答案列表（可选）

        Returns:
            批量评估结果
        """
        results: List[EvalResult] = []

        for i in range(len(questions)):
            faithfulness_result = await self.evaluate_faithfulness(
                questions[i],
                answers[i],
                contexts[i],
            )
            recall_result = await self.evaluate_recall(
                questions[i],
                answers[i],
                contexts[i],
                ground_truths[i] if ground_truths else None,
            )
            results.extend([faithfulness_result, recall_result])

        # 计算平均分
        avg_scores: dict[str, float] = {}
        for metric in MetricType:
            metric_results = [
                r.score for r in results if r.metric_name == metric.value
            ]
            if metric_results:
                avg_scores[metric.value] = sum(metric_results) / len(metric_results)

        # 计算通过率
        passed_count = sum(
            1 for r in results if r.score >= self.pass_threshold
        )
        pass_rate = passed_count / len(results) if results else 0.0

        return EvalBatchResult(
            results=results,
            avg_scores=avg_scores,
            pass_rate=pass_rate,
        )

    # ===== 启发式评估方法（当 Ragas 未安装时使用）=====

    def _heuristic_faithfulness(
        self,
        question: str,
        answer: str,
        contexts: List[str],
    ) -> float:
        """启发式忠实度评估。

        检查答案中的关键词是否出现在上下文中。

        Args:
            question: 用户问题
            answer: 生成的答案
            contexts: 检索到的上下文

        Returns:
            忠实度分数 (0-1)
        """
        if not contexts:
            return 0.0

        # 合并所有上下文
        combined_context = " ".join(contexts).lower()
        answer_words = set(answer.lower().split())

        # 过滤停用词
        stop_words = {
            "的",
            "是",
            "在",
            "了",
            "和",
            "与",
            "及",
            "等",
            "个",
            "这",
            "那",
            "the",
            "a",
            "is",
            "to",
            "of",
        }
        answer_keywords = {
            w for w in answer_words if w not in stop_words and len(w) > 1
        }

        if not answer_keywords:
            return 0.5  # 没有关键词时返回中等分数

        matched = sum(1 for word in answer_keywords if word in combined_context)
        return matched / len(answer_keywords)

    def _heuristic_answer_relevance(
        self,
        question: str,
        answer: str,
        contexts: List[str],
    ) -> float:
        """启发式答案相关性评估。

        Args:
            question: 用户问题
            answer: 生成的答案
            contexts: 检索到的上下文

        Returns:
            相关性分数 (0-1)
        """
        question_words = set(question.lower().split())
        answer_words = set(answer.lower().split())

        # 计算关键词重叠
        overlap = len(question_words & answer_words)
        max_len = max(len(question_words), len(answer_words), 1)

        return min(overlap / max_len * 1.5, 1.0)

    def _heuristic_context_recall(
        self,
        question: str,
        answer: str,
        contexts: List[str],
        ground_truth: str,
    ) -> float:
        """启发式上下文召回率评估。

        Args:
            question: 用户问题
            answer: 生成的答案
            contexts: 检索到的上下文
            ground_truth: 标准答案

        Returns:
            召回率分数 (0-1)
        """
        ground_truth_words = set(ground_truth.lower().split())
        context_text = " ".join(contexts).lower()

        matched = sum(1 for word in ground_truth_words if word in context_text)
        return (
            min(
                matched / len(ground_truth_words) if ground_truth_words else 0.0, 1.0
            )
        )

    def _heuristic_text_similarity(
        self, text1: str, text2: str
    ) -> float:
        """启发式文本相似度评估（Jaccard 相似度）。

        Args:
            text1: 文本 1
            text2: 文本 2

        Returns:
            Jaccard 相似度分数 (0-1)
        """
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())

        intersection = len(words1 & words2)
        union = len(words1 | words2)

        return intersection / union if union else 0.0
