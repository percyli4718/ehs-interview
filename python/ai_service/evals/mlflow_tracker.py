"""
MLflow experiment tracker wrapper for EHS LLM evaluation.

Provides a thin wrapper around MLflow for tracking LLM experiments,
metrics, parameters, and artifacts.
"""

import os
from typing import Optional

import mlflow


class MLflowTracker:
    """Thin wrapper around MLflow for experiment lifecycle management."""

    def __init__(self, tracking_uri: Optional[str] = None):
        """Initialize tracker with MLflow tracking URI from env or override."""
        self.tracking_uri = tracking_uri or os.environ.get(
            "MLFLOW_TRACKING_URI", "http://localhost:5000"
        )
        self._run_id: Optional[str] = None
        mlflow.set_tracking_uri(self.tracking_uri)

    def start_experiment(self, name: str, tags: Optional[dict] = None) -> str:
        """Start a new MLflow run for the experiment."""
        run = mlflow.start_run(experiment_name=name, tags=tags or {})
        self._run_id = run.info.run_id
        return self._run_id

    def log_metric(self, key: str, value: float) -> None:
        """Log a single metric to the active run."""
        if not self._run_id:
            raise RuntimeError(
                "No active experiment. Call start_experiment() first."
            )
        mlflow.log_metric(key, value)

    def log_params(self, params: dict) -> None:
        """Log a dict of parameters to the active run."""
        if not self._run_id:
            raise RuntimeError(
                "No active experiment. Call start_experiment() first."
            )
        mlflow.log_params(params)

    def log_artifact(self, path: str) -> None:
        """Log an artifact file to the active run."""
        if not self._run_id:
            raise RuntimeError(
                "No active experiment. Call start_experiment() first."
            )
        mlflow.log_artifact(path)

    def end_experiment(self) -> None:
        """End the current MLflow run."""
        if self._run_id:
            mlflow.end_run()
            self._run_id = None


# Module-level singleton
mlflow_tracker = MLflowTracker()
