"""Tests for MLflowTracker experiment lifecycle and guardrails.

Mocks the mlflow module at import time so mlflow does not need
to be installed in the test environment.
"""

import sys
import os
import unittest
from unittest.mock import MagicMock, patch

# --- Mock mlflow before importing mlflow_tracker ---
mock_mlflow = MagicMock()
sys.modules["mlflow"] = mock_mlflow

# Ensure the parent package is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from mlflow_tracker import MLflowTracker


class TestMLflowTrackerGuardrails(unittest.TestCase):
    """Test that log_* methods raise RuntimeError when no run is active."""

    def setUp(self):
        self.tracker = MLflowTracker(tracking_uri="http://localhost:5000")
        # _run_id is None by default after __init__

    def test_log_metric_without_active_run_raises_runtime_error(self):
        with self.assertRaises(RuntimeError) as ctx:
            self.tracker.log_metric("accuracy", 0.95)
        self.assertIn("start_experiment", str(ctx.exception))

    def test_log_params_without_active_run_raises_runtime_error(self):
        with self.assertRaises(RuntimeError) as ctx:
            self.tracker.log_params({"lr": 0.001})
        self.assertIn("start_experiment", str(ctx.exception))

    def test_log_artifact_without_active_run_raises_runtime_error(self):
        with self.assertRaises(RuntimeError) as ctx:
            self.tracker.log_artifact("/tmp/model.pkl")
        self.assertIn("start_experiment", str(ctx.exception))


class TestMLflowTrackerLifecycle(unittest.TestCase):
    """Test start/end experiment flow with mocked mlflow calls."""

    def setUp(self):
        mock_mlflow.reset_mock()
        mock_run = MagicMock()
        mock_run.info.run_id = "test-run-123"
        mock_mlflow.start_run.return_value = mock_run

    def test_start_and_end_experiment(self):
        tracker = MLflowTracker(tracking_uri="http://localhost:5000")

        # Start experiment
        run_id = tracker.start_experiment("test-exp", tags={"env": "test"})
        self.assertEqual(run_id, "test-run-123")
        self.assertEqual(tracker._run_id, "test-run-123")
        mock_mlflow.start_run.assert_called_once_with(
            experiment_name="test-exp", tags={"env": "test"}
        )

        # Log while run is active -- should not raise
        tracker.log_metric("loss", 0.42)
        mock_mlflow.log_metric.assert_called_once_with("loss", 0.42)

        tracker.log_params({"epochs": 10, "lr": 0.01})
        mock_mlflow.log_params.assert_called_once_with({"epochs": 10, "lr": 0.01})

        tracker.log_artifact("/tmp/artifact.txt")
        mock_mlflow.log_artifact.assert_called_once_with("/tmp/artifact.txt")

        # End experiment
        tracker.end_experiment()
        mock_mlflow.end_run.assert_called_once()
        self.assertIsNone(tracker._run_id)

        # After end, logging should raise again
        with self.assertRaises(RuntimeError):
            tracker.log_metric("post_end", 1.0)


if __name__ == "__main__":
    unittest.main()
