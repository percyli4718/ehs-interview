package com.ehs.infrastructure.gateway;

import com.ehs.interfaces.dto.RetrieveResultDTO;
import com.ehs.interfaces.dto.RetrieveResultDTO.RetrievedDocument;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * GraphRAG 服务实现 - 基础设施层
 *
 * 通过 HTTP 调用 Python AI 服务的 GraphRAG 接口
 */
@Service
public class GraphRAGServiceImpl implements GraphRAGService {

    private static final Logger logger = LoggerFactory.getLogger(GraphRAGServiceImpl.class);
    private static final String AI_SERVICE_URL = System.getenv("AI_SERVICE_URL") != null
            ? System.getenv("AI_SERVICE_URL")
            : "http://ai-service:8000";

    private final RestClient restClient;

    public GraphRAGServiceImpl() {
        this.restClient = RestClient.builder()
                .baseUrl(AI_SERVICE_URL)
                .build();
    }

    @Override
    public RetrieveResultDTO retrieve(String query, int topK, List<String> sources) {
        logger.info("调用 Python AI 服务进行 GraphRAG 检索：query={}, topK={}, sources={}", query, topK, sources);

        try {
            // 构建请求体
            Map<String, Object> request = Map.of(
                    "query", query,
                    "top_k", topK,
                    "sources", sources
            );

            // 调用 Python AI 服务的 GraphRAG 接口
            @SuppressWarnings("unchecked")
            Map<String, Object> response = restClient.post()
                    .uri("/api/rag/retrieve")
                    .body(request)
                    .retrieve()
                    .body(Map.class);

            if (response == null) {
                logger.error("Python AI 服务返回 null 响应");
                return createEmptyResult();
            }

            // 解析响应
            List<RetrievedDocument> documents = parseDocuments(response);
            float latency = response.containsKey("latency_ms")
                    ? ((Number) response.get("latency_ms")).floatValue()
                    : 0f;
            Map<String, Integer> metadata = Map.of("total", documents.size());

            logger.info("GraphRAG 检索完成：返回 {} 条文档，耗时 {}ms", documents.size(), latency);

            return new RetrieveResultDTO(documents, latency, metadata);

        } catch (Exception e) {
            logger.error("调用 Python AI 服务失败：{}", e.getMessage(), e);
            return createEmptyResult();
        }
    }

    @Override
    public void embedDocument(String documentId, String content) {
        logger.info("向量化文档：{}", documentId);

        try {
            Map<String, Object> request = Map.of(
                    "document_id", documentId,
                    "content", content
            );

            restClient.post()
                    .uri("/api/rag/embed")
                    .body(request)
                    .retrieve()
                    .body(Map.class);

            logger.info("文档向量化完成：{}", documentId);

        } catch (Exception e) {
            logger.error("文档向量化失败：{}", e.getMessage(), e);
        }
    }

    @Override
    public void extractEntities(String documentId) {
        logger.info("抽取实体：{}", documentId);

        try {
            Map<String, Object> request = Map.of(
                    "document_id", documentId
            );

            restClient.post()
                    .uri("/api/rag/extract")
                    .body(request)
                    .retrieve()
                    .body(Map.class);

            logger.info("实体抽取完成：{}", documentId);

        } catch (Exception e) {
            logger.error("实体抽取失败：{}", e.getMessage(), e);
        }
    }

    @SuppressWarnings("unchecked")
    private List<RetrievedDocument> parseDocuments(Map<String, Object> response) {
        List<RetrievedDocument> documents = new ArrayList<>();

        Object docsObj = response.get("documents");
        if (docsObj instanceof List<?>) {
            List<?> docsList = (List<?>) docsObj;
            for (Object docObj : docsList) {
                if (docObj instanceof Map<?, ?>) {
                    Map<String, Object> doc = (Map<String, Object>) docObj;
                    documents.add(new RetrievedDocument(
                            (String) doc.get("id"),
                            (String) doc.get("content"),
                            ((Number) doc.get("score")).floatValue(),
                            (String) doc.get("source")
                    ));
                }
            }
        }

        return documents;
    }

    private RetrieveResultDTO createEmptyResult() {
        return new RetrieveResultDTO(new ArrayList<>(), 0f, Map.of("total", 0));
    }
}
