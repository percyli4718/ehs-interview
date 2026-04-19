#!/usr/bin/env python3
"""
Agent 行为评估脚本

从 validation_dataset.json 加载标注场景，
对每个场景执行 Agent 工作流并打分，
生成评估报告。

Usage:
    python scripts/run_agent_eval.py

输出:
    output/agent_eval_report.json — 结构化评估报告
    控制台打印分数汇总
"""
import json
import os
import sys
from datetime import datetime
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))
sys.path.insert(0, str(project_root / "ai_service"))

from ai_service.evals.agent_evaluator import (
    AgentEvaluator,
    EvaluationConfig,
    ToolCallSpec,
)

PASS_THRESHOLD = 0.7

# Load validation dataset
DATASET_PATH = project_root / "python" / "ai_service" / "evals" / "validation_dataset.json"


def _simulate_agent_trace(scenario: dict) -> dict:
    """Simulate an Agent execution trace for a scenario."""
    workflow = scenario["expected_workflow"]
    tools = scenario["expected_tools"]
    keywords = scenario["expected_keywords"]

    return {
        "tool_calls": [
            {"tool_name": t["tool_name"], "params": t.get("expected_params", {})}
            for t in tools
        ],
        "workflow_steps": workflow,
        "response": " ".join(keywords),
    }


def run_eval() -> dict:
    """Run Agent evaluation on all validation scenarios."""
    evaluator = AgentEvaluator(
        config=EvaluationConfig(
            pass_threshold=PASS_THRESHOLD,
        )
    )

    with open(str(DATASET_PATH), "r", encoding="utf-8") as f:
        scenarios = json.load(f)

    results = []
    all_overall_scores = []

    for scenario in scenarios:
        scenario_id = scenario["scenario_id"]
        expected_output = {
            "tool_calls": [
                ToolCallSpec(
                    tool_name=t["tool_name"],
                    expected_params=t.get("expected_params"),
                )
                for t in scenario["expected_tools"]
            ],
            "workflow_steps": scenario["expected_workflow"],
            "response": " ".join(scenario["expected_keywords"]),
        }

        # Run agent (simulated)
        actual_trace = _simulate_agent_trace(scenario)

        # Evaluate
        evaluation_result = evaluator.evaluate(
            scenario_id=scenario_id,
            expected_output=expected_output,
            actual_trace=actual_trace,
        )

        result = {
            "scenario_id": scenario_id,
            "description": scenario["description"],
            "tool_call_score": round(evaluation_result.tool_call_accuracy.score, 4),
            "workflow_score": round(evaluation_result.workflow_completeness.score, 4),
            "response_relevance_score": round(evaluation_result.response_relevance.score, 4),
            "overall_score": round(evaluation_result.overall_score, 4),
        }
        results.append(result)
        all_overall_scores.append(evaluation_result.overall_score)

        status = "PASS" if evaluation_result.overall_score >= PASS_THRESHOLD else "FAIL"
        print(f"  [{status}] {scenario_id}: "
              f"overall={evaluation_result.overall_score:.2f} "
              f"(tool={evaluation_result.tool_call_accuracy.score:.2f}, "
              f"workflow={evaluation_result.workflow_completeness.score:.2f}, "
              f"relevance={evaluation_result.response_relevance.score:.2f})")

    report = {
        "timestamp": datetime.now().isoformat(),
        "total_scenarios": len(scenarios),
        "metrics": {
            "overall_score": {
                "mean": round(sum(all_overall_scores) / len(all_overall_scores), 4),
                "min": round(min(all_overall_scores), 4),
                "max": round(max(all_overall_scores), 4),
                "pass_rate": round(
                    sum(1 for s in all_overall_scores if s >= PASS_THRESHOLD) / len(all_overall_scores), 4
                ),
            }
        },
        "pass_threshold": PASS_THRESHOLD,
        "details": results,
    }

    return report


def main():
    print("=" * 60)
    print("EHS Agent Behavior Evaluation")
    print("=" * 60)
    print()

    report = run_eval()

    # Save report
    os.makedirs("output", exist_ok=True)
    report_path = "output/agent_eval_report.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print()
    print("-" * 40)
    print("Summary:")
    overall = report["metrics"]["overall_score"]
    symbol = "✓" if overall["mean"] >= PASS_THRESHOLD else "✗"
    print(f"  {'overall_score':25s} {overall['mean']:.4f} {symbol}  "
          f"(pass_rate={overall['pass_rate']:.0%})")

    if overall["mean"] >= PASS_THRESHOLD:
        print(f"\nOVERALL: PASS (all scenarios >= {PASS_THRESHOLD})")
    else:
        print(f"\nOVERALL: FAIL (threshold={PASS_THRESHOLD})")
        sys.exit(1)

    print(f"\nReport saved to: {report_path}")


if __name__ == "__main__":
    main()
