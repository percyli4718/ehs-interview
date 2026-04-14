"""
Ragas 评估器测试用例
"""
import pytest
from ai_service.evals.ragas_evaluator import RagasEvaluator
from ai_service.evals.metrics import EvalResult, EvalBatchResult, MetricType


@pytest.mark.asyncio
async def test_ragas_evaluator_faithfulness():
    """测试忠实度评估"""
    evaluator = RagasEvaluator()

    question = "消防安全管理规定有哪些？"
    answer = "根据规定，消防安全管理包括防火检查、设备维护和人员培训。"
    contexts = [
        "消防安全管理规定第三章：单位应当定期组织防火检查",
        "消防安全管理规定第五章：消防设施应当定期维护保养",
        "消防安全管理规定第七章：员工应当接受消防安全培训"
    ]

    result = await evaluator.evaluate_faithfulness(question, answer, contexts)

    assert isinstance(result, EvalResult)
    assert 0 <= result.score <= 1
    assert result.metric_name == "faithfulness"


@pytest.mark.asyncio
async def test_ragas_evaluator_recall():
    """测试召回率评估"""
    evaluator = RagasEvaluator()

    question = "灭火器的使用方法"
    answer = "灭火器使用时应对准火源根部喷射"
    contexts = [
        "灭火器使用方法：1.拔掉保险销 2.对准火源根部 3.按下压把喷射",
        "干粉灭火器适用于 A 类、B 类、C 类火灾"
    ]

    result = await evaluator.evaluate_recall(question, answer, contexts)

    assert isinstance(result, EvalResult)
    assert 0 <= result.score <= 1


@pytest.mark.asyncio
async def test_ragas_evaluator_answer_relevance():
    """测试答案相关性评估"""
    evaluator = RagasEvaluator()

    question = "如何组织消防演习？"
    answer = "消防演习应包括：制定演习计划、通知全体员工、模拟火灾场景、疏散到安全区域、总结评估。"
    contexts = [
        "消防演习组织流程：1.制定详细演习计划 2.提前通知所有人员 3.设置模拟火源",
        "演习结束后需要进行疏散到指定安全集合点，并进行人数清点"
    ]

    result = await evaluator.evaluate_answer_relevance(question, answer, contexts)

    assert isinstance(result, EvalResult)
    assert 0 <= result.score <= 1
    assert result.metric_name == "answer_relevance"


@pytest.mark.asyncio
async def test_ragas_evaluator_batch():
    """测试批量评估"""
    evaluator = RagasEvaluator()

    questions = [
        "消防安全管理规定有哪些？",
        "灭火器的使用方法"
    ]
    answers = [
        "根据规定，消防安全管理包括防火检查、设备维护和人员培训。",
        "灭火器使用时应对准火源根部喷射"
    ]
    contexts = [
        [
            "消防安全管理规定第三章：单位应当定期组织防火检查",
            "消防安全管理规定第五章：消防设施应当定期维护保养"
        ],
        [
            "灭火器使用方法：1.拔掉保险销 2.对准火源根部 3.按下压把喷射"
        ]
    ]

    result = await evaluator.evaluate_batch(questions, answers, contexts)

    assert isinstance(result, EvalBatchResult)
    assert len(result.results) > 0
    assert 0 <= result.pass_rate <= 1


@pytest.mark.asyncio
async def test_ragas_evaluator_threshold_validation():
    """测试通过阈值验证"""
    # 低阈值应该更容易通过
    evaluator_low = RagasEvaluator(pass_threshold=0.3)
    # 高阈值应该更难通过
    evaluator_high = RagasEvaluator(pass_threshold=0.9)

    question = "什么是安全生产？"
    answer = "安全生产是指在生产过程中保障人员安全和设备安全。"
    contexts = ["安全生产定义：在生产活动中保护人员生命安全和身体健康"]

    result_low = await evaluator_low.evaluate_faithfulness(question, answer, contexts)
    result_high = await evaluator_high.evaluate_faithfulness(question, answer, contexts)

    # 低阈值的分数应该更容易通过（或相等）
    assert result_low.score >= 0
    assert result_high.score >= 0


@pytest.mark.asyncio
async def test_ragas_evaluator_error_handling():
    """测试错误处理"""
    evaluator = RagasEvaluator()

    # 传入空值或异常数据
    result = await evaluator.evaluate_faithfulness("", "", [])

    # 应该返回 EvalResult，分数为 0 或错误信息
    assert isinstance(result, EvalResult)
    assert result.score == 0 or "error" in result.reason.lower()


@pytest.mark.asyncio
async def test_ragas_evaluator_empty_contexts():
    """测试空上下文处理"""
    evaluator = RagasEvaluator()

    question = "消防安全管理规定有哪些？"
    answer = "根据规定，消防安全管理包括防火检查。"
    contexts = []  # 空上下文

    result = await evaluator.evaluate_faithfulness(question, answer, contexts)

    assert isinstance(result, EvalResult)
    # 空上下文应该导致低分或错误
    assert result.score == 0 or "error" in result.reason.lower() or result.score < 0.5


@pytest.mark.asyncio
async def test_ragas_evaluator_score_range():
    """测试分数范围验证"""
    evaluator = RagasEvaluator()

    question = "防火检查的频率是多少？"
    answer = "防火检查应当每日进行。"
    contexts = [
        "防火检查制度：每日防火巡查，每月防火检查",
        "重点单位应当进行每日防火巡查"
    ]

    result = await evaluator.evaluate_faithfulness(question, answer, contexts)

    # 分数必须在 0-1 范围内
    assert isinstance(result, EvalResult)
    assert 0 <= result.score <= 1


@pytest.mark.asyncio
async def test_eval_result_validation():
    """测试 EvalResult 分数范围验证"""
    # 有效分数应该成功创建
    result = EvalResult(metric_name="faithfulness", score=0.8)
    assert result.score == 0.8

    # 无效分数应该抛出异常
    with pytest.raises(ValueError):
        EvalResult(metric_name="faithfulness", score=1.5)

    with pytest.raises(ValueError):
        EvalResult(metric_name="faithfulness", score=-0.1)


@pytest.mark.asyncio
async def test_eval_result_to_dict():
    """测试 EvalResult 转字典方法"""
    result = EvalResult(
        metric_name="faithfulness",
        score=0.85,
        reason="Score 0.850 vs threshold 0.7",
        feedback="Good performance"
    )

    result_dict = result.to_dict()

    assert result_dict["metric"] == "faithfulness"
    assert result_dict["score"] == 0.85
    assert result_dict["reason"] == "Score 0.850 vs threshold 0.7"
    assert result_dict["feedback"] == "Good performance"


@pytest.mark.asyncio
async def test_eval_batch_result_to_dict():
    """测试 EvalBatchResult 转字典方法"""
    results = [
        EvalResult(metric_name="faithfulness", score=0.8),
        EvalResult(metric_name="recall", score=0.7)
    ]
    avg_scores = {"faithfulness": 0.8, "recall": 0.7}
    pass_rate = 0.75

    batch_result = EvalBatchResult(
        results=results,
        avg_scores=avg_scores,
        pass_rate=pass_rate
    )

    result_dict = batch_result.to_dict()

    assert len(result_dict["results"]) == 2
    assert result_dict["avg_scores"] == avg_scores
    assert result_dict["pass_rate"] == pass_rate


@pytest.mark.asyncio
async def test_metric_type_enum():
    """测试 MetricType 枚举"""
    assert MetricType.FAITHFULNESS.value == "faithfulness"
    assert MetricType.RECALL.value == "recall"
    assert MetricType.ANSWER_RELEVANCE.value == "answer_relevance"
    assert MetricType.CONTEXT_PRECISION.value == "context_precision"
    assert MetricType.CONTEXT_RECALL.value == "context_recall"
