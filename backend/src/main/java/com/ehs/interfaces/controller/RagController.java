package com.ehs.interfaces.controller;

import com.ehs.application.query.KnowledgeRetrieveQuery;
import com.ehs.application.service.KnowledgeApplicationService;
import com.ehs.interfaces.dto.RetrieveResultDTO;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestClient;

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

    public RagController(KnowledgeApplicationService knowledgeService) {
        this.knowledgeService = knowledgeService;
        this.restClient = RestClient.builder()
                .baseUrl(AI_SERVICE_URL)
                .build();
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
     * 知识检索接口
     * 支持 Elasticsearch + Milvus + Neo4j 三路召回
     */
    @PostMapping("/rag/retrieve")
    public ResponseEntity<Map<String, Object>> retrieve(@RequestBody Map<String, Object> request) {
        logger.info("收到 RAG 检索请求：{}", request);

        try {
            String query = (String) request.get("query");
            int topK = request.getOrDefault("top_k", 10) instanceof Integer
                    ? (Integer) request.get("top_k")
                    : Integer.parseInt(request.getOrDefault("top_k", "10").toString());

            @SuppressWarnings("unchecked")
            List<String> sources = (List<String>) request.getOrDefault("sources", List.of("es", "milvus", "neo4j"));

            KnowledgeRetrieveQuery retrieveQuery = new KnowledgeRetrieveQuery(query, topK, sources);
            RetrieveResultDTO result = knowledgeService.retrieve(retrieveQuery);

            return ResponseEntity.ok(Map.of(
                    "documents", result.documents(),
                    "total", result.documents().size(),
                    "sources", sources
            ));
        } catch (Exception e) {
            logger.error("RAG 检索失败", e);
            return ResponseEntity.status(503)
                    .body(Map.of(
                            "error", "检索失败：" + e.getMessage(),
                            "documents", List.of()
                    ));
        }
    }
}
