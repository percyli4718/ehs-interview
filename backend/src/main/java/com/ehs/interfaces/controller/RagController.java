package com.ehs.interfaces.controller;

import com.ehs.application.query.KnowledgeRetrieveQuery;
import com.ehs.application.service.KnowledgeApplicationService;
import com.ehs.interfaces.dto.RetrieveResultDTO;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestClient;

import io.micrometer.core.instrument.Counter;
import io.micrometer.core.instrument.MeterRegistry;
import io.micrometer.core.instrument.Timer;

import java.util.List;
import java.util.Map;
import java.util.HashMap;

/**
 * RAG 检索 Controller
 * 提供 GraphRAG 三路召回检索能力
 */
@RestController
@RequestMapping("/api")
public class RagController {

    private static final Logger logger = LoggerFactory.getLogger(RagController.class);
    private static final String AI_SERVICE_URL = System.getenv("AI_SERVICE_URL") != null
            ? System.getenv("AI_SERVICE_URL")
            : "http://ai-service:8000";

    private final KnowledgeApplicationService knowledgeService;
    private final RestClient restClient;
    private final MeterRegistry meterRegistry;
    private final Counter ragRequestsTotal;
    private final Timer ragLatencyTimer;

    public RagController(KnowledgeApplicationService knowledgeService, MeterRegistry meterRegistry) {
        this.knowledgeService = knowledgeService;
        this.restClient = RestClient.builder()
                .baseUrl(AI_SERVICE_URL)
                .build();
        this.meterRegistry = meterRegistry;
        this.ragRequestsTotal = Counter.builder("rag_requests_total")
                .description("Total RAG retrieval requests")
                .tags("application", "ehs-java-backend", "status", "unknown")
                .register(meterRegistry);
        this.ragLatencyTimer = Timer.builder("rag_latency_seconds")
                .description("RAG retrieval latency in seconds")
                .publishPercentileHistogram()
                .register(meterRegistry);
    }

    /**
     * 健康检查端点 - 聚合后端和依赖服务状态
     */
    @GetMapping("/health")
    public ResponseEntity<Map<String, Object>> health() {
        // 尝试调用 AI 服务获取依赖服务状态
        Map<String, Boolean> services = new HashMap<>();
        try {
            @SuppressWarnings("unchecked")
            Map<String, Object> aiHealth = restClient.get()
                    .uri("/health")
                    .retrieve()
                    .body(Map.class);
            if (aiHealth != null) {
                Object servicesObj = aiHealth.get("services");
                if (servicesObj instanceof Map<?, ?>) {
                    Map<?, ?> servicesMap = (Map<?, ?>) servicesObj;
                    services.put("elasticsearch", Boolean.TRUE.equals(servicesMap.get("elasticsearch")));
                    services.put("milvus", Boolean.TRUE.equals(servicesMap.get("milvus")));
                    services.put("neo4j", Boolean.TRUE.equals(servicesMap.get("neo4j")));
                }
            }
        } catch (Exception e) {
            logger.warn("无法获取依赖服务状态：{}", e.getMessage());
            services.put("elasticsearch", false);
            services.put("milvus", false);
            services.put("neo4j", false);
        }

        boolean allHealthy = services.values().stream().allMatch(Boolean::booleanValue);

        Map<String, Object> response = new HashMap<>();
        response.put("status", allHealthy ? "healthy" : "degraded");
        response.put("version", "0.0.1-SNAPSHOT");
        response.put("services", services);

        return ResponseEntity.ok(response);
    }

    /**
     * 多模态 RAG 检索接口
     * 代理调用 Python AI 服务的 /api/rag/retrieve_multimodal
     */
    @PostMapping("/rag/retrieve_multimodal")
    public ResponseEntity<Map<String, Object>> retrieveMultimodal(@RequestBody Map<String, Object> request) {
        logger.info("收到多模态 RAG 检索请求：{}", request);

        long startTime = System.nanoTime();
        try {
            @SuppressWarnings("unchecked")
            Map<String, Object> response = restClient.post()
                    .uri("/api/rag/retrieve_multimodal")
                    .body(request)
                    .retrieve()
                    .body(Map.class);

            long latencyNs = System.nanoTime() - startTime;
            ragLatencyTimer.record(latencyNs, java.util.concurrent.TimeUnit.NANOSECONDS);
            Counter.builder("rag_requests_total")
                    .tags("application", "ehs-java-backend", "status", "success")
                    .register(meterRegistry).increment();

            return ResponseEntity.ok(response);
        } catch (Exception e) {
            long latencyNs = System.nanoTime() - startTime;
            ragLatencyTimer.record(latencyNs, java.util.concurrent.TimeUnit.NANOSECONDS);
            Counter.builder("rag_requests_total")
                    .tags("application", "ehs-java-backend", "status", "error")
                    .register(meterRegistry).increment();
            logger.error("多模态 RAG 检索失败", e);
            return ResponseEntity.status(503)
                    .body(Map.of(
                            "error", "多模态检索失败：" + e.getMessage(),
                            "documents", List.of()
                    ));
        }
    }

    /**
     * 知识检索接口
     * 支持 Elasticsearch + Milvus + Neo4j 三路召回
     */
    @PostMapping("/rag/retrieve")
    public ResponseEntity<Map<String, Object>> retrieve(@RequestBody Map<String, Object> request) {
        logger.info("收到 RAG 检索请求：{}", request);

        long startTime = System.nanoTime();
        try {
            String query = (String) request.get("query");
            int topK = request.getOrDefault("top_k", 10) instanceof Integer
                    ? (Integer) request.get("top_k")
                    : Integer.parseInt(request.getOrDefault("top_k", "10").toString());

            @SuppressWarnings("unchecked")
            List<String> sources = (List<String>) request.getOrDefault("sources", List.of("es", "milvus", "neo4j"));

            KnowledgeRetrieveQuery retrieveQuery = new KnowledgeRetrieveQuery(query, topK, sources);
            RetrieveResultDTO result = knowledgeService.retrieve(retrieveQuery);

            long latencyNs = System.nanoTime() - startTime;
            ragLatencyTimer.record(latencyNs, java.util.concurrent.TimeUnit.NANOSECONDS);
            Counter.builder("rag_requests_total")
                    .tags("application", "ehs-java-backend", "status", "success")
                    .register(meterRegistry).increment();

            return ResponseEntity.ok(Map.of(
                    "documents", result.documents(),
                    "total", result.documents().size(),
                    "sources", sources,
                    "latency_ms", latencyNs / 1_000_000.0
            ));
        } catch (Exception e) {
            long latencyNs = System.nanoTime() - startTime;
            ragLatencyTimer.record(latencyNs, java.util.concurrent.TimeUnit.NANOSECONDS);
            Counter.builder("rag_requests_total")
                    .tags("application", "ehs-java-backend", "status", "error")
                    .register(meterRegistry).increment();
            logger.error("RAG 检索失败", e);
            return ResponseEntity.status(503)
                    .body(Map.of(
                            "error", "检索失败：" + e.getMessage(),
                            "documents", List.of()
                    ));
        }
    }
}
