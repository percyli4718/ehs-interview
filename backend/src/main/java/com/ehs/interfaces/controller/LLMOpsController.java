package com.ehs.interfaces.controller;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.Resource;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.GetMapping;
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
import java.util.List;
import java.util.Map;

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
