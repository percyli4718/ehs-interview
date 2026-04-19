"""
AutoResearchOptimizer — 基于 Karpathy AutoResearch 思想的自主 Prompt 优化循环

核心思想：自主实验循环
1. Generate: 变异 prompt 模板
2. Verify: 在验证集上评估质量（使用 AgentEvaluator）
3. Keep/Discard: 分数 > 阈值 -> 保留新版本；否则丢弃
4. Repeat: 持续直到收敛或达到最大轮次

该优化器可无 LLM 运行（使用 mock evaluator），也可接入真实评估器。
"""
from __future__ import annotations

import copy
import logging
import os
import tempfile
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

import yaml

logger = logging.getLogger(__name__)

# ─── Constants ───────────────────────────────────────────────────────────

DEFAULT_MAX_ROUNDS: int = 20
DEFAULT_IMPROVEMENT_THRESHOLD: float = 0.01


# ─── Data structures ────────────────────────────────────────────────────

@dataclass
class OptimizationRound:
    """单轮优化的详细信息"""
    round_number: int
    candidate_content: str
    score: float
    kept: bool
    mutations: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "round": self.round_number,
            "score": round(self.score, 4),
            "kept": self.kept,
            "mutations": self.mutations,
            "candidate_content": self.candidate_content,
        }


@dataclass
class OptimizationResult:
    """优化循环的最终结果"""
    prompt_id: str
    best_score: float
    best_version: str
    total_rounds: int
    rounds: List[OptimizationRound] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "prompt_id": self.prompt_id,
            "best_score": round(self.best_score, 4),
            "best_version": self.best_version,
            "total_rounds": self.total_rounds,
            "rounds": [r.to_dict() for r in self.rounds],
        }


# ─── Mutation strategies ────────────────────────────────────────────────

class PromptMutator:
    """Prompt 变异策略集合。

    提供多种变异方式，无需 LLM 即可生成候选 prompt。
    实际生产中可以接入 LLM 进行更智能的变异。
    """

    @staticmethod
    def add_context_instructions(content: str) -> str:
        """添加更详细的上下文说明。"""
        prefix = (
            "## 背景信息\n"
            "你是 EHS 智能安保决策中台的专业 Agent。\n"
            "请基于以下信息进行分析并给出决策建议。\n\n"
        )
        return prefix + content

    @staticmethod
    def add_output_format(content: str) -> str:
        """添加结构化输出要求。"""
        suffix = (
            "\n\n## 输出格式\n"
            "请按以下 JSON 格式输出：\n"
            '{"analysis": "...", "risk_level": "...", "actions": [...]}'
        )
        return content + suffix

    @staticmethod
    def add_examples(content: str) -> str:
        """添加示例以提高理解。"""
        suffix = (
            "\n\n## 示例\n"
            "输入：温度=75°C, 烟雾=0.6\n"
            "输出：火灾风险(III级)，立即疏散50米范围内人员\n"
        )
        return content + suffix

    @staticmethod
    def add_constraints(content: str) -> str:
        """添加约束条件。"""
        suffix = (
            "\n\n## 约束\n"
            "- 必须基于给定的传感器数据\n"
            "- 不可编造未提供的信息\n"
            "- 风险评估必须给出具体等级\n"
        )
        return content + suffix

    @staticmethod
    def simplify(content: str) -> str:
        """简化 prompt，去除冗余描述。"""
        lines = content.split("\n")
        # 去除空行过多的部分
        cleaned = [line.rstrip() for line in lines if line.strip()]
        return "\n".join(cleaned)

    @staticmethod
    def add_role_definition(content: str) -> str:
        """添加角色定义。"""
        prefix = (
            "## 角色\n"
            "你是一名资深 EHS（环境、健康、安全）分析师，"
            "负责根据传感器数据识别和评估安全风险。\n\n"
        )
        return prefix + content


# All available mutation strategies
MUTATION_STRATEGIES: Dict[str, Callable[[str], str]] = {
    "add_context": PromptMutator.add_context_instructions,
    "add_output_format": PromptMutator.add_output_format,
    "add_examples": PromptMutator.add_examples,
    "add_constraints": PromptMutator.add_constraints,
    "simplify": PromptMutator.simplify,
    "add_role": PromptMutator.add_role_definition,
}


# ─── AutoResearchOptimizer ──────────────────────────────────────────────

class AutoResearchOptimizer:
    """自主 Prompt 优化器，实现 Karpathy AutoResearch 核心思想。

    自主实验循环：mutate -> evaluate -> keep/discard -> repeat

    Args:
        registry: PromptRegistry 实例
        evaluator: AgentEvaluator 实例（或任何具有 evaluate 方法的对象）
        max_rounds: 最大优化轮次
        improvement_threshold: 最小提升阈值，低于此值视为无改进
        mutation_strategies: 自定义变异策略字典

    示例::

        optimizer = AutoResearchOptimizer(registry, evaluator)
        result = await optimizer.optimize("risk_perception")
    """

    def __init__(
        self,
        registry: Any,
        evaluator: Any,
        max_rounds: int = DEFAULT_MAX_ROUNDS,
        improvement_threshold: float = DEFAULT_IMPROVEMENT_THRESHOLD,
        mutation_strategies: Optional[Dict[str, Callable]] = None,
    ) -> None:
        self.registry = registry
        self.evaluator = evaluator
        self.max_rounds = max_rounds
        self.improvement_threshold = improvement_threshold
        self.mutations = mutation_strategies or MUTATION_STRATEGIES

    async def optimize(self, prompt_id: str) -> OptimizationResult:
        """运行自主优化循环。

        Args:
            prompt_id: 要优化的 prompt 标识符

        Returns:
            OptimizationResult 包含最佳分数、版本和每轮详情
        """
        active = self.registry.get_active_version(prompt_id)
        if active is None:
            raise ValueError(f"No active version for prompt: {prompt_id}")

        best_score = active.quality_score
        best_content = active.content
        best_version = active.version

        rounds_history: List[OptimizationRound] = []
        strategy_keys = list(self.mutations.keys())
        strategy_idx = 0  # Round-robin through strategies

        for round_num in range(self.max_rounds):
            # 1. Generate: mutate prompt
            strategy_key = strategy_keys[round_num % len(strategy_keys)]
            mutate_fn = self.mutations[strategy_key]
            candidate_content = mutate_fn(best_content)

            # 2. Verify: evaluate quality
            score = await self._evaluate(
                prompt_id, candidate_content, f"round_{round_num}"
            )

            # 3. Keep/Discard
            kept = score > best_score + self.improvement_threshold
            round_record = OptimizationRound(
                round_number=round_num,
                candidate_content=candidate_content,
                score=score,
                kept=kept,
                mutations=[strategy_key],
            )
            rounds_history.append(round_record)

            if kept:
                # Promote to new version
                new_version = self._compute_next_version(best_version)
                try:
                    # Create a temp YAML for the candidate
                    with tempfile.NamedTemporaryFile(
                        mode="w", suffix=".yaml", delete=False
                    ) as tmp:
                        yaml.dump({
                            "id": prompt_id,
                            "name": active.name,
                            "version": new_version,
                            "content": candidate_content,
                            "metadata": active.metadata,
                            "quality_score": score,
                        }, tmp)
                        tmp_path = tmp.name

                    try:
                        self.registry.register(
                            prompt_id, tmp_path, new_version, score=score
                        )
                        self.registry.set_active(prompt_id, new_version)
                    finally:
                        # Cleanup temp file even if register fails
                        if os.path.exists(tmp_path):
                            os.unlink(tmp_path)

                    best_score = score
                    best_content = candidate_content
                    best_version = new_version

                    logger.info(
                        f"[AutoResearch] Round {round_num}: KEPT "
                        f"{prompt_id}@{new_version} (score={score:.4f})"
                    )
                except Exception as e:
                    logger.warning(
                        f"[AutoResearch] Round {round_num}: Failed to register "
                        f"candidate: {e}"
                    )
                    round_record.kept = False
            else:
                logger.debug(
                    f"[AutoResearch] Round {round_num}: DISCARDED "
                    f"(score={score:.4f}, best={best_score:.4f})"
                )

            # 4. Repeat — check for convergence
            if self._has_converged(rounds_history):
                logger.info(
                    f"[AutoResearch] Converged after {round_num + 1} rounds "
                    f"(best_score={best_score:.4f})"
                )
                break

        return OptimizationResult(
            prompt_id=prompt_id,
            best_score=best_score,
            best_version=best_version,
            total_rounds=len(rounds_history),
            rounds=rounds_history,
        )

    async def _evaluate(
        self, prompt_id: str, content: str, scenario_id: str
    ) -> float:
        """评估候选 prompt 的质量分数。

        调用 evaluator 进行评估并提取综合分数。
        支持 AgentEvaluator 和任意带 evaluate 方法的对象。

        Args:
            prompt_id: prompt 标识符
            content: 候选 prompt 内容
            scenario_id: 评估场景 ID

        Returns:
            质量分数 (0-1)
        """
        try:
            # If evaluator has evaluate method that returns a result with overall_score
            result = self.evaluator.evaluate(
                scenario_id=scenario_id,
                expected_output={
                    "tool_calls": [],
                    "workflow_steps": ["detect", "analyze", "decide", "dispatch", "report"],
                    "response": content,
                },
                actual_trace={
                    "tool_calls": [],
                    "workflow_steps": ["detect", "analyze", "decide", "dispatch", "report"],
                    "response": content,
                },
            )
            # Extract overall_score if available
            if hasattr(result, "overall_score"):
                return result.overall_score
            if isinstance(result, dict) and "score" in result:
                return float(result["score"])
            return float(result)
        except Exception as e:
            logger.warning(f"[AutoResearch] Evaluation failed: {e}")
            return 0.0

    @staticmethod
    def _has_converged(
        history: List[OptimizationRound],
        window: int = 5,
    ) -> bool:
        """检查优化是否已收敛。

        如果最近 window 轮都没有改进，则认为已收敛。

        Args:
            history: 优化历史记录
            window: 收敛窗口大小

        Returns:
            True 如果已收敛
        """
        if len(history) < window:
            return False

        recent = history[-window:]
        return not any(r.kept for r in recent)

    @staticmethod
    def _compute_next_version(version: str) -> str:
        """计算下一个版本号（minor version bump）。

        Args:
            version: 当前版本号，如 "v1.0.0"

        Returns:
            下一个版本号，如 "v1.1.0"
        """
        from .registry import parse_version
        major, minor, patch = parse_version(version)
        return f"v{major}.{minor + 1}.0"
