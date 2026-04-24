package com.ehs.interfaces.controller;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Mono;

import java.time.Duration;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * MLflow Controller - queries MLflow REST API for experiment/run data.
 * MLflow API: http://localhost:5001/api/2.0/mlflow/
 */
@Controller
@RequestMapping("/api/mlflow")
public class MLflowController {

    private static final Logger logger = LoggerFactory.getLogger(MLflowController.class);
    private static final Duration TIMEOUT = Duration.ofSeconds(5);

    private final WebClient mlflowClient;

    public MLflowController(
            @Value("${mlflow.url:http://localhost:5001}") String baseUrl) {

        this.mlflowClient = WebClient.builder()
                .baseUrl(baseUrl + "/api/2.0/mlflow")
                .defaultHeader("Content-Type", "application/json")
                .codecs(configurer -> configurer.defaultCodecs().maxInMemorySize(10 * 1024 * 1024))
                .build();
    }

    /**
     * List of experiments with id, name, run count.
     * GET /api/mlflow/experiments
     */
    @GetMapping("/experiments")
    public ResponseEntity<Map<String, Object>> getExperiments() {
        try {
            Mono<Map> response = mlflowClient.get()
                    .uri("/experiments/search")
                    .retrieve()
                    .bodyToMono(Map.class)
                    .timeout(TIMEOUT);

            Map result = response.block();
            if (result == null) {
                return ResponseEntity.ok(Map.of("experiments", List.of()));
            }

            @SuppressWarnings("unchecked")
            List<Map<String, Object>> experiments = (List<Map<String, Object>>) result.getOrDefault("experiments", List.of());

            List<Map<String, Object>> processed = new ArrayList<>();
            for (Map<String, Object> exp : experiments) {
                String id = (String) exp.get("experiment_id");
                processed.add(Map.of(
                        "id", id != null ? id : "",
                        "name", exp.getOrDefault("name", "unnamed"),
                        "artifact_location", exp.getOrDefault("artifact_location", ""),
                        "lifecycle_stage", exp.getOrDefault("lifecycle_stage", "active"),
                        "run_count", 0
                ));
            }

            return ResponseEntity.ok(Map.of("experiments", processed));
        } catch (Exception e) {
            logger.warn("MLflow experiments unavailable: {}", e.getMessage());
            return fallbackExperiments();
        }
    }

    /**
     * Runs for a specific experiment with params, metrics, status.
     * GET /api/mlflow/experiments/{experiment_id}/runs
     */
    @GetMapping("/experiments/{experimentId}/runs")
    public ResponseEntity<Map<String, Object>> getExperimentRuns(@PathVariable String experimentId) {
        try {
            Mono<Map> response = mlflowClient.post()
                    .uri("/runs/search")
                    .bodyValue(Map.of(
                            "experiment_ids", List.of(experimentId),
                            "max_results", 100
                    ))
                    .retrieve()
                    .bodyToMono(Map.class)
                    .timeout(TIMEOUT);

            Map result = response.block();
            if (result == null) {
                return ResponseEntity.ok(Map.of("runs", List.of()));
            }

            @SuppressWarnings("unchecked")
            List<Map<String, Object>> runs = (List<Map<String, Object>>) result.getOrDefault("runs", List.of());

            List<Map<String, Object>> processed = new ArrayList<>();
            for (Map<String, Object> run : runs) {
                @SuppressWarnings("unchecked")
                Map<String, Object> info = (Map<String, Object>) run.getOrDefault("info", Map.of());
                @SuppressWarnings("unchecked")
                Map<String, Object> data = (Map<String, Object>) run.getOrDefault("data", Map.of());

                @SuppressWarnings("unchecked")
                List<Map<String, Object>> metrics = (List<Map<String, Object>>) data.getOrDefault("metrics", List.of());
                @SuppressWarnings("unchecked")
                List<Map<String, Object>> params = (List<Map<String, Object>>) data.getOrDefault("params", List.of());

                Map<String, Object> metricsMap = new HashMap<>();
                for (Map<String, Object> m : metrics) {
                    metricsMap.put((String) m.get("key"), m.get("value"));
                }

                Map<String, String> paramsMap = new HashMap<>();
                for (Map<String, Object> p : params) {
                    paramsMap.put((String) p.get("key"), (String) p.get("value"));
                }

                processed.add(Map.of(
                        "run_id", info.getOrDefault("run_id", ""),
                        "run_uuid", info.getOrDefault("run_uuid", ""),
                        "status", info.getOrDefault("status", "UNKNOWN"),
                        "start_time", info.getOrDefault("start_time", 0),
                        "end_time", info.getOrDefault("end_time", 0),
                        "artifact_uri", info.getOrDefault("artifact_uri", ""),
                        "metrics", metricsMap,
                        "params", paramsMap
                ));
            }

            return ResponseEntity.ok(Map.of("experiment_id", experimentId, "runs", processed));
        } catch (Exception e) {
            logger.warn("MLflow runs unavailable for experiment {}: {}", experimentId, e.getMessage());
            return ResponseEntity.ok(Map.of(
                    "experiment_id", experimentId,
                    "runs", List.of(),
                    "error", "MLflow service unavailable: " + e.getMessage()
            ));
        }
    }

    /**
     * Aggregated metrics (accuracy, loss) for charting.
     * GET /api/mlflow/metrics
     */
    @GetMapping("/metrics")
    public ResponseEntity<Map<String, Object>> getMetrics() {
        try {
            // First get all experiments, then aggregate metrics from runs
            Mono<Map> expResponse = mlflowClient.get()
                    .uri("/experiments/search")
                    .retrieve()
                    .bodyToMono(Map.class)
                    .timeout(TIMEOUT);

            Map expResult = expResponse.block();
            if (expResult == null) {
                return ResponseEntity.ok(Map.of("metrics", Map.of()));
            }

            @SuppressWarnings("unchecked")
            List<Map<String, Object>> experiments = (List<Map<String, Object>>) expResult.getOrDefault("experiments", List.of());

            // Aggregate metrics across all experiments
            Map<String, List<Map<String, Object>>> timeSeries = new HashMap<>();
            List<Map<String, Object>> summaryMetrics = new ArrayList<>();

            for (Map<String, Object> exp : experiments) {
                String expId = (String) exp.get("experiment_id");
                if (expId == null) continue;

                try {
                    Mono<Map> runsResponse = mlflowClient.post()
                            .uri("/runs/search")
                            .bodyValue(Map.of(
                                    "experiment_ids", List.of(expId),
                                    "max_results", 50
                            ))
                            .retrieve()
                            .bodyToMono(Map.class)
                            .timeout(TIMEOUT);

                    Map runsResult = runsResponse.block();
                    if (runsResult == null) continue;

                    @SuppressWarnings("unchecked")
                    List<Map<String, Object>> runs = (List<Map<String, Object>>) runsResult.getOrDefault("runs", List.of());

                    for (Map<String, Object> run : runs) {
                        @SuppressWarnings("unchecked")
                        Map<String, Object> data = (Map<String, Object>) run.getOrDefault("data", Map.of());
                        @SuppressWarnings("unchecked")
                        Map<String, Object> info = (Map<String, Object>) run.getOrDefault("info", Map.of());

                        @SuppressWarnings("unchecked")
                        List<Map<String, Object>> metrics = (List<Map<String, Object>>) data.getOrDefault("metrics", List.of());

                        for (Map<String, Object> m : metrics) {
                            String key = (String) m.get("key");
                            double value = ((Number) m.get("value")).doubleValue();

                            timeSeries.computeIfAbsent(key, k -> new ArrayList<>()).add(Map.of(
                                    "run_id", info.getOrDefault("run_id", ""),
                                    "experiment", exp.getOrDefault("name", "unknown"),
                                    "value", value,
                                    "timestamp", System.currentTimeMillis()
                            ));
                        }

                        // Build summary
                        Map<String, Object> metricMap = new HashMap<>();
                        for (Map<String, Object> m : metrics) {
                            metricMap.put((String) m.get("key"), m.get("value"));
                        }
                        summaryMetrics.add(Map.of(
                                "run_id", info.getOrDefault("run_id", ""),
                                "experiment", exp.getOrDefault("name", "unknown"),
                                "metrics", metricMap
                        ));
                    }
                } catch (Exception e) {
                    logger.debug("Failed to fetch runs for experiment {}: {}", expId, e.getMessage());
                }
            }

            return ResponseEntity.ok(Map.of(
                    "time_series", timeSeries,
                    "run_summaries", summaryMetrics
            ));
        } catch (Exception e) {
            logger.warn("MLflow metrics unavailable: {}", e.getMessage());
            return fallbackMetrics();
        }
    }

    // ─── Fallback data ───────────────────────────────────────────

    private ResponseEntity<Map<String, Object>> fallbackExperiments() {
        return ResponseEntity.ok(Map.of(
                "experiments", List.of(
                        Map.of(
                                "id", "1",
                                "name", "ehs-qlora-finetune",
                                "artifact_location", "/mlruns/1",
                                "lifecycle_stage", "active",
                                "run_count", 0
                        ),
                        Map.of(
                                "id", "2",
                                "name", "prompt-optimization",
                                "artifact_location", "/mlruns/2",
                                "lifecycle_stage", "active",
                                "run_count", 0
                        )
                ),
                "error", "MLflow service unavailable, returning static data",
                "fallback", true
        ));
    }

    private ResponseEntity<Map<String, Object>> fallbackMetrics() {
        return ResponseEntity.ok(Map.of(
                "time_series", Map.of(
                        "train_loss", List.of(
                                Map.of("run_id", "run-abc123", "experiment", "ehs-qlora-finetune", "value", 0.0345, "timestamp", System.currentTimeMillis()),
                                Map.of("run_id", "run-def456", "experiment", "ehs-qlora-finetune", "value", 0.0234, "timestamp", System.currentTimeMillis())
                        ),
                        "eval_loss", List.of(
                                Map.of("run_id", "run-abc123", "experiment", "ehs-qlora-finetune", "value", 0.0421, "timestamp", System.currentTimeMillis()),
                                Map.of("run_id", "run-def456", "experiment", "ehs-qlora-finetune", "value", 0.0312, "timestamp", System.currentTimeMillis())
                        ),
                        "faithfulness", List.of(
                                Map.of("run_id", "run-ghi789", "experiment", "prompt-optimization", "value", 0.87, "timestamp", System.currentTimeMillis())
                        )
                ),
                "run_summaries", List.of(
                        Map.of("run_id", "run-abc123", "experiment", "ehs-qlora-finetune",
                                "metrics", Map.of("train_loss", 0.0345, "eval_loss", 0.0421, "perplexity", 18.2)),
                        Map.of("run_id", "run-def456", "experiment", "ehs-qlora-finetune",
                                "metrics", Map.of("train_loss", 0.0234, "eval_loss", 0.0312, "perplexity", 12.5)),
                        Map.of("run_id", "run-ghi789", "experiment", "prompt-optimization",
                                "metrics", Map.of("faithfulness", 0.87, "context_recall", 0.82, "answer_relevance", 0.91))
                ),
                "error", "MLflow service unavailable, returning static data",
                "fallback", true
        ));
    }
}
