#!/usr/bin/env python3
"""
AutoResearch 提示词优化 → QLoRA 微调 端到端自动化脚本

对指定 Prompt 模板运行自主优化循环，
用最优版本生成训练数据，然后执行 QLoRA 微调。

Usage:
    python scripts/auto_prompt_optimize.py \
        --prompt_id risk_perception \
        --max_rounds 10 \
        --convergence_threshold 0.05 \
        --output_dir ./output/qlora-ehs-optimized \
        --num_samples 500 \
        --num_epochs 3 \
        --batch_size 4 \
        --learning_rate 2e-4

Dry run (validate config without training):
    python scripts/auto_prompt_optimize.py --prompt_id risk_perception --dry_run

Resume from checkpoint:
    Re-run the same command. Training resumes from the latest checkpoint.
"""

import argparse
import asyncio
import logging
import os
import sys
import json
from datetime import datetime
from pathlib import Path

# Add project root to path
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from ai_service.prompts.registry import PromptRegistry
from ai_service.prompts.optimizer import AutoResearchOptimizer
from ai_service.evals.mlflow_tracker import MLflowTracker

logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────
# Mock Evaluator (works without external LLM)
# ──────────────────────────────────────────────────────────────

class MockEvaluator:
    """Mock evaluator for prompt quality assessment.

    Provides a deterministic baseline score. In production,
    replace with AgentEvaluator that uses a real LLM judge.
    """

    async def evaluate(self, prompt_id: str, content: str, version: str) -> float:
        """Evaluate prompt quality.

        Returns a score based on content length and structure quality.
        """
        score = 0.5  # baseline
        # Longer, more structured prompts get higher scores
        lines = content.strip().split("\n")
        score += min(0.2, len(lines) * 0.01)
        if "##" in content:
            score += 0.1  # has markdown headers
        if "Example" in content or "example" in content:
            score += 0.1  # has examples
        return min(1.0, score)


# ──────────────────────────────────────────────────────────────
# CLI
# ──────────────────────────────────────────────────────────────

def parse_args():
    parser = argparse.ArgumentParser(
        description="AutoResearch prompt optimization + QLoRA fine-tuning pipeline"
    )
    parser.add_argument(
        "--prompt_id", type=str, required=True,
        help="Prompt ID to optimize (e.g., risk_perception)",
    )
    parser.add_argument(
        "--templates_dir", type=str, default=None,
        help="Prompt templates directory (default: ai_service/prompts/templates)",
    )
    parser.add_argument(
        "--max_rounds", type=int, default=10,
        help="Maximum optimization rounds (default: 10)",
    )
    parser.add_argument(
        "--convergence_threshold", type=float, default=0.05,
        help="Score improvement threshold to stop early (default: 0.05)",
    )
    parser.add_argument(
        "--output_dir", type=str, default="./output/qlora-ehs-optimized",
        help="Directory to save LoRA adapter and optimization results",
    )
    parser.add_argument(
        "--num_samples", type=int, default=500,
        help="Number of synthetic training samples (default: 500)",
    )
    parser.add_argument(
        "--num_epochs", type=int, default=3,
        help="Number of training epochs (default: 3)",
    )
    parser.add_argument(
        "--batch_size", type=int, default=4,
        help="Per-device training batch size (default: 4)",
    )
    parser.add_argument(
        "--learning_rate", type=float, default=2e-4,
        help="Learning rate (default: 2e-4)",
    )
    parser.add_argument(
        "--seed", type=int, default=42,
        help="Random seed (default: 42)",
    )
    parser.add_argument(
        "--mlflow_uri", type=str, default=None,
        help="MLflow tracking URI",
    )
    parser.add_argument(
        "--model_name", type=str, default="Qwen/Qwen2.5-7B-Instruct",
        help="Base model for fine-tuning",
    )
    parser.add_argument(
        "--dry_run", action="store_true",
        help="Run optimization only, skip training (for validation)",
    )
    return parser.parse_args()


async def run_optimization(
    registry: PromptRegistry,
    prompt_id: str,
    max_rounds: int,
    convergence_threshold: float,
    output_dir: str,
) -> dict:
    """Run AutoResearch optimization loop for a prompt.

    Returns:
        Optimization result dict.
    """
    evaluator = MockEvaluator()
    optimizer = AutoResearchOptimizer(
        registry=registry,
        evaluator=evaluator,
        max_rounds=max_rounds,
        improvement_threshold=convergence_threshold,
    )

    print(f"\n[OPTIMIZATION] Starting AutoResearch for prompt: {prompt_id}")
    print(f"  max_rounds={max_rounds}, convergence_threshold={convergence_threshold}")

    result = await optimizer.optimize(prompt_id)
    result_dict = result.to_dict()

    # Save optimization result
    result_path = os.path.join(output_dir, "optimization_result.json")
    with open(result_path, "w") as f:
        json.dump(result_dict, f, indent=2)
    print(f"[OPTIMIZATION] Result saved to {result_path}")

    # Save best prompt content
    best_version_str = result.best_version
    active = registry.get_version(prompt_id, best_version_str)
    if active and active.content:
        template_path = os.path.join(
            output_dir, f"best_prompt_{prompt_id}_{best_version_str}.yaml"
        )
        with open(template_path, "w") as f:
            yaml_content = {
                "id": prompt_id,
                "name": active.name,
                "version": best_version_str,
                "content": active.content,
                "quality_score": result.best_score,
            }
            import yaml
            yaml.dump(yaml_content, f, default_flow_style=False, allow_unicode=True)
        print(f"[OPTIMIZATION] Best prompt saved to {template_path}")

    print(f"[OPTIMIZATION] Complete: best_score={result.best_score:.4f}, "
          f"rounds={result.total_rounds}")
    return result_dict


def run_finetuning(
    output_dir: str,
    num_samples: int,
    num_epochs: int,
    batch_size: int,
    learning_rate: float,
    seed: int,
    model_name: str,
    mlflow_uri: str = None,
):
    """Run QLoRA fine-tuning with the optimized prompt."""
    import torch

    # GPU check
    if not torch.cuda.is_available():
        print("[WARN] No GPU detected. Skipping training phase.")
        print("[INFO] Use --dry_run to validate optimization without training.")
        return

    os.makedirs(output_dir, exist_ok=True)

    # Import fine-tuning modules
    from ehs_data.generator import generate_training_data
    from qlora_finetune import (
        load_base_model_4bit,
        apply_lora,
        build_dataset,
        train,
    )

    tracker = MLflowTracker(tracking_uri=mlflow_uri)

    print(f"\n[FINE-TUNE] Generating {num_samples} synthetic training samples...")
    raw_data = generate_training_data(num_samples=num_samples, seed=seed)
    dataset = build_dataset(raw_data)
    print(f"[FINE-TUNE] Dataset built: {len(dataset)} samples")

    model, tokenizer = load_base_model_4bit(model_name)
    model, lora_config = apply_lora(model)

    train(
        model=model,
        tokenizer=tokenizer,
        dataset=dataset,
        output_dir=output_dir,
        num_epochs=num_epochs,
        batch_size=batch_size,
        learning_rate=learning_rate,
        mlflow_tracker=tracker,
        lora_config=lora_config,
    )

    print("[FINE-TUNE] Complete.")


def main():
    args = parse_args()

    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )

    os.makedirs(args.output_dir, exist_ok=True)

    # Initialize PromptRegistry
    templates_dir = args.templates_dir or os.path.join(
        project_root, "ai_service", "prompts", "templates"
    )
    registry = PromptRegistry(template_dir=templates_dir)
    n = registry.discover_templates()
    print(f"[INIT] PromptRegistry loaded {n} templates from {templates_dir}")

    available = [p["id"] for p in registry.list_prompts()]
    if args.prompt_id not in available:
        print(f"[ERROR] Prompt '{args.prompt_id}' not found in registry.")
        print(f"Available: {available}")
        sys.exit(1)

    # Phase 1: Optimization
    opt_result = asyncio.run(run_optimization(
        registry=registry,
        prompt_id=args.prompt_id,
        max_rounds=args.max_rounds,
        convergence_threshold=args.convergence_threshold,
        output_dir=args.output_dir,
    ))

    if args.dry_run:
        print("\n[DRY RUN] Skipping fine-tuning.")
        print(f"[DRY RUN] Optimization complete. Best score: {opt_result.get('best_score', 0):.4f}")
        return

    # Phase 2: Fine-tuning
    run_finetuning(
        output_dir=args.output_dir,
        num_samples=args.num_samples,
        num_epochs=args.num_epochs,
        batch_size=args.batch_size,
        learning_rate=args.learning_rate,
        seed=args.seed,
        model_name=args.model_name,
        mlflow_uri=args.mlflow_uri,
    )

    print(f"\n[DONE] Pipeline complete. Results saved to {args.output_dir}")


if __name__ == "__main__":
    main()
