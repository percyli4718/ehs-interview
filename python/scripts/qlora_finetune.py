#!/usr/bin/env python3
"""
QLoRA 4-bit quantization + LoRA fine-tuning script for EHS security domain knowledge injection.

Uses bitsandbytes 4-bit NF4 quantization to load base model with low memory,
applies LoRA adapters, generates synthetic EHS training data, trains with SFTTrainer,
and logs experiment metrics to MLflow.

Usage:
    python scripts/qlora_finetune.py \
        --model_name Qwen/Qwen2.5-7B-Instruct \
        --output_dir ./output/qlora-ehs \
        --num_epochs 3 \
        --batch_size 4 \
        --learning_rate 2e-4

Resume from checkpoint:
    Re-run the same command. If output_dir contains checkpoint files, training resumes automatically.
"""

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

import torch
from datasets import Dataset
from peft import LoraConfig, prepare_model_for_kbit_training, get_peft_model
from transformers import (
    AutoModelForCausalLM,
    AutoTokenizer,
    BitsAndBytesConfig,
)
from trl import SFTConfig, SFTTrainer

# Add project root to path for MLflowTracker import
project_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(project_root))

from ai_service.evals.mlflow_tracker import MLflowTracker

# Add scripts dir to path for generator import
scripts_dir = Path(__file__).resolve().parent
sys.path.insert(0, str(scripts_dir))

from ehs_data.generator import (
    generate_training_data,
    format_for_sft,
)


# ──────────────────────────────────────────────────────────────
# Model Loading & LoRA Setup
# ──────────────────────────────────────────────────────────────

def load_base_model_4bit(model_name: str):
    """Load base model with 4-bit NF4 quantization.

    Args:
        model_name: HuggingFace model identifier.

    Returns:
        Tuple of (model, tokenizer).
    """
    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_compute_dtype=torch.bfloat16,
        bnb_4bit_use_double_quant=True,
    )

    print(f"[INFO] Loading base model: {model_name} (4-bit NF4)")
    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
        tokenizer.padding_side = "right"

    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        quantization_config=bnb_config,
        device_map="auto",
        trust_remote_code=True,
    )

    model = prepare_model_for_kbit_training(model)
    return model, tokenizer


def apply_lora(model, lora_rank: int = 16, lora_alpha: int = 32, lora_dropout: float = 0.05):
    """Apply LoRA adapters to the model.

    Args:
        model: The base model (already prepared for k-bit training).
        lora_rank: LoRA rank dimension.
        lora_alpha: LoRA scaling factor.
        lora_dropout: Dropout probability for LoRA layers.

    Returns:
        Tuple of (model with LoRA adapters, lora_config).
    """
    target_modules = ["q_proj", "v_proj", "k_proj", "o_proj"]

    lora_config = LoraConfig(
        r=lora_rank,
        lora_alpha=lora_alpha,
        lora_dropout=lora_dropout,
        target_modules=target_modules,
        task_type="CAUSAL_LM",
        bias="none",
    )

    print(f"[INFO] Applying LoRA config: rank={lora_rank}, alpha={lora_alpha}, "
          f"dropout={lora_dropout}, targets={target_modules}")
    model = get_peft_model(model, lora_config)
    model.print_trainable_parameters()
    return model, lora_config


# ──────────────────────────────────────────────────────────────
# Training
# ──────────────────────────────────────────────────────────────

def build_dataset(samples):
    """Convert raw samples into a HuggingFace Dataset with formatted text."""
    texts = [format_for_sft(s) for s in samples]
    return Dataset.from_dict({"text": texts})


def train(
    model,
    tokenizer,
    dataset: Dataset,
    output_dir: str,
    num_epochs: int = 3,
    batch_size: int = 4,
    learning_rate: float = 2e-4,
    mlflow_tracker: MLflowTracker = None,
    lora_config = None,
):
    """Run SFT training with MLflow logging.

    Args:
        model: PeftModel with LoRA adapters.
        tokenizer: Corresponding tokenizer.
        dataset: HuggingFace Dataset with 'text' column.
        output_dir: Directory to save checkpoints and final adapter.
        num_epochs: Number of training epochs.
        batch_size: Per-device training batch size.
        learning_rate: Learning rate for optimizer.
        mlflow_tracker: MLflowTracker instance for experiment logging.
    """
    run_name = f"qlora-ehs-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

    training_args = SFTConfig(
        output_dir=output_dir,
        num_train_epochs=num_epochs,
        per_device_train_batch_size=batch_size,
        gradient_accumulation_steps=2,
        learning_rate=learning_rate,
        bf16=True,  # matches bfloat16 compute dtype in 4-bit quantization
        logging_steps=10,
        save_strategy="epoch",
        save_total_limit=3,
        optim="paged_adamw_8bit",
        lr_scheduler_type="cosine",
        warmup_ratio=0.05,
        max_seq_length=2048,
        packing=False,
        report_to="none",  # We use MLflow directly
        run_name=run_name,
        remove_unused_columns=True,
    )

    print(f"[INFO] Starting training: epochs={num_epochs}, batch_size={batch_size}, "
          f"lr={learning_rate}")

    trainer = SFTTrainer(
        model=model,
        tokenizer=tokenizer,
        train_dataset=dataset,
        args=training_args,
    )

    # Resume from checkpoint if available
    resume_from_checkpoint = _find_checkpoint(output_dir)
    if resume_from_checkpoint:
        print(f"[INFO] Resuming from checkpoint: {resume_from_checkpoint}")

    # Train
    train_result = trainer.train(resume_from_checkpoint=resume_from_checkpoint)

    # Log to MLflow
    if mlflow_tracker:
        lora_params = {}
        if lora_config is not None:
            lora_params = {
                "lora_rank": lora_config.r,
                "lora_alpha": lora_config.lora_alpha,
                "lora_dropout": lora_config.lora_dropout,
            }
        _log_to_mlflow(mlflow_tracker, train_result, output_dir, {
            "model": model.config._name_or_path,
            "num_epochs": num_epochs,
            "batch_size": batch_size,
            "learning_rate": learning_rate,
            **lora_params,
            "dataset_size": len(dataset),
        })

    # Save final adapter
    model.save_pretrained(output_dir)
    tokenizer.save_pretrained(output_dir)
    print(f"[INFO] LoRA adapter saved to {output_dir}")

    return train_result


def _find_checkpoint(output_dir: str):
    """Find the latest checkpoint directory for resume."""
    if not os.path.isdir(output_dir):
        return None
    checkpoints = sorted(
        [
            d for d in os.listdir(output_dir)
            if d.startswith("checkpoint-")
        ],
        key=lambda x: int(x.split("-")[-1]),
    )
    if checkpoints:
        return os.path.join(output_dir, checkpoints[-1])
    return None


def _log_to_mlflow(tracker: MLflowTracker, train_result, output_dir: str, params: dict):
    """Log training results to MLflow."""
    try:
        tracker.start_experiment(
            name="qlora-ehs-finetune",
            tags={"domain": "ehs", "method": "qlora"},
        )
        tracker.log_params(params)
        tracker.log_metric("train_loss", train_result.metrics.get("train_loss", 0))
        tracker.log_metric("train_runtime", train_result.metrics.get("train_runtime", 0))
        tracker.log_metric("train_samples_per_second",
                           train_result.metrics.get("train_samples_per_second", 0))
        tracker.log_metric("final_train_loss", train_result.metrics.get("loss", 0))

        # Log adapter config as artifact
        adapter_config = os.path.join(output_dir, "adapter_config.json")
        if os.path.exists(adapter_config):
            tracker.log_artifact(adapter_config)

        tracker.end_experiment()
        print("[INFO] Metrics logged to MLflow")
    except Exception as e:
        print(f"[WARN] MLflow logging failed (non-fatal): {e}")


# ──────────────────────────────────────────────────────────────
# CLI Entry Point
# ──────────────────────────────────────────────────────────────

def parse_args():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="QLoRA fine-tuning for EHS security domain knowledge injection"
    )
    parser.add_argument(
        "--model_name",
        type=str,
        default="Qwen/Qwen2.5-7B-Instruct",
        help="HuggingFace base model name or path (default: Qwen/Qwen2.5-7B-Instruct)",
    )
    parser.add_argument(
        "--output_dir",
        type=str,
        default="./output/qlora-ehs",
        help="Directory to save LoRA adapter weights (default: ./output/qlora-ehs)",
    )
    parser.add_argument(
        "--num_epochs",
        type=int,
        default=3,
        help="Number of training epochs (default: 3)",
    )
    parser.add_argument(
        "--batch_size",
        type=int,
        default=4,
        help="Per-device training batch size (default: 4)",
    )
    parser.add_argument(
        "--learning_rate",
        type=float,
        default=2e-4,
        help="Learning rate (default: 2e-4)",
    )
    parser.add_argument(
        "--num_samples",
        type=int,
        default=500,
        help="Number of synthetic training samples to generate (default: 500)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for data generation (default: 42)",
    )
    parser.add_argument(
        "--mlflow_uri",
        type=str,
        default=None,
        help="MLflow tracking URI (default: env MLFLOW_TRACKING_URI or localhost:5000)",
    )
    parser.add_argument(
        "--dry_run",
        action="store_true",
        help="Generate data and print config without training (useful for validation)",
    )
    return parser.parse_args()


def main():
    """Main entry point for QLoRA fine-tuning."""
    args = parse_args()

    # GPU check
    if not torch.cuda.is_available():
        print("[WARN] No GPU detected. QLoRA training requires CUDA.")
        print("[INFO] Use --dry_run to validate data generation and config without training.")
        if not args.dry_run:
            sys.exit(1)

    # Create output directory
    os.makedirs(args.output_dir, exist_ok=True)

    # Initialize MLflow tracker
    tracker = MLflowTracker(tracking_uri=args.mlflow_uri)

    # Generate training data
    print(f"[INFO] Generating {args.num_samples} synthetic EHS training samples...")
    raw_data = generate_training_data(num_samples=args.num_samples, seed=args.seed)
    dataset = build_dataset(raw_data)
    print(f"[INFO] Dataset built: {len(dataset)} samples")

    # Print a few examples
    for i, sample in enumerate(raw_data[:3]):
        print(f"\n[Sample {i + 1}]")
        print(f"  Q: {sample['instruction'][:80]}...")
        print(f"  A: {sample['response'][:80]}...")

    if args.dry_run:
        print("\n[DRY RUN] Skipping model loading and training.")
        print(f"[DRY RUN] Config: model={args.model_name}, epochs={args.num_epochs}, "
              f"batch_size={args.batch_size}, lr={args.learning_rate}")

        # Still log to MLflow for config validation
        try:
            tracker.start_experiment(name="qlora-ehs-finetune-dryrun")
            tracker.log_params({
                "model": args.model_name,
                "num_epochs": args.num_epochs,
                "batch_size": args.batch_size,
                "learning_rate": args.learning_rate,
                "num_samples": args.num_samples,
            })
            tracker.log_metric("dataset_size", len(dataset))
            tracker.end_experiment()
            print("[DRY RUN] Config logged to MLflow successfully.")
        except Exception as e:
            print(f"[WARN] MLflow dry-run logging failed: {e}")
        return

    # Load model with 4-bit quantization
    model, tokenizer = load_base_model_4bit(args.model_name)

    # Apply LoRA
    model, lora_config = apply_lora(model)

    # Train
    train(
        model=model,
        tokenizer=tokenizer,
        dataset=dataset,
        output_dir=args.output_dir,
        num_epochs=args.num_epochs,
        batch_size=args.batch_size,
        learning_rate=args.learning_rate,
        mlflow_tracker=tracker,
        lora_config=lora_config,
    )

    print("[DONE] QLoRA fine-tuning complete.")


if __name__ == "__main__":
    main()
