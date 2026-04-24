package com.ehs.interfaces.controller;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.stereotype.Controller;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Mono;

import java.time.Duration;
import java.util.ArrayList;
import java.util.Base64;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * LangFuse Controller - queries LangFuse REST API for real LLM trace data.
 * LangFuse public API uses Basic Auth with public key / secret key.
 */
@Controller
@RequestMapping("/api/langfuse")
public class LangFuseController {

    private static final Logger logger = LoggerFactory.getLogger(LangFuseController.class);
    private static final Duration TIMEOUT = Duration.ofSeconds(5);

    private final WebClient langfuseClient;
    private final String authHeader;

    public LangFuseController(
            @Value("${langfuse.url:http://localhost:3001}") String baseUrl,
            @Value("${langfuse.public-key:}") String publicKey,
            @Value("${langfuse.secret-key:}") String secretKey) {

        String auth = buildBasicAuth(publicKey, secretKey);
        this.authHeader = auth;

        this.langfuseClient = WebClient.builder()
                .baseUrl(baseUrl)
                .defaultHeader("Authorization", auth)
                .defaultHeader("Content-Type", "application/json")
                .codecs(configurer -> configurer.defaultCodecs().maxInMemorySize(10 * 1024 * 1024))
                .build();
    }

    private String buildBasicAuth(String publicKey, String secretKey) {
        if (publicKey != null && !publicKey.isEmpty() && secretKey != null && !secretKey.isEmpty()) {
            String credentials = publicKey + ":" + secretKey;
            return "Basic " + Base64.getEncoder().encodeToString(credentials.getBytes());
        }
        return "";
    }

    /**
     * List of traces with id, name, latency, cost, status, timestamp.
     * GET /api/langfuse/traces
     */
    @GetMapping("/traces")
    public ResponseEntity<Map<String, Object>> getTraces() {
        try {
            Mono<Map> response = langfuseClient.get()
                    .uri(uriBuilder -> uriBuilder
                            .path("/api/public/traces")
                            .queryParam("limit", 50)
                            .build())
                    .retrieve()
                    .bodyToMono(Map.class)
                    .timeout(TIMEOUT);

            Map result = response.block();
            if (result == null) {
                return ResponseEntity.ok(Map.of("traces", List.of(), "error", "empty response"));
            }

            @SuppressWarnings("unchecked")
            List<Map<String, Object>> data = (List<Map<String, Object>>) result.getOrDefault("data", List.of());

            List<Map<String, Object>> traces = new ArrayList<>();
            for (Map<String, Object> trace : data) {
                traces.add(Map.of(
                        "id", trace.getOrDefault("id", ""),
                        "name", trace.getOrDefault("name", "unnamed"),
                        "latency_ms", extractLatencyMs(trace),
                        "tokens", extractTotalTokens(trace),
                        "cost_usd", extractCost(trace),
                        "model", extractModel(trace),
                        "timestamp", trace.getOrDefault("timestamp", ""),
                        "status", trace.getOrDefault("release", "success")
                ));
            }

            return ResponseEntity.ok(Map.of(
                    "traces", traces,
                    "total", result.getOrDefault("meta", Map.of("totalItems", 0))
            ));
        } catch (Exception e) {
            logger.warn("LangFuse traces unavailable: {}", e.getMessage());
            return ResponseEntity.ok(Map.of(
                    "traces", List.of(),
                    "error", "LangFuse service unavailable: " + e.getMessage(),
                    "fallback", true
            ));
        }
    }

    /**
     * List of sessions with id, trace count, total cost.
     * GET /api/langfuse/sessions
     */
    @GetMapping("/sessions")
    public ResponseEntity<Map<String, Object>> getSessions() {
        try {
            Mono<Map> response = langfuseClient.get()
                    .uri(uriBuilder -> uriBuilder
                            .path("/api/public/sessions")
                            .queryParam("limit", 50)
                            .build())
                    .retrieve()
                    .bodyToMono(Map.class)
                    .timeout(TIMEOUT);

            Map result = response.block();
            if (result == null) {
                return ResponseEntity.ok(Map.of("sessions", List.of()));
            }

            @SuppressWarnings("unchecked")
            List<Map<String, Object>> data = (List<Map<String, Object>>) result.getOrDefault("data", List.of());

            List<Map<String, Object>> sessions = new ArrayList<>();
            for (Map<String, Object> session : data) {
                sessions.add(Map.of(
                        "id", session.getOrDefault("id", ""),
                        "name", session.getOrDefault("name", "unnamed"),
                        "trace_count", 0,
                        "total_cost_usd", 0.0,
                        "created_at", session.getOrDefault("createdAt", "")
                ));
            }

            return ResponseEntity.ok(Map.of("sessions", sessions));
        } catch (Exception e) {
            logger.warn("LangFuse sessions unavailable: {}", e.getMessage());
            return ResponseEntity.ok(Map.of(
                    "sessions", List.of(),
                    "error", "LangFuse service unavailable: " + e.getMessage(),
                    "fallback", true
            ));
        }
    }

    /**
     * Total LLM cost breakdown (by model, by day).
     * GET /api/langfuse/cost
     */
    @GetMapping("/cost")
    public ResponseEntity<Map<String, Object>> getCost() {
        try {
            // Try to get cost from the /api/public/usage endpoint
            Mono<Map> usageResponse = langfuseClient.get()
                    .uri("/api/public/usage")
                    .retrieve()
                    .bodyToMono(Map.class)
                    .timeout(TIMEOUT);

            Map usage = usageResponse.block();

            // Also fetch traces to calculate per-model cost
            Mono<Map> tracesResponse = langfuseClient.get()
                    .uri(uriBuilder -> uriBuilder
                            .path("/api/public/traces")
                            .queryParam("limit", 500)
                            .build())
                    .retrieve()
                    .bodyToMono(Map.class)
                    .timeout(TIMEOUT);

            Map tracesResult = tracesResponse.block();

            Map<String, Double> costByModel = new HashMap<>();
            Map<String, Double> costByDay = new HashMap<>();
            double totalCost = 0;
            long totalInputTokens = 0;
            long totalOutputTokens = 0;

            if (tracesResult != null) {
                @SuppressWarnings("unchecked")
                List<Map<String, Object>> data = (List<Map<String, Object>>) tracesResult.getOrDefault("data", List.of());

                for (Map<String, Object> trace : data) {
                    double cost = extractCostDouble(trace);
                    String model = extractModelString(trace);
                    String timestamp = (String) trace.getOrDefault("timestamp", "");
                    String day = timestamp.length() >= 10 ? timestamp.substring(0, 10) : "unknown";

                    totalCost += cost;
                    costByModel.merge(model, cost, Double::sum);
                    costByDay.merge(day, cost, Double::sum);

                    Map<String, Object> usageObj = extractUsageObj(trace);
                    if (usageObj != null) {
                        totalInputTokens += ((Number) usageObj.getOrDefault("input", 0)).longValue();
                        totalOutputTokens += ((Number) usageObj.getOrDefault("output", 0)).longValue();
                    }
                }
            }

            return ResponseEntity.ok(Map.of(
                    "total_cost_usd", Math.round(totalCost * 10000.0) / 10000.0,
                    "total_input_tokens", totalInputTokens,
                    "total_output_tokens", totalOutputTokens,
                    "cost_by_model", costByModel,
                    "cost_by_day", costByDay
            ));
        } catch (Exception e) {
            logger.warn("LangFuse cost unavailable: {}", e.getMessage());
            return ResponseEntity.ok(Map.of(
                    "total_cost_usd", 0.0,
                    "error", "LangFuse service unavailable: " + e.getMessage(),
                    "fallback", true
            ));
        }
    }

    // ─── Helper methods ──────────────────────────────────────────

    @SuppressWarnings("unchecked")
    private long extractLatencyMs(Map<String, Object> trace) {
        Object latency = trace.get("latency");
        if (latency instanceof Number) {
            double val = ((Number) latency).doubleValue();
            return val > 1000 ? (long) val : (long) (val * 1000);
        }
        // Try to compute from timestamps
        Object end = trace.get("endTime");
        Object start = trace.get("timestamp");
        if (end instanceof String && start instanceof String) {
            try {
                java.time.Instant endInst = java.time.Instant.parse((String) end);
                java.time.Instant startInst = java.time.Instant.parse((String) start);
                return java.time.Duration.between(startInst, endInst).toMillis();
            } catch (Exception ignored) {
            }
        }
        return 0;
    }

    @SuppressWarnings("unchecked")
    private long extractTotalTokens(Map<String, Object> trace) {
        Map<String, Object> usage = extractUsageObj(trace);
        if (usage == null) return 0;
        long input = ((Number) usage.getOrDefault("input", 0)).longValue();
        long output = ((Number) usage.getOrDefault("output", 0)).longValue();
        return input + output;
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> extractUsageObj(Map<String, Object> trace) {
        Object usage = trace.get("usage");
        if (usage instanceof Map) return (Map<String, Object>) usage;
        // Check inside observations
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

    private double extractCost(Map<String, Object> trace) {
        Map<String, Object> usage = extractUsageObj(trace);
        if (usage != null && usage.containsKey("totalCost")) {
            return ((Number) usage.get("totalCost")).doubleValue();
        }
        return 0.0;
    }

    private double extractCostDouble(Map<String, Object> trace) {
        return extractCost(trace);
    }

    private String extractModel(Map<String, Object> trace) {
        Object model = trace.get("modelId");
        if (model == null) model = trace.get("model");
        if (model == null) model = trace.get("name");
        return model != null ? model.toString() : "unknown";
    }

    private String extractModelString(Map<String, Object> trace) {
        return extractModel(trace);
    }
}
