package com.ehs.interfaces.controller;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.Resource;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Mono;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.Duration;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;

/**
 * LLMOps Aggregation Controller - combines LangFuse + MLflow + local Ragas eval data.
 * Provides cost analysis, ROI, trace visualization, and performance metrics.
 */
@Controller
@RequestMapping("/api/llmops")
public class LLMOpsController {

    private static final Logger logger = LoggerFactory.getLogger(LLMOpsController.class);
    private static final Duration TIMEOUT = Duration.ofSeconds(5);

    // Human agent cost: ~¥50/hour
    private static final double HUMAN_AGENT_COST_PER_HOUR = 50.0;
    // Average tasks an AI-assisted agent handles per hour
    private static final double TASKS_PER_HOUR = 6.0;

    private final WebClient langfuseClient;
    private final WebClient mlflowClient;
    private final Path ragasReportPath;
    private final Path promptsDir;
    private final Path costAlertsPath;
    private final com.fasterxml.jackson.databind.ObjectMapper objectMapper;

    public LLMOpsController(
            @Value("${langfuse.url:http://localhost:3001}") String langfuseUrl,
            @Value("${langfuse.public-key:}") String publicKey,
            @Value("${langfuse.secret-key:}") String secretKey,
            @Value("${mlflow.url:http://localhost:5001}") String mlflowUrl) {

        String authHeader = buildBasicAuth(publicKey, secretKey);

        this.langfuseClient = WebClient.builder()
                .baseUrl(langfuseUrl)
                .defaultHeader("Authorization", authHeader)
                .defaultHeader("Content-Type", "application/json")
                .codecs(configurer -> configurer.defaultCodecs().maxInMemorySize(10 * 1024 * 1024))
                .build();

        this.mlflowClient = WebClient.builder()
                .baseUrl(mlflowUrl + "/api/2.0/mlflow")
                .defaultHeader("Content-Type", "application/json")
                .codecs(configurer -> configurer.defaultCodecs().maxInMemorySize(10 * 1024 * 1024))
                .build();

        this.ragasReportPath = Paths.get("output/ragas_eval_report.json");
        this.promptsDir = Paths.get("output/prompts");
        this.costAlertsPath = Paths.get("backend/config/llmops-cost-alerts.json");
        this.objectMapper = new com.fasterxml.jackson.databind.ObjectMapper();
    }

    private String buildBasicAuth(String publicKey, String secretKey) {
        if (publicKey != null && !publicKey.isEmpty() && secretKey != null && !secretKey.isEmpty()) {
            String credentials = publicKey + ":" + secretKey;
            return "Basic " + java.util.Base64.getEncoder().encodeToString(credentials.getBytes());
        }
        return "";
    }

    /**
     * LLM cost analysis (total cost, cost per model, cost trend).
     * GET /api/llmops/cost
     */
    @GetMapping("/cost")
    public ResponseEntity<Map<String, Object>> getCost() {
        Map<String, Object> costData = fetchLangFuseCost();
        List<Map<String, Object>> ragasScores = loadRagasMetrics();

        return ResponseEntity.ok(Map.of(
                "total_cost_usd", costData.getOrDefault("total_cost_usd", 0.0),
                "cost_by_model", costData.getOrDefault("cost_by_model", Map.of()),
                "cost_by_day", costData.getOrDefault("cost_by_day", Map.of()),
                "total_input_tokens", costData.getOrDefault("total_input_tokens", 0L),
                "total_output_tokens", costData.getOrDefault("total_output_tokens", 0L),
                "ragas_metrics", ragasScores,
                "timestamp", LocalDateTime.now(ZoneOffset.UTC).format(DateTimeFormatter.ISO_LOCAL_DATE_TIME)
        ));
    }

    /**
     * ROI calculation - compare LLM cost vs estimated human labor cost.
     * GET /api/llmops/roi
     * ROI = (Human cost saved - LLM cost) / LLM cost * 100
     */
    @GetMapping("/roi")
    public ResponseEntity<Map<String, Object>> getRoi() {
        Map<String, Object> costData = fetchLangFuseCost();
        double totalLlmCost = ((Number) costData.getOrDefault("total_cost_usd", 0.0)).doubleValue();
        long totalTokens = ((Number) costData.getOrDefault("total_output_tokens", 0L)).longValue();
        long totalTraces = ((Number) costData.getOrDefault("total_traces", 0L)).longValue();

        // Estimate: each trace = one task handled by AI
        // Assume ~10 min per task for a human agent = 1/6 hour
        double estimatedHumanHours = totalTraces * (1.0 / TASKS_PER_HOUR);
        double humanCostSaved = estimatedHumanHours * HUMAN_AGENT_COST_PER_HOUR;

        double roi;
        if (totalLlmCost > 0) {
            roi = (humanCostSaved - totalLlmCost) / totalLlmCost * 100.0;
        } else {
            roi = 0.0;
        }

        // Daily ROI breakdown from cost_by_day
        @SuppressWarnings("unchecked")
        Map<String, Double> costByDay = (Map<String, Double>) costData.getOrDefault("cost_by_day", Map.of());
        List<Map<String, Object>> dailyRoi = new ArrayList<>();
        for (Map.Entry<String, Double> entry : costByDay.entrySet()) {
            String day = entry.getKey();
            double dayCost = entry.getValue();
            // Roughly distribute traces per day
            double dayHumanCost = dayCost > 0 ? humanCostSaved * (dayCost / totalLlmCost) : 0;
            double dayRoi = dayCost > 0 ? (dayHumanCost - dayCost) / dayCost * 100.0 : 0;
            dailyRoi.add(Map.of(
                    "date", day,
                    "llm_cost_usd", Math.round(dayCost * 10000.0) / 10000.0,
                    "human_cost_saved", Math.round(dayHumanCost * 100.0) / 100.0,
                    "roi_percent", Math.round(dayRoi * 100.0) / 100.0
            ));
        }

        return ResponseEntity.ok(Map.of(
                "roi_percent", Math.round(roi * 100.0) / 100.0,
                "total_llm_cost_usd", Math.round(totalLlmCost * 10000.0) / 10000.0,
                "estimated_human_cost_saved", Math.round(humanCostSaved * 100.0) / 100.0,
                "estimated_human_hours_saved", Math.round(estimatedHumanHours * 10.0) / 10.0,
                "total_traces", totalTraces,
                "daily_roi", dailyRoi,
                "assumptions", Map.of(
                        "human_agent_cost_per_hour_yuan", HUMAN_AGENT_COST_PER_HOUR,
                        "tasks_per_hour", TASKS_PER_HOUR,
                        "hours_per_task", 1.0 / TASKS_PER_HOUR
                ),
                "timestamp", LocalDateTime.now(ZoneOffset.UTC).format(DateTimeFormatter.ISO_LOCAL_DATE_TIME)
        ));
    }

    /**
     * Trace chain visualization data.
     * GET /api/llmops/traces
     */
    @GetMapping("/traces")
    public ResponseEntity<Map<String, Object>> getTraces() {
        List<Map<String, Object>> traces = fetchLangFuseTraces();
        List<Map<String, Object>> ragasMetrics = loadRagasMetrics();

        // Build trace chain (nodes + edges for visualization)
        List<Map<String, Object>> nodes = new ArrayList<>();
        List<Map<String, Object>> edges = new ArrayList<>();

        for (int i = 0; i < traces.size(); i++) {
            Map<String, Object> trace = traces.get(i);
            String traceType = inferTraceType(trace);

            nodes.add(Map.of(
                    "id", trace.getOrDefault("id", "trace-" + i),
                    "label", trace.getOrDefault("name", "unnamed"),
                    "type", traceType,
                    "latency_ms", trace.getOrDefault("latency_ms", 0L),
                    "tokens", trace.getOrDefault("tokens", 0L),
                    "cost_usd", trace.getOrDefault("cost_usd", 0.0),
                    "status", trace.getOrDefault("status", "success"),
                    "timestamp", trace.getOrDefault("timestamp", "")
            ));

            // Link sequential traces
            if (i > 0) {
                edges.add(Map.of(
                        "source", traces.get(i - 1).getOrDefault("id", "trace-" + (i - 1)),
                        "target", trace.getOrDefault("id", "trace-" + i),
                        "type", "sequential"
                ));
            }
        }

        return ResponseEntity.ok(Map.of(
                "nodes", nodes,
                "edges", edges,
                "total_traces", traces.size(),
                "ragas_metrics", ragasMetrics,
                "timestamp", LocalDateTime.now(ZoneOffset.UTC).format(DateTimeFormatter.ISO_LOCAL_DATE_TIME)
        ));
    }

    /**
     * Performance metrics (latency percentiles, throughput).
     * GET /api/llmops/performance
     */
    @GetMapping("/performance")
    public ResponseEntity<Map<String, Object>> getPerformance() {
        List<Map<String, Object>> traces = fetchLangFuseTraces();
        List<Long> latencies = new ArrayList<>();

        for (Map<String, Object> trace : traces) {
            Object latency = trace.get("latency_ms");
            if (latency instanceof Number) {
                long lat = ((Number) latency).longValue();
                if (lat > 0) {
                    latencies.add(lat);
                }
            }
        }

        // Compute percentiles
        double p50 = percentile(latencies, 50);
        double p90 = percentile(latencies, 90);
        double p95 = percentile(latencies, 95);
        double p99 = percentile(latencies, 99);
        double avg = latencies.isEmpty() ? 0 : latencies.stream().mapToLong(Long::longValue).average().orElse(0);

        // Throughput: traces per time window
        long throughputPerHour = 0;
        if (!latencies.isEmpty()) {
            // Count traces in last 24h window
            throughputPerHour = (long) (traces.size() / 24.0);
        }

        // Latency distribution by trace type
        Map<String, List<Long>> latencyByType = new HashMap<>();
        for (Map<String, Object> trace : traces) {
            Object latency = trace.get("latency_ms");
            if (latency instanceof Number) {
                long lat = ((Number) latency).longValue();
                if (lat > 0) {
                    String type = inferTraceType(trace);
                    latencyByType.computeIfAbsent(type, k -> new ArrayList<>()).add(lat);
                }
            }
        }

        Map<String, Map<String, Double>> latencyByTypeSummary = new HashMap<>();
        for (Map.Entry<String, List<Long>> entry : latencyByType.entrySet()) {
            List<Long> lats = entry.getValue();
            latencyByTypeSummary.put(entry.getKey(), Map.of(
                    "p50", percentile(lats, 50),
                    "p90", percentile(lats, 90),
                    "p95", percentile(lats, 95),
                    "avg", lats.stream().mapToLong(Long::longValue).average().orElse(0)
            ));
        }

        return ResponseEntity.ok(Map.of(
                "latency_percentiles", Map.of(
                        "p50_ms", Math.round(p50 * 100.0) / 100.0,
                        "p90_ms", Math.round(p90 * 100.0) / 100.0,
                        "p95_ms", Math.round(p95 * 100.0) / 100.0,
                        "p99_ms", Math.round(p99 * 100.0) / 100.0,
                        "avg_ms", Math.round(avg * 100.0) / 100.0
                ),
                "throughput_per_hour", throughputPerHour,
                "total_traces_analyzed", latencies.size(),
                "latency_by_type", latencyByTypeSummary,
                "timestamp", LocalDateTime.now(ZoneOffset.UTC).format(DateTimeFormatter.ISO_LOCAL_DATE_TIME)
        ));
    }

    // ─── Evaluation ───────────────────────────────────────────────

    /**
     * Trigger a Ragas evaluation job.
     * POST /api/llmops/eval/trigger
     */
    @PostMapping("/eval/trigger")
    public ResponseEntity<Map<String, Object>> triggerEval(@RequestBody Map<String, Object> request) {
        String evalId = UUID.randomUUID().toString();
        LocalDateTime startedAt = LocalDateTime.now(ZoneOffset.UTC);

        @SuppressWarnings("unchecked")
        List<String> metrics = (List<String>) request.getOrDefault("metrics", List.of());
        String dataset = (String) request.getOrDefault("dataset", "default");
        String llmModel = (String) request.getOrDefault("llm_model", "qwen3.5-omni-plus");
        String embeddingModel = (String) request.getOrDefault("embedding_model", "bge-m3");

        // Run Python eval script asynchronously
        CompletableFuture.runAsync(() -> {
            try {
                // Write eval config for the Python script to consume
                Path evalConfigDir = Paths.get("output/eval_configs");
                Files.createDirectories(evalConfigDir);
                Path evalConfigFile = evalConfigDir.resolve(evalId + ".json");

                Map<String, Object> evalConfig = new LinkedHashMap<>();
                evalConfig.put("eval_id", evalId);
                evalConfig.put("dataset", dataset);
                evalConfig.put("metrics", metrics);
                evalConfig.put("llm_model", llmModel);
                evalConfig.put("embedding_model", embeddingModel);
                evalConfig.put("started_at", startedAt.format(DateTimeFormatter.ISO_LOCAL_DATE_TIME));

                objectMapper.writerWithDefaultPrettyPrinter().writeValue(evalConfigFile.toFile(), evalConfig);

                // Build the Python command with environment variables for config
                List<String> command = new ArrayList<>();
                command.add("python");
                command.add("-m");
                command.add("ai_service.rag.eval");
                command.add("--config");
                command.add(evalConfigFile.toString());

                ProcessBuilder pb = new ProcessBuilder(command);
                pb.directory(Paths.get(".").toAbsolutePath().toFile());
                pb.redirectErrorStream(true);
                pb.environment().put("RAGAS_EVAL_ID", evalId);
                pb.environment().put("RAGAS_DATASET", dataset);
                pb.environment().put("RAGAS_LLM_MODEL", llmModel);
                pb.environment().put("RAGAS_EMBEDDING_MODEL", embeddingModel);
                pb.environment().put("RAGAS_METRICS", String.join(",", metrics));

                logger.info("Starting Ragas eval {} with command: {}", evalId, command);
                Process process = pb.start();

                // Wait for process to complete (with timeout)
                boolean finished = process.waitFor(600, java.util.concurrent.TimeUnit.SECONDS);

                Path reportPath = Paths.get("output/ragas_eval_latest.json");
                if (finished && process.exitValue() == 0) {
                    logger.info("Ragas eval {} completed successfully", evalId);
                    if (Files.exists(reportPath)) {
                        String reportJson = Files.readString(reportPath);
                        Map<String, Object> report = objectMapper.readValue(reportJson, Map.class);
                        report.put("eval_id", evalId);
                        report.put("completed_at", LocalDateTime.now(ZoneOffset.UTC)
                                .format(DateTimeFormatter.ISO_LOCAL_DATE_TIME));
                        objectMapper.writerWithDefaultPrettyPrinter()
                                .writeValue(reportPath.toFile(), report);
                    }
                } else {
                    logger.warn("Ragas eval {} failed or timed out (exit={})", evalId,
                            finished ? process.exitValue() : -1);
                    // Write failure record
                    Map<String, Object> failure = new LinkedHashMap<>();
                    failure.put("eval_id", evalId);
                    failure.put("status", finished ? "failed" : "timeout");
                    failure.put("exit_code", finished ? process.exitValue() : null);
                    failure.put("completed_at", LocalDateTime.now(ZoneOffset.UTC)
                            .format(DateTimeFormatter.ISO_LOCAL_DATE_TIME));
                    objectMapper.writerWithDefaultPrettyPrinter()
                            .writeValue(reportPath.toFile(), failure);
                }
            } catch (Exception e) {
                logger.error("Ragas eval {} threw exception: {}", evalId, e.getMessage());
                try {
                    Path reportPath = Paths.get("output/ragas_eval_latest.json");
                    Map<String, Object> failure = new LinkedHashMap<>();
                    failure.put("eval_id", evalId);
                    failure.put("status", "error");
                    failure.put("error", e.getMessage());
                    failure.put("completed_at", LocalDateTime.now(ZoneOffset.UTC)
                            .format(DateTimeFormatter.ISO_LOCAL_DATE_TIME));
                    objectMapper.writerWithDefaultPrettyPrinter()
                            .writeValue(reportPath.toFile(), failure);
                } catch (IOException ioe) {
                    logger.error("Failed to write failure record for eval {}: {}", evalId, ioe.getMessage());
                }
            }
        });

        // Return immediately with eval_id
        Map<String, Object> response = new LinkedHashMap<>();
        response.put("eval_id", evalId);
        response.put("status", "running");
        response.put("metrics", metrics);
        response.put("started_at", startedAt.format(DateTimeFormatter.ISO_LOCAL_DATE_TIME));

        return ResponseEntity.status(202).body(response);
    }

    // ─── Prompt Management ────────────────────────────────────────

    /**
     * Update or create a prompt template.
     * PUT /api/llmops/prompts/{id}
     */
    @PutMapping("/prompts/{id}")
    public ResponseEntity<Map<String, Object>> updatePrompt(
            @PathVariable String id,
            @RequestBody Map<String, Object> request) {
        try {
            Path promptDir = promptsDir.resolve(id);
            Path promptFile = promptDir.resolve("current.json");
            Path historyFile = promptDir.resolve("history.json");

            // Create directories if not exist
            Files.createDirectories(promptDir);

            // Read existing prompt or create new
            Map<String, Object> existingPrompt = null;
            int currentVersion = 0;
            List<Map<String, Object>> history = new ArrayList<>();

            if (Files.exists(promptFile)) {
                String existingJson = Files.readString(promptFile);
                existingPrompt = objectMapper.readValue(existingJson, Map.class);
                currentVersion = (int) ((Number) existingPrompt.getOrDefault("version", 0)).intValue();
            }

            if (Files.exists(historyFile)) {
                String historyJson = Files.readString(historyFile);
                history = objectMapper.readValue(historyJson,
                        objectMapper.getTypeFactory().constructCollectionType(List.class, Map.class));
            }

            // Archive current version to history
            if (existingPrompt != null) {
                Map<String, Object> historyEntry = new LinkedHashMap<>(existingPrompt);
                historyEntry.put("archived_at", LocalDateTime.now(ZoneOffset.UTC)
                        .format(DateTimeFormatter.ISO_LOCAL_DATE_TIME));
                history.add(historyEntry);
            }

            // Build new prompt version
            int newVersion = currentVersion + 1;
            String template = (String) request.getOrDefault("template", "");
            String versionNote = (String) request.getOrDefault("version_note", "");
            LocalDateTime now = LocalDateTime.now(ZoneOffset.UTC);

            Map<String, Object> newPrompt = new LinkedHashMap<>();
            newPrompt.put("id", id);
            newPrompt.put("version", newVersion);
            newPrompt.put("template", template);
            newPrompt.put("version_note", versionNote);
            newPrompt.put("created_at", now.format(DateTimeFormatter.ISO_LOCAL_DATE_TIME));
            newPrompt.put("updated_at", now.format(DateTimeFormatter.ISO_LOCAL_DATE_TIME));

            // Write new prompt and history
            objectMapper.writerWithDefaultPrettyPrinter().writeValue(promptFile.toFile(), newPrompt);
            objectMapper.writerWithDefaultPrettyPrinter().writeValue(historyFile.toFile(), history);

            Map<String, Object> response = new LinkedHashMap<>();
            response.put("id", id);
            response.put("version", newVersion);
            response.put("updated_at", newPrompt.get("updated_at"));
            response.put("history", history);

            return ResponseEntity.ok(response);
        } catch (IOException e) {
            logger.error("Failed to update prompt {}: {}", id, e.getMessage());
            return ResponseEntity.status(500).body(Map.of("error", "Failed to update prompt: " + e.getMessage()));
        } catch (Exception e) {
            logger.error("Unexpected error updating prompt {}: {}", id, e.getMessage());
            return ResponseEntity.status(500).body(Map.of("error", "Unexpected error: " + e.getMessage()));
        }
    }

    // ─── Cost Alerts ─────────────────────────────────────────────

    /**
     * Get all cost alert configurations.
     * GET /api/llmops/cost/alerts
     */
    @GetMapping("/cost/alerts")
    public ResponseEntity<Map<String, Object>> getCostAlerts() {
        try {
            if (!Files.exists(costAlertsPath)) {
                Files.createDirectories(costAlertsPath.getParent());
                Map<String, Object> empty = Map.of("alerts", List.of());
                objectMapper.writerWithDefaultPrettyPrinter().writeValue(costAlertsPath.toFile(), empty);
                return ResponseEntity.ok(empty);
            }

            String json = Files.readString(costAlertsPath);
            Map<String, Object> config = objectMapper.readValue(json, Map.class);
            @SuppressWarnings("unchecked")
            List<Map<String, Object>> alerts = (List<Map<String, Object>>) config.getOrDefault("alerts", List.of());

            // Enrich with current spend from LangFuse
            Map<String, Object> costData = fetchLangFuseCost();
            double currentSpend = ((Number) costData.getOrDefault("total_cost_usd", 0.0)).doubleValue();

            for (Map<String, Object> alert : alerts) {
                if (((Boolean) alert.getOrDefault("enabled", true))) {
                    double budget = ((Number) alert.getOrDefault("budget_usd", 0.0)).doubleValue();
                    String period = (String) alert.getOrDefault("period", "daily");
                    double spend = currentSpend; // Use total as approximation
                    alert.put("current_spend", Math.round(spend * 10000.0) / 10000.0);
                    alert.put("triggered", spend >= budget);
                }
            }

            return ResponseEntity.ok(Map.of("alerts", alerts));
        } catch (IOException e) {
            logger.error("Failed to read cost alerts: {}", e.getMessage());
            return ResponseEntity.status(500).body(Map.of("error", "Failed to read cost alerts: " + e.getMessage()));
        } catch (Exception e) {
            logger.error("Unexpected error reading cost alerts: {}", e.getMessage());
            return ResponseEntity.status(500).body(Map.of("error", "Unexpected error: " + e.getMessage()));
        }
    }

    /**
     * Create a new cost alert configuration.
     * POST /api/llmops/cost/alerts
     */
    @PostMapping("/cost/alerts")
    public ResponseEntity<Map<String, Object>> createCostAlert(@RequestBody Map<String, Object> request) {
        try {
            // Read existing config
            List<Map<String, Object>> alerts = new ArrayList<>();
            if (Files.exists(costAlertsPath)) {
                String json = Files.readString(costAlertsPath);
                Map<String, Object> config = objectMapper.readValue(json, Map.class);
                @SuppressWarnings("unchecked")
                List<Map<String, Object>> existing = (List<Map<String, Object>>) config.getOrDefault("alerts", List.of());
                alerts = new ArrayList<>(existing);
            }

            // Build new alert
            String alertId = UUID.randomUUID().toString();
            LocalDateTime now = LocalDateTime.now(ZoneOffset.UTC);

            Map<String, Object> newAlert = new LinkedHashMap<>();
            newAlert.put("id", alertId);
            newAlert.put("name", request.getOrDefault("name", "unnamed-alert"));
            newAlert.put("budget_usd", ((Number) request.getOrDefault("budget_usd", 0.0)).doubleValue());
            newAlert.put("period", request.getOrDefault("period", "daily"));
            newAlert.put("enabled", request.getOrDefault("enabled", true));
            newAlert.put("created_at", now.format(DateTimeFormatter.ISO_LOCAL_DATE_TIME));

            // Check if triggered against current LangFuse spend
            Map<String, Object> costData = fetchLangFuseCost();
            double currentSpend = ((Number) costData.getOrDefault("total_cost_usd", 0.0)).doubleValue();
            double budget = ((Number) newAlert.get("budget_usd")).doubleValue();
            newAlert.put("current_spend", Math.round(currentSpend * 10000.0) / 10000.0);
            newAlert.put("triggered", currentSpend >= budget);

            alerts.add(newAlert);

            // Write back
            Files.createDirectories(costAlertsPath.getParent());
            Map<String, Object> config = Map.of("alerts", alerts);
            objectMapper.writerWithDefaultPrettyPrinter().writeValue(costAlertsPath.toFile(), config);

            return ResponseEntity.status(201).body(newAlert);
        } catch (IOException e) {
            logger.error("Failed to create cost alert: {}", e.getMessage());
            return ResponseEntity.status(500).body(Map.of("error", "Failed to create cost alert: " + e.getMessage()));
        } catch (Exception e) {
            logger.error("Unexpected error creating cost alert: {}", e.getMessage());
            return ResponseEntity.status(500).body(Map.of("error", "Unexpected error: " + e.getMessage()));
        }
    }

    // ─── Private helpers ─────────────────────────────────────────

    @SuppressWarnings("unchecked")
    private Map<String, Object> fetchLangFuseCost() {
        try {
            Mono<Map> tracesResponse = langfuseClient.get()
                    .uri(uriBuilder -> uriBuilder
                            .path("/api/public/traces")
                            .queryParam("limit", 500)
                            .build())
                    .retrieve()
                    .bodyToMono(Map.class)
                    .timeout(TIMEOUT);

            Map tracesResult = tracesResponse.block();
            if (tracesResult == null) {
                return Map.of("total_cost_usd", 0.0, "total_input_tokens", 0L, "total_output_tokens", 0L,
                        "cost_by_model", Map.of(), "cost_by_day", Map.of(), "total_traces", 0L);
            }

            List<Map<String, Object>> data = (List<Map<String, Object>>) tracesResult.getOrDefault("data", List.of());
            return aggregateCost(data);
        } catch (Exception e) {
            logger.debug("LangFuse cost fetch failed: {}", e.getMessage());
            return Map.of("total_cost_usd", 0.0, "total_input_tokens", 0L, "total_output_tokens", 0L,
                    "cost_by_model", Map.of(), "cost_by_day", Map.of(), "total_traces", 0L);
        }
    }

    @SuppressWarnings("unchecked")
    private List<Map<String, Object>> fetchLangFuseTraces() {
        try {
            Mono<Map> response = langfuseClient.get()
                    .uri(uriBuilder -> uriBuilder
                            .path("/api/public/traces")
                            .queryParam("limit", 100)
                            .build())
                    .retrieve()
                    .bodyToMono(Map.class)
                    .timeout(TIMEOUT);

            Map result = response.block();
            if (result == null) return List.of();

            return (List<Map<String, Object>>) result.getOrDefault("data", List.of());
        } catch (Exception e) {
            logger.debug("LangFuse trace fetch failed: {}", e.getMessage());
            return List.of();
        }
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> aggregateCost(List<Map<String, Object>> traces) {
        double totalCost = 0;
        long totalInputTokens = 0;
        long totalOutputTokens = 0;
        Map<String, Double> costByModel = new HashMap<>();
        Map<String, Double> costByDay = new HashMap<>();

        for (Map<String, Object> trace : traces) {
            double cost = extractCostDouble(trace);
            String model = extractModel(trace);
            String timestamp = (String) trace.getOrDefault("timestamp", "");
            String day = timestamp.length() >= 10 ? timestamp.substring(0, 10) : "unknown";

            totalCost += cost;
            costByModel.merge(model, cost, Double::sum);
            costByDay.merge(day, cost, Double::sum);

            Map<String, Object> usage = extractUsageObj(trace);
            if (usage != null) {
                totalInputTokens += ((Number) usage.getOrDefault("input", 0)).longValue();
                totalOutputTokens += ((Number) usage.getOrDefault("output", 0)).longValue();
            }
        }

        return Map.of(
                "total_cost_usd", Math.round(totalCost * 10000.0) / 10000.0,
                "total_input_tokens", totalInputTokens,
                "total_output_tokens", totalOutputTokens,
                "cost_by_model", costByModel,
                "cost_by_day", costByDay,
                "total_traces", (long) traces.size()
        );
    }

    private double extractCostDouble(Map<String, Object> trace) {
        @SuppressWarnings("unchecked")
        Map<String, Object> usage = extractUsageObj(trace);
        if (usage != null && usage.containsKey("totalCost")) {
            return ((Number) usage.get("totalCost")).doubleValue();
        }
        return 0.0;
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> extractUsageObj(Map<String, Object> trace) {
        Object usage = trace.get("usage");
        if (usage instanceof Map) return (Map<String, Object>) usage;
        @SuppressWarnings("unchecked")
        List<Map<String, Object>> observations = (List<Map<String, Object>>) trace.get("observations");
        if (observations != null) {
            Map<String, Object> merged = new HashMap<>();
            long totalInput = 0;
            long totalOutput = 0;
            for (Map<String, Object> obs : observations) {
                Map<String, Object> ou = extractUsageObj(obs);
                if (ou != null) {
                    totalInput += ((Number) ou.getOrDefault("input", 0)).longValue();
                    totalOutput += ((Number) ou.getOrDefault("output", 0)).longValue();
                }
            }
            merged.put("input", totalInput);
            merged.put("output", totalOutput);
            return merged;
        }
        return null;
    }

    private String extractModel(Map<String, Object> trace) {
        Object model = trace.get("modelId");
        if (model == null) model = trace.get("model");
        if (model == null) model = trace.get("name");
        return model != null ? model.toString() : "unknown";
    }

    private String inferTraceType(Map<String, Object> trace) {
        String name = String.valueOf(trace.getOrDefault("name", "")).toLowerCase();
        if (name.contains("rag") || name.contains("retriev")) return "rag";
        if (name.contains("agent")) return "agent";
        if (name.contains("embed")) return "embedding";
        if (name.contains("chain")) return "chain";
        return "generation";
    }

    private double percentile(List<Long> values, double p) {
        if (values.isEmpty()) return 0;
        List<Long> sorted = new ArrayList<>(values);
        sorted.sort(Long::compareTo);
        int index = (int) Math.ceil(p / 100.0 * sorted.size()) - 1;
        index = Math.max(0, Math.min(index, sorted.size() - 1));
        return sorted.get(index);
    }

    private List<Map<String, Object>> loadRagasMetrics() {
        if (!Files.exists(ragasReportPath)) {
            return List.of();
        }

        try {
            String json = Files.readString(ragasReportPath);
            // Simple JSON parsing without external library
            Map<String, Object> report = parseSimpleJson(json);

            List<Map<String, Object>> metrics = new ArrayList<>();

            @SuppressWarnings("unchecked")
            Map<String, Object> metricsMap = (Map<String, Object>) report.get("metrics");
            if (metricsMap != null) {
                for (Map.Entry<String, Object> entry : metricsMap.entrySet()) {
                    @SuppressWarnings("unchecked")
                    Map<String, Object> detail = (Map<String, Object>) entry.getValue();
                    metrics.add(Map.of(
                            "name", entry.getKey(),
                            "mean", detail.getOrDefault("mean", 0.0),
                            "min", detail.getOrDefault("min", 0.0),
                            "max", detail.getOrDefault("max", 0.0)
                    ));
                }
            }

            return metrics;
        } catch (Exception e) {
            logger.debug("Failed to load Ragas report: {}", e.getMessage());
            return List.of();
        }
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> parseSimpleJson(String json) {
        // Use a simple approach - Jackson ObjectMapper would be ideal but may not be available
        // For Ragas report structure we know the format, parse manually
        Map<String, Object> result = new HashMap<>();
        try {
            // Use Spring's built-in ObjectMapper
            com.fasterxml.jackson.databind.ObjectMapper mapper = new com.fasterxml.jackson.databind.ObjectMapper();
            return mapper.readValue(json, Map.class);
        } catch (Exception e) {
            logger.debug("JSON parse failed: {}", e.getMessage());
            return result;
        }
    }
}
